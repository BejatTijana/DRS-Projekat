from datetime import datetime, timedelta, timezone

from flask import current_app

from extensions import db
from models.trail import Trail
from models.trail_follow import TrailFollow

from services.weather_service import (
    validate_coordinates,
    fetch_weather,
    WeatherUnavailableError
)

from services.weather_cache_service import (
    get_cached_weather,
    save_weather
)

from services.circuit_breaker import (
    call_with_circuit_breaker,
    CircuitOpenError
)

from services.notification_service import (
    create_notification
)


THUNDERSTORM_CODES = (95, 96, 99)


def get_alert_weather(latitude, longitude):
    validate_coordinates(latitude, longitude)

    cached = get_cached_weather(latitude, longitude)

    if cached is not None:
        if not cached.get("stale", False):
            return cached

    weather = call_with_circuit_breaker(
        fetch_weather,
        latitude,
        longitude
    )

    save_weather(latitude, longitude, weather)

    return weather


def detect_weather_alerts(weather, now=None):
    if now is None:
        now = datetime.now(timezone.utc)

    end_time = now + timedelta(hours=24)

    wind_threshold = current_app.config[
        "WEATHER_WIND_THRESHOLD"
    ]

    rain_threshold = current_app.config[
        "WEATHER_RAIN_THRESHOLD"
    ]

    hourly = weather["hourly"]

    alerts = {}

    for index, value in enumerate(hourly["time"]):

        forecast_time = datetime.fromisoformat(value)

        if forecast_time.tzinfo is None:
            forecast_time = forecast_time.replace(
                tzinfo=timezone.utc
            )

        if not now <= forecast_time < end_time:
            continue

        code = hourly["weather_code"][index]

        wind = hourly["wind_speed_10m"][index]

        rain = hourly["precipitation"][index]

        if code in THUNDERSTORM_CODES:
            alerts.setdefault(
                "thunderstorm",
                "Očekuje se grmljavina."
            )

        if wind is not None and wind >= wind_threshold:
            alerts.setdefault(
                "strong_wind",
                "Očekuje se jak vjetar."
            )

        if rain is not None and rain >= rain_threshold:
            alerts.setdefault(
                "heavy_rain",
                "Očekuju se obilne padavine."
            )

    return alerts


def get_followed_trails():
    return Trail.query.filter(
        Trail.id.in_(
            db.session.query(
                TrailFollow.trail_id
            )
        )
    ).all()


def alert_key(trail_id, user_id, alert_type):
    return (
        f"weather:alert:"
        f"{trail_id}:{user_id}:{alert_type}"
    )


def send_weather_alert(
    trail,
    user_id,
    alert_type,
    description
):
    redis_client = current_app.extensions[
        "redis_client"
    ]

    key = alert_key(
        trail.id,
        user_id,
        alert_type
    )

    acquired = redis_client.set(
        key,
        "1",
        nx=True,
        ex=current_app.config["WEATHER_ALERT_TTL"]
    )

    if not acquired:
        return False

    try:
        create_notification(
            user_id=user_id,
            notification_type="weather_alert",
            title="Vremensko upozorenje",
            message=(
                f"Staza: {trail.name}. "
                f"{description} "
                "U naredna 24 sata. "
                "Provjerite uslove prije polaska."
            ),
            trail_id=trail.id
        )

    except Exception:
        db.session.rollback()

        redis_client.delete(key)

        raise

    return True


def check_trail_weather(trail):
    weather = get_alert_weather(
        trail.latitude,
        trail.longitude
    )

    alerts = detect_weather_alerts(weather)

    if not alerts:
        return 0

    followers = TrailFollow.query.filter_by(
        trail_id=trail.id
    ).all()

    sent_count = 0

    for follower in followers:
        for alert_type, description in alerts.items():

            sent = send_weather_alert(
                trail,
                follower.user_id,
                alert_type,
                description
            )

            if sent:
                sent_count += 1

    return sent_count


def check_all_followed_trails():
    trails = get_followed_trails()

    sent_count = 0

    for trail in trails:
        try:
            sent_count += check_trail_weather(trail)

        except (
            WeatherUnavailableError,
            CircuitOpenError
        ):
            current_app.logger.warning(
                "Weather unavailable. "
                "Skipping weather check cycle."
            )

            break

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Weather check failed."
            )

    return sent_count