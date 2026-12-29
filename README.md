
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
manage their profiles, rate trails, save favorites,
record hiking activities and follow trails.

Authors can publish and manage their own trails.

Administrators manage users, author requests,
application statistics and PDF reports.

The platform integrates weather forecasts,
real-time notifications, distributed caching
and background processing.

## Team

| Member | Responsibilities |
|---|---|
| Tijana Bejat | Authentication, infrastructure, Docker, visual identity, weather API, final integration and testing |
| Tijana Blagojevic | User management, profiles, ratings, favorites, trail following, author profiles, statistics, PDF reports and author caching |
| Teodora | Administration, author requests, email worker, WebSocket notifications, weather caching, Circuit Breaker and weather worker |
| Jovana | Trail management, trail images, comments, hiking diary, crossing records and popular trail caching |

## Features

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

- User registration and input validation.
- Personal profile editing.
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
- Geographic coordinates of the highest point.
- Trail distance and elevation information.
- Difficulty and estimated duration.
- Recommended season and departure time.
- Recommended group size and equipment.
- Route description and trail tags.
- Trail search and interactive maps.
- Ratings from 1 to 5.
- Favorite trails.
- Comments with optional images.
- Email notifications to trail authors.

### Hiking diary

- Recording completed trail crossings.
- Crossing date and duration.
- Distance and weather conditions.
- Optional crossing photograph.
- Personal hiking diary.
- Editing and deleting personal records.
- Viewing crossings associated with a trail.
- Fastest recorded trail crossing.
- Personal hiking activity statistics.

### Trail following

- Following and unfollowing trails.
- Personal list of followed trails.
- Notifications about new trail crossings.
- Real-time notification delivery.
- Persistent notifications for offline users.
- Read and unread notification management.

### Weather information

- Open-Meteo API integration.
- Current weather at the highest point of a trail.
- Temperature, wind speed and precipitation.
- Visibility information.
- Three-day weather forecast.
- Server-side weather API communication.
- Redis weather caching.
- Backup weather data.
- Stale data indicators.
- Timeout and error handling.

### Weather resilience

- Distributed Circuit Breaker.
- CLOSED, OPEN and HALF_OPEN states.
- Shared Redis state.
- Atomic state transitions using Lua.
- Controlled recovery attempts.
- Graceful handling of external API failures.
- Shared weather cache for nearby coordinates.

### Weather alerts

- Separate periodic weather worker.
- Monitoring trails with active followers.
- Analysis of the next 24 hours.
- Thunderstorm detection.
- Strong wind detection.
- Heavy precipitation detection.
- Persistent weather notifications.
- Real-time WebSocket delivery.
- Redis-based duplicate alert prevention.

### Author profiles

- Public author information for authenticated users.
- Profile image and country.
- Account creation date.
- Published trail count.
- Average rating and rating count.
- Highest recorded summit.
- List of published trails.

### Administration and reporting

- User and author request management.
- Total number of hikers and authors.
- Total number of published trails.
- Downloadable PDF reports.
- Top five rated authors.
- Most visited mountain massif.
- Total recorded trail crossings.
- PDF generation in a separate Python process.

### Distributed caching

- Popular trail rankings.
- Top author rankings.
- Current weather forecasts.
- Backup weather forecasts.
- Configurable cache expiration.
- Cache invalidation after relevant data changes.
- Shared Circuit Breaker state.
- Duplicate weather alert prevention.

### User interface

- Custom TRAG visual identity.
- Editorial hiking atlas design.
- Responsive layouts.
- Custom mountain imagery.
- Role-based navigation.
- Interactive maps using Leaflet.
- Trail catalog and trail details.
- Personal profile and favorites.
- Hiking diary and followed trails.
- Weather forecast cards.
- Notification bell and unread counter.
- Author profiles.
- Administration dashboard.

## Technologies

### Frontend

- React
- Vite
- JavaScript
- Axios
- React Router
- Leaflet
- React Leaflet
- OpenStreetMap
- Lucide React
- CSS

### Backend

- Python 3.12
- Flask
- Flask-SQLAlchemy
- Flask-JWT-Extended
- Flask-Sock
- Flask-CORS
- Pillow
- ReportLab
- urllib
- subprocess

### Data and infrastructure

- PostgreSQL 17
- Redis 7
- Redis Pub/Sub
- Lua
- Docker
- Docker Compose
- Mailpit
- SMTP
- pytest
- Git and GitHub

### External services

- Open-Meteo — weather forecasts.
- OpenStreetMap — map tiles.

## Architecture

The application uses four main components:

