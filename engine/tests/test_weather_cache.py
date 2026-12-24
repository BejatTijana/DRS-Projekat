import uuid

import pytest

from app import app
from services import weather_cache_service as cache


@pytest.fixture
def weather_context(monkeypatch):
    prefix = f"test:weather:{uuid.uuid4().hex}:"

    original_cache_key = cache.weather_cache_key
    original_backup_key = cache.weather_backup_key

    monkeypatch.setattr(
        cache,
        "weather_cache_key",
        lambda lat, lon: prefix + original_cache_key(lat, lon)
    )

    monkeypatch.setattr(
        cache,
        "weather_backup_key",
        lambda lat, lon: prefix + original_backup_key(lat, lon)
    )

    with app.app_context():
        redis_client = cache.get_redis()

        try:
            yield redis_client
        finally:
            keys = list(
                redis_client.scan_iter(f"{prefix}*")
            )

            if keys:
                redis_client.delete(*keys)


def test_coordinate_rounding():
    assert cache.coordinate_key(
        43.123, 22.456
    ) == "43.12:22.46"


def test_nearby_coordinates():
    assert cache.coordinate_key(
        43.123, 22.456
    ) == cache.coordinate_key(
        43.124, 22.459
    )


def test_different_coordinates():
    assert cache.coordinate_key(
        43.12, 22.46
    ) != cache.coordinate_key(
        44.12, 21.46
    )


def test_negative_zero():
    assert cache.coordinate_key(
        -0.001, -0.001
    ) == "0.00:0.00"


@pytest.mark.parametrize("latitude,longitude", [
    (91, 20),
    (-91, 20),
    (45, 181),
    (45, -181),
    (float("nan"), 20),
    (45, float("inf"))
])
def test_invalid_coordinates(latitude, longitude):
    with pytest.raises(ValueError):
        cache.coordinate_key(latitude, longitude)


def test_missing_cache(weather_context):
    assert cache.get_cached_weather(43, 22) is None


def test_missing_backup(weather_context):
    assert cache.get_backup_weather(43, 22) is None


def test_save_and_read_weather(weather_context):
    weather = {
        "temperature": 12,
        "wind_speed": 25
    }

    cache.save_weather(43, 22, weather)

    assert cache.get_cached_weather(43, 22) == weather


def test_backup_created(weather_context):
    weather = {"temperature": 15}

    cache.save_weather(43, 22, weather)

    assert cache.get_backup_weather(43, 22) == weather


def test_shared_cache(weather_context):
    weather = {"temperature": 10}

    cache.save_weather(43.123, 22.456, weather)

    assert cache.get_cached_weather(
        43.124, 22.459
    ) == weather


def test_cache_ttl(weather_context):
    cache.save_weather(43, 22, {"temperature": 10})

    key = cache.weather_cache_key(43, 22)

    ttl = weather_context.ttl(key)

    assert 0 < ttl <= app.config["WEATHER_CACHE_TTL"]


def test_backup_ttl(weather_context):
    cache.save_weather(43, 22, {"temperature": 10})

    key = cache.weather_backup_key(43, 22)

    ttl = weather_context.ttl(key)

    assert 0 < ttl <= app.config["WEATHER_BACKUP_TTL"]


def test_backup_lasts_longer(weather_context):
    cache.save_weather(43, 22, {"temperature": 10})

    normal_ttl = weather_context.ttl(
        cache.weather_cache_key(43, 22)
    )

    backup_ttl = weather_context.ttl(
        cache.weather_backup_key(43, 22)
    )

    assert backup_ttl > normal_ttl


def test_update_weather(weather_context):
    cache.save_weather(43, 22, {"temperature": 10})
    cache.save_weather(43, 22, {"temperature": 20})

    assert cache.get_cached_weather(
        43, 22
    ) == {"temperature": 20}

    assert cache.get_backup_weather(
        43, 22
    ) == {"temperature": 20}


def test_backup_available_without_cache(weather_context):
    weather = {"temperature": 10}

    cache.save_weather(43, 22, weather)

    weather_context.delete(
        cache.weather_cache_key(43, 22)
    )

    assert cache.get_cached_weather(43, 22) is None

    assert cache.get_backup_weather(43, 22) == weather


def test_invalidate_weather(weather_context):
    cache.save_weather(43, 22, {"temperature": 10})

    cache.invalidate_weather(43, 22)

    assert cache.get_cached_weather(43, 22) is None
    assert cache.get_backup_weather(43, 22) is None


def test_invalid_json(weather_context):
    key = cache.weather_cache_key(43, 22)

    weather_context.set(key, "invalid-json")

    assert cache.get_cached_weather(43, 22) is None


def test_invalid_cached_type(weather_context):
    key = cache.weather_cache_key(43, 22)

    weather_context.set(key, "[1, 2, 3]")

    assert cache.get_cached_weather(43, 22) is None


def test_invalid_weather_data(weather_context):
    with pytest.raises(ValueError):
        cache.save_weather(43, 22, "invalid")


def test_non_finite_weather_data(weather_context):
    with pytest.raises(ValueError):
        cache.save_weather(
            43, 22,
            {"temperature": float("nan")}
        )