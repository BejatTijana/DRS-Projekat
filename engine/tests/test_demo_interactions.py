from datetime import date
from uuid import uuid4

import pytest

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.rating import Rating
from models.favorite import Favorite

from demo.demo_interactions import (
    get_available_trails,
    add_demo_rating,
    add_demo_favorite,
    seed_ratings,
    seed_favorites,
    seed_interactions,
)


def create_test_user(role):

    user = User(
        first_name="Demo",
        last_name="Test",
        email=f"demo-test-{uuid4().hex}@example.com",
        birth_date=date(2001, 5, 10),
        gender="female",
        country="Srbija",
        street="Testna",
        street_number="10",
        role=role,
    )

    user.set_password("Test123!")

    db.session.add(user)
    db.session.flush()

    return user


def create_test_trail(author, name):

    trail = Trail(
        author_id=author.id,
        name=name,
        mountain_massif="Fruska gora",
        trail_type="circular",
        distance_km=12.5,
        elevation_gain_m=450,
        highest_point_m=539,
        latitude=45.15,
        longitude=19.75,
        recommended_season="Spring",
        departure_time="08:00",
        estimated_duration_minutes=240,
        difficulty="medium",
        recommended_group_size=5,
        equipment="Hiking shoes",
        route_description="Test route",
        is_marked=True,
        has_water_source=True,
        has_mountain_hut=False,
        child_friendly=False,
        pets_allowed=True,
    )

    db.session.add(trail)
    db.session.flush()

    return trail


@pytest.fixture
def demo_data():

    with app.app_context():

        try:

            author = create_test_user("author")
            hiker1 = create_test_user("hiker")
            hiker2 = create_test_user("hiker")
            admin = create_test_user("admin")

            trails = [
                create_test_trail(
                    author,
                    f"Demo test trail {index}",
                )
                for index in range(6)
            ]

            users = {
                "demo-hiker1@example.com": hiker1,
                "demo-hiker2@example.com": hiker2,
            }

            yield {
                "author": author,
                "hiker1": hiker1,
                "hiker2": hiker2,
                "admin": admin,
                "trails": trails,
                "users": users,
            }

        finally:

            db.session.rollback()


def test_available_trails(demo_data):

    result = get_available_trails(
        demo_data["hiker1"],
        demo_data["trails"],
    )

    assert len(result) == 6


def test_own_trails_excluded(demo_data):

    result = get_available_trails(
        demo_data["author"],
        demo_data["trails"],
    )

    assert result == []


def test_add_rating(demo_data):

    user = demo_data["hiker1"]
    trail = demo_data["trails"][0]

    assert add_demo_rating(user, trail, 5)

    rating = Rating.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    assert rating.value == 5


def test_duplicate_rating(demo_data):

    user = demo_data["hiker1"]
    trail = demo_data["trails"][0]

    assert add_demo_rating(user, trail, 5)
    assert not add_demo_rating(user, trail, 4)

    assert Rating.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).count() == 1


def test_existing_rating_preserved(demo_data):

    user = demo_data["hiker1"]
    trail = demo_data["trails"][0]

    add_demo_rating(user, trail, 4)
    add_demo_rating(user, trail, 5)

    rating = Rating.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    assert rating.value == 4


@pytest.mark.parametrize(
    "value",
    [0, 6, -1, 2.5, "5", True, None],
)
def test_invalid_rating(demo_data, value):

    with pytest.raises(ValueError):

        add_demo_rating(
            demo_data["hiker1"],
            demo_data["trails"][0],
            value,
        )


def test_author_cannot_rate_own_trail(demo_data):

    assert not add_demo_rating(
        demo_data["author"],
        demo_data["trails"][0],
        5,
    )


def test_admin_cannot_rate(demo_data):

    assert not add_demo_rating(
        demo_data["admin"],
        demo_data["trails"][0],
        5,
    )


def test_add_favorite(demo_data):

    user = demo_data["hiker1"]
    trail = demo_data["trails"][0]

    assert add_demo_favorite(user, trail)

    assert Favorite.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).count() == 1


def test_duplicate_favorite(demo_data):

    user = demo_data["hiker1"]
    trail = demo_data["trails"][0]

    assert add_demo_favorite(user, trail)
    assert not add_demo_favorite(user, trail)

    assert Favorite.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).count() == 1


def test_author_cannot_favorite_own_trail(demo_data):

    assert not add_demo_favorite(
        demo_data["author"],
        demo_data["trails"][0],
    )


def test_admin_cannot_add_favorite(demo_data):

    assert not add_demo_favorite(
        demo_data["admin"],
        demo_data["trails"][0],
    )


def test_seed_ratings(demo_data):

    created = seed_ratings(
        demo_data["users"],
        demo_data["trails"],
    )

    assert created == 12


def test_seed_favorites(demo_data):

    created = seed_favorites(
        demo_data["users"],
        demo_data["trails"],
    )

    assert created == 6


def test_seed_interactions(demo_data):

    result = seed_interactions(
        demo_data["users"],
        demo_data["trails"],
    )

    assert result["ratings"] == 12
    assert result["favorites"] == 6


def test_seed_interactions_repeatable(demo_data):

    seed_interactions(
        demo_data["users"],
        demo_data["trails"],
    )

    result = seed_interactions(
        demo_data["users"],
        demo_data["trails"],
    )

    assert result["ratings"] == 0
    assert result["favorites"] == 0


def test_seed_without_users(demo_data):

    result = seed_interactions(
        {},
        demo_data["trails"],
    )

    assert result["ratings"] == 0
    assert result["favorites"] == 0


def test_seed_without_trails(demo_data):

    result = seed_interactions(
        demo_data["users"],
        [],
    )

    assert result["ratings"] == 0
    assert result["favorites"] == 0