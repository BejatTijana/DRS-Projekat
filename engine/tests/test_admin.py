import pytest
import uuid

from datetime import date
from unittest.mock import Mock

from app import app
from extensions import db
from models.user import User
from models.role_request import RoleRequest
from services.auth_service import clear_failed_attempts
from services.email_service import notify_role_decision
from routes.websocket_routes import validate_admin_token


PASSWORD = "Test123!"


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def test_users():

    users = {}

    with app.app_context():

        for name, role in (
            ("hiker", "hiker"),
            ("author", "author"),
            ("admin", "admin"),
            ("second_admin", "admin")
        ):

            email = f"test-{name}-{uuid.uuid4().hex}@example.com"

            user = User(
                first_name="Test",
                last_name=name,
                email=email,
                birth_date=date(2001, 1, 1),
                gender="female",
                country="Serbia",
                street="Test street",
                street_number="10",
                role=role
            )

            user.set_password(PASSWORD)

            db.session.add(user)
            db.session.flush()

            users[name] = {
                "id": user.id,
                "email": email
            }

        db.session.commit()

    yield users

    with app.app_context():

        for data in users.values():

            clear_failed_attempts(data["email"])

            user = db.session.get(
                User,
                data["id"]
            )

            if user:
                db.session.delete(user)

        db.session.commit()


@pytest.fixture(autouse=True)
def notification_mocks(monkeypatch):

    email_mock = Mock()
    websocket_mock = Mock()

    monkeypatch.setattr(
        "services.admin_service.notify_role_decision",
        email_mock
    )

    monkeypatch.setattr(
        "services.admin_service.publish_role_request",
        websocket_mock
    )

    return {
        "email": email_mock,
        "websocket": websocket_mock
    }


def login(client, email):

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json['access_token']}"
    }


@pytest.fixture
def hiker_headers(client, test_users):

    return login(
        client,
        test_users["hiker"]["email"]
    )


@pytest.fixture
def author_headers(client, test_users):

    return login(
        client,
        test_users["author"]["email"]
    )


@pytest.fixture
def admin_headers(client, test_users):

    return login(
        client,
        test_users["admin"]["email"]
    )


