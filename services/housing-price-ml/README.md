# housing-price-ML (Task 1)

FastAPI + Scikit-learn regression service for house-price prediction. It is the shared model inference component used by the Task 2 Next.js portal and App 1 estimator backend.

## Endpoints

- `POST /api/v1/predict` — one house or a batch, using a `houses` array.
- `GET /api/v1/model-info` — model identity, original-unit coefficients, intercept, and held-out metrics.
- `GET /health` — inference readiness.
- `GET /docs`, `GET /redoc`, `GET /openapi.json` — generated API documentation.

PostgreSQL stores labelled training rows. Ingestion/training are offline commands; inference loads a committed artifact and **does not query PostgreSQL per request**.

## Where this service lives

```text
services/housing-price-ml/
├── app/                  # FastAPI application
├── ml/                   # ingestion, training, evaluation
├── db/migrations/        # Alembic migration for housing_training_data
├── artifacts/            # committed model.joblib + metadata
├── data/                 # supplied training and prediction CSVs
├── tests/
├── Dockerfile
├── alembic.ini
└── requirements*.txt
```

The repository root owns the integrated Compose stack and the Task 2 portal; see the root `README.md`.

## Run the integrated stack

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

This starts PostgreSQL, this ML service, the App 1 estimator API, and the Next.js portal. The ML service is available at <http://localhost:8000/docs>.

To start only this service from the integrated stack:

```powershell
docker compose up --build -d housing-price-ml
```

## Local Python workflow

From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Start PostgreSQL from the repository root:

```powershell
docker compose up -d postgres
```

Apply the schema, import the 50 labelled rows, and train the model:

```powershell
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

`python -m ml.train` uses an 80/20 split: 40 rows fit the model, 10 rows provide the hold-out metrics, and the **same 40-row model** is saved as the serving artifact. The 10 hold-out rows are never used for fitting. The unlabelled `data/Test Data For Prediction.csv` file is only for prediction smoke tests.

`bedrooms` and `bathrooms` both allow one decimal place. The supplied CSV has meaningful half-bath values (for example `2.5`); bedrooms are integers in this dataset but the API accepts decimals for future data. Ingestion emits a warning for a fractional bedroom instead of silently coercing it. In production, ask the data owner whether fractional bedrooms have business meaning before changing the contract.

Create a candidate from the current database snapshot (the service `.env` is loaded automatically):

```powershell
python -m ml.retrain
```

Review the printed candidate, then promote it explicitly:

```powershell
python -m ml.promote
python -m ml.promote <version>
```

`promote` only updates `artifacts/model.joblib` and `artifacts/model_metadata.json`; rebuild/redeploy the image to use it. See [`docs/retrain.md`](../../docs/retrain.md) and [`docs/model-card.md`](../../docs/model-card.md).

Run the API:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open <http://127.0.0.1:8000/docs>.

## Database onboarding

The integrated Compose PostgreSQL container creates two databases:

| Database | Owner | Purpose |
|---|---|---|
| `housing_price_db` | Task 1 | Training data (`training.housing_training_data`); Alembic history in `training.alembic_version`. |
| `housing_estimator_db` | App 1 | Estimate history (`estimator.estimates`); Alembic history in `estimator.alembic_version`. |

Inspect the training table:

```powershell
docker compose exec postgres psql -U housing -d housing_price_db -c "\d+ training.housing_training_data"
docker compose exec postgres psql -U housing -d housing_price_db -c "SELECT COUNT(*), MIN(price), MAX(price) FROM training.housing_training_data;"
```

Reset the integrated database (destructive):

```powershell
docker compose down -v
docker compose up -d postgres
alembic upgrade head
python -m ml.ingest_training_data
python -m ml.train
```

## Model card

- Data: 50 labelled rows, seven features, `price` target.
- Split: 40 train / 10 hold-out, `random_state=42`.
- Algorithm: `LinearRegression`.
- Hold-out metrics: MAE **7,916.20**, RMSE **10,277.05**, R² **0.981124**.
- Coefficients: returned by `GET /api/v1/model-info`; the current values are in `artifacts/model_metadata.json`.
- Caveat: the dataset is small and synthetic; hold-out metrics are noisy and not market accuracy. The seven features are highly correlated, so individual coefficients should not be interpreted causally.

Historical design notes are in [`docs/task1-design.md`](../../docs/task1-design.md).

## Tests

```powershell
python -m pytest -q
```

Expected: 46 passed, 1 skipped (the opt-in PostgreSQL integration test).

Optional database integration test:

```powershell
docker compose exec postgres createdb -U housing housing_price_test
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_test"
alembic upgrade head
$env:TEST_DATABASE_URL = $env:DATABASE_URL
python -m pytest -m integration -q
Remove-Item Env:DATABASE_URL, Env:TEST_DATABASE_URL
```

## Docker image

Build from this directory:

```powershell
docker build -t housing-price-ml:1.0.0 .
docker run --rm -p 8000:8000 housing-price-ml:1.0.0
```

The image runs as a non-root `app` user and contains the committed artifact at `/app/artifacts/`.

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `APP_NAME` | `housing-price-ML` | FastAPI title. |
| `APP_VERSION` | `1.0.0` | API version. |
| `MODEL_ARTIFACT_PATH` | `artifacts/model.joblib` | Inference. |
| `MODEL_METADATA_PATH` | `artifacts/model_metadata.json` | Inference. |
| `MAX_BATCH_SIZE` | `100` | Prediction request limit. |
| `LOG_LEVEL` | `INFO` | Logging. |
| `DATABASE_URL` | local `housing_price_db` | Ingestion, training, Alembic. |
| `TEST_DATABASE_URL` | unset | Opt-in pytest integration test. |

Do not commit `.env` or real credentials.
