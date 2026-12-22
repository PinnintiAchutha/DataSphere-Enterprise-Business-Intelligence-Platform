"""Main Streamlit Enterprise BI Application entrypoint for DataSphere."""

import streamlit as st

from datasphere.dashboard.data_bridge import DashboardDataBridge
from datasphere.dashboard.styles import ENTERPRISE_CSS
from datasphere.dashboard.views.bi_studio import render_bi_studio_view
from datasphere.dashboard.views.customers_marketing import render_customers_marketing_view
from datasphere.dashboard.views.datasets_studio import render_datasets_studio_view
from datasphere.dashboard.views.etl_warehouse import render_etl_warehouse_view
from datasphere.dashboard.views.executive import render_executive_view
from datasphere.dashboard.views.governance_admin import render_governance_admin_view
from datasphere.dashboard.views.inventory_employees import render_inventory_employees_view
from datasphere.dashboard.views.ml_lab import render_ml_lab_view
from datasphere.dashboard.views.sales_finance import render_sales_finance_view


def main() -> None:
    """Run the DataSphere Enterprise BI Streamlit application."""
    st.set_page_config(
        page_title="DataSphere Enterprise BI",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)

    bridge = DashboardDataBridge()
    ctx = bridge.get_default_context()
    tenant_id = ctx["tenant_id"]
    workspace_id = ctx["workspace_id"]

    with st.sidebar:
        st.title("DataSphere BI")
        st.caption(f"Tenant: {ctx['tenant_name']}")
        st.caption("Local Mode • Zero External API Keys")
        page = st.radio(
            "Navigation",
            [
                "Executive Overview",
                "Sales & Financials",
                "Customers & Marketing",
                "Inventory & Workforce",
                "Datasets Studio",
                "ETL & Warehouse",
                "BI Query & Charts",
                "ML & Forecasting",
                "Reports & Admin",
            ],
        )

    if page == "Executive Overview":
        render_executive_view(bridge, tenant_id)
    elif page == "Sales & Financials":
        render_sales_finance_view(bridge, tenant_id)
    elif page == "Customers & Marketing":
        render_customers_marketing_view()
    elif page == "Inventory & Workforce":
        render_inventory_employees_view()
    elif page == "Datasets Studio":
        render_datasets_studio_view(bridge, tenant_id, workspace_id)
    elif page == "ETL & Warehouse":
        render_etl_warehouse_view(bridge, tenant_id, workspace_id)
    elif page == "BI Query & Charts":
        render_bi_studio_view(bridge, tenant_id)
    elif page == "ML & Forecasting":
        render_ml_lab_view(bridge, tenant_id)
    elif page == "Reports & Admin":
        render_governance_admin_view(bridge, tenant_id, workspace_id)


if __name__ == "__main__":
    main()
