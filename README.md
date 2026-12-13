# Housing Price Demo

A three-part demo for the Housing Price ML exercise:

1. **Task 1 — housing-price-ML:** a containerised FastAPI + Scikit-learn regression inference service.
2. **Task 2 App 1 — Property Value Estimator:** a Python FastAPI backend, a global PostgreSQL estimate history, and a Next.js App Router UI.
3. **Task 2 App 2 — Market Analysis:** a Java 21 / Spring Boot 3.4.4 backend with a read-only analytics view, Caffeine caching, and a Next.js `/market` dashboard.

The repository is organised as one portal plus independent backend services:

```text
apps/portal                 # Next.js 16 App Router
services/housing-price-ml   # Task 1 model service
services/estimator-api      # Task 2 App 1 Python backend
services/market-api         # Task 2 App 2 Java Spring Boot backend
```

## Architecture

```mermaid
flowchart LR
    B["Browser"] --> P["apps/portal\nNext.js RSC + Server Actions"]
    P --> A["services/estimator-api\nFastAPI :8001"]
    A --> M["services/housing-price-ml\nFastAPI :8000"]
    A --> D[("housing_estimator_db\nestimator.estimates")]
    P --> J["services/market-api\nSpring Boot :8080"]
    J -. read-only .-> T[("housing_price_db\ntraining.housing_training_data")]
```

- The browser talks only to Next.js. Next.js server code calls the Python estimator API, which calls the ML service.
- History is written only by `estimator-api`.
- Task 1 inference does not query PostgreSQL.
- App 2 reads the training database through `market_reader` and `analytics.v_market_properties`; it does not write App 1 history or Task 1 training data.

## Repository layout

```text
housing-price-demo/
├── apps/
│   └── portal/                     # Next.js portal (App 1 + App 2 dashboard)
├── services/
│   ├── housing-price-ml/           # Task 1 service, tests, data, artifacts
│   ├── estimator-api/              # App 1 FastAPI backend + migrations + tests
│   └── market-api/                 # App 2 Java Spring Boot backend + view migration
├── infra/
│   └── postgres/init/              # creates housing_estimator_db on a fresh volume
├── docs/
│   ├── task1-design.md
│   ├── task2-Next.js-App1-design.md
│   ├── task2-app2-design.md
│   ├── model-card.md
│   ├── retrain.md
│   └── testing-strategy.md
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
| Java / Maven | Java 21; Maven 3.9+ (Compose uses Maven 3.9 image) |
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
| App 2 market Swagger | <http://localhost:8080/swagger-ui.html> |
| Task 1 ML Swagger | <http://localhost:8000/docs> |
| PostgreSQL | `localhost:5432` |

Two one-shot services prepare data before the APIs start:

- `ml-bootstrap` applies the Task 1 migration and imports the 50 labelled rows.
- `estimator-migrate` applies the App 1 schema.

Both exit with code 0, so `Exited (0)` rows in `docker compose ps -a` are expected. Task 1's model artifact is baked into its image, so ML inference works without a database; the market API's Flyway migration then creates `analytics.v_market_properties` over the seeded table.

### Environment files

- Root `.env` is read by Docker Compose.
- `services/housing-price-ml/.env` and `services/estimator-api/.env` are read automatically by their Python services, independent of the current working directory.
- `.env.example` files are committed templates. `.env` files are local, ignored by Git, and may contain credentials.
- For standalone Python commands, copy the service `.env.example` once if the service `.env` does not exist:

  ```powershell
  Copy-Item services\housing-price-ml\.env.example services\housing-price-ml\.env
  Copy-Item services\estimator-api\.env.example services\estimator-api\.env
  ```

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
| `housing_price_db` | Task 1 | `training.housing_training_data`, 50 labelled rows; `analytics.v_market_properties` is App 2's read-only view. |
| `housing_estimator_db` | App 1 | `estimator.estimates`, global demo history. |

Schema names are explicit and consistent:

```text
housing_price_db
├── training
│   ├── housing_training_data
│   └── alembic_version
└── analytics
    ├── flyway_schema_history
    └── v_market_properties

housing_estimator_db
└── estimator
    ├── estimates
    └── alembic_version
