"""The sidebar shows everything stored about a record, and a dash for what is missing."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
from components.sidebar.build_sidebar import build_sidebar  # noqa: E402

NUMBERS = ("wvht dpd apd mwd hm0 te p dir_concentration_r sea_swell_sep_deg wdir wspd gst pres "
           "ptdy atmp wtmp dewp vis tide enso_mei lat lon depth").split()
NO_STORMS = pd.DataFrame(columns=["storm_name", "storm_distance_km", "storm_type",
                                  "wind_speed", "pressure", "heading", "speed"])


def record(**values):
    return pd.Series({
        **dict.fromkeys(NUMBERS), "timestamp": pd.Timestamp("2019-06-01 01:30", tz="UTC"),
        "station_id": "42001", "name": "MID GULF", "project": "NOAA", "source": "noaa-year",
        "met_source": "buoy", "modality_boot": None, "tide_source": None,
        "deployment_id": None, "start_time": pd.NaT, "end_time": pd.NaT, **values})


@pytest.mark.parametrize("missing", [None, float("nan")])
def test_missing_values_show_a_dash(missing):
    # a record with no energy has no wave period, which used to crash the sidebar
    values = {**dict.fromkeys(NUMBERS, missing), "hm0": 0.0}
    text = str(build_sidebar(record(**values), NO_STORMS))
    assert "Dt('Calculated energy period (Te)'), Dd('–')" in text
    assert "Dt('Calculated wave height (Hm0)'), Dd('0.00 m')" in text
    assert "nan" not in text and "None" not in text
    assert "Storm nearby" not in text


def test_directions_have_a_compass_point():
    text = str(build_sidebar(record(mwd=350, wdir=0), NO_STORMS))
    assert "350° N" in text and "0° N" in text


def test_model_wind_is_not_presented_as_measured():
    assert "ERA5 model" in str(build_sidebar(record(met_source="ERA5"), NO_STORMS))
    assert "ERA5 model" not in str(build_sidebar(record(), NO_STORMS))


def test_every_storm_in_range_is_shown():
    storms = pd.DataFrame([["IAN", 120.4, "HU", 100, 950, 20, 10],
                           ["JULIA", 380.0, "TS", None, None, None, None]],
                          columns=NO_STORMS.columns)
    text = str(build_sidebar(record(), storms))
    assert text.index("Storm nearby: IAN") < text.index("Storm nearby: JULIA")
    assert "100 kt (51 m/s)" in text and "Hurricane" in text
    assert "nan" not in text


def test_rarely_reported_values_only_appear_when_present():
    assert "Visibility" not in str(build_sidebar(record(), NO_STORMS))
    assert "Dt('Pressure change, 3 h'), Dd('-1.2 hPa')" in str(
        build_sidebar(record(ptdy=-1.2), NO_STORMS))
