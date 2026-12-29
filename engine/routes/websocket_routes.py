import json
import time

from flask import current_app
from flask_jwt_extended import decode_token
from simple_websocket import ConnectionClosed

from extensions import db, sock
from models.user import User

from services.auth_service import is_token_revoked

from services.notification_service import (
    ADMIN_CHANNEL,
    user_notification_channel
)


def validate_token(token, allowed_roles):

    try:
        payload = decode_token(token)

        if payload.get("type") != "access":
            return None

        if is_token_revoked(payload["jti"]):
            return None

        user = db.session.get(
            User,
            int(payload["sub"])
        )

        if user is None:
            return None

        if user.role not in allowed_roles:
            return None

        return payload

    except Exception:
        return None

    finally:
        db.session.remove()


def validate_admin_token(token):

    return validate_token(
        token,
        ("admin",)
    )


def validate_user_token(token):

    return validate_token(
        token,
        ("hiker", "author")
    )


def receive_token(ws):

    raw_message = ws.receive(timeout=10)

    if raw_message is None:
        return None

    try:
        data = json.loads(raw_message)

    except (ValueError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    token = data.get("token")

    if not isinstance(token, str):
        return None

    return token


def handle_notifications(
    ws,
    validator,
    channel_builder,
    connected_message,
    error_message
):

    pubsub = None

    try:
        token = receive_token(ws)

        if token is None:
            ws.close()
            return

        payload = validator(token)

        if payload is None:
            ws.send(json.dumps({
                "type": "error",
                "message": error_message
            }))

            ws.close()
            return

        redis_client = current_app.extensions[
            "redis_client"
        ]

        pubsub = redis_client.pubsub(
            ignore_subscribe_messages=True
        )

        channel = channel_builder(payload)

        pubsub.subscribe(channel)

        ws.send(json.dumps({
            "type": "connected",
            "message": connected_message
        }))

        next_validation = time.monotonic() + 5

        while ws.connected:

            if time.time() >= payload["exp"]:
                ws.close()
                break

            if time.monotonic() >= next_validation:

                if validator(token) is None:
                    ws.close()
                    break

                next_validation = (
                    time.monotonic() + 5
                )

            message = pubsub.get_message(
                timeout=1
            )

            if (
                message
                and message["type"] == "message"
            ):

                if validator(token) is None:
                    ws.close()
                    break

                ws.send(message["data"])

    except ConnectionClosed:
        pass

    except Exception:
        current_app.logger.exception(
            "Notification WebSocket error."
        )

    finally:
        if pubsub is not None:
            pubsub.close()


def register_websocket_routes(app):

    @sock.route("/ws/admin")
    def admin_notifications(ws):

        handle_notifications(
            ws,
            validate_admin_token,
            lambda payload: ADMIN_CHANNEL,
            "Admin WebSocket connected.",
            "Administrator access required."
        )

    @sock.route("/ws/notifications")
    def user_notifications(ws):

        handle_notifications(
            ws,
            validate_user_token,
            lambda payload: user_notification_channel(
                int(payload["sub"])
            ),
            "User WebSocket connected.",
            "User access required."
        )