import io

from pathlib import Path
from unittest.mock import patch

from PIL import Image
from redis.exceptions import RedisError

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


def comment_url(test_data):
    return f"/api/trails/{test_data['trail_id']}/comments"


def make_image():
    buffer = io.BytesIO()

    Image.new(
        "RGB",
        (100, 100),
        "green"
    ).save(buffer, format="JPEG")

    buffer.seek(0)

    return buffer


def test_comment_without_image(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ):
        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            json={
                "title": "Test comment",
                "text": "Beautiful trail."
            }
        )

    assert response.status_code == 201
    assert response.json["comment"]["image"] is None


def test_comment_with_image(
    client, test_data, hiker_headers
):
    image_path = None

    try:
        with patch(
            "routes.comment_routes.notify_new_comment"
        ):
            response = client.post(
                comment_url(test_data),
                headers=hiker_headers,
                data={
                    "title": "Photo comment",
                    "text": "Beautiful view.",
                    "image": (
                        make_image(),
                        "test.jpg"
                    )
                },
                content_type="multipart/form-data"
            )

        assert response.status_code == 201

        image_path = response.json["comment"]["image"]

        assert image_path.startswith("comments/")

        image_response = client.get(
            f"/api/images/{image_path}"
        )

        assert image_response.status_code == 200

        comments = client.get(
            comment_url(test_data),
            headers=hiker_headers
        )

        assert comments.status_code == 200

        assert any(
            comment["image"] == image_path
            for comment in comments.json
        )

    finally:
        if image_path:
            (
                Path(app.root_path)
                / "uploads"
                / image_path
            ).unlink(missing_ok=True)


def test_invalid_comment_image(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            data={
                "title": "Invalid photo",
                "text": "Testing invalid image.",
                "image": (
                    io.BytesIO(b"not an image"),
                    "invalid.jpg"
                )
            },
            content_type="multipart/form-data"
        )

    assert response.status_code == 400
    notify.assert_not_called()


def test_comment_image_too_large(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            data={
                "title": "Large image",
                "text": "Testing image size.",
                "image": (
                    io.BytesIO(
                        b"x" * (5 * 1024 * 1024 + 1)
                    ),
                    "large.jpg"
                )
            },
            content_type="multipart/form-data"
        )

    assert response.status_code == 400
    notify.assert_not_called()


def test_comment_email_recipient_and_content(
    client, test_data, hiker_headers
):
    with app.app_context():

        trail = db.session.get(
            Trail,
            test_data["trail_id"]
        )

        author = db.session.get(
            User,
            trail.author_id
        )

        hiker = db.session.get(
            User,
            test_data["users"]["hiker"]["id"]
        )

        recipient = author.email
        trail_name = trail.name

        commenter_name = (
            f"{hiker.first_name} "
            f"{hiker.last_name}"
        )

    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            json={
                "title": "Great trail",
                "text": "I enjoyed hiking."
            }
        )

    assert response.status_code == 201

    notify.assert_called_once_with(
        recipient=recipient,
        commenter_name=commenter_name,
        trail_name=trail_name,
        comment_title="Great trail",
        comment_text="I enjoyed hiking."
    )


def test_email_failure_does_not_delete_comment(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment",
        side_effect=RedisError("Redis unavailable")
    ):
        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            json={
                "title": "Redis failure test",
                "text": "Comment must remain saved."
            }
        )

    assert response.status_code == 201

    comment_id = response.json["comment"]["id"]

    comments = client.get(
        comment_url(test_data),
        headers=hiker_headers
    )

    assert comments.status_code == 200

    assert any(
        comment["id"] == comment_id
        for comment in comments.json
    )


def test_invalid_title_does_not_send_email(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            json={
                "title": "",
                "text": "Test text."
            }
        )

    assert response.status_code == 400
    notify.assert_not_called()


def test_invalid_text_does_not_send_email(
    client, test_data, hiker_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=hiker_headers,
            json={
                "title": "Test title",
                "text": ""
            }
        )

    assert response.status_code == 400
    notify.assert_not_called()


def test_author_cannot_comment_own_trail(
    client, test_data, author_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=author_headers,
            json={
                "title": "Own trail",
                "text": "Test comment."
            }
        )

    assert response.status_code == 403
    notify.assert_not_called()


def test_admin_cannot_comment(
    client, test_data, admin_headers
):
    with patch(
        "routes.comment_routes.notify_new_comment"
    ) as notify:

        response = client.post(
            comment_url(test_data),
            headers=admin_headers,
            json={
                "title": "Admin comment",
                "text": "Test comment."
            }
        )

    assert response.status_code == 403
    notify.assert_not_called()


def test_comment_requires_authentication(
    client, test_data
):
    response = client.post(
        comment_url(test_data),
        json={
            "title": "Anonymous comment",
            "text": "Test comment."
        }
    )

    assert response.status_code == 401


def test_email_message_generation():
    from services.email_service import notify_new_comment

    with patch(
        "services.email_service.enqueue_email"
    ) as enqueue:

        notify_new_comment(
            recipient="author@example.com",
            commenter_name="Ana Savic",
            trail_name="Midzor",
            comment_title="Beautiful trail",
            comment_text="Great experience."
        )

    enqueue.assert_called_once()

    recipient, subject, body = enqueue.call_args.args

    assert recipient == "author@example.com"
    assert subject == "Novi komentar na vašoj stazi"

    assert "Ana Savic" in body
    assert "Midzor" in body
    assert "Beautiful trail" in body
    assert "Great experience." in body