"""Shor's algorithm and the quantum Fourier transform. Run through `nv.py voice`. Numbers: data/shor.js, from tools/video_data.py."""
from nv import code, save, scene, template

SIM = "Decoherence Lab simulator, tools/video_data.py (simulated)"
S = [
  scene("hook", "lock", "What are the factors of fifteen? Easy: three and five. Now try a number with six hundred digits. Nobody has published a fast way on an ordinary computer, and a lot of internet security rests on that. "
        "In nineteen ninety four, Peter Shor found a fast way for a quantum computer. It works by finding a rhythm.", "Shor, arXiv quant-ph/9508027", easy="@Easy", big="@Now try", lock="@and a lot of", shor="@In nineteen", rhythm="@It works by"),
  scene("powers", "powers", "Start with ordinary arithmetic. Take one, and keep multiplying by seven. But after every step, keep only the remainder after dividing by fifteen. One, seven, four, thirteen. And then one again. "
        "Seven, four, thirteen, one. The pattern repeats every four steps. That number, four, is called the period.", SIM, rule="@Take one", seq="@One, seven", again="@And then one", rep="@The pattern repeats", per="@That number"),
  scene("factors", "factors", "Why do we want the period? Because it gives away the factors. Take half of the period: two. Seven squared is forty nine. One below that is forty eight. One above it is fifty. "
        "Now ask what forty eight and fifteen have in common. Three. And fifty and fifteen? Five. There are the factors. That part is easy for any computer.", "Calculated: gcd(48, 15) = 3, gcd(50, 15) = 5", half="@Take half", sq="@Seven squared", lo="@One below", hi="@One above", g3="@Three.", g5="@Five.", easy="@That part"),
  scene("many", "steps16", "The hard part is finding the period. For a huge number, the pattern is far too long to write down. So here is the quantum part. Four qubits hold all the steps, from zero to fifteen, at once. "
        "Next to each step, we compute its remainder. Now read only the remainder. Say it is four. Every step that gave something else is gone. Steps two, six, ten and fourteen remain.", SIM, all="@Four qubits hold", rem="@Next to each", read="@Now read only", four="@Say it is", gone="@Every step that", stay="@Steps two"),
  scene("comb", "comb", "What is left is a comb. The teeth are four apart, so the period is in there. But if we measure now, we get one tooth, at random. Run it again, and the whole comb may start somewhere else. "
        "One tooth tells you nothing about the spacing.", SIM, teeth="@The teeth are", meas="@But if we", again="@Run it again", no="@One tooth tells"),
  scene("wind", "winding", "So we need a tool that sees the spacing, and ignores the starting point. That is the Fourier transform. It tests one rhythm at a time. For every tooth, it draws an arrow, and turns that arrow a little more with every step. "
        "With the wrong rhythm, the arrows point in all directions, and cancel. With the right rhythm, they line up, and add.", SIM, name="@That is the Fourier", draw="@For every tooth", wrong="@With the wrong", cancel="@and cancel", right="@With the right", add="@and add"),
  scene("peaks", "peaks", "Do this for all sixteen rhythms. Twelve of them cancel to zero. Four are left: zero, four, eight and twelve. The comb could have started anywhere, and these peaks would be in the same place. "
        "The starting point only changes their phase, and a measurement does not see that.", SIM, all="@Do this", zero="@Twelve of", left="@Four are left", shift="@The comb could", phase="@The starting point"),
  scene("read", "fraction", "Now we measure. Say we get twelve. Twelve sixteenths is three quarters, and the four at the bottom is the period. A four works as well: one quarter. An eight does not. It gives one half, so we try two, and the test fails. "
        "And a zero tells us nothing. So half of the time we have the answer. Otherwise, we run it again.", SIM + ": 1000 shots, seed 1", twelve="@Say we get", four="@A four works", eight="@An eight does", zero="@And a zero", half="@So half of"),
  scene("run", "term", "Here is the whole thing in the project's simulator. First, the comb, with its teeth at two, six, ten and fourteen. Then the transform, and the chances. "
        "Which results are possible? Zero, four, eight and twelve. And the last step, the common factors with fifteen: three and five.", SIM, kicker="Run it", title="From a comb to the factors", s=30,
        lines=[dict([("in", "comb = np.isin(range(16), [2, 6, 10, 14]) / 2")], at="@First, the comb"), dict([("in", "chances = probabilities(fourier(4).final_state(comb.astype(complex)))")], at="@Then the transform"),
               dict([("in", "np.flatnonzero(chances > 0.01)")], out="[ 0  4  8 12]", note="the four peaks", at="@Which results"), dict([("in", "math.gcd(7**2 - 1, 15), math.gcd(7**2 + 1, 15)")], out="(3, 5)", note="the factors of 15", at="@And the last step")]),
  scene("size", "circuit", "How big is this transform? On four qubits, it takes four Hadamards, six controlled turns, and two swaps. An ordinary fast Fourier transform has to work through the whole list, and the list doubles with every qubit. "
        "Here, the number of gates grows only with the square of the number of qubits. But there is a price. You never see the whole spectrum. You get one sample from it.", "Gate counts: tools/video_data.py. Ordinary FFT: about n · 2ⁿ steps for 2ⁿ numbers", h="@four Hadamards", t="@six controlled", s="@and two swaps", fft="@An ordinary fast", grow="@Here, the number", price="@But there is"),
  code("code", "The transform, in the project", "tools/video_data.py", 340, 350,
       [((344, 344), "@One Hadamard", "One Hadamard per qubit", "accent"), ((345, 346), "@Then a turn", "Turn by 90°, 45°, 22.5° ...", "ok"), ((347, 349), "@At the end", "Swap, to reverse the order", "warn")],
       "This is the circuit in the project. One Hadamard for each qubit. Then a turn for every qubit below it, smaller for the ones further away. At the end, the order is reversed. The tests compare it with the definition of the Fourier transform, for up to four qubits."),
  scene("honest", "honest", "Now for the honest part. Our run is a simulation, with four qubits for the steps. We wrote the multiplication down as a table, instead of building it from gates. Real keys are a very different size. "
        "In twenty twenty five, one estimate was just under a million noisy qubits. In twenty twenty six, another came down to under one hundred thousand. The largest arrays today hold about ten thousand, and long programs on them are still an open challenge. "
        "And replacements for those keys have been a standard since twenty twenty four.", "arXiv 2505.15917; arXiv 2602.11457; Google Quantum AI blog, March 2026; NIST FIPS 203",
        ours="@Our run is", tab="@We wrote the", y25="@In twenty twenty five", y26="@In twenty twenty six", now="@The largest arrays", pqc="@And replacements"),
  template("recap", "title", "So, factoring is turned into finding a period. A quantum computer holds all the steps at once, but looking at them directly gives you nothing useful. The Fourier transform makes the wrong rhythms cancel, and the right ones add. "
           "Then ordinary arithmetic does the rest. It is interference again, just as in the first video.", "Decoherence Lab", kicker="Recap", title="Shor's algorithm finds a rhythm", points=[
           dict(text="Factoring becomes finding a period", at="@factoring is"), dict(text="All steps at once, but one look is not enough", at="@A quantum computer holds"), dict(text="Fourier: wrong rhythms cancel, right ones add", at="@The Fourier transform makes"),
           dict(text="Ordinary arithmetic finishes the job", at="@Then ordinary"), dict(text="Interference does the work", at="@It is interference")]),
]
save("Shor's algorithm finds a rhythm", "shor-fourier", S)
