import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ["DATABASE_URL"]

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "3600"))
    )

    REDIS_URL = os.environ["REDIS_URL"]

    WEATHER_CACHE_TTL = int(
        os.getenv("WEATHER_CACHE_TTL", "1800")
    )

    WEATHER_BACKUP_TTL = int(
        os.getenv("WEATHER_BACKUP_TTL", "21600")
    )

    WEATHER_API_TIMEOUT = int(
        os.getenv("WEATHER_API_TIMEOUT", "5")
    )

    WEATHER_FAILURE_THRESHOLD = int(
        os.getenv("WEATHER_FAILURE_THRESHOLD", "5")
    )

    WEATHER_RECOVERY_TIMEOUT = int(
        os.getenv("WEATHER_RECOVERY_TIMEOUT", "60")
    )
    
    WEATHER_CHECK_INTERVAL = int(
        os.getenv("WEATHER_CHECK_INTERVAL", "1800")
    )

    WEATHER_WIND_THRESHOLD = float(
        os.getenv("WEATHER_WIND_THRESHOLD", "60")
    )

    WEATHER_RAIN_THRESHOLD = float(
        os.getenv("WEATHER_RAIN_THRESHOLD", "10")
    )

    WEATHER_ALERT_TTL = int(
        os.getenv("WEATHER_ALERT_TTL", "86400")
    )