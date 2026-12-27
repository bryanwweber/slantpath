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

    Supply frequency in GHz (1 through 1000), nonnegative rainfall_rate in
    mm/h, path elevation in degrees, and polarization tilt from horizontal
    in degrees (0 horizontal, 90 vertical, 45 circular). All are required.

    Real inputs broadcast together using NumPy rules. Incompatible shapes
    raise ValueError. By default any nonfinite input, frequency outside
    1 to 1000 GHz, or negative rain rate raises ValueError for the whole call.
    Set bounds_error=False to return NaN only at affected positions.
    Both angles may take any finite value. Zero rain gives zero attenuation
    for valid inputs.

    Return a numpy.float64 for a scalar result or a float64 array with
    the broadcast shape.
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
