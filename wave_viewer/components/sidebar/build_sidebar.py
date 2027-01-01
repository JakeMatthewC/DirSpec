import pandas as pd
from dash import html

from utils.format import MISSING, bearing, number, text

SOURCES = {"noaa-year": "NOAA yearly file", "noaa-rt": "NOAA realtime", "cdip": "CDIP"}
STORM_TYPES = {
    "HU": "Hurricane", "TS": "Tropical storm", "TD": "Tropical depression",
    "EX": "Extratropical", "SS": "Subtropical storm", "SD": "Subtropical depression",
    "LO": "Low", "DB": "Disturbance", "WV": "Tropical wave",
}


def _tile(label, value, detail):
    return html.Div(className="tile", children=[
        html.Div(label, className="tile-label"),
        html.Div(value, className="tile-value"),
        html.Div(detail, className="tile-detail"),
    ])


def _section(title, rows, note=None):
    """A heading with label and value pairs under it. Clicking the heading folds it."""
    return html.Details(open=True, className="section", children=[
        html.Summary(title),
        html.Dl([
            html.Div([html.Dt(label), html.Dd(value)]) for label, value in rows
        ]),
        *([html.P(note, className="note")] if note else []),
    ])


def _storm_section(storms):
    """Every storm in range, closest first."""
    sections = []
    for _, storm in storms.iterrows():
        wind = storm["wind_speed"]
        sections.append(_section(
            f"Storm nearby: {text(storm['storm_name'])}", [
                ("Type", STORM_TYPES.get(storm["storm_type"], text(storm["storm_type"]))),
                ("Distance", number(storm["storm_distance_km"], 0, " km")),
                ("Strongest wind", number(wind, 0, " kt") + (
                    "" if pd.isna(wind) else f" ({wind * 0.514444:.0f} m/s)")),
                ("Central pressure", number(storm["pressure"], 0, " hPa")),
                ("Moving toward", bearing(storm["heading"])),
                ("Moving at", number(storm["speed"], 0, " kt")),
            ]))
    return sections


def build_sidebar(record, storms):
    """Everything the database holds about one record.

    record : one row from query.get_record, as a Series
    storms : the storms in range of it, from query.get_storms
    """
    r = record
    era5 = r["met_source"] == "ERA5"
    depth = number(r["depth"], 0, " m")
    # almost no record has these, so a row only appears when there is a value
    rarely_reported = [(label, value) for label, value in (
        ("Pressure change, 3 h", number(r["ptdy"], 1, " hPa")),
        ("Visibility", number(r["vis"], 1, " mi or nmi")),
    ) if value != MISSING]
    has_position = pd.notna(r["lat"]) and pd.notna(r["lon"])

    return html.Div([
        html.Div(className="station", children=[
            html.H2(f"Station {r['station_id']}"),
            html.Div(text(r["name"]), className="station-name"),
            html.Div(f"{r['timestamp']:%Y-%m-%d %H:%M} UTC · "
                     f"{SOURCES.get(r['source'], text(r['source']))}", className="note"),
        ]),
        html.Div(className="tiles", children=[
            _tile("Wave height", number(r["wvht"], 1, " m"), "significant, published"),
            _tile("Peak period", number(r["dpd"], 1, " s"), "published"),
            _tile("Waves from", bearing(r["mwd"]), "at the peak period"),
            _tile("Wind from", bearing(r["wdir"]), number(r["wspd"], 1, " m/s")),
        ]),
        *_storm_section(storms),
        _section("Waves", [
            ("Average period", number(r["apd"], 1, " s")),
            ("Calculated wave height (Hm0)", number(r["hm0"], 2, " m")),
            ("Calculated energy period (Te)", number(r["te"], 1, " s")),
            ("Calculated wave power", number(r["p"], 1, " kW/m")),
        ]),
        _section("Sea state", [
            ("Concentration across frequencies", number(r["dir_concentration_r"], 2)),
            ("Sea and swell angle", number(r["sea_swell_sep_deg"], 0, "°")),
            ("Label", text(r["modality_boot"])),
        ]),
        _section("Wind and weather", [
            ("Wind speed", number(r["wspd"], 1, " m/s")),
            ("Gust", number(r["gst"], 1, " m/s")),
            ("Pressure", number(r["pres"], 1, " hPa")),
            ("Air temperature", number(r["atmp"], 1, " °C")),
            ("Water temperature", number(r["wtmp"], 1, " °C")),
            ("Dew point", number(r["dewp"], 1, " °C")),
            *rarely_reported,
        ], note="Wind, pressure and air temperature are from the ERA5 model, not measured "
                "at the buoy." if era5 else None),
        _section("Tide and climate", [
            ("Tide above MLLW", number(r["tide"], 2, " m")),
            ("Tide gauge", text(r["tide_source"])),
            ("ENSO index (MEI)", number(r["enso_mei"], 2)),
        ]),
        _section("Deployment", [
            ("Name", text(r["deployment_id"])),
            ("Position", f"{r['lat']:.3f}, {r['lon']:.3f}" if has_position else text(None)),
            ("Water depth", depth),
            ("From", "–" if pd.isna(r["start_time"]) else f"{r['start_time']:%Y-%m-%d}"),
            ("To", "–" if pd.isna(r["end_time"]) else f"{r['end_time']:%Y-%m-%d}"),
            ("Project", text(r["project"])),
        ]),
    ])
