import pytest
import uuid

from datetime import date

from app import app
from extensions import db
from models.user import User
from services.auth_service import clear_failed_attempts


PASSWORD = "Test123!"


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def test_user():
    email = f"test-{uuid.uuid4().hex}@example.com"

    with app.app_context():

        user = User(
            first_name="Test",
            last_name="User",
            email=email,
            birth_date=date(2000, 1, 1),
            gender="female",
            country="Serbia",
            street="Test street",
            street_number="10",
            role="hiker"
        )

        user.set_password(PASSWORD)

        db.session.add(user)
        db.session.commit()

        user_id = user.id

    yield email

    with app.app_context():

        clear_failed_attempts(email)

        user = db.session.get(User, user_id)

        if user:
            db.session.delete(user)
            db.session.commit()


def login(client, email, password=PASSWORD):
    return client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )


# TEST 1 - Successful login

def test_successful_login(client, test_user):

    response = login(client, test_user)

    assert response.status_code == 200
    assert "access_token" in response.json
    assert "password_hash" not in response.json["user"]


# TEST 2 - Wrong password

def test_wrong_password(client, test_user):

    response = login(client, test_user, "wrong")

    assert response.status_code == 401


# TEST 3 - Account lockout

def test_account_lockout(client, test_user):

    assert login(
        client, test_user, "wrong"
    ).status_code == 401

    assert login(
        client, test_user, "wrong"
    ).status_code == 401

    response = login(client, test_user, "wrong")

    assert response.status_code == 429
    assert 0 < response.json["retry_after"] <= 900

    response = login(client, test_user)

    assert response.status_code == 429


# TEST 4 - Reset failed login attempts

def test_successful_login_clears_attempts(client, test_user):

    login(client, test_user, "wrong")
    login(client, test_user, "wrong")

    assert login(client, test_user).status_code == 200

    assert login(
        client, test_user, "wrong"
    ).status_code == 401


# TEST 5 - Missing JWT token

def test_missing_token(client):

    response = client.get("/api/auth/verify")

    assert response.status_code == 401


# TEST 6 - Logout and JWT blacklist

def test_logout(client, test_user):

    response = login(client, test_user)

    token = response.json["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get(
        "/api/auth/verify",
        headers=headers
    )

    assert response.status_code == 200

    response = client.post(
        "/api/auth/logout",
        headers=headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/auth/verify",
        headers=headers
    )

    assert response.status_code == 401


# TEST 7 - Deleted user

def test_deleted_user(client, test_user):

    response = login(client, test_user)

    token = response.json["access_token"]

    with app.app_context():

        user = User.query.filter_by(
            email=test_user
        ).first()

        db.session.delete(user)
        db.session.commit()

    response = client.get(
        "/api/auth/verify",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401