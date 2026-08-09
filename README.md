# Core Ticket System — Technical Documentation

## 1. Overview

**core-ticket-system** is an asynchronous backend API for a helpdesk / support-ticket platform, built with **FastAPI**. It provides user management, role-based access control, department routing, and a ticket–message workflow with file attachments, backed by **PostgreSQL** and **Redis**.

| | |
|---|---|
| **Language** | Python 3.10 |
| **Framework** | FastAPI |
| **Database** | PostgreSQL (async, via `asyncpg` + SQLAlchemy 2.0) |
| **Cache / Ephemeral store** | Redis |
| **Migrations** | Alembic |
| **Auth** | JWT access tokens + opaque refresh tokens |
| **Email** | Resend API (background tasks) |
| **Dependency management** | Pipenv |
| **Containerization** | Docker / Docker Compose |
| **Testing** | pytest + pytest-asyncio |

---

## 2. Architecture

The codebase follows a **layered architecture**, separating HTTP concerns from business logic and persistence:

```
Request
  │
  ▼
api/v1/routes/*      → FastAPI routers: request parsing, HTTP-level authorization
  │
  ▼
schemas/*             → Pydantic models: validation & serialization
  │
  ▼
services/*            → Business logic, transaction boundaries, orchestration
  │
  ▼
repositories/*         → Data-access layer: raw SQLAlchemy queries
  │
  ▼
models/*               → SQLAlchemy ORM entities
  │
  ▼
PostgreSQL / Redis
```

Cross-cutting concerns live in dedicated modules:

- **`core/`** — settings (`config.py`), JWT & password hashing (`security.py`), Redis client (`redis.py`), file logger (`logger.py`)
- **`dependencies/`** — FastAPI dependencies for authentication (`auth.py`) and role-based authorization (`permissions.py`)
- **`middleware/`** — request logging middleware (adds a request ID, logs method/path/status/duration)
- **`storage/`** — local file storage for ticket/message attachments
- **`tasks/`** — background tasks (transactional email via Resend)
- **`alembic/`** — database migration history

### Directory Structure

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
│   ├── user.py
│   ├── department.py
│   ├── ticket.py
│   ├── message.py
│   └── token.py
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
└── .env / .env.example
```

---

## 3. Domain Model

### Entities

| Entity | Description |
|---|---|
| **User** | An account with a role (`admin`, `user`, `agent`), used both by end customers (`user`) and support staff (`admin`). |
| **Department** | An organizational unit that tickets can be routed to (e.g. Billing, Technical Support). |
| **UserDepartment** | Join table assigning an admin user to a department. |
| **Ticket** | A support request opened by a user, with a priority, status, and optional assigned agent/department. |
| **Message** | A single message within a ticket's conversation thread; may include file attachments. |
| **RefreshToken** | A persisted, rotatable opaque token used to mint new access tokens. |
| **BlackListedToken** | A revoked access-token identifier (`jti`), stored in Redis until natural expiry. |

### Entity-Relationship Summary

```
User ─┬── owns many ──> Ticket ── has many ──> Message
      │                    │
      ├── assigned as agent to ──> Ticket
      │                    │
      └── (admin) belongs to ──> Department <── routed to ── Ticket
