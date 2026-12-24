import math

from datetime import date

from extensions import db
from models.trail_crossing import TrailCrossing


ALLOWED_WEATHER = (
    "sunny",
    "cloudy",
    "rain",
    "snow",
    "fog"
)

CROSSING_FIELDS = (
    "crossing_date",
    "duration_minutes",
    "distance_km",
    "weather"
)


def validate_crossing(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid request.")

    if set(data) - set(CROSSING_FIELDS):
        raise ValueError("Unknown crossing fields.")

    crossing_date = data.get("crossing_date")

    if not isinstance(crossing_date, str):
        raise ValueError("Invalid crossing date.")

    try:
        parsed_date = date.fromisoformat(crossing_date)
    except ValueError:
        raise ValueError("Invalid crossing date.")

    if parsed_date > date.today():
        raise ValueError("Crossing date cannot be in the future.")

    duration = data.get("duration_minutes")

    if (
        type(duration) is not int
        or duration <= 0
        or duration > 2147483647
    ):
        raise ValueError("Invalid crossing duration.")

    distance = data.get("distance_km")

    if (
        type(distance) not in (int, float)
        or distance <= 0
        or distance > 1000000
        or not math.isfinite(distance)
    ):
        raise ValueError("Invalid crossing distance.")

    weather = data.get("weather")

    if weather not in ALLOWED_WEATHER:
        raise ValueError("Invalid weather conditions.")

    return {
        "crossing_date": parsed_date,
        "duration_minutes": duration,
        "distance_km": float(distance),
        "weather": weather
    }


def create_crossing(data, user_id, trail_id, image=None):

    validated_data = validate_crossing(data)

    crossing = TrailCrossing(
        user_id=user_id,
        trail_id=trail_id,
        image=image,
        **validated_data
    )

    db.session.add(crossing)
    db.session.commit()

    return crossing


def update_crossing(crossing, data):

    if not isinstance(data, dict) or not data:
        raise ValueError("Invalid request.")

    current_data = {
        "crossing_date": crossing.crossing_date.isoformat(),
        "duration_minutes": crossing.duration_minutes,
        "distance_km": crossing.distance_km,
        "weather": crossing.weather
    }

    current_data.update(data)

    validated_data = validate_crossing(current_data)

    for field, value in validated_data.items():
        setattr(crossing, field, value)

    db.session.commit()

    return crossing


def delete_crossing(crossing):

    db.session.delete(crossing)
    db.session.commit()


def get_user_crossings(user_id):

    return TrailCrossing.query.filter_by(
        user_id=user_id
    ).order_by(
        TrailCrossing.crossing_date.desc(),
        TrailCrossing.id.desc()
    ).all()


def get_trail_crossings(trail_id):

    return TrailCrossing.query.filter_by(
        trail_id=trail_id
    ).order_by(
        TrailCrossing.crossing_date.desc(),
        TrailCrossing.id.desc()
    ).all()


def get_fastest_crossing(trail_id):

    return TrailCrossing.query.filter_by(
        trail_id=trail_id
    ).order_by(
        TrailCrossing.duration_minutes.asc(),
        TrailCrossing.crossing_date.asc(),
        TrailCrossing.id.asc()
    ).first()