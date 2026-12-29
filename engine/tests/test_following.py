import pytest

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.trail_follow import TrailFollow

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


def test_follow_trail(client, test_data, hiker_headers):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is True

    with app.app_context():
        follow = TrailFollow.query.filter_by(
            user_id=test_data["users"]["hiker"]["id"],
            trail_id=trail_id
        ).first()

        assert follow is not None


def test_initial_follow_status(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is False


def test_follow_status_after_following(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is True


def test_duplicate_follow(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    for _ in range(2):
        response = client.post(
            f"/api/trails/{trail_id}/follow",
            headers=hiker_headers
        )

        assert response.status_code == 200

    with app.app_context():
        count = TrailFollow.query.filter_by(
            user_id=test_data["users"]["hiker"]["id"],
            trail_id=trail_id
        ).count()

        assert count == 1


def test_get_followed_trails(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me/following",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["id"] == trail_id


def test_empty_followed_trails(client, hiker_headers):
    response = client.get(
        "/api/users/me/following",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


def test_unfollow_trail(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.delete(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is False

    with app.app_context():
        follow = TrailFollow.query.filter_by(
            user_id=test_data["users"]["hiker"]["id"],
            trail_id=trail_id
        ).first()

        assert follow is None


def test_status_after_unfollow(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.delete(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is False


def test_unfollow_missing_record(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.delete(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "method",
    ["POST", "GET", "DELETE"]
)
def test_nonexistent_trail(
    client, hiker_headers, method
):
    response = client.open(
        "/api/trails/2147483647/follow",
        method=method,
        headers=hiker_headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "method",
    ["POST", "GET", "DELETE"]
)
def test_follow_without_token(
    client, test_data, method
):
    trail_id = test_data["trail_id"]

    response = client.open(
        f"/api/trails/{trail_id}/follow",
        method=method
    )

    assert response.status_code == 401


def test_list_without_token(client):
    response = client.get(
        "/api/users/me/following"
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method",
    ["POST", "GET", "DELETE"]
)
def test_admin_cannot_follow(
    client, test_data, admin_headers, method
):
    trail_id = test_data["trail_id"]

    response = client.open(
        f"/api/trails/{trail_id}/follow",
        method=method,
        headers=admin_headers
    )

    assert response.status_code == 403


def test_admin_cannot_list_following(
    client, admin_headers
):
    response = client.get(
        "/api/users/me/following",
        headers=admin_headers
    )

    assert response.status_code == 403


def test_author_can_follow_own_trail(
    client, test_data, author_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=author_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is True


def test_following_is_independent_of_favorites(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me/favorites",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


def test_favorite_does_not_create_follow(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is False


def test_unfollow_preserves_favorite(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.delete(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me/favorites",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["id"] == trail_id


def test_following_is_user_specific(
    client, test_data, hiker_headers, author_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=author_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is False


def test_two_users_follow_same_trail(
    client, test_data, hiker_headers, author_headers
):
    trail_id = test_data["trail_id"]

    for headers in (hiker_headers, author_headers):
        response = client.post(
            f"/api/trails/{trail_id}/follow",
            headers=headers
        )

        assert response.status_code == 200

    with app.app_context():
        count = TrailFollow.query.filter_by(
            trail_id=trail_id
        ).count()

        assert count == 2


def test_unfollow_does_not_affect_other_user(
    client, test_data, hiker_headers, author_headers
):
    trail_id = test_data["trail_id"]

    for headers in (hiker_headers, author_headers):
        response = client.post(
            f"/api/trails/{trail_id}/follow",
            headers=headers
        )

        assert response.status_code == 200

    response = client.delete(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/follow",
        headers=author_headers
    )

    assert response.status_code == 200
    assert response.json["following"] is True


def test_delete_trail_removes_follows(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    with app.app_context():
        trail = db.session.get(Trail, trail_id)

        db.session.delete(trail)
        db.session.commit()

        count = TrailFollow.query.filter_by(
            trail_id=trail_id
        ).count()

        assert count == 0


def test_delete_user_removes_follows(
    client, test_data, hiker_headers
):
    trail_id = test_data["trail_id"]
    user_id = test_data["users"]["hiker"]["id"]

    response = client.post(
        f"/api/trails/{trail_id}/follow",
        headers=hiker_headers
    )

    assert response.status_code == 200

    with app.app_context():
        user = db.session.get(User, user_id)

        db.session.delete(user)
        db.session.commit()

        count = TrailFollow.query.filter_by(
            user_id=user_id
        ).count()

        assert count == 0

        assert db.session.get(Trail, trail_id) is not None