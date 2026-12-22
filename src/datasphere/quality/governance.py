"""Data governance service: PII scanning, classification, and data lineage tracking."""

import re
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.database.models import DataLineage, Dataset

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[0-9\-\s()]{7,20}$")


class GovernanceService:
    """Manages data classification, PII detection, and lineage graphs."""

    @staticmethod
    def scan_pii_columns(df: pd.DataFrame) -> list[dict[str, Any]]:
        """Detect likely PII columns using column naming and sample value patterns."""
        findings: list[dict[str, Any]] = []
        for col in df.columns:
            col_lower = str(col).lower()
            reason: str | None = None
            if any(k in col_lower for k in ("email", "ssn", "phone", "passport", "address")):
                reason = "column_name_match"
            else:
                sample = df[col].dropna().astype(str).head(20)
                if not sample.empty:
                    if sample.apply(lambda v: bool(_EMAIL_RE.match(v))).mean() > 0.6:
                        reason = "email_pattern"
                    elif sample.apply(lambda v: bool(_PHONE_RE.match(v))).mean() > 0.6:
                        reason = "phone_pattern"
            if reason:
                findings.append({"column": str(col), "reason": reason})
        return findings

    @staticmethod
    def record_lineage(
        session: Session,
        *,
        tenant_id: str,
        source_type: str,
        source_id: str,
        target_type: str,
        target_id: str,
        transformation_name: str,
        metadata: dict[str, Any] | None = None,
    ) -> DataLineage:
        """Record an upstream-to-downstream data lineage edge."""
        edge = DataLineage(
            tenant_id=tenant_id,
            source_type=source_type,
            source_id=source_id,
            target_type=target_type,
            target_id=target_id,
            transformation_name=transformation_name,
            metadata_json=metadata or {},
        )
        session.add(edge)
        session.flush()
        return edge

    @staticmethod
    def get_lineage_for_entity(
        session: Session, tenant_id: str, entity_id: str
    ) -> dict[str, list[DataLineage]]:
        """Return upstream and downstream lineage edges for a dataset or table."""
        upstream = list(
            session.scalars(
                select(DataLineage).where(
                    DataLineage.tenant_id == tenant_id,
                    DataLineage.target_id == entity_id,
                )
            ).all()
        )
        downstream = list(
            session.scalars(
                select(DataLineage).where(
                    DataLineage.tenant_id == tenant_id,
                    DataLineage.source_id == entity_id,
                )
            ).all()
        )
        return {"upstream": upstream, "downstream": downstream}

    @staticmethod
    def update_classification(
        session: Session, tenant_id: str, dataset_id: str, classification: str
    ) -> Dataset | None:
        """Update governance classification label (public, internal, confidential, restricted)."""
        ds = session.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.tenant_id == tenant_id)
        )
        if ds is None:
            return None
        ds.classification = classification
        session.flush()
        return ds
