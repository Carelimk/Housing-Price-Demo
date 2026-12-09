# housing-price-ML

A containerised **FastAPI + Scikit-learn** regression service that predicts house prices from seven property features. It is the shared prediction component for the two applications planned in Task 2.

The service exposes:

- `POST /api/v1/predict` — one house or a batch, using a `houses` array.
- `GET /api/v1/model-info` — model identity, original-unit coefficients, intercept, held-out metrics, and cross-validation results.
- `GET /health` — inference readiness (the model artifact is loaded and usable).
- `GET /docs` — generated Swagger UI; `GET /openapi.json` — OpenAPI schema.

PostgreSQL stores the labelled training rows. Ingestion and training are offline commands; the inference process loads a model artifact and **does not query PostgreSQL per request**.

Task 2 (the Next.js portal and its Python/Java backends) is intentionally out of scope for this repository; it consumes this service over HTTP.

---

## 1. Architecture

```mermaid
flowchart LR
    CSV["data/House Price Dataset.csv"] --> ING["ml.ingest_training_data"]
    ING --> DB[("PostgreSQL\nhousing_training_data")]
    DB --> TRAIN["ml.train"]
    TRAIN --> ART["artifacts/model.joblib\nartifacts/model_metadata.json"]
    ART --> API["FastAPI inference service"]
    API --> P1["Task 2 Python backend"]
    API --> P2["Task 2 Java backend"]
    SW["Swagger UI /docs"] --> API
```

- **Training and serving are separate.** The API never trains during startup or a request.
- **Inference has no database dependency.** The model artifact is self-contained; PostgreSQL is only required for ingestion/training.
- **The artifact is validated at startup.** Metadata, feature order, and a SHA-256 checksum must match before the model is considered ready.
- **Requests are validated by Pydantic.** Unknown fields are ignored; the seven required features are enforced; non-finite values and oversized batches are rejected.

---

## 2. Repository layout

```text
housing-price-ML/
├── app/
│   ├── main.py                       # app factory + lifespan model loading
│   ├── api/routes.py                 # /health, /api/v1/predict, /api/v1/model-info
│   ├── core/
│   │   ├── config.py                 # environment settings
│   │   ├── constants.py              # feature order / service constants
│   │   └── model_loader.py           # artifact validation and inference
│   ├── dependencies/model.py
│   ├── schemas/                      # Pydantic request/response contracts
│   └── services/prediction_service.py
├── ml/
│   ├── ingest_training_data.py       # CSV validation + idempotent PostgreSQL upsert
│   ├── data_access.py                # table definition + database helpers
│   ├── evaluate.py                   # candidates, CV, metrics, coefficient conversion
│   └── train.py                      # split, CV, hold-out evaluation, artifacts
├── db/migrations/                    # Alembic migration and environment
├── artifacts/                        # committed trained artifact + metadata
├── data/                             # supplied training/prediction CSVs
├── tests/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt / requirements-dev.txt
├── alembic.ini
├── .env.example
└── README.md
```

---

## 3. Prerequisites

| Tool | Version used | Notes |
|---|---|---|
| Python | 3.13.3 locally; image uses 3.12 | Task requires Python 3.12+. |
| Docker Engine / Docker Desktop | 28.0.4 + Compose v2.34 | Needed for PostgreSQL and the image checks. |
| PostgreSQL | 16 (container) | Only for ingestion/training. |
| Git | 2.49 | Repository is already initialised. |

The Python commands below are PowerShell (the development environment is Windows). Bash equivalents differ only in path separators and `source .venv/bin/activate`.

---

## 4. Quick start: API only (no database required)

The committed `artifacts/` already contain a trained model, so Docker can serve predictions immediately.

```powershell
docker compose up --build -d api
docker compose ps
curl.exe http://localhost:8000/health
```

Open <http://localhost:8000/docs>. Stop the service with:

```powershell
docker compose down
```

A direct image build/run is also supported:

