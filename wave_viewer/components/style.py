"""Colours and chart defaults shared by every plot. The page itself is assets/style.css."""

INK = "#191919"
MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

# One colour per quantity, the same in every chart
ENERGY = "#00b894"
FIRST = "#257de0"    # α₁, r₁ and everything calculated from them
SECOND = "#f47230"   # α₂, r₂ and everything calculated from them

FONT = dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=12, color=MUTED)

# Bins with less than this share of the peak energy are drawn faded: the buoy still
# reports a direction there, but it is mostly noise
QUIET_SHARE = 0.01


def dot(colour):
    """A coloured dot for a chart title, in place of a legend."""
    return f"<span style='color:{colour}'>●</span>"


def fade_quiet_bins(energy_density):
    """Marker opacity for each bin: solid where there is energy, faded where there is not."""
    quiet = energy_density.fillna(0) < QUIET_SHARE * energy_density.max()
    return [0.25 if q else 1.0 for q in quiet]


def style_axes(fig):
    """The look shared by the charts with a frequency axis."""
    fig.update_layout(
        template="none",
        font=FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        hovermode="x unified",
        hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=INK)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=AXIS, range=[0.02, 0.5],
                     hoverformat=".4f", unifiedhovertitle_text="%{x} Hz")
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=False)
    # chart titles sit at the left edge of their chart
    for title, axis in zip(fig.layout.annotations, fig.select_xaxes()):
        title.update(x=axis.domain[0], xanchor="left", font=dict(size=12, color=INK))


def mark_frequency(fig, freq):
    """Dashed line through every chart at the selected frequency."""
    fig.add_vline(x=freq, line=dict(color=MUTED, width=1.5, dash="6px,4px"), layer="below")
