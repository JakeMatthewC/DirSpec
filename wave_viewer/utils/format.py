"""Turn database values into text for the page. Missing values become a dash."""
import pandas as pd

MISSING = "–"
_POINTS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def number(value, digits=1, unit=""):
    if pd.isna(value):
        return MISSING
    return f"{value:.{digits}f}{unit}"


def bearing(degrees):
    """350 -> '350° N'"""
    if pd.isna(degrees):
        return MISSING
    return f"{degrees:.0f}° {_POINTS[round(degrees / 22.5) % 16]}"


def text(value):
    return MISSING if pd.isna(value) else str(value)
