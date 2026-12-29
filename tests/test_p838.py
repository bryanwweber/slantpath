"""Public API, input validation, and ufunc layout tests for P.838-3."""

import warnings

import numpy as np
import pytest

import slantpath as sp
from slantpath import _core
from slantpath._bounds import prepare_input


def test_scalar() -> None:
    for frequency in (20, 20.0, np.float32(20), np.array(20), np.longdouble(20)):
        gamma = sp.specific_attenuation(frequency, 25, 35, 45)
        assert isinstance(gamma, np.float64)
        assert gamma == sp.specific_attenuation(20.0, 25, 35, 45)


def test_array_like_converted_once() -> None:
    class Frequencies:
        reads = 0

        def __array__(self, dtype=None, copy=None) -> np.ndarray:
            self.reads += 1
            return np.array([20.0 if self.reads == 1 else 0.0], dtype=dtype)

    frequencies = Frequencies()
    gamma = sp.specific_attenuation(frequencies, 25, 35, 45)
    assert frequencies.reads == 1
    np.testing.assert_equal(gamma, [sp.specific_attenuation(20, 25, 35, 45)])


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
    for i, frequency in enumerate([20, 30]):
        for j, rate in enumerate([5, 25, 50]):
            assert gamma[i, j] == sp.specific_attenuation(frequency, rate, 35, 45)


def test_pairwise_and_scalar_agreement() -> None:
    args = ([1, 5, 37, 1000], (0, 2, 10, 80), [0, 30, 60, 90], (90, 0, 45, -20))
    gamma = sp.specific_attenuation(*args)
    assert isinstance(gamma, np.ndarray)
    assert gamma.shape == (4,)
    scalar = [sp.specific_attenuation(*row) for row in zip(*args, strict=True)]
    np.testing.assert_allclose(gamma, scalar, rtol=1e-12)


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


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("frequency", np.nextafter(1.0, 0.0)),
        ("frequency", np.nextafter(1000.0, np.inf)),
        ("rainfall_rate", -0.01),
        ("rainfall_rate", np.inf),
        ("elevation", -np.inf),
        ("polarization", np.nan),
    ],
)
def test_bounds_error(name: str, value: float) -> None:
    args = [20.0, 0.0, 35.0, -20.0]
    index = ["frequency", "rainfall_rate", "elevation", "polarization"].index(name)
    args[index] = value
    with pytest.raises(ValueError, match=name):
        sp.specific_attenuation(*args)
    assert np.isnan(sp.specific_attenuation(*args, bounds_error="nan"))


@pytest.mark.skipif(
    np.finfo(np.longdouble).maxexp <= np.finfo(np.float64).maxexp,
    reason="long double has the same range as float64",
)
def test_bounds_before_float64_underflow_and_overflow() -> None:
    negative = -np.finfo(np.longdouble).tiny
    with pytest.raises(ValueError, match="rainfall_rate"):
        sp.specific_attenuation(20, negative, 35, 45)
    with np.errstate(all="raise"):
        assert np.isnan(
            sp.specific_attenuation(20, negative, 35, 45, bounds_error="nan")
        )
    with pytest.raises(ValueError, match="elevation"):
        sp.specific_attenuation(20, 1, np.finfo(np.longdouble).max, 0)
    with np.errstate(all="raise"):
        assert np.isnan(
            sp.specific_attenuation(
                20, 1, np.finfo(np.longdouble).max, 0, bounds_error="nan"
            )
        )


@pytest.mark.skipif(
    np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant,
    reason="long double has no extra precision",
)
def test_bounds_before_rounding() -> None:
    below = np.nextafter(np.longdouble(1), 0)
    above = np.nextafter(np.longdouble(1000), np.inf)
    frequency = np.array([below, 20, above])[:, None]
    with pytest.raises(ValueError, match="frequency"):
        sp.specific_attenuation(frequency, 25, 35, 45)
    assert np.isnan(sp.specific_attenuation(below, 25, 35, 45, bounds_error="nan"))
    gamma = sp.specific_attenuation(frequency, [0, 25], 35, 45, bounds_error="nan")
    np.testing.assert_equal(
        gamma,
        [
            [np.nan, np.nan],
            [0, sp.specific_attenuation(20, 25, 35, 45)],
            [np.nan, np.nan],
        ],
    )


