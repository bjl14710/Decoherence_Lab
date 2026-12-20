"""Grover's search: find one marked item among ``N = 2**n`` in about ``sqrt(N)`` steps.

The circuit is a uniform superposition followed by repeated rounds of

* an **oracle**, which flips the sign of the marked item's amplitude, and
* a **diffuser**, which reflects every amplitude about the average.

Each round moves probability from the unmarked items to the marked one. See
``docs/learning/02-grovers-search.md`` for a worked example.
"""

from __future__ import annotations

import math

from decoherence_lab.circuit import Circuit


def optimal_iterations(num_qubits: int) -> int:
    """Return the number of rounds that gets closest to certainty.

    Too few rounds undershoot and too many overshoot, so more is not better.
    The standard choice is ``floor(pi / 4 * sqrt(N))``.
    """
    _check_num_qubits(num_qubits)
    return math.floor(math.pi / 4 * math.sqrt(2**num_qubits))


def success_probability(num_qubits: int, iterations: int) -> float:
    """Return the exact chance of measuring the marked item after ``iterations`` rounds.

    With ``theta = asin(1 / sqrt(N))``, each round rotates the state by
    ``2 * theta`` towards the marked item, giving ``sin((2k + 1) * theta) ** 2``.
    """
    _check_num_qubits(num_qubits)
    if iterations < 0:
        raise ValueError(f"iterations must not be negative, got {iterations}")
    theta = math.asin(1 / math.sqrt(2**num_qubits))
    return math.sin((2 * iterations + 1) * theta) ** 2


def grover_circuit(num_qubits: int, marked: int, iterations: int | None = None) -> Circuit:
    """Build Grover's circuit searching for the basis state with index ``marked``.

    ``iterations`` defaults to :func:`optimal_iterations`. The gates are grouped
    into stages named ``"superposition"``, ``"oracle 1"``, ``"diffuser 1"``,
    ``"oracle 2"`` and so on, for use with ``Circuit.run_stages``.
    """
    _check_num_qubits(num_qubits)
    if not 0 <= marked < 2**num_qubits:
        raise ValueError(f"marked item {marked} is out of range for {num_qubits} qubits")
    if iterations is None:
        iterations = optimal_iterations(num_qubits)
    if iterations < 0:
        raise ValueError(f"iterations must not be negative, got {iterations}")

    qubits = range(num_qubits)
    # The qubits whose bit is 0 in the marked item. Flipping these with X
    # turns the marked item into all-ones, the one state that mcz acts on.
    zero_bits = [q for q in qubits if not (marked >> q) & 1]

    circuit = Circuit(num_qubits).stage("superposition")
    for q in qubits:
        circuit.h(q)

    for round_number in range(1, iterations + 1):
        circuit.stage(f"oracle {round_number}")
        for q in zero_bits:
            circuit.x(q)
        circuit.mcz(*qubits)
        for q in zero_bits:
            circuit.x(q)

        # H turns the uniform superposition into |00...0>, so "reflect about
        # the uniform superposition" becomes "flip the sign of |00...0>",
        # done the same way as the oracle with every bit treated as a zero bit.
        circuit.stage(f"diffuser {round_number}")
        for q in qubits:
            circuit.h(q)
        for q in qubits:
            circuit.x(q)
        circuit.mcz(*qubits)
        for q in qubits:
            circuit.x(q)
        for q in qubits:
            circuit.h(q)

    return circuit


def _check_num_qubits(num_qubits: int) -> None:
    if num_qubits < 2:
        raise ValueError(f"Grover's search needs at least 2 qubits, got {num_qubits}")
