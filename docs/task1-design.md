# Housing Price ML Service — Design Document

**Service name:** `housing-price-ML`

**Document status:** Initial implementation design (historical)

**Scope:** Task 1 — Housing Price Prediction Model API

**Primary technologies:** Python 3.12+, FastAPI, Scikit-learn, PostgreSQL, Docker

> **Implementation note:** The delivered implementation uses a fixed `LinearRegression` model and a single 80/20 hold-out evaluation. The serving artifact is fit on the 40-row training split only; the 10-row hold-out is never used for fitting. Ridge Regression, 5-fold cross-validation, and the original "refit on all labelled rows" step were removed at the project owner's request after this design was written. The current behavior and acceptance criteria are documented in the root [`README.md`](../../README.md); this file remains the original design record.

---

## 1. Purpose and Scope

The `housing-price-ML` service provides a containerised machine-learning inference API that predicts house prices from seven property features. It also exposes model metadata and a health-check endpoint.

The service is the shared prediction component for the two applications planned in Task 2:

- The Python-backed Property Value Estimator.
- The Java-backed Property Market Analysis application.

Both applications call the same HTTP prediction API. Neither application needs to load the Scikit-learn model or implement the prediction algorithm itself.

### 1.1 Task 1 requirements

| Requirement | Design response |
|---|---|
| Python 3.12+ | Use Python 3.12 or later. |
| FastAPI | Implement the REST API with FastAPI. |
| Scikit-learn | Train and serve a Scikit-learn regression model. |
| Single and batch predictions | Support both through `POST /api/v1/predict` using a `houses` array. |
| Model coefficients and metrics | Expose them through `GET /api/v1/model-info`. |
| Health check | Expose `GET /health`. |
| Docker | Package the API and its trained model artifact in a Docker image. |
| Swagger/OpenAPI | Use FastAPI's generated OpenAPI schema and Swagger UI at `/docs`. |
| GitHub source code | Keep the implementation, configuration, tests, and this design document in the repository. |

### 1.2 Out of scope for Task 1

The following features belong to Task 2 or a later iteration and are not implemented by this service in the first version:

- User accounts, authentication, and authorisation.
- Property-estimate history and user-specific saved records.
- Property comparison screens and market dashboards.
- CSV/PDF exports.
- Market aggregation endpoints.
- Prediction-result persistence.
- Model retraining triggered by an API request.
- Distributed model serving, Kubernetes, or a model registry.

---

## 2. Data Contract

The training dataset described in the task specification contains the following columns:

| Column | Role | Description |
|---|---|---|
| `id` | Identifier | Source row identifier; not a model feature. |
| `square_footage` | Feature | Property floor area. |
| `bedrooms` | Feature | Number of bedrooms. |
| `bathrooms` | Feature | Number of bathrooms. |
| `year_built` | Feature | Year the property was built. |
| `lot_size` | Feature | Land/lot area. |
| `distance_to_city_center` | Feature | Distance to the city centre. |
| `school_rating` | Feature | School rating associated with the property. |
| `price` | Target | Observed house price used for supervised training. |

The prediction API uses exactly these seven model features:

```text
square_footage
bedrooms
bathrooms
year_built
lot_size
distance_to_city_center
school_rating
```

`id` and `price` are not model input features. `price` is the training target only.

The task specification describes two CSV files:

- **House Price Dataset.csv:** approximately 50 labelled records. It is imported into PostgreSQL and used for model training and evaluation.
- **Test Data For Prediction.csv:** approximately 10 unlabelled records. It is used to exercise single/batch predictions and the live API. It must not be added to the supervised training table because it has no target `price` column.

The actual CSV files must be inspected before finalising all database precision, feature ranges, and data-cleaning rules. The field names above are taken from the task specification.

---

## 3. High-Level Architecture

The service separates **offline data preparation and model training** from **online model inference**.

