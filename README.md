🇫🇷 [Lire en français](README.fr.md)

# Expense Tracker API

[![CI](https://github.com/Cami25-code/expense-tracker-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Cami25-code/expense-tracker-api/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)

A REST API for personal finance management: users record income and expenses, then get monthly reports and spending breakdowns. Built as a backend portfolio project with a focus on **security, testing and automation** rather than plain CRUD.

## Problem

Tracking personal finances in a spreadsheet does not scale: no history per category, no monthly trend, no access from other apps. A small, well-tested API can serve as the backend for a web or mobile client.

## Objective

Build a production-style backend that demonstrates:

- clean layered architecture (routes, schemas, models, security);
- authentication and per-user data isolation;
- real SQL analytics (aggregations, not Python loops);
- automated tests and a CI pipeline;
- a reproducible environment with Docker.

## Architecture

```mermaid
flowchart LR
    Client["Client (Swagger UI / web / mobile)"] -->|HTTPS + JWT| API
    subgraph API["FastAPI application"]
        direction TB
        RL["Rate limiter (slowapi)"] --> R["Routers: auth, transactions, analytics"]
        R --> D["Dependencies: JWT check, DB session"]
        D --> S["Schemas (Pydantic validation)"]
        D --> M["Models (SQLAlchemy ORM)"]
    end
    M --> DB[("PostgreSQL 16")]
```

```
app/
├── api/          # HTTP routes: auth, transactions, analytics + shared dependencies
├── core/         # configuration, password hashing / JWT, rate limiter
├── db/           # engine and session management
├── models/       # SQLAlchemy models (User, Transaction)
├── schemas/      # Pydantic request / response models
└── main.py       # application entry point
tests/            # pytest suite (auth, transactions, analytics, rate limiting)
```

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Framework | FastAPI 0.115, Pydantic v2 |
| Database | PostgreSQL 16, SQLAlchemy 2.0 |
| Auth | JWT (python-jose), bcrypt (passlib) |
| Protection | slowapi (rate limiting) |
| Tests | pytest, httpx / FastAPI TestClient |
| DevOps | Docker, Docker Compose, GitHub Actions |

## Features

**Authentication**
- Register, login, current-user profile (`/me`)
- OAuth2 password flow for Swagger's *Authorize* button

**Transactions**
- Create, read, update (partial), delete income and expenses
- Pagination (`page`, `size`, max 100) and filters (`type`, `category`, `date_from`, `date_to`)

**Analytics** (computed in SQL with `SUM` / `GROUP BY`)
- Summary: total income, total expenses, balance, savings rate
- Monthly report: income, expenses and net for each month of a year
- Spending by category, with percentages, sorted by largest first

## API Documentation

Interactive OpenAPI docs are generated automatically at `http://localhost:8000/docs`.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create an account |
| POST | `/api/auth/login` | Get a JWT (JSON body) |
| POST | `/api/auth/token` | Get a JWT (OAuth2 form, used by Swagger) |
| GET | `/api/auth/me` | Current user |
| POST | `/api/transactions` | Create a transaction |
| GET | `/api/transactions` | List (paginated, filterable) |
| GET / PATCH / DELETE | `/api/transactions/{id}` | Read, update, delete one |
| GET | `/api/analytics/summary` | Totals and savings rate |
| GET | `/api/analytics/monthly?year=2026` | 12-month report |
| GET | `/api/analytics/by-category?type=expense` | Spending breakdown |
| GET | `/health` | Health check |

All endpoints except `register`, `login`, `token` and `health` require `Authorization: Bearer <token>`.

## Security

- **Password hashing**: bcrypt, never stored or returned in clear text.
- **JWT**: signed tokens with expiry; the secret comes from the environment (`SECRET_KEY`).
- **No account enumeration**: login returns the same generic error whether the email or the password is wrong.
- **IDOR protection**: every query is filtered by the authenticated user. Accessing another user's transaction returns `404`, not `403`, so its existence is not revealed. This is covered by dedicated tests.
- **Brute-force protection**: rate limiting of 5 attempts per minute and per IP on `/login` and `/token` (one shared quota, so alternating between the two routes gains nothing) and on `/register`. Beyond the quota the API answers `429`, even with the right password.
- **Input validation**: strictly positive amounts with at most 2 decimals, enumerated transaction types, trimmed non-empty categories, bounded pagination.

## Database

```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : owns
    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        datetime created_at
    }
    TRANSACTIONS {
        uuid id PK
        uuid user_id FK
        enum type "income | expense"
        numeric amount "12,2"
        string category
        string description
        date transaction_date
        datetime created_at
    }
```

Deleting a user cascades to their transactions.

## Testing

```bash
docker compose exec api python -m pytest tests/ -v
```

The suite covers authentication, validation rules, pagination and filters, per-user isolation (IDOR), analytics results checked against hand-computed values, and rate limiting. Tests run against an in-memory SQLite database for speed, with the database dependency overridden; the rate limiter is disabled by default and re-enabled only in its own tests.

## CI/CD

A GitHub Actions workflow (`.github/workflows/ci.yml`) runs on every push and pull request to `main`: it starts a PostgreSQL 16 service container, installs the dependencies and runs the full test suite. The real PostgreSQL service also checks that the application can create its tables on PostgreSQL at startup.

## Screenshots

**Swagger UI**

![Swagger overview](docs/screenshots/swagger-overview.png)

**Spending breakdown by category**

![Analytics](docs/screenshots/analytics.png)

**Green CI pipeline**

![CI](docs/screenshots/ci-green.png)

## Installation

Requirements: Docker and Docker Compose.

```bash
git clone https://github.com/Cami25-code/expense-tracker-api.git
cd expense-tracker-api
docker compose up --build
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

Set a strong secret before any real deployment:

```bash
export SECRET_KEY="$(openssl rand -hex 32)"
```

Run the tests without Docker (Python 3.12):

```bash
pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db python -m pytest tests/ -v
```

## What I Learned

- Isolating each user's data at the query level, and why returning `404` instead of `403` matters.
- Designing rate limits that cannot be bypassed by switching routes.
- Pushing aggregations down to SQL instead of looping in Python.
- Making tests deterministic: dependency overrides, an in-memory database, hand-computed expected values.
- Debugging real environment issues (Docker volumes, port conflicts, version pinning) and reproducing them in CI.

## Limitations

- Tables are created at startup (`create_all`); there are no versioned migrations yet.
- The rate limiter keeps its counters in memory: with several workers it needs a shared store such as Redis. Behind a reverse proxy, the server must run with `--proxy-headers` so that real client IPs are seen.
- Access tokens only: no refresh tokens and no revocation.
- Single currency, and categories are free text rather than a managed list.
- Tests run on SQLite; PostgreSQL is only exercised at application startup in CI.

## Future Improvements

- Alembic migrations
- Refresh tokens and logout
- Redis-backed rate limiting
- Budgets and alerts per category
- CSV import / export
- Frontend dashboard (React)
