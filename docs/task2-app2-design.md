# App 2 — Property Market Analysis Design

**Status:** Approved for implementation

**Scope:** Task 2 App 2, Java 21 / Spring Boot 3.4.4 backend and `/market` Next.js dashboard.

**Decisions locked with the project owner:**

- App 2 reads Task 1 data through a **read-only view**; no ETL copy.
- Cache is **Caffeine only** (single JVM); Redis is a documented future extension.
- What-if is **single baseline + single scenario**, not multi-scenario comparison.

---

## 1. Goals and boundaries

App 2 turns the 50-row `training.housing_training_data` table into an interactive market dashboard:

- KPI overview for the current filter set.
- Price/segment charts.
- Sortable, filtered, paginated property table.
- What-if prediction using Task 1 ML, with a selected property as baseline.
- CSV and PDF export of the current filtered table.
- Java backend with aggregation SQL, read-only database access, and Caffeine caching.

App 2 does **not** write the Task 1 database, modify training data, or persist what-if runs. It has no authentication in this demo.

```text
Browser
  -> Next.js /market (RSC + client components)
     -> services/market-api (Spring Boot)
        -> analytics.v_market_properties (read-only view)
        -> housing-price-ml (what-if)
        -> Caffeine caches
```

---

## 2. Frontend behavior

`/market` is one page with URL-driven filter state.

```text
/market?price_min=200000&price_max=300000&bedrooms=3&school_min=8&sort=price&direction=desc&page=1
```

### 2.1 Sections

1. **Header:** dataset snapshot (50 properties), model version, cache/quick status.
2. **Filter bar:**
   - price min/max
   - bedrooms (multi-select 2/3/4)
   - bathrooms min
   - year built min/max
   - lot size min
   - distance max
   - school rating min
   - Apply / Reset
3. **KPI cards** from `/overview`:
   - matching properties
   - median price
   - average price / sqft
   - average school rating
4. **Charts** from `/statistics`:
   - price distribution by `price_band` (count)
   - average price by `bedrooms`
   - average price by `school_band`
   - every chart shows `n=...`; chart has a table fallback for accessibility
5. **Data table** from `/properties`:
   - columns: id, sqft, beds, baths, year, lot, distance, school, price, price/sqft
   - server-side sorting and pagination
   - selecting a row sets the what-if baseline
6. **What-if panel:**
   - selected baseline (or first row)
   - editable seven features
   - predicted price, delta vs baseline, warnings, model version
   - one scenario only
7. **Export buttons:**
   - CSV and PDF of the current filter/sort, not just the current page
8. **States:**
   - loading skeleton
   - API error alert with retry
   - empty result state with reset action
   - mobile filter drawer / stacked layout

### 2.2 Next.js split

Server Components:

- `market/page.tsx`: parse `searchParams`, fetch overview/statistics/properties in parallel.
- `market/loading.tsx`, `market/error.tsx`.

Client Components:

- `MarketFilters`
- `KpiCards`
- `PriceDistributionChart`
- `BedroomPriceChart`
- `SchoolBandChart`
- `MarketTable` (sorting links, pagination, baseline selection)
- `WhatIfPanel`
- `ExportButtons`

Mutations:

- What-if uses a Next.js Server Action to call the Java API, keeping the Java API internal.
- Exports use Next.js Route Handlers that proxy/stream Java's CSV/PDF responses.

---

## 3. Dataset facts used by the design

Current labelled data:

| Metric | Value |
|---|---:|
| Rows | 50 |
| Median price | 245,000 |
| Average price | 264,600 |
| Average price/sqft | 155.09 |
| Price range | 160,000–410,000 |
| Average school rating | 7.77 |

Bedrooms:

| Bedrooms | Count | Average price |
|---:|---:|---:|
| 2 | 13 | 178,462 |
| 3 | 22 | 240,909 |
| 4 | 15 | 374,000 |

Price bands:

| Band | Count |
|---|---:|
| <200k | 14 |
| 200–300k | 21 |
| 300–400k | 12 |
| 400k+ | 3 |

The dashboard must show counts alongside averages because the sample is small.

---

## 4. Java API

Base path: `/api/v1/market`. Springdoc exposes Swagger UI.

### 4.1 Common filter parameters

```text
price_min, price_max
bedrooms (repeatable: bedrooms=2&bedrooms=3)
bathrooms_min
year_min, year_max
lot_min
distance_max
school_min
```

All fields optional. Invalid ranges, negative values, unknown enums, and unsupported sort/group values return `400`/`422` using Spring `ProblemDetail`.

