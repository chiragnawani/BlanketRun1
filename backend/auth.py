from functools import wraps
from flask import g, jsonify
from bson import ObjectId
from bson.errors import InvalidId
from flask_jwt_extended import get_jwt_identity
from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash

from flask_jwt_extended import(
    create_access_token,
    jwt_required,
    get_jwt_identity
)

def role_required(db, *allowed_roles):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            # Get the logged-in user's ID from the JWT
            user_id = get_jwt_identity()

            # Convert the ID into MongoDB ObjectId
            try:
                user_id = ObjectId(user_id)
            except (InvalidId, TypeError):
                return jsonify({"message": "Invalid user identity"}), 401

            # Find the user in the database
            user = db.users.find_one({"_id": user_id})

            if not user or not user.get("is_active", False):
                return jsonify({"message": "User not found or inactive"}), 401

            # Check the user's actual role from MongoDB
            if user.get("role") not in allowed_roles:
                return jsonify({"message": "You are not authorized to access this resource"}), 403

            # Make the user available to the protected route
            g.current_user = user

            return function(*args, **kwargs)

        return wrapper

    return decorator

    
def create_auth_blueprint(db):
    auth = Blueprint("auth", __name__)

    # User Registration
    @auth.route("/register", methods=["POST"])
    def register():
        data = request.get_json(silent=True) or {}

        name = data.get("name")
        email = (data.get("email") or "").strip().lower()
        password = data.get("password")
        role = data.get("role")
        if role != "volunteer":
            return jsonify({
                "message": "Only volunteers can register themselves."
            }), 403
        # Validate required fields
        if not all([name, email, password, role]):
            return jsonify({
                "message": "All fields are required"
            }), 400

        # Validate role
        if role not in ["volunteer", "shelter", "collection_point"]:
            return jsonify({
                "message": "Invalid user role"
            }), 400
        if db.users.find_one({"email": email.lower()}):
            return jsonify({
                "message": "Email already registered"
            }), 409
        # Hash password
        hashed_password = generate_password_hash(password)

        # Create user document
        user = {
            "name": name,
            "email": email.lower(),
            "password_hash": hashed_password,
            "role": role,
            "is_active": True
        }

        db.users.insert_one(user)

        return jsonify({
            "message": "Registration successful"
        }), 201


    @auth.route("/login", methods=["POST"])
    def login():

        data = request.get_json(silent=True) or {}

        email = (data.get("email") or "").strip().lower()
        password = data.get("password")

        if not email or not password:
            return jsonify({
                "message": "Email and password are required"
            }), 400

        # Find user
        user = db.users.find_one({
            "email": email.lower()
        })

        if not user:
            return jsonify({
                "message": "Invalid email or password"
            }), 401

        # Verify password
        if not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "message": "Invalid email or password"
            }), 401

        if not user.get("is_active", False):
            return jsonify({
                "message": "Account is inactive"
            }), 403

        # Generate JWT
        access_token = create_access_token(
            identity=str(user["_id"]),
            additional_claims={
                "role": user["role"]
            }
        )

        return jsonify({
            "message": "Login successful",
            "access_token": access_token,
            "user": {
                "id": str(user["_id"]),
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }
        }), 200

    return auth