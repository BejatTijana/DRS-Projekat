from sqlalchemy import func

from extensions import db
from models.user import User
from models.trail import Trail
from models.rating import Rating
from models.trail_crossing import TrailCrossing


def get_highest_peak(author_id):

    trail = (
        db.session.query(Trail)
        .join(
            TrailCrossing,
            TrailCrossing.trail_id == Trail.id
        )
        .filter(
            TrailCrossing.user_id == author_id
        )
        .order_by(
            Trail.highest_point_m.desc(),
            Trail.id.asc()
        )
        .first()
    )

    if trail is None:
        return None

    return {
        "id": trail.id,
        "name": trail.name,
        "mountain_massif": trail.mountain_massif,
        "highest_point_m": trail.highest_point_m
    }


def get_author_profile(author_id):

    author = db.session.get(User, author_id)

    if author is None or author.role != "author":
        return None

    trails = Trail.query.filter_by(
        author_id=author_id
    ).order_by(
        Trail.created_at.desc(),
        Trail.id.desc()
    ).all()

    average, rating_count = db.session.query(
        func.avg(Rating.value),
        func.count(Rating.id)
    ).join(
        Trail,
        Rating.trail_id == Trail.id
    ).filter(
        Trail.author_id == author_id
    ).one()

    highest_peak = get_highest_peak(author_id)

    return {
        "id": author.id,
        "first_name": author.first_name,
        "last_name": author.last_name,
        "country": author.country,
        "profile_image": author.profile_image,
        "created_at": author.created_at.isoformat(),

        "statistics": {
            "total_trails": len(trails),
            "average_rating": (
                round(float(average), 2)
                if average is not None
                else None
            ),
            "rating_count": rating_count,
            "highest_peak": highest_peak,
            "diary_available": True
        },

        "trails": [
            trail.to_dict()
            for trail in trails
        ]
    }