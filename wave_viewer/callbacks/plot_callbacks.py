import pandas as pd
from dash import Input, Output, State, ctx, dcc, html
from dash.exceptions import PreventUpdate

import config.config as c
import data.query as dq
import utils.utils as u
from components.empty_figs import empty_fig
from components.plots.build_polar_plot import build_polar_plot
from components.plots.build_spectrum_plot import build_spec_plot
from components.sidebar.build_sidebar import build_sidebar
from components.training.build_training import (build_csv, build_summary, build_table,
                                                build_training_plot)
from utils.format import bearing, number
from utils.training_values import peak_bin, per_frequency, whole_record

NO_BUOY = "Choose a buoy on the map or in the list."
NO_RECORD = "This buoy has no data at this time."


def selected_row(df, clicked_freq):
    """Index label of the bin to show: the one clicked, otherwise the energy peak."""
    if clicked_freq is not None:
        match = df.index[(df["frequency"] - clicked_freq).abs() < 1e-6]
        if len(match):
            return match[0]
    return peak_bin(df)


def polar_panel(df, row_label):
    """The polar plot for one bin, and the line of text above it."""
    if row_label is None:
        return empty_fig("No wave energy in this record."), "Directional distribution"

    row = df.loc[row_label]
    heading = [
        html.Strong(f"{row['frequency']:.4f} Hz · {1 / row['frequency']:.1f} s"),
        f" · E = {number(row['energy_density'], 2)} m²/Hz",
    ]
    D = u.reconstrust_directional_spectrum(
        alpha1=row["alpha1"], alpha2=row["alpha2"], r1=row["r1"], r2=row["r2"],
        directions_deg=c.directional_pnts_deg)

    # alpha/r are NULL for bins the buoy could not resolve, and MEM is undefined as r1
    # approaches 1
    if D is None:
        return empty_fig("No direction for this frequency."), heading

    peak = c.directional_pnts_deg[D.argmax()]
    heading.append(f" · D(θ) peaks at {bearing(peak)}")
    polar_df = pd.DataFrame({"direction": c.directional_pnts_deg, "spreading": D})
    return build_polar_plot(polar_df, row["alpha1"], row["alpha2"]), heading


def register_plot_callbacks(app):

    # callback for switching between the two views. Both stay on the page, so the map
    # keeps its position.
    @app.callback(
        Output("map-view", "hidden"),
        Output("training-view", "hidden"),
        Input("view", "value"),
    )
    def switch_view(view):
        return view != "map", view != "training"

    # callback for the sidebar
    @app.callback(
        Output("station-info", "children"),
        Input("stored-timestep", "data"),
        Input("buoy-dropdown", "value"),
    )
    def update_sidebar(timestep_id, buoy_id):
        if timestep_id is None:
            return html.P(NO_BUOY if buoy_id is None else NO_RECORD, className="empty")
        return build_sidebar(dq.get_record(timestep_id), dq.get_storms(timestep_id))

    # callback for storing the clicked frequency. None means "follow the energy peak".
    @app.callback(
        Output("stored-freq", "data"),
        Output("spectrum-plot", "clickData"),
        Output("training-plot", "clickData"),
        Input("spectrum-plot", "clickData"),
        Input("training-plot", "clickData"),
        Input("follow-peak", "n_clicks"),
        prevent_initial_call=True,
    )
    def select_frequency(spectrum_click, training_click, _):
        if ctx.triggered_id == "follow-peak":
            return None, None, None
        click = spectrum_click or training_click
        if not click:
            raise PreventUpdate
        return click["points"][0]["x"], None, None

    # callback for the spectrum and polar plots
    @app.callback(
        Output("spectrum-plot", "figure"),
        Output("polar-plot", "figure"),
        Output("polar-heading", "children"),
        Input("stored-timestep", "data"),
        Input("stored-freq", "data"),
        Input("buoy-dropdown", "value"),
    )
    def update_plots(timestep_id, clicked_freq, buoy_id):
        if timestep_id is None:
            message = NO_BUOY if buoy_id is None else NO_RECORD
            return empty_fig(message), empty_fig(""), "Directional distribution"

        df = dq.get_spectrum_for_timestep(timestep_id)
        row_label = selected_row(df, clicked_freq)
        freq = None if row_label is None else df.loc[row_label, "frequency"]
        polar, heading = polar_panel(df, row_label)
        return build_spec_plot(df, freq), polar, heading

    # callback for the training values. Nothing is calculated while the view is hidden.
    @app.callback(
        Output("training-summary", "children"),
        Output("training-plot", "figure"),
        Output("training-table", "children"),
        Output("download-csv", "disabled"),
        Input("view", "value"),
        Input("stored-timestep", "data"),
        Input("stored-freq", "data"),
        Input("buoy-dropdown", "value"),
    )
    def update_training(view, timestep_id, clicked_freq, buoy_id):
        if view != "training":
            raise PreventUpdate
        if timestep_id is None:
            message = NO_BUOY if buoy_id is None else NO_RECORD
            return None, empty_fig(message), None, True

        spectrum = dq.get_spectrum_for_timestep(timestep_id)
        df = spectrum.join(per_frequency(spectrum))
        row_label = selected_row(df, clicked_freq)
        freq = None if row_label is None else df.loc[row_label, "frequency"]
        summary = build_summary(dq.get_record(timestep_id), whole_record(spectrum))
        return summary, build_training_plot(df, freq), build_table(df, freq), False

    # callback for saving the table
    @app.callback(
        Output("csv-file", "data"),
        Input("download-csv", "n_clicks"),
        State("stored-timestep", "data"),
        prevent_initial_call=True,
    )
    def download_csv(_, timestep_id):
        if timestep_id is None:
            raise PreventUpdate
        record = dq.get_record(timestep_id)
        spectrum = dq.get_spectrum_for_timestep(timestep_id)
        out = build_csv(record, spectrum.join(per_frequency(spectrum)))
        name = f"{record['station_id']}_{record['timestamp']:%Y%m%dT%H%MZ}.csv"
        return dcc.send_data_frame(out.to_csv, name, index=False)
