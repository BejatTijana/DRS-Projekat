import pytest
import uuid
import json

from datetime import date
from io import BytesIO
from pathlib import Path
from PIL import Image

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.comment import Comment
from services.auth_service import clear_failed_attempts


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
            ("second_author", "author"),
            ("admin", "admin")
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
def author_headers(client, test_users):

    return login(
        client,
        test_users["author"]["email"]
    )


@pytest.fixture
def second_author_headers(client, test_users):

    return login(
        client,
        test_users["second_author"]["email"]
    )


@pytest.fixture
def hiker_headers(client, test_users):

    return login(
        client,
        test_users["hiker"]["email"]
    )


@pytest.fixture
def admin_headers(client, test_users):

    return login(
        client,
        test_users["admin"]["email"]
    )


@pytest.fixture
def trail_data():

    return {
        "name": f"Test trail {uuid.uuid4().hex}",
        "mountain_massif": "Fruska Gora",
        "trail_type": "circular",
        "distance_km": 12.5,
        "elevation_gain_m": 450,
        "highest_point_m": 539,
        "latitude": 45.15,
        "longitude": 19.75,
        "recommended_season": "Spring",
        "departure_time": "08:00",
        "estimated_duration_minutes": 240,
        "difficulty": "medium",
        "recommended_group_size": 5,
        "equipment": "Hiking shoes and water",
        "route_description": "Test hiking route",
        "is_marked": True,
        "has_water_source": True,
        "has_mountain_hut": False,
        "child_friendly": False,
        "pets_allowed": True
    }


@pytest.fixture
def uploaded_images():

    images = []

    yield images

    for image_path in images:

        path = (
            Path(app.root_path)
            / "uploads"
            / image_path
        )

        path.unlink(missing_ok=True)


def create_test_image(color="green"):

    buffer = BytesIO()

    image = Image.new(
        "RGB",
        (100, 100),
        color=color
    )

    image.save(buffer, format="PNG")
    buffer.seek(0)

    return buffer


def create_trail(
    client,
    headers,
    data,
    uploaded_images,
    include_image=True,
    invalid_image=False
):

    form_data = {
        "data": json.dumps(data)
    }

    if include_image:

        if invalid_image:

            form_data["image"] = (
                BytesIO(b"This is not an image"),
                "invalid.png"
            )

        else:

            form_data["image"] = (
                create_test_image(),
                "trail.png"
            )

    response = client.post(
        "/api/trails",
        headers=headers,
        data=form_data,
        content_type="multipart/form-data"
    )

    if response.status_code == 201:

        image_path = response.json["trail"]["image"]

        if image_path:
            uploaded_images.append(image_path)

    return response


@pytest.fixture
def existing_trail(
    client,
    author_headers,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        author_headers,
        trail_data,
        uploaded_images
    )

    assert response.status_code == 201

    return response.json["trail"]


# TEST 1 - Successful trail creation

def test_create_trail(
    client,
    author_headers,
    trail_data,
    uploaded_images,
    test_users
):

    response = create_trail(
        client,
        author_headers,
        trail_data,
        uploaded_images
    )

    assert response.status_code == 201

    trail = response.json["trail"]

    assert trail["name"] == trail_data["name"]
    assert trail["author_id"] == test_users["author"]["id"]
    assert trail["distance_km"] == 12.5
    assert trail["image"].startswith("trails/")

    with app.app_context():

        saved_trail = db.session.get(
            Trail,
            trail["id"]
        )

        assert saved_trail is not None
        assert saved_trail.name == trail_data["name"]


# TEST 2 - Trail image is required

def test_create_without_image(
    client,
    author_headers,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        author_headers,
        trail_data,
        uploaded_images,
        include_image=False
    )

    assert response.status_code == 400


# TEST 3 - Invalid trail image

def test_create_with_invalid_image(
    client,
    author_headers,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        author_headers,
        trail_data,
        uploaded_images,
        invalid_image=True
    )

    assert response.status_code == 400


# TEST 4 - Hiker cannot create trail

def test_hiker_cannot_create(
    client,
    hiker_headers,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        hiker_headers,
        trail_data,
        uploaded_images
    )

    assert response.status_code == 403


# TEST 5 - Admin cannot create trail

def test_admin_cannot_create(
    client,
    admin_headers,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        admin_headers,
        trail_data,
        uploaded_images
    )

    assert response.status_code == 403


# TEST 6 - Creation without authentication

def test_create_without_token(
    client,
    trail_data,
    uploaded_images
):

    response = create_trail(
        client,
        {},
        trail_data,
        uploaded_images
    )

    assert response.status_code == 401


# TEST 7 - Invalid trail fields