```powershell
docker build -t housing-price-ml:1.0.0 .
docker run --rm --name housing-price-ml -p 8000:8000 housing-price-ml:1.0.0
```

The inference container does not receive `DATABASE_URL` and does not need PostgreSQL running.

---

## 5. Full local setup with PostgreSQL (recommended for Task 1 acceptance)

This path proves the complete data → database → model → API flow.

### 5.1 Create the Python environment

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

> If PowerShell blocks activation, use `Set-ExecutionPolicy -Scope Process Bypass` for the session, or call `.\.venv\Scripts\python.exe` directly.

### 5.2 Configure environment variables

```powershell
Copy-Item .env.example .env
```

Defaults in `.env.example` match the Compose database:

```dotenv
DATABASE_URL=postgresql+psycopg://housing:housing@localhost:5432/housing_price_db
POSTGRES_DB=housing_price_db
POSTGRES_USER=housing
POSTGRES_PASSWORD=housing
```

`.env` is ignored by Git. Do not commit real credentials.

### 5.3 Start PostgreSQL

```powershell
docker compose up -d db
docker compose ps
```

Wait until the `db` service reports `healthy` (the healthcheck uses `pg_isready`).

### 5.4 Apply the schema with Alembic

```powershell
alembic upgrade head
alembic current
```

Expected: `0001 (head)`.

### 5.5 Import the labelled training CSV

```powershell
python -m ml.ingest_training_data
```

Expected output:

```text
Validated 50 rows from D:\...\data\House Price Dataset.csv
Import complete: 50 inserted, 0 updated, 50 total.
```

Re-running the command is safe and idempotent:

```text
Validated 50 rows from D:\...\data\House Price Dataset.csv
Import complete: 0 inserted, 50 updated, 50 total.
```

Validation is all-or-nothing. A malformed row reports its CSV line and no rows are written.

### 5.6 Train and evaluate

```powershell
python -m ml.train
```

This command reads from PostgreSQL, prints the candidate comparison and hold-out metrics, and atomically writes `artifacts/model.joblib` and `artifacts/model_metadata.json`.

A development fallback that bypasses PostgreSQL is available for offline/CI work:

```powershell
python -m ml.train --csv "data/House Price Dataset.csv"
```

The canonical path is the database path; the fallback uses the same validation and training code but records `data_source: "csv"` in metadata.

### 5.7 Run the API

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Health: <http://127.0.0.1:8000/health>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

### 5.8 Optional: run the migration/ingestion/training commands in containers

```powershell
docker compose --profile tools run --rm migrate
docker compose --profile tools run --rm tools python -m ml.ingest_training_data
docker compose --profile tools run --rm tools python -m ml.train
```

The `tools` service bind-mounts `./artifacts` so the retrained artifact lands on the host. The `api` image does not need to be rebuilt for this local check; rebuild it when you want to ship the new artifact.

---

## 6. Database onboarding reference

### 6.1 Database and table

| Item | Value |
|---|---|
| Database | `housing_price_db` |
| Table | `housing_training_data` |
| Local host/port | `localhost:5432` |
| Compose user/password | `housing` / `housing` (change for anything non-demo) |
| Migration tool | Alembic, revision `0001` |

Schema:

| Column | Type | Rule |
|---|---|---|
| `id` | `INTEGER` | Primary key, from the CSV. |
| `square_footage` | `INTEGER` | `> 0`. |
| `bedrooms` | `SMALLINT` | `>= 0`. |
| `bathrooms` | `NUMERIC(4,1)` | `>= 0`; supports `2.5`. |
| `year_built` | `SMALLINT` | `1800..2100`. |
| `lot_size` | `NUMERIC(12,2)` | `> 0`. |
| `distance_to_city_center` | `NUMERIC(10,2)` | `>= 0`. |
| `school_rating` | `NUMERIC(5,2)` | `0..10` (observed 0-10 scale). |
| `price` | `NUMERIC(14,2)` | `> 0`; target only. |
| `ingested_at` | `TIMESTAMPTZ` | Defaults to insertion time. |

