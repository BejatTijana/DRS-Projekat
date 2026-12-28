from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

import pytest

from app import app

from services.weather_alert_service import (
    detect_weather_alerts,
    alert_key,
    send_weather_alert,
    get_alert_weather,
    check_trail_weather,
    check_all_followed_trails
)

from services.weather_service import (
    WeatherUnavailableError
)

from services.circuit_breaker import (
    CircuitOpenError
)


@pytest.fixture
def context():
    with app.app_context():
        yield


@pytest.fixture
def now():
    return datetime(
        2026, 12, 28, 12, 0,
        tzinfo=timezone.utc
    )


@pytest.fixture
def forecast(now):
    return {
        "hourly": {
            "time": [
                (now + timedelta(hours=i)).isoformat()
                for i in range(30)
            ],
            "weather_code": [0] * 30,
            "wind_speed_10m": [10] * 30,
            "precipitation": [0] * 30
        }
    }


@pytest.fixture
def trail():
    return MagicMock(
        id=10,
        name="Midžor",
        latitude=43.395,
        longitude=22.676
    )


def test_normal_weather(context, now, forecast):
    assert detect_weather_alerts(
        forecast, now
    ) == {}


@pytest.mark.parametrize("code", [95, 96, 99])
def test_thunderstorm(
    context, now, forecast, code
):
    forecast["hourly"]["weather_code"][2] = code

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert "thunderstorm" in alerts


def test_strong_wind(context, now, forecast):
    forecast["hourly"]["wind_speed_10m"][3] = 80

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert "strong_wind" in alerts


def test_wind_threshold(context, now, forecast):
    forecast["hourly"]["wind_speed_10m"][3] = (
        app.config["WEATHER_WIND_THRESHOLD"]
    )

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert "strong_wind" in alerts


def test_heavy_rain(context, now, forecast):
    forecast["hourly"]["precipitation"][4] = 20

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert "heavy_rain" in alerts


def test_rain_threshold(context, now, forecast):
    forecast["hourly"]["precipitation"][4] = (
        app.config["WEATHER_RAIN_THRESHOLD"]
    )

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert "heavy_rain" in alerts


def test_multiple_alerts(context, now, forecast):
    forecast["hourly"]["weather_code"][1] = 95
    forecast["hourly"]["wind_speed_10m"][2] = 90
    forecast["hourly"]["precipitation"][3] = 30

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert len(alerts) == 3


def test_outside_24_hours(context, now, forecast):
    forecast["hourly"]["weather_code"][25] = 95
    forecast["hourly"]["wind_speed_10m"][26] = 100
    forecast["hourly"]["precipitation"][27] = 50

    assert detect_weather_alerts(
        forecast, now
    ) == {}


def test_exactly_24_hours(context, now, forecast):
    forecast["hourly"]["weather_code"][24] = 95

    assert detect_weather_alerts(
        forecast, now
    ) == {}


def test_past_weather(context, now, forecast):
    forecast["hourly"]["time"][0] = (
        now - timedelta(hours=1)
    ).isoformat()

    forecast["hourly"]["weather_code"][0] = 95

    assert detect_weather_alerts(
        forecast, now
    ) == {}


def test_missing_measurements(
    context, now, forecast
):
    forecast["hourly"]["weather_code"][1] = None
    forecast["hourly"]["wind_speed_10m"][1] = None
    forecast["hourly"]["precipitation"][1] = None

    assert detect_weather_alerts(
        forecast, now
    ) == {}


def test_repeated_thunderstorm(
    context, now, forecast
):
    forecast["hourly"]["weather_code"][1] = 95
    forecast["hourly"]["weather_code"][2] = 96
    forecast["hourly"]["weather_code"][3] = 99

    alerts = detect_weather_alerts(
        forecast, now
    )

    assert len(alerts) == 1


def test_alert_key():
    assert alert_key(
        10, 20, "strong_wind"
    ) == "weather:alert:10:20:strong_wind"


def test_different_users_have_different_keys():
    assert alert_key(
        10, 20, "strong_wind"
    ) != alert_key(
        10, 21, "strong_wind"
    )


def test_different_alert_types():
    assert alert_key(
        10, 20, "strong_wind"
    ) != alert_key(
        10, 20, "heavy_rain"
    )


def test_cached_weather(context, forecast):
    with patch(
        "services.weather_alert_service.get_cached_weather",
        return_value=forecast
    ):
        with patch(
            "services.weather_alert_service.call_with_circuit_breaker"
        ) as breaker:

            result = get_alert_weather(
                43.395, 22.676
            )

    assert result == forecast
    breaker.assert_not_called()


