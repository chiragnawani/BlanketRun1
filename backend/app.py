from datetime import timedelta
from flask import Flask, jsonify
from pymongo import MongoClient
from dotenv import load_dotenv
from flask_cors import CORS
import os
from flask_jwt_extended import JWTManager
from auth import create_auth_blueprint

from flask_jwt_extended import jwt_required
from flask import g
from auth import role_required

from profiles import create_profiles_blueprint
from inventory import create_inventory_blueprint
from shelter_requests import create_requests_blueprint
from matching import create_matching_blueprint
from deliveries import create_deliveries_blueprint
# Load environment variables
load_dotenv()

# Initialize Flask
app = Flask(__name__)

# Enable frontend communication
frontend_origins = ["http://localhost:5173"]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    frontend_origins.append(frontend_url.rstrip("/"))

CORS(app, resources={
    r"/api/*": {"origins": frontend_origins}
})

# Connect to MongoDB
client = MongoClient(
    os.getenv("MONGODB_URI"),
    serverSelectionTimeoutMS=5000
)

db = client[os.getenv("DATABASE_NAME")]
# Prevent duplicate user emails
db.users.create_index("email", unique=True)

# One inventory record per item type at each collection point
db.inventory.create_index(
    [
        ("collection_point_id", 1),
        ("item_type", 1)
    ],
    unique=True
)
db.collection_points.create_index("user_id", unique=True)
db.shelters.create_index("user_id", unique=True)
# JWT configuration
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)

jwt = JWTManager(app)

@app.route("/api/volunteer/dashboard", methods=["GET"])
@jwt_required()
@role_required(db, "volunteer")
def volunteer_dashboard():

    return jsonify({
        "message": "Welcome to the Volunteer Dashboard!",
        "user": g.current_user["name"],
        "role": g.current_user["role"]
    }), 200

@app.route("/api/shelter/dashboard", methods=["GET"])
@jwt_required()
@role_required(db, "shelter")
def shelter_dashboard():

    return jsonify({
        "message": "Welcome to the Shelter Dashboard!",
        "user": g.current_user["name"],
        "role": g.current_user["role"]
    }), 200


# Register authentication blueprint
#app.register_blueprint(auth, url_prefix="/api/auth")
# Pass db into the Blueprint factory
app.register_blueprint(create_auth_blueprint(db), url_prefix="/api/auth")

app.register_blueprint(
    create_profiles_blueprint(db),
    url_prefix="/api/profiles"
)

app.register_blueprint(
    create_inventory_blueprint(db),
    url_prefix="/api/inventory"
)

app.register_blueprint(
    create_requests_blueprint(db),
    url_prefix="/api/requests"
)

app.register_blueprint(
    create_matching_blueprint(db),
    url_prefix="/api/matches"
)
app.register_blueprint(
    create_deliveries_blueprint(db),
    url_prefix="/api/deliveries"
)


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to Blanket Run API!"
    })


@app.route("/health")
def health():
    try:
        client.admin.command("ping")

        return jsonify({
            "status": "success",
            "message": "Backend and MongoDB are connected!"
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "Database connection failed",
            "error": str(e)
        }), 500

@app.route("/api/test", methods = ["GET"])
def test_api():
    return jsonify({
        "success": True,
        "message": "First Rest API",
        "project": "Blanket run"
    })
if __name__ == "__main__":
    app.run(debug=True, port=5000)