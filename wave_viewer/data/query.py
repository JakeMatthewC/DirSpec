from sqlalchemy import create_engine, text
import pandas as pd

CONN_STR = "postgresql+psycopg2://Jacob:@localhost:5432/postgres"
# UTC sessions, so DATE(timestamp) and the time labels agree on the day
engine = create_engine(CONN_STR, connect_args={"options": "-c timezone=UTC"})

# every station, for the buoy dropdown
def get_buoys():
    with engine.connect() as conn:
        return pd.read_sql("""
            SELECT id AS buoy_id, station_id, name
            FROM dirspec.buoys
            ORDER BY station_id
        """, conn)

# first and last time covered by any deployment, for the date picker
def get_data_range():
    with engine.connect() as conn:
        row = pd.read_sql("""
            SELECT MIN(start_time) AS first, MAX(end_time) AS last
            FROM dirspec.buoy_deployments
        """, conn).iloc[0]
        return pd.to_datetime(row["first"], utc=True), pd.to_datetime(row["last"], utc=True)

def get_records_between(start, end):
    """Every record with a spectrum from start to end, all buoys, both ends included.

    Each comes with the position of the deployment the buoy was on when it was
    recorded. A timestep does not store its deployment, so the two are matched by
    buoy and time. deployment_id is for display only: CDIP numbers deployments per
    station, so it can match several.
    """
    with engine.connect() as conn:
        df = pd.read_sql(text("""
            SELECT
                ts.id AS timestep_id,
                ts.buoy_id,
                ts.timestamp,
                ts.is_storm,
                ts.storm_name,
                b.station_id,
                b.name,
                b.project,
                bd.deployment_id,
                bd.start_time,
                bd.end_time,
                bd.lat,
                bd.lon,
                bd.depth
            FROM dirspec.buoys b
            JOIN dirspec.time_steps ts
                ON ts.buoy_id = b.id
            JOIN dirspec.buoy_deployments bd
                ON bd.buoy_id = ts.buoy_id
                AND ts.timestamp BETWEEN bd.start_time AND bd.end_time
            WHERE ts.timestamp BETWEEN :start AND :end
              AND EXISTS (
                  SELECT 1 FROM dirspec.spectra_parameters sp
                  WHERE sp.time_step_id = ts.id
              )
        """), conn, params={"start": str(start), "end": str(end)})

    for col in ("timestamp", "start_time", "end_time"):
        df[col] = pd.to_datetime(df[col], utc=True)
    return df

def get_spectrum_for_timestep(timestep_id):
    with engine.connect() as conn:
        df = pd.read_sql(text("""
            SELECT 
                frequency, 
                energy_density, 
                bandwidth,
                alpha1, 
                alpha2, 
                r1, 
                r2
            FROM dirspec.spectra_parameters
            WHERE time_step_id = :timestep_id
            ORDER BY frequency
        """), conn, params={"timestep_id": timestep_id})
        # a column with no values at all arrives as None, which numpy cannot calculate with
        return df.astype(float)

def get_record(timestep_id):
    """Everything stored about one record, with its station and deployment, as a Series."""
    with engine.connect() as conn:
        # Deployments of a station can overlap. The newest is used, as on the map.
        df = pd.read_sql(text("""
            SELECT
                ts.timestamp, ts.source, ts.met_source,
                ts.wvht, ts.dpd, ts.apd, ts.mwd,
                ts.hm0, ts.te, ts.p,
                ts.dir_concentration_r, ts.sea_swell_sep_deg, ts.modality_boot,
                ts.wdir, ts.wspd, ts.gst, ts.pres, ts.ptdy,
                ts.atmp, ts.wtmp, ts.dewp, ts.vis,
                ts.tide, ts.tide_source, ts.enso_mei,
                b.station_id, b.name, b.project,
                bd.deployment_id, bd.start_time, bd.end_time,
                bd.lat, bd.lon, bd.depth
            FROM dirspec.time_steps ts
            JOIN dirspec.buoys b
                ON b.id = ts.buoy_id
            LEFT JOIN dirspec.buoy_deployments bd
                ON bd.buoy_id = ts.buoy_id
                AND ts.timestamp BETWEEN bd.start_time AND bd.end_time
            WHERE ts.id = :timestep_id
            ORDER BY bd.start_time DESC
            LIMIT 1
        """), conn, params={"timestep_id": timestep_id})

    for col in ("timestamp", "start_time", "end_time"):
        df[col] = pd.to_datetime(df[col], utc=True)
    return df.iloc[0]

def get_storms(timestep_id):
    """The storms in range of a record, closest first. Empty for most records.

    heading is the direction the storm moves TOWARD, unlike every wave and wind direction.
    """
    with engine.connect() as conn:
        return pd.read_sql(text("""
            SELECT
                s.storm_name,
                m.storm_distance_km,
                t.storm_type,
                t.wind_speed,
                t.pressure,
                t.heading,
                t.speed
            FROM storms.storm_matches m
            JOIN storms.storms s
                ON s.hurdat_storm_id = m.hurdat_storm_id
            LEFT JOIN storms.storm_tracks t
                ON t.hurdat_storm_id = m.hurdat_storm_id
                AND t.timestamp = m.storm_track_time
            WHERE m.time_step_id = :timestep_id
            ORDER BY m.storm_distance_km
        """), conn, params={"timestep_id": timestep_id})
