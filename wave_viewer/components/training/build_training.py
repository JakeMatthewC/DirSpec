"""The training values view: single numbers, charts and a table for one record."""
import pandas as pd
import plotly.graph_objects as go
from dash import html
from plotly.subplots import make_subplots

from components.style import FIRST, SECOND, fade_quiet_bins, mark_frequency, style_axes
from utils.format import bearing, number, text

# column, heading, digits. The same list makes the table and the CSV file.
MEASURED = [
    ("frequency", "f (Hz)", 4), ("energy_density", "E (m²/Hz)", 3),
    ("alpha1", "α₁ (°)", 0), ("alpha2", "α₂ (°)", 0), ("r1", "r₁", 2), ("r2", "r₂", 2),
]
CALCULATED = [
    ("energy_share", "Energy share", 3),
    ("spread1", "σ₁ (°)", 1), ("spread2", "σ₂ (°)", 1),
    ("cos_alpha1", "cos α₁", 2), ("sin_alpha1", "sin α₁", 2),
    ("cos_2alpha2", "cos 2α₂", 2), ("sin_2alpha2", "sin 2α₂", 2),
    ("a1", "a₁", 2), ("b1", "b₁", 2), ("a2", "a₂", 2), ("b2", "b₂", 2),
]


def build_summary(record, whole):
    """Single numbers for the whole record."""
    items = [
        ("Spread at the peak", number(whole["peak_spread"], 0, "°"),
         f"σ₁ at {number(whole['peak_frequency'], 4, ' Hz')}"),
        ("Spread of the whole sea", number(whole["total_spread"], 0, "°"),
         "σ₁ of all frequencies together"),
        ("Mean direction", bearing(whole["mean_direction"]), "α₁ weighted by energy"),
        ("Concentration", number(record["dir_concentration_r"], 2),
         "1 when all frequencies agree"),
        ("Sea and swell angle", number(record["sea_swell_sep_deg"], 0, "°"),
         "below and above the peak"),
        ("Sea state label", text(record["modality_boot"]),
         "from the two values before it"),
    ]
    return [html.Div(className="tile", children=[
        html.Div(label, className="tile-label"),
        html.Div(value, className="tile-value"),
        html.Div(detail, className="tile-detail"),
    ]) for label, value, detail in items]


def build_training_plot(df, selected_freq):
    """Calculated values against frequency: first harmonic left, second harmonic right."""
    charts = [
        # row, col, colour, title, lines
        (1, 1, FIRST, "Spread σ₁, degrees", [("spread1", "σ₁")]),
        (1, 2, SECOND, "Spread σ₂, degrees", [("spread2", "σ₂")]),
        (2, 1, FIRST, "Direction: cos α₁ (filled), sin α₁ (open)",
         [("cos_alpha1", "cos α₁"), ("sin_alpha1", "sin α₁")]),
        (2, 2, SECOND, "Direction: cos 2α₂ (filled), sin 2α₂ (open)",
         [("cos_2alpha2", "cos 2α₂"), ("sin_2alpha2", "sin 2α₂")]),
        (3, 1, FIRST, "Direction and r together: a₁ (filled), b₁ (open)",
         [("a1", "a₁"), ("b1", "b₁")]),
        (3, 2, SECOND, "Direction and r together: a₂ (filled), b₂ (open)",
         [("a2", "a₂"), ("b2", "b₂")]),
    ]
    fig = make_subplots(rows=3, cols=2, shared_xaxes=True, vertical_spacing=0.09,
                        horizontal_spacing=0.06, subplot_titles=[c[3] for c in charts])
    opacity = fade_quiet_bins(df["energy_density"])
    for row, col, colour, _, lines in charts:
        for i, (column, name) in enumerate(lines):
            fig.add_trace(go.Scatter(
                x=df["frequency"], y=df[column], name=name, mode="lines+markers",
                line=dict(color=colour, width=2, dash="dot" if i else "solid"),
                marker=dict(size=6, opacity=opacity, color="white" if i else colour,
                            line=dict(color=colour, width=1.5)),
                hovertemplate=f"{name} = %{{y:{'.1f' if row == 1 else '.2f'}}}"
                              f"{'°' if row == 1 else ''}<extra></extra>",
            ), row=row, col=col)

    style_axes(fig)
    fig.update_yaxes(range=[0, 85], tickvals=[0, 20, 40, 60, 80], row=1)
    for row in (2, 3):
        fig.update_yaxes(range=[-1.1, 1.1], tickvals=[-1, 0, 1], row=row)
    fig.update_xaxes(title_text="Frequency (Hz)", row=3)
    fig.update_layout(margin=dict(t=24, b=40, l=36, r=12))
    if selected_freq is not None:
        mark_frequency(fig, selected_freq)
    return fig


def build_table(df, selected_freq):
    """Every value behind the charts, measured and calculated, one row per frequency."""
    columns = MEASURED + CALCULATED
    body = []
    for _, row in df.iterrows():
        body.append(html.Tr(
            [html.Td(number(row[name], digits)) for name, _, digits in columns],
            className="selected" if row["frequency"] == selected_freq else None))
    return html.Table([
        html.Thead([
            html.Tr([html.Th("Measured", colSpan=len(MEASURED)),
                     html.Th("Calculated", colSpan=len(CALCULATED), className="calculated")]),
            html.Tr([html.Th(label) for _, label, _ in columns]),
        ]),
        html.Tbody(body),
    ])


def build_csv(record, df):
    """The table at full precision, with the station and time on every row."""
    columns = [name for name, _, _ in MEASURED + CALCULATED]
    out = df[columns].copy()
    out.insert(0, "station_id", record["station_id"])
    out.insert(1, "timestamp", pd.Timestamp(record["timestamp"]).isoformat())
    return out
