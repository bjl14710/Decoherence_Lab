"""Shared test setup. The most important job here: tests can never reach IBM."""

import pytest

from decoherence_lab import hardware


@pytest.fixture(autouse=True)
def no_ibm_access(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove any token and make an unmocked connection attempt fail loudly."""

    def refuse() -> None:
        raise AssertionError("a test tried to connect to IBM; mock hardware.connect instead")

    monkeypatch.delenv("QISKIT_IBM_TOKEN", raising=False)
    monkeypatch.setattr(hardware, "connect", refuse)
