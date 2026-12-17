
# TRAG. — Hiking Atlas

A distributed web platform for discovering, sharing
and exploring hiking trails.

**Izvan koordinata. Unutar prirode.**

## About the project

TRAG is a hiking platform developed as part of the
Distributed Computer Systems (DRS) course at the
Faculty of Technical Sciences, University of Novi Sad,
academic year 2026/2027.

The platform allows hikers to discover trails,
manage their profiles, rate trails, save favorites
and share their experiences.

Authors can publish and manage their own trails,
while administrators manage users and author requests.

## Team

| Member | Responsibilities |
|---|---|
| Tijana Bejat | Authentication, infrastructure, Docker, client integration and visual identity |
| Tijana Blagojevic | User management, profiles, ratings and favorites |
| Teodora | Administration, author requests, WebSocket notifications and email worker |
| Jovana | Trail management, trail images and comments |

## Features — KT1

### Authentication

- Email and password authentication.
- Secure password hashing.
- JWT access tokens.
- Redis-based failed login tracking.
- Temporary account lockout after three failed attempts.
- Automatic lockout expiration after 15 minutes.
- JWT revocation on logout.
- Role-based access control.
- Protected frontend and backend routes.

### User management

- User registration.
- Input validation.
- Profile editing.
- Profile image upload.
- Author role requests.
- Administrator approval or rejection.
- Rejection reasons.
- Email notifications.
- Real-time administrator notifications.
- User account management and deletion.

### Trail management

- Trail creation, viewing, editing and deletion.
- Mandatory image when creating a trail.
- Author ownership verification.
- Geographic coordinates.
- Trail distance and elevation information.
- Difficulty and estimated duration.
- Recommended equipment and route description.
- Trail tags and search.
- Ratings from 1 to 5.
- Favorite trails.
- Basic trail comments.

### User interface

- Custom TRAG visual identity.
- Editorial hiking atlas design.
- Responsive layouts.
- Custom mountain imagery.
- Role-based navigation.
- Login and registration pages.
- Trail catalog and trail details.
- Personal profile and favorites.
- Administration dashboard.

## Technologies

### Frontend

- React
- Vite
- JavaScript
- Axios
- React Router
- CSS

### Backend

- Python 3.12
- Flask
- Flask-SQLAlchemy
- Flask-JWT-Extended
- Flask-Sock
- Flask-CORS
- Pillow

### Data and infrastructure

- PostgreSQL 17
- Redis 7
- Docker
- Docker Compose
- Mailpit
- SMTP
- pytest

## Architecture

The application uses a distributed architecture
with four main components:

1. Client — React frontend.
2. Engine — Flask REST API and WebSocket server.
3. Database — PostgreSQL relational database.
4. Redis — temporary authentication data,
   token revocation, notifications and email queue.

Additional services:

- Email Worker — separate process responsible
  for sending email notifications.
- Mailpit — local SMTP server and email testing interface.

The Client communicates exclusively with the Engine.

The Engine manages database access, authentication,
authorization and application business logic.

Redis Pub/Sub is used for real-time notifications.

Email tasks are processed asynchronously by the
Email Worker.

## Project structure

    DRS-Projekat/
    ├── client/
    │   ├── src/
    │   │   ├── assets/
    │   │   ├── components/
    │   │   ├── context/
    │   │   ├── pages/
    │   │   └── services/
    │   └── Dockerfile
    ├── engine/
    │   ├── models/
    │   ├── routes/
    │   ├── services/
    │   ├── tests/
    │   ├── app.py
    │   ├── config.py
    │   ├── extensions.py
    │   ├── email_worker.py
    │   ├── requirements.txt
    │   └── Dockerfile
    ├── docs/
    │   ├── API.md
    │   ├── PLAN.md
    │   └── PROMPTS.md
    ├── .env.example
    ├── .gitignore
    ├── AGENTS.md
    ├── docker-compose.yml
    └── README.md

## Prerequisites

- Git
- Docker Desktop
- Docker Compose

## Installation

Clone the repository:

    git clone https://github.com/BejatTijana/DRS-Projekat.git
    cd DRS-Projekat

Create a local environment configuration.

