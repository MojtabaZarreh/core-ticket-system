# Core Ticket System

A production-oriented, asynchronous ticket management API built with **FastAPI**, **SQLAlchemy 2.0**, and **PostgreSQL**.

The system provides secure authentication, role-based access control, ticket lifecycle management, department assignment, messaging, file attachments, token revocation, Redis caching, structured request logging, and database migrations.

---

## Features

* JWT-based authentication with access and refresh tokens
* Secure password hashing using PBKDF2-SHA256
* Access-token blacklisting and refresh-token revocation
* Role-based access control (`USER`, `ADMIN`)
* Ticket creation, retrieval, and closure
* Ticket priority and status management
* Department-based ticket assignment
* User-to-department relationships
* Ticket conversations with file attachments
* Redis-backed user caching
* Structured request logging with request IDs, IP addresses, status codes, and response times
* Async PostgreSQL database access
* Alembic database migrations
* Dockerized development and deployment environment
* Automated tests with `pytest` and `pytest-asyncio`

---

## Tech Stack

| Layer            | Technology              |
| ---------------- | ----------------------- |
| API              | FastAPI                 |
| Database         | PostgreSQL 16           |
| ORM              | SQLAlchemy (Async)      |
| Migrations       | Alembic                 |
| Cache            | Redis 7                 |
| Authentication   | JWT                     |
| Password Hashing | PBKDF2-SHA256           |
| Validation       | Pydantic                |
| Server           | Uvicorn                 |
| Containerization | Docker & Docker Compose |
| Testing          | Pytest                  |

---

## Architecture

The project follows a layered architecture separating HTTP routing, business logic, data access, and infrastructure concerns.

```text
.
├── api/
│   └── v1/
│       └── routes/          # API endpoints
├── core/                    # Configuration, security, Redis, logging
├── database/                # Async database engine and sessions
├── dependencies/            # Authentication and authorization dependencies
├── middleware/              # Request/response middleware
├── models/                  # SQLAlchemy ORM models
├── repositories/            # Database access layer
├── schemas/                 # Pydantic request/response schemas
├── services/                # Business logic
├── alembic/                 # Database migrations
├── tests/                   # Automated tests
├── uploads/                 # Uploaded files
├── logs/                    # Application logs
├── main.py                  # FastAPI application entry point
├── Dockerfile
├── docker-compose.yaml
├── Pipfile
└── .env.example
```

---

## API Modules

All API endpoints are versioned under:

```text
/api/v1
```

### Authentication

```text
POST   /auth/register
POST   /auth/login
POST   /auth/refresh
POST   /auth/logout
```

### Users

```text
GET    /users
GET    /users/{user_uuid}
POST   /users
PATCH  /users/{user_uuid}
POST   /users/deactivate/{user_uuid}
```

### Tickets

```text
POST   /tickets
GET    /tickets
GET    /tickets/{ticket_uuid}
PATCH  /tickets/{ticket_uuid}/close
```

### Messages

```text
POST   /messages
```

### Departments

```text
GET    /departments
POST   /departments
PATCH  /departments/{department_id}
DELETE /departments/{department_id}
```

---

## Authentication Flow

The authentication system uses short-lived JWT access tokens and persistent refresh tokens.

```text
Register
   ↓
Login
   ↓
Access Token + Refresh Token
   ↓
Authenticated API Requests
   ↓
Access Token Expiration
   ↓
Refresh Token Rotation
```

Access tokens include a unique `jti` identifier, allowing individual tokens to be revoked and blacklisted.

---

## Configuration

Create a `.env` file based on `.env.example`:

```env
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/database
SECRET_KEY=your_secret_key
REDIS_HOST=localhost
REDIS_PORT=6379
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=3
```

---

## Running with Docker

Start the complete application stack:

```bash
docker compose up --build
```

The application automatically:

1. Starts PostgreSQL
2. Starts Redis
3. Applies pending Alembic migrations
4. Starts the FastAPI application

The API will be available at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

---

## Running Locally

Install dependencies:

```bash
pipenv install
```

Activate the virtual environment:

```bash
pipenv shell
```

Apply migrations:

```bash
alembic upgrade head
```

Start the development server:

```bash
uvicorn main:app --reload
```

---

## Database Migrations

Create a new migration:

```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:

```bash
alembic upgrade head
```

Rollback the latest migration:

```bash
alembic downgrade -1
```

---

## Testing

Run the test suite:

```bash
pytest
```

The test suite covers authentication, password hashing, JWT handling, repositories, services, and ticket operations.

---

## Security

The project includes several security mechanisms:

* JWT-based authentication
* Token expiration
* Refresh-token revocation
* Access-token blacklisting
* Password hashing
* Role-based authorization
* User-level resource ownership validation
* Environment-based secret management
* Protected API endpoints through FastAPI dependencies

---

## License

This project is currently private and intended for internal or controlled use.
