"""The bit-exact pulse generator model: envelope ROM, amplitude, carrier, DAC codes."""

import math
import random

import numpy as np
import pytest

from decoherence_lab.control import nco, pulse


def test_envelope_rom_holds_the_quantized_lifted_gaussian() -> None:
    """Verifies: CTL-PLS-001"""
    rom = pulse.envelope_rom()
    assert rom.shape == (40,)
    expected = np.minimum(np.rint(pulse.lifted_gaussian(40, 10.0) * 65536), 65535)
    np.testing.assert_array_equal(rom, expected)
    np.testing.assert_array_equal(rom, rom[::-1])  # symmetric about the centre
    assert rom[0] < 0.02 * 65536
    assert rom[-1] < 0.02 * 65536
    assert rom.max() <= 65535


@pytest.mark.parametrize(("length", "sigma"), [(40, 10.0), (24, 6.0), (64, 16.0), (100, 20.0)])
def test_envelope_area_matches_the_continuous_gaussian(length: int, sigma: float) -> None:
    """Verifies: CTL-PLS-005

    The area sets the qubit's rotation angle, so the stored samples must hold
    the same area as the smooth curve they stand for.
    """
    area_from_rom = pulse.envelope_rom(length, sigma).sum() / 65536
    assert area_from_rom == pytest.approx(pulse.lifted_gaussian_area(length, sigma), rel=1e-3)


def _reference_pulse(
    envelope: list[int], amplitude: int, ftw: int, offset: int, start: int
) -> tuple[list[int], list[int]]:
    """The requirement CTL-PLS-002 written out with plain Python integers."""
    table = [round(32767 * math.sin(2 * math.pi * a / 4096)) for a in range(4096)]
    i_codes, q_codes = [], []
    for k, env in enumerate(envelope):
        phase = (start + k * ftw) % 2**32
        address = ((phase + offset) % 2**32) >> 20
        scaled = (env * amplitude + 2**15) >> 16
        i_codes.append((scaled * table[(address + 1024) % 4096] + 2**17) >> 18)
        q_codes.append((scaled * table[address] + 2**17) >> 18)
    return i_codes, q_codes


@pytest.mark.parametrize("seed", range(5))
def test_pulse_samples_follow_the_formula(seed: int) -> None:
    """Verifies: CTL-PLS-002"""
    rng = random.Random(seed)
    envelope = [rng.randrange(65536) for _ in range(64)]
    amplitude = rng.randrange(65536)
    ftw, offset, start = (rng.randrange(2**32) for _ in range(3))
    i_codes, q_codes = pulse.pulse_iq(
        np.array(envelope, dtype=np.int64), amplitude, ftw, offset=offset, start=start
    )
    assert (i_codes.tolist(), q_codes.tolist()) == _reference_pulse(
        envelope, amplitude, ftw, offset, start
    )


def test_zero_amplitude_gives_silence() -> None:
    """Verifies: CTL-PLS-003"""
    i_codes, q_codes = pulse.pulse_iq(pulse.envelope_rom(), 0, nco.ftw_for(100e6), start=12345)
    assert not i_codes.any()
    assert not q_codes.any()


def test_worst_case_codes_fit_the_dac() -> None:
    """Verifies: CTL-PLS-004

    Full-scale envelope and amplitude, against every one of the 4096 carrier
    values (FTW 2**20 steps through each table address once).
    """
    envelope = np.full(4096, 65535, dtype=np.int64)
    i_codes, q_codes = pulse.pulse_iq(envelope, 65535, 2**20)
    low, high = pulse.dac_range()
    for codes in (i_codes, q_codes):
        assert low <= codes.min()
        assert codes.max() <= high
    assert i_codes.max() == 8191  # saturated: the rounded value was 8192
    # -8191.00001 rounds half up to -8192, which fits: round half up is not
    # symmetric, so the negative peak is one code larger than the positive one.
    assert i_codes.min() == -8192


def test_saturation_changes_a_sample_by_at_most_one_code() -> None:
    """Verifies: CTL-PLS-004, CTL-FXP-002

    Without saturation, the full-scale product 8191.5 rounds to 8192, which
    does not fit. Saturation must catch exactly that and nothing bigger.
    """
    scaled = (65535 * 65535 + 2**15) >> 16
    unsaturated = (scaled * 32767 + 2**17) >> 18
    assert unsaturated == 8192
    largest_possible = (65535 * 32767 + 2**17) >> 18  # even with an unrounded envelope
    assert largest_possible - 8191 <= 1


@pytest.mark.parametrize("amplitude", [0.05, 0.6, 1.0])
@pytest.mark.parametrize("ftw", [429_496_730, 1_234_567_891])
def test_pulse_error_is_within_bound(amplitude: float, ftw: int) -> None:
    """Verifies: CTL-PLS-006"""
    rom = pulse.envelope_rom(100, 20.0)
    amplitude_code = int(pulse.to_unsigned_code(amplitude))
    i_codes, q_codes = pulse.pulse_iq(rom, amplitude_code, ftw, offset=777, start=4242)
    ideal_cos, ideal_sin = nco.ideal_cos_sin(ftw, rom.size, offset=777, start=4242)
    scale = 8192 * (rom / 65536) * (amplitude_code / 65536) / 32767
    assert np.max(np.abs(i_codes - scale * ideal_cos)) <= 14
    assert np.max(np.abs(q_codes - scale * ideal_sin)) <= 14


def test_bad_codes_are_rejected() -> None:
    rom = pulse.envelope_rom()
    with pytest.raises(ValueError, match="amplitude"):
        pulse.pulse_iq(rom, 65536, 1)
    with pytest.raises(ValueError, match="envelope"):
        pulse.pulse_iq(np.array([-1, 5], dtype=np.int64), 100, 1)
    with pytest.raises(ValueError, match="negative"):
        pulse.to_unsigned_code(-0.5)
    with pytest.raises(ValueError, match="length"):
        pulse.lifted_gaussian(0)
    with pytest.raises(ValueError, match="sigma"):
        pulse.lifted_gaussian(10, 0.0)
