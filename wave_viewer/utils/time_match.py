"""Match a chosen time to the buoy records around it.

Buoys do not report at the same minute, and some report hourly and others every
half hour, so an exact match on the chosen time would hide buoys that have data.
"""
import pandas as pd

import config.config as c


def nearest_per_buoy(records, time):
    """The record closest to `time` for each buoy, leaving out buoys with none in range."""
    gap = (records["timestamp"] - time).abs()
    return (
        records.assign(gap=gap)[gap <= c.match_window]
        # a tie goes to the earlier record, then to the most recent deployment
        .sort_values(["gap", "timestamp", "start_time"], ascending=[True, True, False])
        .drop_duplicates("buoy_id")
        .sort_values("station_id")
        .reset_index(drop=True)
    )


def times_in_day(date):
    """The selectable times of one UTC day."""
    day = pd.Timestamp(date, tz="UTC")
    return pd.date_range(day, day + pd.Timedelta(days=1), freq=c.time_step, inclusive="left")


def time_options(records, times):
    """Dropdown options for the times that have at least one buoy."""
    options = []
    for time in times:
        buoys = nearest_per_buoy(records, time)
        if buoys.empty:
            continue
        label = f"{time:%H:%M} ({len(buoys)} buoy{'s' if len(buoys) != 1 else ''})"
        storms = buoys.loc[buoys["is_storm"].eq(True), "storm_name"].dropna().unique()
        if len(storms):
            label += " storm " + ", ".join(sorted(storms))
        options.append({"label": label, "value": time.isoformat()})
    return options
