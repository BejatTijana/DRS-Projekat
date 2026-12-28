
from datetime import date

from extensions import db
from models.trail_crossing import TrailCrossing
from models.trail_follow import TrailFollow
from models.notification import Notification


DEMO_CROSSINGS = [
    ("author1", "Uspon na Midžor", "2026-12-01", 310, "sunny"),
    ("author1", "Uspon na Trem", "2026-12-05", 390, "cloudy"),
    ("author1", "Uspon na Crveni čot", "2026-12-08", 220, "sunny"),
    ("author2", "Put do Pančićevog vrha", "2026-12-02", 195, "snow"),
    ("author2", "Stazama Zaovina", "2026-12-06", 165, "sunny"),
    ("author2", "Stazama Tornika", "2026-12-09", 140, "cloudy"),
    ("hiker1", "Uspon na Midžor", "2026-12-10", 345, "cloudy"),
    ("hiker1", "Uspon na Crveni čot", "2026-12-12", 235, "sunny"),
    ("hiker1", "Stazama Zaovina", "2026-12-15", 175, "fog"),
    ("hiker2", "Uspon na Midžor", "2026-12-11", 330, "sunny"),
    ("hiker2", "Put do Pančićevog vrha", "2026-12-14", 205, "snow"),
    ("hiker2", "Uspon na Trem", "2026-12-17", 405, "cloudy"),
]


DEMO_FOLLOWS = [
    ("hiker1", "Uspon na Midžor"),
    ("hiker1", "Stazama Zaovina"),
    ("hiker1", "Uspon na Crveni čot"),
    ("hiker2", "Uspon na Midžor"),
    ("hiker2", "Uspon na Trem"),
    ("hiker2", "Put do Pančićevog vrha"),
    ("author1", "Stazama Zaovina"),
    ("author2", "Uspon na Midžor"),
]


DEMO_NOTIFICATIONS = [
    (
        "hiker1",
        "Uspon na Midžor",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Luka Ilic je evidentirao prelazak staze Uspon na Midžor.",
        False,
    ),
    (
        "hiker1",
        "Uspon na Crveni čot",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Nikola Petrovic je evidentirao prelazak staze Uspon na Crveni čot.",
        True,
    ),
    (
        "hiker2",
        "Uspon na Midžor",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Ana Savic je evidentirala prelazak staze Uspon na Midžor.",
        False,
    ),
    (
        "hiker2",
        "Put do Pančićevog vrha",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Milica Jovanovic je evidentirala prelazak staze Put do Pančićevog vrha.",
        True,
    ),
    (
        "author1",
        "Stazama Zaovina",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Ana Savic je evidentirala prelazak staze Stazama Zaovina.",
        False,
    ),
    (
        "author2",
        "Uspon na Midžor",
        "new_crossing",
        "Novi prelazak staze",
        "[DEMO] Nikola Petrovic je evidentirao prelazak staze Uspon na Midžor.",
        True,
    ),
]


def get_demo_user(users, alias):
    email = f"demo-{alias}@example.com"
    user = users[email]

    if user.role not in ("hiker", "author"):
        raise ValueError(
            f"Invalid demo activity role: {email}"
        )

    return user


def seed_crossings(users, trails_by_name):
    created = 0

    for alias, name, day, duration, weather in DEMO_CROSSINGS:

        user = get_demo_user(users, alias)
        trail = trails_by_name[name]
        crossing_date = date.fromisoformat(day)

        existing = TrailCrossing.query.filter_by(
            user_id=user.id,
            trail_id=trail.id,
            crossing_date=crossing_date,
        ).first()

        if existing is not None:
            continue

        crossing = TrailCrossing(
            user_id=user.id,
            trail_id=trail.id,
            crossing_date=crossing_date,
            duration_minutes=duration,
            distance_km=trail.distance_km,
            weather=weather,
        )

        db.session.add(crossing)
        db.session.flush()

        created += 1

        print(
            f"[CREATED] Crossing: "
            f"{user.email} -> {trail.name}"
        )

    return created


def seed_follows(users, trails_by_name):
    created = 0

    for alias, name in DEMO_FOLLOWS:

        user = get_demo_user(users, alias)
        trail = trails_by_name[name]

        existing = TrailFollow.query.filter_by(
            user_id=user.id,
            trail_id=trail.id,
        ).first()

        if existing is not None:
            continue

        follow = TrailFollow(
            user_id=user.id,
            trail_id=trail.id,
        )

        db.session.add(follow)
        db.session.flush()

        created += 1

        print(
            f"[CREATED] Follow: "
            f"{user.email} -> {trail.name}"
        )

    return created


def seed_notifications(users, trails_by_name):
    created = 0

    for (
        alias,
        name,
        notification_type,
        title,
        message,
        is_read,
    ) in DEMO_NOTIFICATIONS:

        user = get_demo_user(users, alias)
        trail = trails_by_name[name]

        existing = Notification.query.filter_by(
            user_id=user.id,
            trail_id=trail.id,
            notification_type=notification_type,
            message=message,
        ).first()

        if existing is not None:
            continue

        notification = Notification(
            user_id=user.id,
            trail_id=trail.id,
            notification_type=notification_type,
            title=title,
            message=message,
            is_read=is_read,
        )

        db.session.add(notification)
        db.session.flush()

        created += 1

        print(
            f"[CREATED] Notification: "
            f"{user.email} -> {title}"
        )

    return created


def seed_activity(users, trails):

    trails_by_name = {
        trail.name: trail
        for trail in trails
    }

    crossings = seed_crossings(
        users,
        trails_by_name,
    )

    follows = seed_follows(
        users,
        trails_by_name,
    )

    notifications = seed_notifications(
        users,
        trails_by_name,
    )

    return {
        "crossings": crossings,
        "follows": follows,
        "notifications": notifications,
    }
