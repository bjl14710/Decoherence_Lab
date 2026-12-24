# Learning progress

Kept by `/teach`, `/drill-me` and the other learning commands. Newest first.

## Background

Embedded / FPGA (VHDL) and verification engineer with RF/SDR (GNU Radio)
experience, new to quantum computing. Map new ideas onto registers, adders,
block RAM, I/Q and mixers where possible.

## Sessions

### 2026-12-22 — Lesson 0001: the NCO

- Lesson: [lessons/0001-the-nco.html](lessons/0001-the-nco.html)
- Covered: phase accumulator and the free wrap, tuning word formula
  (100 MHz → FTW 429,496,730 → 100,000,000.093 Hz), top-12-bit table
  addressing and phase truncation (error 0.5 codes with FTW 2^20, 5.2 with
  2^20 + 1, bound 50.8), cos = table at address + 1024, I/Q and negative
  frequency (900 MHz at 1 GS/s = −100 MHz), phase offset vs tuning word.
- How it went: lesson delivered; the in-chat check questions are not yet
  answered, so no terms have gone into the glossary yet.
- Watch for: tuning word vs phase offset; table address vs time.
- Next: after C1b, the rotating frame and Rabi oscillation (how a pulse at
  the qubit's frequency turns into a rotation angle), then dispersive
  readout and I/Q blobs.
