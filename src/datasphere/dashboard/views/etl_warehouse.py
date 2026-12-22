"""ETL Pipeline Management and OLAP Data Warehouse Explorer view."""

import pandas as pd
import streamlit as st

from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import render_page_banner
from datasphere.etl.pipeline import EtlPipelineService
from datasphere.etl.warehouse import WarehouseService


def render_etl_warehouse_view(
    bridge: DashboardDataBridge, tenant_id: str, workspace_id: str
) -> None:
    """Render ETL pipeline runner and OLAP star-schema explorer."""
    st.markdown(
        render_page_banner(
            "ETL Pipelines & Data Warehouse",
            "Configure local ETL pipelines and slice-and-dice warehouse star-schema dimensions.",
        ),
        unsafe_allow_html=True,
    )

    tab1, tab2 = st.tabs(["OLAP Cube Explorer", "ETL Pipelines"])
    with tab1:
        dims = st.multiselect(
            "Group By Dimensions",
            ["region", "category", "customer_segment", "channel", "product_name"],
            default=["region", "category"],
        )
        if dims:
            with bridge.db.session_scope() as session:
                rows = WarehouseService.olap_rollup(session, tenant_id, dimensions=dims)
                st.dataframe(pd.DataFrame(rows), use_container_width=True)

    with tab2:
        pipe_name = st.text_input("New Pipeline Name", "Nightly Sales Warehouse Sync")
        if st.button("Create Pipeline"):
            with bridge.db.session_scope() as session:
                p = EtlPipelineService().create_pipeline(
                    session,
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    name=pipe_name,
                    target_table="dw_fact_sales",
                )
                st.success(f"Created pipeline '{p.name}'")

        with bridge.db.session_scope() as session:
            pipes = EtlPipelineService().list_pipelines(session, tenant_id)
            if pipes:
                st.table(
                    [
                        {"Name": p.name, "Target": p.target_table, "Status": p.last_status}
                        for p in pipes
                    ]
                )