@pytest.mark.parametrize("mode", [True, False, np.bool_(True), None, 1, "ignore"])
def test_unknown_mode(mode) -> None:
    with pytest.raises(ValueError, match="bounds_error"):
        sp.specific_attenuation(20, 1, 0, 45, bounds_error=mode)


def test_exclusive_endpoints() -> None:
    values = [0, 1, 2]
    np.testing.assert_equal(
        prepare_input("x", values, mask=True, lower=0, upper=2, lower_exclusive=True),
        [np.nan, 1, 2],
    )
    np.testing.assert_equal(
        prepare_input("x", values, mask=True, lower=0, upper=2, upper_exclusive=True),
        [0, 1, np.nan],
    )
    with pytest.raises(ValueError, match="greater than 0"):
        prepare_input("x", 0, mask=False, lower=0, lower_exclusive=True)
    with pytest.raises(ValueError, match="less than 2"):
        prepare_input("x", values, mask=False, upper=2, upper_exclusive=True)


@pytest.mark.skipif(
    np.finfo(np.longdouble).maxexp <= np.finfo(np.float64).maxexp,
    reason="long double has the same range as float64",
)
def test_exclusive_bounds_after_narrowing() -> None:
    smallest = np.longdouble(np.finfo(np.float64).smallest_subnormal)
    rounds_to_zero = smallest / 4
    rounds_to_positive = 3 * smallest / 4
    with pytest.raises(ValueError, match="frequency must be greater than 0"):
        sp.specific_attenuation(rounds_to_zero, 0, 35, 45, bounds_error="suppress")
    assert (
        sp.specific_attenuation(rounds_to_positive, 0, 35, 45, bounds_error="suppress")
        == 0
    )
    np.testing.assert_equal(
        prepare_input(
            "x",
            [-rounds_to_zero, -rounds_to_positive],
            mask=True,
            upper=0,
            upper_exclusive=True,
        ),
        [np.nan, -float(smallest)],
    )


@pytest.mark.parametrize("dtype", [np.float16, np.float32, np.float64])
def test_extrapolation_excludes_zero_frequency(dtype) -> None:
    with pytest.raises(ValueError, match="frequency"):
        sp.specific_attenuation(
            np.array([0, 20], dtype=dtype), 0, 35, 45, bounds_error="suppress"
        )
    assert (
        sp.specific_attenuation(
            np.finfo(dtype).smallest_subnormal, 0, 35, 45, bounds_error="suppress"
        )
        == 0
    )


@pytest.mark.parametrize("mode", ["raise", "warn", "suppress"])
@pytest.mark.parametrize(
    ("index", "invalid"),
    [(0, 0), (0, -1), (0, np.inf), (1, -1), (1, np.nan), (2, np.inf), (3, np.nan)],
)
def test_invalid_batch(mode, index, invalid) -> None:
    args = [[20.0, 20.0], [25.0, 0.0], [35.0, 35.0], [45.0, 45.0]]
    args[index][1] = invalid
    name = ["frequency", "rainfall_rate", "elevation", "polarization"][index]
    with pytest.raises(ValueError, match=name):
        sp.specific_attenuation(*args, bounds_error=mode)
    np.testing.assert_equal(
        sp.specific_attenuation(*args, bounds_error="nan"),
        [sp.specific_attenuation(20, 25, 35, 45), np.nan],
    )


@pytest.mark.parametrize("mode", ["raise", "warn", "suppress"])
def test_scalar_outside_float64_range(mode) -> None:
    frequency = 10**400
    with pytest.raises(
        ValueError, match=r'frequency.*too large for float64.*bounds_error="nan"'
    ):
        sp.specific_attenuation(frequency, 25, 35, 45, bounds_error=mode)
    assert np.isnan(sp.specific_attenuation(frequency, 25, 35, 45, bounds_error="nan"))


