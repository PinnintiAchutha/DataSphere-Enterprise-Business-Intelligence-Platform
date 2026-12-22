"""Enterprise report generation (PDF, Excel, CSV, JSON, HTML) and scheduled report management."""

from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from datasphere.core.config import Settings, get_settings
from datasphere.core.constants import ReportFormat
from datasphere.core.exceptions import NotFoundError
from datasphere.database.models import ReportDefinition, ScheduledReport
from datasphere.etl.warehouse import WarehouseService


class ReportingService:
    """Generates downloadable executive reports and manages recurring schedules."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._settings.ensure_directories()

    def generate_executive_report(
        self,
        session: Session,
        *,
        tenant_id: str,
        workspace_id: str,
        name: str,
        export_format: ReportFormat = ReportFormat.PDF,
        created_by: str | None = None,
    ) -> ReportDefinition:
        """Generate a formatted executive report from live warehouse metrics and persist metadata."""
        summary = WarehouseService.get_executive_summary(session, tenant_id)
        regional = WarehouseService.olap_rollup(session, tenant_id, dimensions=["region"])

        out_dir = self._settings.export_dir / tenant_id / "reports"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{uuid4().hex}_{name.replace(' ', '_').lower()}.{export_format.value}"

        if export_format == ReportFormat.PDF:
            self._write_pdf(out_path, name, summary, regional)
        elif export_format == ReportFormat.EXCEL:
            with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
                pd.DataFrame([summary]).to_excel(writer, sheet_name="Executive Summary", index=False)
                pd.DataFrame(regional).to_excel(writer, sheet_name="Regional Performance", index=False)
        elif export_format == ReportFormat.CSV:
            pd.DataFrame(regional or [summary]).to_csv(out_path, index=False)
        elif export_format == ReportFormat.JSON:
            out_path.write_text(
                json.dumps({"title": name, "summary": summary, "regional": regional}, indent=2),
                encoding="utf-8",
            )
        elif export_format == ReportFormat.HTML:
            html_table = pd.DataFrame(regional).to_html(index=False) if regional else ""
            out_path.write_text(
                f"<html><body><h1>{name}</h1><p>Total Revenue: ${summary['total_revenue']:,.2f}</p>{html_table}</body></html>",
                encoding="utf-8",
            )

        report = ReportDefinition(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            name=name,
            report_type="executive_summary",
            export_format=export_format.value,
            file_path=str(out_path),
            parameters_json={"generated_at": datetime.now(UTC).isoformat()},
            created_by=created_by,
        )
        session.add(report)
        session.flush()
        return report

    @staticmethod
    def _write_pdf(
        path: Path,
        title: str,
        summary: dict[str, Any],
        regional: list[dict[str, Any]],
    ) -> None:
        c = canvas.Canvas(str(path), pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 750, f"DataSphere Enterprise Report: {title}")
        c.setFont("Helvetica", 10)
        c.drawString(50, 732, f"Generated (UTC): {datetime.now(UTC).strftime('%Y-%m-%d %H:%M')}")

        y = 700
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "Executive Summary")
        y -= 20
        c.setFont("Helvetica", 10)
        for k, v in summary.items():
            c.drawString(60, y, f"{k.replace('_', ' ').title()}: {v}")
            y -= 16

        y -= 12
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "Regional Breakdown")
        y -= 20
        c.setFont("Helvetica", 10)
        for row in regional[:12]:
            c.drawString(
                60,
                y,
                f"{row.get('region')}: Orders={row.get('orders')}, Revenue=${row.get('revenue', 0):,.2f}, Profit=${row.get('profit', 0):,.2f}",
            )
            y -= 16
        c.save()

    def create_schedule(
        self,
        session: Session,
        *,
        tenant_id: str,
        report_id: str,
        cron_expression: str,
        recipients: list[str],
    ) -> ScheduledReport:
        """Create a recurring report delivery schedule."""
        report = session.scalar(
            select(ReportDefinition).where(
                ReportDefinition.id == report_id, ReportDefinition.tenant_id == tenant_id
            )
        )
        if report is None:
            raise NotFoundError(f"Report '{report_id}' not found.")
        sched = ScheduledReport(
            tenant_id=tenant_id,
            report_id=report_id,
            cron_expression=cron_expression,
            recipients_json=recipients,
        )
        session.add(sched)
        session.flush()
        return sched

    def list_reports(self, session: Session, tenant_id: str) -> list[ReportDefinition]:
        """List generated reports for a tenant."""
        return list(
            session.scalars(
                select(ReportDefinition)
                .where(ReportDefinition.tenant_id == tenant_id)
                .order_by(ReportDefinition.created_at.desc())
            ).all()
        )
