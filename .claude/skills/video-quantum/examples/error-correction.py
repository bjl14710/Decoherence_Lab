"""How a check finds an error without reading the qubit. Run through `nv.py voice`. Numbers: data/code.js, from tools/video_data.py."""
from nv import code, save, scene, template

SIM = "Decoherence Lab simulator, tools/video_data.py (simulated)"
S = [
  scene("hook", "riddle", "Qubits make mistakes. To fix a mistake, you have to find it. To find it, you have to look. But looking at a qubit destroys what it holds. "
        "So how can anyone correct an error in a quantum computer? The trick is to ask the right question.", "Illustration", fix="@To fix a mistake", look="@To find it", no="@But looking", q="@So how can", right="@The trick is"),
  scene("copies", "copies", "An ordinary computer makes copies. Store a bit three times. If one of them flips, the other two outvote it. A qubit will not let you do that. "
        "You cannot copy an unknown qubit. That is a theorem. And you cannot read all three and vote, because reading destroys them.", "No-cloning theorem", three="@Store a bit", flip="@If one of", vote="@the other two", nocopy="@You cannot copy", noread="@And you cannot"),
  scene("encode", "encode", "But you can spread one qubit over three. Here is our qubit: zero point six for zero, and zero point eight for one. Two controlled not gates, "
        "and it becomes zero point six for three zeros, and zero point eight for three ones. These are not three copies. It is one entangled state, shared by all three.", SIM, q="@Here is our", cx="@Two controlled", six="@zero point six for three", eight="@and zero point eight for three", not_="@These are not", one="@It is one"),
  scene("ask", "ask", "Now the right question. Do not ask: are you zero or one? Ask two neighbours: are you the same? In three zeros, they are the same. In three ones, they are also the same. "
        "The answer is the same either way. So it tells you nothing about zero point six and zero point eight. And because you learn nothing about them, they survive.", SIM, bad="@Do not ask", good="@Ask two", z="@In three zeros", o="@In three ones", no="@So it tells", live="@And because"),
  scene("check", "check", "The question needs one extra qubit, which starts at zero. Each neighbour flips it, if that neighbour is one. Two ones flip it twice, back to zero. "
        "So at the end, zero means the same, and one means different. Then you measure only the extra qubit. We use two of these checks. Left against middle, and middle against right.", SIM, extra="@The question needs", each="@Each neighbour", twice="@Two ones", end="@So at the end", meas="@Then you measure", two="@We use two", a="@Left against", b="@and middle against"),
  scene("error", "error", "Now let an error happen. The middle qubit flips. Check A, left against middle, says different. Check B, middle against right, also says different. Only the middle qubit is in both checks. So it must be the middle one. "
        "And look at the numbers: still zero point six and zero point eight. We found the error without touching them.", SIM, flip="@The middle qubit flips", a="@Check A", b="@Check B", both="@Only the middle", num="@And look", found="@We found"),
  scene("table", "table", "With two checks, there are four possible answers. Both say same: nothing happened. Only A says different: the left one flipped. Only B: the right one. Both: the middle one. "
        "Flip that qubit back, and the original state returns. In the simulator, zero point six and zero point eight come back exactly.", SIM, n="@Both say same", l="@Only A", r="@Only B", m="@Both: the middle", fix="@Flip that", sim="@In the simulator"),
  scene("small", "small", "But real errors are rarely a full flip. What if a qubit is only turned a little? Then the state is mostly fine, with a small part that is flipped. Here is what saves us. Reading the checks forces a choice. "
        "Nine times in ten, they say: all the same. And then the small error is gone, completely. One time in ten, they say: flipped. Then it is a full flip, and we know how to fix that. "
        "The measurement has turned a small, messy error into a clean yes or no.", SIM + ": a turn with a 10% chance of a flip", mix="@Then the state", force="@Reading the checks", nine="@Nine times", gone="@And then the small", ten="@One time", yes="@The measurement has"),
  scene("run", "term", "Here is that check, run in the project's simulator. We spread the qubit, and flip the middle one. Then we read the two checks. Both say one: different. The table says: flip qubit one, the middle. "
        "And in the state, zero point six and zero point eight are still there.", SIM, kicker="Run it", title="Find the flipped qubit", s=29,
        lines=[dict([("in", "qubit = encode(0.8).x(1)")], at="@We spread"), dict([("in", "((checks, (chance, state)),) = read_checks(add_checks(qubit).final_state()).items()")], at="@Then we read"),
               dict([("in", "checks")], out="(1, 1)", note="both say: different", at="@Both say one"), dict([("in", "FIXES[checks]")], out="1", note="the middle qubit", at="@The table says"),
               dict([("in", "state.real.round(2)")], out="[0.  0.  0.6 0.  0.  0.8 0.  0. ]", note="0.6 and 0.8 survive", at="@And in the state")]),
  code("code", "The whole code, in the project", "tools/video_data.py", 262, 272,
       [((267, 267), "@One line spreads", "Spread one qubit over three", "accent"), ((272, 272), "@One line asks", "Two checks, on two extra qubits", "ok"), ((262, 262), "@And a small table", "(check A, check B) → qubit to flip", "warn")],
       "In code, this is short. One line spreads the qubit over three. One line asks the two questions. And a small table says which qubit to flip. That table is a decoder, the simplest one there is."),
  scene("rate", "rate", "Does it pay off? The code fails only if two or more qubits flip. If each one flips one time in ten, the code fails in two point eight percent of cases, instead of ten. "
        "At one in a hundred, it fails three times in ten thousand. But at one half, it does not help at all. Good qubits get much better. Bad qubits do not.", SIM + ". Assumes perfect checks and independent flips", ten="@If each one", hun="@At one in", half="@But at one half", good="@Good qubits"),
  scene("limits", "blind", "There are two honest limits. This code does not see a sign flip. Both checks say same, while plus zero point eight has become minus zero point eight. Catching that needs a second kind of check. "
        "Larger codes, such as the surface code, have both kinds. And we assumed that the checks never lie. Real ones do. So they are repeated, over and over, and a decoder has to work out what really happened. That is the decoder from the FPGA video.", SIM,
        sign="@This code does", same="@Both checks say", minus="@while plus", both="@Larger codes", lie="@And we assumed", rep="@So they are", dec="@and a decoder"),
  template("recap", "title", "So, spread one qubit over three. Do not ask what it is. Ask only whether neighbours agree. The answers point to the error, and say nothing about the data. Reading them also turns small errors into full flips, or into none. "
           "And it helps only if the qubits are good enough to begin with.", "Decoherence Lab", kicker="Recap", title="Ask the right question", points=[
           dict(text="Spread one qubit over three: no copies", at="@spread one"), dict(text="Ask only: do neighbours agree?", at="@Ask only"), dict(text="The answers find the error, not the data", at="@The answers point"),
           dict(text="Reading turns small errors into yes or no", at="@Reading them also"), dict(text="Helps only if the qubits are good enough", at="@And it helps")]),
]
save("How to find an error without looking", "error-correction", S)
