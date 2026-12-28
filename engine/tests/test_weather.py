import json
import pytest

from unittest.mock import patch, MagicMock
from urllib.parse import urlparse, parse_qs
from urllib.error import URLError

from app import app

from services.weather_service import (
    validate_coordinates,
    build_weather_url,
    get_current_visibility,
    fetch_weather,
    get_weather,
    WeatherUnavailableError
)

from tests.test_interactions import (
    client,
    test_data,
    hiker_headers,
    author_headers,
    admin_headers
)


@pytest.fixture
def provider_data():
    return {
        "current": {
            "time": "2026-12-27T12:15",
            "interval": 900,
            "temperature_2m": -5.0,
            "wind_speed_10m": 15.0,
            "precipitation": 0.0,
            "weather_code": 3
        },
        "hourly": {
            "time": [
                "2026-12-27T12:00",
                "2026-12-27T13:00"
            ],
            "temperature_2m": [-5.0, -4.0],
            "visibility": [10000, 12000],
            "wind_speed_10m": [15, 18],
            "precipitation": [0, 0],
            "weather_code": [3, 3]
        },
        "daily": {
            "time": [
                "2026-12-27",
                "2026-12-28",
                "2026-12-29"
            ],
            "temperature_2m_max": [-2, 0, 1],
            "temperature_2m_min": [-8, -6, -5],
            "weather_code": [3, 71, 0],
            "precipitation_sum": [0, 2, 0],
            "wind_speed_10m_max": [20, 25, 15]
        },
        "current_units": {
            "temperature_2m": "°C",
            "wind_speed_10m": "km/h",
            "precipitation": "mm"
        },
        "hourly_units": {
            "visibility": "m",
            "wind_speed_10m": "km/h",
            "precipitation": "mm"
        },
        "daily_units": {
            "temperature_2m_max": "°C",
            "temperature_2m_min": "°C"
        }
    }


@pytest.fixture
def weather_data(provider_data):
    return {
        **provider_data,
        "latitude": 43.395,
        "longitude": 22.676,
        "timezone": "UTC",
        "fetched_at": "2026-12-27T12:15:00+00:00",
        "source": "open-meteo",
        "stale": False
    }


def mock_response(data):
    response = MagicMock()

    response.read.return_value = json.dumps(
        data
    ).encode("utf-8")

    response.__enter__.return_value = response

    return response


def weather_url(test_data):
    return (
        f"/api/trails/"
        f"{test_data['trail_id']}/weather"
    )


def test_valid_coordinates():
    validate_coordinates(43.395, 22.676)


@pytest.mark.parametrize(
    "latitude,longitude",
    [
        (91, 22),
        (-91, 22),
        (43, 181),
        (43, -181),
        (float("nan"), 22),
        (43, float("inf"))
    ]
)
def test_invalid_coordinates(latitude, longitude):
    with pytest.raises(ValueError):
        validate_coordinates(latitude, longitude)


def test_boundary_coordinates():
    validate_coordinates(90, 180)
    validate_coordinates(-90, -180)


def test_weather_url():
    url = build_weather_url(43.395, 22.676)

    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    assert parsed.scheme == "https"
    assert parsed.netloc == "api.open-meteo.com"
    assert params["latitude"] == ["43.395"]
    assert params["longitude"] == ["22.676"]
    assert params["forecast_days"] == ["3"]
    assert params["timezone"] == ["UTC"]


def test_weather_url_contains_required_fields():
    url = build_weather_url(43.395, 22.676)

    params = parse_qs(urlparse(url).query)

    assert "temperature_2m" in params["current"][0]
    assert "wind_speed_10m" in params["current"][0]
    assert "precipitation" in params["current"][0]
    assert "visibility" in params["hourly"][0]
    assert "weather_code" in params["hourly"][0]


def test_current_visibility(provider_data):
    assert get_current_visibility(
        provider_data
    ) == 10000


def test_missing_visibility_time(provider_data):
    provider_data["current"]["time"] = (
        "2026-12-27T18:15"
    )

    assert get_current_visibility(
        provider_data
    ) is None


def test_fetch_weather(provider_data):
    with app.app_context():
        with patch(
            "services.weather_service.urlopen",
            return_value=mock_response(provider_data)
        ):
            result = fetch_weather(43.395, 22.676)

    assert result["current"]["temperature_2m"] == -5
    assert result["current"]["visibility"] == 10000
    assert len(result["daily"]["time"]) == 3
    assert result["timezone"] == "UTC"
    assert "fetched_at" in result


def test_weather_timeout():
    with app.app_context():
        with patch(
            "services.weather_service.urlopen",
            side_effect=TimeoutError("Timeout")
        ):
            with pytest.raises(
                WeatherUnavailableError
            ):
                fetch_weather(43.395, 22.676)


def test_weather_connection_error():
    with app.app_context():
        with patch(
            "services.weather_service.urlopen",
            side_effect=URLError("Unavailable")
        ):
            with pytest.raises(
                WeatherUnavailableError
            ):
                fetch_weather(43.395, 22.676)


def test_invalid_provider_response():
    with app.app_context():
        with patch(
            "services.weather_service.urlopen",
            return_value=mock_response({})
        ):
            with pytest.raises(
                WeatherUnavailableError
            ):
                fetch_weather(43.395, 22.676)


def test_provider_error_response():
    with app.app_context():
        with patch(
            "services.weather_service.urlopen",
            return_value=mock_response({
                "error": True,
                "reason": "Provider error"
            })
        ):
            with pytest.raises(
                WeatherUnavailableError
            ):
                fetch_weather(43.395, 22.676)


