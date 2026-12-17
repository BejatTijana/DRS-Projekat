from extensions import db
from models.role_request import RoleRequest


def seed_admin_requests(users):
    hiker = users["demo-hiker2@example.com"]

    if hiker.role != "hiker":
        print("[SKIPPED] User is no longer a hiker.")
        return

    existing_request = RoleRequest.query.filter_by(
        user_id=hiker.id,
        status="pending",
    ).first()

    if existing_request is not None:
        print("[EXISTS] Pending role request.")
        return

    role_request = RoleRequest(
        user_id=hiker.id,
        status="pending",
    )

    db.session.add(role_request)

    print("[CREATED] Pending role request.")