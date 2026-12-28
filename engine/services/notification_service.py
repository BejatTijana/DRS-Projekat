import json

from flask import current_app
from redis.exceptions import RedisError

from extensions import db
from models.notification import Notification


ADMIN_CHANNEL = "drs:admin:notifications"

NOTIFICATION_TYPES = (
    "new_crossing",
    "weather_alert"
)


def publish_role_request(role_request):

    redis_client = current_app.extensions[
        "redis_client"
    ]

    notification = {
        "type": "new_role_request",
        "request": role_request.to_dict()
    }

    try:
        redis_client.publish(
            ADMIN_CHANNEL,
            json.dumps(notification)
        )

    except RedisError:
        current_app.logger.exception(
            "Role request saved, but notification "
            "could not be published."
        )


def user_notification_channel(user_id):

    return f"drs:user:{user_id}:notifications"


def publish_user_notification(notification):

    redis_client = current_app.extensions[
        "redis_client"
    ]

    payload = {
        "type": "new_notification",
        "notification": notification.to_dict()
    }

    try:
        redis_client.publish(
            user_notification_channel(
                notification.user_id
            ),
            json.dumps(payload)
        )

    except RedisError:
        current_app.logger.exception(
            "Notification saved, but could not "
            "be published."
        )


def create_notification(
    user_id,
    notification_type,
    title,
    message,
    trail_id=None
):

    if notification_type not in NOTIFICATION_TYPES:
        raise ValueError(
            "Invalid notification type."
        )

    if not isinstance(title, str):
        raise ValueError("Invalid title.")

    if not title.strip() or len(title.strip()) > 150:
        raise ValueError("Invalid title.")

    if not isinstance(message, str):
        raise ValueError("Invalid message.")

    if not message.strip() or len(message.strip()) > 5000:
        raise ValueError("Invalid message.")

    notification = Notification(
        user_id=user_id,
        trail_id=trail_id,
        notification_type=notification_type,
        title=title.strip(),
        message=message.strip()
    )

    db.session.add(notification)
    db.session.commit()

    publish_user_notification(notification)

    return notification


def get_user_notifications(user_id):

    return Notification.query.filter_by(
        user_id=user_id
    ).order_by(
        Notification.created_at.desc(),
        Notification.id.desc()
    ).all()


def get_unread_count(user_id):

    return Notification.query.filter_by(
        user_id=user_id,
        is_read=False
    ).count()


def mark_notification_as_read(notification):

    notification.is_read = True

    db.session.commit()

    return notification


def mark_all_as_read(user_id):

    count = Notification.query.filter_by(
        user_id=user_id,
        is_read=False
    ).update({
        Notification.is_read: True
    })

    db.session.commit()

    return count