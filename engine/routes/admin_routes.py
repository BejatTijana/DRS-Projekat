import subprocess
import sys

from io import BytesIO
from pathlib import Path

from flask import send_file, current_app
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.user import User
from models.role_request import RoleRequest

from services.admin_service import (
    create_role_request,
    review_role_request,
    delete_user_account,
    get_admin_statistics
)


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


@admin_bp.route(
    "/admin/role-requests",
    methods=["GET"]
)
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


@admin_bp.route(
    "/admin/role-requests/<int:request_id>/approve",
    methods=["POST"]
)
@jwt_required()
def approve_request(request_id):

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    try:
        role_request = review_role_request(
            request_id,
            current_user.id,
            approved=True
        )

    except LookupError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 404

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 409

    return jsonify({
        "message": "Role request approved.",
        "request": role_request.to_dict()
    }), 200


@admin_bp.route(
    "/admin/role-requests/<int:request_id>/reject",
    methods=["POST"]
)
@jwt_required()
def reject_request(request_id):

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    reason = data.get("reason")

    if (
        not isinstance(reason, str)
        or not reason.strip()
        or len(reason.strip()) > 2000
    ):
        return jsonify({
            "message": "A valid rejection reason is required."
        }), 400

    try:
        role_request = review_role_request(
            request_id,
            current_user.id,
            approved=False,
            reason=reason
        )

    except LookupError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 404

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 409

    return jsonify({
        "message": "Role request rejected.",
        "request": role_request.to_dict()
    }), 200

@admin_bp.route(
    "/admin/users/<int:user_id>",
    methods=["DELETE"]
)
@jwt_required()
def delete_user(user_id):

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    try:
        delete_user_account(
            user_id,
            current_user.id
        )

    except LookupError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 404

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 403

    return jsonify({
        "message": "User deleted successfully."
    }), 200

@admin_bp.route("/admin/statistics", methods=["GET"])
@jwt_required()
def get_statistics():

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    statistics = get_admin_statistics()

    return jsonify(statistics), 200

@admin_bp.route(
    "/admin/report",
    methods=["GET"]
)
@jwt_required()
def download_report():

    if current_user.role != "admin":
        return jsonify({
            "message": "Administrator access required."
        }), 403

    worker_path = (
        Path(__file__).resolve().parents[1]
        / "report_worker.py"
    )

    try:
        result = subprocess.run(
            [
                sys.executable,
                str(worker_path)
            ],
            capture_output=True,
            timeout=30,
            check=True
        )

        if not result.stdout.startswith(b"%PDF"):
            raise ValueError(
                "Invalid PDF output."
            )

    except (
        subprocess.SubprocessError,
        OSError,
        ValueError
    ):
        current_app.logger.exception(
            "PDF report generation failed."
        )

        return jsonify({
            "message": "Report generation failed."
        }), 503

    return send_file(
        BytesIO(result.stdout),
        mimetype="application/pdf",
        as_attachment=True,
        download_name="TRAG-izvjestaj.pdf"
    )