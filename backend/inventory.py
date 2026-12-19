
from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import jwt_required
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from auth import role_required


def create_inventory_blueprint(db):

    inventory = Blueprint("inventory", __name__)

    # Add new donated stock
    @inventory.route("/", methods=["POST"])
    @jwt_required()
    @role_required(db, "collection_point")
    def add_donation():

        data = request.get_json(silent=True) or {}

        item_type = (data.get("item_type") or "").strip().lower()
        quantity = data.get("quantity")

        # Validate item type
        if item_type not in ["blanket", "jacket"]:
            return jsonify({
                "message": "Item type must be blanket or jacket."
            }), 400

        # Validate quantity
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            return jsonify({
                "message": "Quantity must be a positive integer."
            }), 400

        # Find this user's collection point
        collection_point = db.collection_points.find_one({
            "user_id": g.current_user["_id"]
        })

        if not collection_point:
            return jsonify({
                "message": "Collection point profile not found."
            }), 404

        collection_point_id = collection_point["_id"]

        # Add stock. The unique compound index prevents
        # duplicate inventory documents for the same item.
        query = {
            "collection_point_id": collection_point_id,
            "item_type": item_type
        }

        update = {
            "$inc": {
                "total_donated": quantity,
                "available_quantity": quantity
            },
            "$setOnInsert": {
                "reserved_quantity": 0,
                "delivered_quantity": 0
            }
        }

        try:
            inventory_record = db.inventory.find_one_and_update(
                query,
                update,
                upsert=True,
                return_document=ReturnDocument.AFTER
            )

        except DuplicateKeyError:
            # Handles simultaneous first-time additions
            inventory_record = db.inventory.find_one_and_update(
                query,
                {"$inc": {
                    "total_donated": quantity,
                    "available_quantity": quantity
                }},
                return_document=ReturnDocument.AFTER
            )

        return jsonify({
            "message": "Donation added successfully.",
            "inventory": {
                "item_type": inventory_record["item_type"],
                "total_donated": inventory_record["total_donated"],
                "available_quantity": inventory_record["available_quantity"],
                "reserved_quantity": inventory_record["reserved_quantity"],
                "delivered_quantity": inventory_record["delivered_quantity"]
            }
        }), 201


    # View this collection point's inventory
    @inventory.route("/", methods=["GET"])
    @jwt_required()
    @role_required(db, "collection_point")
    def get_inventory():

        collection_point = db.collection_points.find_one({
            "user_id": g.current_user["_id"]
        })

        if not collection_point:
            return jsonify({
                "message": "Collection point profile not found."
            }), 404

        records = db.inventory.find({
            "collection_point_id": collection_point["_id"]
        })

        result = []

        for record in records:
            result.append({
                "item_type": record["item_type"],
                "total_donated": record["total_donated"],
                "available_quantity": record["available_quantity"],
                "reserved_quantity": record["reserved_quantity"],
                "delivered_quantity": record["delivered_quantity"]
            })

        return jsonify({
            "inventory": result
        }), 200

    return inventory
