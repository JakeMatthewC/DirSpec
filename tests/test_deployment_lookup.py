"""Two stations can share a CDIP deployment number.

The bug: deployments were looked up by deployment_id alone, so choosing one
station's deployment 14 also returned every other station's deployment 14.
Runs on in-memory SQLite, so it never touches the real database.
"""
import os
import sys

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
import data.query as dq  # noqa: E402


@pytest.fixture(autouse=True)
def two_stations(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as conn:
        for sql in (
            "ATTACH ':memory:' AS dirspec",
            "CREATE TABLE dirspec.buoys (id, station_id, name, project)",
            "CREATE TABLE dirspec.buoy_deployments (id, buoy_id, deployment_id, "
            "start_time, end_time, lat, lon, deployment_type, notes, depth)",
            "CREATE TABLE dirspec.time_steps (id, buoy_id, timestamp)",
            "CREATE TABLE dirspec.spectra_parameters (time_step_id)",
            "INSERT INTO dirspec.buoys VALUES (1,'134','A','x'), (2,'144','B','x')",
            "INSERT INTO dirspec.buoy_deployments VALUES "
            "(10,1,'14','2024-01-01','2024-01-31',27.5,-80.2,'CDIP',NULL,20),"
            "(20,2,'14','2024-06-01','2024-06-30',27.3,-84.3,'CDIP',NULL,90)",
            "INSERT INTO dirspec.time_steps VALUES (100,1,'2024-01-05'), (200,2,'2024-06-05')",
            "INSERT INTO dirspec.spectra_parameters VALUES (100), (200)",
        ):
            conn.execute(text(sql))
    monkeypatch.setattr(dq, "engine", engine)


@pytest.mark.parametrize("buoy_id, station, date",
                         [(1, "134", "2024-01-05"), (2, "144", "2024-06-05")])
def test_shared_deployment_number_stays_with_its_station(buoy_id, station, date):
    pk = int(dq.get_buoy_deployments(buoy_id).iloc[0]["id"])

    info = dq.get_deployment_info(pk)
    assert info["station_id"].tolist() == [station]
    assert info["deployment_id"].tolist() == ["14"]
    assert dq.get_deployment_timesteps(pk)["date"].tolist() == [date]
