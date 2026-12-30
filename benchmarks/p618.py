"""Measure time and peak allocations for public P.618 predictions."""

import platform
import tracemalloc
from collections.abc import Callable, Iterator
from functools import partial
from statistics import median
from timeit import repeat

import numpy as np
from numpy.typing import ArrayLike

import slantpath as sp

type Inputs = tuple[
    ArrayLike,
    ArrayLike,
    ArrayLike,
    ArrayLike,
    ArrayLike,
    ArrayLike,
    ArrayLike,
    ArrayLike,
]

# Shape each site grid so the same number of links is timed in every layout.
SHAPES = ((4, 4), (8, 8), (16, 16), (100, 1000), (1000, 1000))


def many_paths() -> Iterator[tuple[str, Inputs]]:
    """Broadcast one or four percentages over the same 100,000 paths."""
    x = np.linspace(0, 1, 100_000)
    frequency = 5 + 45 * x
    elevation = 5 + 80 * x
    tilt = 90 * x
    sites = (-60 + 120 * x, 2 * x, 4 + x, 10 + 90 * x)
    yield "varying", (frequency, elevation, tilt, *sites, 0.1)
    yield "fixed_freq", (20.0, elevation, tilt, *sites, 0.1)
    yield "fixed_tilt", (20.0, elevation, 45.0, *sites, 0.1)
    yield "fixed_angles", (20.0, 35.0, 45.0, *sites, 0.1)
    percentages = np.array([0.001, 0.01, 0.1, 1.0])[:, None]
    yield "varying_4", (frequency, elevation, tilt, *sites, percentages)
    yield "fixed_freq_4", (20.0, elevation, tilt, *sites, percentages)


def cases() -> Iterator[tuple[str, Inputs]]:
    """Yield inputs in rain_attenuation argument order, outside the timed loop."""
    path = (35.0, 45.0, -25.0, 0.5, 5.0, 30.0)
    yield "scalar", (20.0, *path, 0.1)
    for rows, cols in SHAPES:
        size = rows * cols
        yield "frequency", (np.linspace(1, 55, size), *path, 0.1)
        percentages = np.geomspace(0.001, 5, size)
        yield "probability", (20.0, *path, percentages)
        # Preserve values and order while changing only the memory layout.
        strided = np.empty(2 * size)[::-2]
        strided[:] = percentages
        yield "strided", (20.0, *path, strided)
        # One station per row and a common set of elevations per station.
        yield (
            "site grid",
            (
                20.0,
                np.linspace(1, 90, cols),
                45.0,
                np.linspace(-60, 60, rows).reshape(rows, 1),
                np.linspace(0, 2, rows).reshape(rows, 1),
                5.0,
                np.linspace(10, 100, rows).reshape(rows, 1),
                0.1,
            ),
        )
    # Compare the curved path below 5° with the regular 35° sweep.
    yield "low_angle", (np.linspace(1, 55, 100_000), 3.0, *path[1:], 0.1)
    yield "rainfall", (20.0, *path[:-1], np.linspace(10, 100, 100_000), 0.1)
    yield from many_paths()


def check_samples(inputs: Inputs, result: ArrayLike) -> float:
    """Compare up to 17 evenly spaced results with scalar calls."""
    values = np.asarray(result)
    arrays = np.broadcast_arrays(*inputs)
    if values.shape != arrays[0].shape:
        raise ValueError("Unexpected rain loss shape")
    # All cases have positive rainfall and stations below the rain layer.
    if not np.isfinite(values).all() or values.min() <= 0:
        raise ValueError("Expected finite, positive rain loss")
    positions = np.linspace(0, values.size - 1, min(17, values.size), dtype=int)
    expected = np.array(
        [sp.rain_attenuation(*(float(a.flat[i]) for a in arrays)) for i in positions]
    )
    actual = values.flat[positions]
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=0)
    return float(np.max(np.abs(actual - expected) / expected))


def peak_bytes(predict: Callable[[], ArrayLike]) -> int:
    """Trace one warmed call, excluding inputs and the timing harness."""
    if tracemalloc.is_tracing():
        raise RuntimeError("Run the benchmark without an external tracemalloc session")
    tracemalloc.start()
    try:
        predict()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def benchmark() -> None:
    print(
        f"{platform.system()} {platform.machine()}, Python {platform.python_version()}, NumPy {np.__version__}"
    )
    print(
        "layout          links  calls   us/call   Mlinks/s   max rel error   output B     peak B"
    )
    for layout, inputs in cases():
        predict = partial(sp.rain_attenuation, *inputs)
        result = predict()
        error = check_samples(inputs, result)
        size = np.size(result)
        output_bytes = result.nbytes
        del result
        calls = min(1000, max(1, 100_000 // size))
        seconds = median(repeat(predict, number=calls, repeat=5)) / calls
        peak = median(peak_bytes(predict) for _ in range(5))
        if peak < output_bytes:
            raise RuntimeError("The allocation tracer missed the NumPy output buffer")
        print(
            f"{layout:<12} {size:>8} {calls:>6} {seconds * 1e6:>9.2f} {size / seconds / 1e6:>10.3f} {error:>15.2e}"
            f" {output_bytes:>10} {peak:>10}"
        )


if __name__ == "__main__":
    benchmark()
