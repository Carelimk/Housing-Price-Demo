# market-api (Task 2 App 2)

Java 21 / Spring Boot 3.4.4 backend for the Property Market Analysis dashboard.

## Responsibilities

- Read-only aggregate queries from `analytics.v_market_properties`.
- KPI overview, grouped statistics, paged/sorted property table.
- Single-baseline / single-scenario what-if prediction through Task 1 ML.
- CSV and PDF export of the current filtered table.
- Caffeine caching with dataset-version-aware keys.
- Swagger/OpenAPI, Actuator health, cache statistics.

## Data access

- Runtime datasource user: `market_reader` — SELECT on `analytics.v_market_properties` only.
- Source table: `training.housing_training_data`.
- Flyway uses the migration owner (`housing`) to create the view.
- `spring.datasource.hikari.read-only=true`.
- No App 2-owned database tables in this version.

## Endpoints

| Method | Path |
|---|---|
| GET | `/api/v1/market/filters` |
| GET | `/api/v1/market/overview` |
| GET | `/api/v1/market/statistics?group_by=...` |
| GET | `/api/v1/market/properties` |
| GET | `/api/v1/market/model-info` |
| POST | `/api/v1/market/what-if` |
| GET | `/api/v1/market/export.csv` |
| GET | `/api/v1/market/export.pdf` |
| GET | `/api/v1/market/health` |
| GET | `/api/v1/market/cache-stats` |
| GET | `/swagger-ui.html` |

## Run with Compose

From the repository root:

```powershell
docker compose up --build -d market-api portal
```

The API is at <http://localhost:8080/swagger-ui.html>.

## Local run

Requires Java 21 and Maven 3.9+. PostgreSQL must be running with the view migration and the `market_reader` role.

```powershell
$env:SPRING_DATASOURCE_URL="jdbc:postgresql://localhost:5432/housing_price_db"
$env:SPRING_DATASOURCE_USERNAME="market_reader"
$env:SPRING_DATASOURCE_PASSWORD="market_reader"
$env:SPRING_FLYWAY_USER="housing"
$env:SPRING_FLYWAY_PASSWORD="housing"
$env:ML_SERVICE_URL="http://localhost:8000"
mvn spring-boot:run
```

## Cache

| Cache | TTL | Max size |
|---|---:|---:|
| `marketFilters` | 10 min | 10 |
| `marketOverview` | 5 min | 500 |
| `marketStatistics` | 5 min | 1000 |
| `marketProperties` | 60 sec | 500 |
| `marketModelInfo` | 5 min | 10 |
| `marketDatasetVersion` | 30 sec | 1 |

Keys combine the normalized filter hash and dataset version; statistics/properties add their own dimensions. Inspect hit/miss counts at `/api/v1/market/cache-stats`.

The table lists base TTLs. Each entry actually expires at:

```text
base TTL + random(0, base TTL × 10%)
```

This prevents keys created together from expiring in one synchronized burst (cache avalanche). `expireAfterRead` is unchanged. `Cache.get(key, loader)` still provides same-key single-flight protection. Multi-instance deployments would need Redis or coordinated refresh; Caffeine is process-local.

## Swagger defaults

- Filter parameters are flattened to `price_min`, `price_max`, `bedrooms`, `bathrooms_min`, `year_min`, `year_max`, `lot_min`, `distance_max`, and `school_min`.
- `/statistics` defaults `group_by` to `bedrooms`.
- `/properties` defaults to page 1, size 20, `price desc`.
- The what-if schema includes a working example with `baseline_id=1` and all seven features.

## Tests

```powershell
mvn test
```

13 tests cover filter validation, OpenAPI parameter flattening and defaults, cache keys, TTL jitter bounds, what-if mapping, and export content. PostgreSQL integration is exercised through the Compose acceptance flow.
