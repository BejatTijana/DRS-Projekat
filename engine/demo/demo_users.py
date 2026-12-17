from datetime import date

from extensions import db
from models.user import User


DEMO_PASSWORD = "Demo123!"

DEMO_USERS = [
    {
        "first_name": "Marko",
        "last_name": "Markovic",
        "email": "demo-admin@example.com",
        "gender": "male",
        "role": "admin",
    },
    {
        "first_name": "Nikola",
        "last_name": "Petrovic",
        "email": "demo-author1@example.com",
        "gender": "male",
        "role": "author",
    },
    {
        "first_name": "Milica",
        "last_name": "Jovanovic",
        "email": "demo-author2@example.com",
        "gender": "female",
        "role": "author",
    },
    {
        "first_name": "Ana",
        "last_name": "Savic",
        "email": "demo-hiker1@example.com",
        "gender": "female",
        "role": "hiker",
    },
    {
        "first_name": "Luka",
        "last_name": "Ilic",
        "email": "demo-hiker2@example.com",
        "gender": "male",
        "role": "hiker",
    },
]


def seed_users():
    users = {}

    for index, data in enumerate(DEMO_USERS, start=1):
        user = User.query.filter_by(
            email=data["email"]
        ).first()

        if user is None:
            user = User(
                first_name=data["first_name"],
                last_name=data["last_name"],
                email=data["email"],
                birth_date=date(2001, 5, index),
                gender=data["gender"],
                country="Srbija",
                street="Dunavska",
                street_number=str(index * 5),
                role=data["role"],
            )

            user.set_password(DEMO_PASSWORD)

            db.session.add(user)
            db.session.flush()

            print(f"[CREATED] {user.email}")

        else:
            print(f"[EXISTS] {user.email}")

        users[data["email"]] = user

    return users