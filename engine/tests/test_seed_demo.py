import pytest

from app import app
from extensions import db
from models.user import User
from models.role_request import RoleRequest

from demo.demo_users import (
    DEMO_USERS,
    DEMO_PASSWORD,
    seed_users,
)
from demo.demo_admin import seed_admin_requests


@pytest.fixture
def demo_context(monkeypatch):
    import demo.demo_users as demo_module

    test_users = [
        {
            **data,
            "email": data["email"].replace(
                "demo-", "seed-test-"
            ),
        }
        for data in DEMO_USERS
    ]

    monkeypatch.setattr(
        demo_module, "DEMO_USERS", test_users
    )

    with app.app_context():
        try:
            yield test_users
        finally:
            db.session.rollback()


def test_seed_creates_five_users(demo_context):
    users = seed_users()

    assert len(users) == 5


def test_seed_creates_correct_roles(demo_context):
    users = seed_users()

    roles = [user.role for user in users.values()]

    assert roles.count("admin") == 1
    assert roles.count("author") == 2
    assert roles.count("hiker") == 2


def test_seed_hashes_passwords(demo_context):
    users = seed_users()

    for user in users.values():
        assert user.password_hash != DEMO_PASSWORD
        assert user.check_password(DEMO_PASSWORD)


def test_seed_does_not_duplicate_users(demo_context):
    first = seed_users()
    first_ids = {
        email: user.id
        for email, user in first.items()
    }

    second = seed_users()
    second_ids = {
        email: user.id
        for email, user in second.items()
    }

    assert first_ids == second_ids

    for email in first_ids:
        assert User.query.filter_by(
            email=email
        ).count() == 1


def test_seed_preserves_existing_user(demo_context):
    users = seed_users()

    user = users["seed-test-hiker1@example.com"]
    user.first_name = "Promijenjeno"

    db.session.flush()

    users = seed_users()

    assert (
        users["seed-test-hiker1@example.com"].first_name
        == "Promijenjeno"
    )


def test_seed_creates_pending_request(demo_context):
    users = seed_users()

    hiker = users["seed-test-hiker2@example.com"]

    seed_admin_requests({
        "demo-hiker2@example.com": hiker
    })

    role_request = RoleRequest.query.filter_by(
        user_id=hiker.id,
        status="pending",
    ).first()

    assert role_request is not None


def test_seed_does_not_duplicate_requests(demo_context):
    users = seed_users()

    hiker = users["seed-test-hiker2@example.com"]

    mapped_users = {
        "demo-hiker2@example.com": hiker
    }

    seed_admin_requests(mapped_users)
    seed_admin_requests(mapped_users)

    count = RoleRequest.query.filter_by(
        user_id=hiker.id,
        status="pending",
    ).count()

    assert count == 1


def test_seed_skips_author_request(demo_context):
    users = seed_users()

    hiker = users["seed-test-hiker2@example.com"]
    hiker.role = "author"

    db.session.flush()

    seed_admin_requests({
        "demo-hiker2@example.com": hiker
    })

    count = RoleRequest.query.filter_by(
        user_id=hiker.id
    ).count()

    assert count == 0