### 6.2 Inspect the database

```powershell
docker compose exec db psql -U housing -d housing_price_db -c "\d+ housing_training_data"
docker compose exec db psql -U housing -d housing_price_db -c "SELECT COUNT(*), MIN(price), MAX(price) FROM housing_training_data;"
```

Expected row count: `50`.

### 6.3 Reset the database (destructive)

```powershell
docker compose down -v
docker compose up -d db
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

`docker compose down -v` deletes the `housing_pgdata` volume.

### 6.4 Using an existing/local PostgreSQL

```sql
CREATE ROLE housing LOGIN PASSWORD 'housing';
CREATE DATABASE housing_price_db OWNER housing;
```

Then set `DATABASE_URL` to a URL that uses the installed Psycopg 3 driver, for example:

```text
postgresql+psycopg://housing:housing@localhost:5432/housing_price_db
```

URL-encode special characters in the password (`@` → `%40`, `:` → `%3A`, and so on). Apply the schema and import:

```powershell
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

### 6.5 Migration commands

```powershell
alembic current           # show the applied revision
alembic history           # show available revisions
alembic upgrade head      # apply all migrations
alembic downgrade -1      # roll back one revision (drops the table at 0001)
```

---

## 7. API reference and demo requests

### 7.1 Health

```powershell
curl.exe http://localhost:8000/health
```

```json
{
  "service_name": "housing-price-ML",
  "status": "healthy",
  "model_loaded": true,
  "model_version": "1.0.0"
}
```

If the artifact is missing, stale, or has a checksum mismatch, the service returns `503` with `status: "unhealthy"` and `model_loaded: false`.

### 7.2 Single prediction

```powershell
curl.exe -X POST http://localhost:8000/api/v1/predict `
  -H "Content-Type: application/json" `
  -d '{"houses":[{"square_footage":1550,"bedrooms":3,"bathrooms":2,"year_built":1997,"lot_size":6800,"distance_to_city_center":4.1,"school_rating":7.6}]}'
```

Response shape:

```json
{
  "service_name": "housing-price-ML",
  "model_version": "1.0.0",
  "predictions": [
    {
      "house_index": 0,
      "predicted_price": 250879.73,
      "warnings": []
    }
  ]
}
```

`predicted_price` is always produced by the loaded model; the value above is the response from the committed artifact for this exact request. A value outside the observed training range produces a warning, for example:

```json
"warnings": ["school_rating=9.2 is outside the training range [6.5, 9.1]"]
```

### 7.3 Batch prediction

```powershell
curl.exe -X POST http://localhost:8000/api/v1/predict `
  -H "Content-Type: application/json" `
  -d '{"houses":[
    {"square_footage":1550,"bedrooms":3,"bathrooms":2,"year_built":1997,"lot_size":6800,"distance_to_city_center":4.1,"school_rating":7.6},
    {"square_footage":2200,"bedrooms":4,"bathrooms":2.5,"year_built":2008,"lot_size":9600,"distance_to_city_center":7.0,"school_rating":8.8}
  ]}'
```

`house_index` is zero-based and input order is preserved.

### 7.4 Extra fields are ignored

Both of these are valid; `id`, `price`, `notes`, and top-level `request_source` are not passed to the model:

```json
{
  "houses": [
    {
      "id": 101,
      "square_footage": 1550,
      "bedrooms": 3,
      "bathrooms": 2,
      "year_built": 1997,
      "lot_size": 6800,
      "distance_to_city_center": 4.1,
      "school_rating": 7.6,
      "price": 185000,
      "notes": "ignored"
    }
  ],
  "request_source": "swagger-demo"
}
```

### 7.5 Model information

```powershell
curl.exe http://localhost:8000/api/v1/model-info
```

The response includes:

