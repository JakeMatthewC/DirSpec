import pandas as pd
import plotly.graph_objects as go

from components.style import AXIS, FIRST, FONT, INK, SECOND


def _hover(row):
    lines = [
        f"<b>{row['name']}</b>",
        f"Station: {row['station_id']}",
        f"Record: {row['timestamp']:%Y-%m-%d %H:%M} UTC",
        f"Position: {row['lat']:.3f}, {row['lon']:.3f}",
        f"Deployment: {row['deployment_id']} "
        f"({row['start_time']:%Y-%m-%d} to {row['end_time']:%Y-%m-%d})",
    ]
    if pd.notna(row["depth"]):
        lines.append(f"Depth: {row['depth']:g} m")
    if row["is_storm"]:
        lines.append(f"Storm nearby: {row['storm_name'] or 'unnamed'}")
    lines.append(f"Project: {row['project']}")
    return "<br>".join(lines)


def build_map(buoys=None, selected_buoy=None):
    """Map of the buoys in `buoys`, one row each, with the selected one in orange."""
    if buoys is None:
        buoys = pd.DataFrame(columns=["buoy_id", "lat", "lon"])
    selected = buoys["buoy_id"] == selected_buoy

    fig = go.Figure(go.Scattermap(
        lat=buoys["lat"].tolist(),
        lon=buoys["lon"].tolist(),
        mode="markers",
        marker=dict(
            size=[18 if s else 12 for s in selected],
            color=[SECOND if s else FIRST for s in selected],
        ),
        customdata=buoys["buoy_id"].tolist(),
        hovertext=[_hover(row) for _, row in buoys.iterrows()],
        hoverinfo="text",
    ))
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        hoverlabel=dict(bgcolor="white", bordercolor=AXIS, align="left",
                        font=dict(family=FONT["family"], color=INK)),
        map=dict(style="carto-positron", zoom=2, center={"lat": 30, "lon": -70}),
        autosize=True,
        showlegend=False,
        # keeps the zoom and position when the buoys change
        uirevision="constant",
    )
    return fig
