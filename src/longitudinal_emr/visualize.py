"""Interactive Plotly visualisation of a single patient's timeline."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

_COLOR_MAP = {
    "encounter": "#1f77b4",
    "diagnosis": "#d62728",
    "lab": "#2ca02c",
    "medication": "#9467bd",
    "procedure": "#ff7f0e",
    "observation": "#17becf",
    "note": "#7f7f7f",
}


def plot_patient_timeline(
    events: pd.DataFrame,
    patient_id: str,
    show_labs: list | None = None,
    show_encounters: bool = True,
    group_by: str = "event_type",
) -> go.Figure:
    """Build an interactive scatter/timeline chart for a single patient."""
    patient_events = events[events["patient_id"] == str(patient_id)].copy()
    patient_events = patient_events.sort_values("event_time")

    if not show_encounters:
        patient_events = patient_events[patient_events["event_type"] != "encounter"]

    fig = px.scatter(
        patient_events,
        x="event_time",
        y=group_by,
        color="event_type",
        color_discrete_map=_COLOR_MAP,
        hover_data=["concept_name", "value_num", "unit", "value_text", "source_table"],
        title=f"Patient timeline: {patient_id}",
    )
    fig.update_traces(marker=dict(size=10, line=dict(width=1, color="white")))
    fig.update_layout(
        xaxis_title="Date",
        yaxis_title=group_by,
        legend_title="Event type",
        height=500,
    )

    if show_labs:
        labs = patient_events[
            (patient_events["event_type"] == "lab")
            & (patient_events["concept_name"].isin(show_labs))
        ]
        for test_name in show_labs:
            series = labs[labs["concept_name"] == test_name]
            if series.empty:
                continue
            fig.add_trace(
                go.Scatter(
                    x=series["event_time"],
                    y=[test_name] * len(series),
                    mode="lines",
                    line=dict(dash="dot"),
                    name=f"{test_name} trend",
                    showlegend=False,
                )
            )

    return fig
