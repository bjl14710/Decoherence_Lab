"""Dispersive readout: the ADC model, the bit-exact demodulator and discriminator, fidelity."""

import cmath
import dataclasses
import math

import numpy as np
import pytest

from decoherence_lab.control import nco, readout
from decoherence_lab.control.readout import ReadoutParams

NO_DECAY = ReadoutParams(t1_s=math.inf)
QUIET = ReadoutParams(noise_codes=0.0, t1_s=math.inf)


def _both_states(shots: int) -> np.ndarray:
    return np.repeat([0, 1], shots)


def _fidelity(params: ReadoutParams, num_samples: int, shots: int, seed: int) -> float:
    """Calibrate on one set of shots, then measure fidelity on a fresh set."""
    rng = np.random.default_rng(seed)
    zeros, ones = np.zeros(shots, dtype=np.int64), np.ones(shots, dtype=np.int64)
    found = readout.calibrate(
        readout.adc_samples(zeros, num_samples, params, rng),
        readout.adc_samples(ones, num_samples, params, rng),
        params.ftw,
    )
    states = _both_states(shots)
    i_acc, _ = readout.demodulate(
        readout.adc_samples(states, num_samples, params, rng), params.ftw, offset=found.offset
    )
    return readout.assignment_fidelity(readout.discriminate(i_acc, found.threshold), states)


def test_states_are_drawn_with_the_given_probability_and_seed() -> None:
    """Verifies: CTL-RDO-001"""
    states = readout.sample_states(0.3, 100_000, np.random.default_rng(5))
    assert abs(states.mean() - 0.3) < 4 * math.sqrt(0.3 * 0.7 / 100_000)
    again = readout.sample_states(0.3, 100_000, np.random.default_rng(5))
    assert np.array_equal(states, again)
    assert readout.sample_states(0.0, 10, np.random.default_rng(0)).tolist() == [0] * 10
    with pytest.raises(ValueError, match="p1"):
        readout.sample_states(1.5, 10, np.random.default_rng(0))


def test_noise_free_samples_follow_the_formula() -> None:
    """Verifies: CTL-RDO-001"""
    adc = readout.adc_samples(np.array([0, 1]), 200, QUIET, np.random.default_rng(0), start=777)
    phase = nco.phases(QUIET.ftw, 200, 777).astype(np.float64) * 2 * math.pi / 2**32
    for row, response in zip(adc, (QUIET.response_0, QUIET.response_1), strict=True):
        expected = np.rint((response * np.exp(1j * phase)).real).astype(np.int64)
        assert row.tolist() == expected.tolist()


def test_adc_saturates_and_repeats_with_the_same_seed() -> None:
    """Verifies: CTL-RDO-001, CTL-FXP-002"""
    loud = dataclasses.replace(NO_DECAY, noise_codes=20_000.0)
    adc = readout.adc_samples(np.zeros(50, dtype=np.int64), 400, loud, np.random.default_rng(3))
    assert adc.min() == -8192 and adc.max() == 8191
    again = readout.adc_samples(np.zeros(50, dtype=np.int64), 400, loud, np.random.default_rng(3))
    assert np.array_equal(adc, again)


def test_excited_shots_decay_after_an_exponential_time() -> None:
    """Verifies: CTL-RDO-001

    With no noise, a shot reads response_1 until it decays and response_0
    after; the mean decay time must be T1.
    """
    params = dataclasses.replace(QUIET, t1_s=200e-9)  # 200 samples
    num_samples, shots = 4000, 4000
    adc = readout.adc_samples(
        np.ones(shots, dtype=np.int64), num_samples, params, np.random.default_rng(8)
    )
    ground = readout.adc_samples(
        np.zeros(1, dtype=np.int64), num_samples, params, np.random.default_rng(0)
    )[0]
    differs = adc != ground[None, :]
    # The last sample that still differs from the ground response marks the decay.
    decay = num_samples - np.argmax(differs[:, ::-1], axis=1)
    assert abs(decay.mean() - 200) < 4 * 200 / math.sqrt(shots) + 2
    assert readout.adc_samples(
        np.zeros(3, dtype=np.int64), 10, QUIET, np.random.default_rng(0)
    ).shape == (3, 10)


def test_demodulator_matches_a_plain_python_sum() -> None:
    """Verifies: CTL-RDO-002"""
    rng = np.random.default_rng(11)
    adc = rng.integers(-8192, 8192, size=(4, 333))
    for ftw, offset, start in [
        (QUIET.ftw, 0, 0),
        (123_456_789, 1 << 30, 99),
        (2**32 - 1, 7, 2**31),
    ]:
        cos, sin = nco.nco_samples(ftw, 333, offset=offset, start=start)
        i_acc, q_acc = readout.demodulate(adc, ftw, offset=offset, start=start)
        for row, i_value, q_value in zip(adc.tolist(), i_acc.tolist(), q_acc.tolist(), strict=True):
            assert i_value == sum(x * c for x, c in zip(row, cos.tolist(), strict=True))
            assert q_value == -sum(x * s for x, s in zip(row, sin.tolist(), strict=True))