def test_weather_source(provider_data):
    with patch(
        "services.weather_service.get_cached_weather",
        return_value=None
    ), patch(
        "services.weather_service.call_with_circuit_breaker",
        return_value=provider_data
    ) as breaker, patch(
        "services.weather_service.save_weather"
    ) as save:

        result = get_weather(43.395, 22.676)

    assert result["source"] == "open-meteo"
    assert result["stale"] is False

    breaker.assert_called_once_with(
        fetch_weather, 43.395, 22.676
    )

    save.assert_called_once_with(
        43.395, 22.676, provider_data
    )


def test_weather_cache_hit(provider_data):
    with patch(
        "services.weather_service.get_cached_weather",
        return_value=provider_data
    ), patch(
        "services.weather_service.call_with_circuit_breaker"
    ) as breaker:

        result = get_weather(43.395, 22.676)

    assert result["source"] == "cache"
    assert result["stale"] is False
    breaker.assert_not_called()


def test_weather_backup_on_provider_failure(provider_data):
    with patch(
        "services.weather_service.get_cached_weather",
        return_value=None
    ), patch(
        "services.weather_service.call_with_circuit_breaker",
        side_effect=WeatherUnavailableError()
    ), patch(
        "services.weather_service.get_backup_weather",
        return_value=provider_data
    ), patch(
        "services.weather_service.save_weather"
    ) as save:

        result = get_weather(43.395, 22.676)

    assert result["source"] == "backup"
    assert result["stale"] is True
    save.assert_not_called()


def test_weather_backup_when_circuit_open(provider_data):
    from services.circuit_breaker import CircuitOpenError

    with patch(
        "services.weather_service.get_cached_weather",
        return_value=None
    ), patch(
        "services.weather_service.call_with_circuit_breaker",
        side_effect=CircuitOpenError()
    ), patch(
        "services.weather_service.get_backup_weather",
        return_value=provider_data
    ):

        result = get_weather(43.395, 22.676)

    assert result["source"] == "backup"
    assert result["stale"] is True


def test_weather_without_backup():
    with patch(
        "services.weather_service.get_cached_weather",
        return_value=None
    ), patch(
        "services.weather_service.call_with_circuit_breaker",
        side_effect=WeatherUnavailableError()
    ), patch(
        "services.weather_service.get_backup_weather",
        return_value=None
    ):

        with pytest.raises(WeatherUnavailableError):
            get_weather(43.395, 22.676)


def test_weather_redis_unavailable():
    from redis.exceptions import RedisError

    with app.app_context():
        with patch(
            "services.weather_service.get_cached_weather",
            side_effect=RedisError()
        ), patch(
            "services.weather_service.call_with_circuit_breaker"
        ) as breaker:

            with pytest.raises(WeatherUnavailableError):
                get_weather(43.395, 22.676)

        breaker.assert_not_called()


def test_weather_hiker_access(
    client, test_data, hiker_headers, weather_data
):
    with patch(
        "routes.weather_routes.get_weather",
        return_value=weather_data
    ):
        response = client.get(
            weather_url(test_data),
            headers=hiker_headers
        )

    assert response.status_code == 200
    assert response.json["available"] is True
    assert response.json["trail_id"] == (
        test_data["trail_id"]
    )
    assert "weather" in response.json


def test_weather_author_access(
    client, test_data, author_headers, weather_data
):
    with patch(
        "routes.weather_routes.get_weather",
        return_value=weather_data
    ):
        response = client.get(
            weather_url(test_data),
            headers=author_headers
        )

    assert response.status_code == 200


def test_weather_admin_access(
    client, test_data, admin_headers, weather_data
):
    with patch(
        "routes.weather_routes.get_weather",
        return_value=weather_data
    ):
        response = client.get(
            weather_url(test_data),
            headers=admin_headers
        )

    assert response.status_code == 200


def test_weather_requires_login(client, test_data):
    response = client.get(
        weather_url(test_data)
    )

    assert response.status_code == 401


def test_weather_trail_not_found(
    client, hiker_headers
):
    response = client.get(
        "/api/trails/2147483647/weather",
        headers=hiker_headers
    )

    assert response.status_code == 404


def test_weather_unavailable(
    client, test_data, hiker_headers
):
    with patch(
        "routes.weather_routes.get_weather",
        side_effect=WeatherUnavailableError(
            "Provider unavailable"
        )
    ):
        response = client.get(
            weather_url(test_data),
            headers=hiker_headers
        )

    assert response.status_code == 503
    assert response.json["available"] is False


def test_weather_failure_does_not_break_trail(
    client, test_data, hiker_headers
):
    with patch(
        "routes.weather_routes.get_weather",
        side_effect=WeatherUnavailableError(
            "Provider unavailable"
        )
    ):
        weather_response = client.get(
            weather_url(test_data),
            headers=hiker_headers
        )

        trail_response = client.get(
            f"/api/trails/{test_data['trail_id']}",
            headers=hiker_headers
        )

    assert weather_response.status_code == 503
    assert trail_response.status_code == 200


def test_weather_invalid_trail_coordinates(
    client, test_data, hiker_headers
):
    with patch(
        "routes.weather_routes.get_weather",
        side_effect=ValueError("Invalid coordinates")
    ):
        response = client.get(
            weather_url(test_data),
            headers=hiker_headers
        )

    assert response.status_code == 400
    assert response.json["available"] is False