"""Buoys are found by time, and shown where they were at that time.

Runs on in-memory SQLite, so it never touches the real database.
"""
import os
import sys

import pandas as pd
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
import data.query as dq  # noqa: E402
from callbacks.map_callbacks import buoy_options  # noqa: E402
from utils.time_match import nearest_per_buoy, time_options, times_in_day  # noqa: E402


def utc(s):
    return pd.Timestamp(s, tz="UTC")


@pytest.fixture(autouse=True)
def database(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as conn:
        for sql in (
            "ATTACH ':memory:' AS dirspec",
            "CREATE TABLE dirspec.buoys (id, station_id, name, project)",
            "CREATE TABLE dirspec.buoy_deployments (id, buoy_id, deployment_id, "
            "start_time, end_time, lat, lon, deployment_type, notes, depth)",
            "CREATE TABLE dirspec.time_steps (id, buoy_id, timestamp, is_storm, storm_name)",
            "CREATE TABLE dirspec.spectra_parameters (time_step_id)",
            "INSERT INTO dirspec.buoys VALUES (1,'134','A','x'), (2,'144','B','x')",
            # both stations have a deployment 14, at the same time, and 134 then moves
            "INSERT INTO dirspec.buoy_deployments VALUES "
            "(10,1,'14','2024-01-01 00:00:00+00:00','2024-01-31 00:00:00+00:00',27.5,-80.2,'CDIP',NULL,20),"
            "(11,1,'15','2024-02-01 00:00:00+00:00','2024-02-28 00:00:00+00:00',27.6,-80.1,'CDIP',NULL,21),"
            "(20,2,'14','2024-01-01 00:00:00+00:00','2024-02-28 00:00:00+00:00',27.3,-84.3,'CDIP',NULL,90)",
            "INSERT INTO dirspec.time_steps VALUES "
            "(100,1,'2024-01-05 11:50:00+00:00',1,'IAN'),"
            "(101,1,'2024-01-05 12:20:00+00:00',0,NULL),"
            "(102,1,'2024-02-05 12:00:00+00:00',0,NULL),"
            "(200,2,'2024-01-05 12:00:00+00:00',0,NULL),"
            "(201,2,'2024-02-05 12:00:00+00:00',0,NULL)",
            # 201 has no spectrum
            "INSERT INTO dirspec.spectra_parameters VALUES (100), (100), (101), (102), (200)",
        ):
            conn.execute(text(sql))
    monkeypatch.setattr(dq, "engine", engine)


def buoys_at(time):
    half_hour = pd.Timedelta(minutes=30)
    return nearest_per_buoy(dq.get_records_between(time - half_hour, time + half_hour), time)


def test_shared_deployment_number_stays_with_its_station():
    buoys = buoys_at(utc("2024-01-05 12:00"))
    assert buoys["station_id"].tolist() == ["134", "144"]
    assert buoys["lat"].tolist() == [27.5, 27.3]


def test_position_is_the_one_at_that_time():
    assert buoys_at(utc("2024-02-05 12:00"))["lat"].tolist() == [27.6]


def test_record_without_a_spectrum_is_left_out():
    assert buoys_at(utc("2024-02-05 12:00"))["station_id"].tolist() == ["134"]


def test_nearest_record_is_used():
    assert buoys_at(utc("2024-01-05 12:00"))["timestep_id"].tolist() == [100, 200]
    assert buoys_at(utc("2024-01-05 12:30"))["timestep_id"].tolist() == [101, 200]


def test_buoy_out_of_range_is_left_out():
    assert buoys_at(utc("2024-01-05 13:00")).empty
    # given a whole day of records, not only those in range
    day = dq.get_records_between(utc("2024-01-05"), utc("2024-01-06"))
    assert nearest_per_buoy(day, utc("2024-01-05 13:00")).empty


def test_overlapping_deployments_show_a_buoy_once():
    with dq.engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO dirspec.buoy_deployments VALUES (12,1,'16','2024-02-04 00:00:00+00:00',"
            "'2024-02-28 00:00:00+00:00',27.7,-80.0,'CDIP',NULL,21)"))
    assert buoys_at(utc("2024-02-05 12:00"))["lat"].tolist() == [27.7]


def test_only_times_with_data_are_offered():
    times = times_in_day("2024-01-05")
    assert len(times) == 48
    records = dq.get_records_between(times[0], times[-1])
    options = time_options(records, times)
    assert [o["label"] for o in options] == [
        "11:30 (2 buoys) storm IAN", "12:00 (2 buoys) storm IAN", "12:30 (2 buoys)"]
    assert pd.Timestamp(options[0]["value"]) == utc("2024-01-05 11:30")


def test_date_picker_range():
    assert dq.get_data_range() == (utc("2024-01-01"), utc("2024-02-28"))


def test_missing_buoys_stay_in_the_list():
    # Dash clears the chosen buoy if it is not an option, and it should survive a gap
    options = buoy_options(dq.get_buoys(), with_data=[1])
    assert [(o["value"], o["disabled"]) for o in options] == [(1, False), (2, True)]
