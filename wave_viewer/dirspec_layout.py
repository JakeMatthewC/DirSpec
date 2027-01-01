"""The page: a bar of controls on top, one of two views below it, the sidebar at the right.

Colours, sizes and spacing are in assets/style.css, which Dash loads by itself.
"""
import pandas as pd
from dash import dcc, html

import data.query as dq
from components.empty_figs import empty_fig
from components.map.map_fig import build_map

NO_TOOLBAR = {"displayModeBar": False}


def date_picker():
    first, last = dq.get_data_range()
    if pd.isna(last):
        first = last = None
    else:
        first, last = first.date(), last.date()
    return dcc.DatePickerSingle(
        id="date-picker",
        min_date_allowed=first,
        max_date_allowed=last,
        date=last,
        display_format="YYYY-MM-DD"
    )


def header():
    return html.Header([
        html.H1("DirSpec"),
        html.Div([html.Label("Date (UTC)"), date_picker()], className="control"),
        html.Div([
            html.Label("Time (UTC)"),
            dcc.Dropdown(id="time-dropdown", placeholder="Select time", clearable=False,
                         searchable=False),
        ], className="control time"),
        html.Div([
            html.Label("Buoy"),
            dcc.Dropdown(id="buoy-dropdown", placeholder="Select buoy", clearable=False),
        ], className="control buoy"),
        dcc.RadioItems(
            id="view", className="switch", value="map", inline=True,
            options=[{"label": "Map and spectrum", "value": "map"},
                     {"label": "Training values", "value": "training"}],
        ),
    ])


def map_view():
    return html.Div(id="map-view", children=[
        html.Div(className="card map", children=[
            dcc.Graph(id="buoy-map", figure=build_map(), config=NO_TOOLBAR, responsive=True),
            html.Div(id="map-status"),
        ]),
        html.Div(className="card", children=[
            html.Div("Click a frequency to see its directions", className="card-heading"),
            dcc.Graph(id="spectrum-plot", figure=empty_fig(""), config=NO_TOOLBAR,
                      responsive=True),
        ]),
        html.Div(className="card", children=[
            html.Div(className="card-heading", children=[
                html.Span(id="polar-heading"),
                html.Button("Go to peak", id="follow-peak"),
            ]),
            dcc.Graph(id="polar-plot", figure=empty_fig(""), config=NO_TOOLBAR,
                      responsive=True),
        ]),
    ])


def training_view():
    return html.Div(id="training-view", hidden=True, children=[
        html.Div(id="training-summary", className="tiles"),
        html.Div(className="card", children=[
            html.Div("Calculated from the measured values at each frequency. Faded points have "
                     "under 1% of the peak energy, so their direction is mostly noise.",
                     className="card-heading"),
            dcc.Graph(id="training-plot", figure=empty_fig(""), config=NO_TOOLBAR,
                      responsive=True, style={"height": "540px"}),
        ]),
        html.Div(className="card", children=[
            html.Div(className="card-heading", children=[
                html.Span("All values by frequency"),
                html.Button("Download CSV", id="download-csv", disabled=True),
            ]),
            html.Div(id="training-table"),
        ]),
        dcc.Download(id="csv-file"),
    ])


# A function, so Dash calls it on each page load and newly loaded data shows up on refresh
def layout():
    return html.Div(id="page", children=[
        dcc.Store(id="stored-timestep"),
        dcc.Store(id="stored-freq"),
        header(),
        html.Main([map_view(), training_view()]),
        html.Aside(html.Div(id="station-info")),
    ])
