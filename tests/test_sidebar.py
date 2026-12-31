"""A record with no energy has no wave period, which used to crash the sidebar."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
from components.sidebar.build_sidebar import build_sidebar  # noqa: E402


@pytest.mark.parametrize("missing", [None, float("nan")])
def test_missing_values_show_a_dash(missing):
    record = pd.DataFrame([{
        "timestamp": pd.Timestamp("2019-06-01 01:30", tz="UTC"), "storm_name": None,
        "wdir": 90, "wspd": 5.0, "gst": missing, "wvht": 0.0, "dpd": missing,
        "apd": missing, "hm0": 0.0, "te": missing, "p": missing}])
    text = str(build_sidebar(record, "42001", "MID GULF"))
    assert "Calculated Wave Energy Period (s): -" in text
    assert "Calculated Significant Wave Height (m): 0.00" in text
    assert ": nan" not in text
    assert "Storm nearby" not in text
