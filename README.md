# Housing Price Demo

A three-part demo for the Housing Price ML exercise:

1. **Task 1 — housing-price-ML:** a containerised FastAPI + Scikit-learn regression inference service.
2. **Task 2 App 1 — Property Value Estimator:** a Python FastAPI backend, a global PostgreSQL estimate history, and a Next.js App Router UI.
3. **Task 2 App 2 — Market Analysis:** a shared-layout placeholder; the Java Spring Boot backend is a later iteration.

The repository is organised as one portal plus independent backend services:

```text
apps/portal                 # Next.js 16 App Router
services/housing-price-ml   # Task 1 model service
services/estimator-api      # Task 2 App 1 Python backend
services/market-api         # App 2 Java backend, future
```

## Architecture

```mermaid
flowchart LR
    B["Browser"] --> P["apps/portal\nNext.js RSC + Server Actions"]
    P --> A["services/estimator-api\nFastAPI :8001"]
    A --> M["services/housing-price-ml\nFastAPI :8000"]
    A --> D[("housing_estimator_db\nestimator.estimates")]
    P -. future .-> J["services/market-api\nSpring Boot"]
    J -. read-only .-> T[("housing_price_db\nhousing_training_data")]
```

- The browser talks only to Next.js. Next.js server code calls the Python estimator API, which calls the ML service.
- History is written only by `estimator-api`.
- Task 1 inference does not query PostgreSQL.
- App 2 will read the training database through a read-only role; it will not write App 1 history.

## Repository layout

```text
housing-price-demo/
├── apps/
│   └── portal/                     # Next.js portal (App 1 + App 2 placeholder)
├── services/
│   ├── housing-price-ml/           # Task 1 service, tests, data, artifacts
│   ├── estimator-api/              # App 1 FastAPI backend + migrations + tests
│   └── market-api/                 # App 2 Java backend, future
├── infra/
│   └── postgres/init/              # creates housing_estimator_db on a fresh volume
├── docs/
│   ├── task1-design.md
│   └── task2-design.md
├── compose.yaml
├── Tasks.md
├── .env.example
└── README.md
```

## Prerequisites

| Tool | Version used |
|---|---|
| Docker Engine / Desktop + Compose v2 | 28.0.4 / v2.34 |
| Python | 3.13 locally; containers use 3.12 |
| Node.js / npm | 24.16 / 11.13 |
| PostgreSQL | 16 (container) |

## Quick start: full stack

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

Expected services:

| Service | URL |
|---|---|
| Next.js portal | <http://localhost:3000> |
| App 1 estimator Swagger | <http://localhost:8001/docs> |
| Task 1 ML Swagger | <http://localhost:8000/docs> |
| PostgreSQL | `localhost:5432` |

The `estimator-migrate` one-shot service applies the App 1 schema before `estimator-api` starts; it exits with code 0 after the migration, so an `Exited (0)` row in `docker compose ps` is expected. Task 1's model artifact is baked into its image, so ML inference works without a database.

Stop the stack with:

```powershell
docker compose down
```

Reset all data (destructive):

```powershell
docker compose down -v
docker compose up --build -d
```

## Database onboarding

One PostgreSQL 16 container holds two independent databases:

| Database | Owner | Contents |
|---|---|---|
| `housing_price_db` | Task 1 | `public.housing_training_data`, 50 labelled rows. |
| `housing_estimator_db` | App 1 | `estimator.estimates`, global demo history. |

The init script `infra/postgres/init/01-create-databases.sql` creates `housing_estimator_db` on a fresh volume. Both services use Alembic explicitly; neither mutates the schema during application startup.

Inspect:

```powershell
docker compose exec postgres psql -U housing -d housing_price_db -c "\d+ housing_training_data"
docker compose exec postgres psql -U housing -d housing_price_db -c "SELECT COUNT(*) FROM housing_training_data;"
docker compose exec postgres psql -U housing -d housing_estimator_db -c "\d+ estimator.estimates"
docker compose exec postgres psql -U housing -d housing_estimator_db -c "SELECT COUNT(*) FROM estimator.estimates;"
```

Apply migrations manually (already done by Compose for App 1):

```powershell
Set-Location services\housing-price-ml
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_db"
alembic upgrade head

Set-Location ..\estimator-api
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_estimator_db"
alembic upgrade head
```

### Task 1 training data

The Task 1 image already contains a trained artifact. To reproduce it:

```powershell
Set-Location services\housing-price-ml
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_db"
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

`python -m ml.train` splits the 50 labelled rows 80/20: 40 rows fit the model, 10 rows are the untouched hold-out, and the **40-row model** is saved as the serving artifact. The unlabelled `Test Data For Prediction.csv` is used for prediction smoke tests only.

Current hold-out metrics:

| Metric | Value |
|---|---:|
| MAE | 7,916.20 |
| RMSE | 10,277.05 |
| R² | 0.981124 |

## App 1 API

Base path: `/api/v1`. The FastAPI docs are at <http://localhost:8001/docs>.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/estimates` | Validate and persist an estimate. |
| `GET` | `/api/v1/estimates` | Global history, newest first. |
| `GET` | `/api/v1/estimates/{id}` | One estimate. |
| `POST` | `/api/v1/estimates/compare` | Exactly two IDs for comparison. |
| `GET` | `/api/v1/model-info` | Proxy Task 1 model metadata. |
| `GET` | `/health` | Database + ML readiness. |

