import json
import time

import pytest

from redis.exceptions import RedisError

from app import app
from extensions import db

from models.notification import Notification
from models.user import User
from models.trail import Trail

from services.notification_service import (
    create_notification,
    user_notification_channel,
    get_unread_count
)

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


def add_notification(
    test_data,
    role="hiker",
    notification_type="new_crossing"
):
    with app.app_context():

        notification = create_notification(
            user_id=test_data["users"][role]["id"],
            notification_type=notification_type,
            title="Test notification",
            message="Test notification message.",
            trail_id=test_data["trail_id"]
        )

        return notification.to_dict()


@pytest.fixture
def notification(test_data):

    return add_notification(test_data)


# TEST 1 - Create notification

def test_create_notification(test_data):

    result = add_notification(test_data)

    assert result["id"] is not None
    assert result["is_read"] is False
    assert result["notification_type"] == "new_crossing"

    with app.app_context():

        saved = db.session.get(
            Notification,
            result["id"]
        )

        assert saved is not None
        assert saved.user_id == test_data["users"]["hiker"]["id"]
        assert saved.trail_id == test_data["trail_id"]


# TEST 2 - Weather alert

def test_create_weather_alert(test_data):

    result = add_notification(
        test_data,
        notification_type="weather_alert"
    )

    assert result["notification_type"] == "weather_alert"
    assert result["is_read"] is False


# TEST 3 - Empty notifications

def test_empty_notifications(client, hiker_headers):

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["notifications"] == []
    assert response.json["unread_count"] == 0


# TEST 4 - List notifications

def test_list_notifications(
    client, hiker_headers, notification
):

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json["notifications"]) == 1
    assert response.json["unread_count"] == 1

    assert (
        response.json["notifications"][0]["id"]
        == notification["id"]
    )


# TEST 5 - Multiple notifications

def test_multiple_notifications(
    client, test_data, hiker_headers
):

    add_notification(test_data)

    add_notification(
        test_data,
        notification_type="weather_alert"
    )

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json["notifications"]) == 2
    assert response.json["unread_count"] == 2


# TEST 6 - Newest notification first

def test_notification_order(
    client, test_data, hiker_headers
):

    first = add_notification(test_data)
    second = add_notification(test_data)

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json["notifications"]
    ]

    assert ids == [second["id"], first["id"]]


# TEST 7 - Unread count

