from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError

from extensions import db
from models.user import User

from services.user_service import (
    validate_registration,
    create_user
)


user_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/api"
)


@user_bp.route("/auth/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    error = validate_registration(data)

    if error:
        return jsonify({
            "message": error
        }), 400

    email = data["email"].strip().lower()

    existing_user = User.query.filter_by(
        email=email
    ).first()

    if existing_user:
        return jsonify({
            "message": "Email is already registered."
        }), 409

    try:
        user = create_user(data)

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "message": "Registration conflict."
        }), 409

    return jsonify({
        "message": "Registration successful.",
        "user": user.to_dict()
    }), 201