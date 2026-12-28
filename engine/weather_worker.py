import time
import logging

from models.trail_follow import TrailFollow

from app import app

from extensions import db

from services.weather_alert_service import (
    check_all_followed_trails
)


logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


def run_weather_worker():

    logger.info("Weather worker started.")

    interval = app.config[
        "WEATHER_CHECK_INTERVAL"
    ]

    while True:

        try:
            with app.app_context():

                try:
                    sent_count = (
                        check_all_followed_trails()
                    )

                    logger.info(
                        "Weather check completed. "
                        "Notifications sent: %s",
                        sent_count
                    )

                finally:
                    db.session.remove()

        except Exception:
            logger.exception(
                "Weather worker cycle failed."
            )

        time.sleep(interval)


if __name__ == "__main__":
    run_weather_worker()