from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from services.admin_service import create_role_request

from models.user import User
from models.role_request import RoleRequest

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

@admin_bp.route("/admin/users", methods=["GET"])
@jwt_required()
def get_users():

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    users = User.query.order_by(User.id).all()

    return jsonify([
        user.to_dict()
        for user in users
    ]), 200

@admin_bp.route("/admin/role-requests", methods=["GET"])
@jwt_required()
def get_role_requests():

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    role_requests = RoleRequest.query.order_by(
        RoleRequest.created_at.desc()
    ).all()

    return jsonify([
        role_request.to_dict()
        for role_request in role_requests
    ]), 200