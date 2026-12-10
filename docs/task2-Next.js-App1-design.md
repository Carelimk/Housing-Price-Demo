# Task 2 Design — Next.js Portal and App 1

**Status:** Approved design

**Scope:** Task 2 portal skeleton + App 1 Property Value Estimator

**App 2:** Implemented after this document was written; see [`task2-app2-design.md`](task2-app2-design.md) for the market backend, read-only view, Caffeine cache, and `/market` dashboard.

---

## 1. Goals

Build a single Next.js App Router portal that hosts two application experiences:

- **App 1 — Property Value Estimator:** a working form, prediction result, history, and two-property comparison.
- **App 2 — Property Market Analysis:** implemented after this document; see [`task2-app2-design.md`](task2-app2-design.md).

App 1 uses a new Python FastAPI backend, which in turn calls the existing Task 1 `housing-price-ML` inference service. The Task 1 service is moved out of the repository root so that all deployable components sit side by side.

---

## 2. Repository structure

```text
housing-price-demo/
├── apps/
│   └── portal/                         # Next.js App Router portal
│       ├── src/app/
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   ├── estimator/
│       │   │   ├── layout.tsx
│       │   │   ├── page.tsx
│       │   │   ├── history/page.tsx
│       │   │   └── compare/page.tsx
│       │   ├── market/page.tsx
│       │   ├── loading.tsx
│       │   └── error.tsx
│       ├── src/actions/
│       ├── src/components/
│       ├── src/hooks/
│       ├── src/lib/
│       └── src/types/
│
├── services/
│   ├── housing-price-ml/               # Task 1, moved from repository root
│   ├── estimator-api/                  # Task 2 App 1 Python backend
│   └── market-api/                     # App 2 Java Spring Boot backend
│
├── infra/
│   ├── compose.yaml
│   └── postgres/init/01-create-databases.sql
│
├── docs/
│   ├── task1-design.md
│   └── task2-Next.js-App1-design.md
│
├── Tasks.md
└── README.md
```

`apps/portal` is a single Next.js application. App 1 and App 2 are route sections, not separate Next.js projects; Task 2 explicitly requires a unified portal.

---

## 3. Runtime architecture

```mermaid
flowchart LR
    B["Browser"] --> P["apps/portal\nNext.js RSC + Server Actions"]
    P --> A["services/estimator-api\nFastAPI"]
    A --> M["services/housing-price-ml\nTask 1 ML API"]
    A --> D[("housing_estimator_db\nestimator.estimates")]
    P --> J["services/market-api\nSpring Boot"]
    J -. read-only .-> T[("housing_price_db\ntraining.housing_training_data")]
```

- The browser never calls the ML service directly.
- The Next.js server calls `estimator-api`; server-side fetch and Server Actions avoid CORS.
- `estimator-api` is the only writer of `housing_estimator_db`.
- Task 1 inference does not query PostgreSQL.
- App 2 later reads the Task 1 training database through a read-only role; it does not write App 1 history.

---

## 4. Database design

PostgreSQL 16 is reused for the demo, with two independent databases:

| Database | Owner | Purpose |
|---|---|---|
| `housing_price_db` | Task 1 | Labelled training rows; App 2 read-only analytics view. |
| `housing_estimator_db` | App 1 | Global demonstration history of estimates. |

### 4.1 App 1 schema

```sql
CREATE SCHEMA IF NOT EXISTS estimator;

CREATE TABLE estimator.estimates (
    id UUID PRIMARY KEY,
    label TEXT,
    square_footage INTEGER NOT NULL CHECK (square_footage > 0),
    bedrooms SMALLINT NOT NULL CHECK (bedrooms >= 0),
    bathrooms NUMERIC(4,1) NOT NULL CHECK (bathrooms >= 0),
    year_built SMALLINT NOT NULL CHECK (year_built BETWEEN 1800 AND 2100),
    lot_size NUMERIC(12,2) NOT NULL CHECK (lot_size > 0),
    distance_to_city_center NUMERIC(10,2) NOT NULL
        CHECK (distance_to_city_center >= 0),
    school_rating NUMERIC(5,2) NOT NULL CHECK (school_rating BETWEEN 0 AND 10),
    predicted_price NUMERIC(14,2) NOT NULL CHECK (predicted_price > 0),
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,
    model_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_estimates_created
    ON estimator.estimates (created_at DESC);
```

History is **global** for this demo:

- no `users` table;
- no `session_id`;
- every visitor sees the same records;
- this is explicitly a demonstration trade-off and must not be used for real user data without adding authentication and ownership.

The comparison view is not persisted. It is built from exactly two selected estimate IDs.

### 4.2 Migration ownership

- Task 1 keeps its own Alembic migrations in `services/housing-price-ml/db/migrations`.
- App 1 has independent Alembic migrations in `services/estimator-api/alembic`.
- Neither service runs migrations implicitly at application startup; the deployment/onboarding commands run them explicitly.

