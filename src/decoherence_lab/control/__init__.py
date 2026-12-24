"""Simulated qubit-control electronics: the signal chain an FPGA runs.

Two kinds of model live here:

* **Bit-exact models** (``nco``, ``pulse``): integer arithmetic that the VHDL
  in ``hdl/`` must reproduce sample for sample. They are the "golden models".
* **Float references** in the same modules: the ideal maths each bit-exact
  model approximates, used to bound the fixed-point error.

Everything is a simulation. Nothing here drives real hardware.
"""