```

### Key Model Details

**`User`** (`models/user.py`)
- `uuid` — public-facing identifier (never exposes the internal integer `id`)
- `role` — one of `admin`, `user`, `agent` (defined as plain string constants, not a DB enum)
- `is_active` — soft-disable flag (checked at login)
- `is_email_verified` — set via the email verification flow

**`Ticket`** (`models/ticket.py`)
- `status` — `open` → `in_progress` → `resolved` / `closed`
- `priority` — `low` / `medium` / `high`
- `assigned_agent_id` — nullable; populated automatically when an admin first replies
- `assigned_department_id` — set at creation time by the requester

**`Message`** (`models/message.py`)
- `attachment_files` — JSON column storing `[{filename, path}, ...]`
- Every ticket is created with an initial message containing the requester's original description

**`RefreshToken`** (`models/token.py`)
- Rotated on every `/auth/refresh` call (old token marked `is_revoked=True`, a new row is inserted)
- `expires_at` defaults to `now + REFRESH_TOKEN_EXPIRE_DAYS`

---

## 4. Authentication & Authorization

### Token Model

- **Access token** — a short-lived JWT (`ACCESS_TOKEN_EXPIRE_MINUTES`), signed with `SECRET_KEY`/`ALGORITHM`. Payload includes `id`, `sub` (user UUID), `exp`, and a unique `jti`.
- **Refresh token** — a long-lived, cryptographically random opaque string (`REFRESH_TOKEN_EXPIRE_DAYS`), persisted in PostgreSQL and rotated on use.

### Flow

1. **Register** (`POST /auth/register`) — creates the user, then sends a 6-digit verification code to their email via a Resend background task. The code is cached in Redis under `verify_email:{email}` with a 200-second TTL.
2. **Verify email** (`POST /users/verify-email`) — checks the submitted code against Redis; on success, marks `is_email_verified=True` and clears the cache entry.
3. **Login** (`POST /auth/login`) — validates credentials, issues an access token and a persisted refresh token.
4. **Refresh** (`POST /auth/refresh`) — validates and atomically revokes the old refresh token, issues a new access/refresh pair (rotation prevents reuse of stolen refresh tokens).
5. **Logout** (`POST /auth/logout`) — blacklists the access token's `jti` in Redis (TTL = remaining token lifetime) and deletes the associated refresh token.

### Request Authentication

`dependencies/auth.py::get_current_user`:
1. Decodes the bearer JWT and validates its signature/expiry.
2. Rejects the request if the token's `jti` is present in the Redis blacklist.
3. Resolves the user via a **Redis-backed cache** (`user:{uuid}`, 10-minute TTL) to avoid a database hit on every request; falls back to PostgreSQL on a cache miss and repopulates the cache.

### Authorization

`dependencies/permissions.py::require_roles(*roles)` returns a FastAPI dependency that enforces the caller's role is in an allow-list, raising `403 Forbidden` otherwise. It is composed with `get_current_user` and applied per-route, e.g.:

```python
current_user = Depends(require_roles(Role.ADMIN, Role.USER))
```

Object-level checks (e.g. "can this user view this specific ticket/profile") are additionally enforced inside the route handlers.

---

## 5. Ticket Workflow

1. A user submits `POST /tickets/` (multipart form: `subject`, `content`, `priority`, `assigned_department_id`, optional `files[]`).
2. The service layer creates the `Ticket` row and an initial `Message` in the same transaction; attachments are streamed to disk via `storage/file_storage.py` before the message is written.
3. Any subsequent participant (the ticket owner, or any admin) can reply via `POST /tickets/{ticket_uuid}`.
4. **Auto-assignment**: the first time an admin replies to an unassigned ticket, the ticket is automatically assigned to that admin and its status transitions to `in_progress`.
5. An admin can close the ticket via `PATCH /tickets/{ticket_uuid}/close`, setting `status=closed` and clearing the assigned agent.
6. Listing tickets (`GET /tickets/`) is scoped by role: admins see all tickets; regular users see only tickets they created.

### File Attachments

`storage/file_storage.py` writes uploads to a date-partitioned path:

```
uploads/{year}/{month:02d}/{day:02d}/{uuid4}_{original_filename}
```

Uploaded files are served back statically by the app at `/uploads` (mounted in `main.py`).

---

## 6. API Reference

Base path: `/api/v1`

### Auth — `/api/v1/auth`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/login` | — | Authenticate with username/password; returns access + refresh tokens. |
| `POST` | `/refresh` | — | Exchange a valid refresh token for a new access/refresh pair. |
| `POST` | `/logout` | user, admin | Revoke the current access token and refresh token. |
| `POST` | `/register` | — | Create a new user account and trigger email verification. |

### Users — `/api/v1/users`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | admin | List all users. |
| `GET` | `/{user_uuid}` | user, admin | Get a user's own profile. |
| `POST` | `/` | admin | Create a user (e.g. provision a new admin/agent). |
| `PATCH` | `/{user_uuid}` | user (self), admin | Update a user's profile. |
| `POST` | `/deactivate/{user_uuid}` | admin | Deactivate (soft-disable) a user. |
| `POST` | `/verify-email` | — | Confirm an email address using the emailed verification code. |

