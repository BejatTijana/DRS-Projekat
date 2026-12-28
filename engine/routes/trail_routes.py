import json
from pathlib import Path
from flask import current_app

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.trail import Trail
from services.image_service import save_image

from services.popular_trails_service import (
    get_popular_trails,
    invalidate_popular_trails
)

from services.trail_service import (
    validate_trail,
    create_trail,
    update_trail,
    delete_trail
)


trail_bp = Blueprint(
    "trails",
    __name__,
    url_prefix="/api/trails"
)


@trail_bp.route("", methods=["POST"])
@jwt_required()
def add_trail():

    if current_user.role != "author":
        return jsonify({
            "message": "Author access required."
        }), 403

    if not request.files.get("image"):
        return jsonify({
            "message": "Trail image is required."
        }), 400

    try:
        data = json.loads(
            request.form.get("data", "")
        )

    except (ValueError, TypeError):
        return jsonify({
            "message": "Invalid request."
        }), 400

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    error = validate_trail(data)

    if error:
        return jsonify({
            "message": error
        }), 400

    image_path = None

    try:
        image_path = save_image(
            request.files.get("image"),
            "trails"
        )

        trail = create_trail(
            data,
            current_user.id,
            image_path
        )

    except ValueError as error:
        db.session.rollback()

        if image_path:
            (
                Path(current_app.root_path)
                / "uploads"
                / image_path
            ).unlink(missing_ok=True)

        return jsonify({
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()

        if image_path:
            (
                Path(current_app.root_path)
                / "uploads"
                / image_path
            ).unlink(missing_ok=True)

        raise

    return jsonify({
        "message": "Trail created successfully.",
        "trail": trail.to_dict()
    }), 201


@trail_bp.route("", methods=["GET"])
@jwt_required()
def get_trails():
    trails = Trail.query.order_by(
        Trail.created_at.desc()
    ).all()

    return jsonify([
        trail.to_dict()
        for trail in trails
    ]), 200


@trail_bp.route("/<int:trail_id>", methods=["GET"])
@jwt_required()
def get_trail(trail_id):
    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    return jsonify(trail.to_dict()), 200


@trail_bp.route("/<int:trail_id>", methods=["PUT"])
@jwt_required()
def edit_trail(trail_id):
    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if (
        current_user.role != "author"
        or trail.author_id != current_user.id
    ):
        return jsonify({
            "message": "You cannot edit this trail."
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "message": "Invalid request."
        }), 400

    try:
        trail = update_trail(trail, data)

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 400

    return jsonify({
        "message": "Trail updated successfully.",
        "trail": trail.to_dict()
    }), 200


@trail_bp.route("/<int:trail_id>", methods=["DELETE"])
@jwt_required()
def remove_trail(trail_id):
    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if (
        current_user.role != "author"
        or trail.author_id != current_user.id
    ):
        return jsonify({
            "message": "You cannot delete this trail."
        }), 403

    delete_trail(trail)

    return jsonify({
        "message": "Trail deleted successfully."
    }), 200


@trail_bp.route(
    "/<int:trail_id>/image",
    methods=["POST"]
)
@jwt_required()
def upload_trail_image(trail_id):

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if (
        current_user.role != "author"
        or trail.author_id != current_user.id
    ):
        return jsonify({
            "message": "Access denied."
        }), 403

    file = request.files.get("image")

    try:
        image_path = save_image(
            file,
            "trails"
        )

        trail.image = image_path
        
        db.session.commit()

        invalidate_popular_trails()

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 400

    return jsonify({
        "message": "Trail image uploaded successfully.",
        "trail": trail.to_dict()
    }), 200
@trail_bp.route("/popular", methods=["GET"])
@jwt_required()
def popular_trails():

    return jsonify(
        get_popular_trails()
    ), 200