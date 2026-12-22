"""Tests for ReportingService across PDF, Excel, CSV, JSON, HTML, and schedules."""

from pathlib import Path

from datasphere.core.config import Settings
from datasphere.core.constants import ReportFormat
from datasphere.database.seed import seed_database
from datasphere.database.session import DatabaseManager
from datasphere.reporting import ReportingService


def test_report_generation_all_formats_and_schedule(test_settings: Settings) -> None:
    """ReportingService should generate PDF, Excel, CSV, JSON, HTML reports and schedules."""
    db = DatabaseManager(test_settings)
    db.create_all()
    svc = ReportingService(test_settings)

    with db.session_scope() as session:
        seed = seed_database(session)
        tid = seed["tenant_id"]
        wid = seed["workspace_id"]

        for fmt in (
            ReportFormat.PDF,
            ReportFormat.EXCEL,
            ReportFormat.CSV,
            ReportFormat.JSON,
            ReportFormat.HTML,
        ):
            rep = svc.generate_executive_report(
                session,
                tenant_id=tid,
                workspace_id=wid,
                name=f"Monthly Exec {fmt.value.upper()}",
                export_format=fmt,
            )
            assert Path(rep.file_path).exists()
            assert Path(rep.file_path).stat().st_size > 0

        reports = svc.list_reports(session, tid)
        assert len(reports) == 5

        sched = svc.create_schedule(
            session,
            tenant_id=tid,
            report_id=reports[0].id,
            cron_expression="0 9 * * 1",
            recipients=["exec@datasphere.io"],
        )
        assert sched.is_active is True
