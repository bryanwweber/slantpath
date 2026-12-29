"""Input validation shared by the propagation models."""

from typing import Literal

import numpy as np
from numpy import inf
from numpy.typing import ArrayLike

type BoundsMode = Literal["raise", "nan", "warn", "suppress"]


def prepare_input(
    name: str,
    value: ArrayLike,
    *,
    mask: bool,
    lower: float | np.longdouble = -inf,
    upper: float = inf,
    lower_exclusive: bool = False,
    upper_exclusive: bool = False,
) -> ArrayLike:
    """Check bounds before broadcasting, masking invalid positions when requested.

    Compare at the input precision so float64 conversion cannot hide a
    violation. Also reject values that round onto an excluded endpoint.
    """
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


def check_mode(bounds_error: str) -> None:
    """Reject unsupported bounds modes before processing model inputs."""
    if bounds_error not in ("raise", "nan", "warn", "suppress"):
        raise ValueError("bounds_error must be 'raise', 'nan', 'warn', or 'suppress'")


def prepare_frequency(value: ArrayLike, mode: BoundsMode, upper: float) -> ArrayLike:
    """Enforce 1 GHz through the model limit, or positivity for extrapolation."""
    if mode in ("warn", "suppress"):
        # The fit takes log10(frequency), so zero is excluded even here.
        return prepare_input(
            "frequency", value, mask=False, lower=0, lower_exclusive=True
        )
    return prepare_input("frequency", value, mask=mode == "nan", lower=1, upper=upper)
