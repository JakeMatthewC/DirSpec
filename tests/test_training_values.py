"""The calculated training values, checked against seas whose answer is known."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "wave_viewer"))
from components.training.build_training import (build_csv, build_table,  # noqa: E402
                                                build_training_plot)
from utils.training_values import (peak_bin, per_frequency, spread_from_r1,  # noqa: E402
                                   spread_from_r2, whole_record)


def spectrum(alpha1=90.0, alpha2=90.0, r1=0.9, r2=0.7, energy=(1, 2, 8, 3, 1, 1)):
    n = len(energy)
    return pd.DataFrame({
        "frequency": np.linspace(0.05, 0.3, n), "bandwidth": 0.01,
        "energy_density": np.array(energy, dtype=float),
        "alpha1": np.broadcast_to(alpha1, n).astype(float),
        "alpha2": np.broadcast_to(alpha2, n).astype(float),
        "r1": np.broadcast_to(r1, n).astype(float), "r2": np.broadcast_to(r2, n).astype(float)})


@pytest.mark.parametrize("width", [5, 10, 15])
def test_spread_is_the_width_of_a_narrow_sea(width):
    # r1 and r2 taken from a bell curve of known width, not from our own formulas
    angle = np.deg2rad(np.arange(-180, 180, 0.5))
    D = np.exp(-0.5 * (angle / np.deg2rad(width)) ** 2)
    r1, r2 = ((D * np.cos(n * angle)).sum() / D.sum() for n in (1, 2))
    assert spread_from_r1(r1) == pytest.approx(width, rel=0.02)
    assert spread_from_r2(r2) == pytest.approx(width, rel=0.05)


def test_spread_limits():
    assert spread_from_r1(1) == 0 and spread_from_r2(1) == 0
    assert spread_from_r1(0) == pytest.approx(81.03, abs=0.01)
    assert spread_from_r2(0) == pytest.approx(40.51, abs=0.01)


def test_alpha2_half_a_turn_apart_gives_the_same_values():
    one, other = per_frequency(spectrum(alpha2=141)), per_frequency(spectrum(alpha2=321))
    pd.testing.assert_frame_equal(one, other)


def test_mean_direction_across_north():
    whole = whole_record(spectrum(alpha1=[350, 10, 350, 10, 350, 10], energy=[1] * 6))
    assert min(whole["mean_direction"], 360 - whole["mean_direction"]) < 1e-6


def test_whole_spread_counts_bands_that_disagree():
    # every band is narrow, but half the energy comes from the opposite side
    whole = whole_record(spectrum(alpha1=[0, 180] * 3, r1=1.0, energy=[1] * 6))
    assert whole["peak_spread"] == 0
    assert whole["total_spread"] == pytest.approx(81.03, abs=0.01)


def test_energy_share_uses_the_bin_width():
    df = spectrum(energy=[1, 1, 1, 1, 1, 1])
    df.loc[5, "bandwidth"] = 0.05
    share = per_frequency(df)["energy_share"]
    assert share.iloc[5] == pytest.approx(0.5) and share.sum() == pytest.approx(1)


@pytest.mark.parametrize("energy", [0.0, np.nan])
def test_record_without_energy(energy):
    df = spectrum(energy=[energy] * 6)
    assert peak_bin(df) is None
    assert all(np.isnan(v) for v in whole_record(df).values())
    df = df.join(per_frequency(df))
    build_training_plot(df, None)
    assert "nan" not in str(build_table(df, None))


def test_csv_names_the_record():
    df = spectrum()
    record = {"station_id": "42055", "timestamp": pd.Timestamp("2024-10-08 23:40", tz="UTC")}
    out = build_csv(record, df.join(per_frequency(df)))
    assert len(out) == 6
    assert out.iloc[0][["station_id", "timestamp"]].tolist() == [
        "42055", "2024-10-08T23:40:00+00:00"]
    assert {"alpha1", "r1", "spread1", "cos_2alpha2", "b2"} <= set(out.columns)
