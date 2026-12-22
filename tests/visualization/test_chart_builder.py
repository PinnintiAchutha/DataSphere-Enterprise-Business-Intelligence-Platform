"""Tests for ChartBuilder across all supported Plotly chart types."""

import pytest

from datasphere.core.constants import ChartType
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.visualization import ChartBuilder


@pytest.mark.parametrize(
    "chart_type",
    [
        ChartType.LINE,
        ChartType.BAR,
        ChartType.AREA,
        ChartType.PIE,
        ChartType.DONUT,
        ChartType.SCATTER,
        ChartType.BOX,
        ChartType.HISTOGRAM,
        ChartType.FUNNEL,
        ChartType.TREEMAP,
        ChartType.HEATMAP,
        ChartType.WATERFALL,
        ChartType.GAUGE,
    ],
)
def test_chart_builder_all_types(chart_type: ChartType) -> None:
    """ChartBuilder should construct valid Plotly figures for every ChartType."""
    df = SampleDatasetGenerator.generate_sales_dataset(rows=30)
    agg = df.groupby("region", as_index=False).agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
    fig = ChartBuilder.build_chart(
        agg,
        chart_type=chart_type,
        x="region",
        y="revenue",
        title=f"Test {chart_type.value}",
    )
    assert len(fig.data) >= 1
    assert fig.layout.title.text == f"Test {chart_type.value}"
