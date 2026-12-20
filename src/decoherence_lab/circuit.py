"""A minimal circuit: an ordered list of gate operations on n qubits.

Running a circuit returns the state after **every** step, not only the final
one, so that the amplitudes can be inspected or plotted gate by gate.
"""

from __future__ import annotations

from dataclasses import dataclass

from decoherence_lab import gates
from decoherence_lab.gates import Matrix
from decoherence_lab.statevector import State, apply_gate, num_qubits, zero_state


@dataclass(frozen=True, eq=False)
class Operation:
    """One gate applied to specific qubits."""

    name: str
    qubits: tuple[int, ...]
    matrix: Matrix
    params: tuple[float, ...] = ()

    def __str__(self) -> str:
        args = f"({', '.join(f'{p:.4g}' for p in self.params)})" if self.params else ""
        return f"{self.name}{args} on q{', q'.join(map(str, self.qubits))}"


class Circuit:
    """Build a circuit by chaining gate methods, then :meth:`run` it.

    >>> bell = Circuit(2).h(0).cx(0, 1)
    >>> [str(op) for op in bell.operations]
    ['h on q0', 'cx on q0, q1']
    """

    def __init__(self, num_qubits: int) -> None:
        if num_qubits < 1:
            raise ValueError(f"num_qubits must be at least 1, got {num_qubits}")
        self.num_qubits = num_qubits
        self.operations: list[Operation] = []

    def _add(
        self, name: str, matrix: Matrix, qubits: tuple[int, ...], params: tuple[float, ...] = ()
    ) -> Circuit:
        if len(set(qubits)) != len(qubits):
            raise ValueError(f"{name}: qubits must be distinct, got {qubits}")
        for q in qubits:
            if not 0 <= q < self.num_qubits:
                raise ValueError(f"{name}: qubit {q} is out of range for {self.num_qubits} qubits")
        self.operations.append(Operation(name, qubits, matrix, params))
        return self

    def x(self, qubit: int) -> Circuit:
        return self._add("x", gates.X, (qubit,))

    def y(self, qubit: int) -> Circuit:
        return self._add("y", gates.Y, (qubit,))

    def z(self, qubit: int) -> Circuit:
        return self._add("z", gates.Z, (qubit,))

    def h(self, qubit: int) -> Circuit:
        return self._add("h", gates.H, (qubit,))

    def s(self, qubit: int) -> Circuit:
        return self._add("s", gates.S, (qubit,))

    def t(self, qubit: int) -> Circuit:
        return self._add("t", gates.T, (qubit,))

    def rx(self, theta: float, qubit: int) -> Circuit:
        return self._add("rx", gates.rx(theta), (qubit,), (theta,))

    def ry(self, theta: float, qubit: int) -> Circuit:
        return self._add("ry", gates.ry(theta), (qubit,), (theta,))

    def rz(self, theta: float, qubit: int) -> Circuit:
        return self._add("rz", gates.rz(theta), (qubit,), (theta,))

    def u(self, theta: float, phi: float, lam: float, qubit: int) -> Circuit:
        return self._add("u", gates.u(theta, phi, lam), (qubit,), (theta, phi, lam))

    def cx(self, control: int, target: int) -> Circuit:
        return self._add("cx", gates.CNOT, (control, target))

    def cz(self, a: int, b: int) -> Circuit:
        return self._add("cz", gates.CZ, (a, b))

    def run(self, initial: State | None = None) -> list[State]:
        """Return the state before any gate, then after each gate in turn.

        The list has ``len(self.operations) + 1`` entries; the last one is the
        final state. ``initial`` defaults to ``|00...0>`` and is not modified.
        """
        state = zero_state(self.num_qubits) if initial is None else initial.copy()
        if num_qubits(state) != self.num_qubits:
            raise ValueError(
                f"initial state has {num_qubits(state)} qubits, circuit has {self.num_qubits}"
            )
        states = [state]
        for op in self.operations:
            state = apply_gate(state, op.matrix, op.qubits)
            states.append(state)
        return states

    def final_state(self, initial: State | None = None) -> State:
        """Return only the state after the last gate."""
        return self.run(initial)[-1]
