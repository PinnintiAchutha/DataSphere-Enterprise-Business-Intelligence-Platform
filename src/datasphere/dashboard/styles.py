"""Enterprise CSS/HTML styling and reusable layout helpers for Streamlit."""

ENTERPRISE_CSS = """
<style>
    .datasphere-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        color: #F8FAFC;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.15);
    }
    .datasphere-header h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .datasphere-header p {
        margin: 0.35rem 0 0 0;
        color: #CBD5E1;
        font-size: 0.95rem;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #2563EB;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    }
    .kpi-card-label {
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        color: #64748B;
        letter-spacing: 0.04em;
    }
    .kpi-card-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 0.25rem;
    }
    .kpi-card-delta {
        font-size: 0.82rem;
        color: #10B981;
        font-weight: 600;
        margin-top: 0.2rem;
    }
    .status-badge {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-ok { background: #DCFCE7; color: #166534; }
    .badge-warn { background: #FEF3C7; color: #92400E; }
    .badge-crit { background: #FEE2E2; color: #991B1B; }
</style>
"""


def render_page_banner(title: str, subtitle: str) -> str:
    """Return HTML markup for an enterprise page header banner."""
    return (
        f'<div class="datasphere-header">'
        f"<h1>{title}</h1>"
        f"<p>{subtitle}</p>"
        f"</div>"
    )


def render_kpi_card_html(label: str, value: str, delta: str = "") -> str:
    """Return HTML markup for a styled KPI summary card."""
    delta_html = f'<div class="kpi-card-delta">{delta}</div>' if delta else ""
    return (
        f'<div class="kpi-card">'
        f'<div class="kpi-card-label">{label}</div>'
        f'<div class="kpi-card-value">{value}</div>'
        f"{delta_html}"
        f"</div>"
    )
