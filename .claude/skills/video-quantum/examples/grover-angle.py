"""Why Grover's search stops at round two. Run through `nv.py voice`. Numbers: data/angle.js, from tools/video_data.py."""
from nv import code, save, scene, template

SIM = "Decoherence Lab simulator, tools/video_data.py (simulated)"
S = [
  scene("hook", "rounds", "Grover's search finds one marked answer in a list. With eight answers, one round gives a chance of seventy eight percent. Two rounds give ninety four and a half. "
        "And three rounds drop it to thirty three. More work, and a worse answer. Why? The reason is one picture, and one angle.", SIM, r1="@one round gives", r2="@Two rounds", r3="@And three", why="@More work"),
  scene("plane", "plane", "Here are the eight amplitudes. Seven of them are ordinary, and they always stay equal. Only the marked one is different. So we do not need eight numbers. Two are enough. "
        "How much is on the marked answer, and how much is on everything else. Put them on two axes, and the whole state becomes one arrow on a flat sheet.", SIM,
        seven="@Seven of them", marked="@Only the marked", two="@Two are enough", up="@How much is on the marked", across="@and how much is", arrow="@and the whole state"),
  scene("start", "turn2d", "At the start, all eight are equal. The marked answer holds only one eighth of the chance. So the arrow lies almost flat. Its height is one over the square root of eight, zero point three five. "
        "That is an angle of twenty point seven degrees. Remember that angle. Everything else follows from it. Our goal is to make the arrow point straight up.", SIM,
        kicker="The start", title="The angle that decides everything", arrows=[dict(at=0.3, deg=20.7, label="start")], height="@Its height is", ang=[dict(at="@That is an angle", a=0, b=20.7, text="20.7°")], goal="@Our goal",
        notes=[dict(at="@Its height is", text="height = 1 / √8 = 0.35", c="acc"), dict(at="@That is an angle", text="angle = 20.7°", c="warn"), dict(at="@Our goal", text="goal = 90°", c="ok")]),
  scene("m1", "turn2d", "Step one of a round flips the sign of the marked answer. In the picture, up becomes down. The arrow is mirrored across the flat axis. It was at plus twenty point seven. Now it is at minus twenty point seven.", SIM,
        kicker="Step one", title="The first mirror", arrows=[dict(at=0.2, deg=20.7, label="before"), dict(at="@The arrow is mirrored", deg=-20.7, label="after the sign flip", flip=0)], mirror=[dict(at="@In the picture", deg=0, label="mirror 1")],
        notes=[dict(at="@Step one", text="Flip the marked sign", c="warn"), dict(at="@It was at", text="+20.7°", c="acc"), dict(at="@Now it is", text="−20.7°", c="bad")]),
  scene("m2", "turn2d", "Step two mirrors every amplitude around the average. In the picture, that is a mirror too. This time, the mirror is the line where all eight are equal: the starting line. "
        "The arrow was forty one point four degrees below it. So it lands forty one point four degrees above it, at sixty two point one degrees.", SIM,
        kicker="Step two", title="The second mirror", arrows=[dict(at=0.2, deg=-20.7, label=""), dict(at="@So it lands", deg=62.11, label="after round 1", flip=20.7)], mirror=[dict(at="@This time", deg=20.7, label="mirror 2")],
        ang=[dict(at="@The arrow was", a=-20.7, b=20.7, text="41.4°", r=250), dict(at="@So it lands", a=20.7, b=62.11, text="41.4°", r=330, d=1.2)],
        notes=[dict(at="@Step two", text="Mirror around the average", c="warn"), dict(at="@The arrow was", text="41.4° below the mirror", c="bad"), dict(at="@So it lands", text="41.4° above it", c="ok"), dict(at="@at sixty two", text="= 62.1°", c="ok")]),
  scene("two", "turn2d", "Here is the key. Two mirrors in a row always make a turn. And the turn is twice the angle between the mirrors. The mirrors are twenty point seven degrees apart. "
        "So every round turns the arrow by forty one point four degrees. Always the same amount. It cannot slow down near the target.", "Geometry: two reflections make a rotation by twice the angle between them",
        kicker="The key", title="Two mirrors make a turn", arrows=[dict(at=0.2, deg=20.7, label=""), dict(at="@So every round", deg=62.11, label="one round")], mirror=[dict(at="@Two mirrors", deg=0, label="mirror 1"), dict(at="@Two mirrors", deg=20.7, label="mirror 2")],
        ang=[dict(at="@The mirrors are", a=0, b=20.7, text="20.7°", r=330), dict(at="@So every round", a=20.7, b=62.11, text="41.4°", r=250, d=1.2)],
        notes=[dict(at="@The mirrors are", text="mirrors 20.7° apart", c="vio"), dict(at="@So every round", text="turn = 2 × 20.7° = 41.4°", c="warn"), dict(at="@Always the same", text="the same every round")]),
  scene("count", "turn2d", "So now we can simply count. The start is at twenty point seven. Round one: sixty two point one. Round two: one hundred and three point five. "
        "The target is ninety, so we are thirteen and a half degrees past it, but still close. Round three: one hundred and forty four point nine. Now we are falling down the other side.", SIM,
        kicker="Count", title="Round two is nearly straight up", arrows=[dict(at=0.2, deg=20.7, label="start"), dict(at="@Round one", deg=62.11, label="1"), dict(at="@Round two", deg=103.52, label="2"), dict(at="@Round three", deg=144.93, label="3")], trail=1, goal=0.2,
        notes=[dict(at="@The start is", text="start     20.7°", c="muted"), dict(at="@Round one", text="round 1   62.1°", c="acc"), dict(at="@Round two", text="round 2  103.5°", c="ok"), dict(at="@Round three", text="round 3  144.9°", c="bad")]),
  scene("formula", "formula", "The height of the arrow is the sine of its angle. Square it, and you have the chance. The sine of one hundred and three point five degrees is zero point nine seven two. "
        "Squared, that is ninety four and a half percent. The simulator, which knows nothing about angles, gives the same number.", SIM, h="@The height of", q="@Square it", v="@The sine of", s="@Squared", sim="@The simulator"),
  code("code", "The formula, in the project", "src/decoherence_lab/grover.py", 29, 39,
       [((38, 38), "@The first finds", "The starting angle", "accent"), ((39, 39), "@The second turns", "Turn, take the sine, square it", "ok")],
       "In the project, the whole explanation is two lines. The first finds the starting angle. The second turns it by two angles per round, takes the sine, and squares it. The tests check it against the full simulation."),
  scene("app", "shot", "The project's app draws the same curve. Zero, one, two, three rounds. Now look at round six. It is almost exactly one hundred percent. The arrow has swung on, until it points straight down. "
        "Down counts as well, because we square. But that costs three times the work, for about five points more.", "Screenshot of app/main.py: 3 qubits, marked 101 (calculated)", kicker="The project's app", title="Every round count at once", src="rounds.png", size=[1920, 960], zoom=[560, 230, 640, 370],
        boxes=[dict(at="@Zero, one", x=640, y=296, w=290, h=274, c="acc", until="@Now look"), dict(at="@Now look", x=1070, y=296, w=90, h=274, c="warn")],
        notes=[dict(at="@The project's app", text="Best early stop: round 2", c="ok"), dict(at="@Now look", text="Round 6: 99.98%", c="warn"), dict(at="@The arrow has", text="The arrow points straight down", c="warn"), dict(at="@But that costs", text="3 × the work, 5 points more", c="muted")]),
  scene("big", "big", "For a longer list, the starting angle is smaller, and so is every turn. With about a million answers, the best is eight hundred and four rounds. "
        "Trying them one by one takes about half a million tries on average. That is a real speedup, but it is a square root, not an exponential one. "
        "And you need to know how many answers are marked. Otherwise, you do not know when to stop.", "Calculated: ⌊π/4 · √N⌋ rounds, N = 1,048,576", small="@For a longer", g="@the best is", c="@Trying them", root="@but it is a square", know="@And you need"),
  template("recap", "title", "So, the eight amplitudes are really one arrow on a flat sheet. A round is two mirrors, and two mirrors make a turn. For eight answers, that is forty one point four degrees each time. "
           "Two rounds come closest to straight up. A third goes past it. That is why more is not better.", "Decoherence Lab", kicker="Recap", title="Grover's search is a rotation", points=[
           dict(text="Eight amplitudes, one arrow", at="@the eight amplitudes"), dict(text="One round = two mirrors = one turn", at="@A round is"), dict(text="8 answers: start at 20.7°, turn 41.4°", at="@For eight answers"),
           dict(text="Round 2 is closest to 90°; round 3 goes past", at="@Two rounds come")]),
]
save("Why Grover's search stops at round two", "grover-angle", S)
