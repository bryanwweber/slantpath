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