### 4.2 Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/filters` | Available ranges/options for filter controls. |
| GET | `/overview` | KPI aggregates for the current filters. |
| GET | `/statistics?group_by=...` | Grouped aggregates for chart cards. |
| GET | `/properties` | Paged/sorted/filtered table rows. |
| GET | `/model-info` | Task 1 model metadata proxy. |
| POST | `/what-if` | Single baseline + single scenario prediction. |
| GET | `/export.csv` | Current filtered/sorted CSV download. |
| GET | `/export.pdf` | Current filtered/sorted PDF download. |
| GET | `/health` | Database + ML readiness. |
| GET | `/cache-stats` | Caffeine hit/miss statistics for demonstration. |
| GET | `/actuator/health` | Spring Boot health. |

### 4.3 Filter metadata

```json
{
  "price": {"min": 160000, "max": 410000},
  "square_footage": {"min": 980, "max": 2400},
  "bedrooms": [2, 3, 4],
  "bathrooms": [1.0, 1.5, 2.0, 2.5, 3.0],
  "year_built": {"min": 1978, "max": 2012},
  "lot_size": {"min": 4400, "max": 10500},
  "distance_to_city_center": {"min": 2.1, "max": 8.2},
  "school_rating": {"min": 6.5, "max": 9.1}
}
```

### 4.4 Overview

```json
{
  "property_count": 8,
  "median_price": 245000,
  "average_price": 248750,
  "average_price_per_sqft": 146.78,
  "average_school_rating": 7.9,
  "min_price": 210000,
  "max_price": 290000
}
```

### 4.5 Statistics

`group_by` whitelist:

```text
price_band, size_band, bedrooms, bathrooms, school_band, distance_band
```

```json
{
  "group_by": "bedrooms",
  "buckets": [
    {"label": "2", "property_count": 13, "average_price": 178462,
     "median_price": 175000, "average_price_per_sqft": 146.2},
    {"label": "3", "property_count": 22, "average_price": 240909,
     "median_price": 240000, "average_price_per_sqft": 150.8},
    {"label": "4", "property_count": 15, "average_price": 374000,
     "median_price": 375000, "average_price_per_sqft": 168.4}
  ]
}
```

### 4.6 Properties

Query:

```text
page=1, size=20, sort=price|price_per_sqft|square_footage|year_built|
school_rating|distance_to_city_center, direction=asc|desc
```

Response:

```json
{
  "items": [
    {"id": 42, "square_footage": 1120, "bedrooms": 2, "bathrooms": 1.0,
     "year_built": 1983, "lot_size": 4850, "distance_to_city_center": 2.2,
     "school_rating": 6.9, "price": 175000, "price_per_sqft": 156.25}
  ],
  "total": 36, "page": 1, "size": 20
}
```

### 4.7 What-if

Single baseline and one scenario:

```json
{
  "baseline_id": 42,
  "house": {
    "square_footage": 1400,
    "bedrooms": 3,
    "bathrooms": 2,
    "year_built": 1995,
    "lot_size": 6500,
    "distance_to_city_center": 4.0,
    "school_rating": 7.8
  }
}
```

Response:

```json
{
  "baseline_id": 42,
  "baseline_price": 175000,
  "predicted_price": 241500.0,
  "delta": 66500.0,
  "warnings": [],
  "model_version": "1.0.0"
}
```

The Java backend calls Task 1:

```text
POST http://housing-price-ml:8000/api/v1/predict
```

The baseline row is fetched read-only; no what-if record is persisted.

### 4.8 Exports

- `GET /export.csv` streams `text/csv` with a filename like `market-properties.csv`.
- `GET /export.pdf` streams `application/pdf`.
- Both use the same filter/sort parameters; no pagination.
- 50-row dataset: synchronous generation.
- Export is not cached.

### 4.9 Error model