@pytest.fixture
def pending_request(client, hiker_headers):

    response = client.post(
        "/api/role-requests",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 201

    return response.json["request"]["id"]


# TEST 1 - Submit role request

def test_submit_role_request(
    client, test_users, hiker_headers
):

    response = client.post(
        "/api/role-requests",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 201

    role_request = response.json["request"]

    assert role_request["status"] == "pending"
    assert role_request["user_id"] == test_users["hiker"]["id"]
    assert role_request["reviewed_by"] is None


# TEST 2 - Duplicate pending request

def test_duplicate_role_request(
    client, hiker_headers, pending_request
):

    response = client.post(
        "/api/role-requests",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 409

    with app.app_context():

        role_request = db.session.get(
            RoleRequest,
            pending_request
        )

        count = RoleRequest.query.filter_by(
            user_id=role_request.user_id,
            status="pending"
        ).count()

        assert count == 1


# TEST 3 - Author cannot request author role

def test_author_cannot_request_role(
    client, author_headers
):

    response = client.post(
        "/api/role-requests",
        headers=author_headers,
        json={}
    )

    assert response.status_code == 403


# TEST 4 - Admin cannot request author role

def test_admin_cannot_request_role(
    client, admin_headers
):

    response = client.post(
        "/api/role-requests",
        headers=admin_headers,
        json={}
    )

    assert response.status_code == 403


# TEST 5 - Request without authentication

def test_request_without_token(client):

    response = client.post(
        "/api/role-requests",
        json={}
    )

    assert response.status_code == 401


# TEST 6 - Administrator lists users

def test_admin_get_users(
    client, test_users, admin_headers
):

    response = client.get(
        "/api/admin/users",
        headers=admin_headers
    )

    assert response.status_code == 200

    ids = {
        user["id"]
        for user in response.json
    }

    for user in test_users.values():
        assert user["id"] in ids

    for user in response.json:
        assert "password_hash" not in user


# TEST 7 - Hiker cannot list users

def test_hiker_cannot_list_users(
    client, hiker_headers
):

    response = client.get(
        "/api/admin/users",
        headers=hiker_headers
    )

    assert response.status_code == 403


# TEST 8 - Administrator lists requests

def test_admin_get_requests(
    client, admin_headers, pending_request
):

    response = client.get(
        "/api/admin/role-requests",
        headers=admin_headers
    )

    assert response.status_code == 200

    requests = response.json

    assert any(
        item["id"] == pending_request
        for item in requests
    )


# TEST 9 - Hiker cannot list requests

def test_hiker_cannot_list_requests(
    client, hiker_headers
):

    response = client.get(
        "/api/admin/role-requests",
        headers=hiker_headers
    )

    assert response.status_code == 403


# TEST 10 - Approve request

def test_approve_request(
    client,
    test_users,
    admin_headers,
    pending_request
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/approve",
        headers=admin_headers,
        json={}
    )

    assert response.status_code == 200

    role_request = response.json["request"]

    assert role_request["status"] == "approved"
    assert role_request["rejection_reason"] is None
    assert role_request["reviewed_by"] == test_users["admin"]["id"]
    assert role_request["reviewed_at"] is not None

    with app.app_context():

        user = db.session.get(
            User,
            test_users["hiker"]["id"]
        )

        assert user.role == "author"


# TEST 11 - Approved user receives author role

def test_approved_user_role(
    client,
    hiker_headers,
    admin_headers,
    pending_request
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/approve",
        headers=admin_headers,
        json={}
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["role"] == "author"


# TEST 12 - Cannot approve twice

def test_approve_twice(
    client, admin_headers, pending_request
):

    url = (
        f"/api/admin/role-requests/"
        f"{pending_request}/approve"
    )

    assert client.post(
        url,
        headers=admin_headers,
        json={}
    ).status_code == 200

    assert client.post(
        url,
        headers=admin_headers,
        json={}
    ).status_code == 409


# TEST 13 - Hiker cannot approve request

def test_hiker_cannot_approve(
    client, hiker_headers, pending_request
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/approve",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 403


# TEST 14 - Reject request

def test_reject_request(
    client,
    test_users,
    admin_headers,
    pending_request
):

    reason = "Additional verification required."

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/reject",
        headers=admin_headers,
        json={"reason": reason}
    )

    assert response.status_code == 200

    role_request = response.json["request"]

    assert role_request["status"] == "rejected"
    assert role_request["rejection_reason"] == reason
    assert role_request["reviewed_by"] == test_users["admin"]["id"]
    assert role_request["reviewed_at"] is not None

    with app.app_context():

        user = db.session.get(
            User,
            test_users["hiker"]["id"]
        )

        assert user.role == "hiker"


# TEST 15 - Invalid rejection reason

@pytest.mark.parametrize(
    "reason",
    ["", "   ", None, 123, "a" * 2001]
)
def test_invalid_rejection_reason(
    client,
    admin_headers,
    pending_request,
    reason
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/reject",
        headers=admin_headers,
        json={"reason": reason}
    )

    assert response.status_code == 400

    with app.app_context():

        role_request = db.session.get(
            RoleRequest,
            pending_request
        )

        assert role_request.status == "pending"


# TEST 16 - Hiker cannot reject request

def test_hiker_cannot_reject(
    client, hiker_headers, pending_request
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/reject",
        headers=hiker_headers,
        json={"reason": "Test reason"}
    )

    assert response.status_code == 403


# TEST 17 - Submit again after rejection

def test_request_after_rejection(
    client,
    admin_headers,
    hiker_headers,
    pending_request
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/reject",
        headers=admin_headers,
        json={"reason": "Test reason"}
    )

    assert response.status_code == 200

    response = client.post(
        "/api/role-requests",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 201
    assert response.json["request"]["status"] == "pending"
    assert response.json["request"]["id"] != pending_request


# TEST 18 - Approval email notification

def test_approval_email(
    client,
    test_users,
    admin_headers,
    pending_request,
    notification_mocks
):

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/approve",
        headers=admin_headers,
        json={}
    )

    assert response.status_code == 200

    notification_mocks["email"].assert_called_once_with(
        recipient=test_users["hiker"]["email"],
        approved=True,
        reason=None
    )


# TEST 19 - Rejection email notification

def test_rejection_email(
    client,
    test_users,
    admin_headers,
    pending_request,
    notification_mocks
):

    reason = "Additional verification required."

    response = client.post(
        f"/api/admin/role-requests/{pending_request}/reject",
        headers=admin_headers,
        json={"reason": reason}
    )

    assert response.status_code == 200

    notification_mocks["email"].assert_called_once_with(
        recipient=test_users["hiker"]["email"],
        approved=False,
        reason=reason
    )


# TEST 20 - WebSocket notification triggered

def test_websocket_notification(
    client,
    hiker_headers,
    notification_mocks
):

    response = client.post(
        "/api/role-requests",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 201

    notification_mocks[
        "websocket"
    ].assert_called_once()


# TEST 21 - Approval email content

def test_approval_email_content(monkeypatch):

    enqueue_mock = Mock()

    monkeypatch.setattr(
        "services.email_service.enqueue_email",
        enqueue_mock
    )

    notify_role_decision(
        recipient="test@example.com",
        approved=True
    )

    enqueue_mock.assert_called_once()

    recipient, subject, body = enqueue_mock.call_args.args

    assert recipient == "test@example.com"
    assert subject == "Zahtjev je odobren"
    assert "odobren" in body


# TEST 22 - Rejection email content

def test_rejection_email_content(monkeypatch):

    enqueue_mock = Mock()

    monkeypatch.setattr(
        "services.email_service.enqueue_email",
        enqueue_mock
    )

    reason = "Test rejection reason."

    notify_role_decision(
        recipient="test@example.com",
        approved=False,
        reason=reason
    )

    enqueue_mock.assert_called_once()

    recipient, subject, body = enqueue_mock.call_args.args

    assert recipient == "test@example.com"
    assert subject == "Zahtjev je odbijen"
    assert reason in body


# TEST 23 - Administrator deletes user

def test_delete_user(
    client, test_users, admin_headers
):

    user_id = test_users["hiker"]["id"]

    response = client.delete(
        f"/api/admin/users/{user_id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    with app.app_context():

        assert db.session.get(
            User,
            user_id
        ) is None


# TEST 24 - Deleted user cannot use old token

def test_deleted_user_token(
    client,
    test_users,
    admin_headers,
    hiker_headers
):

    user_id = test_users["hiker"]["id"]

    response = client.delete(
        f"/api/admin/users/{user_id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me",
        headers=hiker_headers
    )

    assert response.status_code == 401


# TEST 25 - Administrator cannot delete own account

def test_admin_cannot_delete_self(
    client, test_users, admin_headers
):

    user_id = test_users["admin"]["id"]

    response = client.delete(
        f"/api/admin/users/{user_id}",
        headers=admin_headers
    )

    assert response.status_code == 403


# TEST 26 - Administrator cannot delete another admin

def test_admin_cannot_delete_admin(
    client, test_users, admin_headers
):

    user_id = test_users["second_admin"]["id"]

    response = client.delete(
        f"/api/admin/users/{user_id}",
        headers=admin_headers
    )

    assert response.status_code == 403


# TEST 27 - Hiker cannot delete users

def test_hiker_cannot_delete_user(
    client, test_users, hiker_headers
):

    user_id = test_users["author"]["id"]

    response = client.delete(
        f"/api/admin/users/{user_id}",
        headers=hiker_headers
    )

    assert response.status_code == 403


# TEST 28 - Delete nonexistent user

def test_delete_missing_user(
    client, test_users, admin_headers
):

    user_id = test_users["hiker"]["id"]

    url = f"/api/admin/users/{user_id}"

    assert client.delete(
        url,
        headers=admin_headers
    ).status_code == 200

    assert client.delete(
        url,
        headers=admin_headers
    ).status_code == 404


# TEST 29 - Valid admin WebSocket token

def test_valid_admin_websocket_token(
    admin_headers
):

    token = admin_headers[
        "Authorization"
    ].split(" ", 1)[1]

    with app.app_context():

        payload = validate_admin_token(token)

        assert payload is not None
        assert payload["type"] == "access"


# TEST 30 - Hiker WebSocket token rejected

def test_hiker_websocket_token(
    hiker_headers
):

    token = hiker_headers[
        "Authorization"
    ].split(" ", 1)[1]

    with app.app_context():

        assert validate_admin_token(token) is None


# TEST 31 - Invalid WebSocket token

def test_invalid_websocket_token():

    with app.app_context():

        assert validate_admin_token(
            "invalid-token"
        ) is None


# TEST 32 - Revoked WebSocket token

def test_revoked_websocket_token(
    client, admin_headers
):

    token = admin_headers[
        "Authorization"
    ].split(" ", 1)[1]

    response = client.post(
        "/api/auth/logout",
        headers=admin_headers
    )

    assert response.status_code == 200

    with app.app_context():

        assert validate_admin_token(token) is None