---

## 5. App 1 backend API

Base path: `/api/v1`. FastAPI title: `housing-estimator-api`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/estimates` | Validate a house, call Task 1, persist the estimate, return it. |
| `GET` | `/api/v1/estimates` | Global history, newest first, paginated. |
| `GET` | `/api/v1/estimates/{id}` | Single estimate. |
| `POST` | `/api/v1/estimates/compare` | Fetch exactly two estimates by ID for comparison. |
| `GET` | `/api/v1/model-info` | Proxy Task 1 model metadata for the UI. |
| `GET` | `/health` | Database and ML dependency readiness. |

### 5.1 Create estimate

```http
POST /api/v1/estimates
Content-Type: application/json
```

```json
{
  "label": "Oak Street house",
  "house": {
    "square_footage": 1550,
    "bedrooms": 3,
    "bathrooms": 2,
    "year_built": 1997,
    "lot_size": 6800,
    "distance_to_city_center": 4.1,
    "school_rating": 7.6
  }
}
```

Response `201 Created`:

```json
{
  "id": "2b7e...",
  "label": "Oak Street house",
  "house": {
    "square_footage": 1550,
    "bedrooms": 3,
    "bathrooms": 2,
    "year_built": 1997,
    "lot_size": 6800,
    "distance_to_city_center": 4.1,
    "school_rating": 7.6
  },
  "predicted_price": 258061.41,
  "warnings": [],
  "model_version": "1.0.0",
  "created_at": "2026-12-09T08:30:00Z"
}
```

The prediction is always obtained from Task 1. The backend does not duplicate the regression formula.

### 5.2 History

```http
GET /api/v1/estimates?limit=20&offset=0
```

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

`limit` is capped by configuration. History is ordered by `created_at DESC`.

### 5.3 Compare exactly two

```http
POST /api/v1/estimates/compare
{"ids": ["uuid-a", "uuid-b"]}
```

The request schema requires exactly two distinct IDs. A request with one or more than two IDs is rejected with `422`. Missing IDs return `404`.

Response:

```json
{
  "estimates": [
    { "...": "first estimate" },
    { "...": "second estimate" }
  ]
}
```

### 5.4 Model information

`GET /api/v1/model-info` proxies Task 1's model identity, coefficients, metrics, and feature ranges. The UI uses feature ranges for context and coefficients for the contribution chart.

### 5.5 Errors

| Situation | Status |
|---|---|
| Invalid form field | `422` |
| Compare request not exactly two IDs | `422` |
| Estimate not found | `404` |
| ML service unavailable | `503` |
| ML request timeout | `504` |
| Database failure | `500` with a safe message |

### 5.6 Validation

The backend repeats all important validation; client-side validation is a UX feature, not a security boundary.

- All seven features required and finite.
- `square_footage > 0`, integer.
- `bedrooms >= 0`, integer.
- `bathrooms >= 0`.
- `year_built` between 1800 and 2100, integer.
- `lot_size > 0`.
- `distance_to_city_center >= 0`.
- `school_rating` between 0 and 10.
- `label` optional, at most 80 characters.

---

## 6. Next.js portal

### 6.1 Stack

- Next.js 16 App Router, React 19, TypeScript.
- Tailwind CSS 4.
- shadcn/ui-style components (Radix primitives where useful).
- Recharts for charts.
- React Hook Form + Zod for the estimator form.
- lucide-react icons.

### 6.2 Routes

```text
/                          Portal home
/estimator                 Estimator form and result
/estimator/history         Global estimate history
/estimator/compare?ids=a,b Two-estimate comparison
/market                    App 2 market dashboard
```

### 6.3 Server/client split

**Server Components:**

- Root layout and shared navigation.
- `estimator/page.tsx`: loads model information.
- `estimator/history/page.tsx`: loads history from the Python API.
- `estimator/compare/page.tsx`: loads exactly two estimates from the API.
- App Router `loading.tsx` and `error.tsx` at portal and estimator levels.

**Client Components:**

- `EstimatorForm`: inputs, Zod validation, pending/error states.
- `PredictionResult`: price, input table, warnings, contribution chart.
- `HistoryTable`: checkbox selection, maximum two.
- `CompareTable` / `CompareChart`: side-by-side values and price bars.

**Server Actions:**

- `createEstimateAction` posts to `estimator-api` and calls `revalidatePath("/estimator/history")`.
- Validation errors are returned as structured data, not thrown as raw exceptions.

### 6.4 Data flow

- Server-side fetch uses `ESTIMATOR_API_URL`.
- History and comparison fetches use `cache: "no-store"`.
- Model-info may use a short revalidation window.
- Compare selection is encoded in the URL as exactly two IDs.
- History page uses `page` query parameter and server-side pagination.

### 6.5 Design system and UX

- Shared header with portal-level navigation: Estimator, Market Analysis.
- Estimator sub-navigation: New estimate, History, Compare.
- Card-based form/result layout, two columns on desktop, one on mobile.
- Accessible labels, inline errors, error summary, focus management.
- Result region uses `aria-live="polite"`.
- Chart has a table fallback; color is not the only signal.
- Loading skeletons and route-level error boundaries.
- Empty states for no history, fewer than two selected estimates, and empty market filters.

### 6.6 Charts

- **Single result:** horizontal feature-contribution chart, `coefficient × input value`.
  - The chart is labelled as model-term contribution, not causal effect.
- **Comparison:** bar chart of the two predicted prices, plus a table showing input differences and price delta.

---

## 7. Infrastructure

The root `compose.yaml` orchestrates:

| Service | Port | Purpose |
|---|---:|---|
| `postgres` | 5432 | Creates `housing_price_db` and `housing_estimator_db`. |
| `housing-price-ml` | 8000 | Task 1 inference. |
| `estimator-api` | 8001 | App 1 backend. |
| `portal` | 3000 | Next.js portal. |
| `market-api` | 8080 | App 2 Java Spring Boot backend. |

The PostgreSQL init script creates the second database on a fresh volume. App 1 migrations run through `estimator-migrate` or an explicit onboarding command before `estimator-api` becomes ready.

For local development, the portal can run with `npm run dev` and point `ESTIMATOR_API_URL` at `http://127.0.0.1:8001`.

