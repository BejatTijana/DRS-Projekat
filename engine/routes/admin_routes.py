from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from services.admin_service import create_role_request


admin_bp = Blueprint(
    "administration",
    __name__,
    url_prefix="/api"
)


@admin_bp.route("/role-requests", methods=["POST"])
@jwt_required()
def submit_role_request():

    if current_user.role != "hiker":
        return jsonify({
            "message": "Only hikers can request the author role."
        }), 403

    try:
        role_request = create_role_request(current_user)

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 409

    return jsonify({
        "message": "Role request submitted successfully.",
        "request": role_request.to_dict()
    }), 201