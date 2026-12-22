# DataSphere Architecture

## System Architecture Diagram

```mermaid
flowchart TB
    UI["Streamlit Enterprise Dashboard (9 Views + 13 Plotly Charts)"]
    API["FastAPI REST API (/api/v1/*)"]
    Auth["Auth & RBAC Security Layer (JWT, bcrypt, Fernet, Rate Limiter)"]
    Services["Domain Services (Datasets, Processing, Quality, ETL, Analytics, ML, BI, Reporting)"]
    DB["SQLAlchemy 2.0 ORM (SQLite Default / PostgreSQL Optional)"]
    Cache["CacheManager (In-Memory LRU/TTL / Optional Redis)"]
    Storage["Local Storage (Uploads, Exports, Joblib Models)"]

    UI --> Services
    UI --> API
    API --> Auth
    Auth --> Services
    Services --> DB
    Services --> Cache
    Services --> Storage
```

## Modular Package Layout

| Package | Responsibility |
| --- | --- |
| `datasphere.core` | Settings, domain constants, exceptions, structured logging, cache, pagination, event bus, health |
| `datasphere.security` | Password hashing, JWT lifecycle, RBAC policy matrix, rate limiter, Fernet encryption, sanitizer |
| `datasphere.database` | SQLAlchemy 2.0 base mixins, session manager, 20 ORM models, idempotent seed script |
| `datasphere.auth` | Registration, login with lockout, token refresh, logout, API keys, FastAPI dependencies |
| `datasphere.users` | Tenant-scoped user management and password rotation |
| `datasphere.tenants` | Multi-tenant organizations, workspaces, and resource quota enforcement |
| `datasphere.datasets` | Multi-format parsers/exporters (CSV, Excel, JSON, XML, SQLite), versioning, sample generator |
| `datasphere.processing` | Missing-value imputation, deduplication, IQR outlier capping, declarative transforms |
| `datasphere.quality` | Quality scoring, rule-based validation engine, PII scanning, data lineage |
| `datasphere.etl` | ETL pipeline orchestration and star-schema warehouse OLAP engine |
| `datasphere.analytics` | Descriptive stats, correlation, SciPy tests, time-series, KPI/P&L, financial math, PCA |
| `datasphere.domain_analytics` | Sales, Financial, Customer, Inventory, Employee, and Marketing analytics |
| `datasphere.ml` | Ridge forecasting, RandomForest churn, KMeans clustering, IsolationForest, joblib Model Registry |
| `datasphere.bi` | Safe declarative BI Query Builder and Custom Dashboard Builder |
| `datasphere.visualization` | 13-type interactive Plotly Chart Builder |
| `datasphere.reporting` | PDF (ReportLab), Excel, CSV, JSON, HTML report generator and schedules |
| `datasphere.dashboard` | Multi-page Streamlit Enterprise BI application |
