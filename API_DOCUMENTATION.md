# DataSphere REST API Documentation

Base URL: `http://127.0.0.1:8000/api/v1` (Interactive OpenAPI docs available at `/docs`).

## Authentication

Pass either:
- `Authorization: Bearer <access_token>`
- `X-API-Key: <api_key>`

## Endpoints Overview

### Health
- `GET /health` — Subsystem liveness & database connectivity status.

### Authentication (`/api/v1/auth`)
- `POST /register` — Register a new user in an active tenant.
- `POST /login` — Authenticate and receive JWT access + refresh tokens.
- `POST /refresh` — Exchange refresh token for a new access token.
- `POST /logout` — Revoke refresh session.
- `GET /me` — Get current authenticated user profile.
- `POST /api-keys` — Generate a local hashed service API key.

### Users (`/api/v1/users`)
- `GET /` — List tenant users (`users:read`).
- `POST /` — Create user (`users:write`).
- `PATCH /{user_id}` — Update user role, department, or status (`users:write`).
- `POST /me/change-password` — Rotate current user password.

### Tenants & Workspaces (`/api/v1/tenants`)
- `GET /` — List tenants (`tenants:read`).
- `POST /` — Create tenant (`tenants:write`).
- `GET /workspaces` — List active tenant workspaces (`workspaces:read`).
- `POST /workspaces` — Create workspace (`workspaces:write`).
- `GET /quota` — Retrieve tenant user and dataset quota usage.

### Datasets & Governance (`/api/v1/datasets`)
- `GET /` — List datasets (`datasets:read`).
- `POST /upload` — Upload CSV, Excel, JSON, or XML (`datasets:write`).
- `GET /{dataset_id}/preview` — Preview rows (`datasets:read`).
- `POST /{dataset_id}/clean` — Auto-clean and save new version (`datasets:write`).
- `GET /{dataset_id}/quality` — Profile quality & scan PII (`governance:read`).
- `POST /{dataset_id}/validate` — Run declarative validation rules (`governance:read`).
- `GET /{dataset_id}/versions` — List immutable version history (`datasets:read`).
- `GET /{dataset_id}/export` — Download dataset in CSV/Excel/JSON/XML (`datasets:export`).

### ETL & Data Warehouse (`/api/v1/etl`)
- `GET /pipelines` — List ETL pipelines (`etl:read`).
- `POST /pipelines` — Create ETL pipeline (`etl:write`).
- `POST /pipelines/{pipeline_id}/run` — Execute pipeline (`etl:execute`).
- `GET /warehouse/summary` — Live executive KPIs from `dw_fact_sales` (`analytics:run`).
- `POST /warehouse/olap` — OLAP multi-dimensional rollup (`analytics:run`).

### Analytics, ML, BI & Reports
- `GET /api/v1/analytics/kpis`, `/pnl`, `/sales`, `/domains/{domain}`, `/statistics/warehouse`, `/anomalies/revenue`, `POST /regression`
- `GET /api/v1/ml/forecast/revenue`, `/churn`, `/segmentation`
- `POST /api/v1/bi/query`, `GET/POST /api/v1/bi/dashboards`, `POST /api/v1/bi/dashboards/{id}/widgets`
- `POST /api/v1/reports/generate`, `GET /api/v1/reports`, `GET /api/v1/reports/{id}/download`
- `GET /api/v1/admin/diagnostics`, `PUT /api/v1/admin/settings/{key}`, `GET /api/v1/admin/audit-logs`, `/notifications`
