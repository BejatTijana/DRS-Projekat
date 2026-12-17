from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest
from PIL import Image

from app import app
from extensions import db
from models.user import User
from models.trail import Trail

from services.trail_service import validate_trail

from demo.demo_trails import (
    DEMO_TRAILS,
    get_trail_directory,
    get_trail_payload,
    prepare_trail_image,
    find_existing_trail,
    create_demo_trail,
    seed_trails,
)


def create_test_user(role):
    user = User(
        first_name="Demo",
        last_name="Test",
        email=f"trail-demo-{uuid4().hex}@example.com",
        birth_date=date(2001, 5, 10),
        gender="female",
        country="Srbija",
        street="Testna",
        street_number="10",
        role=role,
    )

    user.set_password("Test123!")

    db.session.add(user)
    db.session.flush()

    return user


@pytest.fixture
def demo_context(tmp_path, monkeypatch):
    import demo.demo_trails as demo_module

    assets = tmp_path / "assets"
    assets.mkdir()

    for data in DEMO_TRAILS:
        image = Image.new(
            "RGB",
            (200, 150),
            "#52796F",
        )

        image.save(
            assets / data["filename"],
            format="JPEG",
        )

    monkeypatch.setattr(
        demo_module,
        "ASSETS_DIRECTORY",
        assets,
    )

    monkeypatch.setattr(
        app,
        "root_path",
        str(tmp_path),
    )

    with app.app_context():
        try:
            author1 = create_test_user("author")
            author2 = create_test_user("author")
            hiker = create_test_user("hiker")
            admin = create_test_user("admin")

            users = {
                "demo-author1@example.com": author1,
                "demo-author2@example.com": author2,
            }

            yield {
                "users": users,
                "author1": author1,
                "author2": author2,
                "hiker": hiker,
                "admin": admin,
                "assets": assets,
                "root": tmp_path,
                "created_images": [],
            }

        finally:
            db.session.rollback()


def test_six_demo_trails():
    assert len(DEMO_TRAILS) == 6


def test_unique_trail_names():
    names = [
        data["name"]
        for data in DEMO_TRAILS
    ]

    assert len(set(names)) == 6


def test_unique_image_names():
    filenames = [
        data["filename"]
        for data in DEMO_TRAILS
    ]

    assert len(set(filenames)) == 6


def test_three_trails_per_author():
    first = [
        data
        for data in DEMO_TRAILS
        if data["author_email"]
        == "demo-author1@example.com"
    ]

    second = [
        data
        for data in DEMO_TRAILS
        if data["author_email"]
        == "demo-author2@example.com"
    ]

    assert len(first) == 3
    assert len(second) == 3


def test_payload_removes_metadata():
    payload = get_trail_payload(DEMO_TRAILS[0])

    assert "author_email" not in payload
    assert "filename" not in payload

    assert "name" in payload
    assert "latitude" in payload
    assert "longitude" in payload


@pytest.mark.parametrize("data", DEMO_TRAILS)
def test_all_trails_pass_validation(data):
    payload = get_trail_payload(data)

    assert validate_trail(payload) is None


def test_all_difficulty_levels():
    levels = {
        data["difficulty"]
        for data in DEMO_TRAILS
    }

    assert levels == {
        "easy",
        "medium",
        "demanding",
    }


def test_create_trail_directory(demo_context):
    directory = get_trail_directory()

    assert directory.exists()
    assert directory.is_dir()
    assert directory.name == "trails"


def test_prepare_image(demo_context):
    image_path = prepare_trail_image(
        DEMO_TRAILS[0]["filename"]
    )

    destination = (
        demo_context["root"]
        / "uploads"
        / image_path
    )

    assert destination.exists()


def test_image_format(demo_context):
    image_path = prepare_trail_image(
        DEMO_TRAILS[0]["filename"]
    )

    destination = (
        demo_context["root"]
        / "uploads"
        / image_path
    )

    with Image.open(destination) as image:
        assert image.format == "JPEG"
        assert image.mode == "RGB"


def test_large_image_resized(demo_context):
    filename = "large-test.jpg"

    image = Image.new(
        "RGB",
        (2400, 1800),
        "#344E41",
    )

    image.save(
        demo_context["assets"] / filename,
        format="JPEG",
    )

    image_path = prepare_trail_image(filename)

    destination = (
        demo_context["root"]
        / "uploads"
        / image_path
    )

    with Image.open(destination) as result:
        assert result.width <= 1600
        assert result.height <= 1000


def test_missing_image(demo_context):
    with pytest.raises(FileNotFoundError):
        prepare_trail_image("missing.jpg")


