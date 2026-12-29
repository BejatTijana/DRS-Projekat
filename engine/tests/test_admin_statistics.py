import pytest

from app import app
from extensions import db
from models.user import User
from models.trail import Trail

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


URL = "/api/admin/statistics"


def test_admin_statistics_access(
    client, admin_headers
):
    response = client.get(
        URL, headers=admin_headers
    )

    assert response.status_code == 200


def test_statistics_fields(
    client, admin_headers
):
    response = client.get(
        URL, headers=admin_headers
    )

    assert response.status_code == 200

    assert set(response.json.keys()) == {
        "total_users",
        "total_hikers",
        "total_authors",
        "total_trails"
    }


def test_statistics_values(
    client, admin_headers
):
    with app.app_context():

        hikers = User.query.filter_by(
            role="hiker"
        ).count()

        authors = User.query.filter_by(
            role="author"
        ).count()

        trails = Trail.query.count()

    response = client.get(
        URL, headers=admin_headers
    )

    assert response.status_code == 200

    assert response.json == {
        "total_users": hikers + authors,
        "total_hikers": hikers,
        "total_authors": authors,
        "total_trails": trails
    }


def test_statistics_nonnegative(
    client, admin_headers
):
    response = client.get(
        URL, headers=admin_headers
    )

    assert response.status_code == 200

    for value in response.json.values():
        assert type(value) is int
        assert value >= 0


def test_statistics_total_users(
    client, admin_headers
):
    response = client.get(
        URL, headers=admin_headers
    )

    assert response.status_code == 200

    data = response.json

    assert data["total_users"] == (
        data["total_hikers"]
        + data["total_authors"]
    )


def test_hiker_cannot_access_statistics(
    client, hiker_headers
):
    response = client.get(
        URL, headers=hiker_headers
    )

    assert response.status_code == 403


def test_author_cannot_access_statistics(
    client, author_headers
):
    response = client.get(
        URL, headers=author_headers
    )

    assert response.status_code == 403


def test_statistics_without_token(client):

    response = client.get(URL)

    assert response.status_code == 401


def test_statistics_after_trail_deletion(
    client, test_data, admin_headers
):
    before = client.get(
        URL, headers=admin_headers
    )

    assert before.status_code == 200

    with app.app_context():

        trail = db.session.get(
            Trail, test_data["trail_id"]
        )

        db.session.delete(trail)
        db.session.commit()

    after = client.get(
        URL, headers=admin_headers
    )

    assert after.status_code == 200

    assert after.json["total_trails"] == (
        before.json["total_trails"] - 1
    )


def test_statistics_after_role_change(
    client, test_data, admin_headers
):
    before = client.get(
        URL, headers=admin_headers
    )

    assert before.status_code == 200

    with app.app_context():

        user = db.session.get(
            User,
            test_data["users"]["hiker"]["id"]
        )

        user.role = "author"
        db.session.commit()

    after = client.get(
        URL, headers=admin_headers
    )

    assert after.status_code == 200

    assert after.json["total_hikers"] == (
        before.json["total_hikers"] - 1
    )

    assert after.json["total_authors"] == (
        before.json["total_authors"] + 1
    )

    assert after.json["total_users"] == (
        before.json["total_users"]
    )