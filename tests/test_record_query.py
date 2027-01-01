"""One record with its deployment and storms. Runs on in-memory SQLite."""
import os
import sys

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
import data.query as dq  # noqa: E402

RECORD_COLUMNS = (
    "id, buoy_id, timestamp, source, met_source, wvht, dpd, apd, mwd, hm0, te, p, "
    "dir_concentration_r, sea_swell_sep_deg, modality_boot, wdir, wspd, gst, pres, ptdy, "
    "atmp, wtmp, dewp, vis, tide, tide_source, enso_mei")


@pytest.fixture(autouse=True)
def database(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as conn:
        for sql in (
            "ATTACH ':memory:' AS dirspec",
            "ATTACH ':memory:' AS storms",
            "CREATE TABLE dirspec.buoys (id, station_id, name, project)",
            "CREATE TABLE dirspec.buoy_deployments (id, buoy_id, deployment_id, "
            "start_time, end_time, lat, lon, depth)",
            f"CREATE TABLE dirspec.time_steps ({RECORD_COLUMNS})",
            "CREATE TABLE dirspec.spectra_parameters (time_step_id, frequency, "
            "energy_density, bandwidth, alpha1, alpha2, r1, r2)",
            "CREATE TABLE storms.storms (hurdat_storm_id, storm_name)",
            "CREATE TABLE storms.storm_tracks (hurdat_storm_id, timestamp, storm_type, "
            "wind_speed, pressure, heading, speed)",
            "CREATE TABLE storms.storm_matches (time_step_id, hurdat_storm_id, "
            "storm_distance_km, storm_track_time)",
            "INSERT INTO dirspec.buoys VALUES (1,'134','A','x')",
            # two deployments that overlap in February
            "INSERT INTO dirspec.buoy_deployments VALUES "
            "(10,1,'14','2024-01-01 00:00:00+00:00','2024-02-28 00:00:00+00:00',27.5,-80.2,20),"
            "(11,1,'15','2024-02-01 00:00:00+00:00','2024-03-28 00:00:00+00:00',27.6,-80.1,21)",
            "INSERT INTO dirspec.time_steps (id, buoy_id, timestamp, wvht) VALUES "
            "(100,1,'2024-02-05 12:00:00+00:00',2.5), (101,1,'2024-06-05 12:00:00+00:00',1.0)",
            "INSERT INTO dirspec.spectra_parameters VALUES "
            "(100,0.1,1.5,0.01,90,NULL,0.8,NULL), (100,0.05,0.5,0.005,80,NULL,0.7,NULL)",
            "INSERT INTO storms.storms VALUES ('A','FAR'), ('B','NEAR')",
            "INSERT INTO storms.storm_tracks VALUES "
            "('A','2024-02-05 12:00:00','HU',90,960,10,8),"
            "('A','2024-02-05 12:30:00','HU',95,955,10,8),"
            "('B','2024-02-05 12:00:00','TS',40,1000,20,9)",
            "INSERT INTO storms.storm_matches VALUES "
            "(100,'A',350,'2024-02-05 12:00:00'), (100,'B',50,'2024-02-05 12:00:00')",
        ):
            conn.execute(text(sql))
    monkeypatch.setattr(dq, "engine", engine)


def test_overlapping_deployments_use_the_newest():
    record = dq.get_record(100)
    assert (record["deployment_id"], record["lat"], record["wvht"]) == ("15", 27.6, 2.5)


def test_record_outside_every_deployment_is_still_found():
    record = dq.get_record(101)
    assert record["station_id"] == "134" and record["deployment_id"] is None


def test_storms_closest_first_with_wind_at_the_matched_time():
    storms = dq.get_storms(100)
    assert storms[["storm_name", "wind_speed"]].values.tolist() == [["NEAR", 40], ["FAR", 90]]
    assert dq.get_storms(101).empty


def test_direction_missing_at_every_frequency_can_be_calculated_with():
    df = dq.get_spectrum_for_timestep(100)
    assert df["frequency"].tolist() == [0.05, 0.1]
    assert (df.dtypes == float).all() and df["alpha2"].isna().all()
