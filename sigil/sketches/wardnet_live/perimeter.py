"""The perimeter from above: a bastioned wall of twelve lengths, its relays, and what runs along the links.

A message is a mark that sets out as it is heard of, since nobody knows of it before, and then takes SLOWED times as
long as it did. So one that took the far way of relay/05 goes round by it, and takes that much longer. What was held
back stood at its relay, and sets out from there.

EDIT THESE FIRST
  RADII, UNEVEN: the ground plan.
  LEFT, PLAN_HIGH: the size it is drawn in.
  SLOWED: how many times slower a mark goes than its message did.
  FAR, HELD: from how many seconds on the way a message took the far way, and was held back.
"""

from math import cos, dist, radians, sin

from sigil import Graphics
from wardnet_live.network import RELAY, RELAYS, WARDS
from wardnet_live.signs import AMBER, BONE, DIM, EDGE, GRADES, GROUND, LINE, MONO, PANEL, RED, STEEL, age, mark
from wardnet_live.wall import ACKNOWLEDGED, SILENT, Wall

LEFT, PLAN_HIGH = 580, 420
SLOWED, FAR, HELD = 20, 0.09, 0.4
AT_LEAST = 0.35                     # seconds that the shortest run takes, so that it is seen
CENTRE = LEFT / 2, PLAN_HIGH / 2 + 4
RADII = 192, 140
UNEVEN = [1, 1.05, 0.96, 1.03, 1.08, 0.97, 1.02, 1.06, 0.95, 1.04, 1.07, 0.98]


def around(angle: float, share: float = 1) -> tuple[float, float]:
    return CENTRE[0] + RADII[0] * share * sin(radians(angle)), CENTRE[1] - RADII[1] * share * cos(radians(angle))


def between(one, other, share: float) -> tuple[float, float]:
    return one[0] + (other[0] - one[0]) * share, one[1] + (other[1] - one[1]) * share


TOWERS = [around(30 * place - 15, UNEVEN[place]) for place in range(12)]
MIDDLES = {ward: between(TOWERS[place], TOWERS[(place + 1) % 12], 0.5) for place, ward in enumerate(WARDS)}
STANDS = {relay: between(CENTRE, tuple(sum(MIDDLES[ward][axis] for ward in wards) / len(wards) for axis in (0, 1)), 0.56)
          for relay, wards in RELAYS.items()}


def outward(point: tuple[float, float], far: float) -> tuple[float, float]:
    away = dist(point, CENTRE)
    return between(CENTRE, point, 1 + far / away)


def along(points: list, share: float) -> tuple[float, float]:
    """A point a share of the way along a line of several stretches."""
    lengths = [dist(*pair) for pair in zip(points, points[1:])]
    left = share * sum(lengths)
    for pair, length in zip(zip(points, points[1:]), lengths):
        if left <= length:
            return between(*pair, left / length)
        left -= length
    return points[-1]


def bow(one, other, out: float) -> list:
    """A way from one point to another that goes round by one side."""
    (x0, y0), (x1, y1) = one, other
    across = ((y0 - y1), (x1 - x0))
    far = dist(one, other)
    return [(x0 + (x1 - x0) * share + across[0] / far * out * sin(share * 3.1416), y0 + (y1 - y0) * share + across[1] / far * out * sin(share * 3.1416))
            for share in (step / 10 for step in range(11))]


