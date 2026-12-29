# PulseCheck — URL Health Monitor

A lightweight endpoint monitor. Add HTTP/HTTPS URLs, run live checks, and see response status and latency in a responsive dashboard.

## Live deployment

Deploys on Vercel from the `main` branch. The dashboard is static and the check endpoint runs as a Python serverless function.

- Monitor records are stored in your browser's local storage (per browser/device).
- Checks are on-demand; there is no background scheduler.
- The hosted checker rejects non-public IP destinations to reduce server-side request forgery risk.
- The original local Python + SQLite app remains available below.

## Run locally

Requirements: Python 3.10+, no third-party packages.

```bash
python -m monitor.server
```

Open http://localhost:8000.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Local API

- `GET /api/health` — process health
- `GET /api/monitors` — list monitored URLs
- `POST /api/monitors` — add a monitor
- `POST /api/monitors/:id/check` — perform a live HTTP check
- `DELETE /api/monitors/:id` — remove a monitor

The local version persists monitor records in SQLite. The Vercel-hosted version uses browser local storage so it does not depend on ephemeral serverless disk.

## Project layout

- `monitor/core.py` — URL validation, SQLite store, HTTP checker
- `monitor/server.py` — local JSON API and static file server
- `api/check.py` — Vercel serverless URL-check endpoint
- `static/` — responsive dashboard
- `tests/` — unit tests

Only monitor endpoints you own or are authorized to test.
