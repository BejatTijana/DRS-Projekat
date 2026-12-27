from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.notification import Notification

from services.notification_service import (
    get_user_notifications,
    get_unread_count,
    mark_notification_as_read,
    mark_all_as_read
)


notification_bp = Blueprint(
    "notifications",
    __name__,
    url_prefix="/api"
)


@notification_bp.route(
    "/notifications",
    methods=["GET"]
)
@jwt_required()
def list_notifications():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    notifications = get_user_notifications(
        current_user.id
    )

    return jsonify({
        "notifications": [
            notification.to_dict()
            for notification in notifications
        ],
        "unread_count": get_unread_count(
            current_user.id
        )
    }), 200


@notification_bp.route(
    "/notifications/unread-count",
    methods=["GET"]
)
@jwt_required()
def unread_count():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    return jsonify({
        "unread_count": get_unread_count(
            current_user.id
        )
    }), 200


@notification_bp.route(
    "/notifications/<int:notification_id>/read",
    methods=["PUT"]
)
@jwt_required()
def read_notification(notification_id):

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    notification = db.session.get(
        Notification,
        notification_id
    )

    if (
        notification is None
        or notification.user_id != current_user.id
    ):
        return jsonify({
            "message": "Notification not found."
        }), 404

    mark_notification_as_read(notification)

    return jsonify({
        "message": "Notification marked as read.",
        "notification": notification.to_dict()
    }), 200


@notification_bp.route(
    "/notifications/read-all",
    methods=["PUT"]
)
@jwt_required()
def read_all_notifications():

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    count = mark_all_as_read(
        current_user.id
    )

    return jsonify({
        "message": "All notifications marked as read.",
        "updated_count": count
    }), 200