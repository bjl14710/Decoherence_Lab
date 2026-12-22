"""The bit-exact NCO model: frequency, phase accumulator, lookup table, phase offset."""

import math
import random

import numpy as np
import pytest

from decoherence_lab.control import nco

TWO_32 = 2**32
EDGE_FTWS = [0, 1, 2**31, TWO_32 - 1, 429_496_730]


def test_frequency_follows_the_tuning_word_formula() -> None:
    """Verifies: CTL-NCO-001"""
    assert nco.frequency_of(0) == 0
    assert nco.frequency_of(1) == 1e9 / TWO_32  # 0.23 Hz: the frequency resolution
    assert nco.frequency_of(2**31) == 500e6  # half the clock rate
    assert nco.frequency_of(429_496_730, clock_hz=1e9) == pytest.approx(100_000_000.0931, abs=1e-4)


def test_chosen_tuning_word_is_within_half_a_step() -> None:
    """Verifies: CTL-NCO-001"""
    rng = random.Random(2)
    half_step = 1e9 / 2**33
    for frequency in [0.0, 1.0, 100e6, 499_999_999.9, *(rng.uniform(0, 1e9) for _ in range(500))]:
        ftw = nco.ftw_for(frequency)
        assert abs(nco.frequency_of(ftw) - frequency) <= half_step * (1 + 1e-9)


@pytest.mark.parametrize("bin_index", [1, 37, 1000, 2047, 3000])
def test_spectrum_peak_lands_on_the_programmed_frequency(bin_index: int) -> None:
    """Verifies: CTL-NCO-001

    4096 samples of cos + j·sin, with an FTW that fits a whole number of turns
    in the record, put all their energy in FFT bin ``bin_index``.
    """
    num_samples = 4096
    ftw = bin_index * (TWO_32 // num_samples)
    cosine, sine = nco.nco_samples(ftw, num_samples)
    spectrum = np.abs(np.fft.fft(cosine + 1j * sine))
    assert int(np.argmax(spectrum)) == bin_index
    assert nco.frequency_of(ftw) == pytest.approx(bin_index * 1e9 / num_samples)


@pytest.mark.parametrize("ftw", EDGE_FTWS)
@pytest.mark.parametrize("start", [0, 12345, TWO_32 - 1])
def test_accumulator_wraps_modulo_two_to_the_32(ftw: int, start: int) -> None:
    """Verifies: CTL-NCO-002"""
    expected = [(start + k * ftw) % TWO_32 for k in range(1000)]
    assert nco.phases(ftw, 1000, start).tolist() == expected


def test_accumulator_stays_exact_over_a_long_run() -> None:
    """Verifies: CTL-NCO-002

    k × FTW passes 2**64 here; the result must still be exact modulo 2**32.
    """
    ftw, num_samples = TWO_32 - 1, 2**21
    phase = nco.phases(ftw, num_samples, start=7)
    for k in (0, 1, 2**20, num_samples - 1):
        assert int(phase[k]) == (7 + k * ftw) % TWO_32


@pytest.mark.parametrize("ftw", EDGE_FTWS)
def test_phase_at_a_later_cycle_matches_the_running_accumulator(ftw: int) -> None:
    """Verifies: CTL-NCO-002"""
    run = nco.phases(ftw, 5000, start=99)
    for sample in (0, 1, 4096, 4999):
        assert nco.phase_at(ftw, sample, start=99) == int(run[sample])
    with pytest.raises(ValueError, match="negative"):
        nco.phase_at(ftw, -1)


def test_sine_table_matches_its_definition() -> None:
    """Verifies: CTL-NCO-003"""
    table = nco.sine_table()
    assert table.shape == (4096,)
    expected = [round(32767 * math.sin(2 * math.pi * a / 4096)) for a in range(4096)]
    assert table.tolist() == expected
    assert (table[0], table[1024], table[2048], table[3072]) == (0, 32767, 0, -32767)
    assert table.min() == -32767  # symmetric: -32768 is never used
    np.testing.assert_array_equal(table[1:], -table[:0:-1])  # sin(-x) = -sin(x)


def test_outputs_read_the_table_at_the_top_twelve_bits() -> None:
    """Verifies: CTL-NCO-004"""
    table = nco.sine_table()
    rng = random.Random(3)
    addresses = [0, 1, 1023, 1024, 3071, 3072, 4095, *(rng.randrange(4096) for _ in range(200))]
    low_bits = [rng.randrange(2**20) for _ in addresses]
    phase = np.array(
        [(a << 20) | low for a, low in zip(addresses, low_bits, strict=True)], dtype=np.uint64
    )
    cosine, sine = nco.cos_sin(phase)
    assert sine.tolist() == [int(table[a]) for a in addresses]
    assert cosine.tolist() == [int(table[(a + 1024) % 4096]) for a in addresses]


def test_phase_offset_is_added_before_truncation() -> None:
    """Verifies: CTL-NCO-005"""
    phase = nco.phases(429_496_730, 500, start=99)
    cosine, sine = nco.cos_sin(phase)
    # A quarter turn ahead: cos(θ + π/2) = -sin θ and sin(θ + π/2) = cos θ, exactly.
    shifted_cos, shifted_sin = nco.cos_sin(phase, offset=2**30)
    np.testing.assert_array_equal(shifted_cos, -sine)
    np.testing.assert_array_equal(shifted_sin, cosine)
    # The sum wraps: phase 1 plus offset 2**32 - 1 is phase 0.
    assert nco.lut_address(np.array([1], dtype=np.uint64), offset=TWO_32 - 1).tolist() == [0]
    # Low offset bits carry into the address: 0xFFFFF + 1 crosses into address 1.
    assert nco.lut_address(np.array([0xFFFFF], dtype=np.uint64), offset=1).tolist() == [1]


@pytest.mark.parametrize("ftw", [1, 429_496_730, 1_234_567_891, 2**31 + 12345, TWO_32 - 1])
def test_output_error_is_within_the_truncation_bound(ftw: int) -> None:
    """Verifies: CTL-NCO-006"""
    bound = 32767 * 2 * math.pi / 4096 + 0.5
    cosine, sine = nco.nco_samples(ftw, 50_000, offset=0x1234_5678)
    ideal_cos, ideal_sin = nco.ideal_cos_sin(ftw, 50_000, offset=0x1234_5678)
    assert np.max(np.abs(cosine - ideal_cos)) <= bound
    assert np.max(np.abs(sine - ideal_sin)) <= bound


@pytest.mark.parametrize("bad", [-1, TWO_32])
def test_words_outside_32_bits_are_rejected(bad: int) -> None:
    with pytest.raises(ValueError, match="32 unsigned bits"):
        nco.phases(bad, 4)
    with pytest.raises(ValueError, match="32 unsigned bits"):
        nco.nco_samples(1, 4, offset=bad)


@pytest.mark.parametrize("frequency", [-1.0, 1e9])
def test_frequencies_outside_zero_to_clock_are_rejected(frequency: float) -> None:
    with pytest.raises(ValueError, match="frequency"):
        nco.ftw_for(frequency)
