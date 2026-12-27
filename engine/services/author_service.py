from sqlalchemy import func

from extensions import db
from models.user import User
from models.trail import Trail
from models.rating import Rating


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
            "highest_peak": None,
            "diary_available": False
        },

        "trails": [
            trail.to_dict()
            for trail in trails
        ]
    }