"""Fixed-point rounding shared by the control-layer models."""

import math
import random

import numpy as np
import pytest

from decoherence_lab.control.fixed_point import round_shift, saturate, signed_range


@pytest.mark.parametrize(
    ("value", "shift", "expected"),
    [
        (4, 1, 2),  # 2.0 stays 2
        (5, 1, 3),  # 2.5 rounds up
        (-5, 1, -2),  # -2.5 also rounds up, towards plus infinity
        (6, 2, 2),  # 1.5 -> 2
        (-6, 2, -1),  # -1.5 -> -1
        (7, 2, 2),  # 1.75 -> 2
        (-7, 2, -2),  # -1.75 -> -2
        (-1, 18, 0),  # a tiny negative value rounds to 0
    ],
)
def test_round_shift_rounds_half_up(value: int, shift: int, expected: int) -> None:
    """Verifies: CTL-FXP-001"""
    assert round_shift(value, shift) == expected


def test_round_shift_equals_floor_of_value_plus_half() -> None:
    """Verifies: CTL-FXP-001

    Checked against exact rational arithmetic, for Python ints and NumPy arrays.
    """
    rng = random.Random(1)
    values = [rng.randint(-(2**40), 2**40) for _ in range(2000)]
    for shift in (1, 2, 16, 18):
        expected = [math.floor(v / 2**shift + 0.5) for v in values]
        assert [round_shift(v, shift) for v in values] == expected
        array = round_shift(np.array(values, dtype=np.int64), shift)
        assert array.tolist() == expected


def test_round_shift_rejects_a_shift_below_one() -> None:
    with pytest.raises(ValueError, match="shift"):
        round_shift(3, 0)


def test_signed_range_of_fourteen_bits() -> None:
    assert signed_range(14) == (-8192, 8191)


def test_saturate_clips_to_the_signed_range_instead_of_wrapping() -> None:
    """Verifies: CTL-FXP-002"""
    values = np.array([-9000, -8193, -8192, 0, 8191, 8192, 9000], dtype=np.int64)
    assert saturate(values, 14).tolist() == [-8192, -8192, -8192, 0, 8191, 8191, 8191]
