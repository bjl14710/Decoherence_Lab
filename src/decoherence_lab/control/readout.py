"""Dispersive readout: a resonator model (float) and the demodulator and discriminator (bit-exact).

A qubit is read through a **readout resonator** coupled to it. The
resonator's frequency shifts slightly with the qubit's state, so a probe tone
at the readout frequency comes back with a state-dependent amplitude and
phase: one complex number per state, ``response_0`` or ``response_1``, in ADC
codes. Plotted as I/Q points, many noisy shots make two clouds, the
**I/Q blobs**.

Two halves:

* **Plant (float, seeded):** :func:`adc_samples` makes the 14-bit ADC samples
  one shot would produce: the probe at the readout IF, scaled and rotated by
  the state's response, plus Gaussian noise, rounded and saturated. A qubit
  that starts in |1⟩ may decay to |0⟩ during the window (T1), and from then on
  the response is ``response_0``.
* **Receiver (bit-exact, will become VHDL in C5):** :func:`demodulate` is a
  digital down-converter followed by integrate-and-dump: multiply each ADC
  sample by the readout NCO's cos and −sin and add up the products in 48-bit
  accumulators. :func:`discriminate` is a slicer: 1 if I is above a threshold.

The NCO's phase offset turns the I/Q plane, so :func:`calibrate` picks the
offset that lays the line from blob 0 to blob 1 along +I. Then one compare on
I is all the discriminator needs.

Simplifications, on purpose: the resonator responds instantly (no ring-up),
there is no amplifier chain, and the probe uses the exact NCO phase.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from decoherence_lab.control import nco
from decoherence_lab.control.fixed_point import IntArray, saturate, signed_range

ADC_BITS = 14
ACCUMULATOR_BITS = 48
MAX_WINDOW = 1 << 18  # longest integration window the accumulators cannot overflow on

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class ReadoutParams:
    """The readout resonator, as the ADC sees it. The defaults are illustrative.

    ``response_0`` and ``response_1`` are the probe's amplitude and phase on the
    ADC, in codes, for each qubit state; ``noise_codes`` is the standard
    deviation of the noise on each ADC sample. ``t1_s`` is the qubit's T1 during
    the readout window (``math.inf`` turns decay off).
    """

    frequency_hz: float = 50e6
    response_0: complex = cmath.rect(1000.0, -math.pi / 6)
    response_1: complex = cmath.rect(1000.0, math.pi / 6)
    noise_codes: float = 2000.0
    t1_s: float = 20e-6
    clock_hz: float = nco.NOMINAL_CLOCK_HZ

    def __post_init__(self) -> None:
        if not 0 <= self.frequency_hz < self.clock_hz:
            raise ValueError(
                f"frequency_hz must be in [0, {self.clock_hz}), got {self.frequency_hz}"
            )
        if self.noise_codes < 0:
            raise ValueError("noise_codes must not be negative")
        if self.t1_s <= 0:
            raise ValueError("t1_s must be positive (math.inf turns decay off)")

    @property
    def ftw(self) -> int:
        """The readout NCO's tuning word."""
        return nco.ftw_for(self.frequency_hz, self.clock_hz)


@dataclass(frozen=True)
class Discriminator:
    """What :func:`calibrate` finds: the NCO phase offset and the threshold on I."""

    offset: int
    threshold: int


def sample_states(p1: float, shots: int, rng: np.random.Generator) -> IntArray:
    """Draw each shot's state at the start of readout: 1 with probability ``p1``.

    Implements: CTL-RDO-001
    """
    if not 0 <= p1 <= 1:
        raise ValueError(f"p1 must be in [0, 1], got {p1}")
    states: IntArray = (rng.random(shots) < p1).astype(np.int64)
    return states


def adc_samples(
    states: IntArray,
    num_samples: int,
    params: ReadoutParams,
    rng: np.random.Generator,
    *,
    start: int = 0,
) -> IntArray:
    """Return one row of 14-bit ADC codes per shot.

    Implements: CTL-RDO-001

    Sample ``k`` of a shot is
    ``sat14(rint(Re(response × e^{jθ[k]}) + noise))``, where ``θ[k]`` is the
    readout NCO's exact phase (accumulator ``start + k × ftw``) and the noise is
    Gaussian with standard deviation ``noise_codes``. A shot in state 1 uses
    ``response_1`` until a decay time drawn from an exponential distribution
    with mean T1, then ``response_0``.
    """
    states = np.asarray(states, dtype=np.int64)
    if num_samples < 1:
        raise ValueError(f"num_samples must be at least 1, got {num_samples}")
    phase = nco.phases(params.ftw, num_samples, start).astype(np.float64)
    carrier = np.exp(2j * math.pi * phase / nco.PHASE_MODULUS)
    decay = np.full(states.size, np.inf)
    excited = states == 1
    if math.isfinite(params.t1_s):
        decay[excited] = rng.exponential(params.t1_s * params.clock_hz, int(excited.sum()))
    still_excited = np.arange(num_samples)[None, :] < decay[:, None]
    still_excited &= excited[:, None]
    response = np.where(still_excited, params.response_1, params.response_0)
    noise = rng.normal(0.0, params.noise_codes, (states.size, num_samples))
    analog = (response * carrier[None, :]).real + noise
    return saturate(np.rint(analog).astype(np.int64), ADC_BITS)


