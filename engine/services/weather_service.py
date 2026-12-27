import json
import math

from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError

from flask import current_app


WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherUnavailableError(Exception):
    pass


def validate_coordinates(latitude, longitude):
    if not math.isfinite(latitude):
        raise ValueError("Invalid latitude.")

    if not math.isfinite(longitude):
        raise ValueError("Invalid longitude.")

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")


def build_weather_url(latitude, longitude):
    validate_coordinates(latitude, longitude)

    params = {
        "latitude": latitude,
        "longitude": longitude,

        "current": (
            "temperature_2m,"
            "wind_speed_10m,"
            "precipitation,"
            "weather_code"
        ),

        "hourly": (
            "temperature_2m,"
            "visibility,"
            "wind_speed_10m,"
            "precipitation,"
            "weather_code"
        ),

        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "weather_code,"
            "precipitation_sum,"
            "wind_speed_10m_max"
        ),

        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
        "timezone": "UTC",
        "forecast_days": 3
    }

    return f"{WEATHER_API_URL}?{urlencode(params)}"


def get_current_visibility(data):
    current_time = data["current"]["time"]

    current_hour = (
        datetime.fromisoformat(current_time)
        .replace(minute=0, second=0, microsecond=0)
        .isoformat(timespec="minutes")
    )

    hourly = data["hourly"]

    try:
        index = hourly["time"].index(current_hour)

        return hourly["visibility"][index]

    except (ValueError, IndexError):
        return None


def fetch_weather(latitude, longitude):
    url = build_weather_url(latitude, longitude)

    timeout = current_app.config.get(
        "WEATHER_API_TIMEOUT",
        5
    )

    try:
        with urlopen(url, timeout=timeout) as response:
            data = json.loads(
                response.read().decode("utf-8")
            )

    except (
        URLError,
        TimeoutError,
        OSError,
        ValueError
    ) as error:

        raise WeatherUnavailableError(
            "Weather provider is unavailable."
        ) from error

    try:
        if data.get("error"):
            raise ValueError("Weather provider error.")

        current = dict(data["current"])
        current["visibility"] = get_current_visibility(data)

        return {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": "UTC",
            "fetched_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "current": current,
            "hourly": data["hourly"],
            "daily": data["daily"],

            "current_units": {
                **data["current_units"],
                "visibility": "m"
            },

            "hourly_units": data["hourly_units"],
            "daily_units": data["daily_units"]
        }

    except (
        KeyError,
        TypeError,
        ValueError,
        AttributeError
    ) as error:

        raise WeatherUnavailableError(
            "Invalid weather provider response."
        ) from error


def get_weather(latitude, longitude):
    weather = fetch_weather(latitude, longitude)

    return {
        **weather,
        "source": "open-meteo",
        "stale": False
    }