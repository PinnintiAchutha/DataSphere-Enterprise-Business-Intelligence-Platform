# DataSphere – Enterprise Business Intelligence Platform

**DataSphere** is a production-grade, full-stack Enterprise Business Intelligence (BI), Data Engineering, and Predictive Analytics platform built with **Python 3.12+**, **FastAPI**, **SQLAlchemy 2.0**, **Streamlit**, **Plotly**, **Pandas**, **NumPy**, **SciPy**, and **Scikit-learn**.

> **100% Local & Zero External API Keys**: All analytics, machine learning models, forecasting, ETL pipelines, data quality profiling, and PDF/Excel reporting run locally without any paid API keys or external AI services.

## Core Capabilities

- **Multi-Tenant & RBAC Security**: Organization & workspace isolation, 6 enterprise roles, 25 granular permissions, bcrypt password hashing, JWT access/refresh tokens, local API keys, Fernet field encryption, sliding-window rate limiting, and immutable audit logging.
- **Dataset Management Studio**: Upload CSV, Excel, JSON, XML, and SQLite datasets; preview & project columns; detect missing values and duplicates; auto-clean & normalize; track immutable dataset versions; export in multiple formats.
- **Data Quality & Governance**: Automated completeness, uniqueness, and validity scoring; declarative validation rule engine; PII column scanning; upstream/downstream data lineage tracking.
- **ETL & Data Warehouse Simulation**: Configurable Extract-Transform-Load pipelines loading into a star-schema warehouse (`dw_fact_sales`) with OLAP slice-and-dice rollups.
- **Business & Domain Analytics**: Executive KPIs, Profit & Loss (P&L) statements, Sales, Financial, Customer Retention & LTV, Inventory, Workforce, Marketing (ROAS/CAC), NPV/IRR/Break-Even, and SaaS Unit Economics.
- **Statistical & Machine Learning Lab**: Descriptive statistics, correlation matrices, Welch's t-test, One-Way ANOVA, Chi-Square, PCA, Holt-Winters smoothing, OLS regression, Ridge seasonal-trend forecasting, RandomForest churn prediction, KMeans segmentation, and IsolationForest anomaly detection.
- **Interactive BI & Reporting**: Declarative BI Query Builder, Custom Dashboard Builder, 13-type Plotly Chart Builder, and automated PDF/Excel/CSV/JSON/HTML report generation with schedules.

## Quick Start

```bash
pip install -r requirements.txt
python scripts/init_db.py
uvicorn datasphere.api.app:create_app --factory --reload
streamlit run src/datasphere/dashboard/app.py
```

## Testing

Install development dependencies and run the test suite:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

The same test command runs in the GitHub Actions workflow.

Default seeded accounts (local development):
- **Admin**: `admin@datasphere.io` / `Admin@12345`
- **Analyst**: `analyst@datasphere.io` / `Analyst@12345`
- **Executive**: `exec@datasphere.io` / `Exec@12345`

## Documentation Index

- [Architecture Guide](ARCHITECTURE.md)
- [Database Schema](DATABASE_SCHEMA.md)
- [API Documentation](API_DOCUMENTATION.md)
- [Installation Guide](INSTALLATION.md)
- [User Guide](USER_GUIDE.md)
- [Development Guide](DEVELOPMENT.md)
- [Security Architecture](SECURITY.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Development Progress](DEVELOPMENT_PROGRESS.md)
