"""Dataset Management, Profiling, Cleaning, Versioning, and Export view."""

import streamlit as st

from datasphere.core.constants import DatasetFormat
from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.datasets.service import DatasetService
from datasphere.processing.cleaning import DataCleaner
from datasphere.quality.profiler import DataQualityMonitor


def render_datasets_studio_view(
    bridge: DashboardDataBridge, tenant_id: str, workspace_id: str
) -> None:
    """Render local dataset upload, preview, quality profiling, cleaning, and export."""
    st.markdown(
        render_page_banner(
            "Dataset Management Studio",
            "Upload CSV, Excel, JSON, or XML datasets, inspect quality, clean, version, and export.",
        ),
        unsafe_allow_html=True,
    )

    svc = DatasetService()
    uploaded = st.file_uploader("Upload Dataset", type=["csv", "xlsx", "json", "xml"])
    if uploaded is not None and st.button("Ingest Uploaded Dataset", type="primary"):
        with bridge.db.session_scope() as session:
            ds = svc.ingest_uploaded_bytes(
                session,
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                owner_id=None,
                filename=uploaded.name,
                content=uploaded.getvalue(),
            )
            st.success(f"Ingested '{ds.name}' ({ds.row_count} rows, {ds.column_count} cols)")

    with bridge.db.session_scope() as session:
        datasets = svc.list_datasets(session, tenant_id)
        if not datasets:
            st.info("No uploaded datasets yet. Upload a file above to manage versions and quality.")
            return

        selected_name = st.selectbox("Select Dataset", [d.name for d in datasets])
        ds = next(d for d in datasets if d.name == selected_name)
        df = svc.load_dataframe(session, tenant_id, ds.id)

        selected_cols = st.multiselect(
            "Select Columns to Preview",
            list(df.columns),
            default=list(df.columns)[:8],
        )
        if selected_cols:
            st.dataframe(df[selected_cols].head(50), use_container_width=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Run Quality Profile"):
                prof = DataQualityMonitor.profile_dataframe(df)
                st.metric("Overall Quality Score", f"{prof['overall_score']}%")
                st.json(prof)
        with c2:
            if st.button("Auto-Clean & Save Version"):
                cleaned, report = DataCleaner.clean_standard(df)
                ver = svc.save_new_version(
                    session,
                    tenant_id=tenant_id,
                    dataset_id=ds.id,
                    df=cleaned,
                    change_summary="Cleaned via Dataset Studio",
                )
                st.success(
                    f"Saved v{ver.version_number} (removed {report.duplicates_removed} dups, filled {report.missing_values_filled} nulls)"
                )
        with c3:
            fmt = st.selectbox("Export Format", [f.value for f in DatasetFormat if f != DatasetFormat.SQLITE])
            if st.button("Export Dataset"):
                out = svc.export_dataset(session, tenant_id, ds.id, DatasetFormat(fmt))
                st.success(f"Exported to `{out}`")
