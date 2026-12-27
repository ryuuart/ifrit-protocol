"""What every part of the wall is drawn with: its colours, its clock, and the shape each alarm has.

What is normal is grey. Red, amber and white are the three grades of an alarm, each with a shape, and cyan is what a
hand did. What flashes is what nobody has acknowledged, all of it by one clock.

EDIT THESE FIRST
  GRADES: the shape and the colour of each priority.
"""

from sigil import Graphics
from sigil.color import with_alpha
from wardnet_live.wall import RETURNED, SHELVED, UNACKNOWLEDGED, Alarm

GROUND, PANEL, LINE, EDGE = "#04060b", "#080c14", "#162231", "#2b3d54"
BONE, STEEL, DIM = "#e8eff6", "#a9b8ca", "#8094ad"         # three strengths of what is said, the least of them six to one on the ground
RED, AMBER, CYAN = "#ff4d5a", "#f2a33c", "#59cbe3"
MONO = "Menlo, 'SF Mono', monospace"
GRADES = {1: ("triangle", RED), 2: ("diamond", AMBER), 3: ("square", BONE)}


def clock(seconds: float) -> str:
    """A moment, to the tenth of a second that has begun."""
    tenths = int(max(0, seconds) * 10 + 1e-6)
    return f"{tenths // 600:02d}:{tenths // 10 % 60:02d}.{tenths % 10}"


def age(seconds: float) -> str:
    return f"{seconds:.1f} s" if seconds < 60 else f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def flash(now: float) -> bool:
    """Whether all that flashes is lit: one clock for all of it, so that a wall of alarms is one signal and no glitter."""
    return (now + 0.3) % 1 < 0.6


def mark(pen: Graphics, one: Alarm, x: float, y: float, size: float, now: float) -> None:
    """An alarm as a shape: solid where it wants a hand, and flashing until it has one, dim but never empty; in outline once
    seen; half where its cause has gone; two bars where it was put off."""
    shape, color = GRADES.get(one.priority, GRADES[3])
    half = size / 2
    points = {"triangle": [(0, -half), (half, half * 0.8), (-half, half * 0.8)], "diamond": [(0, -half), (half, 0), (0, half), (-half, 0)],
              "square": [(-half * 0.8, -half * 0.8), (half * 0.8, -half * 0.8), (half * 0.8, half * 0.8), (-half * 0.8, half * 0.8)]}[shape]
    with pen.state():
        pen.translate(x, y)
        pen.no_fill()
        if one.state == SHELVED:
            pen.no_stroke()
            pen.fill(STEEL)
            pen.rect(-half * 0.6, -half * 0.7, half * 0.4, half * 1.4)
            pen.rect(half * 0.2, -half * 0.7, half * 0.4, half * 1.4)
            return
        pen.stroke(color)
        pen.stroke_width(max(1.2, size / 14))
        wants = one.state in (UNACKNOWLEDGED, RETURNED)
        if wants:
            pen.fill(color if flash(now) else with_alpha(color, 0.35))
        if one.state == RETURNED:
            across = {"triangle": half / 1.8, "diamond": half, "square": half * 0.8}[shape]
            points = [(-across, 0), (across, 0), *((x, y) for x, y in points if y > 0)]
        pen.polygon(points)
