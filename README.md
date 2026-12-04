# NetPulse

NetPulse is a full-stack network operations demo built for incremental capstone labs. It combines a FastAPI backend, SQLAlchemy 2 with SQLite persistence, structured JSON logging, JWT authentication and role-based access with a React and TypeScript dashboard.

The application is a modular monolith, not a production monitoring platform. It does not ping network hardware. Device status and alert events are simulated or managed through the API.

## Features

- Register, list, search, filter and inspect network devices
- Store devices, alerts and users in SQLite
- Track the `online`/`offline` status transition for one offline alert
- View device distribution and alert analytics
- Run a deterministic, non-mutating asynchronous probe
- Authenticate users with Argon2 password verification and expiring JWT access tokens
- Restrict registration and status updates to administrators
- Allow viewers to read devices, alerts and analytics
- Generate one `X-Request-ID` per HTTP request
- Emit structured JSON application events with secret-field redaction
- Provide loading, empty and error states in React

## Technology Stack

### Backend

- Python 3.11+
- FastAPI 0.121+
- SQLAlchemy 2
- SQLite
- Pydantic 2
- PyJWT
- pwdlib with Argon2
- structlog
- Uvicorn
- pytest and httpx

### Frontend

- React 19
- TypeScript
- Vite
- Native `fetch` API
- No external UI or analytics dependency

## Repository Layout

```text
.
├── app/
│   ├── auth.py                    # Current-user and admin dependencies
│   ├── config.py                  # Environment and JWT/CORS settings
│   ├── events.py                  # Offline-alert event creation
│   ├── logging_config.py          # structlog and standard logging setup
│   ├── main.py                    # FastAPI app, middleware and startup
│   ├── models.py                  # Public Pydantic API models
│   ├── schemas.py                 # Authentication schemas
│   ├── security.py                # Argon2 and JWT helpers
│   ├── db/
│   │   ├── database.py            # SQLite engine and session dependency
│   │   └── models.py              # DeviceRow, AlertRow and UserRow
│   ├── middleware/
│   │   └── request_id.py          # Request ID and completion logging
│   ├── repositories/
│   │   ├── contracts.py           # DeviceRepository Protocol
│   │   ├── device_repository.py   # In-memory implementation
│   │   ├── sqlalchemy_device_repository.py
│   │   └── analytics_repository.py
│   ├── routes/
│   │   ├── analytics.py
│   │   ├── auth.py
│   │   └── devices.py
│   └── services/
│       ├── device_service.py
│       └── probe.py
├── examples/
│   ├── async_probe_demo.py
│   └── sqlite_crud_demo.py
├── scripts/
│   ├── seed_devices.py
│   ├── seed_demo_alerts.py
│   └── seed_users.py
├── tests/
├── frontend/
│   ├── src/
│   │   ├── auth/                  # In-memory auth context
│   │   ├── components/            # Login page
│   │   ├── App.tsx
│   │   └── App.css
│   └── vite.config.ts
├── .env.example
├── requirements.txt
└── SECURITY_ASSESSMENT.md
```

## Prerequisites

- Linux, macOS or Windows
- Python 3.11 or newer
- Node.js and npm
- Git
- VS Code or another terminal/editor environment

## Backend Setup

From the project root:

```bash
python -m venv .venv
```

Activate the environment:

Linux or macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Create local environment configuration:

```bash
cp .env.example .env
```

Edit `.env` with private values:

```dotenv
JWT_SECRET_KEY=replace-with-a-random-secret-of-at-least-32-characters
DEMO_ADMIN_PASSWORD=replace-with-a-private-admin-password
DEMO_VIEWER_PASSWORD=replace-with-a-private-viewer-password
```

Generate a JWT secret locally:

```bash
openssl rand -hex 32
```

Never commit `.env`, password values, JWTs or database backups. `.env` and `netpulse.db` are ignored by Git.

## Start the Backend

Run from the project root:

```bash
.venv/bin/python -m uvicorn app.main:app --reload --port 8001
```

Windows users may use:

```powershell
python -m uvicorn app.main:app --reload --port 8001
```

Backend URLs:

- API base: `http://127.0.0.1:8001`
- Swagger UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`
- Health endpoint: `http://127.0.0.1:8001/health`

## Start the Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open the Vite URL shown by the terminal, normally `http://127.0.0.1:5173/`.

The Vite development server proxies `/api` requests to `http://127.0.0.1:8001`. The frontend URL should not call a backend port directly.

## Authentication

NetPulse uses Argon2 for password verification and HS256 JWT access tokens with a 30-minute lifetime.

Public routes:

- `GET /health`
- `POST /auth/login`
- Swagger/OpenAPI routes

