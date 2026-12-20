"""CircuitSpec: a saved description must rebuild exactly the same circuit."""

import numpy as np
import pytest

from decoherence_lab.circuits import CircuitSpec, bell, ghz
from decoherence_lab.grover import grover_circuit


def test_specs_rebuild_the_same_circuits() -> None:
    pairs = [
        (CircuitSpec.bell(), bell()),
        (CircuitSpec.ghz(4), ghz(4)),
        (CircuitSpec.grover(3, 0b101), grover_circuit(3, 0b101)),
        (CircuitSpec.grover(3, 0b001, rounds=1), grover_circuit(3, 0b001, 1)),
    ]
    for spec, expected in pairs:
        np.testing.assert_array_equal(spec.build().final_state(), expected.final_state())


def test_grover_spec_stores_the_marked_item_as_a_bitstring_and_fills_in_rounds() -> None:
    spec = CircuitSpec.grover(3, 0b001)
    assert (spec.marked, spec.rounds) == ("001", 2)
    assert spec.describe() == "grover, 3 qubits, marked item 001, 2 round(s)"
    assert spec.slug() == "grover-3q-001-r2"
    assert CircuitSpec.ghz(4).describe() == "ghz, 4 qubits"


def test_inconsistent_specs_cannot_be_built() -> None:
    with pytest.raises(ValueError, match="cannot build"):
        CircuitSpec("teleport", 3).build()
    with pytest.raises(ValueError, match="must have 3 characters"):
        CircuitSpec("grover", 3, marked="11", rounds=1).build()