- `model_version`, `algorithm`, `target`, `features`.
- `coefficients` in the original feature units and `intercept`.
- `metrics` (`mae`, `rmse`, `r2`) calculated on the untouched 20% hold-out split.
- `evaluation` (`method`, training/test sample counts, folds, seed).
- `feature_ranges` (observed training range; drives warnings).
- `cross_validation` (per-candidate 5-fold results).

### 7.6 Error contract

| Status | When |
|---|---|
| `422` | Missing/invalid feature, non-finite value, empty `houses`, batch over `MAX_BATCH_SIZE`. |
| `503` | Model artifact is not loaded/valid. |
| `500` | Unexpected inference failure; the response is safe and details are logged server-side. |

### 7.7 Swagger demonstration checklist

- [ ] `/docs` opens and the title is `housing-price-ML`.
- [ ] `POST /api/v1/predict` shows a `houses` array and all seven required features.
- [ ] A single-house request returns `200` with one prediction.
- [ ] A multi-house request returns predictions in input order.
- [ ] A request with `id`, `price`, or `notes` returns `200`; the extra values are ignored.
- [ ] An empty `houses` array returns `422`.
- [ ] `GET /api/v1/model-info` returns coefficients and metrics.
- [ ] `GET /health` reports `model_loaded: true`.
- [ ] The same checks work against the Docker container.

---

## 8. Model card

### 8.1 Data

- Training file: `data/House Price Dataset.csv` — **50 labelled rows**.
- Prediction exercise file: `data/Test Data For Prediction.csv` — **10 unlabelled rows**. It is never ingested as training data.
- Model features (fixed order): `square_footage`, `bedrooms`, `bathrooms`, `year_built`, `lot_size`, `distance_to_city_center`, `school_rating`.
- Target: `price`. `id` is an identifier, never a feature.

Observed training ranges:

| Feature | Min | Max |
|---|---:|---:|
| `square_footage` | 980 | 2400 |
| `bedrooms` | 2 | 4 |
| `bathrooms` | 1.0 | 3.0 |
| `year_built` | 1978 | 2012 |
| `lot_size` | 4400 | 10500 |
| `distance_to_city_center` | 2.1 | 8.2 |
| `school_rating` | 6.5 | 9.1 |
| `price` | 160000 | 410000 |

### 8.2 Procedure

1. Read all labelled rows from PostgreSQL in `id` order.
2. Split 80/20 into train/hold-out with a fixed seed (`random_state=42`).
3. Run 5-fold cross-validation on the **training portion only** to compare `LinearRegression` and `Ridge(alpha=1.0)`.
4. Select by mean cross-validation MAE (Linear Regression wins exact ties).
5. Evaluate the selected configuration once on the untouched hold-out set.
6. Refit the selected configuration on all 50 rows for the serving artifact.
7. Store the fitted pipeline plus metadata and a model checksum.

`StandardScaler` is inside the `Pipeline`, so scaling is fitted per fold and cannot leak test information. Coefficients are converted back to original feature units for `model-info`.

### 8.3 Actual results

| Metric | Hold-out value |
|---|---:|
| MAE | 7,916.20 |
| RMSE | 10,277.05 |
| R² | 0.981124 |

| Split | Rows |
|---|---:|
| Training (hold-out run) | 40 |
| Hold-out test | 10 |
| Final refit (all labelled rows) | 50 |

Selected algorithm: **LinearRegression**.

Cross-validation means on the training split:

| Candidate | CV MAE | CV RMSE | CV R² |
|---|---:|---:|---:|
| LinearRegression | 9,047.20 | 12,821.57 | 0.953638 |
| Ridge (alpha=1.0) | 9,611.32 | 11,117.46 | 0.973985 |

Selection is by mean CV MAE as specified. Ridge has a lower CV RMSE and higher CV R², but its CV MAE is higher, so Linear Regression is the selected candidate.

Coefficients in original units (from the final all-data refit):

| Feature | Coefficient |
|---|---:|
| `square_footage` | -102.9164 |
| `bedrooms` | -8,447.783943 |
| `bathrooms` | 7,436.933883 |
| `year_built` | 112.384045 |
| `lot_size` | 39.298764 |
| `distance_to_city_center` | 16,810.213683 |
| `school_rating` | 21,062.083409 |