```mermaid
flowchart TB
    CSV[House Price Dataset.csv] --> INGEST[CSV ingestion script]
    INGEST --> DB[(PostgreSQL: training.housing_training_data)]
    DB --> TRAIN[Training and evaluation pipeline]
    TRAIN --> ART[Versioned model artifacts\nmodel.joblib + model_metadata.json]

    subgraph Runtime[Docker: housing-price-ML]
        API[FastAPI application]
        LOADER[Load model artifact at startup]
        PRED[Prediction service]
        INFO[Model information endpoint]
        HEALTH[Health endpoint]
        API --> LOADER
        API --> PRED
        API --> INFO
        API --> HEALTH
    end

    ART --> LOADER
    PY[Task 2 Python Backend] -->|HTTP| API
    JAVA[Task 2 Java Backend] -->|HTTP| API
    TEST[Swagger UI /docs] -->|HTTP| API
```

### 3.1 Component responsibilities

| Component | Responsibility |
|---|---|
| PostgreSQL | Persist the labelled training records. |
| CSV ingestion script | Validate and import the training CSV into PostgreSQL. |
| Training pipeline | Read training records from PostgreSQL, preprocess features, train candidate regressors, evaluate them, and save the selected model. |
| Model artifacts | Store the trained Scikit-learn pipeline and metadata required by the API. |
| FastAPI application | Expose prediction, model-information, and health endpoints. |
| Prediction service | Convert validated requests into a feature matrix and call the loaded model. |
| Docker image | Provide a repeatable runtime containing the API and the model artifact. |
| Swagger UI | Allow developers and interviewers to inspect and invoke the API interactively. |

### 3.2 Database boundary: training versus inference

PostgreSQL is used to store the labelled training dataset. The training pipeline reads from PostgreSQL when a model is trained.

The online inference API loads the trained model artifact into memory at application startup. It does **not** query PostgreSQL for every prediction.

This boundary is intentional:

- Prediction latency does not depend on a database query.
- The inference service can continue serving predictions without a live database connection after the model has been loaded.
- Training and serving have separate responsibilities and failure modes.
- A new model can be trained and packaged without changing the API contract.

The PostgreSQL database is therefore a dependency of the **data-ingestion/training workflow**, not a per-request dependency of the inference endpoints.

---

## 4. PostgreSQL Design

### 4.1 Database and table

Recommended initial database name:

```text
housing_price_db
```

Recommended table (current implementation uses an explicit `training` schema):

```text
training.housing_training_data
```

For the supplied small dataset, the CSV's `id` column can be used as the table's primary key. This also makes CSV imports repeatable: re-importing a row with the same source `id` can update that row rather than creating a duplicate.

Proposed logical schema:

| Column | Suggested PostgreSQL type | Rules / notes |
|---|---|---|
| `id` | `INTEGER` | Primary key; sourced from the CSV. |
| `square_footage` | `INTEGER` | Required; greater than zero. |
| `bedrooms` | `SMALLINT` | Required; zero or greater. |
| `bathrooms` | `NUMERIC(4,1)` | Required; zero or greater; supports fractional bathrooms. |
| `year_built` | `SMALLINT` | Required; validate against the observed and reasonable year range. |
| `lot_size` | `NUMERIC(12,2)` | Required; greater than zero. |
| `distance_to_city_center` | `NUMERIC(10,2)` | Required; zero or greater. |
| `school_rating` | `NUMERIC(5,2)` | Required; allowed range must be confirmed from the source data. |
| `price` | `NUMERIC(14,2)` | Required target; greater than zero. |
| `ingested_at` | `TIMESTAMPTZ` | Defaults to the database insertion time. |

The suggested column types are an initial design, not a claim about the actual CSV precision. Review the source files before applying the final migration. In particular, confirm whether `square_footage` and `lot_size` are always integers and what scale is used for `school_rating`.

Example SQL outline:

