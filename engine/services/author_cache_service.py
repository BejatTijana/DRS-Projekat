import json

from flask import current_app
from sqlalchemy import func
from redis.exceptions import RedisError

from extensions import db
from models.user import User
from models.trail import Trail
from models.rating import Rating


TOP_AUTHORS_KEY = "authors:top:5"
TOP_AUTHORS_TTL = 600


def get_redis():
    return current_app.extensions["redis_client"]


def calculate_top_authors():

    average = func.avg(Rating.value)
    rating_count = func.count(Rating.id)

    rows = db.session.query(
        User.id,
        User.first_name,
        User.last_name,
        average.label("average_rating"),
        rating_count.label("rating_count")
    ).join(
        Trail,
        Trail.author_id == User.id
    ).join(
        Rating,
        Rating.trail_id == Trail.id
    ).filter(
        User.role == "author"
    ).group_by(
        User.id,
        User.first_name,
        User.last_name
    ).order_by(
        average.desc(),
        rating_count.desc(),
        User.id.asc()
    ).limit(5).all()

    return [
        {
            "id": row.id,
            "first_name": row.first_name,
            "last_name": row.last_name,
            "average_rating": round(
                float(row.average_rating), 2
            ),
            "rating_count": row.rating_count
        }
        for row in rows
    ]


def get_top_authors():

    try:
        cached = get_redis().get(
            TOP_AUTHORS_KEY
        )

        if cached is not None:
            result = json.loads(cached)

            if isinstance(result, list):
                return result

    except (RedisError, ValueError, TypeError):
        current_app.logger.warning(
            "Top authors cache unavailable."
        )

    authors = calculate_top_authors()

    try:
        get_redis().set(
            TOP_AUTHORS_KEY,
            json.dumps(authors),
            ex=TOP_AUTHORS_TTL
        )

    except RedisError:
        current_app.logger.warning(
            "Top authors could not be cached."
        )

    return authors


def invalidate_top_authors():

    try:
        get_redis().delete(TOP_AUTHORS_KEY)

    except RedisError:
        current_app.logger.warning(
            "Top authors cache invalidation failed."
        )