Intercept: **-299,786.610533**.

### 8.4 Limitations

- The dataset is very small (50 rows) and appears synthetic. Metrics on a 10-row hold-out split are noisy and are **not** evidence of real-world market accuracy.
- Only linear models are compared. Tree-based models are intentionally out of scope for the initial version because `model-info` must expose coefficients.
- The features are correlated in this small sample (larger houses also tend to have more bedrooms, larger lots, and higher school ratings), so individual coefficient signs should not be interpreted causally.
- The model predicts the dataset's price unit; it does not account for location, condition, renovations, or time-on-market beyond the seven supplied features.
- Inputs outside the observed training ranges are accepted with a warning rather than silently clipped. Predictions there are extrapolations.
- A non-positive prediction is returned as-is with a warning; it is not silently clamped to zero.

---

## 9. Testing

Run the API and training tests (does not need PostgreSQL):

```powershell
python -m pytest -q
```

**Result:** 38 passed, 1 skipped. The skipped test is the opt-in PostgreSQL integration test; `pytest -m integration` separately passed 1 test against `housing_price_test`.

Coverage includes: single/batch ordering, extra-field behaviour, missing/invalid/non-finite input, empty batch, configurable max batch, model-unavailable `503`, health state, OpenAPI title/paths, model-info contract, coefficient reconstruction, CSV ingestion validation, idempotent upsert logic (integration test), training/round-trip consistency, checksum rejection, and Docker-relevant startup behaviour.

Optional PostgreSQL integration test (migrations + ingestion + database-backed training) against a dedicated test database:

```powershell
docker compose exec db createdb -U housing housing_price_test
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_test"
alembic upgrade head
$env:TEST_DATABASE_URL = $env:DATABASE_URL
python -m pytest -m integration -q
Remove-Item Env:DATABASE_URL, Env:TEST_DATABASE_URL
```

The integration test deletes all rows in the **test** database's `housing_training_data` table before importing; never point it at a database whose data you want to keep.

---

## 10. Acceptance criteria

| # | Criterion | Evidence |
|---|---|---|
| 1 | Labelled training CSV can be imported into PostgreSQL by a repeatable command. | `python -m ml.ingest_training_data`; second run reports `0 inserted, 50 updated`. |
| 2 | Training reads the dataset from PostgreSQL and creates versioned artifacts. | `python -m ml.train`; metadata `data_source: postgresql`, `training_samples: 50`, `model_sha256` present. |
| 3 | Inference starts with the artifact loaded and does not train or query PostgreSQL per request. | `GET /health` → `model_loaded: true`; code has no DB dependency in `app/`; stopping `db` does not affect `/health` or `/predict`. |
| 4 | `POST /api/v1/predict` accepts a `houses` array for single and batch. | Swagger or `curl` examples above; response order matches input. |
| 5 | Each house requires seven features; extra fields are ignored and do not affect prediction. | `tests/test_extra_fields.py`; request with `id`/`price`/`notes` returns the same prediction. |
| 6 | `GET /api/v1/model-info` returns coefficients, intercept, version, and genuine hold-out metrics. | Response contains all fields; coefficients reproduce a prediction within rounding tolerance. |
| 7 | `GET /health` accurately reflects readiness. | `200` healthy with artifact; `503` unhealthy with missing/mismatched artifact. |
| 8 | Docker builds and runs the service. | `docker build -t housing-price-ml:1.0.0 .`; container `/health` and `/docs` work. |
| 9 | Swagger UI is accessible and can execute the endpoints. | `/docs` checklist in §7.7. |
| 10 | Automated tests cover API and critical training/data behaviour. | `python -m pytest -q` result in §9. |

---

## 11. Docker and deployment details

