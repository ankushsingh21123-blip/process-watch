# Process Watch

Predictive-maintenance demo: a Django API and small dashboard for machine sensor readings. Z-score anomaly detection, rolling means, least-squares trend forecasting with R-squared, and a 0-100 machine health score - all computed from scratch in pure Python (no libraries).

Built as a hands-on AI-for-industrial-processes portfolio piece: the same detection loop used for predictive maintenance and quality control on production lines.

## Endpoints
- `GET /api/health` - liveness
- `GET/POST /api/machines` - list / create (JSON `{"name", "sensor", "readings":[...]}` or `{"sample": true}`)
- `GET /api/machines/<id>` - metadata + readings
- `POST /api/machines/<id>/readings` - append a reading; response flags whether it is anomalous
- `GET /api/machines/<id>/analyze[?threshold=2.5]` - rolling mean, anomaly list, health score
- `GET /api/machines/<id>/forecast[?steps=5]` - fitted trend + forecast points
- `GET /` - dashboard that exercises the API

## Implementation
- `pm/detect.py` - population z-scores, rolling window mean, least-squares linear trend with R-squared and n-step forecast, composite health score (anomaly fraction + downward-trend penalty). Pure Python.
- SQLite storage via Django ORM; readings stored as a JSON list per machine.
- 21 tests: unit tests for every statistic and API tests for every endpoint (`python3 -m django test --settings=config.settings`).

## Deploy
Vercel Python runtime, empty `vercel.json`, SQLite at `DB_PATH=/tmp/db.sqlite3`, migrations run from `config/wsgi.py` on cold start.

## Input and retry behaviour

A reading must be finite and its magnitude cannot exceed 1e150. If another request has already changed the saved history, refresh before retrying the append.
