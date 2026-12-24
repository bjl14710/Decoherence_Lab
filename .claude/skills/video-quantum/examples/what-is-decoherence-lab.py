"""What Decoherence Lab is. The hardware part shows the newest saved run in results/, or says that there is none."""
import json
from pathlib import Path

from nv import code, save, scene, template

REPO = next(p for p in Path(__file__).resolve().parents if (p / "results").is_dir())
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
MONTHS = "January February March April May June July August September October November December".split()


def say(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f" {ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{ONES[n // 100]} hundred" + (f" and {say(n % 100)}" if n % 100 else "")
    return f"{say(n // 1000)} thousand" + (f" {say(n % 1000)}" if n % 1000 else "")


def real_run():
    """The newest finished run of the video's circuit on a real device, or None."""
    runs = [json.loads(p.read_text()) for p in sorted((REPO / "results").glob("*.json"))]
    want = {"name": "grover", "num_qubits": 3, "marked": "101"}
    runs = [r for r in runs if r["source"] == "real hardware" and r["status"] == "done" and all(r["circuit"].get(k) == v for k, v in want.items())]
    return max(runs, key=lambda r: r["date"]) if runs else None


APP = "Screenshots of app/main.py: 3 qubits, marked 101, 1000 simulated shots, seed 1"
RUN = real_run()
if RUN:
    share = RUN["counts"].get("101", 0) / RUN["shots"]
    day = f"{MONTHS[int(RUN['date'][5:7]) - 1]} {int(RUN['date'][8:10])}"
    chip = RUN["backend"].removeprefix("ibm_").capitalize()
    verdict = ("That is close to the prediction, so the noise model describes this chip well." if abs(share - .804) < .04 else
               "That is less than predicted. The noise model leaves things out, such as neighbouring qubits disturbing each other." if share < .804 else
               "That is better than predicted. The prediction uses an older snapshot of another chip.")
    HARDWARE = [
        scene("score", "score", f"Here is the scoreboard. The calculation says ninety four and a half percent. The noise model found it eighty two times in a hundred. And the real chip? It is called {chip}. "
              f"On {day}, it found the answer in {say(round(share * 100))} percent of {say(RUN['shots'])} runs. {verdict}",
              f"results/: {RUN['backend']}, {RUN['date'][:10]} UTC, {RUN['shots']} shots, job {RUN['job_id']} (REAL HARDWARE); others simulated", a="@The calculation says", b="@The noise model found", c="@it found the answer", no="@That is", note=f"Real hardware: {RUN['backend']}, {RUN['date'][:10]}, {RUN['shots']} shots", real=dict(backend=RUN["backend"], p=share)),
        scene("proof", "tour", "The app shows that run next to the exact answer, with the chip, the date and the job number.", f"Screenshot of app/main.py, section 6: {RUN['backend']}, {RUN['date'][:10]}, {RUN['shots']} shots (REAL HARDWARE)",
              kicker="In the app", title="The evidence is saved", real=True, shots=[dict(src="hardware.png", at=0, h="Section 6", text="Only real runs appear here.", c="ok")]),
    ]
    ASK, CLOSE, LAST = "And then it asks a real chip.", "And it asked a real chip.", "Ran it on a real chip, and kept the evidence"
else:
    HARDWARE = [
        scene("score", "score", "Here is the scoreboard. The calculation says ninety four and a half percent. The noise model found it eighty two times in a hundred. And the real chip? "
              "That run has not happened yet. So this bar stays empty. The project never fills a gap with a guess.",
              "Calculated and simulated values. No real-hardware run is saved in results/ yet", a="@The calculation says", b="@The noise model found", c="@And the real chip", no="@The project never", note="No run saved yet: nothing is shown in its place"),
        scene("proof", "tour", "The app follows the same rule. Its last section is for real hardware only. Until a run is saved, it shows an empty message and the command to start one.", "Screenshot of app/main.py, section 6",
              kicker="In the app", title="No stand-ins", plain=True, shots=[dict(src="hardware.png", at=0, h="Section 6", text="Real runs only. No simulated stand-in.", c="ok", crop=[320, 0, 1600, 800])]),
    ]
    ASK, CLOSE, LAST = "And then it is built to ask a real chip.", "The next step is the run on a real chip.", "Next: the run on a real chip"

S = [
    scene("hook", "ladder", "A quantum computer gives you an answer. How do you know that it is right? Decoherence Lab is a project about that question. "
          f"First, it calculates the perfect answer. Then it predicts what noise will do to it. {ASK} Here is a short tour.",
          "Illustration", kicker="Decoherence Lab", title="Can you trust the answer?", ask="@How do you know", a="@First, it calculates", b="@Then it predicts", c="@" + ASK[:14]),
    scene("name", "name", "Start with the name. A qubit is the quantum version of a bit, and it is fragile. Heat, electrical noise and stray fields slowly disturb it. "
          "That loss is called decoherence. It is a main reason that quantum computers make mistakes. So the lab always looks at two things: the perfect answer, and what is left of it.",
          "Illustration", leak="@Heat, electrical", dec="@That loss", both="@So the lab always"),
    scene("app", "tour", "This is the lab's app. You choose a circuit, which is the program for a quantum computer. This one is Grover's search. It looks for one marked answer among eight. "
          "Then you step through it. Every bar is a number you could work out by hand. After two rounds, the marked answer has a chance of ninety four and a half percent. "
          "Measure it one thousand times, and it comes up nine hundred and forty times.", APP, kicker="The app", title="Watch the maths happen",
          shots=[dict(src="top.png", at=0, h="Choose", text="A circuit, its size, and the marked answer."), dict(src="step5.png", at="@Then you step", h="Step through", text="Amplitudes on the left, chances on the right."), dict(src="measure.png", at="@Measure it", h="Measure", text="940 of 1000. The exact chance is 94.5%.", c="ok")]),
    code("code", "The simulator, written by hand", "src/decoherence_lab/statevector.py", 67, 78,
         [((68, 68), "@It takes the list", "The state: one axis for each qubit", "accent"), ((75, 75), "@and multiplies", "Multiply by the gate, only where it acts", "ok")],
         "No quantum library does this work. The simulator is written by hand, to understand every step. This is its heart. It takes the list of amplitudes, and multiplies it by the gate. Everything else builds on these few lines."),
    scene("check", "term", "But code written by hand can be wrong. So the same number is worked out three ways: with a formula, with this simulator, and with Qiskit, which is IBM's own toolkit. "
          "Look at three qubits. All three say zero point nine four five three. They agree to seven digits. Almost four hundred automated tests keep checking the project after every change.",
          "Output of docs/demo/check_math.py, and of pytest on 2026-12-23", kicker="The check", title="Three ways to one number", where="docs/demo/check_math.py", s=30, lines=[
              dict({"in": "python docs/demo/check_math.py"}, at="@So the same number", out="qubits  rounds  formula    this simulator  Qiskit", c="muted"),
              dict({"in": ""}, at="@Look at three", out="     3       2  0.9453125  0.9453125       0.9453125", c="ok"),
              dict({"in": "pytest"}, at="@Almost four hundred", out="383 passed", c="ok")]),
    scene("noise", "shot", "Next, the noise. The app can run the same search with the recorded errors of a real IBM chip. This is still a simulation. The perfect run is blue. With the chip's errors, in orange, the answer comes up less often. "
          "In the table, ninety five percent drops to eighty two. One reason is length. On paper, the search has ten steps. Rewritten for that chip, it has one hundred and thirty four.",
          APP + ", noise model fake_torino", kicker="The prediction", title="What noise will do", src="noise.png", src2="noise2.png", swap="@In the table", size=[1920, 960], zoom=[560, 335, 1250, 580], zoom2=[560, 120, 1090, 235],
          boxes=[dict(at="@The perfect run", x=1500, y=405, w=110, h=310, c="acc", until="@In the table"), dict(at="@In the table", x=1405, y=185, w=235, h=105, c="warn", until="@One reason"), dict(at="@On paper", x=1166, y=185, w=74, h=105, c="acc")],
          notes=[dict(at="@The perfect run", text="Blue: perfect", c="acc"), dict(at="@With the chip's", text="Orange: chip's errors", c="warn"), dict(at="@In the table", text="95% drops to 82%", c="warn"), dict(at="@On paper", text="10 steps become 134", c="acc")]),
    scene("plan", "term", "Now the real chip. Time on it is limited, so the tool is careful. You name the circuit, and it prints a plan: one thousand runs, one hundred and thirty four steps, thirty seven gates on two qubits. "
          "And then it stops. Nothing is sent, unless you add one more word: confirm. This plan is a rehearsal, against the simulated chip.",
          "Recorded output, backend fake_torino: a local noise model, not a real device", kicker="Before the real run", title="Plan first, then spend", where="A rehearsal in the terminal (simulated chip)", s=28, lines=[
              dict({"in": "decoherence-lab run --circuit grover --qubits 3 --marked 101 --backend fake_torino"}, at="@You name the circuit"),
              dict({"in": ""}, at="@one thousand runs", out="Shots:            1000", c="text"), dict({"in": ""}, at="@one hundred and thirty", out="Transpiled depth: 134", c="text"),
              dict({"in": ""}, at="@thirty seven gates", out="Two-qubit gates:  37", c="text"), dict({"in": ""}, at="@And then it stops", out="DRY RUN: nothing was submitted. Add --confirm to run on fake_torino.", c="warn")]),
    scene("journey", "journey", "With that word, the circuit travels to IBM over the internet. There it waits in a queue, behind other people's jobs. Then the chip runs it one thousand times, which usually takes seconds. "
          "The counts come back, and go into a file, with the name of the chip, the date and the job number.", "Illustration of docs/learning/05-running-on-real-hardware.md", send="@the circuit travels", queue="@There it waits", run="@Then the chip runs", back="@The counts come back"),
    *HARDWARE,
    scene("rack", "rack", "There is a second half to the lab. Real qubits sit in a fridge, and radio pulses control them. The control electronics send the right signal, and listen for a faint answer. "
          "Much of that work is done by an FPGA, a chip that you can rewire.", "Illustration", fridge="@Real qubits sit", send="@The control electronics", listen="@and listen for", fpga="@Much of that"),
    code("hdl", "The first block, in VHDL", "hdl/rtl/phase_accumulator.vhd", 34, 51,
         [((44, 44), "@The first block", "The oscillator's counter: add a fixed number on every tick", "accent"), ((40, 40), "@on every tick", "On every clock tick it must match the Python model: 8 of 8 tests pass", "ok")],
         "So the lab also has models of those electronics: an oscillator, the pulses, and the readout. The first block is written in VHDL too, a language for describing hardware. "
         "A test compares it with the Python model on every tick. All eight tests pass. This half is simulation only. It has not been on a real FPGA."),
    template("recap", "title", f"So that is Decoherence Lab. It calculates the perfect answer by hand, and checks it against IBM's toolkit. It predicts the noise. It models the electronics. {CLOSE} Everything is open, so you can run it yourself.",
             "github.com/bjl14710/Decoherence_Lab", kicker="Recap", title="Decoherence Lab", points=[
                 dict(text="Calculated by hand, checked against Qiskit", at="@It calculates"), dict(text="Noise predicted before spending chip time", at="@It predicts"),
                 dict(text="Control electronics modelled and tested, in simulation", at="@It models"), dict(text=LAST, at="@" + " ".join(CLOSE.split()[:3])), dict(text="Open source: run it yourself", at="@Everything is open")]),
]
save("What is Decoherence Lab?", "what-is-decoherence-lab", S)