def test_extrapolation_warnings() -> None:
    with pytest.warns(UserWarning, match="P.838-3") as caught:
        result = sp.specific_attenuation(
            [[0.9], [20], [1001]], [1, 25], 35, 45, bounds_error="warn"
        )
    assert len(caught) == 1
    assert caught[0].filename == __file__
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        silent = sp.specific_attenuation(
            [[0.9], [20], [1001]], [1, 25], 35, 45, bounds_error="suppress"
        )
        np.testing.assert_equal(result, silent)
        sp.specific_attenuation([1, 1000], 25, 35, 45, bounds_error="warn")
        sp.specific_attenuation(1001, [], 35, 45, bounds_error="warn")
        with pytest.raises(ValueError, match="rainfall_rate"):
            sp.specific_attenuation(1001, -1, 35, 45, bounds_error="warn")


def test_nan_mode_does_not_suppress_other_errors() -> None:
    with pytest.raises(ValueError, match="broadcast"):
        sp.specific_attenuation([0, 20], [1, 2, 3], 35, 45, bounds_error="nan")
    with pytest.raises(TypeError):
        sp.specific_attenuation(20, 1j, 35, 45, bounds_error="nan")


def test_invalid_grid() -> None:
    frequencies = np.array([[20.0], [1001.0]])
    with pytest.raises(ValueError, match="frequency"):
        sp.specific_attenuation(frequencies, [0, 5], 35, 45)
    gamma = sp.specific_attenuation(frequencies, [0, 5], 35, 45, bounds_error="nan")
    np.testing.assert_allclose(
        gamma,
        [[0, sp.specific_attenuation(20, 5, 35, 45)], [np.nan, np.nan]],
        rtol=1e-12,
    )
    with pytest.raises(ValueError, match="rainfall_rate"):
        sp.specific_attenuation(20, [1, np.nan, 2], 35, 45)
    with pytest.raises(ValueError, match="frequency"):
        sp.specific_attenuation(0, [], 35, 45)


def test_invalid_positions() -> None:
    with np.errstate(all="raise"):
        gamma = sp.specific_attenuation(
            [0.999, 1000.01, np.nan, 20, 20, 20, 20, 20],
            [1, 1, 0, -1, np.inf, 1, 1, 0],
            [0, 0, 0, 0, 0, np.inf, 0, 90],
            [0, 0, 0, 0, 0, 0, np.nan, 45],
            bounds_error="nan",
        )
    np.testing.assert_equal(gamma, [np.nan] * 7 + [0])
    assert np.isnan(sp.specific_attenuation(0, [1, 2], 0, 0, bounds_error="nan")).all()


def test_mixed_strides() -> None:
    frequency = np.arange(1.0, 49.0).reshape(6, 8).T[::2, ::-1]
    rainfall = np.arange(24.0).reshape(4, 6)[:, ::-1]
    elevation = np.arange(4.0)[:, None]
    polarization = np.linspace(0, 90, 12)[::-2]
    args = (frequency, rainfall, elevation, polarization)
    expected = sp.specific_attenuation(*(a.copy() for a in args))
    np.testing.assert_allclose(sp.specific_attenuation(*args), expected, rtol=1e-12)
    storage = np.full((4, 12), -1.0)
    assert isinstance(_core.specific_attenuation, np.ufunc)
    _core.specific_attenuation(*args, out=storage[:, ::-2])
    np.testing.assert_allclose(storage[:, ::-2], expected, rtol=1e-12)
    np.testing.assert_equal(storage[:, ::2], -1.0)


def test_broadcast_link_with_strided_rain() -> None:
    rain = np.linspace(0.0, 50.0, 31)[::-3]
    storage = np.empty(rain.size * 2)
    _core.specific_attenuation(30, rain, 23, 10, out=storage[::2])
    np.testing.assert_allclose(
        storage[::2], sp.specific_attenuation(30, rain.copy(), 23, 10), rtol=1e-12
    )
    assert np.isnan(
        sp.specific_attenuation(30, rain, np.nan, 10, bounds_error="nan")
    ).all()