def plan(pen: Graphics, wall: Wall) -> None:
    """The perimeter from above. One ward that stops changes its wall, its link and what is written beside it."""
    now, standing, beats = wall.now, wall.alarms.standing, wall.beats
    of = {sender: [one for (who, _), one in standing.items() if who == sender] for sender in (*WARDS, *RELAYS)}
    pen.text_style(MONO, 12)

    pen.no_fill()
    pen.stroke(LINE)
    pen.polygon([outward(tower, 38) for tower in TOWERS])
    pen.lines([(*outward(point, 38), *outward(point, 32)) for place in range(12) for step in range(8)
               for point in [between(TOWERS[place], TOWERS[(place + 1) % 12], step / 8)]])

    ways = {relay: [[stands, CENTRE]] for relay, stands in STANDS.items()}
    if ("relay/05", "LINK SPLIT") in standing:
        ways["relay/05"] = [bow(STANDS["relay/05"], CENTRE, out) for out in (-7, 38)]
    for relay in STANDS:
        is_dead = any(one.name == SILENT and one.is_active for one in of[relay])
        pen.no_fill()
        pen.stroke(DIM if is_dead else EDGE)
        pen.stroke_dasharray((2, 4) if is_dead else None)
        for way in ways[relay]:
            pen.polygon(way, closed=False)
    pen.stroke_dasharray(None)

    for place, ward in enumerate(WARDS):
        one, other, middle, beat = TOWERS[place], TOWERS[(place + 1) % 12], MIDDLES[ward], beats.get(ward)
        is_silent, relay = beat is None or beat.is_silent, STANDS[RELAY[ward]]
        intruded = any(each.name == "INTRUSION" and each.is_active for each in of[ward])
        pen.stroke_width(1)
        pen.stroke(LINE if is_silent else EDGE)
        pen.stroke_dasharray((2, 4) if is_silent else None)
        pen.line(*middle, *relay)
        pen.stroke_dasharray(None)

        gauge = wall.gauges.get((ward, "strain"))
        bears = 0 if is_silent or not gauge else gauge.value
        if is_silent:
            pen.stroke(DIM)
            pen.stroke_dasharray((5, 5))
            pen.lines([(*outward(one, off), *outward(other, off)) for off in (-3, 3)])
            pen.stroke_dasharray(None)
        else:
            pen.no_stroke()
            pen.fill(STEEL)
            thick = 2 + bears / 100 * 26
            parts = [(0, 0.36), (0.64, 1)] if intruded else [(0, 1)]
            for begin, end in parts:
                a, b = between(one, other, begin), between(one, other, end)
                pen.quad(*outward(a, 3), *outward(b, 3), *outward(b, 1.6), *outward(a, 1.6))
                pen.quad(*outward(a, -3), *outward(b, -3), *outward(between(a, b, 0.7), -2 - thick), *outward(between(a, b, 0.3), -2 - thick))
        if intruded:
            first = next(each for each in of[ward] if each.name == "INTRUSION")
            wide = [between(one, other, share) for share in (0.36, 0.64)]
            pen.no_stroke()
            pen.fill(RED)
            pen.triangle(*outward(wide[0], 30), *outward(wide[1], 30), *outward(middle, -26))
            if first.state == ACKNOWLEDGED:
                pen.fill(GROUND)
                pen.triangle(*outward(between(*wide, 0.17), 27), *outward(between(*wide, 0.83), 27), *outward(middle, -16))

        runs = [(made, arrived, 1.3, STEEL) for made, arrived, _ in (gauge.trace[-50:] if gauge else ())]
        runs += [(made, arrived, 2.6, BONE) for made, arrived in (beat.marks if beat else ()) if arrived is not None]
        runs += [(row.made, row.arrived, 3.2, BONE) for row in wall.rows[-20:] if row.sender == ward]
        runs += [(each.raised, each.noticed, 4, GRADES.get(each.priority, GRADES[3])[1]) for each in of[ward] if each.name != SILENT]
        pen.no_stroke()
        for made, arrived, size, color in runs:
            took, nears = arrived - made, ways[RELAY[ward]]
            onward = nears[-1 if FAR < took < HELD else 0]
            lasts = AT_LEAST if took >= HELD else max(AT_LEAST, SLOWED * took)
            if 0 <= now - arrived < lasts:
                pen.fill(color)
                pen.circle(*along(onward if took >= HELD else [middle, *onward], (now - arrived) / lasts), size)
        for made, arrived in beat.marks if beat else ():
            if arrived is None and 0 <= now - made - beat.every < 1.6:
                x, y = along([middle, relay, CENTRE], 0.5)
                pen.stroke(BONE)
                pen.stroke_width(1.4)
                pen.lines([(x - 4, y - 4, x + 4, y + 4), (x - 4, y + 4, x + 4, y - 4)])
                pen.no_stroke()

    pen.stroke_width(1)
    for place, tower in enumerate(TOWERS):
        toward, off = tower[0] - CENTRE[0], tower[1] - CENTRE[1]
        angle = dist(tower, CENTRE)
        nx, ny = toward / angle, off / angle
        pen.fill(PANEL)
        pen.stroke(STEEL)
        pen.polygon([(tower[0] + nx * out - ny * side, tower[1] + ny * out + nx * side)
                     for out, side in ((-6, -8), (3, -13), (19, 0), (3, 13), (-6, 8))])

    pen.text_align("center", "middle")
    for relay, (x, y) in STANDS.items():
        pen.fill(GROUND)
        pen.stroke(STEEL)
        pen.circle(x, y, 11)
        pen.no_stroke()
        pen.fill(STEEL)
        pen.text(relay[-2:], x, y)
        for each in of[relay]:
            mark(pen, each, x - 20, y - 2, 12, now)
    x, y = CENTRE
    pen.fill(GROUND)
    pen.stroke(BONE)
    pen.rect(x - 18, y - 15, 36, 30)
    pen.no_stroke()
    pen.fill(BONE)
    pen.text("wall", x, y)

    for place, ward in enumerate(WARDS):
        x, y = outward(MIDDLES[ward], 56 if place not in (2, 3, 8, 9) else 66)
        beat = beats.get(ward)
        silent = beat is not None and beat.is_silent
        pen.no_stroke()
        pen.fill(BONE if of[ward] else STEEL)
        pen.text(ward[-2:], x, y)
        for step, each in enumerate(of[ward]):
            mark(pen, each, x - 19 - 15 * step, y - 1, 12, now)
        if silent:
            pen.fill(AMBER)
            pen.text_align("left", "middle")
            pen.text(f"{age(now - wall.heard[ward].made)}", x + 12, y)
            pen.text_align("center", "middle")
