import pytest

from app import app
from extensions import db
from models.trail import Trail

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


def get_profile(client, test_data, headers):

    author_id = test_data["users"]["author"]["id"]

    return client.get(
        f"/api/authors/{author_id}",
        headers=headers
    )


def test_author_profile(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200
    assert response.json["first_name"] == "Test"
    assert response.json["last_name"] == "author"
    assert response.json["country"] == "Serbia"
    assert response.json["created_at"]


def test_author_id(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["id"] == (
        test_data["users"]["author"]["id"]
    )


def test_private_data_not_exposed(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    private_fields = [
        "email",
        "password_hash",
        "password",
        "birth_date",
        "street",
        "street_number"
    ]

    for field in private_fields:
        assert field not in response.json


def test_author_trail_count(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert (
        response.json["statistics"]["total_trails"]
        == 1
    )


def test_author_published_trails(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    trails = response.json["trails"]

    assert len(trails) == 1
    assert trails[0]["id"] == test_data["trail_id"]


def test_author_without_ratings(
    client, test_data, hiker_headers
):

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    statistics = response.json["statistics"]

    assert statistics["average_rating"] is None
    assert statistics["rating_count"] == 0


def test_author_average_rating(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    rating_response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": 5}
    )

    assert rating_response.status_code == 200

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    statistics = response.json["statistics"]

    assert statistics["average_rating"] == 5
    assert statistics["rating_count"] == 1


def test_author_rating_update(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    for value in (5, 3):

        response = client.post(
            f"/api/trails/{trail_id}/ratings",
            headers=hiker_headers,
            json={"value": value}
        )

        assert response.status_code == 200

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    statistics = response.json["statistics"]

    assert statistics["average_rating"] == 3
    assert statistics["rating_count"] == 1


def test_author_without_trails(
    client, test_data, hiker_headers
):

    with app.app_context():

        trail = db.session.get(
            Trail, test_data["trail_id"]
        )

        db.session.delete(trail)
        db.session.commit()

    response = get_profile(
        client, test_data, hiker_headers
    )

    assert response.status_code == 200

    assert response.json["trails"] == []

    statistics = response.json["statistics"]

    assert statistics["total_trails"] == 0
    assert statistics["average_rating"] is None
    assert statistics["rating_count"] == 0


def test_author_can_view_own_profile(
    client, test_data, author_headers
):

    response = get_profile(
        client, test_data, author_headers
    )

    assert response.status_code == 200


def test_admin_can_view_author(
    client, test_data, admin_headers
):

    response = get_profile(
        client, test_data, admin_headers
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "role", ["hiker", "admin"]
)
def test_non_author_profile(
    client, test_data, hiker_headers, role
):

    user_id = test_data["users"][role]["id"]

    response = client.get(
        f"/api/authors/{user_id}",
        headers=hiker_headers
    )

    assert response.status_code == 404


def test_missing_author(
    client, hiker_headers
):

    response = client.get(
        "/api/authors/2147483647",
        headers=hiker_headers
    )

    assert response.status_code == 404


def test_author_profile_without_token(
    client, test_data
):

    author_id = test_data["users"]["author"]["id"]

    response = client.get(
        f"/api/authors/{author_id}"
    )

    assert response.status_code == 401