"""Input validation shared by the propagation models."""

from typing import Literal

import numpy as np
from numpy import inf
from numpy.typing import ArrayLike

type BoundsMode = Literal["raise", "nan", "warn", "suppress"]

# Avoid constructing a union for every input on small calls.
_SCALAR_TYPES = (int, float)


def prepare_input(
    name: str,
    value: ArrayLike,
    *,
    mask: bool,
    lower: float = -inf,
    upper: float = inf,
    lower_exclusive: bool = False,
    upper_exclusive: bool = False,
) -> ArrayLike:
    """Convert to float64 and check bounds before broadcasting."""
    if isinstance(value, _SCALAR_TYPES):
        try:
            value = float(value)
        except OverflowError:
            # Python integers can exceed the range of float64.
            value = inf
        low = high = value
    else:
        array = np.asarray(value)
        if array.dtype.kind not in "biuf":
            raise TypeError(f"{name} must contain real numbers")
        if array.dtype != np.float64:
            with np.errstate(over="ignore", under="ignore"):
                array = array.astype(np.float64)
        if not array.size:
            return array
        if mask:
            # Zig already masks nonfinite inputs and negative rain rates.
            if upper == inf and lower in (-inf, 0) and not lower_exclusive:
                return array
            valid = array > lower if lower_exclusive else array >= lower
            valid &= array < upper if upper_exclusive else array <= upper
            return np.where(valid, array, np.nan)
        value = array
        low, high = array.min(), array.max()

    if not -inf < low <= high < inf:
        if mask:
            return np.nan
        raise ValueError(
            f"{name} contains NaN, infinity, or a value too large for float64. "
            'Supply finite values within the float64 range or use bounds_error="nan" '
            "to mask affected results."
        )
    if low < lower or (lower_exclusive and low == lower):
        if mask:
            return np.nan
        relation = "greater than" if lower_exclusive else "at least"
        raise ValueError(f"{name} must be {relation} {lower}")
    if high > upper or (upper_exclusive and high == upper):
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
