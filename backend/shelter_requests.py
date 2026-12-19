
from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import jwt_required
from bson import ObjectId
from bson.errors import InvalidId

from auth import role_required


def create_requests_blueprint(db):

    requests = Blueprint("requests", __name__)

    # Create a new shelter request
    @requests.route("/", methods=["POST"])
    @jwt_required()
    @role_required(db, "shelter")
    def create_request():

        data = request.get_json(silent=True) or {}

        item_type = (data.get("item_type") or "").strip().lower()
        quantity = data.get("quantity_requested")
        priority = (data.get("priority") or "").strip().lower()

        if priority not in ["low", "medium", "high"]:
            return jsonify({
                "message": "Priority must be low, medium or high."
            }), 400

        if item_type not in ["blanket", "jacket"]:
            return jsonify({
                "message": "Item type must be blanket or jacket."
            }), 400

        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            return jsonify({
                "message": "Quantity must be a positive integer."
            }), 400

        if priority not in ["low", "medium", "high"]:
            return jsonify({
                "message": "Priority must be low, medium or high."
            }), 400

        shelter = db.shelters.find_one({
            "user_id": g.current_user["_id"]
        })

        if not shelter:
            return jsonify({
                "message": "Shelter profile not found."
            }), 404

        shelter_request = {
            "shelter_id": shelter["_id"],
            "item_type": item_type,
            "quantity_requested": quantity,
            "quantity_allocated": 0,
            "quantity_fulfilled": 0,
            "priority": priority,
            "status": "open"
        }

        result = db.shelter_requests.insert_one(shelter_request)

        return jsonify({
            "message": "Shelter request created successfully.",
            "request_id": str(result.inserted_id)
        }), 201


    # View requests belonging to the logged-in shelter
    @requests.route("/", methods=["GET"])
    @jwt_required()
    @role_required(db, "shelter")
    def get_requests():

        shelter = db.shelters.find_one({
            "user_id": g.current_user["_id"]
        })

        if not shelter:
            return jsonify({
                "message": "Shelter profile not found."
            }), 404

        records = db.shelter_requests.find({
            "shelter_id": shelter["_id"]
        })

        result = []

        for record in records:
            result.append({
                "request_id": str(record["_id"]),
                "item_type": record["item_type"],
                "quantity_requested": record["quantity_requested"],
                "quantity_fulfilled": record["quantity_fulfilled"],
                "priority": record["priority"],
                "status": record["status"]
            })

        return jsonify({
            "requests": result
        }), 200


    # Update a request
    @requests.route("/<request_id>", methods=["PATCH"])
    @jwt_required()
    @role_required(db, "shelter")
    def update_request(request_id):

        try:
            request_object_id = ObjectId(request_id)
        except (InvalidId, TypeError):
            return jsonify({
                "message": "Invalid request ID."
            }), 400

        shelter = db.shelters.find_one({
            "user_id": g.current_user["_id"]
        })

        if not shelter:
            return jsonify({
                "message": "Shelter profile not found."
            }), 404

        existing = db.shelter_requests.find_one({
            "_id": request_object_id,
            "shelter_id": shelter["_id"]
        })

        if not existing:
            return jsonify({
                "message": "Request not found."
            }), 404

        if existing["status"] != "open":
            return jsonify({
                "message": "Only open requests can be updated."
            }), 400

        # Until delivery allocation is implemented,
        # do not allow changes to a request already linked to a delivery.
        if db.deliveries.find_one({"request_id": request_object_id}):
            return jsonify({
                "message": "This request already has a delivery. It cannot be edited."
            }), 409

        data = request.get_json(silent=True) or {}
        updates = {}

        if "quantity_requested" in data:
            quantity = data["quantity_requested"]

            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
                return jsonify({
                    "message": "Quantity must be a positive integer."
                }), 400

            updates["quantity_requested"] = quantity

        if "priority" in data:
            priority = data["priority"]

            if priority not in ["low", "medium", "high"]:
                return jsonify({
                    "message": "Priority must be low, medium or high."
                }), 400


        if not updates:
            return jsonify({
                "message": "Provide a valid quantity or priority to update."
            }), 400

        db.shelter_requests.update_one(
            {"_id": request_object_id},
            {"$set": updates}
        )

        return jsonify({
            "message": "Request updated successfully."
        }), 200


    # Cancel a request
    @requests.route("/<request_id>", methods=["DELETE"])
    @jwt_required()
    @role_required(db, "shelter")
    def cancel_request(request_id):

        try:
            request_object_id = ObjectId(request_id)
        except (InvalidId, TypeError):
            return jsonify({
                "message": "Invalid request ID."
            }), 400

        shelter = db.shelters.find_one({
            "user_id": g.current_user["_id"]
        })

        if not shelter:
            return jsonify({
                "message": "Shelter profile not found."
            }), 404

        existing = db.shelter_requests.find_one({
            "_id": request_object_id,
            "shelter_id": shelter["_id"]
        })

        if not existing:
            return jsonify({
                "message": "Request not found."
            }), 404

        if existing["status"] != "open":
            return jsonify({
                "message": "Only open requests can be cancelled."
            }), 400

        if db.deliveries.find_one({"request_id": request_object_id}):
            return jsonify({
                "message": "This request has a delivery associated with it and cannot be cancelled yet."
            }), 409

        db.shelter_requests.update_one(
            {"_id": request_object_id},
            {"$set": {"status": "cancelled"}}
        )

        return jsonify({
            "message": "Request cancelled successfully."
        }), 200

    return requests
