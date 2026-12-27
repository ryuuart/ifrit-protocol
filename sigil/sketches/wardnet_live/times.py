"""When: a message is made, arrives and is heard, and these are drawn as three times.

`three_times` is a diagram as of trains: a rail for each of the three and a line for each message, so that what comes
in order is parallel, what was overtaken crosses, what was held back closes to a point and what never came ends in
the air. `delays` is how long all of them were on their way. `overtaking` is a few of them by themselves.

EDIT THESE FIRST
  BEGINS, LASTS: which seconds are shown.
  EDGES: the bars of the delays, in seconds, each twice as long a way as the one before.
"""

from bisect import bisect_right
from collections import Counter
from statistics import median, quantiles

from sigil import Graphics, kit
from sigil.color import with_alpha
from sigil.motion import remap
from wardnet_live.wall import Said, clear

BEGINS, LASTS = 6.75, 5.0
EDGES = [0.005 * 2 ** step for step in range(11)]
RAILS = {"made": 22, "arrived": 190, "heard": 250}


def written(said: Said) -> tuple:
    data = said.data if isinstance(said.data, dict) else {}
    return data.get("from"), data.get("kind"), data.get("seq")


def three_times(pen: Graphics, tape: list[Said], until: float) -> None:
    left, right, ends = 56, pen.width, BEGINS + LASTS
    across = lambda at: remap(at, BEGINS, ends, left, right)
    shown = [said for said in tape if BEGINS <= said.made and said.heard <= min(ends, until)]
    ink, grey, red = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm
    top, middle, foot = RAILS.values()

    def runs(messages, color, width=1.0):
        pen.stroke(color)
        pen.stroke_width(width)
        pen.lines([(across(one.made), top, across(one.arrived), middle) for one in messages])
        pen.lines([(across(one.arrived), middle, across(one.heard), foot) for one in messages])

    many = [said for said in shown if written(said)[1] == "gauge"]
    camera = [said for said in shown if written(said)[:2] == ("camera/07", "row")]
    followed = [said for said in shown if written(said)[1] == "alarm" and written(said)[0] != "ward/07"]
    slow = [said for said in shown if said.arrived - said.made > 0.3]
    runs(many, with_alpha(ink, 0.13), 0.8)
    runs(camera, with_alpha(ink, 0.05), 0.8)
    runs(followed, with_alpha(ink, 0.2), 0.8)
    drawn = {said.number for said in (*camera, *slow)}
    runs([said for said in shown if said.number not in drawn and written(said)[1] not in ("gauge", "alarm")], ink, 0.9)
    runs(slow, ink, 1.3)
    again = {}
    for said in shown:
        again.setdefault(written(said), []).append(said)
    twice = [said for key, copies in again.items() if len(copies) > 1 and key[2] is not None for said in copies]
    runs(twice, ink, 2)
    intrusion = [said for said in shown if written(said)[:2] == ("ward/07", "alarm")]
    runs(intrusion, red, 2.4)

    # What never came is known by the numbers on either side of it, and was made between them.
    numbers = {}
    for said in shown:
        sender, kind, seq = written(said)
        if kind == "gauge" and isinstance(seq, int):
            numbers.setdefault(sender, {})[seq] = said.made
    lost = [made + (known[after] - made) * (gap - seq) / (after - seq)
            for known in numbers.values() for (seq, made), after in zip(sorted(known.items()), sorted(known)[1:]) for gap in range(seq + 1, after)]
    pen.stroke(ink)
    pen.stroke_width(0.8)
    pen.lines([(across(at), top, across(at + 0.008), top + 26) for at in lost])
    pen.lines([(across(at + 0.008) - 2.5, top + 24, across(at + 0.008) + 2.5, top + 29) for at in lost])

    pen.no_stroke()
    pen.text_style(kit.SANS, 11)
    for name, y in RAILS.items():
        pen.fill(ink)
        pen.rect(left, y - 0.5, right - left, 1)
        pen.text(name, 0, y + 4)
    pen.fill(grey)
    for second in range(int(BEGINS) + 1, int(ends) + 1):
        pen.rect(across(second), top - 6, 1, 6)
        pen.text(f"{second} s", across(second) + 3, top - 8)

    def says(words: str, at: float, y: float, color=ink, align="left"):
        """A name on a ground of its own, so that it is read over the lines."""
        pen.text_align(align)
        pen.text_style(kit.SANS, 11, font_weight=500)
        set_text = pen.text_layout(words)
        x = across(at) - {"left": 0, "center": set_text.width / 2, "right": set_text.width}[align]
        pen.fill(with_alpha(kit.PALETTE.background, 0.92))
        pen.rect(x - 3, y - 11, set_text.width + 6, 15)
        pen.fill(color)
        pen.text(words, across(at), y)
        pen.text_align("left")

    if intrusion:
        says("the one that matters", intrusion[0].made + 0.09, 150, red)
    if slow:
        last, _ = Counter(round(said.arrived, 3) for said in slow).most_common(1)[0]
        says(f"held back: {sum(abs(said.arrived - last) < 0.001 for said in shown)} arrive in one instant", last - 0.42, 176, align="right")
    if lost:
        says(f"{len(lost)} readings never came", sum(lost) / len(lost), 74, align="center")
    if len(camera) > 1000:
        says(f"a camera's debug log, {len(camera):,} rows", 8.24, 116)
    if len(twice) > 1:
        says("sent twice", twice[-1].made + 0.1, 84)
    pen.fill(grey)
    pen.text_style(kit.SANS, 11, font_weight=400)


