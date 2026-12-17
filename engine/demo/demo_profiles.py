from pathlib import Path

from flask import current_app
from PIL import Image, ImageDraw, ImageFont

from extensions import db


PROFILE_COLORS = {
    "demo-admin@example.com": "#344E41",
    "demo-author1@example.com": "#52796F",
    "demo-author2@example.com": "#936639",
    "demo-hiker1@example.com": "#A26769",
    "demo-hiker2@example.com": "#486581",
}


def get_initials(user):
    return (
        user.first_name[0] + user.last_name[0]
    ).upper()


def get_profile_directory():
    directory = (
        Path(current_app.root_path)
        / "uploads"
        / "profiles"
    )

    directory.mkdir(parents=True, exist_ok=True)

    return directory


def generate_avatar(initials, color, destination):
    image = Image.new("RGB", (400, 400), color)

    draw = ImageDraw.Draw(image)

    font = ImageFont.load_default(size=120)

    draw.ellipse(
        (25, 25, 375, 375),
        outline="#FFFFFF",
        width=4,
    )

    draw.text(
        (200, 200),
        initials,
        fill="#FFFFFF",
        font=font,
        anchor="mm",
    )

    image.save(destination, format="PNG")


def seed_profiles(users):
    directory = get_profile_directory()

    created = 0

    for email, user in users.items():

        if email not in PROFILE_COLORS:
            continue

        if user.profile_image:
            print(f"[EXISTS] Profile image: {email}")
            continue

        filename = f"demo-avatar-{user.id}.png"

        destination = directory / filename

        generate_avatar(
            get_initials(user),
            PROFILE_COLORS[email],
            destination,
        )

        user.profile_image = f"profiles/{filename}"

        created += 1

        print(f"[CREATED] Profile image: {email}")

    db.session.flush()

    return created