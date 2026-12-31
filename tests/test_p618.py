"""Public API and ufunc behavior for fixed-path rain loss."""

import warnings

import numpy as np
import pytest

import slantpath as sp
from slantpath import _core


def loss(*, bounds_error="raise", **overrides):
    inputs = {
        "frequency": 20,
        "elevation": 35,
        "polarization": 45,
        "latitude": -25,
        "station_height": 0.5,
        "rain_height": 5,
        "rainfall_rate_001": 30,
        "time_percentage": 0.01,
    }
    return sp.rain_attenuation(**(inputs | overrides), bounds_error=bounds_error)


def test_positional_inputs() -> None:
    assert sp.rain_attenuation(20, 35, 45, -25, 0.5, 5, 30, 0.01) == loss()
    with pytest.raises(TypeError, match="time_percentage"):
        sp.rain_attenuation(20, 35, 45, -25, 0.5, 5, 30)  # ty: ignore[missing-argument]


def test_grid_and_scalar() -> None:
    frequencies = np.array([1, 20, 55])[::-1]
    percentages = np.array([0.001, 0.01, 1, 5])[::-1]
    grid = loss(frequency=frequencies[:, None], time_percentage=percentages)
    assert grid.shape == (3, 4)
    assert grid.dtype == np.float64
    for i, f in enumerate(frequencies):
        for j, p in enumerate(percentages):
            scalar = loss(frequency=f, time_percentage=p)
            assert isinstance(scalar, np.float64)
            assert grid[i, j] == pytest.approx(scalar, rel=1e-12)


def test_zero_loss_and_endpoints() -> None:
    losses = loss(
        elevation=[0, 90, 5],
        latitude=[-90, 90, 0],
        station_height=[-0.5, 5, 6],
        rainfall_rate_001=[0, 10, 20],
    )
    np.testing.assert_equal(losses, [0, 0, 0])


def test_signed_byte_strides() -> None:
    rain = np.linspace(1, 50, 12)[::-2]
    storage = np.full(12, -1.0)
    assert isinstance(_core.rain_attenuation, np.ufunc)
    _core.rain_attenuation(20, 35, 45, -25, 0.5, 5, rain, 0.01, out=storage[::-2])
    expected = [loss(rainfall_rate_001=r) for r in rain]
    np.testing.assert_allclose(storage[::-2], expected, rtol=1e-12)
    np.testing.assert_equal(storage[::2], -1)


@pytest.mark.parametrize("mode", ["raise", "nan", "warn", "suppress"])
def test_shapes_and_types(mode) -> None:
    assert loss(
        frequency=np.empty((0, 1)), time_percentage=[1, 2], bounds_error=mode
    ).shape == (0, 2)
    with pytest.raises(ValueError, match="broadcast"):
        loss(frequency=[1, 2], latitude=[1, 2, 3], bounds_error=mode)
    with pytest.raises(TypeError, match="latitude"):
        loss(latitude=1j, bounds_error=mode)


@pytest.mark.parametrize("mode", [True, False, "ignore"])
def test_reject_unknown_mode(mode) -> None:
    with pytest.raises(ValueError, match="bounds_error"):
        loss(bounds_error=mode)


@pytest.mark.parametrize(
    ("name", "invalid"),
    [
        ("frequency", 0),
        ("frequency", np.inf),
        ("elevation", -1),
        ("elevation", 91),
        ("latitude", -91),
        ("latitude", 91),
        ("polarization", np.nan),
        ("station_height", np.inf),
        ("rain_height", -np.inf),
        ("rainfall_rate_001", -1),
        ("time_percentage", 0),
        ("time_percentage", 101),
        ("time_percentage", np.nan),
    ],
)
def test_invalid_mixed_batch(name, invalid) -> None:
    # Invalid inputs take precedence even on paths above the rain layer.
    inputs = {"rain_height": [0, 0]}
    inputs[name] = [0 if name == "rain_height" else 1, invalid]
    for mode in ("raise", "warn", "suppress"):
        with pytest.raises(ValueError, match=name):
            loss(**inputs, bounds_error=mode)
    with np.errstate(all="raise"):
        np.testing.assert_equal(loss(**inputs, bounds_error="nan"), [0, np.nan])


