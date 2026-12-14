import math

from extensions import db
from models.trail import Trail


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

BOOLEAN_FIELDS = [
    "is_marked",
    "has_water_source",
    "has_mountain_hut",
    "child_friendly",
    "pets_allowed"
]


def validate_trail(data):
    for field, limit in TEXT_FIELDS.items():
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return f"Field '{field}' is required."

        if len(value.strip()) > limit:
            return f"Field '{field}' is too long."

    for field, rules in NUMERIC_FIELDS.items():
        minimum, maximum, integer_only = rules
        value = data.get(field)

        if type(value) not in (int, float):
            return f"Invalid numeric field: {field}"

        try:
            if not math.isfinite(value):
                return f"Invalid numeric field: {field}"
        except OverflowError:
            return f"Invalid numeric field: {field}"

        if integer_only:
            if type(value) is not int:
                return f"Field '{field}' must be an integer."

            if not -2147483648 <= value <= 2147483647:
                return f"Field '{field}' is out of range."

        if minimum is not None and value < minimum:
            return f"Field '{field}' is too small."

        if maximum is not None and value > maximum:
            return f"Field '{field}' is too large."

    if data["difficulty"].strip() not in (
        "easy",
        "medium",
        "demanding"
    ):
        return "Invalid difficulty."

    for field in BOOLEAN_FIELDS:
        if field in data and type(data[field]) is not bool:
            return f"Field '{field}' must be boolean."

    return None


def create_trail(data, author_id):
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
        **values
    )

    db.session.add(trail)
    db.session.commit()

    return trail


def update_trail(trail, data):
    allowed_fields = (
        set(TEXT_FIELDS)
        | set(NUMERIC_FIELDS)
        | set(BOOLEAN_FIELDS)
    )

    if set(data) - allowed_fields:
        raise ValueError("Invalid trail fields.")

    merged_data = {
        field: getattr(trail, field)
        for field in allowed_fields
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

    return trail


def delete_trail(trail):
    db.session.delete(trail)
    db.session.commit()