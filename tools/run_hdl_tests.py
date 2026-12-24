"""Run the cocotb testbenches on the VHDL with GHDL, and write one JUnit XML file.

    uv run python tools/run_hdl_tests.py            # needs ghdl on the PATH
    uv run python tools/run_hdl_tests.py --waves    # also writes .ghw waveforms
    uv run python tools/run_hdl_tests.py --speed    # only measures simulation speed

Each entry in ``BENCHES`` is one simulator run: a VHDL top level, its testbench
module and its generics. Before simulating, every top level also goes through
``ghdl --synth``, which rejects code that simulates but cannot become hardware.

Results go to ``build/hdl/results.xml``, for ``tools/traceability.py``. Exits
with status 1 if anything fails.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from cocotb_tools.check_results import get_results
from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parent.parent
RTL = ROOT / "hdl/rtl"
BUILD = ROOT / "build/hdl"
STANDARD = "--std=08"


@dataclass(frozen=True)
class Bench:
    top: str
    generics: dict[str, int] = field(default_factory=dict)
    kind: str = "test"  # "test" or "speed": the first word of the testbench module

    @property
    def name(self) -> str:
        return "-".join([self.kind, self.top, *(f"{k}{v}" for k, v in self.generics.items())])

    @property
    def module(self) -> str:
        return f"hdl.tests.{self.kind}_{self.top}"


BENCHES = [
    Bench("phase_accumulator", {"PHASE_BITS": 32}),
    Bench("phase_accumulator", {"PHASE_BITS": 8}),
]
SPEED_BENCH = Bench("phase_accumulator", {"PHASE_BITS": 32}, kind="speed")


def synthesize(bench: Bench, sources: list[Path]) -> None:
    """Check that the design can become hardware; the netlist is thrown away."""
    folder = BUILD / f"synth-{bench.name}"
    folder.mkdir(parents=True, exist_ok=True)
    generics = [f"-g{name}={value}" for name, value in bench.generics.items()]
    command = ["ghdl", "--synth", STANDARD, *generics, *map(str, sources), "-e", bench.top]
    subprocess.run(command, cwd=folder, check=True, stdout=subprocess.DEVNULL)


def simulate(bench: Bench, sources: list[Path], waves: bool) -> Path:
    """Build and run one bench; return its results file."""
    folder = BUILD / bench.name
    runner = get_runner("ghdl")
    runner.build(
        sources=sources,
        hdl_toplevel=bench.top,
        build_args=[STANDARD],
        build_dir=folder,
        always=True,
    )
    return runner.test(
        test_module=bench.module,
        hdl_toplevel=bench.top,
        test_args=[STANDARD],
        parameters=bench.generics,
        build_dir=folder,
        waves=waves,
    )


def merge(files: list[Path], target: Path) -> None:
    """Put the test suites of several JUnit files into one."""
    merged = ET.Element("testsuites")
    for path in files:
        merged.extend(ET.parse(path).getroot().iter("testsuite"))
    ET.ElementTree(merged).write(target, encoding="utf-8", xml_declaration=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--waves", action="store_true", help="write a .ghw waveform per bench")
    parser.add_argument("--speed", action="store_true", help="only measure simulation speed")
    args = parser.parse_args(argv)
    if shutil.which("ghdl") is None:
        print("ghdl is not on the PATH; see hdl/README.md for how to install it", file=sys.stderr)
        return 1

    # cocotb hands sys.path to the Python inside the simulator, which has to
    # find the testbench modules as hdl.tests.<name>.
    sys.path.insert(0, str(ROOT))
    sources = sorted(RTL.glob("*.vhd"))
    if args.speed:
        simulate(SPEED_BENCH, sources, waves=False)
        return 0
    files = []
    for bench in BENCHES:
        synthesize(bench, sources)
        files.append(simulate(bench, sources, args.waves))
    counts = [get_results(path) for path in files]  # raises if a simulation crashed
    merge(files, BUILD / "results.xml")
    total, failed = sum(c[0] for c in counts), sum(c[1] for c in counts)
    print(f"HDL: {total} tests in {len(BENCHES)} benches, {failed} failed")
    return 1 if failed or not total else 0


if __name__ == "__main__":
    sys.exit(main())
