from types import SimpleNamespace

import pytest
from PIL import Image

from app import app
from demo.demo_profiles import (
    get_initials,
    generate_avatar,
    get_profile_directory,
    seed_profiles,
    PROFILE_COLORS,
)


@pytest.fixture
def profile_context(tmp_path, monkeypatch):

    monkeypatch.setattr(
        app,
        "root_path",
        str(tmp_path),
    )

    with app.app_context():
        yield tmp_path


def test_get_initials():

    user = SimpleNamespace(
        first_name="Ana",
        last_name="Savic",
    )

    assert get_initials(user) == "AS"


def test_initials_are_uppercase():

    user = SimpleNamespace(
        first_name="ana",
        last_name="savic",
    )

    assert get_initials(user) == "AS"


def test_profile_directory_created(profile_context):

    directory = get_profile_directory()

    assert directory.exists()
    assert directory.is_dir()
    assert directory.name == "profiles"


def test_generate_avatar(tmp_path):

    destination = tmp_path / "avatar.png"

    generate_avatar(
        "AS",
        "#344E41",
        destination,
    )

    assert destination.exists()


def test_avatar_dimensions(tmp_path):

    destination = tmp_path / "avatar.png"

    generate_avatar(
        "NP",
        "#52796F",
        destination,
    )

    with Image.open(destination) as image:

        assert image.size == (400, 400)


def test_avatar_format(tmp_path):

    destination = tmp_path / "avatar.png"

    generate_avatar(
        "MJ",
        "#936639",
        destination,
    )

    with Image.open(destination) as image:

        assert image.format == "PNG"
        assert image.mode == "RGB"


def test_avatar_background_color(tmp_path):

    destination = tmp_path / "avatar.png"

    generate_avatar(
        "LI",
        "#344E41",
        destination,
    )

    with Image.open(destination) as image:

        assert image.getpixel((0, 0)) == (
            52, 78, 65
        )


def test_all_demo_users_have_colors():

    assert len(PROFILE_COLORS) == 5


def test_seed_profiles_creates_image(
    profile_context,
    monkeypatch,
):

    monkeypatch.setattr(
        "demo.demo_profiles.db.session.flush",
        lambda: None,
    )

    user = SimpleNamespace(
        id=123,
        first_name="Ana",
        last_name="Savic",
        profile_image=None,
    )

    users = {
        "demo-hiker1@example.com": user
    }

    created = seed_profiles(users)

    assert created == 1

    assert user.profile_image == (
        "profiles/demo-avatar-123.png"
    )

    assert (
        profile_context
        / "uploads"
        / user.profile_image
    ).exists()


def test_seed_preserves_existing_image(
    profile_context,
    monkeypatch,
):

    monkeypatch.setattr(
        "demo.demo_profiles.db.session.flush",
        lambda: None,
    )

    user = SimpleNamespace(
        id=124,
        first_name="Ana",
        last_name="Savic",
        profile_image="profiles/existing.png",
    )

    created = seed_profiles({
        "demo-hiker1@example.com": user
    })

    assert created == 0

    assert user.profile_image == (
        "profiles/existing.png"
    )


def test_seed_profiles_is_repeatable(
    profile_context,
    monkeypatch,
):

    monkeypatch.setattr(
        "demo.demo_profiles.db.session.flush",
        lambda: None,
    )

    user = SimpleNamespace(
        id=125,
        first_name="Luka",
        last_name="Ilic",
        profile_image=None,
    )

    users = {
        "demo-hiker2@example.com": user
    }

    assert seed_profiles(users) == 1
    assert seed_profiles(users) == 0


def test_unknown_user_is_skipped(
    profile_context,
    monkeypatch,
):

    monkeypatch.setattr(
        "demo.demo_profiles.db.session.flush",
        lambda: None,
    )

    user = SimpleNamespace(
        id=126,
        first_name="Test",
        last_name="User",
        profile_image=None,
    )

    assert seed_profiles({
        "unknown@example.com": user
    }) == 0

    assert user.profile_image is None