@pytest.mark.parametrize(
    ("f", "p"), [(0.9, 1), (56, 1), (20, 0.0009), (20, 6), (56, 6)]
)
def test_extrapolation(f, p) -> None:
    inputs = {"frequency": [20, f], "time_percentage": [0.01, p]}
    with pytest.raises(ValueError, match=r"frequency|time_percentage"):
        loss(**inputs)
    np.testing.assert_equal(loss(**inputs, bounds_error="nan"), [loss(), np.nan])
    with pytest.warns(UserWarning, match="P.618-14") as caught:
        warned = loss(**inputs, bounds_error="warn")
    messages = [str(w.message) for w in caught]
    assert sum("frequency" in m for m in messages) == int(not 1 <= f <= 55)
    assert sum("time_percentage" in m for m in messages) == int(not 0.001 <= p <= 5)
    assert all(w.filename == __file__ for w in caught)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        silent = loss(**inputs, bounds_error="suppress")
        loss(bounds_error="warn")
        loss(frequency=56, time_percentage=[], bounds_error="warn")
    np.testing.assert_equal(warned, silent)
    assert np.isfinite(silent).all()
    assert silent[1] != loss(
        frequency=np.clip(f, 1, 55), time_percentage=np.clip(p, 0.001, 5)
    )


def test_one_warning_per_parameter_across_grid() -> None:
    with pytest.warns(UserWarning, match="P.618-14") as caught:
        loss(frequency=[[0.9], [56]], time_percentage=[0.0009, 6], bounds_error="warn")
    assert len(caught) == 2
    assert "frequency" in str(caught[0].message)
    assert "time_percentage" in str(caught[1].message)


def test_float64_time_endpoint() -> None:
    endpoint = 0.001
    below = np.nextafter(endpoint, 0)
    expected = loss(time_percentage=endpoint)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert loss(time_percentage=endpoint, bounds_error="warn") == expected
    with pytest.raises(ValueError, match="time_percentage"):
        loss(time_percentage=below)
    with pytest.warns(UserWarning, match="P.618-14"):
        loss(time_percentage=below, bounds_error="warn")
    np.testing.assert_equal(
        loss(time_percentage=[below, endpoint], bounds_error="nan"), [np.nan, expected]
    )


@pytest.mark.parametrize("rate", [0, 30])
def test_fixed_path_masked_percentages(rate) -> None:
    percentages = [0.001, np.nan, 0, 0.01, 0.1, 1, 5, 6]
    with np.errstate(all="raise"):
        actual = loss(
            rainfall_rate_001=rate, time_percentage=percentages, bounds_error="nan"
        )
        expected = [
            loss(rainfall_rate_001=rate, time_percentage=p, bounds_error="nan")
            for p in percentages
        ]
        np.testing.assert_allclose(actual, expected, rtol=1e-12)
        assert np.isnan(
            loss(latitude=91, time_percentage=percentages, bounds_error="nan")
        ).all()


def test_strided_probability_sweep() -> None:
    percentages = np.geomspace(0.001, 5, 35)[::-2]
    storage = np.full(2 * percentages.size, -1.0)
    _core.rain_attenuation(20, 35, 45, -25, 0.5, 5, 30, percentages, out=storage[::-2])
    expected = [loss(time_percentage=p) for p in percentages]
    np.testing.assert_allclose(storage[::-2], expected, rtol=1e-12)
    np.testing.assert_equal(storage[::2], -1)


def test_probability_sweep_extrapolation() -> None:
    percentages = [0.0009, 0.01, 0.999, 1, 6]
    with pytest.raises(ValueError, match="time_percentage"):
        loss(time_percentage=percentages)
    with pytest.warns(UserWarning, match="time_percentage") as caught:
        actual = loss(time_percentage=percentages, bounds_error="warn")
    assert len(caught) == 1
    expected = [loss(time_percentage=p, bounds_error="suppress") for p in percentages]
    np.testing.assert_allclose(actual, expected, rtol=1e-12)


def test_fully_masked_sweep_skips_path_calculation() -> None:
    # The long horizontal path would underflow in Step 6 if evaluated.
    with np.errstate(all="raise"):
        result = sp.rain_attenuation(
            20, 0, 45, -25, 0, 8, 30, [0, 6], bounds_error="nan"
        )
    np.testing.assert_equal(result, [np.nan, np.nan])


