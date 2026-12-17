import argparse

from app import app
from extensions import db

from demo.demo_users import seed_users
from demo.demo_admin import seed_admin_requests


def seed_demo():
    with app.app_context():
        try:
            print("\n=== TRAG DEMO DATA ===\n")

            users = seed_users()
            seed_admin_requests(users)

            db.session.commit()

            print("\nDemo data created successfully.")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--local-demo",
        action="store_true",
        help="Populate a local development database.",
    )

    args = parser.parse_args()

    if not args.local_demo:
        parser.error(
            "Use --local-demo only with a local "
            "development database."
        )

    seed_demo()