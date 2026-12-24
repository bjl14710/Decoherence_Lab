"""Noise: density matrices, T1 and T2. Run through `nv.py voice`. Numbers: data/noise.js, from tools/video_data.py, and the app."""
from nv import code, save, scene, template

SIM = "Decoherence Lab, tools/video_data.py (simulated)"
S = [
  scene("hook", "eaten", "This is Grover's search on a perfect simulated computer. It finds the answer ninety five times in a hundred. Now the same search, with the recorded errors of a real IBM chip built in. "
        "Eighty two times. Something ate the rest. To see what it was, we need a new kind of table.", "app/main.py, 1000 simulated shots, seed 1: 94.9% ideal, 81.7% with the fake_torino noise model", a="@It finds the", b="@Eighty two", ate="@Something ate", tab="@we need a new"),
  scene("coins", "pair", "Take two qubits. The first is in an equal superposition. The second is a plain random coin: somebody set it to zero or one, and will not say which. Measure them, and both give fifty fifty. "
        "Now apply a Hadamard before you measure. The superposition always gives zero. The coin still gives fifty fifty. So they are different things. And our list of amplitudes can only describe the first.", SIM,
        a="@The first is in", b="@The second is", m1="@Measure them", m2="@and both give", h="@Now apply", r1="@The superposition always", r2="@The coin still", ph="@And our list",
        kicker="Two kinds of not knowing", title="A superposition is not a coin", end="A list of amplitudes describes only the first", coin=1,
        rows=[dict(name="superposition", after=1.0), dict(name="random coin", after=0.5)]),
  scene("rho", "rho", "The density matrix can describe both. It is a table of two by two. On the diagonal are the chances of zero and one. In the corners is something new. "
        "They say how firmly the two amplitudes keep a fixed phase between them. For the superposition, the corners are one half, as large as they can be here. For the coin, the corners are zero. Nothing connects zero and one.", SIM,
        tab="@It is a table", diag="@On the diagonal", cor="@In the corners", plus="@For the superposition", coin="@For the coin", no="@Nothing connects"),
  scene("avg", "average", "Where do the corners go? Take many runs. In half of them, the phase is plus. In the other half, something has flipped it to minus. Each table is perfect on its own. "
        "But you do not know which one you have, so you take the average. The diagonal stays at one half. The corners cancel. That is decoherence. Not a crash, but a phase that nobody can keep track of.", SIM,
        a="@In half of", b="@In the other", avg="@so you take", d="@The diagonal stays", c="@The corners cancel", name="@That is decoherence"),
  scene("t1", "decay", "There are two ways for a qubit to forget. The first is T one. A one holds energy, and the energy leaks away, like charge from a capacitor. In our virtual qubit, T one is twenty microseconds. "
        "After that time, thirty seven percent of the ones are left. In this model, the leak only goes one way, toward zero.", SIM, leak="@A one holds", t="@T one is twenty", left="@thirty seven percent"),
  scene("t2", "fan", "The second is T two. Here, the energy may stay, but the phase drifts. These are forty runs that start together. Each one wanders a little, at random. Soon they point everywhere. "
        "And the average of all the arrows gets shorter. That average is the corner of our table. After T two, here fifteen microseconds, thirty seven percent of it is left.", SIM + ". Average over 4000 runs, 40 drawn, seed 7",
        runs="@These are forty", go="@Each one wanders", every="@Soon they", avg="@And the average", cor="@That average is", t="@After T two"),
  scene("ball", "inside", "On the Bloch sphere, a perfect qubit lives on the surface. Noise pulls it inside. T two pulls it toward the vertical axis. T one pulls it up, toward zero. "
        "And the middle of the globe is the plain random coin.", SIM, surf="@a perfect qubit", go="@Noise pulls", t2="@T two pulls", t1="@T one pulls", mid="@And the middle"),
  code("code", "Both decays, in the project", "src/decoherence_lab/control/qubit.py", 174, 180,
       [((177, 178), "@Each one is", "Two exponentials", "accent"), ((180, 180), "@Then x and y", "x, y shrink with T2; z returns to +1 with T1", "ok")],
       "In the project's virtual qubit, both fit in a few lines. Each one is an exponential, like a discharging capacitor. Then x and y, the phase, shrink with T two. And z goes back to plus one, which is zero, with T one. "
       "The two are related: when the energy goes, the phase goes with it. So T two can never be longer than twice T one."),
  scene("race", "race", "So every program is a race. Take a saved snapshot of IBM's Torino chip. T two is typically about one hundred and forty microseconds. A gate on two qubits takes sixty eight nanoseconds. "
        "Our search is ten steps deep on paper. But the chip only knows simple gates, between neighbours. Rewritten for it, the search is one hundred and thirty four steps deep, with thirty seven gates on two qubits. "
        "Each of those fails about four times in a thousand. That alone leaves about eighty six percent of the runs untouched.", "fake_torino snapshot in qiskit-ibm-runtime, medians (docs/learning/04). 0.9958³⁷ = 0.856",
        t2="@T two is typically", gate="@A gate on two", ten="@Our search is ten", re="@Rewritten for it", f="@Each of those", left="@That alone"),
  scene("app", "shot", "In the app, you can try it yourself. The blue bar is the perfect run. The orange one has the chip's errors, and green is a simple model that you control with sliders. "
        "In the table: ninety five percent, eighty two, seventy five. All of this is still a simulation. It uses a snapshot of a chip, not the chip itself.", "Screenshots of app/main.py: 3 qubits, marked 101, 1000 simulated shots, seed 1", kicker="The project's app", title="Ideal against noisy", src="noise.png", src2="noise2.png", swap="@In the table", size=[1920, 960], zoom=[560, 335, 1250, 580], zoom2=[560, 120, 1090, 235],
        boxes=[dict(at="@The blue bar", x=1500, y=405, w=110, h=310, c="acc", until="@In the table"), dict(at="@with sliders", x=565, y=555, w=405, h=350, c="ok", until="@In the table"), dict(at="@In the table", x=1405, y=185, w=235, h=155, c="warn")],
        notes=[dict(at="@The blue bar", text="Blue: perfect", c="acc"), dict(at="@The orange one", text="Orange: chip's errors", c="warn"), dict(at="@and green", text="Green: your own model", c="ok"), dict(at="@All of this", text="SIMULATED", c="bad")]),
  template("recap", "title", "So, a density matrix keeps the chances on its diagonal, and the phase in its corners. Averaging over things you do not know wipes out the corners. T one is energy leaking away. T two is the phase drifting. "
           "Both pull the qubit inside the globe. And a program has to finish before they win. The way out is error correction. That is the next video.", "Decoherence Lab", kicker="Recap", title="Noise is a phase nobody can track", points=[
           dict(text="Density matrix: chances on the diagonal, phase in the corners", at="@a density matrix"), dict(text="Not knowing = averaging = corners fade", at="@Averaging over"), dict(text="T1: energy leaks. T2: phase drifts", at="@T one is energy"),
           dict(text="On the Bloch sphere: from the surface to the inside", at="@Both pull"), dict(text="Next: error correction", at="@The way out")]),
]
save("Noise: density matrices, T1 and T2", "noise-t1-t2", S)