Protected read routes:

- `GET /devices`
- `GET /devices/{device_id}`
- `GET /devices/summary`
- `GET /alerts`
- `GET /analytics/devices`
- `GET /devices/{device_id}/probe`
- `GET /auth/me`

Admin-only routes:

- `POST /devices`
- `PATCH /devices/{device_id}/status`

Send a bearer token after login:

```http
Authorization: Bearer <access-token>
```

HTTP status behavior:

- `401 Unauthorized`: missing, malformed, expired or invalid token
- `403 Forbidden`: authenticated viewer without administrator permission
- `422 Unprocessable Entity`: invalid Pydantic or query parameters
- `409 Conflict`: duplicate device ID
- `404 Not Found`: unknown device or missing route resource

JWTs and user profiles are held in React memory only. Browser refresh clears the token and requires login again.

## Demo Accounts

Passwords must be set in the ignored `.env` file. They are not stored in source control or printed by the seed script.

Seed the accounts twice:

```bash
.venv/bin/python -m scripts.seed_users
.venv/bin/python -m scripts.seed_users
```

The first run inserts missing users. The second run skips existing users without changing passwords or roles.

Usernames:

- `admin`: administrator role
- `viewer`: read-only role

Example login request:

```bash
curl -i -X POST http://127.0.0.1:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"<local-admin-password>"}'
```

Never paste real passwords into terminal history, screenshots or documentation if they are sensitive.

## Core API Workflow

### Device Registration

`POST /devices` requires an admin bearer token:

```json
{
  "device_id": "RTR-106",
  "name": "Chennai-Edge-Router",
  "device_type": "router",
  "ip_address": "192.168.80.10",
  "status": "online"
}
```

Supported device types:

- `router`
- `switch`
- `server`

Supported statuses:

- `online`
- `offline`

`ip_address` must be a valid IPv4 address.

### Device Listing and Filtering

`GET /devices` supports:

- `status=online|offline`
- `device_type=router|switch|server`
- `search=<text>`
- `limit=<1-100>`
- `offset=<zero-or-greater>`

Examples:

```bash
curl -H "Authorization: Bearer <token>" \
  "http://127.0.0.1:8001/devices?status=offline"

curl -H "Authorization: Bearer <token>" \
  "http://127.0.0.1:8001/devices?device_type=router&status=online"

curl -H "Authorization: Bearer <token>" \
  "http://127.0.0.1:8001/devices?search=Chennai&limit=10&offset=0"
```

The API sorts by `device_id` before applying pagination.

### Status Changes and Alerts

Only an existing device that changes from `online` to `offline` creates an offline alert:

```bash
curl -i -X PATCH \
  http://127.0.0.1:8001/devices/RTR-106/status \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"status":"offline"}'
```

Initial offline registration and repeated offline updates do not create duplicate alerts.

### Analytics

`GET /analytics/devices` returns:

- Overall device and status totals
- Counts grouped by device type and status
- Total alert count
- Alert count per device, including devices with zero alerts
- Devices with repeated alerts
- Latest alert for each device

The implementation uses SQLAlchemy expressions for COUNT, SUM, JOIN, LEFT OUTER JOIN, GROUP BY, HAVING and latest-timestamp subquery logic.

### Async Probe

`GET /devices/{device_id}/probe` is deterministic simulation. It waits briefly with `asyncio.sleep(0.2)` and returns:

```json
{
  "device_id": "RTR-106",
  "reachable": true,
  "simulated": true
}
```

It does not change device status or create alerts.

## Data Persistence

SQLite is configured in `app/db/database.py` using:

```text
sqlite:///./netpulse.db
```

Tables:

- `devices`
- `alerts`
- `users`

Tables are created from SQLAlchemy metadata at application startup. No Alembic migrations are included in this lab.

Request sessions:

- Commit once after successful request completion
- Roll back when an exception occurs
- Always close in `finally`
- Never commit inside repository methods

A server restart does not delete `netpulse.db`.

## Architecture

```text
React / Vite
    |
FastAPI routes
    |
DeviceService business rules
    |
SQLAlchemyDeviceRepository
    |
SQLite / SQLAlchemy ORM
```

Responsibilities:

- Routes translate HTTP and dependency results
- DeviceService owns business rules and transitions
- Repositories own storage access
- Event functions stage alert creation
- Pydantic models validate API input/output
- Auth dependencies load and validate active database users

The in-memory repository remains available for Hands-on 1–2 style tests and is replaced by the SQLAlchemy repository for runtime SQLite access.

## Structured Logging and Request Tracing

The application uses structlog with standard Python logging and JSON rendering.

The request middleware:

