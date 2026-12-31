from sqlalchemy import create_engine, text
import pandas as pd

CONN_STR = "postgresql+psycopg2://Jacob:@localhost:5432/postgres"
# UTC sessions, so DATE(timestamp) and the time labels agree on the day
engine = create_engine(CONN_STR, connect_args={"options": "-c timezone=UTC"})

def get_station_id(buoy_id):
    with engine.connect() as conn:
        df = pd.read_sql(text("""
            SELECT
                station_id
            FROM dirspec.buoys b
            WHERE b.id = :buoy_id
        """), conn, params={"buoy_id": buoy_id})
        return df.iloc[0]["station_id"]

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
                alpha1, 
                alpha2, 
                r1, 
                r2
            FROM dirspec.spectra_parameters
            WHERE time_step_id = :timestep_id
            ORDER BY frequency
        """), conn, params={"timestep_id": timestep_id})
        return df

def get_param_for_timestep(timestep_id):
    with engine.connect() as conn:
        df_ts_param = pd.read_sql(text("""
            SELECT 
                timestamp,
                storm_name,
                wdir, 
                wspd, 
                gst, 
                wvht, 
                dpd, 
                apd, 
                mwd, 
                pres, 
                atmp, 
                wtmp, 
                dewp, 
                vis, 
                ptdy, 
                tide, 
                hm0, 
                te, 
                p
            FROM dirspec.time_steps
            WHERE id = :timestep_id
        """), conn, params={"timestep_id": timestep_id})
        return df_ts_param

def get_station_name(buoy_id):
    with engine.connect() as conn:
        station_name = pd.read_sql(text("""
            SELECT 
                b.name
            FROM dirspec.buoys b
            WHERE b.id = :buoy_id
        """), conn, params={"buoy_id": buoy_id})
        return station_name.iloc[0]['name']

# get_spectral_data() removed: dirspec.spectra_directional no longer exists.
# D(theta) is reconstructed from get_spectral_parameters() on demand.

def get_spectral_parameters(timestep_id, freq_bin):
    with engine.connect() as conn:
        df = pd.read_sql(
            text("""
                SELECT
                    frequency,
                    alpha1,
                    alpha2,
                    r1,
                    r2,
                    energy_density
                FROM dirspec.spectra_parameters
                WHERE time_step_id = :ts
                AND ABS(frequency - :f) < 0.000001
                LIMIT 1
            """),
            conn,
            params={
                "ts": timestep_id,
                "f": float(freq_bin)
            }
        )

    return df
