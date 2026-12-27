"""P.838-3 validation using synthetic link geometries and rain rates."""

import numpy as np
import pytest

import slantpath as sp
from slantpath import _core

from .p838_reference import reference

# Allow for differences in transcendental functions and cancellation in
# Table 4. Keep zero rainfall exact.
RTOL = 1e-12


def test_scalar() -> None:
    for frequency in (20, 20.0, np.float32(20), np.array(20), np.longdouble(20)):
        gamma = sp.specific_attenuation(frequency, 25, 35, 45)
        assert isinstance(gamma, np.float64)
        np.testing.assert_allclose(gamma, reference(20, 25, 35, 45), rtol=RTOL)


def test_grid() -> None:
    gamma = sp.specific_attenuation(
        frequency=np.array([20.0, 30.0])[:, None],
        rainfall_rate=[5, 25, 50],
        elevation=35.0,
        polarization=45.0,
    )
    assert isinstance(gamma, np.ndarray)
    assert gamma.shape == (2, 3)
    assert gamma.dtype == np.float64
    np.testing.assert_allclose(
        gamma, reference([[20], [30]], [5, 25, 50], 35, 45), rtol=RTOL
    )


def test_pairwise_and_scalar_agreement() -> None:
    args = ([1, 5, 37, 1000], (0, 2, 10, 80), [0, 30, 60, 90], (90, 0, 45, -20))
    gamma = sp.specific_attenuation(*args)
    assert isinstance(gamma, np.ndarray)
    assert gamma.shape == (4,)
    np.testing.assert_allclose(gamma, reference(*args), rtol=RTOL)
    scalar = [sp.specific_attenuation(*row) for row in zip(*args, strict=True)]
    np.testing.assert_allclose(gamma, scalar, rtol=RTOL)


def test_empty_and_singleton_axes() -> None:
    gamma = sp.specific_attenuation([20], np.empty((2, 0, 1)), 30, [0, 45])
    assert np.shape(gamma) == (2, 0, 2)
    single = sp.specific_attenuation([20], 10, [[30]], 0)
    assert np.shape(single) == (1, 1)


def test_incompatible_shapes() -> None:
    with pytest.raises(ValueError, match="broadcast"):
        sp.specific_attenuation([10, 20], [1, 2, 3], 0, 45)


def test_complex_input() -> None:
    with pytest.raises(TypeError):
        sp.specific_attenuation(20, 1 + 2j, 0, 45)


def test_invalid_positions() -> None:
    with np.errstate(all="raise"):
        gamma = sp.specific_attenuation(
            [0.999, 1000.01, np.nan, 20, 20, 20, 20, 20],
            [1, 1, 0, -1, np.inf, 1, 1, 0],
            [0, 0, 0, 0, 0, np.inf, 0, 90],
            [0, 0, 0, 0, 0, 0, np.nan, 45],
        )
    np.testing.assert_equal(gamma, [np.nan] * 7 + [0])
    assert np.isnan(sp.specific_attenuation(0, [1, 2], 0, 0)).all()


def test_mixed_strides() -> None:
    frequency = np.arange(1.0, 49.0).reshape(6, 8).T[::2, ::-1]
    rainfall = np.arange(24.0).reshape(4, 6)[:, ::-1]
    elevation = np.arange(4.0)[:, None]
    polarization = np.linspace(0, 90, 12)[::-2]
    args = (frequency, rainfall, elevation, polarization)
    expected = reference(*args)
    np.testing.assert_allclose(sp.specific_attenuation(*args), expected, rtol=RTOL)
    storage = np.full((4, 12), -1.0)
    assert isinstance(_core.specific_attenuation, np.ufunc)
    _core.specific_attenuation(*args, out=storage[:, ::-2])
    np.testing.assert_allclose(storage[:, ::-2], expected, rtol=RTOL)
    np.testing.assert_equal(storage[:, ::2], -1.0)


def test_broadcast_link_with_strided_rain() -> None:
    rain = np.linspace(0.0, 50.0, 31)[::-3]
    storage = np.empty(rain.size * 2)
    _core.specific_attenuation(30, rain, 23, 10, out=storage[::2])
    np.testing.assert_allclose(storage[::2], reference(30, rain, 23, 10), rtol=RTOL)
    assert np.isnan(sp.specific_attenuation(30, rain, np.nan, 10)).all()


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
