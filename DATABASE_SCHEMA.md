# DataSphere Database Schema

DataSphere uses **SQLAlchemy 2.0** with **SQLite** by default and full **PostgreSQL** compatibility. Every tenant-owned table enforces strict `tenant_id` scoping via `TenantScopedMixin`.

## Entity-Relationship Overview

```mermaid
erDiagram
    TENANTS ||--o{ WORKSPACES : contains
    TENANTS ||--o{ USERS : employs
    USERS ||--o{ USER_SESSIONS : holds
    USERS ||--o{ API_KEYS : owns
    WORKSPACES ||--o{ DATASETS : stores
    DATASETS ||--o{ DATASET_VERSIONS : versions
    DATASETS ||--o{ DATASET_COLUMNS : profiles
    DATASETS ||--o{ DATA_QUALITY_REPORTS : assesses
    WORKSPACES ||--o{ ETL_PIPELINES : defines
    ETL_PIPELINES ||--o{ ETL_RUNS : executes
    WORKSPACES ||--o{ DASHBOARDS : hosts
    DASHBOARDS ||--o{ DASHBOARD_WIDGETS : renders
    WORKSPACES ||--o{ REPORT_DEFINITIONS : generates
    REPORT_DEFINITIONS ||--o{ SCHEDULED_REPORTS : schedules
```

## Core Tables

- **Identity & Tenancy**: `tenants`, `workspaces`, `users`, `user_sessions`, `api_keys`
- **Datasets & Governance**: `datasets`, `dataset_versions`, `dataset_columns`, `data_quality_reports`, `validation_rules`, `data_lineage`
- **ETL & Warehouse**: `etl_pipelines`, `etl_runs`, `dw_fact_sales`
- **BI, Reporting & Operations**: `dashboards`, `dashboard_widgets`, `saved_queries`, `kpi_definitions`, `report_definitions`, `scheduled_reports`, `audit_logs`, `notifications`, `system_settings`
