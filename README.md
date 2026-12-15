<div align="center">

# Core Ticket System

**An async FastAPI backend for a helpdesk / support-ticket platform**, with JWT auth, role-based access control, department routing, and threaded ticket conversations with file attachments.

![Python](https://img.shields.io/badge/python-3.10-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Redis](https://img.shields.io/badge/Redis-7-DC382D)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

</div>

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Docker Compose](#option-a--docker-compose-recommended)
  - [Local Setup](#option-b--local-no-docker)
- [Configuration](#configuration)
- [Domain Model](#domain-model)
- [Authentication & Authorization](#authentication--authorization)
- [API Reference](#api-reference)
- [Roadmap](#roadmap)
- [License](#license)

---

## Features

- 🔐 **JWT authentication** with short-lived access tokens and rotating, persisted refresh tokens
- 🚪 **Role-based access control** (`admin`, `user`, `agent`) enforced via FastAPI dependencies
- ✉️ **Email verification** on registration (Resend API + Redis-backed one-time codes)
- 🎫 **Ticket workflow** - creation, threaded replies, auto-assignment to the first responding admin, and closing
- 📎 **File attachments** on tickets and messages, stored on disk under date-partitioned paths and served through an authenticated download endpoint
- 🏢 **Department routing** for organizing tickets by team
- ⚡ **Redis-backed access-token blacklist** for revocable auth checks
- 📝 **Structured request logging** middleware with request IDs and timing
- 🐳 **Docker Compose** stack (API + PostgreSQL + Redis) with automatic migrations on startup

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10 |
| Web framework | FastAPI |
| ORM | SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 16 (`asyncpg`) |
| Migrations | Alembic |
| Cache / ephemeral store | Redis 7 |
| Auth | PyJWT + Passlib (`pbkdf2_sha256`) |
| Transactional email | Resend |
| Dependency management | Pipenv |
| Containerization | Docker, Docker Compose |

---

## Architecture

The codebase follows a **layered architecture** that separates HTTP concerns from business logic and persistence:

```
Request
  │
  ▼
api/v1/routes/*     → FastAPI routers — request parsing, HTTP-level authorization
  │
  ▼
schemas/*           → Pydantic models — validation & serialization
  │
  ▼
services/*          → Business logic, transaction boundaries, orchestration
  │
  ▼
repositories/*       → Data-access layer — SQLAlchemy queries
  │
  ▼
models/*             → SQLAlchemy ORM entities
  │
  ▼
PostgreSQL / Redis
```

Cross-cutting concerns are isolated into dedicated modules:

- **`core/`** — settings, JWT & password hashing, Redis client, rotating file logger
- **`dependencies/`** — `get_current_user` (authentication) and `require_roles` (authorization)
- **`middleware/`** — request logging (request ID, method, path, status, duration)
- **`storage/`** — local file storage for attachments
- **`tasks/`** — background email delivery
- **`alembic/`** — database migration history

---

## Project Structure

```
core-ticket-system/
├── alembic/                    # DB migrations
│   ├── env.py
│   └── versions/
├── api/v1/routes/
│   ├── auth.py                 # /auth/*
│   ├── user.py                 # /users/*
│   ├── ticket.py                # /tickets/*
│   ├── department.py            # /departments/*
│   └── router.py                # aggregates all routers
├── core/
│   ├── config.py                # Settings (pydantic-settings)
│   ├── security.py              # JWT + password hashing
│   ├── redis.py                 # Redis client instance
│   └── logger.py                # Rotating file logger
├── database/
│   ├── base.py                  # get_db() dependency
│   └── session.py               # async engine/session factory
├── dependencies/
│   ├── auth.py                  # get_current_user()
│   └── permissions.py           # require_roles()
├── middleware/
│   └── logging_middleware.py
├── models/                      # SQLAlchemy ORM models
├── repositories/                # Data access layer
├── schemas/                     # Pydantic request/response models
├── services/                    # Business logic
├── storage/
│   └── file_storage.py          # Attachment storage on local disk
├── tasks/
│   └── email_tasks.py           # Resend email sending
├── tests/                       # pytest test suite
├── uploads/                     # Runtime attachment storage (mounted volume)
├── logs/                        # Runtime log output (mounted volume)
├── Dockerfile
├── docker-compose.yaml
├── Pipfile / Pipfile.lock
├── main.py                      # FastAPI app entrypoint
└── .env.example
```

---

## Getting Started

### Option A — Docker Compose (recommended)

```bash
# 1. Clone the repository
git clone https://github.com/MojtabaZarreh/core-ticket-system.git
cd core-ticket-system

# 2. Copy and fill in environment variables
cp .env.example .env

# 3. Build and start the API, PostgreSQL, and Redis
docker compose up --build
```

| Service | Container | Port |
|---|---|---|
| API (FastAPI/Uvicorn) | `ticket_app` | `8000` |
| PostgreSQL 16 | `ticket_postgres` | `5432` |
| Redis 7 | `ticket_redis` | `6379` |

The sample environment uses the Compose service hostnames and the development database settings. Set the JWT secret and Resend key in your local `.env` file.

The app container runs `alembic upgrade head` before starting Uvicorn, so migrations apply automatically on every startup. Uploaded files and logs persist via the `./uploads` and `./logs` bind mounts.

Once running, visit:
- API base: `http://localhost:8000/api/v1`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Option B — Local (no Docker)

```bash
# 1. Install Python 3.10 and Pipenv, then install dependencies
pipenv install --dev

# 2. Provide a running PostgreSQL and Redis instance, and a .env file
cp .env.example .env
# Set DATABASE_URL and REDIS_HOST to localhost (or your local services' hosts).

# 3. Apply migrations
pipenv run alembic upgrade head

# 4. Start the API with hot reload
pipenv run uvicorn main:app --reload
```

---

## Configuration

Settings are loaded via `pydantic-settings` (`core/config.py`) from environment variables / a `.env` file.

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async SQLAlchemy connection string, e.g. `postgresql+asyncpg://user:pass@host/db` |
| `SECRET_KEY` | Symmetric signing key for JWT access tokens |
| `ALGORITHM` | JWT signing algorithm (e.g. `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime, in minutes |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime, in days |
| `REDIS_HOST` | Redis hostname |
| `REDIS_PORT` | Redis port |
| `RESEND_API_KEY` | API key for the Resend transactional email service |

> ⚠️ Never commit a real `.env` file. Keep `.env.example` up to date with placeholder values for every variable required by `core/config.py`.

---

## Domain Model

| Entity | Description |
|---|---|
| **User** | An account with a role (`admin`, `user`, `agent`) — used by both customers and support staff. |
| **Department** | An organizational unit that tickets can be routed to (e.g. Billing, Technical Support). |
| **UserDepartment** | Join table assigning an admin user to a department. |
| **Ticket** | A support request opened by a user, with a priority, status, and optional assigned agent/department. |
| **Message** | A single message in a ticket's thread; may include file attachments. |
| **RefreshToken** | A persisted, rotatable opaque token used to mint new access tokens. |
| **BlackListedToken** | A revoked access-token identifier (`jti`), held in Redis until natural expiry. |

```
User ─┬── owns many ──> Ticket ── has many ──> Message
      │                    │
      ├── assigned as agent to ──> Ticket
      │                    │
      └── (admin) belongs to ──> Department <── routed to ── Ticket
```

**Ticket status flow:** `open` → `in_progress` → `resolved` / `closed`
**Ticket priority:** `low` · `medium` · `high`

---

## Authentication & Authorization

### Token Model

- **Access token** — a short-lived JWT signed with `SECRET_KEY`/`ALGORITHM`, carrying `id`, `sub` (user UUID), `exp`, and a unique `jti`.
- **Refresh token** — a long-lived, random opaque string persisted in PostgreSQL and **rotated on every use** (old tokens are marked revoked, preventing reuse if stolen).

### Flow

1. **Register** (`POST /auth/register`) — creates the user and emails a 6-digit verification code (cached in Redis, 200s TTL) via a background task.
2. **Verify email** (`POST /users/verify-email`) — validates the code and marks the account as verified.
3. **Login** (`POST /auth/login`) — validates credentials and issues an access/refresh token pair.
4. **Refresh** (`POST /auth/refresh`) — atomically revokes the old refresh token and issues a new pair.
5. **Logout** (`POST /auth/logout`) — blacklists the access token's `jti` in Redis and deletes the refresh token.

### Request Authentication

`get_current_user` decodes the bearer JWT, rejects blacklisted tokens, and loads the user's current role and active status from PostgreSQL on each authenticated request.

### Authorization

`require_roles(*roles)` is a dependency factory that enforces the caller's role is in an allow-list:

```python
current_user = Depends(require_roles(Role.ADMIN, Role.USER))
```

Users can access their own tickets. Admins can access tickets in departments they belong to and tickets without a department. The same scope applies to lists, details, replies, closing, and downloads.

---

## API Reference

Base path: `/api/v1` · Full interactive docs at **`/docs`** (Swagger) or **`/redoc`**.

### Auth — `/auth`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/login` | — | Authenticate and receive an access + refresh token pair. |
| `POST` | `/refresh` | — | Exchange a valid refresh token for a new token pair. |
| `POST` | `/logout` | user, admin | Revoke the current access and refresh tokens. |
| `POST` | `/register` | — | Create a new account and trigger email verification. |

### Users — `/users`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | admin | List all users. |
| `GET` | `/{user_uuid}` | self | Get a user's own profile. |
| `POST` | `/` | admin | Create a user account. |
| `PATCH` | `/{user_uuid}` | self, admin | Update a user's profile. |
| `POST` | `/deactivate/{user_uuid}` | admin | Deactivate a user account. |
| `POST` | `/verify-email` | — | Confirm an email address with a verification code. |

### Departments — `/departments`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | — | List all departments. |
| `POST` | `/` | admin | Create a department. |
| `PATCH` | `/{department_id}` | admin | Update a department. |
| `DELETE` | `/{department_id}` | admin | Delete a department. |
| `POST` | `/{department_id}?user_id={user_id}` | admin | Assign an existing user to a department. Repeat requests keep one membership. |

### Tickets — `/tickets`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/` | user | Create a ticket with an initial message and optional attachments. |
| `GET` | `/` | user, admin | List tickets the caller can access. |
| `POST` | `/{ticket_uuid}` | owner, admin | Reply to an accessible ticket, with optional attachments. |
| `GET` | `/{ticket_uuid}` | owner, admin | Get full ticket detail with its message thread. |
| `PATCH` | `/{ticket_uuid}/close` | admin | Close an accessible ticket. |

Attachment paths remain under `/uploads/`. Send the bearer token in the `Authorization` header when downloading a file. Browsers can fetch the file with that header and use the returned blob for a preview or download.

### Product integrations

| Method | Path | Description |
|---|---|---|
| `POST` | `/integrations/tickets` | Create a ticket from a multipart form with `subject`, `content`, optional `priority`, and optional `files`. |
| `GET` | `/integrations/tickets` | List the caller's tickets for the active service and external user. Supports `limit` and `offset`. |
| `GET` | `/integrations/tickets/{ticket_uuid}` | Read an owned ticket and its chronological messages. |
| `POST` | `/integrations/tickets/{ticket_uuid}/messages` | Reply using a multipart form with `content` and optional `files`. Closed tickets return `409`. |
| `GET` | `/integrations/tickets/{ticket_uuid}/messages/{message_uuid}/attachments/{attachment_index}` | Download a file from an owned ticket. Use the `path` returned in the message's `attachment_files`. |

Send each attachment under the same form field name, `files`. Text-only requests can also send JSON or omit `files`. The write endpoints use the same form encoding as internal tickets. External tickets enter the admin queue without a department.

Integration endpoints require `X-Support-Service-Key` and `X-External-User-Id`. The product backend reads the user ID from its authenticated session and sends both headers over HTTPS. Store the service key on that backend. Ticket reads, replies, and downloads apply the same service and user ownership checks.

External message responses label the sender as `customer` or `support`. The admin detail view uses its existing sender shape and can download external attachments through `/uploads/` with the admin's bearer token.

---

## Roadmap

- [ ] Pagination for list endpoints (`/users`, `/tickets`, `/departments`)
- [ ] Distinct permissions for the `agent` role (currently defined but not enforced separately from `admin`)
- [ ] Narrower exception handling in service methods, with a global exception handler
- [ ] Configurable CORS origins per environment
- [ ] Keep `.env.example` in sync with all settings required by `core/config.py`

---

## License

This project does not yet declare a license. Add a `LICENSE` file (e.g. MIT, Apache-2.0) to clarify how others may use, modify, and distribute this code.
