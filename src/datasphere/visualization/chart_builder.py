"""Interactive Plotly Chart Builder for DataSphere BI dashboards."""

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from datasphere.core.constants import ChartType
from datasphere.core.exceptions import ValidationError

ENTERPRISE_PALETTE = [
    "#2563EB",
    "#0EA5E9",
    "#10B981",
    "#F59E0B",
    "#8B5CF6",
    "#EC4899",
    "#14B8A6",
    "#F97316",
]


class ChartBuilder:
    """Builds interactive, theme-consistent Plotly figures from DataFrames."""

    @classmethod
    def build_chart(
        cls,
        df: pd.DataFrame,
        *,
        chart_type: ChartType | str,
        x: str | None = None,
        y: str | None = None,
        color: str | None = None,
        title: str = "",
        template: str = "plotly_white",
    ) -> go.Figure:
        """Construct a Plotly Figure for any supported ChartType."""
        ctype = ChartType(chart_type) if isinstance(chart_type, str) else chart_type

        if ctype == ChartType.LINE:
            fig = px.line(df, x=x, y=y, color=color, title=title, markers=True, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.BAR:
            fig = px.bar(df, x=x, y=y, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.AREA:
            fig = px.area(df, x=x, y=y, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype in (ChartType.PIE, ChartType.DONUT):
            hole = 0.45 if ctype == ChartType.DONUT else 0.0
            fig = px.pie(df, names=x, values=y, title=title, hole=hole, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.SCATTER:
            fig = px.scatter(df, x=x, y=y, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.BOX:
            fig = px.box(df, x=x, y=y, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.HISTOGRAM:
            fig = px.histogram(df, x=x, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.FUNNEL:
            fig = px.funnel(df, x=y, y=x, color=color, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.TREEMAP:
            path = [c for c in (color, x) if c]
            fig = px.treemap(df, path=path or [df.columns[0]], values=y, title=title, color_discrete_sequence=ENTERPRISE_PALETTE)
        elif ctype == ChartType.HEATMAP:
            corr = df.select_dtypes(include="number").corr().round(2)
            fig = px.imshow(corr, text_auto=True, title=title or "Correlation Heatmap", color_continuous_scale="Blues")
        elif ctype == ChartType.WATERFALL:
            if not x or not y:
                raise ValidationError("Waterfall chart requires x and y columns.")
            fig = go.Figure(
                go.Waterfall(
                    x=df[x].tolist(),
                    y=df[y].tolist(),
                    connector={"line": {"color": "#94A3B8"}},
                )
            )
            fig.update_layout(title=title)
        elif ctype == ChartType.GAUGE:
            value = float(df[y].iloc[0]) if (y and not df.empty) else 0.0
            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=value,
                    title={"text": title},
                    gauge={"bar": {"color": "#2563EB"}},
                )
            )
        else:
            raise ValidationError(f"Unsupported chart type '{ctype}'.")

        fig.update_layout(
            title=title if title else None,
            template=template,
            margin={"l": 24, "r": 24, "t": 48, "b": 24},
            legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        )
        return fig

    @classmethod
    def to_json_spec(cls, df: pd.DataFrame, **kwargs: Any) -> dict[str, Any]:
        """Build a chart and return its Plotly JSON dict representation."""
        fig = cls.build_chart(df, **kwargs)
        return fig.to_plotly_json()
