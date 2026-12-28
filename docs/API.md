
# TRAG — API Documentation

## Base URL

http://localhost:5000/api

WebSocket endpoints:

- ws://localhost:5000/ws/admin
- ws://localhost:5000/ws/notifications

## Authentication

Protected endpoints require the following header:

    Authorization: Bearer <JWT>

JSON requests use:

    Content-Type: application/json

Image uploads use:

    Content-Type: multipart/form-data

## Roles

- hiker
- author
- admin

Database identifiers are integers.
JSON field names use snake_case.

---

## 1. Authentication — Tijana Bejat

| Method | Endpoint | Access |
|---|---|---|
| POST | /auth/login | Public |
| POST | /auth/logout | Authenticated |
| GET | /auth/verify | Authenticated |

### Login

POST /auth/login

Request:

    {
        "email": "user@example.com",
        "password": "Test123!"
    }

Successful response contains:

- message
- access_token
- user

Status: 200 OK.

Invalid credentials return 401.

After three failed login attempts, the account
is temporarily locked for 15 minutes.

Locked accounts return 429 with retry_after
expressed in seconds.

A successful login clears previous failed attempts.

### Logout

POST /auth/logout

Requires a valid JWT.

The token identifier is stored in the Redis
blacklist until token expiration.

Status: 200 OK.

### Verify token

GET /auth/verify

Verifies that the token is valid, not revoked,
and belongs to an existing user.

Status: 200 OK.

---

## 2. User management — Tijana Blagojevic

| Method | Endpoint | Access |
|---|---|---|
| POST | /auth/register | Public |
| GET | /users/me | Authenticated |
| PUT | /users/me | Authenticated |
| POST | /users/me/image | Authenticated |

### Registration

POST /auth/register

Request:

    {
        "first_name": "Ana",
        "last_name": "Jovanovic",
        "email": "ana@example.com",
        "password": "Test123!",
        "birth_date": "2001-06-10",
        "gender": "female",
        "country": "Serbia",
        "street": "Dunavska",
        "street_number": "15"
    }

Validation:

- Required fields must not be empty.
- Email must have a valid format.
- Email must be unique.
- Password length must be between 8 and 128 characters.
- Birth date must be valid and not in the future.
- Gender must be female, male or other.

The default role is hiker.

Status: 201 Created.

Duplicate email: 409 Conflict.

### Get profile

GET /users/me

Returns the authenticated user's profile.

Password hashes are never included in the response.

### Update profile

PUT /users/me

Supported fields:

- first_name
- last_name
- email
- birth_date
- gender
- country
- street
- street_number

Role and password hash cannot be modified
through this endpoint.

### Profile image

POST /users/me/image

Multipart form field:

    image

Supported formats:

- JPEG
- PNG
- WebP

Maximum file size: 5 MB.

---

## 3. Administration — Teodora

| Method | Endpoint | Access |
|---|---|---|
| POST | /role-requests | Hiker |
| GET | /admin/users | Admin |
| DELETE | /admin/users/{id} | Admin |
| GET | /admin/role-requests | Admin |
| POST | /admin/role-requests/{id}/approve | Admin |
| POST | /admin/role-requests/{id}/reject | Admin |

### Request author role

POST /role-requests

Creates a pending author role request.

A user cannot have multiple pending requests.

Status: 201 Created.

### Approve request

POST /admin/role-requests/{id}/approve

Changes the user's role from hiker to author.

Updates the request status to approved.

Queues an email notification.

### Reject request

POST /admin/role-requests/{id}/reject

Request:

    {
        "reason": "Additional verification is required."
    }

The rejection reason is mandatory.

Updates the request status to rejected.

Queues an email containing the rejection reason.

### Delete user

DELETE /admin/users/{id}

Administrators can delete non-administrator accounts.

An administrator cannot delete their own account
or another administrator account.

Tokens belonging to deleted users are rejected.

### WebSocket notifications

URL:

    ws://localhost:5000/ws/admin

After connecting, the client sends:

    {
        "token": "<JWT>"
    }

The server validates the token and administrator role.

Successful connection:

    {
        "type": "connected",
        "message": "Admin WebSocket connected."
    }

New role request notification:

    {
        "type": "new_role_request",
        "request": {}
    }

The request object contains the newly created
role request data.

Notifications are distributed through Redis Pub/Sub.

### Email processing

Email tasks are stored in a Redis queue.

The separate Email Worker retrieves tasks and
sends messages using SMTP.

Local testing interface:

http://localhost:8025

---

## 4. Trail management — Jovana

| Method | Endpoint | Access |
|---|---|---|
| GET | /trails | Authenticated |
| GET | /trails/{id} | Authenticated |
| POST | /trails | Author |
| PUT | /trails/{id} | Owner |
| DELETE | /trails/{id} | Owner |
| POST | /trails/{id}/image | Owner |

### Create trail

POST /trails

Content-Type: multipart/form-data

Required multipart fields:

- data — JSON-encoded trail information.
- image — trail image file.

