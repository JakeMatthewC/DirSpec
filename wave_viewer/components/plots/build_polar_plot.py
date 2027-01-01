import numpy as np
import plotly.graph_objects as go

from components.style import AXIS, ENERGY, FIRST, FONT, GRID, INK, SECOND

_CARDINALS = {0: "N", 45: "NE", 90: "E", 135: "SE",
              180: "S", 225: "SW", 270: "W", 315: "NW"}


def build_polar_plot(df, alpha1, alpha2):
    """Polar plot of the directional spreading D(theta) for one frequency bin.

    df             : columns 'direction' (compass degrees, waves FROM) and
                     'spreading' (D, units 1/radian)
    alpha1, alpha2 : the two measured directions of this bin, compass degrees
    """
    d = df.dropna(subset=["spreading"]).sort_values("direction")
    theta = d["direction"].to_numpy(dtype=float)
    r = d["spreading"].to_numpy(dtype=float)

    # the bins stop short of 360, so close the curve at north by hand
    theta_closed = np.append(theta, theta[0] + 360.0)
    r_closed = np.append(r, r[0])
    radial_limit = float(r.max()) * 1.15

    fig = go.Figure()
    # α₁ is a bearing, so it is one spoke. α₂ means the same thing 180° apart, so it is
    # a line through the centre.
    fig.add_trace(go.Scatterpolar(
        r=[0, radial_limit], theta=[alpha1, alpha1], mode="lines",
        line=dict(color=FIRST, width=2), name=f"α₁ {alpha1:.0f}°",
        hovertemplate=f"α₁ = {alpha1:.0f}°, the mean direction<extra></extra>",
    ))
    fig.add_trace(go.Scatterpolar(
        r=[radial_limit, 0, radial_limit], theta=[alpha2, alpha2, alpha2 + 180], mode="lines",
        line=dict(color=SECOND, width=2, dash="dot"), name=f"α₂ {alpha2:.0f}°",
        hovertemplate=f"α₂ = {alpha2:.0f}° or {(alpha2 + 180) % 360:.0f}°<extra></extra>",
    ))

    # last, so the curve is drawn over the two lines
    fig.add_trace(go.Scatterpolar(
        r=r_closed,
        theta=theta_closed,
        mode="lines",
        line=dict(color=ENERGY, width=2),
        fill="toself",
        fillcolor="rgba(0,184,148,0.18)",
        name="D(θ)",
        hovertemplate="from %{theta:.0f}°<br>D = %{r:.3f} per radian<extra></extra>",
    ))

    tickvals = list(_CARDINALS)
    fig.update_layout(
        template="none",
        font=FONT,
        paper_bgcolor="rgba(0,0,0,0)",
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            angularaxis=dict(
                direction="clockwise",
                rotation=90,
                tickvals=tickvals,
                ticktext=[_CARDINALS[t] for t in tickvals],
                gridcolor=GRID,
                linecolor=AXIS,
                ticks="",
            ),
            radialaxis=dict(
                # the shape is what matters here, and the values are on hover
                showticklabels=False,
                nticks=4,
                ticks="",
                showline=False,
                gridcolor=GRID,
                range=[0, radial_limit],
            ),
        ),
        hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=INK)),
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.08, yanchor="top",
                    font=dict(color=INK), itemclick=False, itemdoubleclick=False),
        margin=dict(l=30, r=30, t=24, b=36),
    )
    return fig
