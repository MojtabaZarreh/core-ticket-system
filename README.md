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
- 🚪 **Role-based access control** (`superuser`, `admin`, `user`, `agent`) enforced via FastAPI dependencies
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

**Windows** — Start Docker Desktop in Linux container mode. In CMD or PowerShell, run the following from an interactive terminal. The launcher uses Windows PowerShell 5.1 and does not require OpenSSL or Python on the host.

```powershell
git clone https://github.com/MojtabaZarreh/core-ticket-system.git
cd core-ticket-system
.\setup.cmd
```

If you already built the current images, run `.\setup.cmd --no-build`. You can also run `.\setup.ps1 -NoBuild` directly from PowerShell if your execution policy permits it.

**Linux** — Run from an interactive terminal on a Linux host with Docker Engine, Docker Compose v2 with `up --wait` and `--wait-timeout`, and OpenSSL.

```bash
git clone https://github.com/MojtabaZarreh/core-ticket-system.git
cd core-ticket-system
sh setup.sh
```

On first run, setup writes a private `.env` with random PostgreSQL and JWT credentials. It builds the images, starts the services, waits for migrations and health checks, then prompts for the first superuser. Enter a username, email, phone, optional full name and password twice. The password is hidden. No default panel account is created.

Open [the staff panel](http://127.0.0.1:9002) and sign in with the username and password you chose. For a remote server, run this on your computer and leave the SSH session open. Replace `USER@SERVER` with your SSH destination.

```bash
ssh -N -L 9002:127.0.0.1:9002 USER@SERVER
```

- If the current images are already built or you cancelled account creation, run `sh setup.sh --no-build` on Linux or `.\setup.cmd --no-build` on Windows.
- Setup preserves an existing `.env` and never resets an account. If an admin exists, see [Superuser setup](#superuser-setup) for explicit promotion. If all staff are inactive, recover the original account before proceeding.
- Back up `.env` with the database. Restore it before using an existing PostgreSQL volume. Generating new credentials does not change the password of an initialized database.
- New setups bind the API and panel to loopback. Older environments without `TICKET_BIND_IP` keep their previous API and panel bindings. PostgreSQL and Redis host ports bind to loopback. For public access, use an HTTPS reverse proxy to the panel on port 9002, set `PANEL_SECURE_COOKIES=true` and rerun setup. Set `RESEND_API_KEY` for email delivery.
- To start manually with your own configured `.env`, run `docker compose up --build -d`. For a new Compose database, match `TICKET_DB_PASSWORD` to the password in `DATABASE_URL`.

| Service | Container | Port |
|---|---|---|
| Staff panel (Nginx) | `panel` | `9002` |
| API (FastAPI/Uvicorn) | `ticket_app` | `8000` |
| PostgreSQL 16 | `ticket_postgres` | `5432` |
| Redis 7 | `ticket_redis` | `6379` |

The sample credentials in `.env.example` are for local development only.

The app container runs `alembic upgrade head` before starting Uvicorn, so migrations apply automatically on every startup. Uploaded files and logs persist via the `./uploads` and `./logs` bind mounts.

Once running, visit:

- Staff panel: `http://localhost:9002`
- API base: `http://localhost:8000/api/v1`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Staff panel

Sign in with an existing administrator or superuser. On a new installation, create the first staff account using the command in [Superuser setup](#superuser-setup).

- Administrators see the ticket queues they can access, can reply with attachments and close tickets, and can view the department and service directories. Staff can edit their own profiles.
- Superusers can also manage users and department membership, create support services, and issue integration API keys.
- The language switch on the sign-in page and in the workspace supports Persian (RTL) and English (LTR). The inbox opens first. Summary cards count all visible tickets before filters. Search by subject, requester name, external user ID, or UUID prefix. Date filters use inclusive UTC calendar days. Analytics shows the latest six visible tickets, current status totals, and daily arrivals for 7 or 30 UTC days. The panel proxies API and attachment requests on the same origin. Panel sessions use HTTP-only cookies. Set `PANEL_SECURE_COOKIES=true` when deploying the panel over HTTPS.

### Option B — API development (no Docker)

```bash
# 1. Install Python 3.10 and Pipenv, then install dependencies
pipenv install --dev

# 2. Provide a running PostgreSQL and Redis instance, and a .env file
cp .env.example .env
# Set DATABASE_URL and REDIS_HOST to localhost (or your local services' hosts).

# 3. Apply migrations
pipenv run alembic upgrade head

# 4. Start the API with hot reload
pipenv run uvicorn main:app --reload --no-access-log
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
| `MAX_UPLOAD_FILES` | Maximum attachments per ticket or reply (default 5) |
| `MAX_UPLOAD_FILE_BYTES` | Maximum bytes per attachment (default 10 MiB) |
| `MAX_REQUEST_BODY_BYTES` | Maximum bytes in an HTTP request body (default 51 MiB, including multipart overhead) |
| `PANEL_SECURE_COOKIES` | Set to `true` for staff sessions on an HTTPS deployment |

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
| **RefreshToken** | A refresh-token digest used to validate and rotate sessions. |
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
- **Refresh token** — a long-lived random string returned to the client and **rotated on every use**. PostgreSQL stores its SHA-256 digest. The upgrade converts existing refresh tokens in place, preserving active sessions. Downgrading this migration revokes the existing refresh tokens.

### Flow

1. **Register** (`POST /auth/register`) — creates the user and emails a 6-digit verification code (cached in Redis, 200s TTL) via a background task.
2. **Verify email** (`POST /users/verify-email`) — accepts the JSON body `{"user_email":"user@example.com","code":123456}`.
3. **Login** (`POST /auth/login`) — validates credentials and issues an access/refresh token pair.
4. **Refresh** (`POST /auth/refresh`) — accepts the JSON body `{"refresh_token":"..."}` and atomically exchanges it for a new token pair.
5. **Logout** (`POST /auth/logout`) — authenticates with the bearer header, blacklists that access token, and deletes the matching refresh token for the caller. Send the refresh token in the JSON body.

Login allows 10 attempts per username and client IP per minute. Email verification allows 5 attempts per email address in 200 seconds. Excess attempts return `429`.

Application request logs contain a request ID, route template, status, and duration. Docker disables Uvicorn access logging and the database engine hides SQL parameters.

### Request Authentication

`get_current_user` decodes the bearer JWT, rejects blacklisted tokens, and loads the user's current role and active status from PostgreSQL on each authenticated request.

### Authorization

`require_roles(*roles)` is a dependency factory that enforces the caller's role is in an allow-list:

```python
current_user = Depends(require_roles(Role.ADMIN, Role.SUPERUSER))
```

Users can access their own tickets. Admins can access their departments' tickets and the unassigned queue. Superusers can access all internal and external tickets and manage users, departments, memberships, and service API keys. The ticket scope applies to lists, details, replies, closing, and downloads.

### Superuser setup

After starting the app and applying its migrations, run the interactive command for a new installation.

```bash
docker compose run --rm app python -m create_superuser
```

If an administrator already exists, promote the chosen active account explicitly. Replace `YOUR_ADMIN_USERNAME` with that account's username.

```bash
docker compose run --rm app python -m create_superuser --promote-admin YOUR_ADMIN_USERNAME
```

---

## API Reference

Base path: `/api/v1` · Full interactive docs at **`/docs`** (Swagger) or **`/redoc`**.

### Auth — `/auth`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/login` | — | Authenticate and receive an access + refresh token pair. |
| `POST` | `/refresh` | — | Exchange a valid refresh token for a new token pair. |
| `POST` | `/logout` | authenticated account | Revoke the current access and refresh tokens. |
| `POST` | `/register` | — | Create a new account and trigger email verification. |

### Users — `/users`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | superuser | List users. |
| `GET` | `/{user_uuid}` | self, superuser | Get a user's profile. |
| `POST` | `/` | superuser | Create a user account. |
| `PATCH` | `/{user_uuid}` | self, superuser | Update a user's profile. |
| `POST` | `/deactivate/{user_uuid}` | superuser | Deactivate another user's account. |
| `POST` | `/verify-email` | — | Confirm an email address with a verification code. |

### Departments — `/departments`

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/` | — | List departments. |
| `POST` | `/` | superuser | Create a department. |
| `PATCH` | `/{department_id}` | superuser | Update a department. |
| `DELETE` | `/{department_id}` | superuser | Delete a department. |
| `POST` | `/{department_id}?user_id={user_id}` | superuser | Assign an existing user to a department. Repeat requests keep one membership. |

### Tickets — `/tickets`

| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/` | user | Create a ticket with an initial message and optional attachments. |
| `GET` | `/` | user, admin, superuser | List tickets the caller can access. |
| `POST` | `/{ticket_uuid}` | owner, admin, superuser | Reply to an accessible ticket, with optional attachments. |
| `GET` | `/{ticket_uuid}` | owner, admin, superuser | Get full ticket detail with its message thread. |
| `PATCH` | `/{ticket_uuid}/close` | admin, superuser | Close an accessible ticket. |

The ticket, user, department, and support service lists accept `limit` (default 50, maximum 100) and `offset` (default 0). The response body is an array and the `X-Total-Count` header reports the total visible records matching the query.

Ticket lists also support `search` (subject or full ticket UUID), `status`, `priority`, and `origin` (`native` or `external`). The filters and total use the caller's ticket permissions.

Internal and external tickets use the same upload limits for creation and replies. Requests exceeding the configured attachment count, file size, or body size return `413`.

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

- [ ] Distinct permissions for the `agent` role (currently defined but not enforced separately from `admin`)
- [ ] Narrower exception handling in service methods, with a global exception handler
- [ ] Configurable CORS origins per environment
- [ ] Keep `.env.example` in sync with all settings required by `core/config.py`

---

## License

This project does not yet declare a license. Add a `LICENSE` file (e.g. MIT, Apache-2.0) to clarify how others may use, modify, and distribute this code.