Spring `ProblemDetail`:

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Unknown group_by value: foo"
}
```

| Situation | Status |
|---|---:|
| Invalid filter/group/sort/page | 400 |
| Export too large / unsupported | 422 |
| ML unavailable | 503 |
| ML timeout | 504 |
| Database failure | 500 |

---

## 5. Database design

### 5.1 Read-only access

App 2 never writes Task 1 data. Runtime user `market_reader` has:

```sql
GRANT CONNECT ON DATABASE housing_price_db TO market_reader;
GRANT USAGE ON SCHEMA analytics TO market_reader;
GRANT SELECT ON analytics.v_market_properties TO market_reader;
```

Hikari is configured with `read-only=true`. Flyway runs separately as the migration owner (`housing`) because DDL needs privileges; the application connection is read-only.

### 5.2 Analytics view

Flyway migration creates:

```sql
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.v_market_properties AS
SELECT
    id,
    square_footage,
    bedrooms,
    bathrooms,
    year_built,
    lot_size,
    distance_to_city_center,
    school_rating,
    price,
    ROUND(price / NULLIF(square_footage, 0), 2) AS price_per_sqft,
    EXTRACT(YEAR FROM CURRENT_DATE)::int - year_built AS age,
    CASE
        WHEN price < 200000 THEN '<200k'
        WHEN price < 300000 THEN '200-300k'
        WHEN price < 400000 THEN '300-400k'
        ELSE '400k+'
    END AS price_band,
    CASE
        WHEN square_footage < 1200 THEN '<1200'
        WHEN square_footage < 1800 THEN '1200-1800'
        WHEN square_footage < 2400 THEN '1800-2400'
        ELSE '2400+'
    END AS size_band,
    CASE
        WHEN school_rating < 7 THEN '<7'
        WHEN school_rating < 8 THEN '7-8'
        WHEN school_rating < 9 THEN '8-9'
        ELSE '9+'
    END AS school_band,
    CASE
        WHEN distance_to_city_center < 3 THEN '<3'
        WHEN distance_to_city_center < 5 THEN '3-5'
        WHEN distance_to_city_center < 7 THEN '5-7'
        ELSE '7+'
    END AS distance_band