### Departments — `/api/v1/departments`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | — | List all departments. |
| `POST` | `/` | admin | Create a department. |
| `PATCH` | `/{department_id}` | admin | Update a department. |
| `DELETE` | `/{department_id}` | admin | Delete a department. |

### Tickets — `/api/v1/tickets`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/` | user | Create a ticket with an initial message and optional attachments. |
| `GET` | `/` | user, admin | List tickets (own tickets for users, all tickets for admins). |
| `POST` | `/{ticket_uuid}` | owner, admin | Post a reply/message to a ticket, with optional attachments. |
| `GET` | `/{ticket_uuid}` | owner, admin | Get full ticket detail including its message thread. |
| `PATCH` | `/{ticket_uuid}/close` | admin | Close a ticket. |

> **Note:** interactive OpenAPI documentation is auto-generated by FastAPI and available at `/docs` (Swagger UI) and `/redoc` when the app is running.

---

## 7. Configuration

Settings are loaded via `pydantic-settings` (`core/config.py`) from environment variables / a `.env` file.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Async SQLAlchemy connection string, e.g. `postgresql+asyncpg://user:pass@host/db` |
| `SECRET_KEY` | Symmetric signing key for JWT access tokens |
| `ALGORITHM` | JWT signing algorithm (e.g. `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime |
| `REDIS_HOST` | Redis hostname |
| `REDIS_PORT` | Redis port |
| `RESEND_API_KEY` | API key for the Resend transactional email service |

> `.env.example` in the repository currently omits `REDIS_HOST`, `REDIS_PORT`, and `RESEND_API_KEY` even though `core/config.py` requires them at startup — keep it in sync so new environments don't fail on missing settings.

---

## 8. Running the Project

### Option A — Docker Compose (recommended)

```bash
# 1. Copy and fill in environment variables
cp .env.example .env

# 2. Build and start the app, PostgreSQL, and Redis
docker compose up --build
```

This starts three services:

| Service | Container | Port |
|---|---|---|
| API (FastAPI/Uvicorn) | `ticket_app` | `8000` |
| PostgreSQL 16 | `ticket_postgres` | `5432` |
| Redis 7 | `ticket_redis` | `6379` |

The app container's entrypoint runs `alembic upgrade head` before starting Uvicorn, so migrations are applied automatically on every startup. Uploaded files and logs persist via the `./uploads` and `./logs` bind mounts.

### Option B — Local (no Docker)

```bash
# 1. Install Python 3.10 and Pipenv, then install dependencies
pipenv install --dev

# 2. Provide a running PostgreSQL and Redis instance, and a .env file

# 3. Apply migrations
pipenv run alembic upgrade head

# 4. Start the API with hot reload
pipenv run uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

---

## 9. Testing

```bash
pipenv run pytest
```

The suite covers repositories, services, and the authentication/security utilities using mocked database sessions (`unittest.mock.AsyncMock`) rather than a live database:

- `tests/test_user_auth.py` — token creation/decoding, password hashing, login flow
- `tests/test_user_repository.py`, `tests/test_user_service.py` — user creation
- `tests/test_ticket_repository.py`, `tests/test_ticket_service.py` — ticket creation

---

## 10. Notes & Recommendations

A few observations worth addressing as the project matures:

- **Secrets in version control**: the repository's `.env` contains live-looking credentials (a Resend API key, a database password). Treat any committed `.env` as compromised — rotate the keys and ensure `.env` stays out of git (it is already listed in `.gitignore`, so double-check it was never committed historically).
- **`.env.example` drift**: bring it in line with `core/config.py`'s required settings (see §7) so onboarding doesn't fail on a missing variable.
- **`agent` role**: defined in `models/user.py` but not currently referenced by any `require_roles(...)` check — decide whether agents should have distinct permissions from admins, or remove the unused role.
- **Broad exception handling**: several service methods use bare `except:` / `except Exception as e: raise HTTPException(500, ...)`, which can mask the original error type and complicate debugging/monitoring. Consider narrowing these to expected exceptions and letting unexpected ones propagate to a global exception handler.
- **Pagination**: list endpoints (`GET /users/`, `GET /tickets/`, `GET /departments/`) return unbounded result sets; consider adding pagination as data volume grows.
- **CORS**: currently restricted to a single hardcoded origin (`http://localhost:9002`) in `main.py` — parameterize this via settings for different environments.