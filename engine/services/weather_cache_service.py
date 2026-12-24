import json
import math

from flask import current_app


def get_redis():
    return current_app.extensions["redis_client"]


def coordinate_key(latitude, longitude):
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("Coordinates must be finite.")

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")

    lat = round(latitude, 2)
    lon = round(longitude, 2)

    if lat == 0:
        lat = 0.0

    if lon == 0:
        lon = 0.0

    return f"{lat:.2f}:{lon:.2f}"


def weather_cache_key(latitude, longitude):
    coordinates = coordinate_key(latitude, longitude)

    return f"weather:forecast:{coordinates}"


def weather_backup_key(latitude, longitude):
    coordinates = coordinate_key(latitude, longitude)

    return f"weather:backup:{coordinates}"


def read_cached_data(key):
    redis_client = get_redis()

    data = redis_client.get(key)

    if data is None:
        return None

    try:
        result = json.loads(data)

        if not isinstance(result, dict):
            return None

        return result

    except (ValueError, TypeError):
        return None


def get_cached_weather(latitude, longitude):
    key = weather_cache_key(latitude, longitude)

    return read_cached_data(key)


def get_backup_weather(latitude, longitude):
    key = weather_backup_key(latitude, longitude)

    return read_cached_data(key)


def save_weather(latitude, longitude, weather_data):
    if not isinstance(weather_data, dict):
        raise ValueError("Weather data must be a dictionary.")

    redis_client = get_redis()

    cache_key = weather_cache_key(latitude, longitude)
    backup_key = weather_backup_key(latitude, longitude)

    serialized_data = json.dumps(
        weather_data,
        allow_nan=False
    )

    with redis_client.pipeline(transaction=True) as pipeline:
        pipeline.set(
            cache_key,
            serialized_data,
            ex=current_app.config["WEATHER_CACHE_TTL"]
        )

        pipeline.set(
            backup_key,
            serialized_data,
            ex=current_app.config["WEATHER_BACKUP_TTL"]
        )

        pipeline.execute()


def invalidate_weather(latitude, longitude):
    redis_client = get_redis()

    redis_client.delete(
        weather_cache_key(latitude, longitude),
        weather_backup_key(latitude, longitude)
    )