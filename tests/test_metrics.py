"""Distribution metrics, checked against hand-computed values and against Qiskit."""

import numpy as np
import pytest
from qiskit.quantum_info import hellinger_fidelity as qiskit_hellinger_fidelity

from decoherence_lab.metrics import (
    hellinger_fidelity,
    normalize,
    success_probability,
    total_variation_distance,
)

FAIR = {"0": 0.5, "1": 0.5}
BIASED = {"0": 0.9, "1": 0.1}


def test_identical_distributions_have_distance_zero_and_fidelity_one() -> None:
    assert total_variation_distance(FAIR, FAIR) == pytest.approx(0.0)
    assert hellinger_fidelity(FAIR, FAIR) == pytest.approx(1.0)


def test_distributions_with_no_overlap_have_distance_one_and_fidelity_zero() -> None:
    assert total_variation_distance({"00": 1}, {"11": 1}) == pytest.approx(1.0)
    assert hellinger_fidelity({"00": 1}, {"11": 1}) == pytest.approx(0.0)


def test_hand_computed_example() -> None:
    # |0.5 - 0.9| + |0.5 - 0.1| = 0.8, halved.
    assert total_variation_distance(FAIR, BIASED) == pytest.approx(0.4)
    # (sqrt(0.45) + sqrt(0.05))**2 = 0.45 + 0.05 + 2 * sqrt(0.0225) = 0.8
    assert hellinger_fidelity(FAIR, BIASED) == pytest.approx(0.8)


def test_both_metrics_are_symmetric() -> None:
    assert total_variation_distance(FAIR, BIASED) == total_variation_distance(BIASED, FAIR)
    assert hellinger_fidelity(FAIR, BIASED) == hellinger_fidelity(BIASED, FAIR)


def test_counts_and_probabilities_can_be_mixed() -> None:
    counts = {"0": 900, "1": 100}
    assert total_variation_distance(counts, BIASED) == pytest.approx(0.0)
    assert hellinger_fidelity(counts, FAIR) == pytest.approx(0.8)


def test_missing_bitstrings_count_as_zero() -> None:
    assert total_variation_distance({"0": 1}, FAIR) == pytest.approx(0.5)
    assert hellinger_fidelity({"0": 1}, FAIR) == pytest.approx(0.5)


@pytest.mark.parametrize("seed", range(5))
def test_hellinger_fidelity_matches_qiskit(seed: int) -> None:
    rng = np.random.default_rng(seed)
    keys = [format(i, "03b") for i in range(8)]
    p = dict(zip(keys, (int(c) for c in rng.integers(1, 1000, 8)), strict=True))
    q = dict(zip(keys, (int(c) for c in rng.integers(1, 1000, 8)), strict=True))
    assert hellinger_fidelity(p, q) == pytest.approx(qiskit_hellinger_fidelity(p, q))


def test_success_probability_is_the_fraction_on_the_target() -> None:
    assert success_probability({"101": 940, "000": 60}, "101") == pytest.approx(0.94)
    assert success_probability({"000": 60}, "101") == 0.0


def test_normalize_rejects_empty_and_negative_input() -> None:
    assert normalize({"0": 2, "1": 6}) == {"0": 0.25, "1": 0.75}
    with pytest.raises(ValueError, match="positive total"):
        normalize({})
    with pytest.raises(ValueError, match="non-negative"):
        normalize({"0": 2, "1": -1})
