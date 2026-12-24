# VHDL blocks

The hardware side of the [control layer](../docs/ROADMAP.md). Every block is
VHDL-2008, uses only `std_logic_1164` and `numeric_std`, and is compared with
its Python model clock cycle by clock cycle. **Simulation only:** nothing here
has been run on an FPGA.

| Block | Model | Testbench |
|---|---|---|
| [`rtl/phase_accumulator.vhd`](rtl/phase_accumulator.vhd) | [`nco.phases`](../src/decoherence_lab/control/nco.py) | [`tests/test_phase_accumulator.py`](tests/test_phase_accumulator.py) |

## Run it

[GHDL](https://github.com/ghdl/ghdl) is the simulator. [cocotb](https://docs.cocotb.org/)
lets the testbenches be written in Python; `uv sync` installs it.

On macOS:

```bash
brew install --cask ghdl
```

On Ubuntu 24.04, use the release that CI uses (GHDL 6.0.0). The commands are
in the `hdl` job of [`ci.yml`](../.github/workflows/ci.yml).

Then, from the repository root:

```bash
uv run python tools/run_hdl_tests.py
```

Add `--waves` to get waveforms in `build/hdl/<bench>/*.ghw`, which GTKWave and
Surfer open.

Checked with GHDL 6.0.0 and 5.1.1 on Linux. Not yet tried on macOS.
