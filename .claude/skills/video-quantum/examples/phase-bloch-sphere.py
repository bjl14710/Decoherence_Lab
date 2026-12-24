"""Phase and the Bloch sphere. Run through `nv.py voice`. Numbers: data/phase.js, from tools/video_data.py."""
from nv import code, save, scene, template

SIM = "Decoherence Lab simulator, tools/video_data.py (simulated)"
UP, DOWN, PLUS, MINUS, PLUS_I = [0, 0, 1], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 1, 0]
S = [
  scene("hook", "pair", "Here are two qubits. Measure the first, and you get zero or one, fifty fifty. Measure the second: also fifty fifty. They look the same. "
        "Now put both through the same gate first, a Hadamard. The first is now always zero. The second is always one. So they were different all along. "
        "The difference is called phase.", SIM, m1="@Measure the first", m2="@Measure the second", h="@Now put both", r1="@The first is now", r2="@The second is always", ph="@The difference is",
        kicker="Two qubits", title="The same chances, but not the same", end="The difference is called phase",
        rows=[dict(name="qubit one", after=1.0), dict(name="qubit two", after=0.0)]),
  scene("dial", "dial", "In the first video, an amplitude was a number that could be plus or minus. Really, it is an arrow. It has a length, and it has a direction. "
        "The length squared is the chance, as before. The direction is the phase. Plus is an arrow at zero degrees. Minus is the same arrow, turned half way round. "
        "And everything in between is allowed too.", "Worked example, length 0.8", arrow="@Really, it is", len="@The length squared", dir="@The direction is", plus="@Plus is an", minus="@Minus is the", all="@And everything"),
  scene("i", "times_i", "Engineers write these arrows as complex numbers. The strange letter i is just an arrow at ninety degrees. Multiplying by i means: turn a quarter. "
        "Do it twice, and you have turned half way round. That is minus one. So i times i is minus one. There is nothing imaginary about it. It is a turn. "
        "If you have worked with I and Q signals in radio, this is the same picture.", "Definition of i", i="@The strange letter", mul="@Multiplying by", twice="@Do it twice", eq="@So i times", iq="@If you have worked"),
  scene("rel", "relative", "A qubit has two arrows, one for zero and one for one. Turn both by the same angle, and no measurement can tell. That is a global phase, and you can ignore it. "
        "Turn only one of them, and the angle between them changes. That is the relative phase, and that one is real.", "Worked example, both lengths 0.71",
        both="@Turn both", ign="@That is a global", one="@Turn only one", real="@That is the relative"),
  scene("globe", "sphere", "So what is left to describe a qubit? Two things. How the chance is split between zero and one, and the relative phase. That is two angles, like latitude and longitude on a globe. "
        "This is the Bloch sphere. The north pole is zero. The south pole is one. On the equator, the chance is fifty fifty. And how far you go around it is the phase.",
        "Illustration", kicker="The Bloch sphere", title="Two angles, one globe", start=UP, equator="@On the equator",
        steps=[dict(at="@The south pole", axis=[1, 0, 0], deg=180, s=1.2), dict(at="@On the equator", axis=[0, 1, 0], deg=-90, s=1.0), dict(at="@And how far", axis=[0, 0, 1], deg=360, s=3.2)],
        notes=[dict(at="@How the chance", text="Up or down: the chance", c="acc"), dict(at="@and the relative", text="Around: the phase", c="vio"), dict(at="@The north pole", text="North pole = 0"), dict(at="@The south pole", text="South pole = 1"), dict(at="@On the equator", text="Equator = 50 / 50")]),
  scene("places", "sphere", "The plus state sits here, at zero degrees. The minus state is on the opposite side, at one hundred and eighty. Those were the two qubits from the start. "
        "And at ninety degrees is the state with an i in it. All three are fifty fifty, and all three are different.", SIM, kicker="The Bloch sphere", title="Three states with the same chances", start=PLUS, equator=0,
        steps=[dict(at="@The minus state", axis=[0, 0, 1], deg=180, s=1.6), dict(at="@And at ninety", axis=[0, 0, 1], deg=-90, s=1.4)],
        marks=[dict(at="@The plus state", p=PLUS, label="+  0°"), dict(at="@at one hundred and eighty", p=MINUS, label="−  180°"), dict(at="@is the state with", p=PLUS_I, label="i  90°")],
        notes=[dict(at="@The plus state", text="+  is 0.71, 0.71", c="acc"), dict(at="@The minus state", text="−  is 0.71, −0.71", c="bad"), dict(at="@is the state with", text="i  is 0.71, 0.71 i", c="vio"), dict(at="@All three are", text="All 50 / 50", c="ok")]),
  scene("turns", "sphere", "Now gates become easy. Every gate on one qubit is a turn of the globe. X is a half turn around this sideways axis, so zero becomes one. "
        "Hadamard is a half turn around a tilted axis. It takes zero to the equator. S is a quarter turn around the vertical axis. It changes only the phase. T is half of that: forty five degrees.",
        SIM, kicker="Gates", title="A gate is a turn", start=UP,
        steps=[dict(at="@X is a half", axis=[1, 0, 0], deg=180, s=2.2, show=1), dict(at="@Hadamard is", reset=UP, axis=[1, 0, 1], deg=180, s=2.2, show=1), dict(at="@S is a quarter", axis=[0, 0, 1], deg=90, s=1.6, show=1), dict(at="@T is half", reset=PLUS, axis=[0, 0, 1], deg=45, s=1.2, show=1)],
        notes=[dict(at="@X is a half", text="X: half turn, x axis", c="acc"), dict(at="@Hadamard is", text="H: half turn, tilted axis", c="vio"), dict(at="@S is a quarter", text="S: 90° around", c="ok"), dict(at="@T is half", text="T: 45° around", c="warn")]),
  scene("fringe", "fringe", "How do you see a phase, if it does not change the chances? You sandwich it. One Hadamard, then the phase, then another Hadamard. "
        "With no phase, the answer is always zero. At ninety degrees, it is fifty fifty. At one hundred and eighty degrees, it is always one. "
        "The second Hadamard turned the phase into a chance. Many quantum algorithms end with a step like this.", SIM, circ="@One Hadamard", p0="@With no phase", p90="@At ninety", p180="@At one hundred", end="@The second Hadamard"),
  scene("run", "term", "Let us check that with the project's own simulator. We make the plus state and the minus state. The chances are the same: one half and one half. "
        "Now we add the second Hadamard to each. The first is always zero. The second is always one.", SIM, kicker="Run it", title="The same check, in Python",
        lines=[dict([("in", "plus = Circuit(1).h(0)")], at="@We make"), dict([("in", "minus = Circuit(1).h(0).z(0)")], at="@and the minus"),
               dict([("in", "probabilities(plus.final_state()).round(2)")], out="[0.5 0.5]", at="@The chances are"), dict([("in", "probabilities(minus.final_state()).round(2)")], out="[0.5 0.5]", note="the same", at="@one half and"),
               dict([("in", "probabilities(plus.h(0).final_state()).round(2)")], out="[1. 0.]", note="always 0", at="@Now we add"), dict([("in", "probabilities(minus.h(0).final_state()).round(2)")], out="[0. 1.]", note="always 1", at="@The second is")]),
  code("code", "A phase turn, in the project", "src/decoherence_lab/gates.py", 72, 76,
       [((75, 75), "@One arrow turns", "Half back, half forward", "accent")],
       "In the project, a turn around the vertical axis is one small matrix. One arrow turns back by half the angle, and the other turns forward by half. "
       "What counts is the angle between them, and that is the full angle."),
  scene("pulse", "axis", "On real hardware, this is not abstract at all. A gate is a radio pulse, and the wave in that pulse has a phase of its own. Here are two pulses in our virtual qubit. "
        "They have the same size and the same frequency. The second wave simply starts a quarter turn further along. The first tips the qubit this way. The second tips it that way. "
        "So the phase of the wave chooses the axis of the turn. And a turn around the vertical axis needs no pulse at all. You just shift the phase of every pulse that follows.",
        "Decoherence Lab control models, tools/video_data.py (simulated)", two="@Here are two", later="@The second wave", a="@The first tips", b="@The second tips", rule="@So the phase", virt="@And a turn around"),
  scene("myth", "limits3", "Two warnings. The globe is a map, not a photograph. The qubit is not a little ball, and nothing inside the chip is pointing up. "
        "And the globe holds one qubit only. Two entangled qubits do not fit on two globes. They need their own list of four arrows.", "Illustration", map="@The globe is", one="@And the globe holds", ent="@Two entangled", four="@They need"),
  template("recap", "title", "So, an amplitude is an arrow, and its direction is the phase. Only the angle between the two arrows is real. The Bloch sphere shows the chance as height, and the phase as the way around. "
           "Every gate is a turn. And a second Hadamard makes the phase visible. And that is what the pulses in the FPGA video are steering.", "Decoherence Lab", kicker="Recap", title="Phase is a direction", points=[
           dict(text="An amplitude is an arrow; its direction is the phase", at="@an amplitude is"), dict(text="Only the angle between the arrows is real", at="@Only the angle"),
           dict(text="Bloch sphere: height = chance, around = phase", at="@The Bloch sphere shows"), dict(text="A one-qubit gate is a turn", at="@Every gate is"), dict(text="A second Hadamard makes phase visible", at="@And a second")]),
]
save("Phase and the Bloch sphere", "phase-bloch-sphere", S)