1. Clears request context variables
2. Validates or generates `X-Request-ID`
3. Binds the ID to structlog context
4. Calls the application
5. Logs `request_completed` with method, path, status and duration
6. Returns the same ID in the response header
7. Clears context in `finally`

Example:

```bash
curl -i http://127.0.0.1:8001/health \
  -H "X-Request-ID: lab-trace-401"
```

Response headers and application events should share `lab-trace-401`.

Safe logging fields include event name, level, timestamp, request ID and device ID. Sensitive keys such as `password`, `token`, `api_key`, `authorization` and `secret` are masked with `***`.

## Security Controls

- Argon2 password hashing
- Fixed JWT algorithm and required claims
- 30-minute access-token expiration
- Active-user lookup on each authenticated request
- Admin-only device writes
- Viewer read access
- Generic login and bearer-token failures
- React input escaping through normal JSX rendering
- SQLAlchemy parameter binding
- CORS restricted to local Vite origins
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`

For production use, add HTTPS, deployment secret management, refresh tokens or secure sessions, revocation, MFA, password reset, rate limiting and a hardened reverse proxy. Local HTTP has no MFA or production-grade revocation controls.

See [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md) for the written assessment.

## Seed Scripts

Device seed:

```bash
.venv/bin/python scripts/seed_devices.py
```

Demo alerts:

```bash
.venv/bin/python scripts/seed_demo_alerts.py
```

Demo users:

```bash
.venv/bin/python -m scripts.seed_users
```

Seed scripts are intended to be repeatable. They skip existing records and do not delete unrelated devices or alerts.

Demo alert cleanup, where supported:

```bash
.venv/bin/python -c "from scripts.seed_demo_alerts import cleanup_demo_alerts; print(cleanup_demo_alerts())"
```

Always back up `netpulse.db` before a write exercise.

## Test Suite

From the project root:

```bash
.venv/bin/python -m pytest -q
```

Tests use isolated temporary SQLite databases. They cover:

- Device registration and domain errors
- Status transitions and offline alerts
- Repository behavior and persistence
- Device summaries
- SQL analytics and repeated-alert HAVING logic
- Async probe behavior
- Request IDs and structured logs
- Sensitive-field redaction
- Argon2 passwords and JWT validation
- Admin/viewer authorization
- CORS and security headers

## Frontend Build

```bash
cd frontend
npm install
npm run build
npm run dev
```

For a production-style local static output:

```bash
cd frontend
npm run build
npm run preview
```

## Async vs. Sync Runtime

Uvicorn is an ASGI server. FastAPI is an ASGI application. ASGI supports native async endpoints and is suitable for concurrent I/O such as the simulated probe.

This project also uses synchronous SQLAlchemy sessions. Database routes can be synchronous `def` route functions so SQLite work stays within FastAPI's worker thread model rather than blocking an async event loop.

WSGI is an older synchronous Python web interface. ASGI extends the runtime model to support async, sync and streaming applications.

## Database and Git Hygiene

Verify ignored files:

```bash
git check-ignore -v .env netpulse.db frontend/node_modules frontend/dist
```

Do not commit:

- `.env`
- `.venv/`
- `netpulse.db`
- Database backup files
- `frontend/node_modules/`
- `frontend/dist/`
- `__pycache__/` directories
- Passwords, JWTs or secret screenshots

## Troubleshooting

### 401 on protected routes

- Verify the login response returned a token
- Send `Authorization: Bearer <token>`
- Confirm the token has not expired
- Confirm the same `JWT_SECRET_KEY` is used for signing and decoding
- Confirm the username exists and `is_active=true`

### 403 on device registration or status update

The authenticated user is valid but lacks the `admin` role. Use the admin account or log out and login again as admin.

### `/api` returns 404 or proxy errors

Confirm Vite points to the backend port in `frontend/vite.config.ts` and that Uvicorn is running.

### Tables missing after startup

- Confirm `app.db.models` is imported before `create_all()`
- Confirm Uvicorn's working directory is the project root
- Confirm you are opening the intended `netpulse.db`

### Duplicate alert rows

Repeated offline updates should not create extra alerts. The demo-alert and offline-transition paths should be verified independently.

### Login users missing

Set passwords in `.env`, then run:

```bash
.venv/bin/python -m scripts.seed_users
```

## Example Verification Commands

Backend tests:

```bash
.venv/bin/python -m pytest -q
```

Frontend build:

```bash
cd frontend
npm run build
```

Async probe demo:

```bash
.venv/bin/python -m examples.async_probe_demo
```

SQLite CRUD demo:

```bash
.venv/bin/python -m examples.sqlite_crud_demo
```

Diff validation:

```bash
git diff --check
```
