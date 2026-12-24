"""Virtual qubit: a two-level system driven by the pulse generator's I/Q samples.

This is the *plant* in the control loop, not hardware we will build: it is a
float physics model, and it is only as right as its assumptions. Those are:

* An ideal I/Q mixer and local oscillator. The qubit's transition frequency is
  given as an IF, ``frequency_hz``, on the same scale as the NCO output.
* The **rotating frame**: the qubit "listens" at its own frequency. Each DAC
  sample ``I + jQ`` is demodulated at ``frequency_hz`` using its *absolute*
  sample time ``k``, exactly like a receiver tuned to that frequency:

      c[k] = (I[k] + j Q[k]) / 8192 × exp(-j 2π frequency_hz k / f_clk)

  A drive at the right frequency gives a ``c`` that holds still; a drive at the
  wrong frequency gives a ``c`` that keeps turning, and the rotations it causes
  partly cancel. Nothing here assumes the drive is on resonance.
* Each sample turns the **Bloch vector** (x, y, z) about the axis
  ``(Re c, Im c, 0)`` by the angle ``2π × rabi_hz_at_full_scale × |c| / f_clk``.
  So a pulse's phase picks the axis (0° = X, 90° = Y) and its area picks the
  angle. z = +1 is |0⟩ and z = -1 is |1⟩, so P(1) = (1 - z) / 2.
* Each sample is treated as an instant: the DAC's sample-and-hold, images and
  filters are ignored.
* **T1** (energy relaxation) pulls z back towards +1; **T2** (dephasing) shrinks
  x and y. Both act during pulses and during idle time.

Time is counted in samples from :meth:`VirtualQubit.reset`, like the NCO,
which also starts at reset and never stops.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from decoherence_lab.control import nco, pulse
from decoherence_lab.control.fixed_point import IntArray

FULL_SCALE = 1 << (pulse.DAC_BITS - 1)  # 8192: the DAC code that counts as amplitude 1.0

BlochVector = NDArray[np.float64]


@dataclass(frozen=True)
class QubitParams:
    """Physical parameters of the virtual qubit. The defaults are illustrative.

    Implements: CTL-QBT-006

    ``math.inf`` turns T1 or T2 off. T2 may not exceed 2 × T1: a qubit cannot
    keep its phase longer than twice as long as it keeps its energy.
    """

    frequency_hz: float = 100e6
    rabi_hz_at_full_scale: float = 50e6
    t1_s: float = 20e-6
    t2_s: float = 15e-6
    clock_hz: float = nco.NOMINAL_CLOCK_HZ

    def __post_init__(self) -> None:
        if self.clock_hz <= 0:
            raise ValueError(f"clock_hz must be positive, got {self.clock_hz}")
        if not 0 <= self.frequency_hz < self.clock_hz:
            raise ValueError(
                f"frequency_hz must be in [0, {self.clock_hz}), got {self.frequency_hz}"
            )
        if self.rabi_hz_at_full_scale <= 0:
            raise ValueError("rabi_hz_at_full_scale must be positive")
        if self.t1_s <= 0 or self.t2_s <= 0:
            raise ValueError("t1_s and t2_s must be positive (math.inf turns them off)")
        if self.t2_s > 2 * self.t1_s:
            raise ValueError(f"t2_s ({self.t2_s}) must not exceed 2 × t1_s ({2 * self.t1_s})")


class VirtualQubit:
    """A single qubit that starts in |0⟩ and is driven sample by sample."""

    def __init__(self, params: QubitParams | None = None) -> None:
        self.params = params or QubitParams()
        self.bloch: BlochVector = np.array([0.0, 0.0, 1.0])
        self.time = 0
        self.reset()

    def reset(self) -> None:
        """Put the qubit in |0⟩ and the clock back to sample 0."""
        self.bloch = np.array([0.0, 0.0, 1.0])
        self.time = 0

    @property
    def p1(self) -> float:
        """Probability of measuring 1."""
        return float((1 - self.bloch[2]) / 2)

    def drive(self, i_codes: IntArray, q_codes: IntArray) -> None:
        """Apply DAC samples that start at the current time, then advance the time.

        Implements: CTL-QBT-001, CTL-QBT-002, CTL-QBT-003, CTL-QBT-004, CTL-QBT-005

        Rabi angle (QBT-002), rotation axis (QBT-003) and detuning (QBT-004)
        all follow from the per-sample rotation in the rotating frame.

        The caller must have made the samples for this start time: see
        :func:`play_pulse`, which takes the NCO phase from the qubit's clock.
        """
        i_codes = np.asarray(i_codes, dtype=np.int64)
        q_codes = np.asarray(q_codes, dtype=np.int64)
        if i_codes.shape != q_codes.shape or i_codes.ndim != 1:
            raise ValueError("i_codes and q_codes must be 1-D arrays of the same length")
        p = self.params
        k = self.time + np.arange(i_codes.size)
        frame = np.exp(-2j * math.pi * ((p.frequency_hz * k / p.clock_hz) % 1.0))
        c = (i_codes + 1j * q_codes) / FULL_SCALE * frame
        angles = 2 * math.pi * p.rabi_hz_at_full_scale * np.abs(c) / p.clock_hz
        for value, angle in zip(c, angles, strict=True):
            if angle > 0:
                axis = np.array([value.real, value.imag, 0.0]) / abs(value)
                self.bloch = _rotate(self.bloch, axis, float(angle))
            self.bloch = _relax(self.bloch, 1, p)
        self.time += int(i_codes.size)

    def idle(self, num_samples: int) -> None:
        """Wait ``num_samples`` clock cycles with no drive.

        Implements: CTL-QBT-005
        """
        if num_samples < 0:
            raise ValueError(f"num_samples must not be negative, got {num_samples}")
        self.bloch = _relax(self.bloch, num_samples, self.params)
        self.time += num_samples


def play_pulse(
    qubit: VirtualQubit, envelope: IntArray, amplitude: int, ftw: int, *, offset: int = 0
) -> tuple[IntArray, IntArray]:
    """Make one pulse with the free-running NCO's phase at ``qubit.time``, and drive it.

    Implements: CTL-QBT-001

    The NCO started at 0 when the qubit was reset, so on sample ``k`` its
    accumulator holds ``k × ftw mod 2**32`` (CTL-NCO-002). Returns the I and Q
    codes that were played.
    """
    start = nco.phase_at(ftw, qubit.time)
    i_codes, q_codes = pulse.pulse_iq(envelope, amplitude, ftw, offset=offset, start=start)
    qubit.drive(i_codes, q_codes)
    return i_codes, q_codes


def rabi_angle(envelope: IntArray, amplitude: int, params: QubitParams | None = None) -> float:
    """Float reference: the rotation angle of an on-resonance pulse, in radians.

    Implements: CTL-QBT-002

    ``θ = 2π × rabi_hz_at_full_scale × area × amplitude / f_clk``, with the
    envelope area in samples. P(1) after the pulse, from |0⟩, is sin²(θ / 2).
    """
    p = params or QubitParams()
    area = float(np.sum(envelope)) / (1 << pulse.ENVELOPE_BITS)
    scale = amplitude / (1 << pulse.AMPLITUDE_BITS)
    return 2 * math.pi * p.rabi_hz_at_full_scale * area * scale / p.clock_hz


def _rotate(vector: BlochVector, axis: BlochVector, angle: float) -> BlochVector:
    """Rotate ``vector`` by ``angle`` about the unit ``axis`` (right-hand rule, Rodrigues)."""
    cos, sin = math.cos(angle), math.sin(angle)
    rotated: BlochVector = (
        vector * cos + np.cross(axis, vector) * sin + axis * np.dot(axis, vector) * (1 - cos)
    )
    return rotated


def _relax(vector: BlochVector, num_samples: int, params: QubitParams) -> BlochVector:
    """Apply T1 and T2 decay over ``num_samples`` clock cycles."""
    dt = num_samples / params.clock_hz
    t1_factor = math.exp(-dt / params.t1_s)
    t2_factor = math.exp(-dt / params.t2_s)
    x, y, z = vector
    return np.array([x * t2_factor, y * t2_factor, 1 - (1 - z) * t1_factor])
