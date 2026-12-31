"""Radio-wave propagation and atmospheric attenuation along paths between Earth and satellites."""

import warnings

import numpy as np
from numpy.typing import ArrayLike, NDArray

from . import _bounds, _core, data

__all__ = ["data", "rain_attenuation", "specific_attenuation"]

# ITU-R P.618-14 §2.2.1.1, Step 10 gives the annual exceedance range in percent.
_MIN_TIME_PERCENTAGE = 0.001


def specific_attenuation(
    frequency: ArrayLike,
    rainfall_rate: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
    *,
    bounds_error: _bounds.BoundsMode = "raise",
) -> np.float64 | NDArray[np.float64]:
    """Compute specific rain attenuation in dB/km using ITU-R P.838-3.

    The four required inputs accept real scalars, sequences, or arrays.
    They must be finite and follow NumPy broadcasting rules. Both elevation
    and polarization may be negative.

    Args:
        frequency: Signal frequency in GHz, from 1 to 1000 inclusive.
        rainfall_rate: Rain rate in mm/h, at least zero.
        elevation: Path elevation in degrees.
        polarization: Polarization tilt from horizontal in degrees. Use 0 for
            horizontal, 90 for vertical, or 45 for circular polarization.
        bounds_error: `"raise"` (default) rejects frequencies outside 1 to 1000 GHz.
            `"nan"` returns NaN at affected positions, including invalid inputs.
            `"warn"` extrapolates positive frequencies with one UserWarning per
            call. `"suppress"` extrapolates silently. Extrapolated results are
            outside the recommendation's range of validity. All modes except
            `"nan"` reject nonpositive frequencies, negative rainfall rates,
            and nonfinite inputs.

    Returns:
        Specific attenuation in dB/km. A scalar result is a `numpy.float64`.
        Otherwise the result is a `float64` array with the broadcast shape.
        Zero rain gives zero attenuation for valid inputs.

    Raises:
        ValueError: Incompatible shapes, unknown mode, or inputs rejected
            by the selected mode.
        TypeError: A model input contains non-real values.
    """
    _bounds.check_mode(bounds_error)
    mask = bounds_error == "nan"
    frequency = _bounds.prepare_frequency(frequency, bounds_error, 1000)
    result = _core.specific_attenuation(
        frequency,
        _bounds.prepare_input("rainfall_rate", rainfall_rate, mask=mask, lower=0),
        _bounds.prepare_input("elevation", elevation, mask=mask),
        _bounds.prepare_input("polarization", polarization, mask=mask),
        dtype=np.float64,
    )
    if bounds_error == "warn" and np.size(result):
        frequencies = np.asarray(frequency)
        if frequencies.min() < 1 or frequencies.max() > 1000:
            warnings.warn(
                "Extrapolating P.838-3 outside the frequency range of 1 to 1000 GHz",
                UserWarning,
                stacklevel=2,
            )
    return result


def rain_attenuation(
    frequency: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
    latitude: ArrayLike,
    station_height: ArrayLike,
    rain_height: ArrayLike,
    rainfall_rate_001: ArrayLike,
    time_percentage: ArrayLike,
    *,
    bounds_error: _bounds.BoundsMode = "raise",
) -> np.float64 | NDArray[np.float64]:
    """Predict fixed-path rain attenuation in dB using ITU-R P.618-14 §2.2.1.1.

    Supply finite real scalars, sequences, or arrays. All eight model inputs
    broadcast together. For 99.99% availability considering rain alone,
    request `time_percentage=0.01`.

    Args:
        frequency: Signal frequency in GHz, from 1 to 55 inclusive.
        elevation: Path elevation above the horizon in degrees, from 0 to 90.
        polarization: Signed tilt from horizontal in degrees. Use 0 for
            horizontal, 90 for vertical, or 45 for circular polarization.
        latitude: Station latitude in degrees north, from -90 to 90.
        station_height: Station height in km above mean sea level.
        rain_height: Rain height in km above mean sea level.
        rainfall_rate_001: Nonnegative one-minute rainfall rate in mm/h
            exceeded for 0.01% of an average year at the site. For example,
            if this rate is 30 mm/h, use 30 for both a 99.9% and a 99.99%
            availability target.
        time_percentage: Percentage of an average year for which the loss
            is exceeded, from 0.001 to 5 inclusive. Use 0.1 for 99.9%
            availability or 0.01 for 99.99% availability.
        bounds_error: `"raise"` (default) rejects inputs outside the limits.
            `"nan"` masks affected results. `"warn"` and `"suppress"` allow
            extrapolation to positive frequencies and percentages above 0
            through 100. `"warn"` emits one UserWarning for each parameter outside
            its range, regardless of batch size. `"suppress"` extrapolates silently.
            Only `"nan"` permits invalid or nonfinite inputs.

    Returns:
        Rain loss in dB as a `numpy.float64` or a broadcast `float64` array.
        Valid paths have zero loss for zero rainfall or a station at or
        above the rain height.

    Raises:
        ValueError: Incompatible shapes, unknown mode, or inputs rejected
            by the selected mode.
        TypeError: A model input contains non-real values.
    """
    _bounds.check_mode(bounds_error)
    mask = bounds_error == "nan"
    frequency = _bounds.prepare_frequency(frequency, bounds_error, 55)
    extrapolate = bounds_error in ("warn", "suppress")
    time_percentage = _bounds.prepare_input(
        "time_percentage",
        time_percentage,
        mask=mask,
        lower=0 if extrapolate else _MIN_TIME_PERCENTAGE,
        lower_exclusive=extrapolate,
        upper=100 if extrapolate else 5,
    )
    result = _core.rain_attenuation(
        frequency,
        _bounds.prepare_input("elevation", elevation, mask=mask, lower=0, upper=90),
        _bounds.prepare_input("polarization", polarization, mask=mask),
        _bounds.prepare_input("latitude", latitude, mask=mask, lower=-90, upper=90),
        _bounds.prepare_input("station_height", station_height, mask=mask),
        _bounds.prepare_input("rain_height", rain_height, mask=mask),
        _bounds.prepare_input(
            "rainfall_rate_001", rainfall_rate_001, mask=mask, lower=0
        ),
        time_percentage,
        dtype=np.float64,
    )
    if bounds_error == "warn" and np.size(result):
        frequencies = np.asarray(frequency)
        percentages = np.asarray(time_percentage)
        if frequencies.min() < 1 or frequencies.max() > 55:
            warnings.warn(
                "Extrapolating P.618-14 outside the frequency range of 1 to 55 GHz",
                UserWarning,
                stacklevel=2,
            )
        if percentages.min() < _MIN_TIME_PERCENTAGE or percentages.max() > 5:
            warnings.warn(
                "Extrapolating P.618-14 outside the time_percentage range of 0.001% to 5%",
                UserWarning,
                stacklevel=2,
            )
    return result
