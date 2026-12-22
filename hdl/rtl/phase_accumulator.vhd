-- Phase accumulator: the counter at the heart of the NCO.
--
-- Every rising clock edge adds the frequency tuning word (ftw) to the phase
-- register. The carry out of the top bit is dropped, which subtracts exactly
-- one full turn (2**PHASE_BITS), so the phase wraps by itself.
--
-- Golden model: decoherence_lab.control.nco.phases (Python). The cocotb
-- testbench hdl/tests/test_phase_accumulator.py compares the two on every
-- clock cycle.
--
-- Timing: phase is 0 while in reset. Cycle k = 0 is the last cycle spent in
-- reset; the k-th rising edge after it with rst = '0' gives k * ftw. ftw is
-- sampled on the edge, so a change takes effect on the next edge and
-- continues from the current phase (phase-continuous retuning).
--
-- Implements: CTL-NCO-002, CTL-HDL-001, CTL-HDL-002, CTL-HDL-003, CTL-HDL-004

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity phase_accumulator is
  generic (
    PHASE_BITS : positive := 32
  );
  port (
    clk   : in  std_logic;
    rst   : in  std_logic;  -- synchronous, active high
    ftw   : in  std_logic_vector(PHASE_BITS - 1 downto 0);
    phase : out std_logic_vector(PHASE_BITS - 1 downto 0)
  );
end entity phase_accumulator;

architecture rtl of phase_accumulator is
  signal phase_reg : unsigned(PHASE_BITS - 1 downto 0);
begin

  accumulate : process (clk) is
  begin
    if rising_edge(clk) then
      if rst = '1' then
        phase_reg <= (others => '0');
      else
        phase_reg <= phase_reg + unsigned(ftw);
      end if;
    end if;
  end process accumulate;

  phase <= std_logic_vector(phase_reg);

end architecture rtl;
