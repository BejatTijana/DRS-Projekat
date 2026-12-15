import json
import os
import smtplib
import time
import logging

from email.message import EmailMessage

import redis


logging.basicConfig(level=logging.INFO)

EMAIL_QUEUE = "drs:email:queue"
FAILED_QUEUE = "drs:email:failed"

REDIS_URL = os.environ["REDIS_URL"]

SMTP_HOST = os.getenv(
    "SMTP_HOST",
    "mailpit"
)

SMTP_PORT = int(
    os.getenv("SMTP_PORT", "1025")
)

SMTP_FROM = os.getenv(
    "SMTP_FROM",
    "noreply@drs.local"
)


def send_email(data):
    message = EmailMessage()

    message["From"] = SMTP_FROM
    message["To"] = data["recipient"]
    message["Subject"] = data["subject"]

    message.set_content(data["body"])

    with smtplib.SMTP(
        SMTP_HOST,
        SMTP_PORT,
        timeout=10
    ) as smtp:
        smtp.send_message(message)


def run_worker():
    redis_client = redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True
    )

    logging.info("Email worker started.")

    while True:
        try:
            result = redis_client.blpop(
                EMAIL_QUEUE,
                timeout=5
            )

            if result is None:
                continue

            _, raw_message = result

            try:
                data = json.loads(raw_message)

                send_email(data)

                logging.info(
                    "Email sent successfully."
                )

            except Exception:
                logging.exception(
                    "Email sending failed."
                )

                redis_client.rpush(
                    FAILED_QUEUE,
                    raw_message
                )

        except redis.exceptions.RedisError:
            logging.exception(
                "Redis connection failed."
            )

            time.sleep(5)


if __name__ == "__main__":
    run_worker()