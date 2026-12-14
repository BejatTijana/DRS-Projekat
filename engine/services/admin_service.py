from extensions import db
from models.role_request import RoleRequest
from models.user import User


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

    return role_request