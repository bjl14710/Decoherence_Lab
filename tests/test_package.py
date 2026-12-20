"""Scaffold check: the package installs and imports."""

import decoherence_lab


def test_package_exposes_a_version() -> None:
    assert decoherence_lab.__version__ == "0.1.0"
