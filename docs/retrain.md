# Retrain Pipeline

Task 1 keeps training separate from inference. `ml.retrain_pipeline` is the batch
job that turns the current database snapshot (or a CSV fallback) into a new
serving artifact.

## Flow

```text
PostgreSQL training table
        |
        v
validate + collect warnings
        |
        v
80/20 train/test split (same contract as ml.train)
        |
        v
quality gate: sample count, finite metrics, minimum R²
        |
        v
atomic artifact promotion
        |
        v
model.joblib + model_metadata.json + retrain-report.json
```

The inference container is not modified by the job. Rebuild or restart the Task 1
container after promotion so it loads the new artifact.

## Commands

Dry run (train/evaluate, write nothing):

```powershell
Set-Location services\housing-price-ml
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_db"
python -m ml.retrain_pipeline --dry-run
```

Promote a candidate:

```powershell
python -m ml.retrain_pipeline --min-r2 0.80
```

Development fallback without PostgreSQL:

```powershell
python -m ml.retrain_pipeline --csv "data\House Price Dataset.csv" --dry-run
```

Compose profile:

```powershell
docker compose --profile retrain run --rm ml-retrain
```

The profile mounts `services/housing-price-ml/artifacts` into the job so the
promoted model is available on the host. It does not hot-reload a running
container.

## Quality gate

The default gate is deliberately simple:

- at least 10 labelled rows;
- MAE/RMSE/R² must be finite;
- R² must be at least `0.80`.

A rejection returns exit code `2` and writes no artifact. Thresholds are CLI
options because the right gate depends on the deployment and the cost of a bad
prediction.

## Diagnostics

The report includes:

- import warnings (including fractional bedrooms);
- maximum pairwise feature correlation;
- maximum VIF;
- coefficients whose sign conflicts with the expected business direction.

These diagnostics do not silently change the model. They make the limitation
visible so a reviewer can decide whether to collect more data, reduce collinear
features, or use a different model class.
