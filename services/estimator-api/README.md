# housing-estimator-api (Task 2 App 1 backend)

FastAPI backend for the Property Value Estimator. It validates house features, calls the Task 1 `housing-price-ML` service, and stores global estimate history in PostgreSQL.

## Responsibilities

- `POST /api/v1/estimates` — validate, call the ML service, persist, return.
- `GET /api/v1/estimates` — global history, newest first, paginated.
- `GET /api/v1/estimates/{id}` — one record.
- `POST /api/v1/estimates/compare` — exactly two IDs for side-by-side comparison.
- `GET /api/v1/model-info` — proxy the Task 1 model metadata.
- `GET /health` — database + ML readiness.

The browser never calls this API directly; Next.js Server Components and Server Actions call it server-side.

## Database

App 1 owns `housing_estimator_db` and schema `estimator`; Alembic history is in `estimator.alembic_version`:

```text
estimator.estimates
├── id UUID PK
├── label
├── seven property features
├── predicted_price, warnings
├── model_version
└── created_at
```

History is **global** for this demonstration: every visitor sees the same records, and there is no login or `session_id`. Do not use this model for real user data without adding authentication and ownership.

Task 1 uses a separate database, `housing_price_db`. App 1 never writes the training table.

## Run with the integrated stack

From the repository root:

```powershell
docker compose up --build -d
```

The App 1 API is at <http://localhost:8001/docs>.

## Local development

From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Ensure PostgreSQL is running and `housing_estimator_db` exists (the integrated Compose stack creates it). Apply the migration:

```powershell
alembic upgrade head
```

Run the API:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

The Task 1 ML service must be reachable at `ML_SERVICE_URL` (default `http://localhost:8000`).

## Tests

```powershell
python -m pytest -q
```

Expected: 13 passed. API tests override the repository and ML client dependencies, so they do not require PostgreSQL or the ML container. Tests cover the OpenAPI `EstimateCreate` example, fractional bedrooms, and API validation.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `housing-estimator-api` | FastAPI title. |
| `APP_VERSION` | `1.0.0` | API version. |
| `LOG_LEVEL` | `INFO` | Logging. |
| `DATABASE_URL` | local `housing_estimator_db` | Persistence and Alembic. |
| `ML_SERVICE_URL` | `http://localhost:8000` | Task 1 service. |
| `ML_TIMEOUT_SECONDS` | `10` | ML request timeout. |
| `MAX_HISTORY_LIMIT` | `50` | Maximum page size. |

## Error mapping

| Situation | Status |
|---|---|
| Invalid field | 422 |
| Compare request not exactly two distinct IDs | 422 |
| Estimate missing | 404 |
| ML unavailable | 503 |
| ML timeout | 504 |
| Database error | 500 with a safe message |
