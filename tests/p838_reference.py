"""Independent NumPy evaluation of ITU-R P.838-3 on valid inputs."""

from functools import partial
from timeit import repeat

import numpy as np
from numpy.typing import ArrayLike, NDArray

import slantpath as sp

# Columns are Gaussian terms. Rows are a, b, and c from Tables 1 through 4.
KH = np.array(
    [
        [-5.33980, -0.35351, -0.23789, -0.94158],
        [-0.10008, 1.26970, 0.86036, 0.64552],
        [1.13098, 0.45400, 0.15354, 0.16817],
    ]
)
KV = np.array(
    [
        [-3.80595, -3.44965, -0.39902, 0.50167],
        [0.56934, -0.22911, 0.73042, 1.07319],
        [0.81061, 0.51059, 0.11899, 0.27195],
    ]
)
AH = np.array(
    [
        [-0.14318, 0.29591, 0.32177, -5.37610, 16.1721],
        [1.82442, 0.77564, 0.63773, -0.96230, -3.29980],
        [-0.55187, 0.19822, 0.13164, 1.47828, 3.43990],
    ]
)
AV = np.array(
    [
        [-0.07771, 0.56727, -0.20238, -48.2991, 48.5833],
        [2.33840, 0.95545, 1.14520, 0.791669, 0.791459],
        [-0.76284, 0.54039, 0.26809, 0.116226, 0.116479],
    ]
)


def reference(
    frequency: ArrayLike,
    rainfall_rate: ArrayLike,
    elevation: ArrayLike,
    polarization: ArrayLike,
) -> np.float64 | NDArray[np.float64]:
    x = np.log10(np.asarray(frequency, dtype=float))

    def gaussian_sum(table: NDArray[np.float64]):
        a, b, c = table
        return np.sum(a * np.exp(-(((x[..., None] - b) / c) ** 2)), axis=-1)

    kh = 10 ** (gaussian_sum(KH) - 0.18961 * x + 0.71147)
    kv = 10 ** (gaussian_sum(KV) - 0.16398 * x + 0.63297)
    ah = gaussian_sum(AH) + 0.67849 * x - 1.95537
    av = gaussian_sum(AV) - 0.053739 * x + 0.83433
    weight = np.cos(np.deg2rad(elevation)) ** 2 * np.cos(2 * np.deg2rad(polarization))
    k = (kh + kv + (kh - kv) * weight) / 2
    alpha = (kh * ah + kv * av + (kh * ah - kv * av) * weight) / (2 * k)
    return k * np.power(rainfall_rate, alpha)


def benchmark() -> None:
    for size, calls in [(1, 1000), (16, 500), (100_000, 3)]:
        rates = np.linspace(1, 100, size)
        cases = (
            {"scalar": (20.0, 25.0)}
            if size == 1
            else {
                "contiguous": (np.linspace(1, 1000, size), rates),
                "broadcast": (20.0, rates),
            }
        )
        for layout, (frequency, rain) in cases.items():
            args = (frequency, rain, 35.0, 20.0)
            expected = reference(*args)
            actual = sp.specific_attenuation(*args)
            error = np.max(np.abs(actual / expected - 1))
            print(f"{size:>7} {layout:<10} max relative error {error:.2e}", end="")
            for func in (reference, sp.specific_attenuation):
                duration = min(repeat(partial(func, *args), number=calls, repeat=5))
                print(f"  {func.__name__} {duration * 1e6 / calls:.2f} us", end="")
            print()


if __name__ == "__main__":
    benchmark()
