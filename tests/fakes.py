"""Stand-ins for the IBM service, used by the hardware and command-line tests."""

from typing import Any

from qiskit_ibm_runtime.fake_provider import FakeManilaV2


def device(name: str = "ibm_test") -> Any:
    """A local 5-qubit simulator that calls itself a real device.

    Because its name does not start with "fake", the code under test treats
    it as real hardware, yet the sampler still runs it locally.
    """
    backend = FakeManilaV2()
    backend.name = name
    return backend


class StubJob:
    """A job that has already finished on the service side."""

    def __init__(self, counts: dict[str, int], finished: bool = True) -> None:
        self._counts = counts
        self._finished = finished

    def in_final_state(self) -> bool:
        return self._finished

    def status(self) -> str:
        return "DONE" if self._finished else "QUEUED"

    def usage(self) -> float:
        return 3.0

    def result(self) -> Any:
        counts = self._counts

        class Register:
            def get_counts(self) -> dict[str, int]:
                return counts

        class Data:
            meas = Register()

        class PubResult:
            data = Data()

        return [PubResult()]


class StubService:
    """Records what was asked of it and hands back local devices and canned jobs."""

    def __init__(self, jobs: dict[str, StubJob] | None = None) -> None:
        self.calls: list[tuple[str, Any]] = []
        self.jobs = jobs or {}

    def least_busy(self, **filters: Any) -> Any:
        self.calls.append(("least_busy", filters))
        return device("ibm_least_busy")

    def backend(self, name: str) -> Any:
        self.calls.append(("backend", name))
        return device(name)

    def job(self, job_id: str) -> StubJob:
        self.calls.append(("job", job_id))
        return self.jobs[job_id]
