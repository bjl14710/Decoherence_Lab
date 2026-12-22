# 8. Checking hardware against a model: the phase accumulator in VHDL

> Everything here is **simulated**. The VHDL runs in a simulator (GHDL 6.0.0)
> and has not been put on an FPGA. Numbers are from runs on 2026-12-22.

## The idea in one paragraph

Notes 6 and 7 described the control electronics as Python. This step starts
building them as hardware, with the smallest useful piece: the NCO's **phase
accumulator**, a register that adds the tuning word on every clock. The code is
about ten lines. The real work is the setup around it: a simulator runs the
VHDL, a Python testbench feeds it, and on every clock cycle the hardware's
output must equal the Python model's, bit for bit. Every later block (sine
table, pulse generator, demodulator) will be checked the same way.

## 1. The block

```vhdl
if rising_edge(clk) then
  if rst = '1' then
    phase_reg <= (others => '0');
  else
    phase_reg <= phase_reg + unsigned(ftw);
  end if;
end if;
```

`phase_reg` is an `unsigned` of `PHASE_BITS` bits. The sum has the same width,
so the carry out of the top bit is dropped. That is the "subtract one full
turn" from note 6, and it costs no logic.

A version you can check by hand, with 8 bits (one turn = 256) and tuning word
100:

| Edge after reset | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| phase | 0 | 100 | 200 | 44 | 144 | 244 | 88 |

200 + 100 = 300, and 300 − 256 = 44. That is the wrap.

## 2. The tools

| Tool | What it does | You may know it as |
|---|---|---|
| **GHDL** | Compiles and simulates VHDL | ModelSim / Questa |
| **cocotb** | Lets a testbench be a Python coroutine that waits for clock edges | A UVM-style testbench, without SystemVerilog |
| **Golden model** | The Python function whose output is defined as correct | An independent reference in back-to-back testing |
| `ghdl --synth` | Checks that the code can become gates and flip-flops, not just simulate | A quick synthesis run |

The testbench imports `nco.phases`, the function the rest of the project
already uses. There is no separate table of expected values that could drift.

## 3. Reading a signal at the right moment

The register changes on the **rising** edge. If the testbench also read and
wrote on the rising edge, the result would depend on which ran first: a
**race**. So the testbench does everything on the **falling** edge, half a cycle
away from the change.

Another simulator detail: before reset, the register is not 0 but **`'U'`**,
uninitialized. `'U'` plus anything is unknown, so a testbench that forgets reset
fails with "contains non-0/1 values" and never sees a wrong number. A real
flip-flop would come up as *some* value, so this is the simulator being
stricter than the hardware, on purpose.

## 4. What the tests check, and whether they can fail

| Test | What it would catch |
|---|---|
| Edge-case and 40 random tuning words, 200 cycles each | Wrong arithmetic, wrong width |
| 20,000 cycles at 100 MHz (about 2,000 wraps) | Slow drift |
| Reset only acts on a clock edge | An accidental asynchronous reset |
| Tuning word changed 50 times mid-run | A phase jump or a late update when retuning |

All four run at 32 bits and at 8 bits: 8 tests in total. A test that cannot
fail proves nothing, so the design was broken on purpose in seven ways:

| Broken design | Tests that failed (of 8) |
|---|---|
| Subtracts instead of adds | 8 |
| Reset sets all ones | 8 |
| Reset does nothing | 8 |
| Lowest bit of the tuning word ignored | 7 |
| Asynchronous reset | 2 (reset test) |
| Phase restarts when the tuning word changes | 2 (retuning test) |
| Tuning word used one clock late | 2 (retuning test) |

The last three are the interesting ones. Comparing long runs at a fixed
frequency never notices them; only the test aimed at that behaviour does.

## 5. How fast is it?

Python talks to the simulator on every clock, and that costs time. On the
development machine, over three runs: **81,000 to 88,000 cycles per second** when
Python reads the output on every cycle, **130,000 to 187,000** when Python stays
out of the way. One simulated second at 1 GS/s would take hours.

That sets a budget for the closed loop in C6. One shot with a 40-cycle pulse
and a 400-cycle readout is 440 cycles, so roughly 200 shots per second. The
long waits in a T1 experiment (tens of thousands of cycles each) must be
skipped in the qubit model instead of being clocked through.

## Check it yourself

Install GHDL first: see [hdl/README.md](../../hdl/README.md).

```bash
uv run python tools/run_hdl_tests.py
```

```bash
uv run python tools/run_hdl_tests.py --speed
```

To see a test fail, change `+` to `-` in `hdl/rtl/phase_accumulator.vhd` and run
the first command again.

## Words used here

- **RTL:** register-transfer level, the style of VHDL that describes registers
  and the logic between them.
- **Testbench:** code that feeds a design inputs and checks its outputs.
- **Golden model:** the reference whose output counts as correct.
- **Synchronous reset:** a reset that only acts on a clock edge.
- **Race:** a result that depends on which of two simultaneous things runs first.
- **Phase-continuous:** the frequency changes but the wave does not jump.
