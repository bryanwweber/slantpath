"""Smoke tests for the installed package."""

import subprocess
import sys
import sysconfig
from importlib.metadata import version

import pytest

import slantpath


def test_package_is_installed() -> None:
    assert version(slantpath.__name__)


@pytest.mark.skipif(
    not sysconfig.get_config_var("Py_GIL_DISABLED"), reason="free-threaded CPython only"
)
def test_import_preserves_free_threading() -> None:
    # A fresh interpreter catches imports that implicitly turn on the GIL.
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-Werror",
            "-c",
            "import sys, slantpath; assert not sys._is_gil_enabled()",
        ],
        check=True,
    )
