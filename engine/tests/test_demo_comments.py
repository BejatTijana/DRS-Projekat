from datetime import date
from uuid import uuid4

import pytest

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.comment import Comment

from demo.demo_comments import (
    DEMO_COMMENTS,
    add_demo_comment,
    seed_comments,
)


def create_user(role):

    user = User(
        first_name="Comment",
        last_name="Test",
        email=f"comment-test-{uuid4().hex}@example.com",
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


def create_trail(author, name):

    trail = Trail(
        author_id=author.id,
        name=name,
        mountain_massif="Fruska gora",
        trail_type="circular",
        distance_km=10,
        elevation_gain_m=300,
        highest_point_m=539,
        latitude=45.15,
        longitude=19.75,
        recommended_season="Spring",
        departure_time="09:00",
        estimated_duration_minutes=180,
        difficulty="medium",
        recommended_group_size=4,
        equipment="Water and hiking shoes",
        route_description="Demo test route",
        is_marked=True,
        has_water_source=False,
        has_mountain_hut=False,
        child_friendly=False,
        pets_allowed=True,
    )

    db.session.add(trail)
    db.session.flush()

    return trail


@pytest.fixture
def comment_data():

    with app.app_context():

        try:

            author = create_user("author")
            second_author = create_user("author")
            hiker1 = create_user("hiker")
            hiker2 = create_user("hiker")
            admin = create_user("admin")

            trails = [
                create_trail(
                    author,
                    f"Comment test trail {index}",
                )
                for index in range(6)
            ]

            yield {
                "author": author,
                "second_author": second_author,
                "hiker1": hiker1,
                "hiker2": hiker2,
                "admin": admin,
                "trails": trails,
                "users": {
                    "demo-hiker1@example.com": hiker1,
                    "demo-hiker2@example.com": hiker2,
                },
            }

        finally:

            db.session.rollback()


def test_demo_comments_available():

    assert len(DEMO_COMMENTS) == 6


def test_add_comment(comment_data):

    user = comment_data["hiker1"]
    trail = comment_data["trails"][0]

    assert add_demo_comment(
        user,
        trail,
        "Odlicna staza",
        "Veoma zanimljiva ruta.",
    )

    comment = Comment.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    assert comment.title == "Odlicna staza"

    assert comment.text == (
        "Veoma zanimljiva ruta."
    )


def test_duplicate_comment(comment_data):

    user = comment_data["hiker1"]
    trail = comment_data["trails"][0]

    assert add_demo_comment(
        user, trail, "Test", "Test comment"
    )

    assert not add_demo_comment(
        user, trail, "Test", "Test comment"
    )

    assert Comment.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).count() == 1


def test_different_comments_allowed(comment_data):

    user = comment_data["hiker1"]
    trail = comment_data["trails"][0]

    assert add_demo_comment(
        user, trail, "First", "First comment"
    )

    assert add_demo_comment(
        user, trail, "Second", "Second comment"
    )

    assert Comment.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).count() == 2


def test_comment_strips_whitespace(comment_data):

    user = comment_data["hiker1"]
    trail = comment_data["trails"][0]

    add_demo_comment(
        user,
        trail,
        "  Test title  ",
        "  Test text  ",
    )

    comment = Comment.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    assert comment.title == "Test title"
    assert comment.text == "Test text"


@pytest.mark.parametrize(
    "title",
    ["", "   ", None, 123, "a" * 151],
)
def test_invalid_title(comment_data, title):

    with pytest.raises(ValueError):

        add_demo_comment(
            comment_data["hiker1"],
            comment_data["trails"][0],
            title,
            "Valid comment",
        )


@pytest.mark.parametrize(
    "text",
    ["", "   ", None, 123, "a" * 5001],
)
def test_invalid_text(comment_data, text):

    with pytest.raises(ValueError):

        add_demo_comment(
            comment_data["hiker1"],
            comment_data["trails"][0],
            "Valid title",
            text,
        )


def test_author_cannot_comment_own_trail(
    comment_data,
):

    assert not add_demo_comment(
        comment_data["author"],
        comment_data["trails"][0],
        "Test",
        "Test comment",
    )


def test_second_author_can_comment(comment_data):

    assert add_demo_comment(
        comment_data["second_author"],
        comment_data["trails"][0],
        "Test",
        "Test comment",
    )


def test_admin_cannot_comment(comment_data):

    assert not add_demo_comment(
        comment_data["admin"],
        comment_data["trails"][0],
        "Test",
        "Test comment",
    )


def test_seed_comments(comment_data):

    created = seed_comments(
        comment_data["users"],
        comment_data["trails"],
    )

    assert created == 6


def test_seed_comments_repeatable(comment_data):

    assert seed_comments(
        comment_data["users"],
        comment_data["trails"],
    ) == 6

    assert seed_comments(
        comment_data["users"],
        comment_data["trails"],
    ) == 0


def test_seed_without_users(comment_data):

    assert seed_comments(
        {},
        comment_data["trails"],
    ) == 0


def test_seed_without_trails(comment_data):

    assert seed_comments(
        comment_data["users"],
        [],
    ) == 0


def test_comments_distributed_between_hikers(
    comment_data,
):

    seed_comments(
        comment_data["users"],
        comment_data["trails"],
    )

    first_count = Comment.query.filter_by(
        user_id=comment_data["hiker1"].id
    ).count()

    second_count = Comment.query.filter_by(
        user_id=comment_data["hiker2"].id
    ).count()

    assert first_count == 3
    assert second_count == 3