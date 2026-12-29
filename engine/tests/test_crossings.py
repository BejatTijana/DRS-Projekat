import io
import json
import pytest

from datetime import date, timedelta
from pathlib import Path
from PIL import Image

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.trail_crossing import TrailCrossing

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


@pytest.fixture
def crossing_data():
    return {
        "crossing_date": date.today().isoformat(),
        "duration_minutes": 150,
        "distance_km": 12.5,
        "weather": "sunny"
    }


@pytest.fixture
def crossing(
    client, test_data, hiker_headers, crossing_data
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json=crossing_data
    )

    assert response.status_code == 201

    return response.json["crossing"]


@pytest.fixture
def image_files():
    paths = []

    yield paths

    for image_path in paths:
        (
            Path(app.root_path)
            / "uploads"
            / image_path
        ).unlink(missing_ok=True)


def create_test_image():
    image = io.BytesIO()

    Image.new(
        "RGB",
        (100, 100),
        "green"
    ).save(image, format="PNG")

    image.seek(0)

    return image


def test_create_crossing(
    crossing, crossing_data, test_data
):
    assert crossing["trail_id"] == test_data["trail_id"]
    assert crossing["user_id"] == test_data["users"]["hiker"]["id"]
    assert crossing["duration_minutes"] == 150
    assert crossing["distance_km"] == 12.5
    assert crossing["weather"] == "sunny"
    assert crossing["image"] is None

    with app.app_context():
        saved = db.session.get(
            TrailCrossing,
            crossing["id"]
        )

        assert saved is not None


def test_author_can_create_crossing(
    client, test_data, author_headers, crossing_data
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=author_headers,
        json=crossing_data
    )

    assert response.status_code == 201

    assert response.json["crossing"]["user_id"] == (
        test_data["users"]["author"]["id"]
    )


