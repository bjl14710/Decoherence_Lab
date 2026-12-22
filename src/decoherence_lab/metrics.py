"""Ways to say how far a measured distribution is from the one you wanted.

Every function accepts raw counts or probabilities, as a mapping from
bitstring to a non-negative number, and normalizes them first. Bitstrings
missing from a mapping count as zero. NumPy-free and Qiskit-free on purpose:
these are three lines of arithmetic each.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

Distribution = Mapping[str, float]


def normalize(distribution: Distribution) -> dict[str, float]:
    """Scale the values so they add up to 1."""
    total = sum(distribution.values())
    if total <= 0 or any(value < 0 for value in distribution.values()):
        raise ValueError("a distribution needs non-negative values with a positive total")
    return {key: value / total for key, value in distribution.items()}


def total_variation_distance(p: Distribution, q: Distribution) -> float:
    """Half the sum of the absolute differences: 0 for identical, 1 for no overlap.

    It is the largest possible gap, over any set of outcomes, between the
    chance ``p`` gives that set and the chance ``q`` gives it.
    """
    p, q = normalize(p), normalize(q)
    return 0.5 * sum(abs(p.get(key, 0.0) - q.get(key, 0.0)) for key in p.keys() | q.keys())


def hellinger_fidelity(p: Distribution, q: Distribution) -> float:
    """``(sum of sqrt(p * q)) ** 2``: 1 for identical, 0 for no overlap.

    The same definition as ``qiskit.quantum_info.hellinger_fidelity``.
    """
    p, q = normalize(p), normalize(q)
    return sum(math.sqrt(p[key] * q[key]) for key in p.keys() & q.keys()) ** 2


def success_probability(distribution: Distribution, target: str) -> float:
    """The fraction of results that equal the ``target`` bitstring."""
    return normalize(distribution).get(target, 0.0)
