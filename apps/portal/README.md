# housing-price-portal (Task 2)

Unified Next.js App Router portal for the Housing Price Demo. App 1 (Property Value Estimator) and App 2 (Property Market Analysis) are both implemented.

## Routes

| Route | Purpose |
|---|---|
| `/` | Portal overview |
| `/estimator` | Seven-feature estimate form + result |
| `/estimator/history` | Global shared estimate history |
| `/estimator/compare?ids=…` | Side-by-side comparison of exactly two estimates |
| `/market` | App 2 market dashboard, filters, what-if, exports |

## Stack

- Next.js 16 App Router, React 19, TypeScript
- Tailwind CSS 4
- shadcn/ui-style components (Radix primitives where needed)
- Recharts for contribution, comparison, and market charts
- React Hook Form + Zod for client validation
- Server Components for initial data, Server Actions for mutations

## Data flow

```text
Browser
  -> Next.js RSC / Server Actions
     -> estimator-api (Python/FastAPI)
        -> housing-price-ml (Task 1)
        -> housing_estimator_db (PostgreSQL)
     -> market-api (Java/Spring Boot)
        -> analytics.v_market_properties (PostgreSQL, read-only)
        -> housing-price-ml (Task 1)
```

The browser never calls the ML service directly. App 1 history is global for this demo; there is no login or session cookie.

## Local development

```powershell
npm install
npm run dev
```

Set `ESTIMATOR_API_URL` / `MARKET_API_URL` if the backends are not on their local ports:

```powershell
$env:ESTIMATOR_API_URL = "http://localhost:8001"
$env:MARKET_API_URL = "http://localhost:8080"
npm run dev
```

Open <http://localhost:3000>.

## Production build

```powershell
npm run build
npm start
```

The Docker image uses Next.js standalone output and runs as a non-root `node` user on port 3000.

## Verification

```powershell
npm run typecheck
npm run build
npm run test:e2e
```

With the integrated stack running from the repository root, `npm run test:e2e` uses the installed Microsoft Edge channel to exercise the estimator form, history, two-record comparison, client validation, the market dashboard, filters, what-if, and CSV/PDF export. Four tests are expected.

## Accessibility and UX notes

- Form fields have labels, inline errors, and `aria-invalid`.
- Result regions use `aria-live="polite"`.
- Charts include a screen-reader table fallback; table sort headers expose `aria-sort`.
- Route-level loading skeletons and error boundaries are provided.
- App 1 comparison selection is limited to exactly two records, enforced in the UI and the backend schema.
- App 2 filters are URL-driven, so refresh and back/forward preserve state.
