import pytest
import uuid

from datetime import date

from app import app
from extensions import db
from models.user import User
from models.trail import Trail
from models.rating import Rating
from models.favorite import Favorite
from services.auth_service import clear_failed_attempts


PASSWORD = "Test123!"


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture
def test_data():

    users = {}
    emails = []

    with app.app_context():

        for role in ("hiker", "author", "admin"):

            email = f"test-{role}-{uuid.uuid4().hex}@example.com"

            user = User(
                first_name="Test",
                last_name=role,
                email=email,
                birth_date=date(2001, 1, 1),
                gender="female",
                country="Serbia",
                street="Test street",
                street_number="10",
                role=role
            )

            user.set_password(PASSWORD)

            db.session.add(user)
            db.session.flush()

            users[role] = {
                "id": user.id,
                "email": email
            }

            emails.append(email)

        trail = Trail(
            author_id=users["author"]["id"],
            name=f"Test trail {uuid.uuid4().hex}",
            mountain_massif="Fruska Gora",
            trail_type="circular",
            distance_km=12.5,
            elevation_gain_m=450,
            highest_point_m=539,
            latitude=45.15,
            longitude=19.75,
            recommended_season="Spring",
            departure_time="08:00",
            estimated_duration_minutes=240,
            difficulty="medium",
            recommended_group_size=5,
            equipment="Hiking shoes and water",
            route_description="Test route",
            is_marked=True,
            has_water_source=True,
            has_mountain_hut=False,
            child_friendly=False,
            pets_allowed=True
        )

        db.session.add(trail)
        db.session.commit()

        trail_id = trail.id

    yield {
        "users": users,
        "trail_id": trail_id
    }

    with app.app_context():

        trail = db.session.get(Trail, trail_id)

        if trail:
            db.session.delete(trail)

        for email in emails:

            clear_failed_attempts(email)

            user = User.query.filter_by(
                email=email
            ).first()

            if user:
                db.session.delete(user)

        db.session.commit()


def login(client, email):

    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization":
            f"Bearer {response.json['access_token']}"
    }


@pytest.fixture
def hiker_headers(client, test_data):

    return login(
        client,
        test_data["users"]["hiker"]["email"]
    )


@pytest.fixture
def author_headers(client, test_data):

    return login(
        client,
        test_data["users"]["author"]["email"]
    )


@pytest.fixture
def admin_headers(client, test_data):

    return login(
        client,
        test_data["users"]["admin"]["email"]
    )


# TEST 1 - Successful rating

def test_rate_trail(client, test_data, hiker_headers):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": 5}
    )

    assert response.status_code == 200

    with app.app_context():

        rating = Rating.query.filter_by(
            trail_id=trail_id,
            user_id=test_data["users"]["hiker"]["id"]
        ).first()

        assert rating is not None
        assert rating.value == 5


# TEST 2 - Get ratings

def test_get_ratings(client, test_data, hiker_headers):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": 4}
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["average"] == 4
    assert response.json["count"] == 1
    assert len(response.json["ratings"]) == 1


# TEST 3 - Empty ratings

def test_empty_ratings(client, test_data, hiker_headers):

    trail_id = test_data["trail_id"]

    response = client.get(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json["average"] == 0
    assert response.json["count"] == 0
    assert response.json["ratings"] == []


# TEST 4 - Update existing rating

def test_update_rating(client, test_data, hiker_headers):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": 5}
    )

    assert response.status_code == 200

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": 3}
    )

    assert response.status_code == 200

    with app.app_context():

        ratings = Rating.query.filter_by(
            trail_id=trail_id,
            user_id=test_data["users"]["hiker"]["id"]
        ).all()

        assert len(ratings) == 1
        assert ratings[0].value == 3


# TEST 5 - Invalid rating values

@pytest.mark.parametrize(
    "value",
    [0, 6, -1, 2.5, "5", True, None]
)
def test_invalid_rating(
    client, test_data, hiker_headers, value
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=hiker_headers,
        json={"value": value}
    )

    assert response.status_code == 400


# TEST 6 - Author cannot rate own trail

def test_rate_own_trail(
    client, test_data, author_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=author_headers,
        json={"value": 5}
    )

    assert response.status_code == 403


# TEST 7 - Administrator cannot rate trails

def test_admin_cannot_rate(
    client, test_data, admin_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        headers=admin_headers,
        json={"value": 5}
    )

    assert response.status_code == 403


# TEST 8 - Rating without authentication

def test_rating_without_token(client, test_data):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/ratings",
        json={"value": 5}
    )

    assert response.status_code == 401


# TEST 9 - Add favorite

def test_add_favorite(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    with app.app_context():

        favorite = Favorite.query.filter_by(
            trail_id=trail_id,
            user_id=test_data["users"]["hiker"]["id"]
        ).first()

        assert favorite is not None


# TEST 10 - Get favorites

def test_get_favorites(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me/favorites",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["id"] == trail_id


# TEST 11 - Prevent duplicate favorites

def test_duplicate_favorite(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    for _ in range(2):

        response = client.post(
            f"/api/trails/{trail_id}/favorite",
            headers=hiker_headers
        )

        assert response.status_code == 200

    with app.app_context():

        count = Favorite.query.filter_by(
            trail_id=trail_id,
            user_id=test_data["users"]["hiker"]["id"]
        ).count()

        assert count == 1


# TEST 12 - Remove favorite

def test_remove_favorite(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.delete(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 200

    response = client.get(
        "/api/users/me/favorites",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


# TEST 13 - Remove nonexistent favorite

def test_remove_missing_favorite(
    client, test_data, hiker_headers
):

    trail_id = test_data["trail_id"]

    response = client.delete(
        f"/api/trails/{trail_id}/favorite",
        headers=hiker_headers
    )

    assert response.status_code == 404


# TEST 14 - Author cannot favorite own trail

def test_favorite_own_trail(
    client, test_data, author_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=author_headers
    )

    assert response.status_code == 403


# TEST 15 - Administrator cannot add favorites

def test_admin_cannot_favorite(
    client, test_data, admin_headers
):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite",
        headers=admin_headers
    )

    assert response.status_code == 403


# TEST 16 - Favorite without authentication

def test_favorite_without_token(client, test_data):

    trail_id = test_data["trail_id"]

    response = client.post(
        f"/api/trails/{trail_id}/favorite"
    )

    assert response.status_code == 401


# TEST 17 - Empty favorites

def test_empty_favorites(client, hiker_headers):

    response = client.get(
        "/api/users/me/favorites",
        headers=hiker_headers
    )

    assert response.status_code == 200
    assert response.json == []


# TEST 18 - Administrator cannot list favorites

def test_admin_cannot_list_favorites(
    client, admin_headers
):

    response = client.get(
        "/api/users/me/favorites",
        headers=admin_headers
    )

    assert response.status_code == 403