import json

from pathlib import Path

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.trail import Trail
from models.trail_crossing import TrailCrossing

from services.image_service import save_image

from services.crossing_notification_service import (
    notify_crossing_followers
)

from services.crossing_service import (
    validate_crossing,
    create_crossing,
    update_crossing,
    delete_crossing,
    get_user_crossings,
    get_trail_crossings,
    get_fastest_crossing
)


crossing_bp = Blueprint(
    "crossings",
    __name__,
    url_prefix="/api"
)


def remove_image(image_path):

    if image_path:
        try:
            (
                Path(current_app.root_path)
                / "uploads"
                / image_path
            ).unlink(missing_ok=True)

        except OSError:
            current_app.logger.exception(
                "Failed to remove crossing image."
            )


@crossing_bp.route(
    "/trails/<int:trail_id>/crossings",
    methods=["POST"]
)
@jwt_required()
def add_crossing(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    image_path = None

    try:
        if request.mimetype == "multipart/form-data":

            data = json.loads(
                request.form.get("data", "")
            )

        else:
            data = request.get_json(silent=True)

        validate_crossing(data)

        file = request.files.get("image")

        if file and file.filename:
            image_path = save_image(
                file,
                "crossings"
            )

        crossing = create_crossing(
            data,
            current_user.id,
            trail_id,
            image_path
        )

    except ValueError as error:
        db.session.rollback()

        remove_image(image_path)

        return jsonify({
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()

        remove_image(image_path)

        raise

    try:
        notify_crossing_followers(crossing)

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Crossing saved, but notifications failed."
        )

    return jsonify({
        "message": "Crossing added successfully.",
        "crossing": crossing.to_dict()
    }), 201


@crossing_bp.route(
    "/users/me/crossings",
    methods=["GET"]
)
@jwt_required()
def get_my_crossings():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    crossings = get_user_crossings(
        current_user.id
    )

    return jsonify([
        crossing.to_dict()
        for crossing in crossings
    ]), 200


@crossing_bp.route(
    "/trails/<int:trail_id>/crossings",
    methods=["GET"]
)
@jwt_required()
def list_trail_crossings(trail_id):

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    crossings = get_trail_crossings(trail_id)

    fastest = get_fastest_crossing(trail_id)

    return jsonify({
        "crossings": [
            crossing.to_dict()
            for crossing in crossings
        ],
        "count": len(crossings),
        "fastest_crossing":
            fastest.to_dict() if fastest else None
    }), 200


@crossing_bp.route(
    "/crossings/<int:crossing_id>",
    methods=["PUT"]
)
@jwt_required()
def edit_crossing(crossing_id):

    crossing = db.session.get(
        TrailCrossing,
        crossing_id
    )

    if crossing is None:
        return jsonify({
            "message": "Crossing not found."
        }), 404

    if (
        current_user.role not in ("hiker", "author")
        or crossing.user_id != current_user.id
    ):
        return jsonify({
            "message": "You cannot edit this crossing."
        }), 403

    data = request.get_json(silent=True)

    try:
        crossing = update_crossing(
            crossing,
            data
        )

    except ValueError as error:
        db.session.rollback()

        return jsonify({
            "message": str(error)
        }), 400

    return jsonify({
        "message": "Crossing updated successfully.",
        "crossing": crossing.to_dict()
    }), 200


@crossing_bp.route(
    "/crossings/<int:crossing_id>",
    methods=["DELETE"]
)
@jwt_required()
def remove_crossing(crossing_id):

    crossing = db.session.get(
        TrailCrossing,
        crossing_id
    )

    if crossing is None:
        return jsonify({
            "message": "Crossing not found."
        }), 404

    if (
        current_user.role not in ("hiker", "author")
        or crossing.user_id != current_user.id
    ):
        return jsonify({
            "message": "You cannot delete this crossing."
        }), 403

    image_path = crossing.image

    delete_crossing(crossing)

    remove_image(image_path)

    return jsonify({
        "message": "Crossing deleted successfully."
    }), 200


@crossing_bp.route(
    "/crossings/<int:crossing_id>/image",
    methods=["POST"]
)
@jwt_required()
def upload_crossing_image(crossing_id):

    crossing = db.session.get(
        TrailCrossing,
        crossing_id
    )

    if crossing is None:
        return jsonify({
            "message": "Crossing not found."
        }), 404

    if (
        current_user.role not in ("hiker", "author")
        or crossing.user_id != current_user.id
    ):
        return jsonify({
            "message": "Access denied."
        }), 403

    old_image = crossing.image
    new_image = None

    try:
        new_image = save_image(
            request.files.get("image"),
            "crossings"
        )

        crossing.image = new_image

        db.session.commit()

    except ValueError as error:
        db.session.rollback()

        remove_image(new_image)

        return jsonify({
            "message": str(error)
        }), 400

    except Exception:
        db.session.rollback()

        remove_image(new_image)

        raise

    remove_image(old_image)

    return jsonify({
        "message": "Crossing image uploaded successfully.",
        "crossing": crossing.to_dict()
    }), 200