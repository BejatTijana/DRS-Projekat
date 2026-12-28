import re

from datetime import date

from extensions import db
from models.user import User
from services.author_cache_service import invalidate_top_authors


ALLOWED_GENDERS = {"female", "male", "other"}

PROFILE_LIMITS = {
    "first_name": 100,
    "last_name": 100,
    "gender": 30,
    "country": 100,
    "street": 150,
    "street_number": 20
}


def validate_registration(data):

    required_fields = [
        "first_name",
        "last_name",
        "email",
        "password",
        "birth_date",
        "gender",
        "country",
        "street",
        "street_number"
    ]

    for field in required_fields:
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return f"Field '{field}' is required."

    email = data["email"].strip().lower()

    if len(email) > 255 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        return "Invalid email address."

    if not 8 <= len(data["password"]) <= 128:
        return "Password must contain 8 to 128 characters."

    if data["gender"].strip() not in ALLOWED_GENDERS:
        return "Invalid gender."

    try:
        birth_date = date.fromisoformat(data["birth_date"])

        if birth_date > date.today():
            return "Birth date cannot be in the future."

    except ValueError:
        return "Invalid birth date."

    for field, limit in PROFILE_LIMITS.items():
        if len(data[field].strip()) > limit:
            return f"Field '{field}' is too long."

    return None


def create_user(data):

    user = User(
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        email=data["email"].strip().lower(),
        birth_date=date.fromisoformat(data["birth_date"]),
        gender=data["gender"].strip(),
        country=data["country"].strip(),
        street=data["street"].strip(),
        street_number=data["street_number"].strip(),
        role="hiker"
    )

    user.set_password(data["password"])

    db.session.add(user)
    db.session.commit()

    return user


def update_user(user, data):

    allowed_fields = set(PROFILE_LIMITS) | {
        "email", "birth_date"
    }

    if set(data) - allowed_fields:
        raise ValueError("Invalid profile fields.")

    updates = {}

    for field, limit in PROFILE_LIMITS.items():
        if field in data:
            value = data[field]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid field: {field}")

            if len(value.strip()) > limit:
                raise ValueError(f"Field '{field}' is too long.")

            updates[field] = value.strip()

    if "gender" in updates:
        if updates["gender"] not in ALLOWED_GENDERS:
            raise ValueError("Invalid gender.")

    if "email" in data:
        if not isinstance(data["email"], str):
            raise ValueError("Invalid email address.")

        email = data["email"].strip().lower()

        if len(email) > 255 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            raise ValueError("Invalid email address.")

        updates["email"] = email

    if "birth_date" in data:
        try:
            birth_date = date.fromisoformat(data["birth_date"])
        except (ValueError, TypeError):
            raise ValueError("Invalid birth date.")

        if birth_date > date.today():
            raise ValueError("Birth date cannot be in the future.")

        updates["birth_date"] = birth_date

    for field, value in updates.items():
        setattr(user, field, value)

    db.session.commit()

    if user.role == "author":
        invalidate_top_authors()

    return user