# Development Guide

## Running Tests & Coverage

```bash
python -m pytest tests --cov=datasphere --cov-report=term-missing -p no:cacheprovider
```

## Linting & Type Checking

```bash
ruff check src tests
mypy src
```

## Database Migrations (Alembic)

```bash
alembic upgrade head
alembic revision --autogenerate -m "describe change"
```

## Branching Strategy

- `main`: Production-ready stable releases.
- `develop`: Active integration branch.
- `feat/*`, `fix/*`, `sec/*`, `test/*`, `docs/*`, `refactor/*`: Short-lived topic branches merged via Pull Requests into `develop`.