def test_multiple_crossings(
    client, test_data, hiker_headers, crossing_data
):
    for _ in range(2):
        response = client.post(
            f"/api/trails/{test_data['trail_id']}/crossings",
            headers=hiker_headers,
            json=crossing_data
        )

        assert response.status_code == 201

    response = client.get(
        "/api/users/me/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 2


def test_get_my_crossings(
    client, hiker_headers, crossing
):
    response = client.get(
        "/api/users/me/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["id"] == crossing["id"]


def test_empty_diary(client, hiker_headers):
    response = client.get(
        "/api/users/me/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


def test_diary_is_user_specific(
    client, author_headers, crossing
):
    response = client.get(
        "/api/users/me/crossings",
        headers=author_headers
    )

    assert response.status_code == 200
    assert response.json == []


def test_get_trail_crossings(
    client, test_data, author_headers, crossing
):
    response = client.get(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=author_headers
    )

    assert response.status_code == 200
    assert response.json["count"] == 1

    assert response.json["crossings"][0]["id"] == (
        crossing["id"]
    )


def test_empty_trail_crossings(
    client, test_data, hiker_headers
):
    response = client.get(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["count"] == 0
    assert response.json["crossings"] == []
    assert response.json["fastest_crossing"] is None


def test_fastest_crossing(
    client, test_data, hiker_headers, crossing_data
):
    for duration in (150, 90, 120):
        data = {
            **crossing_data,
            "duration_minutes": duration
        }

        response = client.post(
            f"/api/trails/{test_data['trail_id']}/crossings",
            headers=hiker_headers,
            json=data
        )

        assert response.status_code == 201

    response = client.get(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["count"] == 3

    assert response.json["fastest_crossing"][
        "duration_minutes"
    ] == 90


def test_update_crossing(
    client, hiker_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers,
        json={
            "duration_minutes": 120,
            "distance_km": 14,
            "weather": "cloudy"
        }
    )

    assert response.status_code == 200

    updated = response.json["crossing"]

    assert updated["duration_minutes"] == 120
    assert updated["distance_km"] == 14
    assert updated["weather"] == "cloudy"

    assert updated["crossing_date"] == (
        crossing["crossing_date"]
    )


def test_record_changes_after_update(
    client, test_data, hiker_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers,
        json={"duration_minutes": 80}
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200

    assert response.json["fastest_crossing"][
        "duration_minutes"
    ] == 80


def test_delete_crossing(
    client, hiker_headers, crossing
):
    response = client.delete(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers
    )

    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(
            TrailCrossing,
            crossing["id"]
        ) is None


def test_record_changes_after_delete(
    client, test_data, hiker_headers, crossing_data,
    crossing
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json={
            **crossing_data,
            "duration_minutes": 90
        }
    )

    assert response.status_code == 201

    fastest_id = response.json["crossing"]["id"]

    response = client.delete(
        f"/api/crossings/{fastest_id}",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers
    )

    assert response.status_code == 200

    assert response.json["fastest_crossing"]["id"] == (
        crossing["id"]
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("duration_minutes", 0),
        ("duration_minutes", -10),
        ("duration_minutes", 2.5),
        ("duration_minutes", "120"),
        ("duration_minutes", True),
        ("duration_minutes", None),
        ("duration_minutes", 2147483648),
        ("distance_km", 0),
        ("distance_km", -5),
        ("distance_km", "12.5"),
        ("distance_km", True),
        ("distance_km", None),
        ("distance_km", 1000001),
        ("weather", "storm"),
        ("weather", ""),
        ("weather", None),
        ("crossing_date", "invalid"),
        ("crossing_date", "2026-02-30"),
        ("crossing_date", None)
    ]
)
def test_invalid_crossing(
    client, test_data, hiker_headers,
    crossing_data, field, value
):
    data = {
        **crossing_data,
        field: value
    }

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json=data
    )

    assert response.status_code == 400


def test_future_crossing_date(
    client, test_data, hiker_headers, crossing_data
):
    tomorrow = date.today() + timedelta(days=1)

    data = {
        **crossing_data,
        "crossing_date": tomorrow.isoformat()
    }

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json=data
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "field",
    [
        "crossing_date",
        "duration_minutes",
        "distance_km",
        "weather"
    ]
)
def test_missing_required_field(
    client, test_data, hiker_headers,
    crossing_data, field
):
    crossing_data.pop(field)

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json=crossing_data
    )

    assert response.status_code == 400


def test_unknown_crossing_field(
    client, test_data, hiker_headers, crossing_data
):
    crossing_data["user_id"] = 999

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        json=crossing_data
    )

    assert response.status_code == 400


def test_invalid_update_preserves_data(
    client, hiker_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers,
        json={
            "duration_minutes": -10,
            "weather": "rain"
        }
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            TrailCrossing,
            crossing["id"]
        )

        assert saved.duration_minutes == 150
        assert saved.weather == "sunny"


def test_empty_update(
    client, hiker_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers,
        json={}
    )

    assert response.status_code == 400


def test_cannot_change_crossing_owner(
    client, hiker_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers,
        json={"user_id": 999}
    )

    assert response.status_code == 400


def test_cannot_edit_other_crossing(
    client, author_headers, crossing
):
    response = client.put(
        f"/api/crossings/{crossing['id']}",
        headers=author_headers,
        json={"duration_minutes": 30}
    )

    assert response.status_code == 403


def test_cannot_delete_other_crossing(
    client, author_headers, crossing
):
    response = client.delete(
        f"/api/crossings/{crossing['id']}",
        headers=author_headers
    )

    assert response.status_code == 403


def test_admin_cannot_create_crossing(
    client, test_data, admin_headers, crossing_data
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=admin_headers,
        json=crossing_data
    )

    assert response.status_code == 403


def test_admin_cannot_access_personal_diary(
    client, admin_headers
):
    response = client.get(
        "/api/users/me/crossings",
        headers=admin_headers
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "method",
    ["PUT", "DELETE"]
)
def test_admin_cannot_modify_crossing(
    client, admin_headers, crossing, method
):
    response = client.open(
        f"/api/crossings/{crossing['id']}",
        method=method,
        headers=admin_headers,
        json={"duration_minutes": 30}
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "method",
    ["GET", "POST"]
)
def test_missing_trail(
    client, hiker_headers, crossing_data, method
):
    response = client.open(
        "/api/trails/2147483647/crossings",
        method=method,
        headers=hiker_headers,
        json=crossing_data
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "method",
    ["PUT", "DELETE"]
)
def test_missing_crossing(
    client, hiker_headers, method
):
    response = client.open(
        "/api/crossings/2147483647",
        method=method,
        headers=hiker_headers,
        json={"duration_minutes": 100}
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "/api/trails/1/crossings"),
        ("GET", "/api/trails/1/crossings"),
        ("GET", "/api/users/me/crossings"),
        ("PUT", "/api/crossings/1"),
        ("DELETE", "/api/crossings/1"),
        ("POST", "/api/crossings/1/image")
    ]
)
def test_crossing_without_token(
    client, method, path
):
    response = client.open(
        path,
        method=method
    )

    assert response.status_code == 401


