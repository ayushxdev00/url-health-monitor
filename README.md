# PulseCheck — URL Health Monitor

A local-first endpoint monitor. Add HTTP/HTTPS URLs, run real HTTP checks, and see response status, latency, and the last check time. Data persists in SQLite; no account or external service is required.

## Requirements
- Python 3.10+
- No third-party Python packages (standard library only)

## Run
```bash
python -m monitor.server
```
Open http://localhost:8000. Set `PORT` or `DATABASE_PATH` in your environment to override defaults. `.env.example` documents the supported settings; Python does not automatically load `.env` files.

## Tests
```bash
python -m unittest discover -s tests -v
```

## API
- `GET /api/health` — process health
- `GET /api/monitors` — list monitored URLs
- `POST /api/monitors` — JSON `{ "url": "https://example.com" }`
- `POST /api/monitors/:id/check` — perform a live HTTP GET check
- `DELETE /api/monitors/:id` — remove a monitor

A response with HTTP 200–399 is considered up. HTTP errors and network failures are recorded as down. Requests have an 8-second timeout. Checks are on-demand in this version; it does not run a background scheduler.

## Project layout
- `monitor/core.py` — URL validation, SQLite store, HTTP checker
- `monitor/server.py` — standard-library JSON API and static file server
- `static/` — responsive dashboard
- `tests/` — unit tests

## Notes
This tool makes outbound requests to URLs you submit. Only monitor endpoints you own or are authorized to test. It binds to `0.0.0.0`; keep it on a trusted network unless you add authentication and access controls.