1. Client — React frontend.
2. Engine — Flask REST API and WebSocket server.
3. Database — PostgreSQL relational database.
4. Redis — distributed caching, authentication
   data, token revocation, notifications and queues.

Additional services and processes:

- Email Worker — asynchronous email processing.
- Weather Worker — periodic weather monitoring.
- Report Worker — PDF generation in a separate process.
- Mailpit — local SMTP and email testing interface.

### Communication

    React Client
         |
         | REST API / WebSocket
         v
    Flask Engine
         |
         +---- PostgreSQL
         |
         +---- Redis
         |
         +---- Open-Meteo API
         |
         +---- Report Worker

    Redis Email Queue
         |
         v
    Email Worker
         |
         v
    Mailpit / SMTP

    Weather Worker
         |
         +---- PostgreSQL
         +---- Redis
         +---- Shared Weather Service
                    |
                    v
               Open-Meteo API

The Client communicates with the Engine for
application data and business operations.

Map tiles are loaded from OpenStreetMap.

The Engine manages database access, authentication,
authorization and application business logic.

The Client does not communicate directly with
PostgreSQL, Redis or the Open-Meteo API.

Redis Pub/Sub is used for real-time notifications.

PostgreSQL stores persistent application data
and user notifications.

## Redis usage

| Purpose | Expiration |
|---|---|
| Failed login tracking and account lockout | 15 minutes |
| Revoked JWT identifiers | Until token expiration |
| Popular trails | 10 minutes |
| Top authors | 10 minutes |
| Primary weather cache | 30 minutes |
| Backup weather cache | 6 hours |
| Circuit Breaker recovery period | 60 seconds |
| Duplicate weather alert prevention | 24 hours |

Redis is also used for email queues,
Pub/Sub channels and shared Circuit Breaker state.

Ranking caches are invalidated after relevant
database changes.

Weather cache keys use geographic coordinates
rounded to two decimal places.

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
    │   ├── demo/
    │   ├── models/
    │   ├── routes/
    │   ├── services/
    │   ├── tests/
    │   ├── app.py
    │   ├── config.py
    │   ├── extensions.py
    │   ├── email_worker.py
    │   ├── weather_worker.py
    │   ├── report_worker.py
    │   ├── seed_demo.py
    │   ├── requirements.txt
    │   └── Dockerfile
    ├── docs/
    │   ├── API.md
    │   ├── PLAN.md
    │   ├── PROMPTS.md
    │   ├── DIARY.md
    │   ├── WEATHER.md
    │   ├── WEATHER_RESILIENCE.md
    │   └── FOLLOWING_REPORTS.md
    ├── .env.example
    ├── .gitignore
    ├── AGENTS.md
    ├── docker-compose.yml
    └── README.md

## Prerequisites

- Git
- Docker Desktop
- Docker Compose
- Python 3 for local secret generation

## Installation

Clone the repository:

    git clone https://github.com/BejatTijana/DRS-Projekat.git
    cd DRS-Projekat

The final integrated version is available
on the main branch:

    git switch main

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

Replace JWT_SECRET_KEY in the .env file
with the generated value.

Never commit the .env file or expose secret keys.

Start Docker Desktop and run:

    docker compose up --build -d

Check the containers:

    docker compose ps

## Docker Compose services

| Service | Purpose |
|---|---|
| client | React frontend |
| engine | Flask REST API and WebSocket server |
| db | PostgreSQL database |
| redis | Distributed cache and messaging |
| mailpit | Local SMTP and email testing |
| email-worker | Background email processing |
| weather-worker | Periodic weather monitoring |

The report worker is started on demand
as a separate Python subprocess.

## Application URLs

| Service | URL or address |
|---|---|
| Client | http://localhost:5173 |
| Engine | http://localhost:5000 |
| Health check | http://localhost:5000/api/health |
| REST API | http://localhost:5000/api |
| Admin WebSocket | ws://localhost:5000/ws/admin |
| User WebSocket | ws://localhost:5000/ws/notifications |
| PostgreSQL | localhost:5433 |
| Mailpit | http://localhost:8025 |

Redis and SMTP are accessible internally
through the Docker network.

## User roles

| Role | Permissions |
|---|---|
| Hiker | Profile management, trail browsing, ratings, favorites, comments, diary, following and author requests |
| Author | Applicable hiker permissions and management of own trails |
| Administrator | User management, author requests, statistics and PDF reports |

Newly registered users receive the hiker role.

Author permissions are granted by an administrator.

Authors cannot rate, favorite or comment
on their own published trails.

## Demo data

The project includes a reproducible demo dataset
for local development and project demonstration.

After configuring the environment and starting
the Docker services, run:

    docker compose exec engine python seed_demo.py --local-demo