def demodulate(
    adc: IntArray, ftw: int, *, offset: int = 0, start: int = 0
) -> tuple[IntArray, IntArray]:
    """Down-convert and integrate each shot: ``I = Σ x·cos``, ``Q = −Σ x·sin``.

    Implements: CTL-RDO-002, CTL-RDO-003, CTL-RDO-005

    ``cos`` and ``sin`` are the NCO's Q1.15 samples for accumulator values
    ``start + k × ftw`` with phase ``offset``. Products (14 × 16 bits = 30
    bits) and sums are exact: nothing is rounded. An offset of θ turns the
    result by −θ in the I/Q plane.
    """
    adc = np.atleast_2d(np.asarray(adc, dtype=np.int64))
    num_samples = adc.shape[1]
    if num_samples > MAX_WINDOW:
        raise ValueError(
            f"integration window is limited to {MAX_WINDOW} samples, got {num_samples}"
        )
    low, high = signed_range(ADC_BITS)
    if adc.size and (int(np.min(adc)) < low or int(np.max(adc)) > high):
        raise ValueError(f"ADC codes must be in [{low}, {high}]")
    cosine, sine = nco.nco_samples(ftw, num_samples, offset=offset, start=start)
    i_acc: IntArray = adc @ cosine
    q_acc: IntArray = -(adc @ sine)
    return i_acc, q_acc


def discriminate(i_acc: IntArray, threshold: int) -> IntArray:
    """Return 1 where ``I > threshold`` and 0 elsewhere.

    Implements: CTL-RDO-004
    """
    low, high = signed_range(ACCUMULATOR_BITS)
    if not low <= threshold <= high:
        raise ValueError(f"threshold must fit in {ACCUMULATOR_BITS} signed bits")
    bits: IntArray = (np.asarray(i_acc) > threshold).astype(np.int64)
    return bits


def calibrate(adc_0: IntArray, adc_1: IntArray, ftw: int, *, start: int = 0) -> Discriminator:
    """Find the phase offset and threshold from shots prepared in |0⟩ and in |1⟩.

    Implements: CTL-RDO-005

    1. Demodulate both sets with no offset and average them: two blob centres.
    2. Choose the offset equal to the angle of (centre 1 − centre 0), so the
       demodulator turns that line onto +I.
    3. Demodulate again with that offset; the threshold is halfway between
       the two mean values of I.
    """
    i0, q0 = demodulate(adc_0, ftw, start=start)
    i1, q1 = demodulate(adc_1, ftw, start=start)
    centre_0 = complex(i0.mean(), q0.mean())
    centre_1 = complex(i1.mean(), q1.mean())
    turns = (cmath.phase(centre_1 - centre_0) / (2 * math.pi)) % 1.0
    offset = round(turns * nco.PHASE_MODULUS) % nco.PHASE_MODULUS
    i0, _ = demodulate(adc_0, ftw, offset=offset, start=start)
    i1, _ = demodulate(adc_1, ftw, offset=offset, start=start)
    return Discriminator(offset=offset, threshold=round((i0.mean() + i1.mean()) / 2))


def assignment_fidelity(bits: IntArray, states: IntArray) -> float:
    """``1 − (P(read 1 | was 0) + P(read 0 | was 1)) / 2``: 1 is perfect, 0.5 is a coin toss."""
    bits = np.asarray(bits)
    states = np.asarray(states)
    if not np.any(states == 0) or not np.any(states == 1):
        raise ValueError("need shots of both states to measure fidelity")
    p10 = float(np.mean(bits[states == 0] == 1))
    p01 = float(np.mean(bits[states == 1] == 0))
    return 1 - (p10 + p01) / 2


def expected_fidelity(params: ReadoutParams, num_samples: int) -> float:
    """Float reference: the fidelity with noise only (no T1, no saturation).

    Implements: CTL-RDO-006

    Along the line between the blobs the centres are ``|response_1 −
    response_0| × N / 2`` apart (times the NCO scale), and the noise on that
    line has standard deviation ``noise × sqrt(N / 2)`` (same scale). Each state
    is misread when its noise crosses the halfway point, with probability
    ``Q(|Δ| × sqrt(N / 8) / noise)``, ``Q`` being the Gaussian tail.
    """
    if params.noise_codes == 0:
        return 1.0
    separation = abs(params.response_1 - params.response_0)
    z = separation * math.sqrt(num_samples / 8) / params.noise_codes
    return 1 - 0.5 * math.erfc(z / math.sqrt(2))
