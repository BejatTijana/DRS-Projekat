from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image

from extensions import db
from models.trail import Trail
from services.trail_service import validate_trail


ASSETS_DIRECTORY = Path(__file__).resolve().parent / "assets"


DEMO_TRAILS = [
    {
        "author_email": "demo-author1@example.com",
        "filename": "fruska-gora.jpg",
        "name": "Uspon na Crveni čot",
        "mountain_massif": "Fruška gora",
        "trail_type": "circular",
        "distance_km": 12.5,
        "elevation_gain_m": 450,
        "highest_point_m": 539,
        "latitude": 45.15,
        "longitude": 19.71,
        "recommended_season": "Proljeće i jesen",
        "departure_time": "08:00",
        "estimated_duration_minutes": 240,
        "difficulty": "medium",
        "recommended_group_size": 6,
        "equipment": "Planinarske cipele, voda i ranac.",
        "route_description": (
            "Demonstraciona kružna ruta kroz šumske "
            "predjele Fruške gore, sa usponom prema "
            "Crvenom čotu i povratkom."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": True,
        "child_friendly": False,
        "pets_allowed": True,
    },
    {
        "author_email": "demo-author2@example.com",
        "filename": "tara.jpg",
        "name": "Stazama Zaovina",
        "mountain_massif": "Tara",
        "trail_type": "circular",
        "distance_km": 8.4,
        "elevation_gain_m": 280,
        "highest_point_m": 1100,
        "latitude": 43.88,
        "longitude": 19.40,
        "recommended_season": "Ljeto",
        "departure_time": "09:00",
        "estimated_duration_minutes": 180,
        "difficulty": "easy",
        "recommended_group_size": 5,
        "equipment": "Udobna obuća, voda i zaštita od sunca.",
        "route_description": (
            "Demonstraciona šetnja kroz šumske predjele "
            "u okolini Zaovinskog jezera."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": False,
        "child_friendly": True,
        "pets_allowed": True,
    },
    {
        "author_email": "demo-author1@example.com",
        "filename": "midzor.jpg",
        "name": "Uspon na Midžor",
        "mountain_massif": "Stara planina",
        "trail_type": "summit",
        "distance_km": 15,
        "elevation_gain_m": 750,
        "highest_point_m": 2169,
        "latitude": 43.39,
        "longitude": 22.68,
        "recommended_season": "Ljeto",
        "departure_time": "07:00",
        "estimated_duration_minutes": 360,
        "difficulty": "demanding",
        "recommended_group_size": 8,
        "equipment": (
            "Planinarske cipele, štapovi, slojevita "
            "odjeća, hrana i dovoljno vode."
        ),
        "route_description": (
            "Demonstracioni uspon prema najvišim "
            "predjelima Stare planine."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": False,
        "child_friendly": False,
        "pets_allowed": False,
    },
    {
        "author_email": "demo-author2@example.com",
        "filename": "kopaonik.jpg",
        "name": "Put do Pančićevog vrha",
        "mountain_massif": "Kopaonik",
        "trail_type": "summit",
        "distance_km": 9.2,
        "elevation_gain_m": 420,
        "highest_point_m": 2017,
        "latitude": 43.27,
        "longitude": 20.82,
        "recommended_season": "Ljeto i rana jesen",
        "departure_time": "08:30",
        "estimated_duration_minutes": 210,
        "difficulty": "medium",
        "recommended_group_size": 6,
        "equipment": "Planinarska obuća, voda i jakna.",
        "route_description": (
            "Demonstraciona planinarska ruta kroz "
            "visinske predjele Kopaonika."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": True,
        "child_friendly": False,
        "pets_allowed": True,
    },
    {
        "author_email": "demo-author1@example.com",
        "filename": "trem.jpg",
        "name": "Uspon na Trem",
        "mountain_massif": "Suva planina",
        "trail_type": "ridge",
        "distance_km": 17,
        "elevation_gain_m": 1050,
        "highest_point_m": 1810,
        "latitude": 43.18,
        "longitude": 22.13,
        "recommended_season": "Proljeće i jesen",
        "departure_time": "06:30",
        "estimated_duration_minutes": 420,
        "difficulty": "demanding",
        "recommended_group_size": 8,
        "equipment": (
            "Planinarske cipele, štapovi, hrana, "
            "voda i dodatna odjeća."
        ),
        "route_description": (
            "Demonstraciona zahtjevna ruta kroz "
            "planinske predjele Suve planine."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": False,
        "child_friendly": False,
        "pets_allowed": False,
    },
    {
        "author_email": "demo-author2@example.com",
        "filename": "zlatibor.jpg",
        "name": "Stazama Tornika",
        "mountain_massif": "Zlatibor",
        "trail_type": "circular",
        "distance_km": 7.5,
        "elevation_gain_m": 250,
        "highest_point_m": 1496,
        "latitude": 43.66,
        "longitude": 19.65,
        "recommended_season": "Proljeće i ljeto",
        "departure_time": "09:00",
        "estimated_duration_minutes": 150,
        "difficulty": "easy",
        "recommended_group_size": 5,
        "equipment": "Udobna obuća, voda i mali ranac.",
        "route_description": (
            "Demonstraciona kružna ruta kroz "
            "prirodne predjele Zlatibora."
        ),
        "is_marked": True,
        "has_water_source": False,
        "has_mountain_hut": False,
        "child_friendly": True,
        "pets_allowed": True,
    },
]


def get_trail_directory():
    directory = (
        Path(current_app.root_path)
        / "uploads"
        / "trails"
    )

    directory.mkdir(parents=True, exist_ok=True)

    return directory


def get_trail_payload(data):
    return {
        key: value
        for key, value in data.items()
        if key not in ("author_email", "filename")
    }


def prepare_trail_image(filename):
    source = ASSETS_DIRECTORY / filename

    if not source.is_file():
        raise FileNotFoundError(
            f"Demo image not found: {filename}"
        )

    directory = get_trail_directory()

    destination_name = f"demo-{uuid4().hex}.jpg"
    destination = directory / destination_name

    try:
        with Image.open(source) as image:
            image = image.convert("RGB")
            image.thumbnail((1600, 1000))

            image.save(
                destination,
                format="JPEG",
                quality=85,
                optimize=True,
            )

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return f"trails/{destination_name}"


def find_existing_trail(author, name):
    return Trail.query.filter_by(
        author_id=author.id,
        name=name,
    ).first()


def create_demo_trail(author, data, created_images):
    if author.role != "author":
        raise ValueError(
            "Demo trail owner must be an author."
        )

    payload = get_trail_payload(data)

    error = validate_trail(payload)

    if error:
        raise ValueError(error)

    image_path = prepare_trail_image(
        data["filename"]
    )

    created_images.append(image_path)

    trail = Trail(
        author_id=author.id,
        image=image_path,
        **payload,
    )

    db.session.add(trail)
    db.session.flush()

    return trail


def seed_trails(users, created_images):
    trails = []

    for data in DEMO_TRAILS:
        email = data["author_email"]
        author = users.get(email)

        if author is None:
            raise ValueError(
                f"Demo author not found: {email}"
            )

        existing = find_existing_trail(
            author,
            data["name"],
        )

        if existing is not None:
            trails.append(existing)

            print(
                f"[EXISTS] Trail: {existing.name}"
            )

            continue

        trail = create_demo_trail(
            author,
            data,
            created_images,
        )

        trails.append(trail)

        print(f"[CREATED] Trail: {trail.name}")

    return trails