Example JSON value for the data field:

    {
        "name": "Fruska Gora Trail",
        "mountain_massif": "Fruska Gora",
        "trail_type": "circular",
        "distance_km": 12.5,
        "elevation_gain_m": 450,
        "highest_point_m": 539,
        "latitude": 45.15,
        "longitude": 19.75,
        "recommended_season": "Spring",
        "departure_time": "08:00",
        "estimated_duration_minutes": 240,
        "difficulty": "medium",
        "recommended_group_size": 5,
        "equipment": "Hiking shoes and water",
        "route_description": "Example hiking route",
        "is_marked": true,
        "has_water_source": true,
        "has_mountain_hut": false,
        "child_friendly": false,
        "pets_allowed": true
    }

The values above are illustrative test data.

The image is mandatory when creating a trail.

Supported image formats:

- JPEG
- PNG
- WebP

Maximum image size: 5 MB.

Allowed trail types:

- circular
- one-way
- summit
- ridge
- riverside
- other

Allowed difficulty values:

- easy
- medium
- demanding

Status: 201 Created.

### Update trail

PUT /trails/{id}

Accepts a JSON object containing trail fields
that should be updated.

Only the original author can modify the trail.

The existing image is preserved unless replaced
through the image endpoint.

### Replace trail image

POST /trails/{id}/image

Multipart form field:

    image

Only the original author can replace the image.

### Delete trail

DELETE /trails/{id}

Only the original author can delete the trail.

Unauthorized modifications return 403 Forbidden.

---

## 5. Ratings and favorites — Tijana Blagojevic

| Method | Endpoint | Access |
|---|---|---|
| POST | /trails/{id}/ratings | Hiker or Author |
| GET | /trails/{id}/ratings | Authenticated |
| POST | /trails/{id}/favorite | Hiker or Author |
| DELETE | /trails/{id}/favorite | Hiker or Author |
| GET | /users/me/favorites | Hiker or Author |

### Rate trail

POST /trails/{id}/ratings

Request:

    {
        "value": 5
    }

Rating values must be integers between 1 and 5.

Each user can have one rating per trail.

Submitting another rating updates the existing one.

Authors cannot rate their own trails.

### Get ratings

GET /trails/{id}/ratings

Response contains:

    {
        "average": 4.5,
        "count": 2,
        "ratings": []
    }

The ratings array contains individual rating records.

### Favorites

POST /trails/{id}/favorite

Adds a trail to the authenticated user's favorites.

Duplicate favorite records are prevented.

DELETE /trails/{id}/favorite

Removes a trail from favorites.

GET /users/me/favorites

Returns the authenticated user's favorite trails.

Authors cannot add their own trails to favorites.

---

## 6. Comments — Jovana

| Method | Endpoint | Access |
|---|---|---|
| GET | /trails/{id}/comments | Authenticated |
| POST | /trails/{id}/comments | Hiker or Author |

### Create comment

POST /trails/{id}/comments

Request:

    {
        "title": "Great trail",
        "text": "A very enjoyable hiking experience."
    }

Title and text are mandatory.

Maximum title length: 150 characters.

Maximum text length: 5000 characters.

Authors cannot comment on their own trails.

Status: 201 Created.

### Get comments

GET /trails/{id}/comments

Returns comments associated with the trail.

Comments are ordered by creation time,
newest first.

---

## 7. Images

GET /images/{category}/{filename}

Public endpoint for retrieving uploaded images.

Supported categories:

- profiles
- trails
- comments
- crossings

The comments category stores comment images.
The crossings category stores hiking diary images.

---

## 8. System health

GET /health

Checks the availability of:

- Engine
- PostgreSQL
- Redis

Successful response:

    {
        "engine": true,
        "database": true,
        "redis": true
    }

Status: 200 when healthy.

Status: 503 when a required dependency is unavailable.

---

## 9. Extended comments

POST /trails/{id}/comments

Accepts application/json or multipart/form-data.

Multipart fields:

- title
- text
- image (optional)

Supported image formats: JPEG, PNG and WebP.

Maximum image size: 5 MB.

After successful creation, an email notification
is queued for the trail author.

---

## 10. Hiking diary — Jovana

| Method | Endpoint | Access |
|---|---|---|
| POST | /trails/{id}/crossings | Hiker or Author |
| GET | /trails/{id}/crossings | Authenticated |
| GET | /users/me/crossings | Hiker or Author |
| PUT | /crossings/{id} | Owner |
| DELETE | /crossings/{id} | Owner |
| POST | /crossings/{id}/image | Owner |

### Create crossing

Example JSON request:

    {
        "crossing_date": "2026-12-20",
        "duration_minutes": 180,
        "distance_km": 12.5,
        "weather": "sunny"
    }

For creation with an optional image, use
multipart/form-data with the fields:

- data: JSON-encoded crossing information.
- image: optional image file.

Allowed weather values:

- sunny
- cloudy
- rain
- snow
- fog

The date cannot be in the future.
Duration must be a positive integer.
Distance must be a positive finite number.

