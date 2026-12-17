from extensions import db
from models.rating import Rating
from models.favorite import Favorite


DEMO_HIKERS = [
    "demo-hiker1@example.com",
    "demo-hiker2@example.com",
]


def get_available_trails(user, trails):
    return [
        trail
        for trail in trails
        if trail.author_id != user.id
    ]


def add_demo_rating(user, trail, value):

    if user.role not in ("hiker", "author"):
        return False

    if trail.author_id == user.id:
        return False

    if type(value) is not int or not 1 <= value <= 5:
        raise ValueError("Rating must be between 1 and 5.")

    existing = Rating.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    if existing is not None:
        return False

    rating = Rating(
        user_id=user.id,
        trail_id=trail.id,
        value=value,
    )

    db.session.add(rating)
    db.session.flush()

    return True


def add_demo_favorite(user, trail):

    if user.role not in ("hiker", "author"):
        return False

    if trail.author_id == user.id:
        return False

    existing = Favorite.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
    ).first()

    if existing is not None:
        return False

    favorite = Favorite(
        user_id=user.id,
        trail_id=trail.id,
    )

    db.session.add(favorite)
    db.session.flush()

    return True


def seed_ratings(users, trails):
    created = 0

    for user_index, email in enumerate(DEMO_HIKERS):

        user = users.get(email)

        if user is None:
            continue

        available_trails = get_available_trails(
            user, trails
        )

        for index, trail in enumerate(available_trails):

            value = 3 + ((index + user_index) % 3)

            if add_demo_rating(user, trail, value):

                created += 1

                print(
                    f"[CREATED] Rating {value}: "
                    f"{email} -> {trail.name}"
                )

    return created


def seed_favorites(users, trails):
    created = 0

    for user_index, email in enumerate(DEMO_HIKERS):

        user = users.get(email)

        if user is None:
            continue

        available_trails = get_available_trails(
            user, trails
        )

        selected_trails = available_trails[
            user_index::2
        ]

        for trail in selected_trails:

            if add_demo_favorite(user, trail):

                created += 1

                print(
                    f"[CREATED] Favorite: "
                    f"{email} -> {trail.name}"
                )

    return created


def seed_interactions(users, trails):

    ratings = seed_ratings(users, trails)

    favorites = seed_favorites(users, trails)

    print(f"Created ratings: {ratings}")
    print(f"Created favorites: {favorites}")

    return {
        "ratings": ratings,
        "favorites": favorites,
    }