macOS:

    cp .env.example .env

Windows PowerShell:

    Copy-Item .env.example .env

Generate a local JWT secret.

macOS:

    python3 -c "import secrets; print(secrets.token_hex(32))"

Windows:

    py -c "import secrets; print(secrets.token_hex(32))"

Replace JWT_SECRET_KEY in the .env file with
the generated value.

Never commit the .env file or expose secret keys.

Start Docker Desktop and run:

    docker compose up --build -d

Check the containers:

    docker compose ps

## Application URLs

| Service | URL or address |
|---|---|
| Client | http://localhost:5173 |
| Engine | http://localhost:5000 |
| Health check | http://localhost:5000/api/health |
| REST API | http://localhost:5000/api |
| WebSocket | ws://localhost:5000/ws/admin |
| PostgreSQL | localhost:5433 |
| Mailpit | http://localhost:8025 |

Redis and the SMTP service are accessible internally
through the Docker network.

## User roles

| Role | Permissions |
|---|---|
| Hiker | Profile management, trail browsing, ratings, favorites, comments and author requests |
| Author | Hiker permissions and management of own trails |
| Administrator | User management and author request moderation |

Newly registered users receive the hiker role.

Author permissions are granted by an administrator.

## Testing

Run backend tests:

    docker compose exec engine python -m pytest tests -v

Build the frontend:

    docker compose exec client npm run build

Check service logs:

    docker compose logs engine

Check the email worker:

    docker compose logs email-worker

The health endpoint verifies the availability
of PostgreSQL and Redis.

## Security

- Passwords are stored as hashes.
- JWT secrets are configured through environment variables.
- Failed login attempts are tracked using Redis.
- Revoked JWT identifiers are stored until token expiration.
- Protected routes require authentication.
- Administrative operations require the administrator role.
- Trail modification requires author ownership.
- Uploaded images are validated by format and size.
- User input is validated on the backend.
- SQLAlchemy ORM is used for database operations.

## Development workflow

Each team member works on a separate feature branch:

- feature/authentication
- feature/user-management
- feature/administration
- feature/trail-management

Changes are tested before creating pull requests.

Pull requests are reviewed before merging into main.

## Stop the application

    docker compose down

Database and Redis volumes are preserved when
the application is stopped normally.

## Documentation

- docs/API.md — REST API and WebSocket documentation.
- docs/PLAN.md — development plan.
- docs/PROMPTS.md — AI assistance and verification log.
- AGENTS.md — project development guidelines.

## Current scope

KT1 covers authentication, user management
and trail management.

Email notifications are currently tested locally
using Mailpit.

Additional project requirements will be implemented
during subsequent milestones.

Internal KT1 deadline: 18 December 2026.

## Demo Data

The project includes a reproducible demo dataset for local development and KT1 presentation.

After configuring the `.env` file and starting the Docker services, run:

```bash
docker compose exec engine python seed_demo.py --local-demo
```

The script creates:

- 5 demo user accounts
- 6 hiking trails with images
- 5 generated profile avatars
- 12 trail ratings
- 6 favorite trail records
- 6 trail comments
- 1 pending author role request

Repeated execution prevents duplicate demo records.

### Demo Accounts

All demo accounts use the password `Demo123!`.

| Email | Role |
|---|---|
| demo-admin@example.com | Administrator |
| demo-author1@example.com | Author |
| demo-author2@example.com | Author |
| demo-hiker1@example.com | Hiker |
| demo-hiker2@example.com | Hiker |

### Application URLs

- Client: http://localhost:5173
- Engine API: http://localhost:5000/api
- Health check: http://localhost:5000/api/health
- Mailpit: http://localhost:8025

### Automated Testing

Run all backend tests:

```bash
docker compose exec engine python -m pytest tests -q
```

Verify the frontend production build:

```bash
docker compose exec client npm run build
```

The KT1 implementation includes 257 automated backend tests.

### Important Notes

Demo accounts are intended exclusively for local development and project demonstration.

Hiking trail data is illustrative and should not be used as an actual hiking guide.

Email notifications are delivered to the local Mailpit service.

The project has been tested from a clean repository clone using an independent Docker Compose environment.