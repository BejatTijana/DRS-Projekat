from datetime import date

from app import app
from extensions import db
from models.trail import Trail
from models.trail_crossing import TrailCrossing

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers
)


def add_crossing(user_id, trail_id):

    crossing = TrailCrossing(
        user_id=user_id,
        trail_id=trail_id,
        crossing_date=date.today(),
        duration_minutes=120,
        distance_km=8.5,
        weather="sunny"
    )

    db.session.add(crossing)
    db.session.commit()

    return crossing.id


def get_profile(client, test_data, headers):

    author_id = test_data["users"]["author"]["id"]

    return client.get(
        f"/api/authors/{author_id}",
        headers=headers
    )


def test_diary_is_connected(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["statistics"][
        "diary_available"
    ] is True


def test_author_without_crossings(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["statistics"][
        "highest_peak"
    ] is None


def test_author_with_crossing(
    client, test_data, hiker_headers
):

    author_id = test_data["users"]["author"]["id"]
    trail_id = test_data["trail_id"]

    with app.app_context():

        trail = db.session.get(Trail, trail_id)

        expected_height = trail.highest_point_m

        add_crossing(author_id, trail_id)

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    peak = response.json["statistics"]["highest_peak"]

    assert peak["id"] == trail_id
    assert peak["highest_point_m"] == expected_height


def test_other_users_crossings_are_ignored(
    client, test_data, hiker_headers
):

    hiker_id = test_data["users"]["hiker"]["id"]
    trail_id = test_data["trail_id"]

    with app.app_context():

        add_crossing(hiker_id, trail_id)

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["statistics"][
        "highest_peak"
    ] is None


def test_deleted_crossing_removes_peak(
    client, test_data, hiker_headers
):

    author_id = test_data["users"]["author"]["id"]
    trail_id = test_data["trail_id"]

    with app.app_context():

        crossing_id = add_crossing(
            author_id, trail_id
        )

        crossing = db.session.get(
            TrailCrossing, crossing_id
        )

        db.session.delete(crossing)
        db.session.commit()

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["statistics"][
        "highest_peak"
    ] is None


def test_highest_crossed_trail_is_selected(
    client, test_data, hiker_headers
):

    author_id = test_data["users"]["author"]["id"]
    trail_id = test_data["trail_id"]

    with app.app_context():

        original = db.session.get(Trail, trail_id)

        values = {
            column.name: getattr(
                original, column.name
            )
            for column in Trail.__table__.columns
            if column.name not in (
                "id", "created_at"
            )
        }

        values["name"] = "Test higher mountain"
        values["highest_point_m"] = (
            original.highest_point_m + 500
        )

        higher_trail = Trail(**values)

        db.session.add(higher_trail)
        db.session.commit()

        higher_id = higher_trail.id
        higher_height = higher_trail.highest_point_m

        add_crossing(author_id, trail_id)
        add_crossing(author_id, higher_id)

    try:

        response = get_profile(
            client, test_data, hiker_headers
        )

        assert response.status_code == 200

        peak = response.json["statistics"][
            "highest_peak"
        ]

        assert peak["id"] == higher_id

        assert peak["highest_point_m"] == higher_height

    finally:

        with app.app_context():

            higher_trail = db.session.get(
                Trail, higher_id
            )

            if higher_trail is not None:

                db.session.delete(higher_trail)
                db.session.commit()