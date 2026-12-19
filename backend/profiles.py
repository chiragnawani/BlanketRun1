
from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import jwt_required
from bson import ObjectId
from auth import role_required


def create_profiles_blueprint(db):

    profiles = Blueprint("profiles", __name__)

    # Create Collection Point Profile
    @profiles.route("/collection-point", methods=["POST"])
    @jwt_required()
    @role_required(db, "collection_point")
    def create_collection_point():

        data = request.get_json(silent=True) or {}

        name = (data.get("name") or "").strip()
        address = (data.get("address") or "").strip()
        contact = (data.get("contact") or "").strip()

        if not name or not address:
            return jsonify({
                "message": "Name and address are required."
            }), 400

        # Prevent duplicate profiles for the same user
        existing = db.collection_points.find_one({
            "user_id": g.current_user["_id"]
        })

        if existing:
            return jsonify({
                "message": "Collection point profile already exists."
            }), 409

        profile = {
            "user_id": g.current_user["_id"],
            "name": name,
            "address": address,
            "contact": contact
        }

        result = db.collection_points.insert_one(profile)

        return jsonify({
            "message": "Collection point profile created successfully.",
            "profile_id": str(result.inserted_id)
        }), 201


    # Create Shelter Profile
    @profiles.route("/shelter", methods=["POST"])
    @jwt_required()
    @role_required(db, "shelter")
    def create_shelter():

        data = request.get_json(silent=True) or {}

        name = (data.get("name") or "").strip()
        address = (data.get("address") or "").strip()
        contact = (data.get("contact") or "").strip()

        if not name or not address:
            return jsonify({
                "message": "Name and address are required."
            }), 400

        existing = db.shelters.find_one({
            "user_id": g.current_user["_id"]
        })

        if existing:
            return jsonify({
                "message": "Shelter profile already exists."
            }), 409

        profile = {
            "user_id": g.current_user["_id"],
            "name": name,
            "address": address,
            "contact": contact
        }

        result = db.shelters.insert_one(profile)

        return jsonify({
            "message": "Shelter profile created successfully.",
            "profile_id": str(result.inserted_id)
        }), 201

    return profiles