```sql
CREATE SCHEMA IF NOT EXISTS training;
CREATE TABLE training.housing_training_data (
    id INTEGER PRIMARY KEY,
    square_footage INTEGER NOT NULL CHECK (square_footage > 0),
    bedrooms SMALLINT NOT NULL CHECK (bedrooms >= 0),
    bathrooms NUMERIC(4, 1) NOT NULL CHECK (bathrooms >= 0),
    year_built SMALLINT NOT NULL CHECK (year_built > 0),
    lot_size NUMERIC(12, 2) NOT NULL CHECK (lot_size > 0),
    distance_to_city_center NUMERIC(10, 2) NOT NULL
        CHECK (distance_to_city_center >= 0),
    school_rating NUMERIC(5, 2) NOT NULL CHECK (school_rating >= 0),
    price NUMERIC(14, 2) NOT NULL CHECK (price > 0),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Do not add a maximum `school_rating` constraint until the CSV confirms the rating scale. Likewise, final year and numeric range constraints must be based on inspected data and the intended domain.

### 4.2 Data ingestion

Provide a repeatable command-line script, for example:

```text
ml/ingest_training_data.py
```

Responsibilities:

1. Read `House Price Dataset.csv`.
2. Verify that all required columns exist.
3. Parse numeric values and reject invalid values with row-level error information.
4. Check for missing values, duplicate IDs, and invalid target values.
5. Insert records into `training.housing_training_data`.
6. Use an upsert keyed by `id` so re-running the import does not duplicate records.
7. Report inserted, updated, and rejected row counts.

The ingestion process should fail clearly when required training fields are missing or invalid. It must not silently invent target prices or silently discard problematic records. Any approved cleaning or imputation must be explicit and documented.

### 4.3 Why PostgreSQL?

| Option | Advantages | Disadvantages | Decision |
|---|---|---|---|
| CSV only | Very simple; no database setup. | No central queryable dataset; less useful for repeatable ingestion and later data consumers. | Not selected because PostgreSQL storage is a stated project decision. |
| SQLite | Minimal setup; convenient for a standalone local tool. | Less suitable as a shared database for separate Python and Java services. | Not selected. |
| PostgreSQL | Mature relational database; supports Python and Java clients; constraints and SQL queries; can be reused by later data-analysis components with controlled access. | Requires database configuration, migrations, credentials, and a running service for ingestion/training. | **Selected.** |
| Redis | Useful for caching and transient data. | Not intended to be the authoritative store for labelled relational training records. | Not selected for training data. |

### 4.4 Database access and future Task 2 integration

Use SQLAlchemy 2.x with Psycopg 3 for Python database access. Use Alembic to manage schema migrations rather than relying on application startup to create or mutate tables.

The ML inference API should not expose database credentials or direct database access to Task 2 clients. Task 2 applications call the ML HTTP API for predictions.

Task 2 also requires market statistics from the housing dataset. That requirement can be implemented later with a separately scoped read-only database role or a dedicated data-access layer. Do not give application services unrestricted write access to the training table. The exact sharing boundary should be finalised when Task 2's database design is produced.

---

## 5. Model Training and Evaluation

### 5.1 Initial model candidates

1. **Linear Regression** — baseline model, simple and easy to explain.


Tree-based models such as Random Forest or Gradient Boosting are not first-choice candidates for the initial implementation because the described dataset contains only about 50 labelled rows and the required `model-info` endpoint specifically calls for coefficients. They can be evaluated later if the data volume and task requirements justify them.

### 5.2 Training workflow

Recommended workflow:

1. Load labelled records from PostgreSQL in a deterministic order.
2. Select the seven feature columns as `X` and `price` as `y`.
3. Validate types, missing values, duplicate records, and basic domain constraints.
4. Split the dataset into a training set and a held-out test set, initially using an 80/20 split and a fixed random seed.
5. Run 5-fold cross-validation on the training portion to compare Linear Regression and Ridge Regression.
6. Select a candidate based primarily on cross-validation MAE, while reviewing RMSE and stability as supporting metrics.
7. Evaluate the selected candidate once on the untouched held-out test set.
8. Refit the selected model configuration using all labelled records for the final serving artifact.
9. Save the final model pipeline and metadata.

The held-out test set must not be used to select hyperparameters or repeatedly tune the model. Store the held-out evaluation metrics in the metadata and identify the evaluation method clearly.

Because the dataset is very small, a single 80/20 split can produce unstable metrics. Report the sample counts and cross-validation results, and avoid presenting a high R² as proof of real-world market accuracy.

### 5.3 Preprocessing

All preprocessing must be fitted only on the training data inside a Scikit-learn `Pipeline` to prevent data leakage.

Recommended initial approach:

- Keep the seven required numeric features in a fixed, documented order.
- Use `StandardScaler` for Ridge Regression.
- A common pipeline may be used for both candidate models so preprocessing stays consistent.
- If coefficients are exposed through `model-info`, convert scaled coefficients and intercepts back to the original feature units before returning them.
- Do not include `id` as a feature.
- Do not include `price` among input features.

Missing-value handling must follow the inspected CSV. For the initial small dataset, prefer rejecting and explicitly resolving missing required training values over silently imputing them. If imputation is later approved, put the imputer inside the training pipeline and persist it as part of the model pipeline. The API request still requires all seven features.

Feature engineering should remain minimal in the first version. Derived variables can be explored later, but must be computed consistently during both training and prediction and must not introduce target leakage.

### 5.4 Evaluation metrics

Expose at least these metrics:

| Metric | Meaning | Interpretation |
|---|---|---|
| MAE | Mean Absolute Error | Average absolute prediction error in the target price unit. |
| RMSE | Root Mean Squared Error | Penalises large prediction errors more strongly than MAE. |
| R² | Coefficient of determination | Indicates how much target variation is explained by the model on the evaluation sample. |

The API must return metrics calculated from held-out evaluation data, not training-set scores labelled as test performance. Include the evaluation method, test sample count, and training sample count in model metadata.

### 5.5 Model artifacts

Save at least:

```text
artifacts/
├── model.joblib
└── model_metadata.json
```

`model.joblib` contains the fitted Scikit-learn pipeline, including preprocessing.

`model_metadata.json` contains descriptive and evaluation information, for example:

```json
{
  "service_name": "housing-price-ML",
  "model_name": "Housing Price Prediction",
  "model_version": "1.0.0",
  "algorithm": "LinearRegression",
  "target": "price",
  "features": [
    "square_footage",
    "bedrooms",
    "bathrooms",
    "year_built",
    "lot_size",
    "distance_to_city_center",
    "school_rating"
  ],
  "training_samples": 50,
  "evaluation_method": "80/20 hold-out test; 5-fold cross-validation on training data",
  "metrics": {
    "mae": null,
    "rmse": null,
    "r2": null
  }
}
```

The sample counts and metric values above are placeholders until training has been run against the actual CSV data. Do not commit invented metrics as real results.

Write artifacts atomically (write to a temporary file and then rename) so an interrupted training run does not leave a partially written production artifact. Use an explicit model version. Only load trusted Joblib artifacts created by this project's own training pipeline; loading an untrusted pickle-based artifact can execute arbitrary code.

---

## 6. REST API Design

Base path for versioned business endpoints:

```text
/api/v1
```

The FastAPI application title shown in OpenAPI should be exactly:

```text
housing-price-ML
```

### 6.1 `POST /api/v1/predict`

Predict house prices for one or more houses.

#### Request schema

The top-level array property is named **`houses`** (not `instances`). Each item contains the seven model features.

```json
{
  "houses": [
    {
      "square_footage": 1550,
      "bedrooms": 3,
      "bathrooms": 2,
      "year_built": 1997,
      "lot_size": 6800,
      "distance_to_city_center": 4.1,
      "school_rating": 7.6
    },
    {
      "square_footage": 2000,
      "bedrooms": 4,
      "bathrooms": 3,
      "year_built": 2010,
      "lot_size": 8000,
      "distance_to_city_center": 3.0,
      "school_rating": 8.5
    }
  ]
}
```

A one-element `houses` array performs a single prediction. An array with multiple elements performs batch prediction. The result order must match the input order.

#### Extra-field handling

The API must **ignore extra fields rather than reject the request**.

Implement this in the Pydantic request models with `extra="ignore"` for both the top-level request model and each house feature model. Only the seven declared feature fields are extracted and passed to the model.

For example, this request is valid; `id`, `price`, and `notes` are ignored:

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
      "price": 185000
    }
  ],
  "request_source": "swagger-demo"
}
```

