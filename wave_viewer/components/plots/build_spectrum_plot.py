import plotly.graph_objects as go
from plotly.subplots import make_subplots

from components.style import (ENERGY, FIRST, SECOND, dot, fade_quiet_bins, mark_frequency,
                              style_axes)

COMPASS = {0: "N", 90: "E", 180: "S", 270: "W", 360: "N"}


def build_spec_plot(df, selected_freq):
    """The measured values against frequency: energy, then direction, then r."""
    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.1, row_heights=[1.3, 1, 1],
        subplot_titles=("Energy density E(f), m²/Hz",
                        f"Direction waves come from: {dot(FIRST)} α₁  {dot(SECOND)} α₂",
                        f"How tightly directions cluster (1 = narrow): {dot(FIRST)} r₁  {dot(SECOND)} r₂"))

    fig.add_trace(go.Scatter(
        x=df["frequency"], y=df["energy_density"], name="E(f)", mode="lines+markers",
        line=dict(color=ENERGY, width=2), marker=dict(size=4),
        fill="tozeroy", fillcolor="rgba(0,184,148,0.10)",
        customdata=1 / df["frequency"],
        hovertemplate="E = %{y:.3g} m²/Hz<br>period %{customdata:.1f} s<extra></extra>",
    ), row=1, col=1)

    opacity = fade_quiet_bins(df["energy_density"])
    for column, name, colour, row, unit in (
            ("alpha1", "α₁", FIRST, 2, "°"), ("alpha2", "α₂", SECOND, 2, "°"),
            ("r1", "r₁", FIRST, 3, ""), ("r2", "r₂", SECOND, 3, "")):
        fig.add_trace(go.Scatter(
            x=df["frequency"], y=df[column], name=name,
            # directions wrap at north, and a line would jump across the whole chart there
            mode="markers" if row == 2 else "lines+markers",
            line=dict(color=colour, width=2),
            marker=dict(size=7 if row == 2 else 6, opacity=opacity),
            hovertemplate=f"{name} = %{{y:{'.0f' if unit else '.2f'}}}{unit}<extra></extra>",
        ), row=row, col=1)

    style_axes(fig)
    fig.update_yaxes(rangemode="tozero", nticks=4, row=1)
    fig.update_yaxes(range=[-10, 370], tickvals=list(COMPASS), ticktext=list(COMPASS.values()),
                     row=2)
    fig.update_yaxes(range=[0, 1.05], tickvals=[0, 0.5, 1], row=3)
    fig.update_xaxes(title_text="Frequency (Hz)", row=3)
    fig.update_layout(margin=dict(t=24, b=40, l=44, r=16))
    if selected_freq is not None:
        mark_frequency(fig, selected_freq)
    return fig
