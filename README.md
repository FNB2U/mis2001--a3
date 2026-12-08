# Task Manager — MIS2001 Individual Assignment 3

A simple to-do app with three separate parts:

| Component | Technology | Container | Port |
|-----------|-----------|-----------|------|
| Frontend  | HTML/JS served by nginx (also proxies `/api`) | `frontend` | 8080 (host) |
| Backend   | Python Flask REST API (gunicorn) | `backend` | 5000 (internal) |
| Database  | PostgreSQL 16 | `db` | 5432 (internal) |

```
Browser ──► frontend (nginx :8080) ──/api──► backend (Flask :5000) ──► db (PostgreSQL)
            [frontend-net]                     [frontend-net + backend-net]  [backend-net]
```

The database is only on `backend-net`, so the frontend cannot reach it directly.

## Run with Docker (recommended)

You need Docker Desktop (or Docker Engine with the Compose plugin).

```bash
git clone <this-repo-url>
cd <repo-folder>
docker compose up -d --build
```

Open **http://localhost:8080**. The page footer should show `Database: postgres`.

Stop it with `docker compose down`. Add `-v` to also delete the database volume.

### Optional settings

No special settings are needed; defaults work out of the box. To override, create a `.env` file next to `docker-compose.yml`:

```
APP_PORT=8080            # change if port 8080 is already in use
POSTGRES_USER=taskuser
POSTGRES_PASSWORD=taskpass
POSTGRES_DB=tasks
```

## Run locally without Docker

Without `DATABASE_URL`, the backend uses a local SQLite file.

```bash
# terminal 1 – backend
cd backend
pip install -r requirements.txt
python app.py                      # http://localhost:5000/api/health

# terminal 2 – frontend
cd frontend
python -m http.server 8000         # open http://localhost:8000
```

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check (shows which database is used) |
| GET | `/api/tasks` | List tasks |
| POST | `/api/tasks` | Create a task: `{"title": "..."}` |
| PATCH | `/api/tasks/<id>` | Toggle done / not done |
| DELETE | `/api/tasks/<id>` | Delete a task |

## CI/CD (GitHub Actions)

`.github/workflows/ci-cd.yml` runs on every pull request to `main`, every push to `main`, and on manual dispatch:

1. **test**: installs the backend dependencies and runs `pytest`.
2. **integration**: builds all containers with `docker compose`, waits for the health check, then creates and reads a task through frontend → backend → database.
3. **deploy** (push to `main` only): builds and pushes the backend and frontend images to GitHub Container Registry (`ghcr.io/<owner>/task-manager-backend` and `task-manager-frontend`).
