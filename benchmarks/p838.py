"""Compare P.838-3 timing and accuracy with the NumPy reference."""

from functools import partial
from timeit import repeat

import numpy as np

import slantpath as sp
from tests.validation.p838_reference import reference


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