`extra="ignore"` does not make required model features optional. If a required feature is missing or has an invalid value, request validation must fail.

#### Initial validation rules

All seven features are required and numeric. Initial validation should enforce basic constraints:

| Feature | Initial rule |
|---|---|
| `square_footage` | Integer greater than zero. |
| `bedrooms` | Integer greater than or equal to zero. |
| `bathrooms` | Numeric and greater than or equal to zero. |
| `year_built` | Integer; validate plausible bounds after inspecting the source data. |
| `lot_size` | Numeric greater than zero. |
| `distance_to_city_center` | Numeric greater than or equal to zero. |
| `school_rating` | Numeric; validate its exact scale after inspecting the source data. |

Reject `NaN`, positive/negative infinity, non-numeric strings, missing required features, and an empty `houses` array. Configure a reasonable maximum batch size (initial recommendation: 100 houses per request) to prevent accidental oversized submissions. The maximum should be configurable.

Input values outside the range seen during training are not necessarily malformed. Initially, return a warning when values materially exceed the observed training range rather than silently clipping them. The warning policy and threshold should be documented after inspecting the actual data.

#### Response schema

```json
{
  "service_name": "housing-price-ML",
  "model_version": "1.0.0",
  "predictions": [
    {
      "house_index": 0,
      "predicted_price": 250000.0,
      "warnings": []
    },
    {
      "house_index": 1,
      "predicted_price": 360000.0,
      "warnings": []
    }
  ]
}
```

