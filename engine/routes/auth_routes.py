from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt,
    get_jwt_identity
)

from models.user import User

from services.auth_service import (
    is_account_locked,
    register_failed_attempt,
    clear_failed_attempts,
    get_lockout_remaining,
    MAX_LOGIN_ATTEMPTS,
    revoke_token
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


def locked_response(email):
    return jsonify({
        "message": "Too many failed login attempts.",
        "retry_after": get_lockout_remaining(email)
    }), 429


# Login
@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "message": "Email and password are required."
        }), 400

    email = email.strip().lower()

    if not email or not password:
        return jsonify({
            "message": "Email and password are required."
        }), 400

    if is_account_locked(email):
        return locked_response(email)

    user = User.query.filter_by(email=email).first()

    if user is None or not user.check_password(password):

        attempts = register_failed_attempt(email)

        if attempts >= MAX_LOGIN_ATTEMPTS:
            return locked_response(email)

        return jsonify({
            "message": "Invalid email or password."
        }), 401

    clear_failed_attempts(email)

    access_token = create_access_token(
        identity=str(user.id)
    )

    return jsonify({
        "message": "Login successful.",
        "access_token": access_token,
        "user": user.to_dict()
    }), 200


# Logout
@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():

    token = get_jwt()

    revoke_token(
        token["jti"],
        token["exp"]
    )

    return jsonify({
        "message": "Logout successful."
    }), 200


# Verify JWT token
@auth_bp.route("/verify", methods=["GET"])
@jwt_required()
def verify_token():

    user_id = get_jwt_identity()

    return jsonify({
        "message": "Token is valid.",
        "user_id": user_id
    }), 200