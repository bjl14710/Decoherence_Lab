"""cocotb testbench: the VHDL phase accumulator against the Python golden model.

Runs inside the simulator; start it with ``uv run python tools/run_hdl_tests.py``.
Inputs change and outputs are read on the falling edge, half a cycle away from
the rising edge the design uses, so there is no race over who goes first.
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.handle import HierarchyObject
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from decoherence_lab.control import nco

SEED = 2026
RANDOM_WORDS = 40
LONG_RUN = 20_000


async def start(dut: HierarchyObject, ftw: int) -> None:
    """Start the 1 ns clock, hold reset for two cycles, and release it with ``ftw`` applied."""
    dut.rst.value = 1
    dut.ftw.value = ftw
    Clock(dut.clk, 1, unit="ns").start()
    for _ in range(2):
        await FallingEdge(dut.clk)
    dut.rst.value = 0


async def record(dut: HierarchyObject, cycles: int) -> list[int]:
    """Return ``phase`` on ``cycles`` consecutive cycles, starting with the current one."""
    seen = []
    for _ in range(cycles):
        seen.append(dut.phase.value.to_unsigned())
        await FallingEdge(dut.clk)
    return seen


def expected(ftw: int, cycles: int, bits: int, start: int = 0) -> list[int]:
    """Golden model, narrowed to ``bits``.

    The model is 32 bits wide. Putting a narrow word in its top bits makes it
    wrap at the same place, so one model covers every width up to 32.
    """
    shift = nco.PHASE_BITS - bits
    return [int(p) >> shift for p in nco.phases(ftw << shift, cycles, start << shift)]


@cocotb.test()
async def matches_model_for_edge_and_random_words(dut: HierarchyObject) -> None:
    """Every cycle equals the model, for edge-case and random tuning words.

    Verifies: CTL-NCO-002, CTL-HDL-001, CTL-HDL-004
    """
    bits = len(dut.phase)
    top = 1 << bits
    rng = random.Random(SEED)
    words = [0, 1, top // 2, top - 1, top // 10]
    words += [rng.randrange(top) for _ in range(RANDOM_WORDS)]
    await start(dut, 0)
    for ftw in words:
        dut.rst.value = 1
        dut.ftw.value = ftw
        await FallingEdge(dut.clk)
        dut.rst.value = 0
        assert await record(dut, 200) == expected(ftw, 200, bits), f"ftw = {ftw}"


@cocotb.test()
async def matches_model_over_a_long_run(dut: HierarchyObject) -> None:
    """100 MHz at 1 GS/s for 20,000 cycles: about 2,000 wraps with no drift.

    Verifies: CTL-NCO-002, CTL-HDL-001
    """
    bits = len(dut.phase)
    ftw = nco.ftw_for(100e6) >> (nco.PHASE_BITS - bits)
    await start(dut, ftw)
    assert await record(dut, LONG_RUN) == expected(ftw, LONG_RUN, bits)


@cocotb.test()
async def reset_is_synchronous(dut: HierarchyObject) -> None:
    """Reset acts only on a rising edge, wins over counting, and holds phase at 0.

    Verifies: CTL-HDL-002
    """
    await start(dut, 3)
    await record(dut, 10)
    before = dut.phase.value.to_unsigned()
    assert before == 30
    dut.rst.value = 1
    await Timer(100, unit="ps")  # still before the rising edge
    assert dut.phase.value.to_unsigned() == before
    dut.rst.value = 0  # a pulse that no rising edge sees must do nothing
    await FallingEdge(dut.clk)
    assert dut.phase.value.to_unsigned() == before + 3

    dut.rst.value = 1
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert await record(dut, 5) == [0] * 5
    dut.rst.value = 0
    assert await record(dut, 4) == [0, 3, 6, 9]


@cocotb.test()
async def retuning_is_phase_continuous(dut: HierarchyObject) -> None:
    """A new tuning word acts on the next edge and carries on from the current phase.

    Verifies: CTL-HDL-003, CTL-NCO-002
    """
    bits = len(dut.phase)
    top = 1 << bits
    rng = random.Random(SEED + 1)
    ftw = rng.randrange(top)
    await start(dut, ftw)
    phase = 0
    for _ in range(50):
        cycles = rng.randrange(1, 40)
        seen = await record(dut, cycles)
        assert seen == expected(ftw, cycles, bits, start=phase)
        phase = (seen[-1] + ftw) % top
        ftw = rng.randrange(top)
        dut.ftw.value = ftw
