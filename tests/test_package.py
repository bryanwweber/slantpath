"""Smoke tests for the installed package."""

from importlib.metadata import version

import slantpath


def test_package_is_installed() -> None:
    assert version(slantpath.__name__)
