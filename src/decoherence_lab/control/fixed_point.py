"""Fixed-point helpers shared by the bit-exact models.

Format names follow the usual Q notation:

* ``Q1.15``: 16-bit signed, value = code / 2**15, range [-1, 1).
* ``UQ0.16``: 16-bit unsigned, value = code / 2**16, range [0, 1).

The one rounding rule used everywhere a value is shortened is **round half
up**: add half of the dropped weight, then shift right arithmetically. An
arithmetic right shift rounds towards minus infinity in Python (``>>``) and in
VHDL (``shift_right`` on ``signed``), so both sides compute the same bits.
"""

from __future__ import annotations

from typing import TypeVar

import numpy as np
from numpy.typing import NDArray

IntArray = NDArray[np.int64]
IntLike = TypeVar("IntLike", int, IntArray)


def round_shift(value: IntLike, shift: int) -> IntLike:
    """Drop ``shift`` low bits of ``value``, rounding half up.

    Implements: CTL-FXP-001

    ``round_shift(5, 1) == 3`` (2.5 rounds up), ``round_shift(-5, 1) == -2``
    (-2.5 also rounds up, towards plus infinity).
    """
    if shift < 1:
        raise ValueError(f"shift must be at least 1, got {shift}")
    return (value + (1 << (shift - 1))) >> shift


def signed_range(bits: int) -> tuple[int, int]:
    """Return the smallest and largest value of a ``bits``-wide signed number."""
    return -(1 << (bits - 1)), (1 << (bits - 1)) - 1


def saturate(value: IntArray, bits: int) -> IntArray:
    """Clip ``value`` to the range of a ``bits``-wide signed number.

    Implements: CTL-FXP-002
    """
    low, high = signed_range(bits)
    return np.clip(value, low, high)