def test_unread_count(
    client, hiker_headers, notification
):

    response = client.get(
        "/api/notifications/unread-count",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["unread_count"] == 1


# TEST 8 - Read notification

def test_read_notification(
    client, hiker_headers, notification
):

    notification_id = notification["id"]

    response = client.put(
        f"/api/notifications/{notification_id}/read",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["notification"]["is_read"] is True

    with app.app_context():

        saved = db.session.get(
            Notification,
            notification_id
        )

        assert saved.is_read is True


# TEST 9 - Unread count after reading

def test_count_after_reading(
    client, hiker_headers, notification
):

    response = client.put(
        f"/api/notifications/{notification['id']}/read",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/notifications/unread-count",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["unread_count"] == 0


# TEST 10 - Read same notification twice

def test_read_twice(
    client, hiker_headers, notification
):

    for _ in range(2):

        response = client.put(
            f"/api/notifications/{notification['id']}/read",
            headers=hiker_headers
        )

        assert response.status_code == 200
        assert response.json["notification"]["is_read"] is True


# TEST 11 - Read all notifications

def test_read_all(
    client, test_data, hiker_headers
):

    add_notification(test_data)
    add_notification(test_data)

    response = client.put(
        "/api/notifications/read-all",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["updated_count"] == 2

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.json["unread_count"] == 0

    assert all(
        item["is_read"]
        for item in response.json["notifications"]
    )


# TEST 12 - Read all when list is empty

def test_read_all_empty(client, hiker_headers):

    response = client.put(
        "/api/notifications/read-all",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["updated_count"] == 0


# TEST 13 - Users see only their notifications

def test_notification_isolation(
    client, test_data, hiker_headers, author_headers
):

    hiker_notification = add_notification(test_data)

    author_notification = add_notification(
        test_data,
        role="author"
    )

    response = client.get(
        "/api/notifications",
        headers=hiker_headers
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json["notifications"]
    ]

    assert ids == [hiker_notification["id"]]

    response = client.get(
        "/api/notifications",
        headers=author_headers
    )

    assert response.status_code == 200

    ids = [
        item["id"]
        for item in response.json["notifications"]
    ]

    assert ids == [author_notification["id"]]


# TEST 14 - Cannot read another user's notification

def test_read_other_notification(
    client, author_headers, notification
):

    response = client.put(
        f"/api/notifications/{notification['id']}/read",
        headers=author_headers
    )

    assert response.status_code == 404

    with app.app_context():

        saved = db.session.get(
            Notification,
            notification["id"]
        )

        assert saved.is_read is False


# TEST 15 - Read all affects only current user

def test_read_all_isolation(
    client, test_data, hiker_headers
):

    add_notification(test_data)

    author_notification = add_notification(
        test_data,
        role="author"
    )

    response = client.put(
        "/api/notifications/read-all",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["updated_count"] == 1

    with app.app_context():

        saved = db.session.get(
            Notification,
            author_notification["id"]
        )

        assert saved.is_read is False


# TEST 16 - Missing notification

def test_missing_notification(client, hiker_headers):

    response = client.put(
        "/api/notifications/2147483647/read",
        headers=hiker_headers
    )

    assert response.status_code == 404


# TEST 17 - Authentication required

@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/notifications"),
        ("GET", "/api/notifications/unread-count"),
        ("PUT", "/api/notifications/1/read"),
        ("PUT", "/api/notifications/read-all")
    ]
)
def test_without_token(client, method, path):

    response = client.open(
        path,
        method=method
    )

    assert response.status_code == 401


# TEST 18 - Administrator cannot use user endpoints

@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/notifications"),
        ("GET", "/api/notifications/unread-count"),
        ("PUT", "/api/notifications/1/read"),
        ("PUT", "/api/notifications/read-all")
    ]
)
def test_admin_access(
    client, admin_headers, method, path
):

    response = client.open(
        path,
        method=method,
        headers=admin_headers
    )

    assert response.status_code == 403


# TEST 19 - Invalid notification type

@pytest.mark.parametrize(
    "notification_type",
    ["invalid", "", None]
)
def test_invalid_type(test_data, notification_type):

    with app.app_context():

        with pytest.raises(ValueError):

            create_notification(
                test_data["users"]["hiker"]["id"],
                notification_type,
                "Test title",
                "Test message"
            )


# TEST 20 - Invalid title

@pytest.mark.parametrize(
    "title",
    ["", "   ", None, 123, "a" * 151]
)
def test_invalid_title(test_data, title):

    with app.app_context():

        with pytest.raises(ValueError):

            create_notification(
                test_data["users"]["hiker"]["id"],
                "new_crossing",
                title,
                "Test message"
            )


# TEST 21 - Invalid message

@pytest.mark.parametrize(
    "message",
    ["", "   ", None, 123, "a" * 5001]
)
def test_invalid_message(test_data, message):

    with app.app_context():

        with pytest.raises(ValueError):

            create_notification(
                test_data["users"]["hiker"]["id"],
                "new_crossing",
                "Test title",
                message
            )


# TEST 22 - Notification saved when publishing fails

def test_redis_publish_failure(test_data, monkeypatch):

    def failed_publish(*args, **kwargs):

        raise RedisError("Test Redis failure")

    with app.app_context():

        redis_client = app.extensions["redis_client"]

        monkeypatch.setattr(
            redis_client,
            "publish",
            failed_publish
        )

        notification = create_notification(
            test_data["users"]["hiker"]["id"],
            "weather_alert",
            "Test alert",
            "Test weather conditions."
        )

        notification_id = notification.id

        db.session.remove()

        saved = db.session.get(
            Notification,
            notification_id
        )

        assert saved is not None
        assert saved.is_read is False


# TEST 23 - Notification without trail

def test_notification_without_trail(test_data):

    with app.app_context():

        notification = create_notification(
            test_data["users"]["hiker"]["id"],
            "new_crossing",
            "Test title",
            "Test message"
        )

        assert notification.trail_id is None


# TEST 24 - Delete user and notifications

def test_delete_user_notifications(
    test_data, notification
):

    with app.app_context():

        user = db.session.get(
            User,
            test_data["users"]["hiker"]["id"]
        )

        db.session.delete(user)
        db.session.commit()
        db.session.remove()

        saved = db.session.get(
            Notification,
            notification["id"]
        )

        assert saved is None


# TEST 25 - Preserve notification after trail deletion

def test_delete_trail_preserves_notification(
    test_data, notification
):

    with app.app_context():

        trail = db.session.get(
            Trail,
            test_data["trail_id"]
        )

        db.session.delete(trail)
        db.session.commit()
        db.session.remove()

        saved = db.session.get(
            Notification,
            notification["id"]
        )

        assert saved is not None
        assert saved.trail_id is None


# TEST 26 - Different users have different channels

def test_user_channels(test_data):

    hiker_id = test_data["users"]["hiker"]["id"]
    author_id = test_data["users"]["author"]["id"]

    hiker_channel = user_notification_channel(hiker_id)
    author_channel = user_notification_channel(author_id)

    assert hiker_channel == f"drs:user:{hiker_id}:notifications"
    assert hiker_channel != author_channel


# TEST 27 - Redis Pub/Sub delivery and isolation

def test_redis_notification_delivery(test_data):

    with app.app_context():

        redis_client = app.extensions["redis_client"]

        hiker_id = test_data["users"]["hiker"]["id"]
        author_id = test_data["users"]["author"]["id"]

        hiker_pubsub = redis_client.pubsub()
        author_pubsub = redis_client.pubsub()

        try:

            hiker_pubsub.subscribe(
                user_notification_channel(hiker_id)
            )

            author_pubsub.subscribe(
                user_notification_channel(author_id)
            )

            for subscriber in (
                hiker_pubsub,
                author_pubsub
            ):

                deadline = time.monotonic() + 5

                while time.monotonic() < deadline:

                    message = subscriber.get_message(
                        timeout=1
                    )

                    if message and message["type"] == "subscribe":
                        break

                else:

                    pytest.fail("Redis subscription failed.")

            notification = create_notification(
                hiker_id,
                "new_crossing",
                "Redis test",
                "Real-time notification."
            )

            received = None
            deadline = time.monotonic() + 5

            while time.monotonic() < deadline:

                message = hiker_pubsub.get_message(
                    timeout=1
                )

                if message and message["type"] == "message":

                    received = json.loads(
                        message["data"]
                    )

                    break

            assert received is not None
            assert received["type"] == "new_notification"

            assert (
                received["notification"]["id"]
                == notification.id
            )

            assert (
                received["notification"]["user_id"]
                == hiker_id
            )

            other_message = author_pubsub.get_message(
                timeout=1
            )

            assert other_message is None

        finally:

            hiker_pubsub.close()
            author_pubsub.close()


# TEST 28 - Count unread notifications in service

def test_service_unread_count(test_data):

    add_notification(test_data)
    add_notification(test_data)

    with app.app_context():

        count = get_unread_count(
            test_data["users"]["hiker"]["id"]
        )

        assert count == 2