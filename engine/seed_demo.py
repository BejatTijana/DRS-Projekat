
import argparse
from pathlib import Path

from app import app
from extensions import db

from demo.demo_users import seed_users
from demo.demo_admin import seed_admin_requests
from demo.demo_profiles import seed_profiles
from demo.demo_trails import seed_trails
from demo.demo_interactions import seed_interactions
from demo.demo_comments import seed_comments
from demo.demo_activity import seed_activity

from services.popular_trails_service import (
    invalidate_popular_trails,
)
from services.author_cache_service import (
    invalidate_top_authors,
)


def cleanup_images(created_images):
    uploads = Path(app.root_path) / "uploads"

    for image_path in created_images:
        destination = uploads / image_path

        try:
            destination.unlink(missing_ok=True)
        except OSError as error:
            print(f"[WARNING] Image cleanup failed: {error}")


def seed_demo():
    with app.app_context():

        created_images = []

        try:
            print("\n=== TRAG DEMO DATA ===")

            print("\n--- Users ---")
            users = seed_users()

            existing_profiles = {
                user.profile_image
                for user in users.values()
                if user.profile_image
            }

            print("\n--- Trails ---")
            trails = seed_trails(
                users,
                created_images,
            )

            print("\n--- Administration ---")
            seed_admin_requests(users)

            print("\n--- Interactions ---")
            interactions = seed_interactions(
                users,
                trails,
            )

            print("\n--- Comments ---")
            comments = seed_comments(
                users,
                trails,
            )

            print("\n--- Hiking activity ---")
            activity = seed_activity(
                users,
                trails,
            )

            print("\n--- Profile images ---")

            try:
                profiles = seed_profiles(users)
            finally:
                for user in users.values():
                    path = f"profiles/demo-avatar-{user.id}.png"

                    if (
                        user.profile_image == path
                        and path not in existing_profiles
                    ):
                        created_images.append(path)

            db.session.commit()

        except Exception:
            db.session.rollback()
            cleanup_images(created_images)
            raise

        invalidate_popular_trails()
        invalidate_top_authors()

        print("\n=== DEMO DATA READY ===")
        print(f"Demo users: {len(users)}")
        print(f"Demo trails: {len(trails)}")
        print(f"New profile images: {profiles}")
        print(f"New ratings: {interactions['ratings']}")
        print(f"New favorites: {interactions['favorites']}")
        print(f"New comments: {comments}")
        print(f"New crossings: {activity['crossings']}")
        print(f"New follows: {activity['follows']}")
        print(f"New notifications: {activity['notifications']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Populate TRAG demo data."
    )

    parser.add_argument(
        "--local-demo",
        action="store_true",
        help="Populate a local development database.",
    )

    args = parser.parse_args()

    if not args.local_demo:
        parser.error(
            "Use --local-demo for local development."
        )

    seed_demo()
