import json
import time

from flask import current_app
from flask_jwt_extended import decode_token
from simple_websocket import ConnectionClosed

from extensions import db, sock
from models.user import User

from services.auth_service import is_token_revoked
from services.notification_service import ADMIN_CHANNEL


def validate_admin_token(token):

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

        if user is None or user.role != "admin":
            return None

        return payload

    except Exception:
        return None

    finally:
        db.session.remove()


def register_websocket_routes(app):

    @sock.route("/ws/admin")
    def admin_notifications(ws):

        pubsub = None

        try:
            raw_message = ws.receive(timeout=10)

            if raw_message is None:
                ws.close()
                return

            try:
                data = json.loads(raw_message)

            except (ValueError, TypeError):
                ws.close()
                return

            if not isinstance(data, dict):
                ws.close()
                return

            token = data.get("token")

            if not isinstance(token, str):
                ws.close()
                return

            payload = validate_admin_token(token)

            if payload is None:
                ws.send(json.dumps({
                    "type": "error",
                    "message": "Administrator access required."
                }))

                ws.close()
                return

            redis_client = current_app.extensions[
                "redis_client"
            ]

            pubsub = redis_client.pubsub(
                ignore_subscribe_messages=True
            )

            pubsub.subscribe(ADMIN_CHANNEL)

            ws.send(json.dumps({
                "type": "connected",
                "message": "Admin WebSocket connected."
            }))

            next_validation = time.monotonic() + 5

            while ws.connected:

                if time.time() >= payload["exp"]:
                    ws.close()
                    break

                if time.monotonic() >= next_validation:

                    if validate_admin_token(token) is None:
                        ws.close()
                        break

                    next_validation = (
                        time.monotonic() + 5
                    )

                message = pubsub.get_message(
                    timeout=1
                )

                if (
                    message and
                    message["type"] == "message"
                ):
                    if validate_admin_token(token) is None:
                        ws.close()
                        break

                    ws.send(message["data"])

        except ConnectionClosed:
            pass

        except Exception:
            current_app.logger.exception(
                "Admin WebSocket error."
            )

        finally:
            if pubsub is not None:
                pubsub.close()