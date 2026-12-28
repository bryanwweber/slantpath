"""Radio-wave propagation and atmospheric attenuation along paths between Earth and satellites."""

import numpy as np
from numpy import inf
from numpy.typing import ArrayLike, NDArray

from . import _core

__all__ = ["specific_attenuation"]


def _prepare_input(
    name: str,
    value: ArrayLike,
    bounds_error: bool,
    lower: float = -inf,
    upper: float = inf,
) -> ArrayLike:
    # Check each input at its original shape, including on empty grids.
    if isinstance(value, int | float):
        if not bounds_error:
            return value
        low = high = value
        finite = -inf < value < inf
    else:
        array = np.asarray(value)
        if array.dtype.kind not in "biuf":
            raise TypeError(f"{name} must contain real numbers")
        if not bounds_error:
            # A cast can round an out-of-range value onto a valid endpoint.
            # Mask before narrowing, without expanding the broadcast shape.
            if array.dtype.kind == "f" and array.itemsize > 8:
                valid = (array >= lower) & (array <= upper)
                with np.errstate(over="ignore", under="ignore"):
                    return np.where(valid, array, np.nan).astype(np.float64)
            return array
        if not array.size:
            return array
        value = array
        low, high = array.min(), array.max()
        # Check finiteness at the ufunc's precision, but keep the original
        # extrema for bounds checks. NumPy min and max propagate NaN.
        finite = -inf < float(low) <= float(high) < inf

    if not finite:
        raise ValueError(f"{name} must be finite")
    if low < lower or high > upper:
        if upper == inf:
            raise ValueError(f"{name} must be at least {lower}")
        raise ValueError(f"{name} must be between {lower} and {upper} inclusive")
    return value


def specific_attenuation(
    frequency: ArrayLike,
    rainfall_rate: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
    *,
    bounds_error: bool = True,
) -> np.float64 | NDArray[np.float64]:
    """Compute specific rain attenuation in dB/km using ITU-R P.838-3.

    The four required inputs accept real scalars, sequences, or arrays.
    They must be finite and follow NumPy broadcasting rules.

    Args:
        frequency: Signal frequency in GHz, from 1 to 1000 inclusive.
        rainfall_rate: Rain rate in mm/h, at least zero.
        elevation: Path elevation in degrees. Any finite angle is accepted.
        polarization: Polarization tilt from horizontal in degrees. Use 0 for
            horizontal, 90 for vertical, or 45 for circular polarization.
            Any finite angle is accepted.
        bounds_error: By default, reject the entire call for any nonfinite or
            out-of-range input. Set this keyword to `False` to return `NaN`
            at each affected position. Type and shape errors still raise.

    Returns:
        Specific attenuation in dB/km. A scalar result is a `numpy.float64`.
        Otherwise the result is a `float64` array with the broadcast shape.
        Zero rain gives zero attenuation for valid inputs.

    Raises:
        ValueError: The input shapes cannot broadcast, or `bounds_error=True`
            and an input is nonfinite or outside its limits.
        TypeError: A model input contains non-real values or `bounds_error`
            is not a boolean.
    """
    if not isinstance(bounds_error, bool | np.bool_):
        raise TypeError("bounds_error must be a boolean")
    return _core.specific_attenuation(
        _prepare_input("frequency", frequency, bounds_error, 1, 1000),
        _prepare_input("rainfall_rate", rainfall_rate, bounds_error, 0),
        _prepare_input("elevation", elevation, bounds_error),
        _prepare_input("polarization", polarization, bounds_error),
        dtype=np.float64,
    )
