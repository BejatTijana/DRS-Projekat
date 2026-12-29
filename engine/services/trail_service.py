import math
import re

from extensions import db
from models.trail import Trail

from services.popular_trails_service import invalidate_popular_trails
from services.author_cache_service import invalidate_top_authors


TEXT_FIELDS = {
    "name": 150,
    "mountain_massif": 150,
    "trail_type": 50,
    "recommended_season": 100,
    "departure_time": 20,
    "difficulty": 20,
    "equipment": 5000,
    "route_description": 10000
}


NUMERIC_FIELDS = {
    "distance_km": (0.001, None, False),
    "elevation_gain_m": (0, None, True),
    "highest_point_m": (None, None, True),
    "latitude": (-90, 90, False),
    "longitude": (-180, 180, False),
    "estimated_duration_minutes": (1, None, True),
    "recommended_group_size": (1, None, True)
}


BOOLEAN_FIELDS = (
    "is_marked",
    "has_water_source",
    "has_mountain_hut",
    "child_friendly",
    "pets_allowed"
)


ALLOWED_TRAIL_TYPES = {
    "circular",
    "one-way",
    "summit",
    "ridge",
    "riverside",
    "other"
}


ALLOWED_FIELDS = (
    set(TEXT_FIELDS)
    | set(NUMERIC_FIELDS)
    | set(BOOLEAN_FIELDS)
)


def validate_trail(data):

    if not isinstance(data, dict):
        return "Invalid trail data."

    if set(data) - ALLOWED_FIELDS:
        return "Invalid trail fields."

    for field, max_length in TEXT_FIELDS.items():

        value = data.get(field)

        if not isinstance(value, str):
            return f"{field} is required."

        if not value.strip():
            return f"{field} is required."

        if len(value.strip()) > max_length:
            return f"{field} is too long."

    if data["trail_type"].strip() not in ALLOWED_TRAIL_TYPES:
        return "Invalid trail type."

    if data["difficulty"].strip() not in (
        "easy",
        "medium",
        "demanding"
    ):
        return "Invalid difficulty."

    if not re.fullmatch(
        r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",
        data["departure_time"].strip()
    ):
        return "Invalid departure time. Use HH:MM."

    for field, rules in NUMERIC_FIELDS.items():

        minimum, maximum, integer_only = rules

        value = data.get(field)

        if type(value) not in (int, float):
            return f"{field} must be a number."

        if integer_only:

            if type(value) is not int:
                return f"{field} must be an integer."

            if not -2147483648 <= value <= 2147483647:
                return f"{field} is out of range."

        try:
            if not math.isfinite(value):
                return f"{field} must be finite."
        except OverflowError:
            return f"{field} is out of range."

        if minimum is not None and value < minimum:
            return f"{field} must be at least {minimum}."

        if maximum is not None and value > maximum:
            return f"{field} must be at most {maximum}."

    for field in BOOLEAN_FIELDS:

        if field in data and type(data[field]) is not bool:
            return f"{field} must be a boolean."

    return None


def create_trail(data, author_id, image_path):

    if not image_path:
        raise ValueError("Trail image is required.")

    values = {
        field: data[field].strip()
        for field in TEXT_FIELDS
    }

    values.update({
        field: data[field]
        for field in NUMERIC_FIELDS
    })

    values.update({
        field: data.get(field, False)
        for field in BOOLEAN_FIELDS
    })

    trail = Trail(
        author_id=author_id,
        image=image_path,
        **values
    )

    db.session.add(trail)
    db.session.commit()

    invalidate_popular_trails()
    invalidate_top_authors()

    return trail


def update_trail(trail, data):

    if not isinstance(data, dict) or not data:
        raise ValueError("Invalid trail data.")

    if set(data) - ALLOWED_FIELDS:
        raise ValueError("Invalid trail fields.")

    merged_data = {
        field: getattr(trail, field)
        for field in ALLOWED_FIELDS
    }

    merged_data.update(data)

    error = validate_trail(merged_data)

    if error:
        raise ValueError(error)

    for field, value in data.items():

        if field in TEXT_FIELDS:
            value = value.strip()

        setattr(trail, field, value)

    db.session.commit()

    invalidate_popular_trails()
    invalidate_top_authors()

    return trail


def delete_trail(trail):

    db.session.delete(trail)
    db.session.commit()

    invalidate_popular_trails()
    invalidate_top_authors()