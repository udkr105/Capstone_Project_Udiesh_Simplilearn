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

Device and alert data is held only in memory. Restarting Uvicorn clears all registered devices and alerts.
