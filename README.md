# NetPulse

Start the API from the project root:

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI.

Run tests:

```bash
.venv/bin/python -m pytest -q
```

Run the sequential versus concurrent probe demonstration:

```bash
.venv/bin/python -m examples.async_probe_demo
```

## Authentication

NetPulse login uses Argon2 password verification and 30-minute HS256 JWT access tokens. Set `JWT_SECRET_KEY` in an ignored local `.env` file; do not use a hardcoded production secret. The key must contain at least 32 characters.

- `POST /auth/login`: public login endpoint
- `GET /auth/me`: protected profile endpoint
- `GET /devices`, `/devices/{device_id}`, `/devices/summary`, `/alerts`, `/analytics/devices`, `/devices/{device_id}/probe`: require a valid active-user bearer token
- `POST /devices` and `PATCH /devices/{device_id}/status`: require the `admin` role

Missing or invalid credentials return 401 with `WWW-Authenticate: Bearer`; viewer write attempts return 403. Browser React access uses the bearer token and profile only in memory. Logout clears both. Refreshing the browser requires login again.

## Demo users

Set local-only values in `.env`:

```text
DEMO_ADMIN_PASSWORD=at-least-12-local-characters
DEMO_VIEWER_PASSWORD=at-least-12-local-characters
JWT_SECRET_KEY=at-least-32-random-local-characters
```

Then seed twice:

```bash
python -m scripts.seed_users
python -m scripts.seed_users
python -m pytest -q
```

The first run inserts missing users. The second run skips existing users without overwriting passwords or roles.

Local HTTP is suitable for learning only. This implementation does not provide refresh tokens, token revocation, MFA, password reset or production rate limiting.

## Structured request tracing

NetPulse uses standard Python logging and structlog to emit application events as JSON. Every HTTP request receives or validates an `X-Request-ID` response header. Use a supplied ID in terminal requests, for example:

```bash
curl -i http://127.0.0.1:8000/health -H "X-Request-ID: lab-trace-401"
```

A JSON event contains fields such as `event`, `level`, `timestamp`, `request_id` and, where relevant, `device_id`. `request_id` correlates route, service, alert and completion events for one HTTP request. `device_id` identifies the network device and is not a substitute for `request_id`.

The documented INFO/WARNING/ERROR usage is:

- INFO: successful workflow milestones and request completion
- WARNING: expected handled failures such as duplicate or missing devices
- ERROR: unexpected exceptions, without raw secrets or request payloads

Sensitive keys including `password`, `token`, `api_key`, `authorization` and `secret` are masked as `***`. This redaction is only a safety net: never log complete bodies or personal data.

## Runtime and persistence

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. This lab uses SQLite with synchronous SQLAlchemy 2.x sessions. Database routes are synchronous where practical, so blocking database calls are kept out of async handlers; the probe remains an async endpoint but only performs a non-mutating simulation. The older WSGI interface was designed around the synchronous Python web-server/application model, while ASGI adds native async request support.

NetPulse stores devices and alerts in `netpulse.db`. Restarting Uvicorn does not delete this SQLite file, and registered data remains available after restart. The database file is excluded from Git.
