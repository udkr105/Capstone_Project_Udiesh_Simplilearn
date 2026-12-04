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

## Runtime and persistence

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. This lab uses SQLite with synchronous SQLAlchemy 2.x sessions. Database routes are synchronous where practical, so blocking database calls are kept out of async handlers; the probe remains an async endpoint but only performs a non-mutating simulation. The older WSGI interface was designed around the synchronous Python web-server/application model, while ASGI adds native async request support.

NetPulse stores devices and alerts in `netpulse.db`. Restarting Uvicorn does not delete this SQLite file, and registered data remains available after restart. The database file is excluded from Git.
