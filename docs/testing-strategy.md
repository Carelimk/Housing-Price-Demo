# Testing Strategy

This document explains how to decide what deserves a test in a production
project. The goal is not "more tests"; it is **fast feedback on the risks that
change behavior or cost money**.

## 1. Start from risk, not from files

For each boundary ask:

1. What can fail?
2. How would we notice?
3. What is the cost if it fails?
4. How fast can a test prove it?

Test the highest-risk, least-visible behavior first.

## 2. Test pyramid for this project

```text
                 E2E / browser smoke
              integration / contracts
           unit tests for pure logic
```

### Unit tests — many, fast

Good targets:

- validation rules and normalization (filters, precision, ranges);
- feature math (`price_per_sqft`, bands, delta);
- cache key construction and TTL jitter;
- request/response mapping between DTOs;
- error mapping for a known exception;
- model training metrics on a fixed tiny fixture.

Avoid unit-testing:

- every getter/setter;
- private implementation details;
- exact log strings;
- third-party library behavior;
- a mock returning a mock without business behavior.

### Integration tests — fewer, high value

These should use real infrastructure when the risk is in the boundary:

- PostgreSQL repository SQL and aggregate queries;
- Flyway/Alembic migrations from an empty database;
- FastAPI route + real database schema;
- Java service + Testcontainers PostgreSQL;
- ML client against a stub HTTP server (timeout, 422, 503).

A repository test against the real schema catches what mocks cannot: wrong
schema, wrong column type, SQL syntax, transaction behavior, and migration drift.

### Contract tests

- OpenAPI parameter names and defaults;
- request/response JSON shape;
- CSV/PDF content headers;
- backward-incompatible schema changes.

The project already has an OpenAPI contract test for the market API.

### E2E — very few, user journeys

Keep E2E for journeys that cross the whole system:

- create an estimate → history → compare;
- filter market → what-if → export;
- one real error path (backend unavailable or empty result);
- one mobile viewport/a11y smoke.

Do not use E2E to test every validation combination; that is slow and flaky.

## 3. What this project should add

| Risk | Best test |
|---|---|
| Java SQL / schema mismatch | Testcontainers PostgreSQL + repository tests |
| Alembic/Flyway migration breakage | Migration test from empty DB |
| Decimal bedrooms contract | Task 1/App 1 API + DB round-trip |
| Cache behavior | Unit TTL/jitter + one DB-backed cache smoke |
| ML failure modes | Stub server for timeout/422/503 |
| UI empty/error states | Playwright error/empty tests |
| Accessibility regressions | axe/Playwright accessibility scan |
| Retrain gate | CLI test with accepted/rejected candidates |
| CSV/PDF correctness | Parse exported CSV; assert PDF header/pages |

## 4. What is usually over-testing

- Testing library internals (Pydantic, React, Spring, Caffeine).
- Asserting exact HTML snapshots for every component.
- Testing every CSS class.
- Duplicating the same validation at unit, integration, and E2E levels.
- Mocking the thing under test so heavily that the test only proves the mock.
- Testing log messages or internal call order unless they are contracts.
- One giant E2E test that verifies ten unrelated behaviors.
- 100% coverage as a goal; coverage is a diagnostic, not a requirement.

## 5. Practical rules

1. **One behavior per test.**
2. **Deterministic fixtures**: fixed random seeds and fixed timestamps.
3. **Use real infrastructure at boundaries.**
4. **Test the failure path**, not only the happy path.
5. **A flaky test is a broken test**; fix or delete it.
6. **Keep a fast local loop**; put slow infrastructure tests in a separate marker.
7. **Make CI run the same commands as developers.**
8. **Test migrations from the previous release**, not only from empty.
9. **Test that exported files are parseable**, not only status 200.
10. **Document why a test exists** when it is non-obvious.

## 6. Minimum production gate

For a service like this, a reasonable merge gate is:

```text
format/lint
unit tests
contract tests
integration tests (real DB)
build
container smoke test
E2E happy path + one failure path
```

Performance/load tests belong in a scheduled job, not every pull request.
