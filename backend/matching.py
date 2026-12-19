
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from auth import role_required


def create_matching_blueprint(db):

    matching = Blueprint("matching", __name__)

    @matching.route("/", methods=["GET"])
    @jwt_required()
    @role_required(db, "volunteer")
    def get_matches():

        # Find requests that still need supplies
        requests = db.shelter_requests.find({
            "status": {"$in": ["open", "partially_fulfilled"]}
        })

        matches = []

        for shelter_request in requests:

            remaining_quantity = (
                shelter_request["quantity_requested"]
                - shelter_request.get("quantity_allocated", 0)
            )

            if remaining_quantity <= 0:
                continue

            # Find inventory for the requested item
            inventory_records = db.inventory.find({
                "item_type": shelter_request["item_type"],
                "available_quantity": {"$gt": 0}
            })

            for inventory in inventory_records:

                quantity_available = inventory["available_quantity"]

                # Allocate no more than the remaining need
                suggested_quantity = min(
                    remaining_quantity,
                    quantity_available
                )

                if suggested_quantity <= 0:
                    continue

                # Get collection point details
                collection_point = db.collection_points.find_one({
                    "_id": inventory["collection_point_id"]
                })

                if not collection_point:
                    continue

                # Get shelter details
                shelter = db.shelters.find_one({
                    "_id": shelter_request["shelter_id"]
                })

                if not shelter:
                    continue

                matches.append({
                    "request_id": str(shelter_request["_id"]),
                    "collection_point_id": str(collection_point["_id"]),
                    "collection_point_name": collection_point["name"],
                    "collection_point_address": collection_point["address"],
                    "shelter_name": shelter["name"],
                    "shelter_address": shelter["address"],
                    "item_type": shelter_request["item_type"],
                    "suggested_quantity": suggested_quantity,
                    "priority": shelter_request["priority"]
                })

        return jsonify({
            "matches": matches,
            "total_matches": len(matches)
        }), 200

    return matching
