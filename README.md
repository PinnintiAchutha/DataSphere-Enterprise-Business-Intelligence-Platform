# DataSphere – Enterprise Business Intelligence Platform

DataSphere is a production-quality, enterprise-grade Business Intelligence (BI), Data Engineering, and Predictive Analytics platform built with Python 3.12, FastAPI, SQLAlchemy, Streamlit, Plotly, Pandas, NumPy, SciPy, and Scikit-learn.

**Zero External API Keys Required**: All analytics, machine learning, forecasting, ETL pipelines, data quality checks, and reporting run 100% locally.

## Quick Start

```bash
pip install -r requirements.txt
uvicorn datasphere.api.app:create_app --factory --reload
streamlit run src/datasphere/dashboard/app.py
```
