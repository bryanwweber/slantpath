"""Concurrent predictions must keep broadcast calculations local to each call."""

import sys
import sysconfig
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from threading import Barrier

import numpy as np

import slantpath as sp


def test_concurrent_predictions() -> None:
    workers = 8
    size = 8192
    rain = np.linspace(0, 100, 2 * size)[::-2]
    percentages = np.geomspace(0.001, 5, size)
    frequencies = np.linspace(1, 55, size)
    elevations = np.linspace(5, 90, size)
    for array in (rain, percentages, frequencies, elevations):
        array.flags.writeable = False

    # Each worker has different fixed terms but reads the same arrays.
    def predictions(i: int):
        f = 10.0 + i
        angle = 15.0 + 5 * i
        tilt = 25.0 * i - 35
        p = 0.03 + i * 0.02
        return (
            partial(sp.rain_attenuation, f, angle, tilt, -15, 0.5, 5, rain, p),
            partial(sp.rain_attenuation, f, angle, tilt, -15, 0.5, 5, 30, percentages),
            partial(
                sp.rain_attenuation,
                frequencies,
                elevations,
                tilt,
                -15,
                0.5,
                5,
                rain,
                0.1,
            ),
            partial(sp.specific_attenuation, f, rain, angle, tilt),
            partial(sp.specific_attenuation, frequencies, rain, elevations, tilt),
        )

    calls = [predictions(i) for i in range(workers)]
    expected = [[predict() for predict in group] for group in calls]
    start = Barrier(workers, timeout=10)

    def check(i: int) -> None:
        start.wait()
        with np.errstate(all="raise"):
            for iteration in range(100):
                j = (iteration + i) % len(calls[i])
                np.testing.assert_array_equal(calls[i][j](), expected[i][j])

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(check, i) for i in range(workers)]
        for future in futures:
            future.result()

    if sys.version_info >= (3, 13) and sysconfig.get_config_var("Py_GIL_DISABLED"):
        assert not sys._is_gil_enabled()
