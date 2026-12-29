import json

import pytest

from uuid import uuid4
from unittest.mock import patch
from redis.exceptions import RedisError

from app import app

from services import author_cache_service as cache

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers
)


AUTHORS = [
    {
        "id": 1,
        "first_name": "Test",
        "last_name": "Author",
        "average_rating": 4.8,
        "rating_count": 5
    }
]


@pytest.fixture
def isolated_cache(monkeypatch, request):

    key = f"test:authors:{uuid4().hex}"

    monkeypatch.setattr(
        cache,
        "TOP_AUTHORS_KEY",
        key
    )

    redis = app.extensions["redis_client"]

    try:
        if "client" in request.fixturenames:
            yield redis, key
        else:
            with app.app_context():
                yield redis, key

    finally:
        redis.delete(key)


def test_cache_miss(isolated_cache):

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=AUTHORS
    ) as calculate:

        assert cache.get_top_authors() == AUTHORS

        calculate.assert_called_once()


def test_cache_is_created(isolated_cache):

    redis, key = isolated_cache

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=AUTHORS
    ):

        cache.get_top_authors()

    assert json.loads(redis.get(key)) == AUTHORS


def test_cache_hit(isolated_cache):

    redis, key = isolated_cache

    redis.set(key, json.dumps(AUTHORS))

    with patch.object(
        cache,
        "calculate_top_authors"
    ) as calculate:

        assert cache.get_top_authors() == AUTHORS

        calculate.assert_not_called()


def test_cache_ttl(isolated_cache):

    redis, key = isolated_cache

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=AUTHORS
    ):

        cache.get_top_authors()

    assert 0 < redis.ttl(key) <= 600


def test_cache_invalidation(isolated_cache):

    redis, key = isolated_cache

    redis.set(key, json.dumps(AUTHORS))

    cache.invalidate_top_authors()

    assert redis.exists(key) == 0


def test_cache_recreated_after_invalidation(
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, json.dumps(AUTHORS))

    cache.invalidate_top_authors()

    updated = [
        {
            **AUTHORS[0],
            "average_rating": 5.0
        }
    ]

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=updated
    ):

        assert cache.get_top_authors() == updated

    assert json.loads(redis.get(key)) == updated


def test_invalid_cached_json(isolated_cache):

    redis, key = isolated_cache

    redis.set(key, "invalid-json")

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=AUTHORS
    ):

        assert cache.get_top_authors() == AUTHORS


def test_empty_author_list(isolated_cache):

    redis, key = isolated_cache

    with patch.object(
        cache,
        "calculate_top_authors",
        return_value=[]
    ):

        assert cache.get_top_authors() == []

    assert json.loads(redis.get(key)) == []


def test_redis_failure_uses_database(
    isolated_cache
):

    with patch.object(
        cache,
        "get_redis",
        side_effect=RedisError("Unavailable")
    ), patch.object(
        cache,
        "calculate_top_authors",
        return_value=AUTHORS
    ):

        assert cache.get_top_authors() == AUTHORS


def test_invalidation_handles_redis_failure(
    isolated_cache
):

    with patch.object(
        cache,
        "get_redis",
        side_effect=RedisError("Unavailable")
    ):

        cache.invalidate_top_authors()


def test_rating_invalidates_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, json.dumps(AUTHORS))

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/ratings",
        json={"value": 5},
        headers=hiker_headers
    )

    assert response.status_code == 200

    assert redis.exists(key) == 0


def test_invalid_rating_preserves_cache(
    client,
    test_data,
    hiker_headers,
    isolated_cache
):

    redis, key = isolated_cache

    redis.set(key, json.dumps(AUTHORS))

    response = client.post(
        f"/api/trails/{test_data['trail_id']}/ratings",
        json={"value": 10},
        headers=hiker_headers
    )

    assert response.status_code == 400

    assert redis.exists(key) == 1