The original demo dataset includes:

- 5 demo user accounts.
- 6 hiking trails with images.
- 5 generated profile avatars.
- 12 trail ratings.
- 6 favorite trail records.
- 6 trail comments.
- 1 pending author role request.

Repeated execution is designed to prevent
duplicate demo records.

### Demo accounts

All demo accounts use the password Demo123!.

| Email | Role |
|---|---|
| demo-admin@example.com | Administrator |
| demo-author1@example.com | Author |
| demo-author2@example.com | Author |
| demo-hiker1@example.com | Hiker |
| demo-hiker2@example.com | Hiker |

Demo accounts are intended exclusively for
local development and project demonstration.

## Testing

Run all backend tests:

    docker compose exec engine python -m pytest -q

Build the frontend:

    docker compose exec client npm run build

Check the Engine logs:

    docker compose logs --tail=50 engine

Check the Email Worker:

    docker compose logs --tail=50 email-worker

Check the Weather Worker:

    docker compose logs --tail=50 weather-worker

The health endpoint verifies the availability
of PostgreSQL and Redis.

### Integration test results

Test date: 28 December 2026.

| Verification | Result |
|---|---|
| Targeted integration tests | 122 passed |
| Complete backend test suite | 601 passed |
| Failed backend tests | 0 |
| Backend test execution time | 176.50 seconds |
| Frontend production build | Successful |
| Git diff validation | Successful |

The frontend build reports a bundle size warning,
but the production build completes successfully.

Final integrated functional testing on all
team members' computers is still pending.

## Security

- Passwords are stored as hashes.
- JWT secrets use environment configuration.
- Failed login attempts are tracked using Redis.
- Revoked JWT identifiers are stored until expiration.
- Protected routes require authentication.
- Administrative operations require the admin role.
- Trail modification requires author ownership.
- Crossing modification requires record ownership.
- Notifications are restricted to their recipients.
- Uploaded images are validated by format and size.
- User input is validated on the backend.
- SQLAlchemy ORM is used for database operations.
- Public author profiles exclude private account data.
- External weather requests use timeouts.
- PDF subprocess execution uses a timeout.

## Development workflow

The team uses individual feature branches.

Initial development branches:

- feature/authentication
- feature/user-management
- feature/administration
- feature/trail-management

Extended development branches:

- feature/trail-diary
- feature/weather-integration
- feature/weather-resilience
- feature/trail-following

Final integration branch:

    integration/final

Changes are tested before integration.

Documentation commits preserve the original
authorship of individual team members.

The integration branch was merged into main
on 29 December 2026 after final functional verification.

## Stop the application

    docker compose down

Database and Redis volumes are preserved
when the application is stopped normally.

Do not use docker compose down -v unless
intentional removal of local data is required.

## Documentation

- [API documentation](docs/API.md)
- [Development plan](docs/PLAN.md)
- [AI assistance log](docs/PROMPTS.md)
- [Hiking diary and popular trails](docs/DIARY.md)
- [Weather API and integration](docs/WEATHER.md)
- [Weather resilience and notifications](docs/WEATHER_RESILIENCE.md)
- [Following, author profiles and reports](docs/FOLLOWING_REPORTS.md)
- [Development guidelines](AGENTS.md)

## Current project status

The planned project implementation is complete.

All extended application features have been
implemented, tested and merged into main.

All 601 backend tests passed during the
integration test run on 28 December 2026.

Final backend tests, frontend production builds
and functional verification were successfully
completed by all four team members on 29 December 2026.

Real-time notifications, simulated weather alerts,
Circuit Breaker recovery and backup weather caching
were successfully verified.

The final integration was completed through
pull request #40 on 29 December 2026.

## Known limitations

- Email delivery is tested locally using Mailpit.
- Demo hiking data is illustrative.
- Map markers represent trail highest points,
  not verified navigation routes.
- Weather forecasts are estimates and do not
  guarantee actual conditions or hiking safety.
- Backup weather data may be outdated.
- Duplicate alert prevention may suppress another
  event of the same type within 24 hours.
- PDF generation runs in a separate process,
  but the HTTP request waits for its result.
- The current Docker configuration is intended
  for local development and demonstration.
- Public production deployment is not configured.

## Academic project

Faculty of Technical Sciences
University of Novi Sad

Distributed Computer Systems (DRS)
Academic year 2026/2027

TRAG — Hiking Atlas

## Extended demo activity

The demo dataset also includes:

- 12 recorded trail crossings.
- 8 trail following records.
- 6 demo notifications.

Two consecutive seed runs confirmed that existing
demo records are not duplicated.