Example:

```powershell
curl.exe -X POST http://localhost:8001/api/v1/estimates `
  -H "Content-Type: application/json" `
  -d '{"label":"Oak Street house","house":{"square_footage":1550,"bedrooms":3,"bathrooms":2,"year_built":1997,"lot_size":6800,"distance_to_city_center":4.1,"school_rating":7.6}}'
```

Compare exactly two:

```powershell
curl.exe -X POST http://localhost:8001/api/v1/estimates/compare `
  -H "Content-Type: application/json" `
  -d '{"ids":["<uuid-a>","<uuid-b>"]}'
```

## Portal / App 1 walkthrough

1. Open <http://localhost:3000/estimator>.
2. Fill the seven fields, or select **Fill example**, and submit.
3. Inspect the predicted value, warnings, input table, and model-term contribution chart.
4. Open **History**; the estimate is stored in the global demo history.
5. Select exactly two history rows and choose **Compare selected**.
6. The comparison page shows both property inputs, predictions, price delta, warnings, and a bar chart.
7. `/market` is the App 2 placeholder with the shared navigation and design system.

Global history is intentional for this demo: there is no login and every visitor sees the same records. Do not store real user data in this configuration.

## Local development

### Python

A single virtual environment can run both Python test suites:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r services\housing-price-ml\requirements-dev.txt
python -m pip install -r services\estimator-api\requirements-dev.txt
```

Task 1 tests:

```powershell
Set-Location services\housing-price-ml
python -m pytest -q
```

App 1 tests:

```powershell
Set-Location ..\estimator-api
python -m pytest -q
```

### Next.js

```powershell
Set-Location apps\portal
npm install
npm run dev
```

Set `ESTIMATOR_API_URL` if the Python API is not at `http://127.0.0.1:8001`:

```powershell
$env:ESTIMATOR_API_URL = "http://localhost:8001"
npm run dev
```

Production build check:

```powershell
npm run build
```

## Tests and acceptance

| Check | Command | Expected |
|---|---|---|
| Task 1 tests | `python -m pytest -q` in `services/housing-price-ml` | 38 passed, 1 skipped |
| Task 1 DB integration | `pytest -m integration` with `TEST_DATABASE_URL` | 1 passed |
| App 1 tests | `python -m pytest -q` in `services/estimator-api` | 11 passed |
| Portal typecheck/build | `npm run build` in `apps/portal` | build succeeds |
| Portal E2E | `npm run test:e2e` in `apps/portal` | 3 passed |
| Full stack | `docker compose up --build -d` | postgres, ML, estimator API, portal healthy |
| Create estimate | portal form or `POST /api/v1/estimates` | 201 and visible in history |
| Compare | select two history rows | exactly two columns and price delta |

Verified in this workspace on 2026-12-09:

- `docker compose ps`: PostgreSQL, Task 1 ML, estimator API, and portal all `healthy`.
- `POST /api/v1/estimates` returned `201`; the record was present in `housing_estimator_db.estimator.estimates`.
- `POST /api/v1/estimates/compare` with two IDs returned `200`; a one-ID request returned `422`.
- Playwright: 3 passed (create → history → compare, client validation, App 2 placeholder).
- Task 1: 38 passed, 1 skipped; Task 1 DB integration: 1 passed.
- App 1: 11 passed; portal production build succeeded.

Acceptance criteria for Task 2 App 1:

- [x] App Router portal with shared layout and navigation.
- [x] App 1 form with all seven fields and client-side + server-side validation.
- [x] Prediction result with table, warnings, and chart.
- [x] Global estimate history with pagination.
- [x] Two-property comparison, limited to exactly two records.
- [x] App 2 placeholder route in the same portal.
- [x] Loading skeletons and error boundaries.
- [x] PostgreSQL history persisted in `housing_estimator_db`.
- [x] Python backend calls the Task 1 ML service; browser never calls it directly.
- [x] Root Docker Compose onboarding.
- [ ] App 2 Java backend and market dashboard (future scope).

## Documentation

- [Task 2 design](docs/task2-design.md)
- [Task 1 historical design](docs/task1-design.md)
- [Task 1 service README](services/housing-price-ml/README.md)
- [App 1 backend README](services/estimator-api/README.md)
- [Portal README](apps/portal/README.md)

## Known limitations

- The ML dataset is small and synthetic; hold-out metrics are noisy, and coefficients are not causal.
- App 1 history is global and unauthenticated; it is a demo only.
- App 2 is a placeholder; its Java backend, market aggregates, exports, and caching are not implemented.
- There is no Redis; App 1 model-info is fetched from the ML service per request.
- The Playwright suite covers the happy path, client validation, and the App 2 placeholder; it is a smoke suite, not exhaustive cross-browser coverage.