The price values are illustrative only. Actual predictions must come from the loaded model. `house_index` is zero-based and identifies the corresponding element in the input `houses` array. Do not return fabricated example metrics or prediction values in the live service.

#### Error handling

| HTTP status | Situation |
|---|---|
| `422 Unprocessable Entity` | Missing required feature, invalid type/value, empty `houses`, or batch size over the configured limit. |
| `503 Service Unavailable` | Model is not ready or cannot be used. |
| `500 Internal Server Error` | Unexpected inference failure; return a safe error message and log the detailed exception server-side. |

### 6.2 `GET /api/v1/model-info`

Return model identity, feature names, coefficients, intercept, and evaluation metrics.

Example response structure:

```json
{
  "service_name": "housing-price-ML",
  "model_name": "Housing Price Prediction",
  "model_version": "1.0.0",
  "algorithm": "LinearRegression",
  "target": "price",
  "features": [
    "square_footage",
    "bedrooms",
    "bathrooms",
    "year_built",
    "lot_size",
    "distance_to_city_center",
    "school_rating"
  ],
  "intercept": 12000.0,
  "coefficients": {
    "square_footage": 150.0,
    "bedrooms": 8000.0,
    "bathrooms": 12000.0,
    "year_built": 100.0,
    "lot_size": 2.0,
    "distance_to_city_center": -5000.0,
    "school_rating": 9000.0
  },
  "metrics": {
    "mae": 15000.0,
    "rmse": 20000.0,
    "r2": 0.85
  },
  "evaluation": {
    "method": "80/20 hold-out test; 5-fold cross-validation on training data",
    "training_samples": 40,
    "test_samples": 10
  }
}
```

All numeric values above are examples, not expected model results.

