# DRS-Projekat

Platforma za razmenu planinarskih staza i uspona.

## Team

- Tijana Bejat
- Tijana Blagojevic
- Teodora
- Jovana

## Technologies

- React + Vite
- Python 3.12 + Flask
- PostgreSQL 17
- Redis 7
- SQLAlchemy
- JWT
- REST API
- WebSocket
- Docker Compose

## Project structure

- client/ - React frontend
- engine/ - Flask backend
- docs/ - Project documentation
- docker-compose.yml - Service configuration

## Setup

Clone the repository:

```bash
git clone https://github.com/BejatTijana/DRS-Projekat.git
cd DRS-Projekat
```

Create a local .env file.

macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Replace JWT_SECRET_KEY in .env with a locally
generated secret. Never commit the .env file.

Start the application:

```bash
docker compose up --build -d
```

Check containers:

```bash
docker compose ps
```

## Application URLs

- Client: http://localhost:5173
- Engine: http://localhost:5000
- Health check: http://localhost:5000/api/health
- PostgreSQL: localhost:5433

## Stop the application

```bash
docker compose down
```

## Development

Each team member works on a separate feature branch.
Changes must be tested before merging into main.

## KT1

- Authentication
- User management
- Trail management

Internal deadline: 18.12.2026.