def delays(pen: Graphics, tape: list[Said]) -> None:
    ways = [said.arrived - said.made for said in tape if said.arrived > said.made]
    if len(ways) < 2:
        return
    bars, wide, foot = [0] * (len(EDGES) + 1), pen.width / (len(EDGES) + 1), pen.height - 30
    for way in ways:
        bars[bisect_right(EDGES, way)] += 1
    most = max(bars)
    pen.no_stroke()
    pen.fill(kit.PALETTE.rule)
    pen.rect(0, foot, pen.width, 1)
    for place, count in enumerate(bars):
        high = (foot - 16) * (count / most) ** (1 / 3)
        x = place * wide
        pen.fill(kit.PALETTE.figure)
        pen.rect(x, foot - high, wide - 2, high)
        pen.fill(kit.PALETTE.ash)
        pen.text_style(kit.SANS, 10)
        if count:
            pen.text(f"{count:,}", x, foot - high - 4)
        if place:
            edge = EDGES[place - 1]
            pen.text(f"{1000 * edge:.0f}" if edge < 1 else f"{edge:.1f} s", x, foot + 13)
    pen.text("ms", 0, foot + 13)
    pen.fill(kit.PALETTE.foreground)
    pen.text_style(kit.SANS, 11)
    cut = quantiles(ways, n=20)[-1]
    pen.text(f"half within {1000 * median(ways):.0f} ms · nineteen in twenty within {1000 * cut:.0f} ms · the longest {max(ways):.2f} s "
             "· the delays are the network's own, and each bar is as high as the cube root of its count",
             0, pen.height - 2)


def overtaking(pen: Graphics, turns: list[Said]) -> None:
    """The raises and the clears of one alarm, from when each was made to when it arrived. A raise is a heavy line."""
    if not turns:
        return
    top, foot, left = 26, pen.height - 20, 46
    begins, ends = min(said.made for said in turns), max(said.arrived for said in turns)
    across = lambda at: remap(at, begins, ends, left + 12, pen.width - 44)
    pen.stroke(kit.PALETTE.rule)
    pen.lines([(left, y, pen.width, y) for y in (top, foot)])
    pen.stroke(kit.PALETTE.figure)
    for said in turns:
        is_clear = said.data["kind"] == clear.__name__
        pen.stroke_width(1 if is_clear else 2.4)
        pen.line(across(said.made), top, across(said.arrived), foot)
    pen.stroke_width(1.2)
    for said in turns:
        is_clear = said.data["kind"] == clear.__name__
        pen.fill(kit.PALETTE.background if is_clear else kit.PALETTE.figure)
        for at, y in ((said.made, top), (said.arrived, foot)):
            pen.circle(across(at), y, 3.2)
    pen.no_stroke()
    pen.text_style(kit.SANS, 10.5)
    pen.fill(kit.PALETTE.ash)
    pen.text("made", 0, top + 4)
    pen.text("arrived", 0, foot + 4)
    pen.fill(kit.PALETTE.figure)
    pen.text_align("center")
    for said in turns:
        for at, y in ((said.made, top - 9), (said.arrived, foot + 16)):
            pen.text(f"{at:.2f}", across(at), y)
