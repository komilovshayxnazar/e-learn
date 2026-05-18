# Hayotiy Ilm — E-Learning Platform

**Hayotiy Ilm** (meaning "Lifelong Knowledge" in Uzbek) is a multi-tenant e-learning API platform built with **FastAPI**, **PostgreSQL (pgvector)**, **Redis**, **Celery**, **RabbitMQ**, and **Google Gemini AI**. It supports schools (tenants), user authentication, quiz management, AI-powered chat, leaderboards, and analytics.

---

## Architecture Overview

```
┌───────────────────────┐
│       FastAPI         │  ─── REST API (port 8000)
│  (Uvicorn + ASGI)     │
├───────────────────────┤
│    Celery Worker      │  ── Background tasks (AI, analytics)
├───────────────────────┤
│   PostgreSQL (pgvec)  │  ── Primary database (port 5432)
├───────────────────────┤
│        Redis          │  ── Caching / rate limiting (port 6379)
├───────────────────────┤
│      RabbitMQ         │  ── Message broker for Celery (port 5672)
└───────────────────────┘
```

All services are **Dockerized** and can be started with a single `docker compose up`.

---

## Tech Stack

| Layer            | Technology                                      |
| ---------------- | ----------------------------------------------- |
| **API**          | FastAPI, Uvicorn                                |
| **Database**     | PostgreSQL 16 + pgvector                        |
| **ORM / Migr.**  | SQLAlchemy 2.0, Alembic                         |
| **Auth**         | JWT (python-jose) + bcrypt (passlib)            |
| **Cache**        | Redis                                           |
| **Task Queue**   | Celery + RabbitMQ                               |
| **AI**           | Google Gemini (gemini-1.5-flash)                |
| **Validation**   | Pydantic v2                                     |
| **Container**    | Docker, Docker Compose                          |
| **Testing**      | pytest, pytest-asyncio, httpx                   |

---

## Project Structure

```
E-Learn/
├── backend/
│   ├── alembic/                    # Database migrations
│   │   ├── versions/               # Migration scripts
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/             # FastAPI route handlers
│   │   │       ├── auth.py         # Authentication (register/login)
│   │   │       ├── schools.py      # School (tenant) management
│   │   │       ├── quizzes.py      # Quiz CRUD and attempts
│   │   │       ├── ai.py           # Gemini-powered AI chat
│   │   │       ├── leaderboard.py  # Per-school leaderboards
│   │   │       └── analytics.py    # Analytics endpoints
│   │   ├── core/
│   │   │   ├── config.py           # Settings (env-based)
│   │   │   ├── database.py         # Async SQLAlchemy engine + session
│   │   │   ├── security.py         # JWT + password hashing
│   │   │   └── middleware.py       # CORS + tenant isolation
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── school.py
│   │   │   ├── user.py
│   │   │   ├── quiz.py
│   │   │   └── quiz_attempt.py
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   │   ├── school.py
│   │   │   ├── user.py
│   │   │   ├── quiz.py
│   │   │   └── analytics.py
│   │   ├── services/               # Business logic layer
│   │   │   ├── analytics.py
│   │   │   ├── cache.py
│   │   │   ├── gemini.py
│   │   │   ├── leaderboard.py
│   │   │   └── rate_limiter.py
│   │   ├── celery_worker.py        # Celery app instance
│   │   └── main.py                 # FastAPI app entry point
│   ├── tests/
│   │   └── test_main.py            # Basic API tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env                        # Local environment variables
├── docker-compose.yml              # All services orchestration
├── database-diagram.mermaid        # ERD in Mermaid format
├── diagram.dio / diagram.png/svg   # Architecture diagrams
└── .gitignore
```

