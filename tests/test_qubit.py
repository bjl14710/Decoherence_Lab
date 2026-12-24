"""The virtual qubit: rotating frame, Rabi angle, rotation axis, detuning, T1 and T2."""

import math

import numpy as np
import pytest

from decoherence_lab.control import nco, pulse
from decoherence_lab.control.qubit import QubitParams, VirtualQubit, play_pulse, rabi_angle

IDEAL = QubitParams(t1_s=math.inf, t2_s=math.inf)  # no decoherence
QUBIT_FTW = nco.ftw_for(IDEAL.frequency_hz)
ENVELOPE = pulse.envelope_rom()
PI_AMPLITUDE = round(math.pi / rabi_angle(ENVELOPE, 1 << 16, IDEAL) * (1 << 16))


def _pulsed(
    amplitude: int, *, ftw: int = QUBIT_FTW, offset: int = 0, wait: int = 0
) -> VirtualQubit:
    qubit = VirtualQubit(IDEAL)
    qubit.idle(wait)
    play_pulse(qubit, ENVELOPE, amplitude, ftw, offset=offset)
    return qubit


def test_drive_uses_the_rotating_frame_and_absolute_time() -> None:
    """Verifies: CTL-QBT-001

    The same pulse started at different times must do the same thing when the
    NCO phase follows the clock, and something different when it does not.
    Same means within 0.002: the NCO is 0.09 Hz off the qubit and its phase
    is truncated differently at each start time.
    """
    reference = _pulsed(PI_AMPLITUDE // 2).bloch
    for wait in (1, 7, 1000, 123_457):
        assert _pulsed(PI_AMPLITUDE // 2, wait=wait).bloch == pytest.approx(reference, abs=2e-3)

    stale = VirtualQubit(IDEAL)
    stale.idle(3)  # 3 samples at 100 MHz is 108° of carrier phase
    i_codes, q_codes = pulse.pulse_iq(ENVELOPE, PI_AMPLITUDE // 2, QUBIT_FTW, start=0)
    stale.drive(i_codes, q_codes)
    assert stale.bloch[2] == pytest.approx(reference[2], abs=1e-3)  # same angle ...
    assert stale.bloch[:2] != pytest.approx(reference[:2], abs=0.1)  # ... different axis


def test_drive_advances_the_clock_and_checks_its_input() -> None:
    """Verifies: CTL-QBT-001"""
    qubit = VirtualQubit(IDEAL)
    play_pulse(qubit, ENVELOPE, 0, QUBIT_FTW)
    assert qubit.time == ENVELOPE.size
    assert qubit.bloch.tolist() == [0.0, 0.0, 1.0]  # zero amplitude does nothing
    with pytest.raises(ValueError, match="same length"):
        qubit.drive(np.zeros(3, dtype=np.int64), np.zeros(4, dtype=np.int64))
    qubit.reset()
    assert qubit.time == 0


def test_on_resonance_population_follows_the_rabi_formula() -> None:
    """Verifies: CTL-QBT-002

    P(1) = sin²(θ / 2) over the whole amplitude range; θ grows with the
    envelope's area times the amplitude.
    """
    for amplitude in range(0, 65536, 1024):
        theta = rabi_angle(ENVELOPE, amplitude, IDEAL)
        assert _pulsed(amplitude).p1 == pytest.approx(math.sin(theta / 2) ** 2, abs=1e-3)
    assert _pulsed(PI_AMPLITUDE).p1 > 0.999
    assert _pulsed(2 * PI_AMPLITUDE).p1 < 0.001  # a 2π pulse comes back to |0⟩


def test_phase_offset_chooses_the_rotation_axis() -> None:
    """Verifies: CTL-QBT-003

    A π/2 pulse about +X takes |0⟩ to (0, −1, 0); about +Y, to (1, 0, 0).
    """
    half = PI_AMPLITUDE // 2
    assert _pulsed(half).bloch == pytest.approx([0, -1, 0], abs=0.01)
    assert _pulsed(half, offset=1 << 30).bloch == pytest.approx([1, 0, 0], abs=0.01)
    assert _pulsed(half, offset=1 << 31).bloch == pytest.approx([0, 1, 0], abs=0.01)  # −X


@pytest.mark.parametrize("detuning_hz", [0.0, 2e6, 5e6, 10e6, 20e6])
def test_detuned_square_pulse_follows_the_generalized_rabi_formula(detuning_hz: float) -> None:
    """Verifies: CTL-QBT-004, CTL-QBT-001"""
    length, amplitude = 300, 8000
    ftw = nco.ftw_for(IDEAL.frequency_hz + detuning_hz)
    qubit = VirtualQubit(IDEAL)
    i_codes, _ = play_pulse(qubit, np.full(length, 65535), amplitude, ftw)
    drive = float(np.abs(i_codes).max()) / 8192  # the DAC amplitude actually played
    omega = 2 * math.pi * IDEAL.rabi_hz_at_full_scale * drive
    delta = 2 * math.pi * (nco.frequency_of(ftw) - IDEAL.frequency_hz)
    wobble = math.hypot(omega, delta)
    t = length / IDEAL.clock_hz
    expected = omega**2 / wobble**2 * math.sin(wobble * t / 2) ** 2
    assert qubit.p1 == pytest.approx(expected, abs=1e-3)


def test_pi_pulse_at_the_wrong_frequency_misses() -> None:
    """Verifies: CTL-QBT-004

    A negative test: the model must not assume the drive is on resonance.
    """
    assert _pulsed(PI_AMPLITUDE).p1 > 0.999
    assert _pulsed(PI_AMPLITUDE, ftw=nco.ftw_for(110e6)).p1 < 0.9
    assert _pulsed(PI_AMPLITUDE, ftw=nco.ftw_for(130e6)).p1 < 0.1


def test_idle_relaxes_with_t1_and_dephases_with_t2() -> None:
    """Verifies: CTL-QBT-005"""
    params = QubitParams(t1_s=20e-6, t2_s=15e-6)
    for wait in (0, 1000, 20_000, 60_000):
        qubit = VirtualQubit(params)
        qubit.bloch = np.array([0.6, 0.0, -0.8])
        qubit.idle(wait)
        tau = wait / params.clock_hz
        assert qubit.bloch[0] == pytest.approx(0.6 * math.exp(-tau / params.t2_s), rel=1e-12)
        assert qubit.bloch[2] == pytest.approx(1 - 1.8 * math.exp(-tau / params.t1_s), rel=1e-12)
        assert qubit.time == wait


def test_decay_also_acts_during_a_pulse() -> None:
    """Verifies: CTL-QBT-005

    A π pulse on a qubit with T1 = 100 ns loses noticeable population in 40 ns.
    """
    lossy = VirtualQubit(QubitParams(t1_s=100e-9, t2_s=100e-9))
    play_pulse(lossy, ENVELOPE, PI_AMPLITUDE, QUBIT_FTW)
    assert 0.6 < lossy.p1 < 0.95


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("t1_s", 0.0, "positive"),
        ("t2_s", -1.0, "positive"),
        ("t2_s", 50e-6, "must not exceed"),
        ("rabi_hz_at_full_scale", 0.0, "positive"),
        ("frequency_hz", 1e9, "frequency_hz"),
        ("clock_hz", 0.0, "clock_hz"),
    ],
)
def test_bad_parameters_are_rejected(field: str, value: float, message: str) -> None:
    """Verifies: CTL-QBT-006"""
    with pytest.raises(ValueError, match=message):
        QubitParams(**{field: value})


def test_idle_rejects_negative_time() -> None:
    """Verifies: CTL-QBT-006"""
    with pytest.raises(ValueError, match="negative"):
        VirtualQubit().idle(-1)
