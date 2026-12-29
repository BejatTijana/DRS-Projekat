from flask import Blueprint, jsonify, current_app
from flask_jwt_extended import jwt_required

from extensions import db
from models.trail import Trail

from services.weather_service import (
    get_weather,
    WeatherUnavailableError
)


weather_bp = Blueprint(
    "weather",
    __name__,
    url_prefix="/api/trails"
)


@weather_bp.route(
    "/<int:trail_id>/weather",
    methods=["GET"]
)
@jwt_required()
def get_trail_weather(trail_id):

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    try:
        weather = get_weather(
            trail.latitude,
            trail.longitude
        )

    except ValueError:
        return jsonify({
            "available": False,
            "message": "Invalid trail coordinates."
        }), 400

    except WeatherUnavailableError as error:

        current_app.logger.warning(
            "Weather unavailable for trail %s: %s",
            trail_id,
            error
        )

        return jsonify({
            "available": False,
            "message": "Weather data is currently unavailable."
        }), 503

    return jsonify({
        "available": True,
        "trail_id": trail.id,
        "trail_name": trail.name,
        "highest_point_m": trail.highest_point_m,
        "weather": weather
    }), 200