def test_create_crossing_with_image(
    client, test_data, hiker_headers,
    crossing_data, image_files
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        data={
            "data": json.dumps(crossing_data),
            "image": (
                create_test_image(),
                "crossing.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 201

    image_path = response.json["crossing"]["image"]

    image_files.append(image_path)

    assert image_path.startswith("crossings/")

    response = client.get(
        f"/api/images/{image_path}"
    )

    assert response.status_code == 200
    assert response.content_type == "image/png"
    response.close()


def test_upload_crossing_image(
    client, hiker_headers, crossing, image_files
):
    response = client.post(
        f"/api/crossings/{crossing['id']}/image",
        headers=hiker_headers,
        data={
            "image": (
                create_test_image(),
                "crossing.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    image_path = response.json["crossing"]["image"]

    image_files.append(image_path)

    assert image_path.startswith("crossings/")

    assert (
        Path(app.root_path)
        / "uploads"
        / image_path
    ).is_file()


def test_replace_crossing_image(
    client, hiker_headers, crossing, image_files
):
    paths = []

    for _ in range(2):
        response = client.post(
            f"/api/crossings/{crossing['id']}/image",
            headers=hiker_headers,
            data={
                "image": (
                    create_test_image(),
                    "crossing.png"
                )
            },
            content_type="multipart/form-data"
        )

        assert response.status_code == 200

        image_path = response.json["crossing"]["image"]

        paths.append(image_path)
        image_files.append(image_path)

    assert paths[0] != paths[1]

    directory = Path(app.root_path) / "uploads"

    assert not (directory / paths[0]).exists()
    assert (directory / paths[1]).is_file()


def test_delete_crossing_removes_image(
    client, hiker_headers, crossing, image_files
):
    response = client.post(
        f"/api/crossings/{crossing['id']}/image",
        headers=hiker_headers,
        data={
            "image": (
                create_test_image(),
                "crossing.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 200

    image_path = response.json["crossing"]["image"]

    image_files.append(image_path)

    response = client.delete(
        f"/api/crossings/{crossing['id']}",
        headers=hiker_headers
    )

    assert response.status_code == 200

    assert not (
        Path(app.root_path)
        / "uploads"
        / image_path
    ).exists()


def test_invalid_crossing_image(
    client, hiker_headers, crossing
):
    response = client.post(
        f"/api/crossings/{crossing['id']}/image",
        headers=hiker_headers,
        data={
            "image": (
                io.BytesIO(b"Not an image"),
                "invalid.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            TrailCrossing,
            crossing["id"]
        )

        assert saved.image is None


def test_missing_image(
    client, hiker_headers, crossing
):
    response = client.post(
        f"/api/crossings/{crossing['id']}/image",
        headers=hiker_headers
    )

    assert response.status_code == 400


def test_cannot_upload_image_to_other_crossing(
    client, author_headers, crossing
):
    response = client.post(
        f"/api/crossings/{crossing['id']}/image",
        headers=author_headers,
        data={
            "image": (
                create_test_image(),
                "crossing.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 403


def test_invalid_multipart_data(
    client, test_data, hiker_headers
):
    response = client.post(
        f"/api/trails/{test_data['trail_id']}/crossings",
        headers=hiker_headers,
        data={
            "data": "invalid JSON",
            "image": (
                create_test_image(),
                "crossing.png"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 400


def test_delete_user_removes_crossings(
    crossing, test_data
):
    user_id = test_data["users"]["hiker"]["id"]

    with app.app_context():
        user = db.session.get(User, user_id)

        db.session.delete(user)
        db.session.commit()

        assert TrailCrossing.query.filter_by(
            user_id=user_id
        ).count() == 0

        assert db.session.get(
            Trail,
            test_data["trail_id"]
        ) is not None


def test_delete_trail_removes_crossings(
    crossing, test_data
):
    trail_id = test_data["trail_id"]

    with app.app_context():
        trail = db.session.get(Trail, trail_id)

        db.session.delete(trail)
        db.session.commit()

        assert TrailCrossing.query.filter_by(
            trail_id=trail_id
        ).count() == 0