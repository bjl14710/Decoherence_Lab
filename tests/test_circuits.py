"""Ready-made example circuits."""

import numpy as np
import pytest

from decoherence_lab.circuits import bell, ghz
from decoherence_lab.statevector import probabilities


def test_bell_is_two_qubits_with_two_gates() -> None:
    circuit = bell()
    assert circuit.num_qubits == 2
    assert [op.name for op in circuit.operations] == ["h", "cx"]


@pytest.mark.parametrize("n", [2, 3, 5])
def test_ghz_measures_all_zeros_or_all_ones(n: int) -> None:
    probs = probabilities(ghz(n).final_state())
    assert probs[0] == pytest.approx(0.5)
    assert probs[-1] == pytest.approx(0.5)
    assert np.count_nonzero(probs > 1e-12) == 2


def test_ghz_needs_at_least_two_qubits() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        ghz(1)
