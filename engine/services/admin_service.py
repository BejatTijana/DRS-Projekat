from datetime import datetime, timezone

from flask import current_app
from redis.exceptions import RedisError

from extensions import db
from models.role_request import RoleRequest
from models.user import User
from models.trail import Trail

from services.email_service import notify_role_decision
from services.notification_service import publish_role_request
from services.author_cache_service import invalidate_top_authors
from services.popular_trails_service import invalidate_popular_trails


def create_role_request(user):

    user = db.session.execute(
        db.select(User)
        .filter_by(id=user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()

    if user.role != "hiker":
        raise ValueError(
            "Only hikers can request the author role."
        )

    existing_request = RoleRequest.query.filter_by(
        user_id=user.id,
        status="pending"
    ).first()

    if existing_request:
        raise ValueError(
            "You already have a pending request."
        )

    role_request = RoleRequest(
        user_id=user.id,
        status="pending"
    )

    db.session.add(role_request)
    db.session.commit()

    publish_role_request(role_request)

    return role_request


def review_role_request(
    request_id,
    admin_id,
    approved,
    reason=None
):

    role_request = db.session.execute(
        db.select(RoleRequest)
        .filter_by(id=request_id)
        .with_for_update()
    ).scalar_one_or_none()

    if role_request is None:
        raise LookupError("Role request not found.")

    if role_request.status != "pending":
        raise ValueError(
            "This request has already been reviewed."
        )

    user = db.session.execute(
        db.select(User)
        .filter_by(id=role_request.user_id)
        .with_for_update()
    ).scalar_one_or_none()

    if user is None:
        raise LookupError("User not found.")

    if user.role != "hiker":
        raise ValueError(
            "User is no longer eligible."
        )

    if approved:
        user.role = "author"
        role_request.status = "approved"
        role_request.rejection_reason = None

    else:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(
                "Rejection reason is required."
            )

        if len(reason.strip()) > 2000:
            raise ValueError(
                "Rejection reason is too long."
            )

        role_request.status = "rejected"
        role_request.rejection_reason = reason.strip()

    role_request.reviewed_by = admin_id

    role_request.reviewed_at = datetime.now(
        timezone.utc
    )

    recipient = user.email
    rejection_reason = role_request.rejection_reason

    db.session.commit()

    if approved:
        invalidate_top_authors()

    try:
        notify_role_decision(
            recipient=recipient,
            approved=approved,
            reason=rejection_reason
        )

    except RedisError:
        current_app.logger.exception(
            "Role decision saved, but email "
            "could not be queued."
        )

    return role_request


def delete_user_account(user_id, admin_id):

    if user_id == admin_id:
        raise ValueError(
            "You cannot delete your own account."
        )

    user = db.session.execute(
        db.select(User)
        .filter_by(id=user_id)
        .with_for_update()
    ).scalar_one_or_none()

    if user is None:
        raise LookupError("User not found.")

    if user.role == "admin":
        raise ValueError(
            "Administrator accounts cannot be deleted."
        )

    db.session.delete(user)
    db.session.commit()

    invalidate_popular_trails()
    invalidate_top_authors()


def get_admin_statistics():

    hikers = User.query.filter_by(
        role="hiker"
    ).count()

    authors = User.query.filter_by(
        role="author"
    ).count()

    total_trails = Trail.query.count()

    return {
        "total_users": hikers + authors,
        "total_hikers": hikers,
        "total_authors": authors,
        "total_trails": total_trails
    }