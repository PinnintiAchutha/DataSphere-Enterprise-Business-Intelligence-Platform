"""Reporting, Governance, Audit Logs, and Multi-Tenant Administration view."""

from pathlib import Path

import streamlit as st

from datasphere.admin.service import AdminService
from datasphere.audit.service import AuditService
from datasphere.core.constants import ReportFormat
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.reporting import ReportingService


def render_governance_admin_view(
    bridge: DashboardDataBridge, tenant_id: str, workspace_id: str
) -> None:
    """Render Report Center, Audit Trail, and System Diagnostics."""
    st.markdown(
        render_page_banner(
            "Reports, Governance & Administration",
            "Generate PDF/Excel reports, inspect compliance audit logs, and monitor platform health.",
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["Report Center", "Audit Logs", "System Diagnostics"])
    with tab1:
        rep_name = st.text_input("Report Title", "Executive Performance Summary")
        rep_fmt = st.selectbox("Format", [f.value for f in ReportFormat])
        if st.button("Generate Report", type="primary"):
            with bridge.db.session_scope() as session:
                rep = ReportingService().generate_executive_report(
                    session,
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    name=rep_name,
                    export_format=ReportFormat(rep_fmt),
                )
                st.success(f"Generated report: `{rep.file_path}`")
                data = Path(rep.file_path).read_bytes()
                st.download_button("Download Report", data=data, file_name=f"{rep.name}.{rep.export_format}")

    with tab2:
        with bridge.db.session_scope() as session:
            logs = AuditService().query_logs(session, tenant_id, limit=50)
            st.dataframe(
                [
                    {
                        "Timestamp": entry.created_at.isoformat(),
                        "Actor": entry.actor_email,
                        "Action": entry.action,
                        "Resource": entry.resource_type,
                    }
                    for entry in logs
                ],
                use_container_width=True,
            )

    with tab3:
        with bridge.db.session_scope() as session:
            diag = AdminService().get_platform_diagnostics(session)
            st.json(diag)
