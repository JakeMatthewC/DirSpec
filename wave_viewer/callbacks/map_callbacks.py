import pandas as pd
from dash import Input, Output, State
from dash.exceptions import PreventUpdate

import config.config as c
import data.query as dq
from components.map.map_fig import build_map
from utils.time_match import nearest_per_buoy, time_options, times_in_day

def buoy_options(stations, with_data):
    """Dropdown options for every station. Those without data now are listed but disabled.

    They stay in the list because Dash clears a dropdown whose value is not an option,
    and the selected buoy has to survive a time without data.
    """
    return [{
        "label": f"{row.station_id} {row.name_}" + (
            "" if row.buoy_id in with_data else " (no data now)"),
        "value": row.buoy_id,
        "disabled": row.buoy_id not in with_data,
    } for row in stations.rename(columns={"name": "name_"}).itertuples()]


# The chain: date -> times that day -> buoys on the map -> record of the clicked buoy
def register_map_callbacks(app):

    # callback for filling the time dropdown when a date is chosen
    @app.callback(
        Output("time-dropdown", "options"),
        Output("time-dropdown", "value"),
        Input("date-picker", "date"),
        State("time-dropdown", "value"),
    )
    def update_times(date, current_time):
        if date is None:
            return [], None

        times = times_in_day(date)
        records = dq.get_records_between(times[0] - c.match_window, times[-1] + c.match_window)
        options = time_options(records, times)
        if not options:
            return [], None

        # stay on the same time of day when only the date changes
        values = [option["value"] for option in options]
        if current_time:
            current = pd.Timestamp(current_time)
            same_time = (times[0] + pd.Timedelta(hours=current.hour, minutes=current.minute)).isoformat()
            if same_time in values:
                return options, same_time

        return options, values[-1]

    # callback for choosing a buoy on the map. The dropdown holds the choice. It is kept
    # when the time changes, so the plots follow the same buoy through time.
    @app.callback(
        Output("buoy-dropdown", "value"),
        # cleared, so clicking the same buoy again later still counts as a click
        Output("buoy-map", "clickData"),
        Input("buoy-map", "clickData"),
        prevent_initial_call = True
    )
    def select_clicked_buoy(clickData):
        if not clickData:
            raise PreventUpdate

        return clickData["points"][0]["customdata"], None

    # callback for showing the buoys that have data at the chosen time, and finding
    # the selected buoy's record
    @app.callback(
        Output("buoy-map", "figure"),
        Output("buoy-dropdown", "options"),
        Output("stored-timestep", "data"),
        Output("map-status", "children"),
        Input("time-dropdown", "value"),
        Input("buoy-dropdown", "value"),
        prevent_initial_call = True
    )
    def update_map(time, selected_buoy):
        stations = dq.get_buoys()
        if time is None:
            return build_map(), buoy_options(stations, []), None, "No buoys have data on this date."

        time = pd.Timestamp(time)
        records = dq.get_records_between(time - c.match_window, time + c.match_window)
        buoys = nearest_per_buoy(records, time)

        selected = buoys.loc[buoys["buoy_id"] == selected_buoy, "timestep_id"]
        timestep_id = int(selected.iloc[0]) if len(selected) else None

        minutes = int(c.match_window.total_seconds() // 60)
        status = f"Each buoy's closest record within {minutes} minutes"
        options = buoy_options(stations, buoys["buoy_id"].tolist())
        return build_map(buoys, selected_buoy), options, timestep_id, status
