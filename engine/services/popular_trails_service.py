import json

from flask import current_app
from redis.exceptions import RedisError
from sqlalchemy import func

from extensions import db
from models.trail import Trail
from models.rating import Rating
from models.favorite import Favorite


POPULAR_TRAILS_KEY = "trails:popular:10"
POPULAR_TRAILS_TTL = 600


def get_redis():

    return current_app.extensions["redis_client"]


def calculate_popular_trails():

    ratings = (
        db.session.query(
            Rating.trail_id.label("trail_id"),
            func.avg(Rating.value).label("average"),
            func.count(Rating.id).label("rating_count")
        )
        .group_by(Rating.trail_id)
        .subquery()
    )

    favorites = (
        db.session.query(
            Favorite.trail_id.label("trail_id"),
            func.count(Favorite.id).label("favorite_count")
        )
        .group_by(Favorite.trail_id)
        .subquery()
    )

    average = func.coalesce(ratings.c.average, 0)
    rating_count = func.coalesce(ratings.c.rating_count, 0)
    favorite_count = func.coalesce(
        favorites.c.favorite_count, 0
    )

    results = (
        db.session.query(
            Trail,
            average,
            rating_count,
            favorite_count
        )
        .outerjoin(
            ratings,
            ratings.c.trail_id == Trail.id
        )
        .outerjoin(
            favorites,
            favorites.c.trail_id == Trail.id
        )
        .filter(
            (rating_count > 0) | (favorite_count > 0)
        )
        .order_by(
            average.desc(),
            rating_count.desc(),
            favorite_count.desc(),
            Trail.id.asc()
        )
        .limit(10)
        .all()
    )

    popular_trails = []

    for trail, avg, count, favorites_count in results:

        data = trail.to_dict()

        data["average_rating"] = round(float(avg), 2)
        data["rating_count"] = int(count)
        data["favorite_count"] = int(favorites_count)

        popular_trails.append(data)

    return popular_trails


def get_popular_trails():

    try:

        cached = get_redis().get(
            POPULAR_TRAILS_KEY
        )

        if cached is not None:

            data = json.loads(cached)

            if isinstance(data, list):
                return data

    except (RedisError, ValueError, TypeError):

        current_app.logger.warning(
            "Popular trails cache could not be read."
        )

    trails = calculate_popular_trails()

    try:

        get_redis().set(
            POPULAR_TRAILS_KEY,
            json.dumps(trails),
            ex=POPULAR_TRAILS_TTL
        )

    except RedisError:

        current_app.logger.warning(
            "Popular trails cache could not be saved."
        )

    return trails


def invalidate_popular_trails():

    try:

        get_redis().delete(
            POPULAR_TRAILS_KEY
        )

    except RedisError:

        current_app.logger.warning(
            "Popular trails cache could not be invalidated."
        )