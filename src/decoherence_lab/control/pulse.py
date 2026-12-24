"""Pulse generator: envelope × amplitude × NCO carrier → I/Q DAC samples (bit-exact).

A qubit gate is a short microwave pulse. Its **envelope** (here a Gaussian)
sets how the strength rises and falls; the **amplitude** scales it, and the
**carrier** from the NCO sets its frequency and phase. Two output streams,
I and Q, carry the complex signal ``A[k] · e^{jφ[k]}``:

    I[k] = A[k] · cos φ[k]        Q[k] = A[k] · sin φ[k]

Formats:

* envelope and amplitude: UQ0.16 (16-bit unsigned, value = code / 2**16)
* envelope × amplitude: rounded back to UQ0.16
* × carrier (Q1.15), rounded to a 14-bit signed DAC code, then saturated

The saturation matters only at full scale: 65534 × 32767 / 2**18 = 8191.5,
which rounds half up to 8192, one more than a 14-bit signed number can hold.
Rounding can overflow even when the exact value fits.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from decoherence_lab.control import nco
from decoherence_lab.control.fixed_point import IntArray, round_shift, saturate, signed_range

ENVELOPE_BITS = 16
AMPLITUDE_BITS = 16
DAC_BITS = 14
UNSIGNED_MAX = (1 << ENVELOPE_BITS) - 1  # largest UQ0.16 code, just under 1.0

# UQ0.16 × Q1.15 has 31 fraction bits; a 14-bit signed DAC code has 13.
CARRIER_SHIFT = ENVELOPE_BITS + 15 - (DAC_BITS - 1)

DEFAULT_LENGTH = 40  # samples: 40 ns at 1 GS/s
DEFAULT_SIGMA = 10.0  # samples


def lifted_gaussian(
    length: int = DEFAULT_LENGTH, sigma: float = DEFAULT_SIGMA
) -> NDArray[np.float64]:
    """Float reference envelope: a Gaussian shifted down so that it reaches 0 at the edges.

    Sample ``k`` sits at ``k + 0.5`` on a time axis from 0 to ``length``; the
    centre is at ``length / 2``. The Gaussian is "lifted": its value at the
    edges (time 0 and ``length``) is subtracted and the rest rescaled, so the
    pulse starts and ends at zero instead of jumping from zero to about 0.14.
    """
    if length < 1:
        raise ValueError(f"length must be at least 1, got {length}")
    if sigma <= 0:
        raise ValueError(f"sigma must be positive, got {sigma}")
    t = np.arange(length) + 0.5 - length / 2
    edge = math.exp(-((length / 2) ** 2) / (2 * sigma**2))
    envelope: NDArray[np.float64] = (np.exp(-(t**2) / (2 * sigma**2)) - edge) / (1 - edge)
    return envelope


def lifted_gaussian_area(length: int = DEFAULT_LENGTH, sigma: float = DEFAULT_SIGMA) -> float:
    """Exact area (in samples) under the continuous lifted Gaussian, from 0 to ``length``."""
    edge = math.exp(-((length / 2) ** 2) / (2 * sigma**2))
    gaussian = sigma * math.sqrt(2 * math.pi) * math.erf(length / (2 * math.sqrt(2) * sigma))
    return (gaussian - edge * length) / (1 - edge)


def to_unsigned_code(value: NDArray[np.float64] | float) -> IntArray:
    """Quantize values in [0, 1] to UQ0.16 codes; 1.0 becomes the largest code, 65535."""
    codes = np.rint(np.asarray(value, dtype=np.float64) * (1 << ENVELOPE_BITS))
    if np.any(codes < 0):
        raise ValueError("UQ0.16 values must not be negative")
    return np.minimum(codes, UNSIGNED_MAX).astype(np.int64)


def envelope_rom(length: int = DEFAULT_LENGTH, sigma: float = DEFAULT_SIGMA) -> IntArray:
    """Return the envelope ROM contents: the lifted Gaussian as UQ0.16 codes.

    Implements: CTL-PLS-001, CTL-PLS-005

    The VHDL ROM will be generated from this function.
    """
    return to_unsigned_code(lifted_gaussian(length, sigma))


def pulse_iq(
    envelope: IntArray,
    amplitude: int,
    ftw: int,
    *,
    offset: int = 0,
    start: int = 0,
) -> tuple[IntArray, IntArray]:
    """Return the I and Q DAC codes (14-bit signed) for one pulse.

    Implements: CTL-PLS-002, CTL-PLS-003, CTL-PLS-004, CTL-PLS-006

    ``envelope`` and ``amplitude`` are UQ0.16 codes. ``start`` is the
    accumulator value on the pulse's first sample: the NCO runs continuously,
    so a pulse's phase depends on when it starts.
    """
    if not 0 <= amplitude <= UNSIGNED_MAX:
        raise ValueError(f"amplitude must be a UQ0.16 code in [0, {UNSIGNED_MAX}], got {amplitude}")
    envelope = np.asarray(envelope, dtype=np.int64)
    if np.any(envelope < 0) or np.any(envelope > UNSIGNED_MAX):
        raise ValueError(f"envelope codes must be in [0, {UNSIGNED_MAX}]")
    scaled = round_shift(envelope * amplitude, AMPLITUDE_BITS)
    cosine, sine = nco.nco_samples(ftw, envelope.size, offset=offset, start=start)
    return (
        saturate(round_shift(scaled * cosine, CARRIER_SHIFT), DAC_BITS),
        saturate(round_shift(scaled * sine, CARRIER_SHIFT), DAC_BITS),
    )


def dac_range() -> tuple[int, int]:
    """Return the smallest and largest 14-bit DAC code."""
    return signed_range(DAC_BITS)
