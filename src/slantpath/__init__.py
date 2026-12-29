"""Radio-wave propagation and atmospheric attenuation along paths between Earth and satellites."""

import warnings
from typing import Literal

import numpy as np
from numpy import inf
from numpy.typing import ArrayLike, NDArray

from . import _core

__all__ = ["specific_attenuation"]


def _prepare_input(
    name: str,
    value: ArrayLike,
    *,
    mask: bool,
    lower: float = -inf,
    upper: float = inf,
    lower_exclusive: bool = False,
    upper_exclusive: bool = False,
) -> ArrayLike:
    # Validate at the original precision and shape, before broadcasting.
    if isinstance(value, int | float):
        low = high = value
    else:
        array = np.asarray(value)
        if array.dtype.kind not in "biuf":
            raise TypeError(f"{name} must contain real numbers")
        if not array.size:
            return array
        if mask:
            # Zig already masks nonfinite angles and negative rain rates.
            # Keep those arrays strided unless narrowing can hide a violation.
            wide = array.dtype.kind == "f" and array.itemsize > 8
            if not wide and upper == inf and lower in (-inf, 0) and not lower_exclusive:
                return array
            valid = array > lower if lower_exclusive else array >= lower
            valid = valid & (array < upper if upper_exclusive else array <= upper)
            with np.errstate(over="ignore", under="ignore"):
                narrowed = array.astype(np.float64, copy=False)
            # Rounding onto an excluded endpoint also violates the domain.
            if lower_exclusive:
                valid = valid & (narrowed > lower)
            if upper_exclusive:
                valid = valid & (narrowed < upper)
            return np.where(valid, narrowed, np.nan)
        value = array
        low, high = array.min(), array.max()

    try:
        finite = -inf < float(low) <= float(high) < inf
    except OverflowError:
        # Arbitrary-precision Python integers can exceed the float64 range.
        finite = False
    if not finite:
        if mask:
            return np.nan
        raise ValueError(
            f"{name} contains NaN, infinity, or a value too large for float64. "
            'Supply finite values within the float64 range or use bounds_error="nan" '
            "to mask affected results."
        )
    if low < lower or (lower_exclusive and float(low) <= lower):
        if mask:
            return np.nan
        relation = "greater than" if lower_exclusive else "at least"
        raise ValueError(f"{name} must be {relation} {lower}")
    if high > upper or (upper_exclusive and float(high) >= upper):
        if mask:
            return np.nan
        relation = "less than" if upper_exclusive else "at most"
        raise ValueError(f"{name} must be {relation} {upper}")
    return value


def specific_attenuation(
    frequency: ArrayLike,
    rainfall_rate: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
    *,
    bounds_error: Literal["raise", "nan", "warn", "suppress"] = "raise",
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
    if bounds_error not in ("raise", "nan", "warn", "suppress"):
        raise ValueError("bounds_error must be 'raise', 'nan', 'warn', or 'suppress'")

    mask = bounds_error == "nan"
    if bounds_error in ("warn", "suppress"):
        # The fit takes log10(frequency), so zero is excluded even here.
        frequency = _prepare_input(
            "frequency",
            frequency,
            mask=False,
            lower=0,
            lower_exclusive=True,
        )
    else:
        frequency = _prepare_input(
            "frequency", frequency, mask=mask, lower=1, upper=1000
        )
    result = _core.specific_attenuation(
        frequency,
        _prepare_input("rainfall_rate", rainfall_rate, mask=mask, lower=0),
        _prepare_input("elevation", elevation, mask=mask),
        _prepare_input("polarization", polarization, mask=mask),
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
