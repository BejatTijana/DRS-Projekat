from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user
from sqlalchemy.dialects.postgresql import insert

from extensions import db
from models.trail import Trail
from models.rating import Rating
from models.favorite import Favorite
from services.author_cache_service import invalidate_top_authors

from services.popular_trails_service import (
    invalidate_popular_trails
)

interaction_bp = Blueprint(
    "interactions",
    __name__,
    url_prefix="/api"
)


@interaction_bp.route(
    "/trails/<int:trail_id>/ratings",
    methods=["POST"]
)
@jwt_required()
def rate_trail(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Only hikers and authors can rate trails."
        }), 403

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if trail.author_id == current_user.id:
        return jsonify({
            "message": "You cannot rate your own trail."
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    value = data.get("value")

    if type(value) is not int or not 1 <= value <= 5:
        return jsonify({
            "message": "Rating must be between 1 and 5."
        }), 400

    statement = insert(Rating).values(
        user_id=current_user.id,
        trail_id=trail_id,
        value=value
    )

    statement = statement.on_conflict_do_update(
        index_elements=["user_id", "trail_id"],
        set_={"value": value}
    )

    db.session.execute(statement)
    db.session.commit()
    invalidate_popular_trails()

    invalidate_top_authors()

    return jsonify({
        "message": "Rating saved successfully."
    }), 200


@interaction_bp.route(
    "/trails/<int:trail_id>/ratings",
    methods=["GET"]
)
@jwt_required()
def get_ratings(trail_id):

    if db.session.get(Trail, trail_id) is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    ratings = Rating.query.filter_by(
        trail_id=trail_id
    ).all()

    average = (
        sum(r.value for r in ratings) / len(ratings)
        if ratings else 0
    )

    return jsonify({
        "average": round(average, 2),
        "count": len(ratings),
        "ratings": [r.to_dict() for r in ratings]
    }), 200


@interaction_bp.route(
    "/trails/<int:trail_id>/favorite",
    methods=["POST"]
)
@jwt_required()
def add_favorite(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Only hikers and authors can add favorites."
        }), 403

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if trail.author_id == current_user.id:
        return jsonify({
            "message": "You cannot favorite your own trail."
        }), 403

    statement = insert(Favorite).values(
        user_id=current_user.id,
        trail_id=trail_id
    )

    statement = statement.on_conflict_do_nothing(
        index_elements=["user_id", "trail_id"]
    )

    db.session.execute(statement)
    db.session.commit()
    invalidate_popular_trails()

    return jsonify({
        "message": "Trail added to favorites."
    }), 200


@interaction_bp.route(
    "/trails/<int:trail_id>/favorite",
    methods=["DELETE"]
)
@jwt_required()
def remove_favorite(trail_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    favorite = Favorite.query.filter_by(
        user_id=current_user.id,
        trail_id=trail_id
    ).first()

    if favorite is None:
        return jsonify({
            "message": "Favorite not found."
        }), 404

    db.session.delete(favorite)
    db.session.commit()
    invalidate_popular_trails()

    return jsonify({
        "message": "Trail removed from favorites."
    }), 200


@interaction_bp.route(
    "/users/me/favorites",
    methods=["GET"]
)
@jwt_required()
def get_favorites():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    trails = Trail.query.join(
        Favorite,
        Favorite.trail_id == Trail.id
    ).filter(
        Favorite.user_id == current_user.id
    ).all()

    return jsonify([
        trail.to_dict()
        for trail in trails
    ]), 200