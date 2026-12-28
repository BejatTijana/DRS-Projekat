from datetime import date
from unittest.mock import patch

from app import app
from extensions import db

from models.trail_crossing import TrailCrossing
from models.trail_follow import TrailFollow
from models.notification import Notification

from services.crossing_notification_service import (
    notify_crossing_followers
)

from tests.test_interactions import (
    client,
    test_data
)


def prepare_crossing(test_data):

    author_id = test_data["users"]["author"]["id"]

    crossing = TrailCrossing(
        user_id=author_id,
        trail_id=test_data["trail_id"],
        crossing_date=date.today(),
        duration_minutes=120,
        distance_km=8.5,
        weather="sunny"
    )

    db.session.add(crossing)
    db.session.commit()

    return crossing


def add_follower(user_id, trail_id):

    follow = TrailFollow(
        user_id=user_id,
        trail_id=trail_id
    )

    db.session.add(follow)
    db.session.commit()


def test_crossing_without_followers(
    client, test_data
):

    with app.app_context():

        crossing = prepare_crossing(test_data)

        assert notify_crossing_followers(
            crossing
        ) == 0


def test_follower_receives_notification(
    client, test_data
):

    with app.app_context():

        hiker_id = test_data["users"]["hiker"]["id"]

        add_follower(
            hiker_id,
            test_data["trail_id"]
        )

        crossing = prepare_crossing(test_data)

        count = notify_crossing_followers(
            crossing
        )

        assert count == 1

        notification = Notification.query.filter_by(
            user_id=hiker_id,
            trail_id=test_data["trail_id"],
            notification_type="new_crossing"
        ).one()

        assert notification.title == (
            "Novi prelazak staze"
        )

        assert notification.is_read is False


def test_creator_does_not_notify_self(
    client, test_data
):

    with app.app_context():

        author_id = test_data["users"]["author"]["id"]

        add_follower(
            author_id,
            test_data["trail_id"]
        )

        crossing = prepare_crossing(test_data)

        assert notify_crossing_followers(
            crossing
        ) == 0


def test_non_follower_receives_nothing(
    client, test_data
):

    with app.app_context():

        hiker_id = test_data["users"]["hiker"]["id"]

        crossing = prepare_crossing(test_data)

        notify_crossing_followers(crossing)

        count = Notification.query.filter_by(
            user_id=hiker_id,
            notification_type="new_crossing"
        ).count()

        assert count == 0


def test_notification_contains_trail_name(
    client, test_data
):

    with app.app_context():

        from models.trail import Trail

        hiker_id = test_data["users"]["hiker"]["id"]

        trail = db.session.get(
            Trail,
            test_data["trail_id"]
        )

        add_follower(hiker_id, trail.id)

        crossing = prepare_crossing(test_data)

        notify_crossing_followers(crossing)

        notification = Notification.query.filter_by(
            user_id=hiker_id,
            trail_id=trail.id
        ).one()

        assert trail.name in notification.message

        assert "Test author" in notification.message


def test_notification_is_published(
    client, test_data
):

    with app.app_context():

        hiker_id = test_data["users"]["hiker"]["id"]

        add_follower(
            hiker_id,
            test_data["trail_id"]
        )

        crossing = prepare_crossing(test_data)

        with patch(
            "services.notification_service."
            "publish_user_notification"
        ) as publish:

            notify_crossing_followers(crossing)

            publish.assert_called_once()

            notification = publish.call_args.args[0]

            assert notification.user_id == hiker_id


def test_notification_failure_preserves_crossing(
    client, test_data
):

    with app.app_context():

        hiker_id = test_data["users"]["hiker"]["id"]

        add_follower(
            hiker_id,
            test_data["trail_id"]
        )

        crossing = prepare_crossing(test_data)

        crossing_id = crossing.id

        with patch(
            "services.crossing_notification_service."
            "create_notification",
            side_effect=RuntimeError("Test failure")
        ):

            count = notify_crossing_followers(
                crossing
            )

        assert count == 0

        assert db.session.get(
            TrailCrossing,
            crossing_id
        ) is not None