Status: 201 Created.

A successful crossing triggers notifications
for eligible followers of the trail.

### Trail crossings

GET /trails/{id}/crossings

Returns crossing records, their count
and the fastest recorded crossing.

### Personal diary

GET /users/me/crossings

Returns the authenticated user's crossing records.

Only the owner can edit, delete or replace
the image of a crossing.

---

## 11. Popular trails — Jovana

GET /trails/popular

Access: Authenticated.

Returns up to ten ranked trails.

Ranking uses average rating, rating count,
favorite count and trail identifier.

Redis key: trails:popular:10

TTL: 600 seconds.

The cache is invalidated after relevant
trail, rating, favorite or user changes.

---

## 12. Weather — Tijana Bejat

GET /trails/{id}/weather

Access: Authenticated.

Returns weather information for the
highest point of the requested trail.

Successful response contains:

- available
- trail_id
- trail_name
- highest_point_m
- weather

The weather object contains current,
hourly and daily forecast information,
units, coordinates and retrieval metadata.

Current weather includes temperature,
wind speed, precipitation and visibility.

The daily forecast covers three days.

Weather source values:

- open-meteo
- cache
- backup

The stale flag identifies backup data.

Status codes:

- 200: Weather information available.
- 400: Invalid geographic coordinates.
- 404: Trail not found.
- 503: Weather information unavailable.

Only the backend communicates with Open-Meteo.

The endpoint shares weather caching and
Circuit Breaker state with the Weather Worker.

---

## 13. Trail following — Tijana Blagojevic

| Method | Endpoint | Access |
|---|---|---|
| POST | /trails/{id}/follow | Hiker or Author |
| DELETE | /trails/{id}/follow | Hiker or Author |
| GET | /trails/{id}/follow | Hiker or Author |
| GET | /users/me/following | Hiker or Author |

Following the same trail repeatedly
does not create duplicate records.

Followers receive notifications about
new crossings and weather alerts.

Users do not receive notifications
about their own newly recorded crossings.

---

## 14. User notifications — Teodora

| Method | Endpoint | Access |
|---|---|---|
| GET | /notifications | Hiker or Author |
| GET | /notifications/unread-count | Hiker or Author |
| PUT | /notifications/{id}/read | Owner |
| PUT | /notifications/read-all | Hiker or Author |

Notification types:

- new_crossing
- weather_alert

Notifications are stored in PostgreSQL.

Users can only access their own notifications.

### User WebSocket

URL:

    ws://localhost:5000/ws/notifications

After connecting, the client sends:

    {
        "token": "<JWT>"
    }

Successful connection:

    {
        "type": "connected",
        "message": "User WebSocket connected."
    }

New notification event:

    {
        "type": "new_notification",
        "notification": {}
    }

The notification object contains
the persisted notification data.

Redis channel:

    drs:user:{user_id}:notifications

Missed notifications can be retrieved
through the REST API.

---

## 15. Author profiles — Tijana Blagojevic

GET /authors/{id}

Access: Authenticated.

Returns public author information,
published trails and author statistics.

Statistics include:

- Total published trails.
- Average rating.
- Rating count.
- Highest recorded summit.

Private account data is excluded.

Status: 404 if the author does not exist.

---

## 16. Administration reports — Tijana Blagojevic

| Method | Endpoint | Access |
|---|---|---|
| GET | /admin/statistics | Admin |
| GET | /admin/report | Admin |

### Statistics

Returns the number of hikers, authors,
their combined total and published trails.

### PDF report

GET /admin/report

Content-Type: application/pdf

Filename: TRAG-izvjestaj.pdf

Contains:

- Top five rated authors.
- Most visited mountain massif.
- Total recorded crossings.

The PDF is generated in a separate process.

Process timeout: 30 seconds.

Status: 503 if report generation fails.

Top author cache:

    authors:top:5

TTL: 600 seconds.

---

## 17. Weather worker and resilience — Teodora

The Weather Worker is a background service,
not a public REST endpoint.

Default configuration:

| Parameter | Value |
|---|---|
| WEATHER_API_TIMEOUT | 5 seconds |
| WEATHER_CACHE_TTL | 1800 seconds |
| WEATHER_BACKUP_TTL | 21600 seconds |
| WEATHER_FAILURE_THRESHOLD | 5 |
| WEATHER_RECOVERY_TIMEOUT | 60 seconds |
| WEATHER_CHECK_INTERVAL | 1800 seconds |
| WEATHER_WIND_THRESHOLD | 60 km/h |
| WEATHER_RAIN_THRESHOLD | 10 mm |
| WEATHER_ALERT_TTL | 86400 seconds |

The worker checks followed trails and
creates persistent weather notifications.

Duplicate alerts are limited using Redis.

Backup weather data is not used for
generating new weather alerts.

---

## HTTP status codes

| Code | Meaning |
|---|---|
| 200 | OK |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 409 | Conflict |
| 422 | Unprocessable Entity |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
| 503 | Service Unavailable |
