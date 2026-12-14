from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user
from sqlalchemy.exc import IntegrityError

from extensions import db
from models.user import User
from services.user_service import (
    validate_registration,
    create_user,
    update_user
)
from services.image_service import save_image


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


@user_bp.route("/users/me", methods=["GET"])
@jwt_required()
def get_profile():
    return jsonify(
        current_user.to_dict()
    ), 200


@user_bp.route("/users/me", methods=["PUT"])
@jwt_required()
def edit_profile():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "message": "Invalid request."
        }), 400

    try:
        user = update_user(current_user, data)

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 400

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "message": "Email is already registered."
        }), 409

    return jsonify({
        "message": "Profile updated successfully.",
        "user": user.to_dict()
    }), 200

@user_bp.route("/users/me/image", methods=["POST"])
@jwt_required()
def upload_profile_image():
    file = request.files.get("image")

    try:
        image_path = save_image(file, "profiles")

        current_user.profile_image = image_path

        db.session.commit()

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 400

    return jsonify({
        "message": "Profile image uploaded successfully.",
        "user": current_user.to_dict()
    }), 200