def test_accumulators_cannot_overflow_within_the_window() -> None:
    """Verifies: CTL-RDO-003

    The worst case is a full-scale ADC sample times a full-scale cosine on
    every one of 2**18 samples. It must fit in 48 signed bits; longer windows
    must be rejected.
    """
    worst = np.full((1, readout.MAX_WINDOW), -8192, dtype=np.int64)
    i_acc, q_acc = readout.demodulate(worst, ftw=0)  # FTW 0: cos stays at 32767
    assert int(i_acc[0]) == -8192 * 32767 * 2**18
    assert -(2**47) <= int(i_acc[0]) < 2**47 and int(q_acc[0]) == 0
    with pytest.raises(ValueError, match="limited"):
        readout.demodulate(np.zeros((1, readout.MAX_WINDOW + 1), dtype=np.int64), ftw=0)
    with pytest.raises(ValueError, match="ADC codes"):
        readout.demodulate(np.array([[8192]]), ftw=0)


def test_discriminator_is_a_strict_compare_on_i() -> None:
    """Verifies: CTL-RDO-004"""
    i_acc = np.array([-(2**47), -1, 0, 1, 99, 100, 101, 2**47 - 1])
    assert readout.discriminate(i_acc, 100).tolist() == [0, 0, 0, 0, 0, 0, 1, 1]
    assert readout.discriminate(i_acc, -1).tolist() == [0, 0, 1, 1, 1, 1, 1, 1]
    with pytest.raises(ValueError, match="48"):
        readout.discriminate(i_acc, 2**47)


@pytest.mark.parametrize("degrees", [0, 30, 90, 180, 250])
def test_phase_offset_turns_the_iq_point(degrees: int) -> None:
    """Verifies: CTL-RDO-005

    With no noise and a whole number of IF periods (20 samples at 50 MHz),
    the demodulated point is 32767 × N / 2 × response, turned by −offset.
    """
    num_samples = 2000
    adc = readout.adc_samples(np.array([1]), num_samples, QUIET, np.random.default_rng(0))
    offset = round(degrees / 360 * 2**32) % 2**32
    i_acc, q_acc = readout.demodulate(adc, QUIET.ftw, offset=offset)
    expected = 32767 * num_samples / 2 * QUIET.response_1 * cmath.exp(-1j * math.radians(degrees))
    measured = complex(int(i_acc[0]), int(q_acc[0]))
    assert abs(measured - expected) < 0.01 * abs(expected)


def test_calibration_lays_the_blobs_along_i() -> None:
    """Verifies: CTL-RDO-005"""
    rng = np.random.default_rng(21)
    shots, num_samples = 2000, 400
    adc_0 = readout.adc_samples(np.zeros(shots, dtype=np.int64), num_samples, NO_DECAY, rng)
    adc_1 = readout.adc_samples(np.ones(shots, dtype=np.int64), num_samples, NO_DECAY, rng)
    found = readout.calibrate(adc_0, adc_1, NO_DECAY.ftw)
    # The default responses sit at −30° and +30°, so their difference points at +90°.
    assert found.offset / 2**32 * 360 == pytest.approx(90, abs=2)
    i0, q0 = readout.demodulate(adc_0, NO_DECAY.ftw, offset=found.offset)
    i1, q1 = readout.demodulate(adc_1, NO_DECAY.ftw, offset=found.offset)
    gap = i1.mean() - i0.mean()
    assert gap > 0
    assert abs(q1.mean() - q0.mean()) < 0.05 * gap  # the gap is along I, not Q
    assert found.threshold == round((i0.mean() + i1.mean()) / 2)


def test_noise_only_fidelity_matches_theory() -> None:
    """Verifies: CTL-RDO-006

    100 samples: theory 0.9615. 20,000 shots per state give a standard error
    of about 0.001 on the fidelity; the test allows 0.005.
    """
    measured = _fidelity(NO_DECAY, 100, 20_000, seed=31)
    assert measured == pytest.approx(readout.expected_fidelity(NO_DECAY, 100), abs=0.005)
    assert readout.expected_fidelity(NO_DECAY, 100) == pytest.approx(0.9615, abs=1e-4)


def test_fidelity_is_perfect_without_noise_and_improves_with_integration() -> None:
    """Verifies: CTL-RDO-006"""
    assert _fidelity(QUIET, 20, 200, seed=1) == 1.0
    assert readout.expected_fidelity(QUIET, 20) == 1.0
    short, long = _fidelity(NO_DECAY, 60, 4000, seed=2), _fidelity(NO_DECAY, 400, 4000, seed=3)
    assert short < 0.95 < 0.999 < long


def test_t1_decay_makes_fidelity_peak() -> None:
    """Verifies: CTL-RDO-006

    With T1 = 20 µs, long windows give the qubit time to decay mid-readout,
    so integrating for 3200 samples is worse than for 400.
    """
    best = _fidelity(ReadoutParams(), 400, 2000, seed=4)
    too_long = _fidelity(ReadoutParams(), 3200, 2000, seed=5)
    assert best > 0.99
    assert too_long < best - 0.02


def test_fidelity_needs_both_states_and_bad_parameters_are_rejected() -> None:
    """Verifies: CTL-RDO-006"""
    with pytest.raises(ValueError, match="both states"):
        readout.assignment_fidelity(np.array([0, 1]), np.array([0, 0]))
    with pytest.raises(ValueError, match="noise"):
        ReadoutParams(noise_codes=-1.0)
    with pytest.raises(ValueError, match="t1_s"):
        ReadoutParams(t1_s=0.0)
    with pytest.raises(ValueError, match="frequency"):
        ReadoutParams(frequency_hz=-1.0)
    with pytest.raises(ValueError, match="at least 1"):
        readout.adc_samples(np.array([0]), 0, QUIET, np.random.default_rng(0))