@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("latitude", 91),
        ("latitude", -91),
        ("longitude", 181),
        ("longitude", -181),
        ("distance_km", 0),
        ("distance_km", -5),
        ("distance_km", "12.5"),
        ("elevation_gain_m", -1),
        ("highest_point_m", 539.5),
        ("estimated_duration_minutes", 0),
        ("recommended_group_size", 0),
        ("difficulty", "invalid"),
        ("trail_type", "invalid"),
        ("departure_time", "25:00"),
        ("is_marked", "true")
    ]
)
def test_invalid_trail_fields(
    client,
    author_headers,
    trail_data,
    uploaded_images,
    field,
    value
):

    data = {
        **trail_data,
        field: value
    }

    response = create_trail(
        client,
        author_headers,
        data,
        uploaded_images
    )

    assert response.status_code == 400


# TEST 8 - Missing required field

def test_missing_trail_field(
    client,
    author_headers,
    trail_data,
    uploaded_images
):

    data = trail_data.copy()

    del data["latitude"]

    response = create_trail(
        client,
        author_headers,
        data,
        uploaded_images
    )

    assert response.status_code == 400


# TEST 9 - Unknown field

def test_unknown_trail_field(
    client,
    author_headers,
    trail_data,
    uploaded_images
):

    data = {
        **trail_data,
        "unknown_field": "invalid"
    }

    response = create_trail(
        client,
        author_headers,
        data,
        uploaded_images
    )

    assert response.status_code == 400


# TEST 10 - Get all trails

def test_get_trails(
    client,
    hiker_headers,
    existing_trail
):

    response = client.get(
        "/api/trails",
        headers=hiker_headers
    )

    assert response.status_code == 200

    assert any(
        trail["id"] == existing_trail["id"]
        for trail in response.json
    )


# TEST 11 - Get individual trail

