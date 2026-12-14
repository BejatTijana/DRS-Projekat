from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.trail import Trail
from services.trail_service import (
    validate_trail,
    create_trail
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
            "message": "Only authors can create trails."
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    error = validate_trail(data)

    if error:
        return jsonify({
            "message": error
        }), 400

    trail = create_trail(
        data,
        current_user.id
    )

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

    return jsonify(
        trail.to_dict()
    ), 200