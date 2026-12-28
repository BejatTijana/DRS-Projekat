import json
import pytest

from uuid import uuid4
from unittest.mock import patch
from redis.exceptions import RedisError

from app import app
from services import popular_trails_service as service

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers
)


@pytest.fixture
def isolated_cache(monkeypatch):

    key = f"test:trails:popular:{uuid4().hex}"

    monkeypatch.setattr(
        service,
        "POPULAR_TRAILS_KEY",
        key
    )

    redis = app.extensions["redis_client"]

    try:
        yield redis, key

    finally:
        redis.delete(key)


@pytest.fixture
def sample_trails():

    return [
        {
            "id": 1,
            "name": "Test trail",
            "average_rating": 4.5,
            "rating_count": 2,
            "favorite_count": 3
        }
    ]


# TEST 1 - Cache miss

def test_cache_miss(isolated_cache, sample_trails):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails",
            return_value=sample_trails
        ) as calculate:

            result = service.get_popular_trails()

            assert result == sample_trails
            calculate.assert_called_once()

    assert redis.exists(key) == 1


# TEST 2 - Cache hit

def test_cache_hit(isolated_cache, sample_trails):

    redis, key = isolated_cache

    redis.set(
        key,
        json.dumps(sample_trails),
        ex=600
    )

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails"
        ) as calculate:

            result = service.get_popular_trails()

            assert result == sample_trails
            calculate.assert_not_called()


# TEST 3 - Cache TTL

def test_cache_ttl(isolated_cache, sample_trails):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails",
            return_value=sample_trails
        ):

            service.get_popular_trails()

    assert 0 < redis.ttl(key) <= 600


# TEST 4 - Cache invalidation

def test_cache_invalidation(
    isolated_cache, sample_trails
):

    redis, key = isolated_cache

    redis.set(key, json.dumps(sample_trails))

    with app.app_context():

        service.invalidate_popular_trails()

    assert redis.exists(key) == 0


# TEST 5 - Cache recreation

def test_cache_recreation(
    isolated_cache, sample_trails
):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails",
            return_value=sample_trails
        ) as calculate:

            service.get_popular_trails()
            service.invalidate_popular_trails()
            service.get_popular_trails()

            assert calculate.call_count == 2

    assert redis.exists(key) == 1


# TEST 6 - Invalid cached JSON

def test_invalid_cached_json(
    isolated_cache, sample_trails
):

    redis, key = isolated_cache

    redis.set(key, "invalid-json")

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails",
            return_value=sample_trails
        ):

            result = service.get_popular_trails()

    assert result == sample_trails

    assert json.loads(
        redis.get(key)
    ) == sample_trails


# TEST 7 - Empty results

def test_empty_results(isolated_cache):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            service,
            "calculate_popular_trails",
            return_value=[]
        ):

            assert service.get_popular_trails() == []

    assert json.loads(redis.get(key)) == []


# TEST 8 - Redis failure fallback

def test_redis_failure(
    isolated_cache, sample_trails
):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            redis,
            "get",
            side_effect=RedisError("Redis unavailable")
        ), patch.object(
            redis,
            "set",
            side_effect=RedisError("Redis unavailable")
        ), patch.object(
            service,
            "calculate_popular_trails",
            return_value=sample_trails
        ):

            result = service.get_popular_trails()

    assert result == sample_trails


# TEST 9 - Invalidation with Redis unavailable

def test_invalidation_redis_failure(isolated_cache):

    redis, key = isolated_cache

    with app.app_context():

        with patch.object(
            redis,
            "delete",
            side_effect=RedisError("Redis unavailable")
        ):

            service.invalidate_popular_trails()


# TEST 10 - Authentication required

def test_popular_without_token(client):

    response = client.get("/api/trails/popular")

    assert response.status_code == 401


# TEST 11 - Successful API response

def test_popular_endpoint(
    client,
    hiker_headers,
    isolated_cache,
    sample_trails
):

    with patch.object(
        service,
        "calculate_popular_trails",
        return_value=sample_trails
    ):

        response = client.get(
            "/api/trails/popular",
            headers=hiker_headers
        )

    assert response.status_code == 200
    assert response.json == sample_trails


# TEST 12 - Rating invalidates cache

def test_rating_invalidates_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, "[]", ex=600)

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/ratings",
        headers=hiker_headers,
        json={"value": 5}
    )

    assert response.status_code == 200
    assert redis.exists(key) == 0


# TEST 13 - Invalid rating preserves cache

def test_invalid_rating_preserves_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, "[]", ex=600)

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/ratings",
        headers=hiker_headers,
        json={"value": 10}
    )

    assert response.status_code == 400
    assert redis.exists(key) == 1


# TEST 14 - Adding favorite invalidates cache

def test_favorite_invalidates_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, "[]", ex=600)

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert redis.exists(key) == 0


# TEST 15 - Removing favorite invalidates cache

def test_remove_favorite_invalidates_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    url = (
        f"/api/trails/{test_data['trail_id']}/favorite"
    )

    response = client.post(
        url,
        headers=hiker_headers
    )

    assert response.status_code == 200

    redis.set(key, "[]", ex=600)

    response = client.delete(
        url,
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert redis.exists(key) == 0


# TEST 16 - Popular trails ranking and metrics

def test_popular_trails_ranking():

    with app.app_context():

        result = service.calculate_popular_trails()

    assert isinstance(result, list)
    assert len(result) <= 10

    for trail in result:

        assert 0 <= trail["average_rating"] <= 5
        assert trail["rating_count"] >= 0
        assert trail["favorite_count"] >= 0

        assert (
            trail["rating_count"] > 0
            or trail["favorite_count"] > 0
        )

    ids = [trail["id"] for trail in result]

    assert len(ids) == len(set(ids))