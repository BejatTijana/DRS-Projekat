import pytest
import uuid

from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from PIL import Image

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
def registration_data():
    email = f"test-user-{uuid.uuid4().hex}@example.com"

    data = {
        "first_name": "Ana",
        "last_name": "Jovanovic",
        "email": email,
        "password": PASSWORD,
        "birth_date": "2001-06-10",
        "gender": "female",
        "country": "Serbia",
        "street": "Dunavska",
        "street_number": "15"
    }

    yield data

    with app.app_context():
        clear_failed_attempts(email)

        user = User.query.filter_by(email=email).first()

        if user:
            if user.profile_image:
                image_path = (
                    Path(app.root_path)
                    / "uploads"
                    / user.profile_image
                )

                image_path.unlink(missing_ok=True)

            db.session.delete(user)
            db.session.commit()


@pytest.fixture
def registered_user(client, registration_data):
    response = client.post(
        "/api/auth/register",
        json=registration_data
    )

    assert response.status_code == 201

    return registration_data


@pytest.fixture
def auth_headers(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": registered_user["email"],
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    token = response.json["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def create_test_image():
    buffer = BytesIO()

    image = Image.new(
        "RGB",
        (100, 100),
        color="green"
    )

    image.save(buffer, format="PNG")
    buffer.seek(0)

    return buffer


# TEST 1 - Successful registration

def test_successful_registration(client, registration_data):

    response = client.post(
        "/api/auth/register",
        json=registration_data
    )

    assert response.status_code == 201
    assert response.json["user"]["email"] == registration_data["email"]
    assert "password_hash" not in response.json["user"]


# TEST 2 - Duplicate email

def test_duplicate_email(client, registered_user):

    response = client.post(
        "/api/auth/register",
        json=registered_user
    )

    assert response.status_code == 409


# TEST 3 - Invalid email

def test_invalid_email(client, registration_data):

    data = {
        **registration_data,
        "email": "invalid-email"
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 4 - Short password

def test_short_password(client, registration_data):

    data = {
        **registration_data,
        "password": "123"
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 5 - Long password

def test_long_password(client, registration_data):

    data = {
        **registration_data,
        "password": "a" * 129
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 6 - Invalid birth date

def test_invalid_birth_date(client, registration_data):

    data = {
        **registration_data,
        "birth_date": "invalid-date"
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 7 - Future birth date

def test_future_birth_date(client, registration_data):

    data = {
        **registration_data,
        "birth_date": (
            date.today() + timedelta(days=1)
        ).isoformat()
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 8 - Invalid gender

def test_invalid_gender(client, registration_data):

    data = {
        **registration_data,
        "gender": "invalid"
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 9 - Missing required field

def test_missing_required_field(client, registration_data):

    data = registration_data.copy()
    del data["first_name"]

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 400


# TEST 10 - Default hiker role

def test_default_role(client, registration_data):

    data = {
        **registration_data,
        "role": "admin"
    }

    response = client.post(
        "/api/auth/register",
        json=data
    )

    assert response.status_code == 201
    assert response.json["user"]["role"] == "hiker"


# TEST 11 - Password hashing

def test_password_is_hashed(client, registered_user):

    with app.app_context():

        user = User.query.filter_by(
            email=registered_user["email"]
        ).first()

        assert user is not None
        assert user.password_hash != PASSWORD
        assert user.check_password(PASSWORD)


# TEST 12 - Get profile

def test_get_profile(client, registered_user, auth_headers):

    response = client.get(
        "/api/users/me",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json["email"] == registered_user["email"]
    assert "password_hash" not in response.json


# TEST 13 - Unauthorized profile access

def test_profile_without_token(client):

    response = client.get("/api/users/me")

    assert response.status_code == 401


# TEST 14 - Update profile

def test_update_profile(client, auth_headers):

    response = client.put(
        "/api/users/me",
        headers=auth_headers,
        json={
            "first_name": "Marija",
            "street_number": "25"
        }
    )

    assert response.status_code == 200
    assert response.json["user"]["first_name"] == "Marija"
    assert response.json["user"]["street_number"] == "25"

    response = client.get(
        "/api/users/me",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json["first_name"] == "Marija"
    assert response.json["street_number"] == "25"


# TEST 15 - Invalid profile update

def test_invalid_profile_update(client, auth_headers):

    response = client.put(
        "/api/users/me",
        headers=auth_headers,
        json={
            "first_name": ""
        }
    )

    assert response.status_code == 400


# TEST 16 - Forbidden role modification

def test_forbidden_role_modification(client, auth_headers):

    response = client.put(
        "/api/users/me",
        headers=auth_headers,
        json={
            "role": "admin"
        }
    )

    assert response.status_code == 400

    response = client.get(
        "/api/users/me",
        headers=auth_headers
    )

    assert response.json["role"] == "hiker"


# TEST 17 - Profile image upload

def test_profile_image_upload(client, auth_headers):

    response = client.post(
        "/api/users/me/image",
        headers=auth_headers,
        data={
            "image": (
                create_test_image(),
                "profile.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    image_path = response.json["user"]["profile_image"]

    assert image_path is not None
    assert image_path.startswith("profiles/")

    response = client.get(
        f"/api/images/{image_path}"
    )

    assert response.status_code == 200
    assert response.content_type.startswith("image/")


# TEST 18 - Invalid profile image

def test_invalid_profile_image(client, auth_headers):

    response = client.post(
        "/api/users/me/image",
        headers=auth_headers,
        data={
            "image": (
                BytesIO(b"This is not an image"),
                "invalid.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400


# TEST 19 - Missing profile image

def test_missing_profile_image(client, auth_headers):

    response = client.post(
        "/api/users/me/image",
        headers=auth_headers,
        data={},
        content_type="multipart/form-data"
    )

    assert response.status_code == 400