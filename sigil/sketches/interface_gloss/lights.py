"""The lamps, one to a chrome, and what every finish asks of them: how far a place is from an edge, and which way the edge lies.

A drawn interface has no light in it. What makes a control read as a thing is
that each mark on it agrees with one lamp, which its illustrator had in mind
and never drew. Here the lamps are written down, and the programs work every
highlight, shade and shadow out from them: move a lamp and its marks go with
it, in one chrome and in no other.
"""

from contextlib import nullcontext
from math import cos, radians, sin
from typing import NamedTuple

from sigil.compositor import shader


class Panel(NamedTuple):
    """A bright ceiling panel, as how far a skin must lean from facing the viewer to mirror its edges.

    A skin that leans by an angle mirrors what stands twice that angle from
    the viewer, so what lies straight above is mirrored where it leans half
    way over, and the near end of the panel, over the viewer's own head,
    where it hardly leans at all. That near end is the horizon.
    """
    aside: float        # the sine of the lean at its two sides
    near: float         # at its near end
    far: float          # and at its far one
    round: float        # how round its corners are


# Candy gel: every control is lit by one panel straight above, and the panel has an edge.
PANEL_ABOVE = Panel(aside=0.66, near=0.05, far=0.90, round=0.36)

# Moulded plastic: one lamp over the left shoulder, and as much light again from everywhere.
UPPER_LEFT = -sin(radians(45)), -cos(radians(45))
AMBIENT = 0.62

# Metal: one small round lamp, that hangs before the screen at a place across and down it. It sways a little from side to side.
LAMP_AT, LAMP_HIGH, LAMP_SWAY, LAMP_ROUND = 990.0, 190.0, 150.0, 19.0

# Glass: the windows of the room behind the viewer, thrown on the screen itself. They stay when a pane is moved. The first are
# single windows, and then comes a long one with its bars an even way apart. Each is told by where along the screen, and how wide.
BARS_FROM, BARS_APART = 1410.0, 166.0
STREAKS = [(80, 150), (290, 44), (560, 210), (840, 60), (1010, 130), (1290, 90),
           *((BARS_FROM + BARS_APART * bar, (118, 102, 132, 108)[bar % 4]) for bar in range(9))]
STREAKS_LEAN = 0.62

# One pixel of the time, in units: a screen of then was as wide as this one and had two thirds of its units.
PIXEL = 1.5


def lamp_at(time: float) -> tuple[float, float]:
    """Where on the screen the round lamp is mirrored."""
    return LAMP_AT + LAMP_SWAY * sin(6.2831853 * time / LAMP_ROUND), LAMP_HIGH


# What each program is given besides its own: the box it lies on, with a margin round it for what falls outside.
SHARED = """
const TURN = 6.2831853;
struct Edge { away: f32, out: vec2<f32> }

// One pixel, in units.
fn pixel() -> f32 { return params.size.x / frame.resolution.x; }
fn within(away: f32) -> f32 { return clamp(away / pixel() + 0.5, 0.0, 1.0); }

// How far in from the edge of a box with round corners a place is, and which way is out. Corners go left top, right top, right foot, left foot.
fn boxed(p: vec2<f32>, size: vec2<f32>, corners: vec4<f32>) -> Edge {
    let q = p - 0.5 * size;
    let top = select(corners.x, corners.y, q.x > 0.0);
    let foot = select(corners.w, corners.z, q.x > 0.0);
    let r = min(select(top, foot, q.y > 0.0), 0.5 * min(size.x, size.y));
    let past = abs(q) - 0.5 * size + r;
    let side = select(vec2(-1.0), vec2(1.0), q >= vec2(0.0));
    let round_ = length(max(past, vec2(0.0)));
    var way = select(vec2(0.0, 1.0), vec2(1.0, 0.0), past.x > past.y);
    if (past.x > 0.0 && past.y > 0.0) { way = past / max(round_, 1e-5); }
    return Edge(r - round_ - min(max(past.x, past.y), 0.0), way * side);
}

// How much of a soft shadow falls at a place so far outside the edge of what throws it.
fn shaded(away: f32, soft: f32) -> f32 {
    let x = clamp(away / soft * 0.5 + 0.5, 0.0, 1.0);
    return x * x * (3.0 - 2.0 * x);
}
fn grey(c: vec3<f32>) -> f32 { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
// One premultiplied colour laid over another.
fn over(top: vec4<f32>, under: vec4<f32>) -> vec4<f32> { return top + under * (1.0 - top.a); }
fn ink(color: vec3<f32>, cover: f32) -> vec4<f32> { return vec4(clamp(color, vec3(0.0), vec3(1.0)) * cover, cover); }

fn shade(uv: vec2<f32>) -> vec4<f32> { return coat(uv * params.size - params.margin); }
"""

def stands(placed) -> tuple[float, float]:
    """Where on the screen the corner of a thing is: what a lamp that stays while a window is moved is reckoned from.

    A step is told where the layout put its thing, and how that thing itself is
    moved, but not how what holds it is. So the windows here are moved by
    their ``left`` and ``top``, which the layout sees.
    """
    (x, y), (_, _, _, _, across, down) = placed.origin, placed.transform.coefficients
    return x + across, y + down


STATES = "over", "down", "focus", "live", "off", "share", "near"


def laid(program: str, *inputs, margin: float = 0, corners=None, cut: bool = False, **told):
    """A paint step that asks a program for every place of the element's box and ``margin`` units round it.

    The program is given the box (``box``, ``corners``), the states its control
    is in, each from 0 to 1, and whatever else is ``told``: a value, or a
    function of what is placed that is asked again in every picture. ``cut``
    keeps it to the outline of the element.
    """
    source = SHARED + program

    def step(pen, placed):
        width, height = placed.place[2:4]
        states = {name: float(placed.own.get(name) or 0) for name in STATES}
        named = {name: value(placed) if callable(value) else value for name, value in told.items()}
        round_ = corners(placed) if callable(corners) else min(width, height) / 2 if corners is None else corners
        round_ = round_ if isinstance(round_, tuple) else (round_,) * 4
        size = width + 2 * margin, height + 2 * margin
        made = shader(source, *inputs, size=size, margin=float(margin), box=(width, height), corners=round_, **{**states, **named})
        with pen.layer(clip=placed.outline) if cut else nullcontext():
            pen.image(made, -margin, -margin, *size)

    return step