def test_weather_cache_miss(context, forecast):
    with patch(
        "services.weather_alert_service.get_cached_weather",
        return_value=None
    ):
        with patch(
            "services.weather_alert_service.call_with_circuit_breaker",
            return_value=forecast
        ) as breaker:
            with patch(
                "services.weather_alert_service.save_weather"
            ) as save:

                result = get_alert_weather(
                    43.395, 22.676
                )

    assert result == forecast
    breaker.assert_called_once()
    save.assert_called_once_with(
        43.395, 22.676, forecast
    )


def test_stale_weather_is_not_used(
    context, forecast
):
    with patch(
        "services.weather_alert_service.get_cached_weather",
        return_value={"stale": True}
    ):
        with patch(
            "services.weather_alert_service.call_with_circuit_breaker",
            side_effect=CircuitOpenError()
        ):
            with pytest.raises(CircuitOpenError):
                get_alert_weather(
                    43.395, 22.676
                )


def test_send_notification(context, trail):
    redis_client = MagicMock()
    redis_client.set.return_value = True

    with patch.dict(
        app.extensions,
        {"redis_client": redis_client}
    ):
        with patch(
            "services.weather_alert_service.create_notification"
        ) as create:

            result = send_weather_alert(
                trail,
                20,
                "strong_wind",
                "Očekuje se jak vjetar."
            )

    assert result is True

    redis_client.set.assert_called_once_with(
        "weather:alert:10:20:strong_wind",
        "1",
        nx=True,
        ex=app.config["WEATHER_ALERT_TTL"]
    )

    create.assert_called_once()

    assert create.call_args.kwargs[
        "user_id"
    ] == 20

    assert create.call_args.kwargs[
        "notification_type"
    ] == "weather_alert"

    assert "Midžor" in create.call_args.kwargs[
        "message"
    ]


def test_duplicate_notification(context, trail):
    redis_client = MagicMock()
    redis_client.set.return_value = None

    with patch.dict(
        app.extensions,
        {"redis_client": redis_client}
    ):
        with patch(
            "services.weather_alert_service.create_notification"
        ) as create:

            result = send_weather_alert(
                trail,
                20,
                "strong_wind",
                "Očekuje se jak vjetar."
            )

    assert result is False
    create.assert_not_called()


def test_failed_notification_releases_key(
    context, trail
):
    redis_client = MagicMock()
    redis_client.set.return_value = True

    with patch.dict(
        app.extensions,
        {"redis_client": redis_client}
    ):
        with patch(
            "services.weather_alert_service.create_notification",
            side_effect=RuntimeError("Database error")
        ):
            with pytest.raises(RuntimeError):
                send_weather_alert(
                    trail,
                    20,
                    "strong_wind",
                    "Očekuje se jak vjetar."
                )

    redis_client.delete.assert_called_once_with(
        "weather:alert:10:20:strong_wind"
    )


def test_no_alerts_for_trail(context, trail):
    with patch(
        "services.weather_alert_service.get_alert_weather"
    ):
        with patch(
            "services.weather_alert_service.detect_weather_alerts",
            return_value={}
        ):
            with patch(
                "services.weather_alert_service.send_weather_alert"
            ) as send:

                assert check_trail_weather(
                    trail
                ) == 0

    send.assert_not_called()


def test_no_followed_trails(context):
    with patch(
        "services.weather_alert_service.get_followed_trails",
        return_value=[]
    ):
        with patch(
            "services.weather_alert_service.check_trail_weather"
        ) as check:

            assert check_all_followed_trails() == 0

    check.assert_not_called()


@pytest.mark.parametrize(
    "error",
    [
        WeatherUnavailableError,
        CircuitOpenError
    ]
)
def test_unavailable_weather_skips_cycle(
    context, trail, error
):
    with patch(
        "services.weather_alert_service.get_followed_trails",
        return_value=[trail, trail]
    ):
        with patch(
            "services.weather_alert_service.check_trail_weather",
            side_effect=error()
        ) as check:

            assert check_all_followed_trails() == 0

    check.assert_called_once()


def test_successful_cycle(context, trail):
    with patch(
        "services.weather_alert_service.get_followed_trails",
        return_value=[trail, trail]
    ):
        with patch(
            "services.weather_alert_service.check_trail_weather",
            return_value=3
        ):

            assert check_all_followed_trails() == 6