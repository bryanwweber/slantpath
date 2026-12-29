"""P.838-3 validation using synthetic link geometries and rain rates."""

import numpy as np
import pytest
from numpy.typing import ArrayLike

import slantpath as sp

from .p838_reference import reference

# Allow for differences in transcendental functions and cancellation in
# Table 4. Keep zero rainfall exact.
RTOL = 1e-12


@pytest.mark.parametrize(
    ("frequency", "rate", "elevation", "polarization"),
    [
        (20, 25, 35, 45),
        ([[20], [30]], [5, 25, 50], 35, 45),
        ([1, 5, 37, 1000], (0, 2, 10, 80), [0, 30, 60, 90], (90, 0, 45, -20)),
    ],
)
def test_agreement_with_reference(
    frequency: ArrayLike, rate: ArrayLike, elevation: ArrayLike, polarization: ArrayLike
) -> None:
    args = (frequency, rate, elevation, polarization)
    np.testing.assert_allclose(
        sp.specific_attenuation(*args), reference(*args), rtol=RTOL
    )


def test_large_batch() -> None:
    rng = np.random.default_rng(838)
    size = 100_003
    args = (
        np.geomspace(1, 1000, size),
        rng.uniform(0, 200, size),
        rng.uniform(0, 90, size),
        rng.uniform(-90, 90, size),
    )
    np.testing.assert_allclose(
        sp.specific_attenuation(*args), reference(*args), rtol=RTOL
    )


def test_large_angle_periodicity() -> None:
    angles = np.array([1e18, -1e18, np.finfo(np.float64).max])
    reduced = angles % 180
    for original, equivalent in [
        ((angles, 0), (reduced, 0)),
        ((0, angles), (0, reduced)),
    ]:
        np.testing.assert_allclose(
            sp.specific_attenuation(5, 25, *original),
            sp.specific_attenuation(5, 25, *equivalent),
            rtol=RTOL,
        )


def test_extrapolation_uses_unclipped_frequencies() -> None:
    for frequency in (0.9, 1001.0, np.array([0.9, 20, 1001])[::-1]):
        args = (frequency, [1, 5, 25], 35, 45)
        np.testing.assert_allclose(
            sp.specific_attenuation(*args, bounds_error="suppress"),
            reference(*args),
            rtol=RTOL,
        )