def test_invalid_image(demo_context):
    filename = "invalid.jpg"

    destination = (
        demo_context["assets"] / filename
    )

    destination.write_text(
        "This is not an image.",
        encoding="utf-8",
    )

    with pytest.raises(OSError):
        prepare_trail_image(filename)


def test_image_names_are_unique(demo_context):
    filename = DEMO_TRAILS[0]["filename"]

    first = prepare_trail_image(filename)
    second = prepare_trail_image(filename)

    assert first != second


def test_create_demo_trail(demo_context):
    author = demo_context["author1"]

    trail = create_demo_trail(
        author,
        DEMO_TRAILS[0],
        demo_context["created_images"],
    )

    assert trail.id is not None
    assert trail.author_id == author.id
    assert trail.name == DEMO_TRAILS[0]["name"]
    assert trail.image is not None


def test_created_image_is_tracked(demo_context):
    trail = create_demo_trail(
        demo_context["author1"],
        DEMO_TRAILS[0],
        demo_context["created_images"],
    )

    assert trail.image in (
        demo_context["created_images"]
    )


def test_trail_persisted(demo_context):
    trail = create_demo_trail(
        demo_context["author1"],
        DEMO_TRAILS[0],
        demo_context["created_images"],
    )

    result = db.session.get(Trail, trail.id)

    assert result is not None
    assert result.name == trail.name


def test_hiker_cannot_create_demo_trail(
    demo_context,
):
    with pytest.raises(ValueError):
        create_demo_trail(
            demo_context["hiker"],
            DEMO_TRAILS[0],
            demo_context["created_images"],
        )


def test_admin_cannot_create_demo_trail(
    demo_context,
):
    with pytest.raises(ValueError):
        create_demo_trail(
            demo_context["admin"],
            DEMO_TRAILS[0],
            demo_context["created_images"],
        )


def test_invalid_trail_data(demo_context):
    data = {
        **DEMO_TRAILS[0],
        "distance_km": -10,
    }

    with pytest.raises(ValueError):
        create_demo_trail(
            demo_context["author1"],
            data,
            demo_context["created_images"],
        )


def test_find_existing_trail(demo_context):
    author = demo_context["author1"]

    trail = create_demo_trail(
        author,
        DEMO_TRAILS[0],
        demo_context["created_images"],
    )

    existing = find_existing_trail(
        author,
        trail.name,
    )

    assert existing.id == trail.id


def test_find_nonexistent_trail(demo_context):
    result = find_existing_trail(
        demo_context["author1"],
        "Nonexistent trail",
    )

    assert result is None


def test_seed_six_trails(demo_context):
    trails = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    assert len(trails) == 6


def test_seed_correct_ownership(demo_context):
    trails = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    first_id = demo_context["author1"].id
    second_id = demo_context["author2"].id

    assert sum(
        trail.author_id == first_id
        for trail in trails
    ) == 3

    assert sum(
        trail.author_id == second_id
        for trail in trails
    ) == 3


def test_seed_all_images_exist(demo_context):
    trails = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    for trail in trails:
        path = (
            demo_context["root"]
            / "uploads"
            / trail.image
        )

        assert path.exists()


def test_seed_does_not_duplicate_trails(
    demo_context,
):
    first = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    second = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    assert [
        trail.id for trail in first
    ] == [
        trail.id for trail in second
    ]


def test_seed_does_not_duplicate_images(
    demo_context,
):
    seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    assert len(
        demo_context["created_images"]
    ) == 6


def test_existing_trail_preserved(demo_context):
    trails = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    trails[0].distance_km = 20

    db.session.flush()

    result = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    assert result[0].distance_km == 20


def test_missing_author(demo_context):
    with pytest.raises(ValueError):
        seed_trails(
            {},
            demo_context["created_images"],
        )


def test_seed_returns_trail_objects(demo_context):
    trails = seed_trails(
        demo_context["users"],
        demo_context["created_images"],
    )

    assert all(
        isinstance(trail, Trail)
        for trail in trails
    )


def test_actual_demo_assets_exist():
    directory = (
        Path(__file__).resolve().parents[1]
        / "demo"
        / "assets"
    )

    for data in DEMO_TRAILS:
        assert (
            directory / data["filename"]
        ).is_file()


@pytest.mark.parametrize("data", DEMO_TRAILS)
def test_actual_demo_assets_valid(data):
    directory = (
        Path(__file__).resolve().parents[1]
        / "demo"
        / "assets"
    )

    with Image.open(
        directory / data["filename"]
    ) as image:
        assert image.format == "JPEG"
        image.verify()