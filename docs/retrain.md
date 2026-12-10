# Retrain and Promote

Training is a two-step workflow:

```text
retrain  -> create a candidate version; current serving model is unchanged
promote  -> select a candidate and copy it to the serving artifact
deploy   -> rebuild/restart the Task 1 image yourself
```

No automatic promotion, hot reload, volume mount, or extra deployment service is
involved.

## Quick start

From `services/housing-price-ml`:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://housing:housing@localhost:5432/housing_price_db"
python -m ml.retrain
```

Example output:

```text
Candidate: 20261211T001530Z-8f3a2c1b
Dataset:   50 rows (40 train / 10 hold-out)
Metrics:   MAE 7916.20 | RMSE 10277.05 | R2 0.981124
Gate:      PASS (min samples 10, min R2 0.8)
Diagnostics: max VIF 212.167; 3 coefficient-sign warning(s)
Artifact:  .../artifacts/versions/20261211T001530Z-8f3a2c1b
Serving:   unchanged (promotion is explicit)
Promote:   python -m ml.promote 20261211T001530Z-8f3a2c1b
```

Inspect candidates:

```powershell
python -m ml.promote
```

Promote one:

```powershell
python -m ml.promote 20261211T001530Z-8f3a2c1b
```

The command copies the selected model and metadata to:

```text
artifacts/model.joblib
artifacts/model_metadata.json
```

Then rebuild and deploy the image manually:

```powershell
docker compose build housing-price-ml
docker compose up -d housing-price-ml
```

Rollback:

```powershell
python -m ml.promote --rollback
```

## Artifact layout

```text
artifacts/
├── versions/
│   └── 20261211T001530Z-8f3a2c1b/
│       ├── model.joblib
│       ├── model_metadata.json
│       └── retrain-report.json
├── current.json
├── model.joblib              # serving copy, used by the image build
└── model_metadata.json       # serving copy
```

`current.json` records the current and previous versions for inspection and
rollback. It is not required at runtime; the image build uses the serving copies.

## Commands and parameters

| Command | Purpose |
|---|---|
| `python -m ml.retrain` | Train a candidate; never changes serving files |
| `python -m ml.retrain --dry-run` | Train/evaluate and print, write nothing |
| `python -m ml.retrain --csv PATH` | Development fallback instead of PostgreSQL |
| `python -m ml.retrain --json` | Machine-readable candidate report |
| `python -m ml.promote` | List candidates and metrics |
| `python -m ml.promote <version>` | Promote a candidate to serving files |
| `python -m ml.promote --rollback` | Restore the previous current version |
| `python -m ml.promote --dry-run` | Validate only; copy nothing |

Quality gate configuration:

```text
RETRAIN_MIN_SAMPLES=10
RETRAIN_MIN_R2=0.80
```

`retrain` writes no candidate if the gate fails. A candidate is immutable; a new
retrain always gets a new timestamp + dataset-fingerprint version.

## What promotion checks

Before copying anything, `promote` verifies:

1. the candidate directory exists;
2. `model_metadata.json` and `model.joblib` are present;
3. the metadata version matches the directory name;
4. the stored SHA-256 matches the model file;
5. `gate.passed` is true.

A failed check aborts without changing `model.joblib` or `current.json`.

## Why manual deployment

`promote` deliberately stops at the artifact boundary. It does not know whether
the service is local, Compose, or a remote deployment, and it does not require an
admin endpoint or a volume mount.

This keeps the workflow predictable:

```text
retrain  -> review metrics -> promote -> build/deploy image
```

If this becomes a real production service, replace the manual deploy with a model
registry and a rolling deployment pipeline; keep the candidate/promote split.