```

The init script `infra/postgres/init/01-create-databases.sql` creates `housing_estimator_db` on a fresh volume.

The demo data is re-seeded by `ml-bootstrap`.

Inspect:

```powershell
docker compose exec postgres psql -U housing -d housing_price_db -c "\d+ training.housing_training_data"
docker compose exec postgres psql -U housing -d housing_price_db -c "SELECT COUNT(*) FROM training.housing_training_data;"
docker compose exec postgres psql -U housing -d housing_estimator_db -c "\d+ estimator.estimates"
docker compose exec postgres psql -U housing -d housing_estimator_db -c "SELECT COUNT(*) FROM estimator.estimates;"
docker compose exec postgres psql -U housing -d housing_price_db -c "\d+ analytics.v_market_properties"
```

App 2 runs Flyway as the `housing` migration owner on startup and exposes the view to the read-only `market_reader` role. Runtime queries use `market_reader` (demo password `market_reader`); no App 2 write access is granted. Change this credential before any non-demo deployment.

Apply migrations manually (already done by Compose for App 1). Each service reads its own local `.env`; copy `.env.example` once if it does not exist:

```powershell
Set-Location services\housing-price-ml
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
alembic upgrade head

Set-Location ..\estimator-api
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
alembic upgrade head
```

Do not commit `.env`; it contains environment-specific database credentials.

### Task 1 training data

The Task 1 image already contains a trained artifact. To reproduce it:

```powershell
Set-Location services\housing-price-ml
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

`ml.train` is the build-time artifact command. For a reviewable candidate version, use `ml.retrain` below.

`python -m ml.train` splits the 50 labelled rows 80/20: 40 rows fit the model, 10 rows are the untouched hold-out, and the **40-row model** is saved as the serving artifact. The unlabelled `Test Data For Prediction.csv` is used for prediction smoke tests only.

### Bedroom and bathroom precision

Both `bedrooms` and `bathrooms` are stored and accepted as `NUMERIC(4,1)` / decimal values across Task 1, App 1 and App 2.

The supplied CSV contains many bathrooms ending in `.5` (for example `2.5`), which strongly suggests a real business meaning: a half-bath or a shared bathroom. Bedrooms are integers in this CSV, but the API and database also accept fractional values for future data.

The importer **accepts fractional bedrooms but emits a warning** such as:

```text
WARNING: line 2: bedrooms=2.5 is not an integer; accepted, but review whether fractional bedrooms have business meaning
```

In a real production project we would ask the data owner whether fractional bedrooms are legitimate (for example a studio plus a den) before treating them as normal. We would not silently coerce them to integers, because that would change the meaning of the input.

### Retrain and promote

Training is a batch job, separate from inference:

```powershell
Set-Location services\housing-price-ml
# Uses services/housing-price-ml/.env automatically.
python -m ml.retrain
```

`retrain` creates `artifacts/versions/<version>/` and **does not change the serving model**. Review the printed metrics, then choose a version:

```powershell
python -m ml.promote
python -m ml.promote 20261211T001530Z-8f3a2c1b
```

`promote` copies the selected model and metadata to `artifacts/model.joblib` and `artifacts/model_metadata.json`; it does not restart the service. Rebuild and redeploy manually:

```powershell
docker compose build housing-price-ml
docker compose up -d housing-price-ml
```

Rollback with `python -m ml.promote --rollback`. See [retrain and promote](docs/retrain.md) and [model card](docs/model-card.md).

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

## App 2 API

Base path: `/api/v1/market`. Swagger is at <http://localhost:8080/swagger-ui.html>.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/market/filters` | Observed filter ranges and options. |
| `GET` | `/api/v1/market/overview` | KPI aggregates for current filters. |
| `GET` | `/api/v1/market/statistics?group_by=...` | Chart aggregates by price band, bedrooms, school band, etc. |
| `GET` | `/api/v1/market/properties` | Paged, sorted, filtered property table. |
| `GET` | `/api/v1/market/model-info` | Task 1 model metadata proxy. |
| `POST` | `/api/v1/market/what-if` | Single baseline + single scenario prediction. |
| `GET` | `/api/v1/market/export.csv` | Current filtered/sorted CSV. |
| `GET` | `/api/v1/market/export.pdf` | Current filtered/sorted PDF. |
| `GET` | `/api/v1/market/cache-stats` | Caffeine hit/miss statistics. |

