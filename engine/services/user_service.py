import re

from datetime import date

from extensions import db
from models.user import User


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

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Invalid email address."

    if len(data["password"]) < 8:
        return "Password must contain at least 8 characters."

    try:
        birth_date = date.fromisoformat(data["birth_date"])

        if birth_date > date.today():
            return "Birth date cannot be in the future."

    except ValueError:
        return "Invalid birth date."

    limits = {
        "first_name": 100,
        "last_name": 100,
        "email": 255,
        "gender": 30,
        "country": 100,
        "street": 150,
        "street_number": 20
    }

    for field, limit in limits.items():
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