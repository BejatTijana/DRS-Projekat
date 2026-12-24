from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, current_user
from sqlalchemy.dialects.postgresql import insert

from extensions import db
from models.trail import Trail
from models.trail_follow import TrailFollow


follow_bp = Blueprint(
    "following",
    __name__,
    url_prefix="/api"
)


@follow_bp.route(
    "/trails/<int:trail_id>/follow",
    methods=["POST"]
)
@jwt_required()
def follow_trail(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    statement = insert(TrailFollow).values(
        user_id=current_user.id,
        trail_id=trail_id
    )

    statement = statement.on_conflict_do_nothing(
        index_elements=["user_id", "trail_id"]
    )

    db.session.execute(statement)
    db.session.commit()

    return jsonify({
        "message": "Trail followed successfully.",
        "following": True
    }), 200


@follow_bp.route(
    "/trails/<int:trail_id>/follow",
    methods=["DELETE"]
)
@jwt_required()
def unfollow_trail(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    follow = TrailFollow.query.filter_by(
        user_id=current_user.id,
        trail_id=trail_id
    ).first()

    if follow is None:
        return jsonify({
            "message": "Follow not found."
        }), 404

    db.session.delete(follow)
    db.session.commit()

    return jsonify({
        "message": "Trail unfollowed successfully.",
        "following": False
    }), 200


@follow_bp.route(
    "/trails/<int:trail_id>/follow",
    methods=["GET"]
)
@jwt_required()
def get_follow_status(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    follow = TrailFollow.query.filter_by(
        user_id=current_user.id,
        trail_id=trail_id
    ).first()

    return jsonify({
        "following": follow is not None
    }), 200


@follow_bp.route(
    "/users/me/following",
    methods=["GET"]
)
@jwt_required()
def get_followed_trails():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    trails = Trail.query.join(
        TrailFollow,
        TrailFollow.trail_id == Trail.id
    ).filter(
        TrailFollow.user_id == current_user.id
    ).order_by(
        TrailFollow.created_at.desc()
    ).all()

    return jsonify([
        trail.to_dict()
        for trail in trails
    ]), 200