For Linear Regression and Ridge Regression, expose coefficients in the original feature units. If a scaler is used in the fitted pipeline, transform the estimator coefficients and intercept back to the original feature scale before returning them. This makes the coefficient interpretation meaningful to API consumers.

The response should also identify the model version so users can associate a prediction with the model that generated it. Do not expose database credentials, local file paths, environment variables, or internal stack traces.

### 6.3 `GET /health`

Return the service's inference readiness:

```json
{
  "service_name": "housing-price-ML",
  "status": "healthy",
  "model_loaded": true,
  "model_version": "1.0.0"
}
```

The health check verifies that the API process is running and the model artifact has been loaded successfully. PostgreSQL availability is not part of online inference readiness because the prediction path does not query the database. The ingestion/training commands should perform their own database connectivity checks.

If the model artifact is missing or invalid at startup, the service must not report itself as healthy. Prefer failing startup clearly, or expose an explicit not-ready state if the runtime is configured to start without an artifact.

---

## 7. Swagger / OpenAPI and Interactive Testing

FastAPI generates the OpenAPI specification and Swagger UI automatically. No separate Swagger server or manually maintained API specification is required for the initial service.

Recommended endpoints:

| URL | Purpose |
|---|---|
| `http://localhost:8000/docs` | Interactive Swagger UI. |
| `http://localhost:8000/openapi.json` | Generated OpenAPI JSON document. |
| `http://localhost:8000/redoc` | Alternative ReDoc documentation UI. |
| `http://localhost:8000/health` | Health check. |

The API must define Pydantic request and response schemas so Swagger displays the `houses` array, all seven required fields, field types, and response structures correctly.

### 7.1 Run locally

After installing dependencies and generating the model artifact:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

In Swagger:

1. Expand `POST /api/v1/predict`.
2. Select **Try it out**.
3. Paste a one-house or multi-house request using the `houses` key.
4. Select **Execute** and inspect the response.
5. Repeat with `id`, `price`, or another extra field to verify that extra fields are ignored.
6. Call `GET /api/v1/model-info` to inspect the selected model and evaluation metrics.
7. Call `GET /health` to verify that the service and model are ready.

### 7.2 Run with Docker

Build the image:

```bash
docker build -t housing-price-ml:1.0.0 .
```

Run the container:

```bash
docker run --rm --name housing-price-ml \
  -p 8000:8000 \
  housing-price-ml:1.0.0
```

Then open:

```text
http://localhost:8000/docs
```

The human-readable service title in Swagger remains `housing-price-ML`. The Docker image and container names use lowercase `housing-price-ml` to follow common container naming conventions.

---

## 8. Runtime and Deployment Design

### 8.1 Runtime behaviour

At startup, the FastAPI application loads `model.joblib` and `model_metadata.json` once using the application lifespan. The loaded objects are kept in process memory and reused by all prediction requests.

Do not load the model from disk on every request. Do not train the model during API startup or during a prediction request.

### 8.2 Docker image

Use a small Python 3.12 base image, such as `python:3.12-slim`, unless a dependency requires a different base.

The image should contain:

- The FastAPI application source.
- Runtime Python dependencies.
- The selected model artifact and its metadata.
- A non-root runtime user.

The Docker build should pin or lock dependency versions. Exclude `.env`, database passwords, local virtual environments, caches, and unnecessary source files through `.dockerignore`.

The inference container does not need PostgreSQL credentials if it only serves the packaged model. Training and ingestion receive `DATABASE_URL` through their own environment configuration.

### 8.3 Model update strategy

For this demo, build a new Docker image containing each approved model version. This keeps the running image and model artifact immutable and easy to reproduce during an interview.

A mounted artifact directory or object storage can be considered later if models need to be updated independently of the API image. That approach requires an explicit reload/version-switch strategy and should not be added to the first implementation without a need.

### 8.4 Configuration

Use environment variables for runtime configuration. Suggested names:

