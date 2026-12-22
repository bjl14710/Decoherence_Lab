"""Numerically controlled oscillator (NCO), also called a DDS: the bit-exact model.

An NCO makes a sine wave from a counter. Every clock cycle a **phase
accumulator** of ``PHASE_BITS`` bits adds the **frequency tuning word** (FTW)
and wraps around at ``2**PHASE_BITS``, which is one full turn (2π). The top
``LUT_ADDRESS_BITS`` bits of the phase address a sine **lookup table** (LUT).

    output frequency = FTW × f_clk / 2**PHASE_BITS

Formats (see ``docs/control/requirements.md``):

* phase accumulator, FTW and phase offset: 32-bit unsigned
* LUT: 4096 entries of signed 16-bit (Q1.15), peak ±32767, one full wave
* cosine reads the same table a quarter turn (1024 entries) ahead
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from decoherence_lab.control.fixed_point import IntArray

PHASE_BITS = 32
LUT_ADDRESS_BITS = 12
LUT_PEAK = 32767  # Q1.15 full scale, kept symmetric so that -peak is also representable
NOMINAL_CLOCK_HZ = 1e9  # one sample per clock at 1 GS/s: one cycle is 1 ns

PHASE_MODULUS = 1 << PHASE_BITS
LUT_SIZE = 1 << LUT_ADDRESS_BITS
QUARTER_TURN = LUT_SIZE // 4


def frequency_of(ftw: int, clock_hz: float = NOMINAL_CLOCK_HZ) -> float:
    """Return the output frequency in Hz for a tuning word.

    Implements: CTL-NCO-001
    """
    _check_word(ftw, "ftw")
    return ftw * clock_hz / PHASE_MODULUS


def ftw_for(frequency_hz: float, clock_hz: float = NOMINAL_CLOCK_HZ) -> int:
    """Return the tuning word closest to ``frequency_hz``.

    Implements: CTL-NCO-001

    The result is within half a step (``clock_hz / 2**33``) of the request.
    Frequencies from 0 up to (not including) the clock rate are accepted;
    above ``clock_hz / 2`` the samples alias, exactly as on hardware.
    """
    if not 0 <= frequency_hz < clock_hz:
        raise ValueError(f"frequency must be in [0, {clock_hz}) Hz, got {frequency_hz}")
    return round(frequency_hz * PHASE_MODULUS / clock_hz) % PHASE_MODULUS


def phases(ftw: int, num_samples: int, start: int = 0) -> NDArray[np.uint64]:
    """Return the accumulator value for ``num_samples`` consecutive cycles.

    Implements: CTL-NCO-002

    Sample ``k`` is ``(start + k × ftw) mod 2**32``: the first value is
    ``start`` itself, as a register reads right after reset. NumPy's uint64
    products wrap modulo 2**64, which is a multiple of 2**32, so the result is
    exact for any ``num_samples`` that fits in memory.
    """
    _check_word(ftw, "ftw")
    _check_word(start, "start")
    if num_samples < 0:
        raise ValueError(f"num_samples must not be negative, got {num_samples}")
    k = np.arange(num_samples, dtype=np.uint64)
    return (np.uint64(start) + k * np.uint64(ftw)) & np.uint64(PHASE_MODULUS - 1)


def phase_at(ftw: int, sample: int, start: int = 0) -> int:
    """Return the accumulator value on cycle ``sample``: ``(start + sample × ftw) mod 2**32``.

    Implements: CTL-NCO-002

    A free-running NCO's phase depends only on how long it has run, so a
    pulse that starts on cycle ``sample`` starts with this phase.
    """
    _check_word(ftw, "ftw")
    _check_word(start, "start")
    if sample < 0:
        raise ValueError(f"sample must not be negative, got {sample}")
    return (start + sample * ftw) % PHASE_MODULUS


def sine_table() -> IntArray:
    """Return the sine LUT: entry ``a`` is ``round(32767 × sin(2π a / 4096))``.

    Implements: CTL-NCO-003

    Rounding is NumPy's ``rint`` (half to even). The VHDL table is generated
    from this function, so the two cannot disagree.
    """
    angles = 2 * np.pi * np.arange(LUT_SIZE) / LUT_SIZE
    table: IntArray = np.rint(LUT_PEAK * np.sin(angles)).astype(np.int64)
    return table


_SINE_TABLE = sine_table()


def lut_address(phase: NDArray[np.uint64], offset: int = 0) -> IntArray:
    """Return the LUT address: the top 12 bits of ``phase + offset`` (mod 2**32).

    Implements: CTL-NCO-004, CTL-NCO-005
    """
    _check_word(offset, "offset")
    shifted = (phase + np.uint64(offset)) & np.uint64(PHASE_MODULUS - 1)
    return (shifted >> np.uint64(PHASE_BITS - LUT_ADDRESS_BITS)).astype(np.int64)


def cos_sin(phase: NDArray[np.uint64], offset: int = 0) -> tuple[IntArray, IntArray]:
    """Return the Q1.15 cosine and sine samples for accumulator values ``phase``.

    Implements: CTL-NCO-004, CTL-NCO-005, CTL-NCO-006

    ``offset`` is added to the phase before the table look-up. A quarter turn
    (``2**30``) turns cosine into minus sine, and so on: this is how control
    systems shift a pulse's phase without touching the accumulator.
    """
    address = lut_address(phase, offset)
    cosine = _SINE_TABLE[(address + QUARTER_TURN) % LUT_SIZE]
    return cosine, _SINE_TABLE[address]


def nco_samples(
    ftw: int, num_samples: int, *, offset: int = 0, start: int = 0
) -> tuple[IntArray, IntArray]:
    """Return ``num_samples`` consecutive (cosine, sine) Q1.15 output samples."""
    return cos_sin(phases(ftw, num_samples, start), offset)


def ideal_cos_sin(
    ftw: int, num_samples: int, *, offset: int = 0, start: int = 0
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Float reference: the same samples with no phase truncation or rounding.

    Scaled by 32767, so it can be compared with :func:`nco_samples` directly.
    """
    exact_phase = (phases(ftw, num_samples, start) + np.uint64(offset)) % np.uint64(PHASE_MODULUS)
    angle = 2 * math.pi * exact_phase.astype(np.float64) / PHASE_MODULUS
    return LUT_PEAK * np.cos(angle), LUT_PEAK * np.sin(angle)


def _check_word(value: int, name: str) -> None:
    if not 0 <= value < PHASE_MODULUS:
        raise ValueError(f"{name} must fit in {PHASE_BITS} unsigned bits, got {value}")
