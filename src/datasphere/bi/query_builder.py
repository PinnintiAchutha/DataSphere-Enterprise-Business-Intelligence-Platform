"""Declarative Business Intelligence Query Builder."""

from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.exceptions import NotFoundError, ValidationError
from datasphere.database.models import SavedQuery
from datasphere.datasets.service import DatasetService
from datasphere.etl.warehouse import WarehouseService
from datasphere.processing.transforms import DataTransformer
from datasphere.security.sanitizer import InputSanitizer


class QueryBuilderService:
    """Executes safe, declarative BI queries against datasets or warehouse tables."""

    def __init__(self, dataset_service: DatasetService | None = None) -> None:
        self._datasets = dataset_service or DatasetService()

    def execute_query(
        self,
        session: Session,
        tenant_id: str,
        spec: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a structured BI query spec (select, filters, group_by, aggregations, sort, limit)."""
        source = spec.get("source", "warehouse:dw_fact_sales")
        if source == "warehouse:dw_fact_sales":
            df = WarehouseService.load_sales_dataframe(session, tenant_id)
        elif source.startswith("dataset:"):
            dataset_id = source.split(":", 1)[1]
            df = self._datasets.load_dataframe(session, tenant_id, dataset_id)
        else:
            raise ValidationError(f"Unsupported BI query source '{source}'.")

        if df.empty:
            return {"columns": [], "row_count": 0, "rows": []}

        for flt in spec.get("filters", []):
            col = InputSanitizer.validate_identifier(str(flt["column"]))
            df = DataTransformer.filter_rows(df, col, flt["operator"], flt["value"])

        group_by = [InputSanitizer.validate_identifier(str(c)) for c in spec.get("group_by", [])]
        aggregations = {
            InputSanitizer.validate_identifier(str(k)): str(v)
            for k, v in spec.get("aggregations", {}).items()
        }
        if group_by and aggregations:
            df = DataTransformer.aggregate(df, group_by, aggregations)
        elif spec.get("columns"):
            cols = [InputSanitizer.validate_identifier(str(c)) for c in spec["columns"]]
            missing = [c for c in cols if c not in df.columns]
            if missing:
                raise ValidationError(f"Unknown columns: {missing}")
            df = df[cols]

        sort_by = spec.get("sort_by")
        if sort_by:
            sort_col = InputSanitizer.validate_identifier(str(sort_by))
            if sort_col in df.columns:
                df = df.sort_values(by=sort_col, ascending=bool(spec.get("ascending", False)))

        limit = min(int(spec.get("limit", 100)), 10000)
        df = df.head(limit)
        for num_col in df.select_dtypes(include=["float64", "float32"]).columns:
            df[num_col] = df[num_col].round(2)

        return {
            "columns": [str(c) for c in df.columns],
            "row_count": int(len(df)),
            "rows": df.where(pd.notnull(df), None).to_dict(orient="records"),
        }

    def save_query(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        name: str,
        query_spec: dict[str, Any],
        dataset_id: str | None = None,
        created_by: str | None = None,
    ) -> SavedQuery:
        """Persist a reusable BI query definition."""
        sq = SavedQuery(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            dataset_id=dataset_id,
            name=name,
            query_spec_json=query_spec,
            created_by=created_by,
        )
        session.add(sq)
        session.flush()
        return sq

    def list_saved_queries(self, session: Session, tenant_id: str) -> list[SavedQuery]:
        """List saved BI queries for a tenant."""
        return list(
            session.scalars(
                select(SavedQuery)
                .where(SavedQuery.tenant_id == tenant_id)
                .order_by(SavedQuery.created_at.desc())
            ).all()
        )

    def get_saved_query(self, session: Session, tenant_id: str, query_id: str) -> SavedQuery:
        """Fetch a saved query by ID."""
        sq = session.scalar(
            select(SavedQuery).where(SavedQuery.id == query_id, SavedQuery.tenant_id == tenant_id)
        )
        if sq is None:
            raise NotFoundError(f"SavedQuery '{query_id}' not found.")
        return sq