| Variable | Purpose | Example / default |
|---|---|---|
| `APP_NAME` | FastAPI application title | `housing-price-ML` |
| `APP_VERSION` | API version | `1.0.0` |
| `DATABASE_URL` | PostgreSQL connection string for ingestion/training | Set outside source control. |
| `MODEL_ARTIFACT_PATH` | Model file path | `artifacts/model.joblib` |
| `MODEL_METADATA_PATH` | Metadata file path | `artifacts/model_metadata.json` |
| `MAX_BATCH_SIZE` | Maximum number of houses per request | `100` |
| `LOG_LEVEL` | Application log level | `INFO` |

Do not commit real secrets or credentials to GitHub. Provide a `.env.example` with placeholder values only.

---

## 9. Suggested Repository Structure

```text
housing-price-ML/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── routes.py
│   ├── schemas/
│   │   ├── housing.py
│   │   └── model_info.py
│   ├── services/
│   │   └── prediction_service.py
│   ├── core/
│   │   ├── config.py
│   │   └── model_loader.py
│   └── dependencies/
│       └── model.py
├── ml/
│   ├── ingest_training_data.py
│   ├── train.py
│   ├── evaluate.py
│   └── data_access.py
├── db/
│   └── migrations/
├── artifacts/
│   ├── model.joblib
│   └── model_metadata.json
├── data/
│   ├── House Price Dataset.csv
│   └── Test Data For Prediction.csv
├── tests/
│   ├── test_predict.py
│   ├── test_model_info.py
│   ├── test_health.py
│   └── test_extra_fields.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── alembic.ini
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

The original CSV files may be committed only if their licence and sharing permissions allow it. If not, document how to supply them locally and keep them out of the repository.

---

## 10. Testing Strategy

Use Pytest for automated tests and Swagger UI for interactive demonstration.

### 10.1 API tests

| Test | Expected result |
|---|---|
| One valid house | `200 OK`; exactly one prediction. |
| Multiple valid houses | `200 OK`; prediction count and order match the input. |
| Extra fields inside a house | `200 OK`; extra values are ignored. |
| Extra top-level fields | `200 OK`; extra values are ignored. |
| `id` or `price` supplied as extra fields | `200 OK`; these values do not affect prediction. |
| Missing one of the seven required features | `422 Unprocessable Entity`. |
| Invalid numeric value or non-finite number | `422 Unprocessable Entity`. |
| Empty `houses` array | `422 Unprocessable Entity`. |
| Batch exceeds configured maximum | `422 Unprocessable Entity`. |
| Model artifact unavailable | Service is not reported healthy; prediction is unavailable. |
| Model-info request | Returns model version, feature list, coefficients, intercept, and evaluation metrics. |
| Health request | Returns healthy only when the inference model is loaded. |

### 10.2 Data and training tests

- Required training columns exist.
- Duplicate source IDs are detected or handled through the documented upsert policy.
- Missing or invalid required training values are reported clearly.
- `id` is excluded from the feature matrix.
- `price` is used only as the target, never as an input feature.
- The prediction-test CSV is not ingested as labelled training data.
- Preprocessing is fitted within the training pipeline to prevent leakage.
- Saved and reloaded model predictions are consistent.
- Reported metrics are calculated on held-out evaluation data.
- Returned coefficients are in original feature units when scaling is used.

### 10.3 Swagger demonstration checklist

- [ ] `/docs` opens successfully.
- [ ] The API title is `housing-price-ML`.
- [ ] `POST /api/v1/predict` shows the `houses` request property.
- [ ] Swagger shows all seven required features.
- [ ] A single-house request succeeds.
- [ ] A multi-house request succeeds.
- [ ] An extra field is ignored rather than rejected.
- [ ] `/api/v1/model-info` displays the deployed model metadata.
- [ ] `/health` reports the model as loaded.
- [ ] The same checks work against the Docker container.

---

## 11. Key Design Decisions and Trade-offs

| Area | Selected design | Alternative considered | Reason for selection |
|---|---|---|---|
| Service boundary | Independent ML HTTP service | Put the model separately inside each Task 2 backend | One shared model implementation avoids duplicated Python/Scikit-learn logic and keeps Java independent of Python ML dependencies. |
| Training data storage | PostgreSQL | CSV-only storage or SQLite | PostgreSQL is the requested persistent store and can support future data consumers through controlled access. |
| Training/inference | Offline training; online inference | Train during API startup or per request | Keeps serving predictable and prevents expensive or inconsistent training during requests. |
| Model persistence | Joblib artifact plus JSON metadata | Store coefficients only in a database | Joblib preserves the complete fitted pipeline; JSON keeps descriptive and evaluation metadata transparent. |
| Initial algorithms | Linear Regression and Ridge Regression | More complex tree-based models immediately | Small dataset, interpretability, and coefficient requirement favour simple linear baselines. |
| Prediction request | `houses` array for single and batch | Separate single and batch endpoints | One stable schema and one validation path are easier for both Python and Java clients. |
| Extra request fields | Pydantic `extra="ignore"` | Reject unknown fields | The agreed contract is to extract only the seven required model features and ignore other fields. |
| API documentation | FastAPI-generated Swagger/OpenAPI | Separate manually maintained API specification | FastAPI generates interactive docs directly from endpoint and Pydantic schemas. |
| Runtime database access | No PostgreSQL query during prediction | Query the training table for every prediction | The model artifact is self-contained; inference should not depend on database availability or latency. |
| Deployment | Docker image containing API and model artifact | Kubernetes or a model-serving platform | A single Docker image is sufficient for the current demo and interview deployment. |

---

## 12. Implementation Milestones

1. **Inspect and profile the CSV files** — verify headers, types, nulls, duplicates, value ranges, and target distribution.
2. **Create PostgreSQL schema and ingestion** — add the migration and an idempotent CSV import command.
3. **Build the training pipeline** — load data from PostgreSQL, compare Linear Regression and Ridge Regression, evaluate, and save versioned artifacts.
4. **Implement FastAPI schemas and endpoints** — implement the agreed `houses` contract, ignore extra fields, and expose all three endpoints.
5. **Add automated tests** — cover single/batch prediction, validation, extra-field behaviour, model metadata, and health.
6. **Containerise the service** — build and run the Docker image with the trained artifact.
7. **Verify the live Swagger demo** — execute representative single and batch requests through `/docs` and verify the Docker deployment.

---

## 13. Open Items to Confirm During Implementation

The following details cannot be finalised until the actual CSV files are inspected:

- Whether the numeric columns contain missing values or malformed values.
- Whether `square_footage` and `lot_size` are always integers or require decimal precision.
- The valid range and scale of `school_rating`.
- The observed and domain-valid range for `year_built` and the other features.
- Whether the source `id` values are unique and stable across dataset versions.
- Whether the dataset contains outliers that require explicit investigation.
- Which candidate model performs better under the chosen evaluation procedure.
- The actual MAE, RMSE, and R² values to publish from held-out evaluation.

These items should be resolved from the source data and recorded in the implementation README or model metadata. Do not invent ranges or model metrics before running the data inspection and training workflow.

---

## 14. Acceptance Criteria

Task 1 is ready for demonstration when:

- The labelled training CSV can be imported into PostgreSQL through a repeatable command.
- The training script reads the dataset from PostgreSQL and creates a versioned Scikit-learn model artifact.
- The inference service starts with the artifact loaded and does not train or query PostgreSQL for each prediction.
- `POST /api/v1/predict` accepts a `houses` array for both single and batch prediction.
- Each house requires the seven model features; extra fields are ignored and do not affect the prediction.
- `GET /api/v1/model-info` returns model coefficients, intercept, model version, and genuine evaluation metrics.
- `GET /health` accurately reflects inference readiness.
- Docker builds and runs the service.
- Swagger UI is accessible at `/docs` and can execute the endpoints interactively.
- Automated tests cover the API contract and the critical training/data behaviours.
