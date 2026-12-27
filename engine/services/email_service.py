import json

from flask import current_app


EMAIL_QUEUE = "drs:email:queue"


def enqueue_email(recipient, subject, body):
    redis_client = current_app.extensions[
        "redis_client"
    ]

    message = {
        "recipient": recipient,
        "subject": subject,
        "body": body
    }

    redis_client.rpush(
        EMAIL_QUEUE,
        json.dumps(message)
    )


def notify_role_decision(
    recipient,
    approved,
    reason=None
):
    if approved:
        subject = "Zahtjev je odobren"

        body = (
            "Vaš zahtjev za ulogu autora "
            "je odobren. Sada možete "
            "objavljivati planinarske staze."
        )

    else:
        subject = "Zahtjev je odbijen"

        body = (
            "Vaš zahtjev za ulogu autora "
            "je odbijen.\n\n"
            f"Razlog: {reason}"
        )

    enqueue_email(
        recipient,
        subject,
        body
    )


def notify_new_comment(
    recipient,
    commenter_name,
    trail_name,
    comment_title,
    comment_text
):
    subject = "Novi komentar na vašoj stazi"

    body = (
        f"Korisnik {commenter_name} ostavio je "
        f"novi komentar na vašoj stazi.\n\n"
        f"Staza: {trail_name}\n"
        f"Naslov: {comment_title}\n\n"
        f"Komentar:\n{comment_text}\n\n"
        "Srdačan pozdrav,\n"
        "TRAG - Planinarski atlas"
    )

    enqueue_email(
        recipient,
        subject,
        body
    )