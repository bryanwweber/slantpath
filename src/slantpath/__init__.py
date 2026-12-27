"""Radio-wave propagation and atmospheric attenuation along paths between Earth and satellites."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

from . import _core

__all__ = ["specific_attenuation"]


def specific_attenuation(
    frequency: ArrayLike,
    rainfall_rate: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
) -> np.float64 | NDArray[np.float64]:
    """Compute specific rain attenuation in dB/km using ITU-R P.838-3.

    Supply frequency in GHz (1 through 1000), nonnegative rainfall_rate in
    mm/h, path elevation in degrees and polarization tilt from horizontal
    in degrees (0 horizontal, 90 vertical, 45 circular). All are required.

    Real inputs broadcast together using NumPy rules. Incompatible shapes
    raise ValueError. Nonfinite inputs, frequencies outside the model range
    and negative rain rates give NaN at the affected positions. Zero rain
    gives zero attenuation for valid inputs.

    Return a numpy.float64 for a scalar result or a float64 array with
    the broadcast shape.
    """
    return _core.specific_attenuation(
        frequency, rainfall_rate, elevation, polarization, dtype=np.float64
    )
