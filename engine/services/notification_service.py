import json

from flask import current_app
from redis.exceptions import RedisError


ADMIN_CHANNEL = "drs:admin:notifications"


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