# Changelog

## [1.0.0] - 2026-12-22

### Added
- Core infrastructure: Pydantic settings, domain exceptions, structured JSON/console logging, LRU/TTL cache with optional Redis, pagination, event bus, health registry.
- Security layer: bcrypt hashing, JWT lifecycle, 6-role RBAC matrix, sliding-window rate limiter, Fernet encryption, input sanitizer.
- SQLAlchemy 2.0 ORM with 20 enterprise tables, multi-tenant isolation, Alembic migrations, and deterministic 360-fact warehouse seeder.
- Auth, User Management, Multi-Tenant/Workspace, Audit Logging, Notifications, and Admin services.
- Dataset Management (CSV, Excel, JSON, XML, SQLite), Data Cleaning, Transformations, Quality Profiling, Validation Engine, and Governance/Lineage.
- ETL Pipeline Manager and Simulated Star-Schema Data Warehouse with OLAP rollup.
- Statistical, Time-Series, KPI/P&L, Financial Math, Advanced Stats, and 6 Domain Analytics engines.
- Local Scikit-learn ML (Forecasting, Churn, Segmentation, Anomaly Detection, Model Registry).
- BI Query Builder, Custom Dashboard Builder, 13-type Plotly Chart Builder, and PDF/Excel/CSV/JSON/HTML Reporting.
- Multi-page Streamlit Enterprise Dashboard and FastAPI REST API (`/api/v1/*`).
- Comprehensive unit, security, integration, regression, performance, and E2E test suites.
