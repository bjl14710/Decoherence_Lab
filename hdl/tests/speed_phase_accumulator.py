"""How many clock cycles per second the simulator manages. A measurement, not a test.

Run with ``uv run python tools/run_hdl_tests.py --speed``.
"""

import time

import cocotb
from cocotb.clock import Clock
from cocotb.handle import HierarchyObject
from cocotb.triggers import FallingEdge, Timer


@cocotb.test()
async def cycles_per_second(dut: HierarchyObject) -> None:
    """Once with Python reading the output on every cycle, once with Python idle."""
    dut.rst.value = 1
    dut.ftw.value = 429_496_730
    Clock(dut.clk, 1, unit="ns").start()
    await Timer(2, unit="ns")
    dut.rst.value = 0

    cycles = 100_000
    began = time.perf_counter()
    for _ in range(cycles):
        await FallingEdge(dut.clk)
        dut.phase.value.to_unsigned()
    reading = cycles / (time.perf_counter() - began)

    cycles = 500_000
    began = time.perf_counter()
    await Timer(cycles, unit="ns")
    idle = cycles / (time.perf_counter() - began)
    cocotb.log.info("SPEED: %.0f cycles/s reading every cycle, %.0f idle", reading, idle)