FROM training.housing_training_data;
```

### 5.3 No App 2-owned tables

The first version does not need:

- saved views;
- export jobs;
- what-if history;
- a duplicate property table.

The source of truth remains Task 1's training table. If future requirements add saved filters or asynchronous PDFs, add a separate `housing_market_db`; do not write App 1 history or Task 1 training data.

### 5.4 Scale path

At 50 rows, live aggregation is enough. If the dataset grows:

- add indexes on filter columns (`price`, `bedrooms`, `school_rating`, `distance_to_city_center`);
- add materialized aggregate views refreshed after ingestion;
- move aggregates to a read replica;
- cache remains the first line of defense.

---

## 6. Caffeine cache design

Single-level Caffeine cache inside the Java process. All cached values are DTOs/records, never JPA entities or files.

| Cache | Contents | TTL | Max size |
|---|---|---:|---:|
| `marketFilters` | filter ranges/options | 10 min | 10 |
| `marketOverview` | overview DTO | 5 min | 500 |
| `marketStatistics` | statistics DTO | 5 min | 1000 |
| `marketProperties` | one page DTO | 60 sec | 500 |
| `marketModelInfo` | Task 1 metadata | 5 min | 10 |
| `marketDatasetVersion` | data version string | 30 sec | 1 |

### 6.1 TTL jitter and avalanche protection

The table shows the **base** TTL. Every cache entry is created with:

```text
actual TTL = base TTL + random(0, base TTL × 10%)
```

Examples: 60s → 60–66s, 5 min → 5–5.5 min, 10 min → 10–11 min. Jitter is positive-only: it never expires earlier than the documented TTL. `expireAfterRead` returns the existing deadline, so reads do not turn this into sliding expiration.

Why:

- Without jitter, keys created during a warm-up or a traffic burst can expire in the same instant, causing a burst of SQL/ML calls (cache avalanche).
- Caffeine's `get(key, loader)` is atomic per key, which protects against a same-key stampede; it does not protect different keys that expire together.
- Jitter spreads the refresh time, while the loader still preserves the cache-aside contract.

This is a single-JVM mitigation. Multi-instance deployments would still need a shared cache or coordinated refresh.

### 6.2 Key design

Each key contains:

```text
business dimensions + filterHash + datasetVersion
```

`filterHash`:

- normalize nulls, sort/reduce bedrooms, round floats;
- build a canonical string;
- SHA-256, first 24 hex characters.

`datasetVersion`:

```sql
SELECT COUNT(*), MAX(id), MAX(ingested_at)
FROM training.housing_training_data;
```

Hash the concatenation in Java. This changes after an upsert import.

Keys:

```text
v1:overview:{filterHash}:{datasetVersion}
v1:statistics:{groupBy}:{filterHash}:{datasetVersion}
v1:properties:{page}:{size}:{sort}:{direction}:{filterHash}:{datasetVersion}
v1:filters:{datasetVersion}
v1:model-info:current
v1:dataset-version:current
```

### 6.3 Cache flow

1. Normalize filter and compute hash.
2. Read dataset version (cached 30 seconds).
3. Build key.
4. Caffeine `get(key, loader)` — atomic, prevents stampede in one JVM.
5. Cache hit returns DTO; miss executes SQL/ML and stores.
6. Record stats for `/cache-stats` and Actuator.

### 6.4 Invalidation

- TTL expiry.
- `datasetVersion` change isolates all affected keys after import.
- Manual eviction endpoint or Actuator for demos.
- Empty results are cached for 60 seconds to avoid repeated empty queries.
- What-if and CSV/PDF are not cached.

### 6.5 Why Caffeine only

- One JVM in this demo.
- 50 rows; DB query is cheap.
- Caffeine is enough to demonstrate TTL, key design, hit ratio, and bounded memory.
- Redis is the documented future step for multi-instance deployments.

---

## 7. Spring Boot structure

```text
services/market-api/
├── pom.xml
├── Dockerfile
├── src/main/java/com/housingprice/market/
│   ├── MarketApiApplication.java
│   ├── api/MarketController.java
│   ├── api/WhatIfController.java
│   ├── api/ExportController.java
│   ├── api/CacheStatsController.java
│   ├── config/CacheConfig.java
│   ├── config/RestClientConfig.java
│   ├── cache/CacheNames.java
│   ├── cache/MarketCacheService.java
│   ├── dataset/DatasetVersionService.java
│   ├── filter/MarketFilter.java
│   ├── filter/FilterParams.java
│   ├── repository/MarketRepository.java
│   ├── repository/FilterSql.java
│   ├── service/MarketQueryService.java
│   ├── service/WhatIfService.java
│   ├── service/ExportService.java
│   ├── ml/MlClient.java
│   ├── dto/...
│   └── error/ApiExceptionHandler.java
├── src/main/resources/
│   ├── application.yml
│   └── db/migration/V1__market_view.sql
└── src/test/java/...
```

Technologies:

- Spring Boot 3.4.4, Java 21
- Spring Web, JDBC, Validation, Cache, Actuator
- Caffeine
- Flyway + PostgreSQL driver
- springdoc OpenAPI
- OpenPDF for PDF
- Apache Commons CSV for CSV
- JUnit 5 / MockMvc

Repository style: `JdbcClient`/`NamedParameterJdbcTemplate` for aggregation SQL. Do not use JPA for read-only analytics.

---

## 8. Next.js `/market`

- RSC loads overview, three statistics groups, and the current page in parallel.
- Filter changes update URL query parameters; the RSC re-renders.
- Charts use Recharts, with `n=` labels and table fallbacks.
- Table sort links preserve filters; pagination links preserve sort/filter.
- Selecting a row sets the what-if baseline.
- What-if Server Action calls Java and renders price/delta/warnings.
- Export Route Handlers stream Java CSV/PDF.
- Loading skeleton, error boundary, empty state.
- Mobile: filter fields stack; table horizontally scrolls; charts remain readable.

---

## 9. Acceptance criteria

- [x] `analytics.v_market_properties` exists and `market_reader` can select it, but cannot write.
- [x] `/api/v1/market/filters` returns observed ranges.
- [x] `/overview`, `/statistics`, `/properties` respect filters and sorting.
- [x] `/what-if` selects a baseline and returns prediction/delta from Task 1.
- [x] `/export.csv` and `/export.pdf` use current filters.
- [x] Invalid group/sort/page returns `400`.
- [x] Caffeine caches are configured with TTL/size and `/cache-stats` reports hits/misses.
- [x] Cache entries use positive per-entry TTL jitter; the TTL range and read behavior are tested.
- [x] Swagger exposes individual filter parameters, a `bedrooms` default for `group_by`, and a request example that succeeds.
- [x] `/market` renders KPIs, three charts, table, what-if, exports.
- [x] Playwright covers App 2 dashboard, filters, what-if, and exports.
- [x] Compose starts PostgreSQL, ML, estimator, market API, portal.
- [x] README and design docs updated.

## 10. Implementation status

- [x] Read-only `market_reader` role and `analytics.v_market_properties` view.
- [x] Spring Boot 3.4.4 / Java 21 API with filters, overview, statistics, properties, model-info, what-if, exports, health, and cache stats.
- [x] Caffeine caches with TTL/size, per-entry 10% positive jitter, and `filterHash + datasetVersion` keys.
- [x] Swagger/OpenAPI flattens filter query parameters, defaults `group_by` to `bedrooms`, and documents a working what-if example.
- [x] CSV and PDF exports with current filters.
- [x] Next.js `/market` dashboard with URL-driven filters, KPI cards, three Recharts charts, sortable/paginated table, baseline selection, what-if, and export links.
- [x] Java tests: 13 passed, including OpenAPI contract/default checks and jitter bounds.
- [x] Playwright market test: filters → what-if → CSV/PDF export.
- [x] Compose includes `ml-bootstrap` (Task 1 migration + seed) and `market-api` Flyway migration.
- [x] Task 1 data lives in `training.housing_training_data`; the view reads that schema.
- [x] No Redis; Caffeine is the selected first-version cache.