---

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/install/)
- (Optional) [Google Gemini API key](https://aistudio.google.com/app/apikey) for AI features

### 1. Clone the repository

```bash
git clone <repository-url>
cd E-Learn
```

### 2. Configure environment

Create a `backend/.env` file (or use the existing one):

```env
DATABASE_URL=postgresql+asyncpg://hayotiy_ilm:hayotiy_ilm_secret@localhost:5432/hayotiy_ilm
DATABASE_URL_SYNC=postgresql+psycopg2://hayotiy_ilm:hayotiy_ilm_secret@localhost:5432/hayotiy_ilm
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=amqp://hayotiy_ilm:hayotiy_ilm_secret@localhost:5672//
SECRET_KEY=hayotiy-ilm-super-secret-key-change-in-production
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Start all services

```bash
docker compose up --build
```

This starts:
| Service        | Container Name         | Port |
| -------------- | ---------------------- | ---- |
| PostgreSQL     | `hayotiy_ilm_db`       | 5432 |
| Redis          | `hayotiy_ilm_redis`    | 6379 |
| RabbitMQ       | `hayotiy_ilm_rabbitmq` | 5672 |
| FastAPI        | `hayotiy_ilm_api`      | 8000 |
| Celery Worker  | `hayotiy_ilm_celery`   | —    |

### 4. Access the API

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health check**: [http://localhost:8000/health](http://localhost:8000/health)

---

## API Endpoints

| Method | Endpoint                               | Description                  |
| ------ | -------------------------------------- | ---------------------------- |
| POST   | `/schools`                             | Create a new school (tenant) |
| POST   | `/auth/register`                       | Register a user              |
| POST   | `/auth/login`                          | Login (returns JWT)          |
| GET    | `/quizzes`                             | List quizzes                 |
| POST   | `/quizzes`                             | Create a quiz                |
| POST   | `/quizzes/{id}/attempt`                | Submit a quiz attempt        |
| POST   | `/ai/chat`                             | AI-powered chat (Gemini)     |
| GET    | `/leaderboard`                         | School leaderboard           |
| GET    | `/analytics`                           | Platform analytics           |

> Full interactive documentation is available at `/docs`.

---

## Multi-Tenancy

The platform uses **school-level multi-tenancy**. Each school is an isolated tenant:

- When creating a school via `POST /schools`, a unique slug is generated.
- Users belong to a specific school (`school_id`).
- Data across quizzes, attempts, and leaderboards is scoped per school.
- The `TenantIsolationMiddleware` automatically filters requests based on the authenticated user's school.

---

## AI Features

Leveraging **Google Gemini** (`gemini-1.5-flash`):

- **AI Chat** (`POST /ai/chat`) — contextual AI assistant for students.
- **Rate limiting** — free-tier users get 5 chats/hour; premium users get 100.
- Configurable via `GEMINI_API_KEY`, `GEMINI_MODEL`, and `GEMINI_MAX_TOKENS` in settings.

---

## Testing

```bash
# Run inside the container or with a local virtualenv
cd backend
pytest -v
```

Uses `pytest`, `pytest-asyncio`, and `httpx` (for `TestClient`).

---

## Database Migrations

Migrations are managed with **Alembic** and **run automatically** on container startup (`alembic upgrade head`).

```bash
# Generate a new migration
cd backend
alembic revision --autogenerate -m "description"

# Apply migrations manually
alembic upgrade head

# Rollback
alembic downgrade -1
```

---

## Configuration

All settings are defined in `backend/app/core/config.py` and loaded from environment variables (or `.env` file):

| Variable                     | Default                          | Description                  |
| ---------------------------- | -------------------------------- | ---------------------------- |
| `DATABASE_URL`               | *(see config)*                   | Async PostgreSQL DSN         |
| `DATABASE_URL_SYNC`          | *(see config)*                   | Sync PostgreSQL DSN          |
| `REDIS_URL`                  | `redis://localhost:6379/0`       | Redis connection             |
| `CELERY_BROKER_URL`          | `amqp://...`                     | RabbitMQ connection          |
| `SECRET_KEY`                 | *(see config)*                   | JWT signing key              |
| `ALGORITHM`                  | `HS256`                          | JWT algorithm                |
| `ACCESS_TOKEN_EXPIRE_MINUTES`| `10080` (7 days)                 | JWT expiry                   |
| `GEMINI_API_KEY`             | `None`                           | Google Gemini API key        |
| `GEMINI_MODEL`               | `gemini-1.5-flash`               | Gemini model name            |
| `GEMINI_MAX_TOKENS`          | `250`                            | Max output tokens per AI req |
| `FREE_TIER_AI_LIMIT`         | `5`                              | AI chats/hr for free users   |
| `PREMIUM_TIER_AI_LIMIT`      | `100`                            | AI chats/hr for premium users|

---

## License

This project is proprietary software.# e-learn
