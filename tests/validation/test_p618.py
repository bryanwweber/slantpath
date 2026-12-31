"""CG-3M3J-13-ValEx-Rev8.3.1.xlsx, P.618-14 A_Rain, rows 23-86."""

from pathlib import Path

import numpy as np

import slantpath as sp


def test_fixed_paths() -> None:
    # Use the Zig fixture with the workbook's P.837-7 rates, heights and angles.
    fixture = Path(__file__).parents[2] / "src/zig/p618_rain.csv"
    rows = np.genfromtxt(fixture, delimiter=",", names=True)
    assert len(rows) == 64
    losses = sp.rain_attenuation(
        rows["frequency"],
        rows["elevation"],
        rows["polarization"],
        latitude=rows["latitude"],
        station_height=rows["station_height"],
        rain_height=rows["rain_height"],
        rainfall_rate_001=rows["rainfall_rate_001"],
        time_percentage=rows["time_percentage"],
    )
    # Same tolerance as Zig for workbook rounding and transcendental functions.
    np.testing.assert_allclose(losses, rows["attenuation"], rtol=1e-12)

    # Regroup the same 64 references into 16 fixed-path probability sweeps.
    path_fields = [
        "frequency",
        "elevation",
        "polarization",
        "latitude",
        "station_height",
        "rain_height",
        "rainfall_rate_001",
    ]
    paths, groups = np.unique(rows[path_fields], return_inverse=True)
    assert len(paths) == 16
    for index, path in enumerate(paths):
        sweep = rows[groups == index]
        assert len(sweep) == 4
        percentages = sweep["time_percentage"]
        actual = sp.rain_attenuation(*path.tolist(), percentages)
        np.testing.assert_allclose(actual, sweep["attenuation"], rtol=1e-12)

        # A group containing 0.01% uses the scalar shortcut. Repeat the
        # other three workbook cases to exercise a full contiguous group.
        indices = np.resize(np.flatnonzero(percentages != 0.01), 4)
        actual = sp.rain_attenuation(*path.tolist(), percentages[indices])
        np.testing.assert_allclose(actual, sweep["attenuation"][indices], rtol=1e-12)

    # Reverse the broadcast direction, sharing a frequency and percentage
    # across eight different paths in each group.
    for f, p in np.unique(rows[["frequency", "time_percentage"]]):
        group = rows[(rows["frequency"] == f) & (rows["time_percentage"] == p)]
        assert len(group) == 8
        actual = sp.rain_attenuation(f, *(group[k] for k in path_fields[1:]), p)
        np.testing.assert_allclose(actual, group["attenuation"], rtol=1e-12)

    # Structured field views have a record-sized stride. Copy the columns
    # to exercise contiguous batches with one percentage and both frequencies.
    for p in np.unique(rows["time_percentage"]):
        group = rows[rows["time_percentage"] == p]
        actual = sp.rain_attenuation(*(group[k].copy() for k in path_fields), p)
        np.testing.assert_allclose(actual, group["attenuation"], rtol=1e-12)
