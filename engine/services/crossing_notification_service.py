from flask import current_app

from extensions import db
from models.user import User
from models.trail import Trail
from models.trail_follow import TrailFollow

from services.notification_service import (
    create_notification
)


def notify_crossing_followers(crossing):

    trail = db.session.get(
        Trail,
        crossing.trail_id
    )

    user = db.session.get(
        User,
        crossing.user_id
    )

    if trail is None or user is None:
        return 0

    followers = (
        db.session.query(TrailFollow.user_id)
        .join(
            User,
            User.id == TrailFollow.user_id
        )
        .filter(
            TrailFollow.trail_id == trail.id,
            TrailFollow.user_id != user.id,
            User.role.in_(("hiker", "author"))
        )
        .all()
    )

    follower_ids = [
        follower[0]
        for follower in followers
    ]

    trail_id = trail.id

    full_name = (
        f"{user.first_name} {user.last_name}"
    )

    title = "Novi prelazak staze"

    message = (
        f"{full_name} je evidentirao/la "
        f"novi prelazak staze {trail.name}."
    )

    sent_count = 0

    for follower_id in follower_ids:

        try:

            create_notification(
                user_id=follower_id,
                notification_type="new_crossing",
                title=title,
                message=message,
                trail_id=trail_id
            )

            sent_count += 1

        except Exception:

            db.session.rollback()

            current_app.logger.exception(
                "Failed to notify follower %s.",
                follower_id
            )

    return sent_count