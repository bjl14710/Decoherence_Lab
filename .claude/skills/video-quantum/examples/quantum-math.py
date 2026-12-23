"""The math inside a quantum computer. Run through `nv.py voice`. Numbers: data/math.js, recorded from the simulator."""
from nv import code, save, scene, template

SIM = "Decoherence Lab simulator, src/decoherence_lab (simulated)"
E = 0.35355
A1 = 2 * 0.265165 - E          # reflect about the average: ordinary answers after round 1
B1 = 2 * 0.265165 + E          # marked answer after round 1
eq, orc, dif = [E] * 8, [E] * 5 + [-E] + [E] * 2, [A1] * 5 + [B1] + [A1] * 2
orc2 = [A1] * 5 + [-B1] + [A1] * 2
r2 = [-0.08839] * 5 + [0.97227] + [-0.08839] * 2
r3 = [-0.30936] * 5 + [0.57452] + [-0.30936] * 2

S = [
  scene("hook", "hook", "A quantum computer looks like magic. Underneath, it is arithmetic you already know: multiply, add, and square. "
        "Here are four pieces of that arithmetic, worked out with real numbers. Then we use them all in one small program.",
        "Illustration", c1="@multiply, add", c2="@Here are four", c3="@worked out", c4="@Then we use"),
  scene("amp", "amp", "A normal bit is zero or one. A qubit is described by two numbers, called amplitudes. One belongs to zero, the other to one. "
        "Square an amplitude, and you get the chance of seeing that answer. Take zero point six and zero point eight. "
        "Their squares are thirty six percent and sixty four percent. The two chances always add up to one hundred percent. "
        "So you can picture a qubit as an arrow of length one.",
        "Worked example. Real amplitudes only: see the end of the video", two="@A qubit is described", sq="@Square an", ex="@Take zero",
        res="@Their squares", sum="@The two chances", arrow="@So you can"),
  scene("sign", "sign", "An amplitude can do something a probability cannot. It can be negative. Plus zero point eight and minus zero point eight "
        "both square to sixty four percent. So if you measure right now, you cannot tell them apart. The minus sign is invisible. "
        "Remember it, because it is about to do all the work.", "Worked example", neg="@It can be negative", both="@both square", inv="@The minus sign is", rem="@Remember it"),
  scene("gate", "gate", "To change a qubit, you apply a gate. A gate is a small table of numbers, called a matrix. This one is the Hadamard gate. "
        "Start with a qubit that is certainly zero. Its amplitudes are one and zero. Now the top row: zero point seven one times one, plus zero point seven one times zero. "
        "That gives zero point seven one. The bottom row gives the same. Square them, and each answer has a chance of fifty percent. It is a perfect coin flip.",
        SIM, vec=["1", "0"], mat="@A gate is a small", vin="@Its amplitudes", r1="@Now the top row", r2="@The bottom row", sq="@Square them", res=[0.7071, 0.7071],
        t1=["0.71 × 1", "+", "0.71 × 0", "0.71"], t2=["0.71 × 1", "−", "0.71 × 0", "0.71"], head=["Piece 2: multiply", "A gate is a table of numbers"], note="A perfect coin flip"),
  scene("inter", "gate", "Now apply the same gate again. Flip a coin twice, and it is still random. But watch these numbers. "
        "The top row adds one half and one half. That is one. The bottom row adds one half and minus one half. That is zero. "
        "The qubit is back at zero, with certainty. The two paths to one cancelled each other. The two paths to zero added up. "
        "This is interference, and it is what makes a quantum computer more than a machine for random numbers.",
        SIM, vec=["0.71", "0.71"], mat=0.2, vin=0.4, r1="@The top row adds", r2="@The bottom row adds", sq="@The qubit is back", res=[1, 0],
        t1=["0.5", "+", "0.5", "1"], t2=["0.5", "−", "0.5", "0"], cancel=1, head=["Piece 3: add and cancel", "The same gate, a second time"], note="Interference: 1 cancels, 0 adds up"),
  code("code", "The gate in the project's code", "src/decoherence_lab/gates.py", 22, 36,
       [((34, 34), "@These four", "The Hadamard gate: four equal numbers, one minus sign", "accent"), ((28, 28), "@The number", "0.7071, one over the square root of two", "ok")],
       "In the project, that gate is a single line. These four numbers are the Hadamard gate, with its one minus sign. "
       "The number itself is one over the square root of two, because its square is one half. The project's tests check these gates against Qiskit, IBM's own toolkit."),
  scene("two", "two", "Two qubits need four amplitudes, one for each possible answer. Put a Hadamard on the right qubit. Now zero zero and zero one share the chance. "
        "Next comes a gate called controlled not. It flips the left qubit, but only when the right one is one. In our list, that just moves one number. "
        "Now only zero zero and one one are left.", SIM, four="@one for each", h="@Put a Hadamard", cx="@In our list", end="@Now only"),
  scene("ent", "ent", "Measure one qubit, and you know the other. Is that special? Here is a test you can do by hand. If the two qubits were independent, "
        "the first number times the last would equal the product of the middle two. Here, one side is one half. The other side is zero. They do not match. "
        "So you cannot describe these qubits one at a time. That is entanglement.", SIM + ". Test: a product state (a, b) with (c, d) always gives ac × bd = ad × bc",
        test="@Here is a test", l="@the first number", m="@would equal", lv="@one side is", mv="@The other side", no="@They do not", so="@That is entanglement"),
  scene("g1", "grover", "Now use all of it. Grover's search finds one marked answer among eight. Three qubits give eight amplitudes, and they start out equal, at zero point three five. "
        "So each answer has a chance of twelve and a half percent. Step one flips the sign of the marked answer. The chances have not changed at all. "
        "This is the invisible minus sign from before.", SIM, kicker="All together: Grover's search", title="Find 101 among eight answers",
        stages=[dict(at=0, v=eq, label="All answers equal"), dict(at="@Step one flips", v=orc, label="Step 1: flip the marked sign")]),
  scene("g2", "grover", "Step two makes it visible. Take the average of all eight numbers. The minus sign has pulled it down a little. "
        "Now mirror every number around that average. The ordinary ones drop to zero point one eight. The marked one was far below, so it lands far above, at zero point eight eight. "
        "One round took it from twelve and a half percent to seventy eight percent.", SIM, kicker="Grover's search", title="Mirror around the average", avg="@Take the average", avgv=0.265165,
        stages=[dict(at=0, v=orc, label="Marked sign flipped"), dict(at="@The ordinary ones", v=dif, label="Step 2: mirror around the average")]),
  scene("g3", "grover", "A second round brings it to ninety four and a half percent. So why not keep going? Because a third round drops it to thirty three percent. "
        "Each round turns the state by a fixed angle, and now we have turned past the target. The math also tells you when to stop.",
        SIM + " and formula sin²((2k+1)θ), θ = arcsin(1/√8)", kicker="Grover's search", title="More rounds are not always better",
        stages=[dict(at=0, v=dif, label="After round 1"), dict(at="@A second round", v=r2, label="After round 2"), dict(at="@a third round", v=r3, label="After round 3: too far")]),
  scene("app", "app", "Here is the same calculation in the project's app. This is the sign flip, with the chances still equal. After two rounds, one bar stands out. "
        "Then it measures one thousand times. The marked answer comes up nine hundred and forty times. All of this is simulated, on an ordinary computer.",
        "Screenshots of app/main.py, seed 1, 1000 simulated shots", flip="@This is the sign", two="@After two rounds", meas="@Then it measures", sim="@All of this is"),
  scene("wall", "wall", "So if an ordinary computer can do this, why build a quantum one? Because every extra qubit doubles the list. "
        "Ten qubits need about a thousand numbers. Thirty qubits need a billion, or seventeen gigabytes. Fifty qubits need eighteen million gigabytes. "
        "A quantum computer never writes that list down. Its qubits carry it.", "Calculated: 2ⁿ amplitudes × 16 bytes each", a="@Ten qubits", b="@Thirty qubits", c="@Fifty qubits", q="@A quantum computer never"),
  scene("myth", "myth", "One warning. People often say a quantum computer tries every answer at once, and picks the best one. It does not. "
        "When you measure, you get a single answer, drawn at random. With equal chances, that is just a guess. The skill is in placing the minus signs, "
        "so that wrong answers cancel before you look.", "Illustration, with the chances from the simulated search", no="@It does not", draw="@drawn at random", guess="@that is just", skill="@The skill is"),
  template("recap", "title", "So, four pieces. Square an amplitude to get a chance. Multiply by a matrix to apply a gate. Let minus signs cancel the wrong paths. "
           "And remember that entangled qubits cannot be described one at a time. I kept to plain positive and negative numbers. Real amplitudes can also have a direction, called a phase. That is a good next video.",
           "Decoherence Lab", kicker="Recap", title="Four pieces of quantum math", points=[
           dict(text="Square an amplitude: a chance", at="@Square an amplitude"), dict(text="Multiply by a matrix: a gate", at="@Multiply by"),
           dict(text="Add and cancel: interference", at="@Let minus signs"), dict(text="Compare the products: entanglement", at="@And remember"),
           dict(text="Left out here: complex numbers and phase", at="@Real amplitudes")]),
]
save("The math inside a quantum computer", "quantum-math", S)