def test_leading_masked_percentages() -> None:
    percentages = np.array([0.01, 0.1, 6, np.nan])[::-1]
    actual = loss(time_percentage=percentages, bounds_error="nan")
    np.testing.assert_allclose(
        actual, [np.nan, np.nan, loss(time_percentage=0.1), loss()], rtol=1e-12
    )


@pytest.mark.parametrize("fixed_frequency", [True, False])
@pytest.mark.parametrize("fixed_percentage", [True, False])
@pytest.mark.parametrize("fixed_elevation", [True, False])
@pytest.mark.parametrize("fixed_tilt", [True, False])
def test_many_paths(
    fixed_frequency, fixed_percentage, fixed_elevation, fixed_tilt
) -> None:
    frequency = 20 if fixed_frequency else np.linspace(5, 50, 7)
    percentage = 0.1 if fixed_percentage else np.geomspace(0.001, 5, 7)
    elevation = 35 if fixed_elevation else np.array([90, 45, 24, 3, 30, 15, 5])[::-1]
    tilt = -210 if fixed_tilt else np.array([0, -45, 90, 1, 225, 20, -210])[::-1]
    rain = [0, 30, 50, -1, 10, 0, 20]
    with np.errstate(all="raise"):
        actual = loss(
            frequency=frequency,
            elevation=elevation,
            polarization=tilt,
            rainfall_rate_001=rain,
            time_percentage=percentage,
            bounds_error="nan",
        )
        expected = [
            loss(
                frequency=f,
                elevation=e,
                polarization=t,
                rainfall_rate_001=r,
                time_percentage=p,
                bounds_error="nan",
            )
            for f, e, t, r, p in np.broadcast(
                frequency, elevation, tilt, rain, percentage
            )
        ]
    np.testing.assert_allclose(actual, expected, rtol=1e-12)


def test_dry_paths_skip_shared_terms() -> None:
    with np.errstate(all="raise"):
        actual = loss(
            frequency=1e-20,
            elevation=[20, 45, 10, 15],
            rainfall_rate_001=0,
            time_percentage=np.finfo(float).smallest_subnormal,
            bounds_error="suppress",
        )
    np.testing.assert_equal(actual, [0, 0, 0, 0])


@pytest.mark.parametrize("percentage", [0.001, 0.01, 0.1, 1.0])
@pytest.mark.parametrize("fixed_frequency", [False, True])
def test_odd_batch_and_fallback(percentage, fixed_frequency) -> None:
    # Exercise a contiguous prefix before a dry or masked lane, then a tail.
    frequency = 20 if fixed_frequency else np.linspace(5, 50, 17)
    elevation = np.linspace(5, 85, 17)
    with np.errstate(all="raise"):
        for rate in (30, 0, np.nan):
            rain = np.linspace(10, 70, 17)
            rain[9] = rate
            inputs = (frequency, elevation, 45, -25, 0.5, 5, rain, percentage)
            actual = sp.rain_attenuation(*inputs, bounds_error="nan")
            expected = [
                sp.rain_attenuation(*link, bounds_error="nan")
                for link in np.broadcast(*inputs)
            ]
            np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=0)


def test_odd_probability_sweep_and_fallback() -> None:
    with np.errstate(all="raise"):
        for middle in (0.1, 0.01, np.nan):
            percentages = np.geomspace(0.001, 5, 17)
            percentages[9] = middle
            actual = loss(time_percentage=percentages, bounds_error="nan")
            expected = [
                loss(time_percentage=p, bounds_error="nan") for p in percentages
            ]
            np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=0)


def test_batch_geometry_fallback_and_beta_thresholds() -> None:
    elevation = [5, 24, 25, 85, 0, 4.99, 90, 35, 50]
    latitude = [0, -35, 35, -36, 36, 0, -10, 20, 60]
    tilt = [45, 90, -45, 0, 0, 45, 90, 180, -210]
    with np.errstate(all="raise"):
        actual = loss(
            elevation=elevation,
            latitude=latitude,
            polarization=tilt,
            time_percentage=0.1,
        )
        expected = [
            loss(elevation=e, latitude=lat, polarization=t, time_percentage=0.1)
            for e, lat, t in zip(elevation, latitude, tilt, strict=True)
        ]
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=0)
