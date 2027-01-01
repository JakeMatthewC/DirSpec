"""Values calculated from the measured spectrum, as candidates for training a model.

Nothing here is stored in the database. The measured values are r1, r2, alpha1, alpha2
and the energy; everything below is another way of writing them.
"""
import numpy as np
import pandas as pd

from utils.directional import frequency_concentration


def spread_from_r1(r1):
    """Directional spread in degrees from the first harmonic (Kuik et al. 1988).

    sqrt(2 * (1 - r1)) radians: 0 when every wave comes from one direction, 81 when
    they come from everywhere. Roughly the standard deviation of a narrow sea.
    """
    return np.degrees(np.sqrt(2 * (1 - np.clip(r1, 0, 1))))


def spread_from_r2(r2):
    """The same from the second harmonic, sqrt((1 - r2) / 2) radians: 0 to 40.5 degrees.

    Close to spread_from_r1 for one narrow system. A gap between the two means the
    directions are not a simple single peak.
    """
    return np.degrees(np.sqrt((1 - np.clip(r2, 0, 1)) / 2))


def energy_per_bin(spectrum):
    """Wave energy in each bin, m². Density has to be multiplied by the bin width first."""
    return spectrum["energy_density"] * spectrum["bandwidth"]


def per_frequency(spectrum):
    """One row per frequency bin, calculated columns only, in the order of `spectrum`.

    alpha2 means the same thing 180 degrees apart, so it is only ever used doubled.
    """
    energy = energy_per_bin(spectrum)
    first = np.deg2rad(spectrum["alpha1"])
    second = np.deg2rad(2 * spectrum["alpha2"])

    out = pd.DataFrame({
        "energy_share": energy / energy.sum() if energy.sum() > 0 else np.nan,
        "spread1": spread_from_r1(spectrum["r1"]),
        "spread2": spread_from_r2(spectrum["r2"]),
        "cos_alpha1": np.cos(first),
        "sin_alpha1": np.sin(first),
        "cos_2alpha2": np.cos(second),
        "sin_2alpha2": np.sin(second),
    }, index=spectrum.index)
    out["a1"] = spectrum["r1"] * out["cos_alpha1"]
    out["b1"] = spectrum["r1"] * out["sin_alpha1"]
    out["a2"] = spectrum["r2"] * out["cos_2alpha2"]
    out["b2"] = spectrum["r2"] * out["sin_2alpha2"]
    return out


def peak_bin(spectrum):
    """Index label of the bin with the highest energy density, or None without energy."""
    energy = spectrum["energy_density"]
    if not energy.max() > 0:      # also true when every value is missing
        return None
    return energy.idxmax()


def whole_record(spectrum):
    """Single numbers for the whole spectrum that the database does not hold."""
    energy = energy_per_bin(spectrum)
    values = per_frequency(spectrum)
    _, mean_direction = frequency_concentration(spectrum["alpha1"], energy)

    # Add the harmonics up over frequency, weighted by energy, then take the spread of the
    # total. Averaging the spreads instead would miss bands that point different ways.
    known = values["a1"].notna() & (energy > 0)
    spread = np.nan
    if known.any():
        weights = energy[known] / energy[known].sum()
        r1_total = np.hypot((weights * values.loc[known, "a1"]).sum(),
                            (weights * values.loc[known, "b1"]).sum())
        spread = float(spread_from_r1(r1_total))

    peak = peak_bin(spectrum)
    return {
        "mean_direction": mean_direction,
        "total_spread": spread,
        "peak_frequency": np.nan if peak is None else spectrum.loc[peak, "frequency"],
        "peak_spread": np.nan if peak is None else values.loc[peak, "spread1"],
    }
