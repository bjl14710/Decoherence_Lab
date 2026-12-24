"""How FPGAs are used in quantum computers. Run through `nv.py voice`. Numbers: data/fpga.js, recorded from the control models."""
from nv import code, save, scene, template

SIM = "Decoherence Lab control models, src/decoherence_lab/control (simulated)"
S = [
  scene("hook", "rack", "This is a superconducting quantum computer. The qubits sit at the bottom of a fridge, close to absolute zero. But a qubit does nothing on its own. "
        "Something outside must send it the right signal, at the right moment, and then listen for the answer. In many systems, that something is an FPGA.",
        "Illustration. FPGA-based systems: Quantum Machines, Qblox, Zurich Instruments, QICK, QubiC (docs/industry-toolchain.md)",
        fridge="@The qubits sit", send="@must send it", listen="@and then listen", fpga="@that something is"),
  scene("fabric", "fabric", "So what is an FPGA? A normal processor works through a list of instructions, one after another. An FPGA is a chip full of small logic blocks and wires, "
        "and you decide how they connect. You do not write a program for it. You describe a circuit. Then every part of that circuit works at the same time, on every tick of a clock.",
        "Illustration, simplified: real processors also do some work in parallel", cpu="@A normal processor", fpga="@An FPGA is a chip", wire="@and you decide", all="@Then every part"),
  scene("timing", "timing", "Why does that matter here? Because qubits forget. On Google's Willow chip, a qubit loses its energy in about sixty eight microseconds, on average. "
        "So every operation has to be quick, and on time. A processor that also runs an operating system gets interrupted, so its pulses can come early or late. "
        "An FPGA counts clock ticks. Its pulse starts on the same tick, every time.",
        "Mean operating T1 of 68 µs: Google, arXiv 2408.13687. Timelines are an illustration", forget="@Because qubits forget", cpu="@A processor that", fpga="@An FPGA counts"),
  template("loop", "flow", "Here is the whole loop. A sequencer decides what to play. An oscillator makes a wave. A pulse generator gives it a shape. "
           "A converter turns the numbers into a voltage, and the pulse goes down to the qubit. The echo comes back and is turned into numbers again. "
           "Then it is boiled down to a zero or a one. All the number work in this loop can live inside the FPGA.",
           "Structure as in QICK, arXiv 2110.00557, simplified", kicker="The loop", title="From a decision to an answer",
           nodes=[dict(id="s", label="Sequencer", sub="FPGA"), dict(id="o", label="Oscillator", sub="FPGA"), dict(id="p", label="Pulse shape", sub="FPGA"), dict(id="d", label="To voltage", sub="DAC"),
                  dict(id="q", label="Qubit", sub="in the fridge"), dict(id="a", label="To numbers", sub="ADC"), dict(id="r", label="0 or 1", sub="FPGA")],
           steps=[dict(node="s", at="@A sequencer", note="What to play, and when"), dict(node="o", at="@An oscillator", note="A steady wave, made of numbers"), dict(node="p", at="@A pulse generator", note="Fade in, fade out, set the size"),
                  dict(node="d", at="@A converter", note="Numbers become a voltage"), dict(node="q", at="@the pulse goes", note="The pulse turns the qubit", tone="warn"),
                  dict(node="a", at="@The echo", note="The faint returning signal becomes numbers"), dict(node="r", at="@Then it is boiled", note="One bit, ready for the next decision", tone="ok")]),
  scene("osc", "osc", "Start with the oscillator. It is a counter that wraps around, like the hand of a clock. On every tick, the hand moves by a fixed step, called the tuning word. "
        "Its position is looked up in a table of sine values, and out comes a wave. Here, the hand needs ten ticks for one turn. With a billion ticks per second, that is one hundred megahertz. "
        "Want a higher frequency? Take a bigger step.", SIM, go="@On every tick", table="@Its position", ten="@Here, the hand", mhz="@that is one hundred", big="@Take a bigger"),
  code("vhdl", "The counter, in VHDL", "hdl/rtl/phase_accumulator.vhd", 34, 51,
       [((40, 40), "@On each rising", "Do this once per clock tick", "accent"), ((41, 42), "@On reset", "Start from zero", "warn"), ((44, 44), "@Otherwise", "Add the step. Overflow is the wrap", "ok")],
       "This is that counter in VHDL, a language that describes circuits. On each rising edge of the clock, it does one thing. On reset, the phase goes to zero. "
       "Otherwise, it adds the tuning word. The wrap around comes for free, because the register simply overflows. In simulation, this circuit matches a Python model on every clock tick. It has not run on a real FPGA yet."),
  scene("pulse", "pulse", "Next, the pulse. The wave is multiplied by a smooth hill, so it fades in and out. When it reaches the qubit, the qubit turns. "
        "This pulse is just big enough to turn it from zero to one. In our simulation, it then reads as one with a chance of ninety nine point nine percent. "
        "A pulse of half the size turns it only half way. And if the frequency is ten megahertz off, the full pulse gets only to seventy five percent. Size and frequency both have to be right.",
        SIM + ". 40 samples at 1 GS/s", shape="@The wave is", turn="@the qubit turns", p="@In our simulation", half="@A pulse of half", off="@And if the frequency"),
  scene("read", "read", "Then comes the listening. The returning signal is buried in noise. In the raw samples, you cannot see the answer. "
        "So the FPGA multiplies every sample by its own copy of the wave, and adds up the results. The noise mostly cancels, while the signal builds up. "
        "After four hundred samples, the total has drifted to one side or the other.", SIM + ". 8 shots of each state, seed 7", raw="@The returning", mult="@So the FPGA", add="@adds up", side="@After four"),
  scene("blobs", "blobs", "Repeat that two thousand times for each state, and you get two clouds of points. Draw a line between them. Left of the line means zero, right of it means one. "
        "In this simulation, that one comparison is right about ninety nine and a half percent of the time.", SIM + ". 500 of 2000 shots per state drawn, seed 7",
        dots="@Repeat that", line="@Draw a line", left="@Left of the", right="@right of it", fid="@that one comparison"),
  scene("react", "react", "Now the FPGA can do something harder. It can react. Measure a qubit, decide, and play the next pulse, while the experiment is still running. "
        "QICK is an open source controller that began at Fermilab. It uses an FPGA with the radio converters on the same chip. "
        "Its authors measured a total delay of about two hundred nanoseconds for that whole trip through the electronics.",
        "QICK paper, arXiv 2110.00557: total latency 184 to 211 ns depending on converter settings", go="@Measure a qubit", chip="@It uses an FPGA", ns="@about two hundred"),
  scene("queue", "queue", "Error correction makes it harder still. The machine checks its qubits for errors, over and over. On Willow, a new round of checks arrives every one point one microseconds. "
        "A decoder has to work out what went wrong. If it is too slow, the rounds pile up, and it never catches up. "
        "Riverlane and Rigetti put a decoder inside an FPGA, and it needed less than one microsecond per round. An FPGA is not the only way, though. Google's decoder for Willow was software on a workstation.",
        "Willow: arXiv 2408.13687. Riverlane and Rigetti, 8-qubit experiment: arXiv 2410.05202. Queue is an illustration", rounds="@a new round", slow="@If it is too slow", fast="@Riverlane and Rigetti", soft="@An FPGA is not"),
  scene("limits", "limits", "Let us be clear about what an FPGA does not do. It does no quantum computing. The qubits do that. The FPGA is the conductor, not the orchestra. "
        "And it may not be the final answer. A custom chip can be smaller and use less power. Riverlane's design for one needed only eight thousandths of a watt. "
        "But you cannot rewire a custom chip. While the field keeps changing, that flexibility is worth a lot.", "8 mW decoder design: Riverlane, arXiv 2309.05558. The last sentence is this video's own view",
        cond="@The FPGA is the", asic="@A custom chip", mw="@only eight", but="@But you cannot"),
  template("recap", "title", "So, an FPGA makes the pulses, reads the answers, and can react in time. It does this well because it is a circuit with a fixed clock, not a list of instructions. "
           "In this project, everything is simulated. The counter exists in VHDL. The pulse generator and the readout are still Python models, and turning them into circuits comes next.",
           "Decoherence Lab, docs/ROADMAP.md", kicker="Recap", title="The FPGA is the conductor", points=[
           dict(text="Makes the pulses: right size, frequency and moment", at="@makes the pulses"), dict(text="Reads the answer: multiply, add up, compare", at="@reads the answers"),
           dict(text="Reacts while the experiment is running", at="@can react"), dict(text="Why: a circuit with a fixed clock", at="@It does this well"),
           dict(text="This project: simulated only, first VHDL block done", at="@In this project")]),
]
save("How FPGAs are used in quantum computers", "fpga-control", S)
