"""Ready-made example circuits, and a small description of one that can be saved to JSON."""

from __future__ import annotations

from dataclasses import dataclass

from decoherence_lab import grover
from decoherence_lab.circuit import Circuit
from decoherence_lab.statevector import bitstring


def bell() -> Circuit:
    """Two entangled qubits: measures ``00`` or ``11``, each half the time."""
    return Circuit(2).h(0).cx(0, 1)


def ghz(num_qubits: int) -> Circuit:
    """The Bell state extended to n qubits: all zeros or all ones, each half the time."""
    if num_qubits < 2:
        raise ValueError(f"a GHZ state needs at least 2 qubits, got {num_qubits}")
    circuit = Circuit(num_qubits).h(0)
    for q in range(num_qubits - 1):
        circuit.cx(q, q + 1)
    return circuit


@dataclass(frozen=True)
class CircuitSpec:
    """Which example circuit, with which settings. Enough to rebuild it exactly.

    ``marked`` (a bitstring, qubit 0 rightmost) and ``rounds`` apply to
    ``"grover"`` only and are ``None`` otherwise.
    """

    name: str
    num_qubits: int
    marked: str | None = None
    rounds: int | None = None

    @classmethod
    def bell(cls) -> CircuitSpec:
        return cls("bell", 2)

    @classmethod
    def ghz(cls, num_qubits: int) -> CircuitSpec:
        return cls("ghz", num_qubits)

    @classmethod
    def grover(cls, num_qubits: int, marked: int, rounds: int | None = None) -> CircuitSpec:
        if rounds is None:
            rounds = grover.optimal_iterations(num_qubits)
        return cls("grover", num_qubits, bitstring(marked, num_qubits), rounds)

    def build(self) -> Circuit:
        if self.name == "bell" and self.num_qubits == 2:
            return bell()
        if self.name == "ghz":
            return ghz(self.num_qubits)
        if self.name == "grover" and self.marked is not None and self.rounds is not None:
            if len(self.marked) != self.num_qubits:
                raise ValueError(
                    f"marked item {self.marked!r} must have {self.num_qubits} characters"
                )
            return grover.grover_circuit(self.num_qubits, int(self.marked, 2), self.rounds)
        raise ValueError(f"cannot build a circuit from {self}")

    def describe(self) -> str:
        if self.name == "grover":
            return (
                f"grover, {self.num_qubits} qubits, marked item {self.marked}, "
                f"{self.rounds} round(s)"
            )
        return f"{self.name}, {self.num_qubits} qubits"

    def slug(self) -> str:
        """A short name that is safe in a file name."""
        if self.name == "grover":
            return f"grover-{self.num_qubits}q-{self.marked}-r{self.rounds}"
        return f"{self.name}-{self.num_qubits}q"