def test_get_trail(
    client,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.get(
        f"/api/trails/{trail_id}",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["id"] == trail_id
    assert response.json["name"] == existing_trail["name"]


# TEST 12 - Get trail image

def test_get_trail_image(
    client,
    existing_trail
):

    image_path = existing_trail["image"]

    response = client.get(
        f"/api/images/{image_path}"
    )

    assert response.status_code == 200
    assert response.content_type.startswith("image/")


# TEST 13 - List trails without token

def test_get_trails_without_token(client):

    response = client.get("/api/trails")

    assert response.status_code == 401


# TEST 14 - Update own trail

def test_update_trail(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.put(
        f"/api/trails/{trail_id}",
        headers=author_headers,
        json={
            "name": "Updated test trail",
            "distance_km": 15,
            "difficulty": "demanding"
        }
    )

    assert response.status_code == 200

    trail = response.json["trail"]

    assert trail["name"] == "Updated test trail"
    assert trail["distance_km"] == 15
    assert trail["difficulty"] == "demanding"
    assert trail["image"] == existing_trail["image"]

    response = client.get(
        f"/api/trails/{trail_id}",
        headers=author_headers
    )

    assert response.json["name"] == "Updated test trail"


# TEST 15 - Invalid trail update

def test_invalid_trail_update(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.put(
        f"/api/trails/{trail_id}",
        headers=author_headers,
        json={
            "distance_km": -10
        }
    )

    assert response.status_code == 400

    response = client.get(
        f"/api/trails/{trail_id}",
        headers=author_headers
    )

    assert response.json["distance_km"] == existing_trail["distance_km"]


# TEST 16 - Cannot change trail ownership

def test_cannot_change_owner(
    client,
    author_headers,
    existing_trail,
    test_users
):

    trail_id = existing_trail["id"]

    response = client.put(
        f"/api/trails/{trail_id}",
        headers=author_headers,
        json={
            "author_id": test_users["hiker"]["id"]
        }
    )

    assert response.status_code == 400


# TEST 17 - Hiker cannot edit trail

def test_hiker_cannot_edit(
    client,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.put(
        f"/api/trails/{trail_id}",
        headers=hiker_headers,
        json={"name": "Unauthorized update"}
    )

    assert response.status_code == 403


# TEST 18 - Another author cannot edit trail

def test_other_author_cannot_edit(
    client,
    second_author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.put(
        f"/api/trails/{trail_id}",
        headers=second_author_headers,
        json={"name": "Unauthorized update"}
    )

    assert response.status_code == 403


# TEST 19 - Replace trail image

def test_replace_trail_image(
    client,
    author_headers,
    existing_trail,
    uploaded_images
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/image",
        headers=author_headers,
        data={
            "image": (
                create_test_image("blue"),
                "new-image.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    image_path = response.json["trail"]["image"]

    uploaded_images.append(image_path)

    assert image_path != existing_trail["image"]

    response = client.get(
        f"/api/images/{image_path}"
    )

    assert response.status_code == 200


# TEST 20 - Invalid replacement image

def test_invalid_replacement_image(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/image",
        headers=author_headers,
        data={
            "image": (
                BytesIO(b"Invalid image"),
                "invalid.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400


# TEST 21 - Another author cannot replace image

def test_other_author_cannot_replace_image(
    client,
    second_author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/image",
        headers=second_author_headers,
        data={
            "image": (
                create_test_image(),
                "unauthorized.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 403


# TEST 22 - Delete own trail

def test_delete_trail(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.delete(
        f"/api/trails/{trail_id}",
        headers=author_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}",
        headers=author_headers
    )

    assert response.status_code == 404

    with app.app_context():

        assert db.session.get(
            Trail,
            trail_id
        ) is None


# TEST 23 - Hiker cannot delete trail

def test_hiker_cannot_delete(
    client,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.delete(
        f"/api/trails/{trail_id}",
        headers=hiker_headers
    )

    assert response.status_code == 403


# TEST 24 - Another author cannot delete trail

def test_other_author_cannot_delete(
    client,
    second_author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.delete(
        f"/api/trails/{trail_id}",
        headers=second_author_headers
    )

    assert response.status_code == 403


# TEST 25 - Delete nonexistent trail

def test_delete_missing_trail(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    url = f"/api/trails/{trail_id}"

    assert client.delete(
        url,
        headers=author_headers
    ).status_code == 200

    assert client.delete(
        url,
        headers=author_headers
    ).status_code == 404


# TEST 26 - Add comment

def test_add_comment(
    client,
    hiker_headers,
    existing_trail,
    test_users
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers,
        json={
            "title": "Great trail",
            "text": "Beautiful hiking experience."
        }
    )

    assert response.status_code == 201

    comment = response.json["comment"]

    assert comment["title"] == "Great trail"
    assert comment["trail_id"] == trail_id
    assert comment["user_id"] == test_users["hiker"]["id"]

    with app.app_context():

        saved_comment = db.session.get(
            Comment,
            comment["id"]
        )

        assert saved_comment is not None


# TEST 27 - Get comments

def test_get_comments(
    client,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers,
        json={
            "title": "Test comment",
            "text": "Test description."
        }
    )

    assert response.status_code == 201

    response = client.get(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["title"] == "Test comment"


# TEST 28 - Empty comments

def test_empty_comments(
    client,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.get(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


# TEST 29 - Invalid comment fields

@pytest.mark.parametrize(
    "title,text",
    [
        ("", "Valid text"),
        ("   ", "Valid text"),
        ("Valid title", ""),
        ("Valid title", "   "),
        ("a" * 151, "Valid text"),
        ("Valid title", "a" * 5001),
        (None, "Valid text"),
        ("Valid title", None)
    ]
)
def test_invalid_comment(
    client,
    hiker_headers,
    existing_trail,
    title,
    text
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers,
        json={
            "title": title,
            "text": text
        }
    )

    assert response.status_code == 400


# TEST 30 - Author cannot comment on own trail

def test_comment_own_trail(
    client,
    author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=author_headers,
        json={
            "title": "Own trail",
            "text": "Test comment."
        }
    )

    assert response.status_code == 403


# TEST 31 - Another author can comment

def test_other_author_can_comment(
    client,
    second_author_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=second_author_headers,
        json={
            "title": "Nice trail",
            "text": "Great experience."
        }
    )

    assert response.status_code == 201


# TEST 32 - Admin cannot comment

def test_admin_cannot_comment(
    client,
    admin_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=admin_headers,
        json={
            "title": "Admin comment",
            "text": "Test comment."
        }
    )

    assert response.status_code == 403


# TEST 33 - Comment without authentication

def test_comment_without_token(
    client,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        json={
            "title": "Test",
            "text": "Test comment."
        }
    )

    assert response.status_code == 401


# TEST 34 - Comments deleted with trail

def test_delete_trail_cascades_comments(
    client,
    author_headers,
    hiker_headers,
    existing_trail
):

    trail_id = existing_trail["id"]

    response = client.post(
        f"/api/trails/{trail_id}/comments",
        headers=hiker_headers,
        json={
            "title": "Test comment",
            "text": "Cascade deletion test."
        }
    )

    assert response.status_code == 201

    comment_id = response.json["comment"]["id"]

    response = client.delete(
        f"/api/trails/{trail_id}",
        headers=author_headers
    )

    assert response.status_code == 200

    with app.app_context():

        assert db.session.get(
            Comment,
            comment_id
        ) is None