- Base image: `python:3.12-slim`.
- Runtime user: non-root `app`.
- Dependencies: pinned in `requirements.txt` (test-only packages are in `requirements-dev.txt`).
- Artifact: baked into the image at `/app/artifacts/`.
- Healthcheck: calls `/health` and fails if the model is not loaded.
- No database credentials are passed to the inference container.
- Model updates: retrain, then rebuild and redeploy the image. The image tag and `model_version` should move together.

```powershell
python -m ml.train
docker build -t housing-price-ml:1.0.1 .
docker run --rm -p 8000:8000 housing-price-ml:1.0.1
```

---

## 12. Configuration

| Variable | Default | Used by |
|---|---|---|
| `APP_NAME` | `housing-price-ML` | FastAPI title and response service name. |
| `APP_VERSION` | `1.0.0` | OpenAPI version. |
| `MODEL_ARTIFACT_PATH` | `<project>/artifacts/model.joblib` | Inference. |
| `MODEL_METADATA_PATH` | `<project>/artifacts/model_metadata.json` | Inference. |
| `MAX_BATCH_SIZE` | `100` | Prediction request limit. |
| `LOG_LEVEL` | `INFO` | Application logging. |
| `DATABASE_URL` | unset | Ingestion, training, Alembic. Not used by inference. |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | `housing_price_db` / `housing` / `housing` | Compose database only. |
| `TEST_DATABASE_URL` | unset | Opt-in pytest integration test. |

`MODEL_ARTIFACT_PATH` and `MODEL_METADATA_PATH` are resolved from the project root by default, so the service works from any current directory.

---

## 13. Troubleshooting

| Symptom | Fix |
|---|---|
| `docker compose` cannot connect | Start Docker Desktop/Engine and wait for the engine to be ready. |
| `port 5432 is already allocated` | Stop the local PostgreSQL, or change the `db` port mapping and `DATABASE_URL` together. |
| `DATABASE_URL is not configured` | Copy `.env.example` to `.env`, or pass `--database-url`. |
| `relation "housing_training_data" does not exist` | Run `alembic upgrade head`. |
| `503 Model is not ready` | The artifact is missing/invalid or its checksum does not match metadata. Run `python -m ml.train`, then restart the API. |
| `alembic` uses the wrong database | Check `DATABASE_URL` in the shell and `.env`; `alembic current` shows the connection target indirectly. |
| `pip` appears to hang while updating its cache | Use `python -m pip install --no-cache-dir -r requirements-dev.txt` (observed in this environment). |
| PowerShell `curl` behaves differently | Use `curl.exe`, not the `curl` alias for `Invoke-WebRequest`. |
| `Activate.ps1` is blocked | `Set-ExecutionPolicy -Scope Process Bypass`, or invoke `.\.venv\Scripts\python.exe` directly. |

---

## 14. Security and operational notes

- `.env` is ignored; only `.env.example` is committed. Never commit real credentials.
- `joblib` artifacts can execute code when loaded. Only load artifacts produced by this repository's trusted training pipeline.
- PostgreSQL access is needed only by offline ingestion/training. The API should not receive database credentials in production.
- The service has no authentication because Task 1 is an internal demo API; add authentication at the gateway or application layer before exposing it publicly.
- The training table should be read-only for consumers; Task 2 market analytics should use a separate read-only role or data-access layer.
- Metrics are reported from a single small hold-out split. For any real deployment, use a larger dataset, repeated CV, and a time-based validation strategy.

---

## 15. Publishing the repository to GitHub

The local repository is initialised on branch `main`. To publish it:

```powershell
git remote add origin https://github.com/<your-account>/housing-price-ml.git
git push -u origin main
```

Use a private repository if the exercise data or any future credentials must not be public. The `.env` file is ignored and is not pushed.

---

## 16. Data provenance

`data/House Price Dataset.csv` and `data/Test Data For Prediction.csv` are the datasets supplied with the Task 1 exercise. They contain no personal data. They are committed because the service and its onboarding/training instructions depend on them; replace them only with data whose licence permits redistribution.