---

## 8. Verification plan

### Phase 1 — repository move

- Move Task 1 source, tests, data, artifacts, migrations, Dockerfile, and requirements into `services/housing-price-ml`.
- Update root compose and documentation paths.
- Re-run Task 1 tests, Docker build, and health check.

### Phase 2 — App 1 backend

- Alembic migration creates `estimator.estimates`; its version table is `estimator.alembic_version`.
- Pytest covers create/list/get/compare/model-info/health.
- ML client is mocked in API tests; a PostgreSQL integration test covers the real table.
- Compare validation rejects anything except exactly two distinct IDs.

### Phase 3 — Next.js App 1

- Form fields and client validation.
- Prediction result table and contribution chart.
- History with two-item selection.
- Comparison page with two estimates and bar chart.
- Shared navigation linking to the App 2 market dashboard.
- `npm run build` succeeds.

### Phase 4 — integration and acceptance

- Compose starts PostgreSQL, Task 1 ML, estimator API, and portal.
- Create an estimate through the UI/API.
- Verify history contains the estimate.
- Compare exactly two estimates.
- Verify loading/error/empty states.
- Update root README, service READMEs, onboarding steps, and acceptance evidence.

---

## 9. Acceptance criteria

Task 2 App 1 is demonstrable when:

1. The repository has `apps/portal`, `services/housing-price-ml`, and `services/estimator-api`.
2. App 1 form validates all seven features on the client and server.
3. A successful estimate is persisted in `housing_estimator_db`.
4. History is visible globally and newest first.
5. Exactly two history records can be selected and compared side by side.
6. The ML service is called by the Python backend, not by the browser.
7. `/estimator`, `/estimator/history`, `/estimator/compare`, and `/market` render without runtime errors.
8. Portal navigation, loading states, and error boundaries are present.
9. Task 1 tests still pass after the move.
10. Root onboarding documents database creation, migrations, training, and the full Compose stack.

---

## 10. Explicit non-goals

- Authentication and per-user history.
- Redis caching (Caffeine-only was selected for App 2).
- Persisted comparison sets.
- Saved market filter views or asynchronous export jobs.
- Production-grade access control for the shared demo history.

App 2 implementation is documented separately in [`task2-app2-design.md`](task2-app2-design.md).

## 11. Implementation status (2026-12-09)

- [x] Task 1 moved to `services/housing-price-ml` and its tests/Docker image still pass.
- [x] Root `compose.yaml` starts PostgreSQL, Task 1 ML, estimator API, market API, and portal.
- [x] `housing_estimator_db` and `estimator.estimates` created by Alembic; Alembic history lives in `estimator.alembic_version`.
- [x] Global estimate history, exactly-two comparison, model-info proxy, and health endpoints.
- [x] Next.js App 1 form, result/contribution chart, history, comparison, loading/error states.
- [x] App 2 Java backend: read-only view, filters, overview, statistics, properties.
- [x] App 2 Caffeine cache, what-if, CSV/PDF export, cache stats.
- [x] App 2 `/market` dashboard with filters, KPIs, charts, table, what-if, exports.
- [x] Task 1 tests: 46 passed, 1 skipped; Task 1 DB integration: 1 passed.
- [x] App 1 tests: 13 passed; App 2 tests: 13 passed, including OpenAPI defaults and cache-jitter bounds.
- [x] Next.js production build succeeds.
- [x] Playwright smoke suite: 4 passed (App 1 create/history/compare, validation, App 2 dashboard/what-if/export).