Examples:

```powershell
curl.exe "http://localhost:8080/api/v1/market/statistics?group_by=bedrooms&price_max=300000"
curl.exe "http://localhost:8080/api/v1/market/export.csv?price_max=300000&sort=price&direction=desc" -o market.csv
```

What-if calls Task 1, fetches the baseline row, and returns the delta. It is not persisted.

Swagger exposes the filter fields individually (`price_min`, `price_max`, `bedrooms`, …), not as an opaque `params` object. `group_by` defaults to `bedrooms`, and the what-if request includes a working example (`baseline_id: 1`).

Caffeine entries use `base TTL + random(0–10%)` rather than a fixed expiry, so a batch of keys created together does not expire in one synchronized burst. `Cache.get(key, loader)` remains the per-key single-flight guard; see [cache design](docs/task2-app2-design.md#6-caffeine-cache-design).

## Portal / App 1 + App 2 walkthrough

1. Open <http://localhost:3000/estimator>.
2. Fill the seven fields, or select **Fill example**, and submit.
3. Inspect the predicted value, warnings, input table, and model-term contribution chart.
4. Open **History**; the estimate is stored in the global demo history.
5. Select exactly two history rows and choose **Compare selected**.
6. The comparison page shows both property inputs, predictions, price delta, warnings, and a bar chart.
7. Open <http://localhost:3000/market>: filter the 50 properties, inspect KPI cards and three charts, sort/page the table, select a baseline, run a what-if, and export CSV/PDF.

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

Set `ESTIMATOR_API_URL` / `MARKET_API_URL` if the backends are not on their local ports:

```powershell
$env:ESTIMATOR_API_URL = "http://localhost:8001"
$env:MARKET_API_URL = "http://localhost:8080"
npm run dev
```

Production build check:

```powershell
npm run build
```

### Java / App 2

Requires Java 21 and Maven 3.9+:

```powershell
Set-Location services\market-api
mvn test
mvn spring-boot:run
```

The market API runs Flyway on startup as the `housing` migration owner, creates `analytics.v_market_properties`, and serves requests using `market_reader`.

## Tests and acceptance

| Check | Command | Expected |
|---|---|---|
| Task 1 tests | `python -m pytest -q` in `services/housing-price-ml` | 46 passed, 1 skipped |
| Task 1 DB integration | `pytest -m integration` with `TEST_DATABASE_URL` | 1 passed |
| App 1 tests | `python -m pytest -q` in `services/estimator-api` | 13 passed |
| App 2 tests | `mvn test` in `services/market-api` | 13 passed |
| Portal typecheck/build | `npm run build` in `apps/portal` | build succeeds |
| Portal E2E | `npm run test:e2e` in `apps/portal` | 4 passed |
| Full stack | `docker compose up --build -d` | postgres, ML, estimator API, market API, portal healthy |
| Create estimate | portal form or `POST /api/v1/estimates` | 201 and visible in history |
| Compare | select two history rows | exactly two columns and price delta |
| Market filter | apply `price_max=300000` | count changes from 50 to 35 |
| Swagger defaults | `GET /statistics` without `group_by` | 200 using `bedrooms`; filter fields are separate parameters |
| What-if | select a baseline and run, or use Swagger example | predicted price + delta |
| Exports | CSV/PDF links | downloadable files with current filters |

Verified in this workspace:

- Local services: Task 1, App 1, market API and portal were started against the greenfield database; portal `/market` returned `200`.
- `POST /api/v1/estimates` returned `201` and persisted a decimal-bedroom estimate (`bedrooms=2.5`).
- `POST /api/v1/estimates/compare` with two IDs returned `200`; a one-ID request returned `422`.
- `POST /api/v1/market/what-if` returned `200` with baseline, prediction, delta, and model version.
- `GET /api/v1/market/statistics?group_by=bedrooms` returned the 2/3/4-bedroom buckets.
- Greenfield reset: `public` contains no business/version objects; `training.housing_training_data` has 50 rows; `training.alembic_version` is `0001`; `analytics.flyway_schema_history` is at `V1`; `estimator.alembic_version` is `0001`.
- Greenfield database reset: `training.housing_training_data` and `analytics.v_market_properties` both contained 50 rows after migration and seed.
- Swagger/OpenAPI: `/overview`, `/statistics`, `/properties` and both exports expose individual filter parameters; `/statistics` without `group_by` returned `200` using the documented `bedrooms` default; all documented no-argument GETs returned `200`.
- What-if Swagger example (`baseline_id: 1`) returned `200`, `$270,383.69`, delta `+$85,383.69`.
- Playwright: 4 passed (App 1 create → history → compare; App 1 validation; portal navigation to market; App 2 filters/what-if/CSV/PDF).
- `market_reader` could select the analytics view but an `INSERT` into `training.housing_training_data` was denied.
- Cache jitter test: 100 sampled TTLs stayed in `[base, base + 10%]`; `expireAfterRead` left the deadline unchanged.
- Decimal contract: Task 1 accepted `bedrooms=2.5` (`200`); App 1 persisted it (`201`); App 2 returned a decimal filter option and a matching property row.
- Retrain dry-run against PostgreSQL: 50 rows, 40/10 split, `R²=0.981124`; diagnostics reported max VIF `212.167` and coefficient-sign warnings for square footage, bedrooms, and distance.
- Task 1: 46 passed, 1 skipped; Task 1 DB integration: 1 passed.
- App 1: 13 passed; App 2: 13 passed; portal production build succeeded.

Acceptance criteria:

- [x] App Router portal with shared layout and navigation.
- [x] App 1 form with all seven fields and client-side + server-side validation.
- [x] App 1 prediction result with table, warnings, and chart.
- [x] Global estimate history with pagination.
- [x] Two-property comparison, limited to exactly two records.
- [x] Loading skeletons and error boundaries.
- [x] App 1 PostgreSQL history persisted in `housing_estimator_db`.
- [x] App 1 Python backend calls Task 1; browser never calls it directly.
- [x] App 2 Java Spring Boot backend with read-only database view.
- [x] App 2 filters, KPI cards, three charts, sortable/paginated table.
- [x] App 2 single-baseline what-if with prediction delta.
- [x] App 2 CSV and PDF export.
- [x] App 2 Caffeine caches with dataset-version-aware keys, per-entry TTL jitter, and cache stats.
- [x] Swagger/OpenAPI documents flattened filter parameters, working defaults, and request examples.
- [x] Explicit schemas: Task 1 `training`, App 1 `estimator`, App 2 `analytics`.
- [x] Root Docker Compose onboarding.

## Documentation

- [Task 1 design](docs/task1-design.md)
- [Task 2 App 1 design](docs/task2-Next.js-App1-design.md)
- [Task 2 App 2 design](docs/task2-app2-design.md)
- [Model card](docs/model-card.md)
- [Retrain and promote](docs/retrain.md)
- [Testing strategy](docs/testing-strategy.md)
- [Task 1 service README](services/housing-price-ml/README.md)
- [App 1 backend README](services/estimator-api/README.md)
- [App 2 backend README](services/market-api/README.md)
- [Portal README](apps/portal/README.md)

## Known limitations

- The ML dataset is small and synthetic; hold-out metrics are noisy, and coefficients are not causal. See [model card](docs/model-card.md).
- The CSV has meaningful fractional bathrooms; fractional bedrooms are accepted but the importer warns because their business meaning is unconfirmed.
- `retrain` only creates a candidate; `promote` updates serving artifact files, and the Task 1 image must be rebuilt/redeployed by the operator.
- App 1 history is global and unauthenticated; it is a demo only.
- App 2 uses Caffeine only; Redis is intentionally a future extension for multi-instance deployments.
- TTL jitter reduces synchronized expiry inside one process; multiple instances would still need a shared cache or coordinated refresh.
- App 2 has no saved filters or asynchronous export jobs; both are out of scope for the 50-row demo.
- App 1 comparison still needs two real estimate IDs; Swagger cannot generate those dynamically, so the UI/history is the intended entry point.
- The Playwright suite covers the happy paths, client validation, filtering, what-if, and exports; it is a smoke suite, not exhaustive cross-browser coverage.
