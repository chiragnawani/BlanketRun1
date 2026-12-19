
from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import jwt_required
from bson import ObjectId
from bson.errors import InvalidId
from datetime import datetime, timezone

from auth import role_required


class ClaimConflict(Exception):
    pass


def create_deliveries_blueprint(db):

    deliveries = Blueprint("deliveries", __name__)

    # Volunteer claims a delivery
    @deliveries.route("/claim", methods=["POST"])
    @jwt_required()
    @role_required(db, "volunteer")
    def claim_delivery():

        data = request.get_json(silent=True) or {}

        try:
            request_id = ObjectId(data.get("request_id", ""))
            collection_point_id = ObjectId(
                data.get("collection_point_id", "")
            )
        except (InvalidId, TypeError):
            return jsonify({
                "message": "Invalid request or collection point ID."
            }), 400

        quantity = data.get("quantity")

        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            return jsonify({
                "message": "Quantity must be a positive integer."
            }), 400

        volunteer_id = g.current_user["_id"]

        # Generate the delivery ID once, outside the transaction callback.
        delivery_id = ObjectId()

        def transaction_operation(session):

            # Find the shelter request
            shelter_request = db.shelter_requests.find_one(
                {
                    "_id": request_id,
                    "status": {"$in": ["open", "partially_fulfilled"]}
                },
                session=session
            )

            if not shelter_request:
                raise ClaimConflict("Shelter request not found or unavailable.")

            # Check how much of the request is still unallocated
            allocated = shelter_request.get("quantity_allocated", 0)

            remaining = (
                shelter_request["quantity_requested"] - allocated
            )

            if quantity > remaining:
                raise ClaimConflict(
                    "Requested quantity exceeds the remaining shelter need."
                )

            # Check that the collection point has this item
            inventory = db.inventory.find_one_and_update(
                {
                    "collection_point_id": collection_point_id,
                    "item_type": shelter_request["item_type"],
                    "available_quantity": {"$gte": quantity}
                },
                {
                    "$inc": {
                        "available_quantity": -quantity,
                        "reserved_quantity": quantity
                    }
                },
                session=session
            )

            if not inventory:
                raise ClaimConflict(
                    "Insufficient inventory at this collection point."
                )

            # Allocate this quantity to the shelter request.
            # The conditional filter protects against over-allocation.
            allocation_result = db.shelter_requests.update_one(
                {
                    "_id": request_id,
                    "status": {"$in": ["open", "partially_fulfilled"]},
                    "$expr": {
                        "$lte": [
                            {
                                "$add": [
                                    "$quantity_allocated",
                                    quantity
                                ]
                            },
                            "$quantity_requested"
                        ]
                    }
                },
                {
                    "$inc": {
                        "quantity_allocated": quantity
                    }
                },
                session=session
            )

            if allocation_result.modified_count != 1:
                raise ClaimConflict(
                    "Shelter request quantity is no longer available."
                )

            # Create the delivery record
            delivery = {
                "_id": delivery_id,
                "request_id": request_id,
                "collection_point_id": collection_point_id,
                "volunteer_id": volunteer_id,
                "item_type": shelter_request["item_type"],
                "quantity": quantity,
                "status": "claimed",
                "created_at": datetime.now(timezone.utc)
            }

            db.deliveries.insert_one(
                delivery,
                session=session
            )

            return True

        try:
            # Run all database operations in one transaction
            with db.client.start_session() as session:
                session.with_transaction(transaction_operation)

        except ClaimConflict as error:
            return jsonify({
                "message": str(error)
            }), 409

        except Exception as error:
            print("Delivery claim error:", error)

            return jsonify({
                "message": "Unable to claim delivery. Please try again."
            }), 500

        return jsonify({
            "message": "Delivery claimed successfully.",
            "delivery_id": str(delivery_id),
            "status": "claimed",
            "quantity": quantity
        }), 201



    # Volunteer picks up the items
    @deliveries.patch("/<delivery_id>/pickup")
    @jwt_required()
    @role_required(db, "volunteer")
    def pickup_delivery(delivery_id):

        try:
            delivery_id = ObjectId(delivery_id)
        except (InvalidId, TypeError):
            return jsonify({"message": "Invalid delivery ID"}), 400

        result = db.deliveries.update_one(
            {
                "_id": delivery_id,
                "volunteer_id": g.current_user["_id"],
                "status": "claimed"
            },
            {
                "$set": {
                    "status": "picked_up",
                    "picked_up_at": datetime.now(timezone.utc)
                }
            }
        )

        if result.modified_count != 1:
            return jsonify({
                "message": "Delivery not found or cannot be picked up."
            }), 409

        return jsonify({
            "message": "Items picked up successfully.",
            "status": "picked_up"
        }), 200

    
    @deliveries.patch("/<delivery_id>/cancel")
    @jwt_required()
    @role_required(db, "volunteer")
    def cancel_delivery(delivery_id):
        # Convert the URL ID into MongoDB's ObjectId.
        try:
            delivery_id = ObjectId(delivery_id)
        except (InvalidId, TypeError):
            return jsonify({"message": "Invalid delivery ID"}), 400

        volunteer_id = g.current_user["_id"]

        try:
            def transaction_operation(session):
                # 1. Find this volunteer's delivery.
                delivery = db.deliveries.find_one(
                    {
                        "_id": delivery_id,
                        "volunteer_id": volunteer_id,
                        "status": "claimed"
                    },
                    session=session
                )

                if not delivery:
                    raise ClaimConflict(
                        "Delivery not found, not yours, or no longer cancellable."
                    )

                quantity = delivery["quantity"]

                # 2. Return reserved stock to available stock.
                inventory_result = db.inventory.update_one(
                    {
                        "collection_point_id": delivery["collection_point_id"],
                        "item_type": delivery["item_type"],
                        "reserved_quantity": {"$gte": quantity}
                    },
                    {
                        "$inc": {
                            "reserved_quantity": -quantity,
                            "available_quantity": quantity
                        }
                    },
                    session=session
                )

                if inventory_result.modified_count != 1:
                    raise ClaimConflict("Could not release reserved inventory.")

                # 3. Find the associated shelter request.
                shelter_request = db.shelter_requests.find_one(
                    {"_id": delivery["request_id"]},
                    session=session
                )

                if not shelter_request:
                    raise ClaimConflict("Associated shelter request not found.")

                # 4. Reduce the quantity allocated to this request.
                fulfilled = shelter_request["quantity_fulfilled"]
                requested = shelter_request["quantity_requested"]

                if fulfilled >= requested:
                    new_status = "fulfilled"
                elif fulfilled > 0:
                    new_status = "partially_fulfilled"
                else:
                    new_status = "open"

                request_result = db.shelter_requests.update_one(
                    {
                        "_id": delivery["request_id"],
                        "quantity_allocated": {"$gte": quantity}
                    },
                    {
                        "$inc": {"quantity_allocated": -quantity},
                        "$set": {"status": new_status}
                    },
                    session=session
                )

                if request_result.modified_count != 1:
                    raise ClaimConflict("Could not update shelter request.")

                # 5. Mark the delivery as cancelled.
                delivery_result = db.deliveries.update_one(
                    {
                        "_id": delivery_id,
                        "volunteer_id": volunteer_id,
                        "status": "claimed"
                    },
                    {
                        "$set": {
                            "status": "cancelled",
                            "cancelled_at": datetime.now(timezone.utc)
                        }
                    },
                    session=session
                )

                if delivery_result.modified_count != 1:
                    raise ClaimConflict("Delivery could not be cancelled.")

                return {"message": "Delivery cancelled successfully."}

            with db.client.start_session() as session:
                result = session.with_transaction(transaction_operation)

            return jsonify(result), 200

        except ClaimConflict as error:
            return jsonify({"message": str(error)}), 409

        except Exception as error:
            print("Delivery cancellation error:", error)
            return jsonify({"message": "Could not cancel delivery."}), 500


        # Volunteer completes the delivery
    @deliveries.patch("/<delivery_id>/complete")
    @jwt_required()
    @role_required(db, "volunteer")
    def complete_delivery(delivery_id):
        try:
            delivery_id = ObjectId(delivery_id)
        except (InvalidId, TypeError):
            return jsonify({"message": "Invalid delivery ID"}), 400

        volunteer_id = g.current_user["_id"]

        try:
            def transaction_operation(session):
                delivery = db.deliveries.find_one(
                    {
                        "_id": delivery_id,
                        "volunteer_id": volunteer_id,
                        "status": "picked_up"
                    },
                    session=session
                )

                if not delivery:
                    raise ClaimConflict(
                        "Delivery not found, not yours, or not in picked_up status."
                    )

                quantity = delivery["quantity"]

                inventory_result = db.inventory.update_one(
                    {
                        "collection_point_id": delivery["collection_point_id"],
                        "item_type": delivery["item_type"],
                        "reserved_quantity": {"$gte": quantity}
                    },
                    {
                        "$inc": {
                            "reserved_quantity": -quantity,
                            "delivered_quantity": quantity
                        }
                    },
                    session=session
                )

                if inventory_result.modified_count != 1:
                    raise ClaimConflict("Could not update inventory delivery counts.")

                shelter_request = db.shelter_requests.find_one(
                    {"_id": delivery["request_id"]},
                    session=session
                )

                if not shelter_request:
                    raise ClaimConflict("Associated shelter request not found.")

                new_fulfilled = shelter_request.get("quantity_fulfilled", 0) + quantity
                if new_fulfilled > requested:
                    raise ClaimConflict(
                        "Delivered quantity exceeds the remaining shelter requirement."
                    )
                requested = shelter_request["quantity_requested"]

                new_status = (
                    "fulfilled"
                    if new_fulfilled == requested
                    else "partially_fulfilled"
                )

                request_result = db.shelter_requests.update_one(
                    {"_id": delivery["request_id"]},
                    {
                        "$inc": {"quantity_fulfilled": quantity},
                        "$set": {"status": new_status}
                    },
                    session=session
                )

                if request_result.modified_count != 1:
                    raise ClaimConflict("Could not update shelter request.")

                delivery_result = db.deliveries.update_one(
                    {
                        "_id": delivery_id,
                        "volunteer_id": volunteer_id,
                        "status": "picked_up"
                    },
                    {
                        "$set": {
                            "status": "delivered",
                            "delivered_at": datetime.now(timezone.utc)
                        }
                    },
                    session=session
                )

                if delivery_result.modified_count != 1:
                    raise ClaimConflict("Delivery could not be completed.")

                return {
                    "message": "Delivery completed successfully.",
                    "status": "delivered"
                }

            with db.client.start_session() as session:
                result = session.with_transaction(transaction_operation)

            return jsonify(result), 200

        except ClaimConflict as error:
            return jsonify({"message": str(error)}), 409

        except Exception as error:
            print("Delivery completion error:", error)
            return jsonify({"message": "Could not complete delivery."}), 500


    # Get all deliveries belonging to the logged-in volunteer
    @deliveries.get("/mine")
    @jwt_required()
    @role_required(db, "volunteer")
    def get_my_deliveries():

        volunteer_id = g.current_user["_id"]

        my_deliveries = db.deliveries.find(
            {"volunteer_id": volunteer_id}
        ).sort("created_at", -1)

        result = []

        for delivery in my_deliveries:
            result.append({
                "delivery_id": str(delivery["_id"]),
                "request_id": str(delivery["request_id"]),
                "collection_point_id": str(delivery["collection_point_id"]),
                "item_type": delivery["item_type"],
                "quantity": delivery["quantity"],
                "status": delivery["status"],
                "created_at": delivery["created_at"].isoformat(),
                "picked_up_at": (
                    delivery["picked_up_at"].isoformat()
                    if delivery.get("picked_up_at") else None
                ),
                "delivered_at": (
                    delivery["delivered_at"].isoformat()
                    if delivery.get("delivered_at") else None
                ),
                "cancelled_at": (
                    delivery["cancelled_at"].isoformat()
                    if delivery.get("cancelled_at") else None
                )
            })

        return jsonify({
            "count": len(result),
            "deliveries": result
        }), 200

    return deliveries