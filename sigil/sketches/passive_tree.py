"""A passive skill tree in black bronze, gilt by the flame that is carried through it.

It is the skill screen of the game Path of Exile: thirty-nine skills of its
published tree, under names and words of this sketch. No skill of that tree
has a place of its own. It belongs to a group, and has an orbit there and a
slot on the orbit, so everything here is set out by a dividing plate. The
ground is one, scribed about the skill in the middle with the seven orbits and
their slots. Each group is another, its slots drilled and numbered: sixteen to
a turn, which are every thirty degrees and every forty-five. A socket is set
wherever a skill stands, and two that share an orbit are joined by a rope that
keeps to it, as any others are by a straight one.

The points are spent on the longest way to the keystone that is still the
shortest from one of the greater skills. The flame goes along it, and what it
has gone through is gilt and stays warm: a rope with a taken skill at both its
ends all of it, a rope with one a little, and all others are left black. The
only other light is that of a cold window, so the metal near the way is seen by
the way itself. The card tells of the skill the flame came to last, or of the
one under the pointer, with the shortest way there and what it costs. Then the
points are given back, and it is done again.

EDIT THESE FIRST
  passive_tree/tree.json: the groups, the skills by group, orbit and slot, what is joined, and what each skill says.
  SEARCH: the words that a skill is found by, which rings it in green.
  SIZE: how large each kind of socket is. A skill's standing is in its frame, and its state in its metal.
  BEGINS, PACE, GIVEN_BACK, LOOP: when the flame sets out, how fast it goes, and when it goes back.
  BRONZE, GOLD, FLAME, WINDOW: the metal, its gilding, and the two lights.
  ENAMEL: the colour in the well of each skill.
"""

import json
from collections import deque
from math import cos, dist, pi, radians, sin, tau
from pathlib import Path

from sigil import Graphics, Path as Outline, paths, route, shapes, sketch, use_bounds, use_time
from sigil.compositor import shader
from sigil.elements import Shadow, box, canvas, linear_gradient, rule, text
from sigil.signals import Computed, computed, each, signal

WIDTH, HEIGHT = 900, 640
TREE = json.loads((Path(__file__).with_suffix("") / "tree.json").read_text())
UNIT, KEYSTONE = 0.34928, (409.57, 415.24)  # one unit of the tree on the page, and where its first group stands
POINTS = 123  # how many there are to spend
SEARCH, FOUND_BY = "fire", ("Fire", "Burning")

SIZE = {"minor": 10.5, "notable": 18, "mastery": 13, "keystone": 28}
KINDS = list(SIZE)
RIM = 19.5  # from the orbit of a group to the edge of its plate
KEY = {556: "normal", 659: "intermediate", 795: "active"}  # the three states of a rope, and where each is shown
BEGINS, PACE, GIVEN_BACK, LOOP = 0.8, 115, 21.5, 24.0

GROUND, BRONZE, BARE, DARK = "#1f1a17", "#5d4b37", "#b08a56", "#15110f"
SUNK = "#3c3c3c"  # how much of the black is taken off the sunk cells of a plate, where a scribed line is white
GOLD, BONE = "#e6ac4c", "#e3cb98"
FLAME, WINDOW, SEEN = "#ffa04a", "#babbbf", "#8ae682"
STAT, FLAVOUR, ASH = "#8f93f2", "#b4672c", "#857861"
ENAMEL = {"Fire Damage": "#b5381a", "Burning": "#c4611c", "Life": "#a01f2c", "Resistance": "#2f6d6a",
          "Armour": "#6b6f78", "Energy Shield": "#2f58a8", "Elemental Damage": "#7a4a9c", "Cast Speed": "#b98a2e"}
FACE = "Fontin, 'Iowan Old Style', Palatino, serif"

# What stands in the wells of the lesser skills, in a square of 10 about its middle.
SIGNS = {name: Outline.from_svg(line) for name, line in {
    "Fire Damage": "M0-5C1-2.6 3.6-1.4 3.4 1.6A3.4 3.4 0 0 1-3.4 1.6C-3.4 0-2.4-.8-1.9-2.2C-1.2-1.4-.9-.9-.9-.2C0-1.6.4-3.2 0-5Z",
    "Burning": "M-2.8-4C-1.9-2-.6-1.4-.7.6A2 2 0 0 1-4.6.6C-4.6-1.2-2.8-1.8-2.8-4ZM2.6-2.4C3.6-.6 4.9.4 4.6 2.4A2.3 2.3 0 0 1 .1 2.4C.1.6 2.4 0 2.6-2.4Z",
    "Life": "M0 4.4C-2.4 2.2-4.6.6-4.6-1.8A2.4 2.4 0 0 1 0-2.8A2.4 2.4 0 0 1 4.6-1.8C4.6.6 2.4 2.2 0 4.4Z",
    "Resistance": "M0-4.8L4-3.4C4 .6 3 3 0 4.8C-3 3-4 .6-4-3.4Z",
    "Armour": "M-4.4-3.6L0-1.6L4.4-3.6V-.6L0 1.4L-4.4-.6ZM-4.4.8L0 2.8L4.4.8V3L0 5L-4.4 3Z",
    "Energy Shield": "M0-4.6A4.6 4.6 0 1 1 0 4.6A4.6 4.6 0 1 1 0-4.6ZM0-2.9A2.9 2.9 0 1 0 0 2.9A2.9 2.9 0 1 0 0-2.9ZM0-1.3A1.3 1.3 0 1 1 0 1.3A1.3 1.3 0 1 1 0-1.3Z",
    "Elemental Damage": "M0-4.8A2.1 2.1 0 1 1 0-.6A2.1 2.1 0 1 1 0-4.8ZM-2.6-.2A2.1 2.1 0 1 1-2.6 4A2.1 2.1 0 1 1-2.6-.2ZM2.6-.2A2.1 2.1 0 1 1 2.6 4A2.1 2.1 0 1 1 2.6-.2Z",
    "Cast Speed": "M-4.2-4.2L.2 0L-4.2 4.2H-1.6L2.8 0L-1.6-4.2ZM.4-4.2L4.8 0L.4 4.2H2L5.4 0L2-4.2Z",
}.items()}


# Where everything stands. An orbit of sixteen slots is not cut evenly: it has every angle of twelve and of eight.


def bearing(orbit: int, slot: int) -> float:
    """How far round from the top a slot of an orbit is, clockwise."""
    slots = TREE["orbit_slots"][orbit]
    cut = sorted({*range(0, 360, 30), *range(0, 360, 45)}) if slots == 16 else [360 * at / slots for at in range(slots)]
    return radians(cut[slot])


def out_from(middle, orbit, slot, further=0.0):
    angle, reach = bearing(orbit, slot), TREE["orbit_radii"][orbit] * UNIT + further
    return middle[0] + reach * sin(angle), middle[1] - reach * cos(angle)


GROUPS = [(KEYSTONE[0] + x * UNIT, KEYSTONE[1] + y * UNIT) for x, y in TREE["groups"]]
SKILLS = [dict(zip(("group", "orbit", "slot", "kind", "name"), skill)) for skill in TREE["nodes"]]
for skill in SKILLS:
    skill["at"] = out_from(GROUPS[skill["group"]], skill["orbit"], skill["slot"])
PLATES = [(*GROUPS[group], TREE["orbit_radii"][orbit] * UNIT, orbit)
          for group, orbit in sorted({(skill["group"], skill["orbit"]) for skill in SKILLS if skill["orbit"]})]
HUB = GROUPS[4]


class Rope:
    """What joins two skills: a stretch of the orbit they share, or the straight line between them."""

    def __init__(self, one: int, other: int):
        self.ends = one, other
        first, second = SKILLS[one], SKILLS[other]
        self.start, self.end = first["at"], second["at"]
        self.middle, self.radius, self.angle, self.sweep = GROUPS[first["group"]], 0.0, 0.0, 0.0
        self.length = dist(self.start, self.end)
        if first["orbit"] and (first["group"], first["orbit"]) == (second["group"], second["orbit"]):
            self.radius = TREE["orbit_radii"][first["orbit"]] * UNIT
            self.angle = bearing(first["orbit"], first["slot"]) - pi / 2
            turn = bearing(second["orbit"], second["slot"]) - pi / 2 - self.angle
            self.sweep = (turn + pi) % tau - pi  # the shorter way round
            self.length = self.radius * abs(self.sweep)

    def path(self) -> Outline:
        return route.through([self.start, self.end], around=self.middle if self.radius else None)


ROPES = [Rope(*ends) for ends in TREE["links"]]
JOINED = {place: {} for place in range(len(SKILLS))}
for rope in ROPES:
    for one, other in (rope.ends, rope.ends[::-1]):
        JOINED[one][other] = rope


def shortest(starts, goal) -> list[int]:
    """The skills on the way from the nearest of ``starts`` to ``goal``, both among them, by the fewest ropes."""
    came, waiting = dict.fromkeys(starts), deque(starts)
    while waiting and goal not in came:
        here = waiting.popleft()
        for beside in sorted(JOINED[here].keys() - came.keys()):
            came[beside] = here
            waiting.append(beside)
    way = [goal]
    while came[way[-1]] is not None:
        way.append(came[way[-1]])
    return way[::-1]


def of_kind(kind):
    return [place for place, skill in enumerate(SKILLS) if skill["kind"] == kind]


TAKEN = max((shortest([notable], of_kind("keystone")[0]) for notable in of_kind("notable")), key=len)
FOUND = [place for place, skill in enumerate(SKILLS) if any(word in skill["name"] for word in FOUND_BY)]

# How far the flame has gone when it comes to each skill. It goes on from the way up every rope that leaves it.
REACHED = {TAKEN[0]: 0.0}
for one, other in zip(TAKEN, TAKEN[1:]):
    REACHED[other] = REACHED[one] + JOINED[one][other].length
WAY = REACHED[TAKEN[-1]]
for one in TAKEN:
    for other, rope in JOINED[one].items():
        REACHED.setdefault(other, REACHED[one] + rope.length)
FARTHEST = max(REACHED.values())


def flame(time: float) -> float:
    """How far the flame has gone by a time, on past the end while the metal cools, and back as the points are."""
    time %= LOOP
    gone = min(max(time - BEGINS, 0) * PACE, FARTHEST + 500)
    left = min(max((time - GIVEN_BACK) / 1.8, 0), 1)
    return gone * (1 - left * left * (3 - 2 * left))


# What is cut into the metal and what stands out of it.


def cut(pen: Graphics) -> None:
    """The scribing: the ladder of orbits about the middle of the tree, and what is on each plate."""
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(0.7)
    pen.text_style(FACE, 6, letter_spacing=0.7)
    for orbit, (radius, slots) in enumerate(zip(TREE["orbit_radii"], TREE["orbit_slots"])):
        if not orbit:
            continue
        reach = radius * UNIT
        pen.circle(*HUB, reach)
        for slot in range(slots):
            pen.lines([(*out_from(HUB, orbit, slot, -2.5), *out_from(HUB, orbit, slot, 2.5))])
        if orbit > 2:
            round_it = shapes.sector(start=-pi, end=0, inner_radius=1, radius=reach + 6.5, x=HUB[0], y=HUB[1])
            with pen.state():
                pen.fill("white")
                pen.text_on_path(f"ORBIT {orbit}  ·  {radius}  ·  {slots} SLOTS", round_it, "25.8%", text_anchor="middle")
    for x, y, reach, orbit in PLATES:
        plate = shapes.circle(radius=reach + RIM, x=x, y=y)
        with pen.layer(blend_mode="destination-out"):
            pen.fill("white")
            pen.no_stroke()
            pen.path(plate)
        pen.no_stroke()
        pen.fill("white")
        rose(pen, x, y, reach)
        pen.fill("white")
        pen.text_style(FACE, 6.4, font_weight=700, font_variant_numeric="lining-nums")
        pen.text_align("center", "middle")
        for slot in range(TREE["orbit_slots"][orbit]):
            pen.circle(*out_from((x, y), orbit, slot), 1.7)
            with pen.state():
                pen.translate(*out_from((x, y), orbit, slot, 11.3))
                pen.rotate(bearing(orbit, slot))
                pen.text(str(slot), 0, 0)


def rose(pen: Graphics, x: float, y: float, reach: float) -> None:
    """The middle of a plate, struck by compass: circles that all pass through one point, every other cell sunk."""
    for inner, outer, count in ((17, reach - 11, 8),) if reach < 80 else ((17, 60, 12), (64, reach - 11, 24)):
        across = outer / 2
        with pen.layer(clip=paths.subtract(shapes.circle(radius=outer, x=x, y=y), shapes.circle(radius=inner, x=x, y=y)),
                       opacity=0.8):
            pen.fill(SUNK)
            pen.path(paths.exclude(*(shapes.circle(radius=across, x=x + across * sin(tau * at / count),
                                                   y=y - across * cos(tau * at / count)) for at in range(count))))


def raised(pen: Graphics) -> None:
    """The title, and the sign in the well of every lesser skill."""
    pen.no_stroke()
    pen.fill("white")
    pen.text_style(FACE, 27, letter_spacing=3.4, font_variant_caps="small-caps")
    pen.text("Emberwood Reach", 38, 58)
    for skill in SKILLS:
        if skill["kind"] == "minor":
            pen.path(SIGNS[skill["name"]].transformed((1.05, 0, 0, 1.05, *skill["at"])))


# Every form in the metal, by how high it stands. `input0` is what is cut into it, `input1` what stands out. The heights
# that `sigil.surface` makes follow from the outline of a drawing, the same all along its edge. The strands of a rope,
# its beads and the leaves of a socket are forms by a rule of their own along the thing, so the rules are written out.
FORMS = """
struct Form { high: f32, cold: vec3<f32>, gilt: f32, warm: f32, reached: f32 }

const HALF: f32 = 4.1;   // of a rope's width
const PITCH: f32 = 5.6;  // from one strand of it to the next
const STEEP: f32 = 2.4;

fn over(under: Form, high: f32, cold: vec3<f32>, state: f32, reached: f32) -> Form {
    if high <= under.high { return under; }
    return Form(high, cold, step(1.5, state), step(0.5, state) * step(state, 1.5), reached);
}
fn torus(at: f32, middle: f32, half: f32) -> f32 {
    let off = (at - middle) / half;
    return sqrt(max(1.0 - off * off, 0.0));
}
// A ring of metal laid on what is there, standing on a foot so high.
fn ring(under: Form, at: f32, middle: f32, half: f32, foot: f32, high: f32, cold: vec3<f32>, state: vec4<f32>) -> Form {
    if abs(at - middle) >= half { return under; }
    return over(under, foot + high * torus(at, middle, half), cold, state.y, state.x);
}
fn step_down(at: f32, edge: f32, wide: f32) -> f32 { return 1.0 - smoothstep(edge - wide, edge, at); }

// A star of so many points, cut to a ridge along every one, as high as 1 in its middle. Its first point is upright.
fn star(q: vec2<f32>, points: f32, tip: f32, notch: f32) -> f32 {
    let share = 6.2831853 / points;
    let round = atan2(q.x, -q.y);
    let turn = abs(round - share * floor(round / share + 0.5));
    let at = vec2<f32>(cos(turn), sin(turn)) * length(q);
    let low = notch * vec2<f32>(cos(share / 2.0), sin(share / 2.0));
    let across = normalize(vec2<f32>(low.y, tip - low.x));
    return 1.0 - dot(at, across) / (tip * across.x);
}
fn octagon(q: vec2<f32>) -> f32 {
    let a = abs(q);
    return max(max(a.x, a.y), (a.x + a.y) * 0.70710678);
}

// Turned on a lathe, a face keeps the fine rings of the tool.
fn turned(at: f32, seed: f32) -> f32 { return 0.16 * chance(vec2<f32>(floor(at * 1.9), seed)); }

fn plate(p: vec2<f32>, under: Form, one: vec4<f32>, seed: f32) -> Form {
    let at = length(p - one.xy);
    let edge = one.z + params.rim;
    if at > edge { return under; }
    let cut_here = sample(input0, p / params.size);
    var high = 4.0 * sqrt(clamp((edge - at) / 2.4, 0.0, 1.0));
    high += 1.1 * torus(at, edge - 2.2, 1.1) - 0.8 * torus(at, edge - 3.9, 0.5);          // the moulding at the rim
    high += 0.9 * torus(at, one.z - 9.0, 1.2) - 0.7 * torus(at, one.z - 10.8, 0.6);       // and inside the orbit
    high -= 1.5 * torus(at, one.z, 6.4);                                                 // the channel of the orbit
    high += 1.3 * torus(at, 16.0, 1.6);
    // What is cut right through the black is filled again with bare metal, flush. What is cut half way lies lower.
    high += turned(at, seed) - 1.8 * cut_here.a * (1.0 - cut_here.r);
    return over(under, high, mix(params.bronze.rgb * 0.58, params.bare.rgb, 0.95 * cut_here.r), 0.0, 0.0);
}

fn rope(p: vec2<f32>, under: Form, row: i32) -> Form {
    let ends = params.ropes[row];
    let bow = params.ropes[row + 1];
    let long = params.ropes[row + 2];
    let state = params.ropes[row + 3];
    var along = 0.0;
    var across = 0.0;
    if bow.z > 0.0 {
        let q = p - bow.xy;
        across = length(q) - bow.z;
        if abs(across) > 6.0 { return under; }
        let turn = (atan2(q.y, q.x) - bow.w) * sign(long.x);
        along = (turn - 6.2831853 * floor(turn / 6.2831853)) * bow.z;
    } else {
        let way = normalize(ends.zw - ends.xy);
        along = dot(p - ends.xy, way);
        across = dot(p - ends.xy, vec2<f32>(-way.y, way.x));
    }
    if abs(across) > 6.0 || along < 0.0 || along > long.y { return under; }
    let end = min(along - long.z, long.y - along - long.w);
    var high = 0.0;
    if end < 7.5 {
        // It ends in a plain bar with two beads round it, let into the socket.
        let bead = max(torus(end, 7.0, 1.0), torus(end, 3.6, 0.9));
        high = (3.7 + 1.5 * bead) * torus(across, 0.0, 3.9 + 1.4 * bead);
    } else {
        let off = across / HALF;
        if abs(off) >= 1.0 { return under; }
        let lay = fract(along / PITCH + 0.62 * asin(off)) * 2.0 - 1.0;
        high = HALF * sqrt(1.0 - off * off) * (0.66 + 0.42 * sqrt(1.0 - lay * lay));
    }
    if high <= 0.0 { return under; }
    return over(under, 3.4 + high, params.bronze.rgb, state.z, mix(state.x, state.y, clamp(along / long.y, 0.0, 1.0)));
}

fn socket(p: vec2<f32>, under: Form, row: i32) -> Form {
    let one = params.skills[row];
    let state = params.skills[row + 1];
    let enamel = params.enamel[row / 2].rgb;
    let q = p - one.xy;
    let at = length(q);
    if at > one.z + 9.0 { return under; }
    let round = atan2(q.x, -q.y);
    let metal = params.bronze.rgb * 1.12;
    let well = params.dark.rgb;
    var form = under;
    if one.w < 0.5 {
        // A collet, with enamel in it and the sign of the skill left standing in the metal.
        form = ring(form, at, 8.7, 1.9, 5.0, 4.4, metal, state);
        form = over(form, 5.6 * step_down(at, one.z + 1.2, 1.2), metal * 0.8, state.y, state.x);
        if at < 7.2 {
            form = Form(4.0 + 0.030 * at * at, enamel * 0.42, 0.0, 0.0, state.x);
            let sign = sample(input1, p / params.size).a;
            if sign > 0.02 { form = over(form, 4.0 + 2.0 * sign, metal, state.y * step(0.4, sign), state.x); }
        }
    } else if one.w < 1.5 {
        // Eight leaves round two rings, a row of pearls between them, and a star of four in the well.
        let leaf = pow(abs(cos(round * 4.0)), 9.0);
        let reach = one.z + 6.2 * leaf;
        if at < reach { form = over(form, 5.0 + 3.0 * sqrt(clamp((reach - at) / 5.0, 0.0, 1.0)), metal, state.y, state.x); }
        form = ring(form, at, 15.6, 2.2, 6.0, 5.0, metal, state);
        if at < 13.6 { form = Form(5.0, well, 0.0, 0.0, state.x); }
        let share = 6.2831853 / 24.0;
        let pearl = length(vec2<f32>(at - 12.4, (round - share * floor(round / share + 0.5)) * 12.4)) / 1.45;
        if pearl < 1.0 { form = over(form, 5.0 + 2.4 * sqrt(1.0 - pearl * pearl), metal, state.y, state.x); }
        form = ring(form, at, 9.9, 1.2, 5.0, 3.4, metal, state);
        let cut_star = star(q, 4.0, 8.6, 3.0);
        if cut_star > 0.0 { form = over(form, 5.0 + 4.0 * cut_star, metal, state.y, state.x); }
    } else if one.w < 2.5 {
        // A lozenge, and an ember set in it, cut to four faces.
        let square = abs(q.x) + abs(q.y);
        form = ring(form, square, 11.8, 2.7, 5.0, 4.6, metal, state);
        if square < 9.2 { form = Form(4.0, well, 0.0, 0.0, state.x); }
        if square < 7.2 { form = over(form, 4.2 + 0.62 * (7.2 - square), params.flame.rgb * 0.26, 0.0, 0.0); }
    } else {
        // The keystone: an octagon in three steps, a leaf at each corner and two darts to each side, over a deep well.
        let side = octagon(q);
        let corner = pow(abs(cos((round - 0.39269908) * 4.0)), 22.0);
        let dart = pow(abs(sin(round * 8.0)), 16.0);
        let reach = 27.0 + 7.6 * corner;
        if at < reach { form = over(form, 4.0 + 4.6 * sqrt(clamp((reach - at) / 7.0, 0.0, 1.0)), metal, state.y, state.x); }
        if at < 32.5 && dart > 0.35 && corner < 0.4 { form = over(form, 5.2 * dart, metal, state.y, state.x); }
        form = ring(form, side, 23.6, 2.5, 7.0, 5.4, metal, state);
        if side < 21.4 {
            let fluted = 9.0 - 0.6 * (21.4 - side) + 0.9 * abs(sin(round * 16.0));
            form = over(Form(0.0, well, 0.0, 0.0, 0.0), fluted, metal, state.y, state.x);
        }
        if side < 16.6 { form = Form(3.4, well, 0.0, 0.0, state.x); }
        form = ring(form, side, 16.6, 1.3, 3.4, 3.0, metal, state);
        let cut_star = star(q, 6.0, 14.6, 6.0);
        if cut_star > 0.0 { form = over(form, 3.4 + 7.0 * cut_star, metal, state.y, state.x); }
    }
    return form;
}

fn forged(p: vec2<f32>) -> Form {
    let from_hub = length(p - params.hub);
    let scribed = sample(input0, p / params.size).a;
    let bared = mix(params.ground.rgb, params.bare.rgb, 0.45 * scribed);
    var form = Form(0.3 * turned(from_hub, 3.0) - 0.6 * scribed, bared, 0.0, 0.0, 0.0);
    for (var row = 0; row < i32(params.plates_count); row++) { form = plate(p, form, params.plates[row], f32(row)); }
    let letters = sample(input1, p / params.size).a;
    if letters > 0.02 && p.y < 80.0 && p.x < 400.0 { form = over(form, 2.4 * letters, params.bone.rgb * 1.12, 0.0, 0.0); }
    for (var row = 0; row < i32(params.ropes_count); row += 4) { form = rope(p, form, row); }
    for (var row = 0; row < i32(params.skills_count); row += 2) { form = socket(p, form, row); }
    return form;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    if params.wanted < 0.5 {
        // Which way the metal leans there, and how high it stands.
        let here = forged(p).high;
        let lean = vec2<f32>(forged(p + vec2<f32>(0.4, 0.0)).high - forged(p - vec2<f32>(0.4, 0.0)).high,
                             forged(p + vec2<f32>(0.0, 0.4)).high - forged(p - vec2<f32>(0.0, 0.4)).high) / 0.8;
        return vec4<f32>(clamp(lean / STEEP, vec2<f32>(-1.0), vec2<f32>(1.0)) * 0.5 + 0.5, (here + 2.0) / 20.0, 1.0);
    }
    var sum = vec3<f32>(0.0);
    for (var part = 0; part < 4; part++) {
        let form = forged(p + (vec2<f32>(f32(part % 2), f32(part / 2)) - 0.5) * 0.25);
        if params.wanted < 1.5 { sum += form.cold; }
        else { sum += vec3<f32>(form.reached / params.farthest * max(form.gilt, form.warm), form.gilt, form.warm); }
    }
    return vec4<f32>(sum / 4.0, 1.0);
}
"""

# The metal under its lights. `input0` is how it leans and stands, `input1` its colour cold, `input2` what of it takes the
# gilding and how far the flame has gone when it does, and the last two are blurs of the third and the first. It is lit
# here and not in a world, since what the flame has come to is for each place on a rope to say, in the metal and its light.
LIGHT = """
const STEEP: f32 = 2.4;

fn lean_at(uv: vec2<f32>) -> vec2<f32> { return (sample(input0, uv).rg - 0.5) * 2.0 * STEEP; }

// The crown that turns about the skill the card tells of: a wire bent to twelve points.
fn crown(p: vec2<f32>) -> f32 {
    let q = p - params.crown.xy;
    let share = 6.2831853 / 12.0;
    let round = atan2(q.x, -q.y) - params.crown.w;
    let turn = abs(round - share * floor(round / share + 0.5));
    let at = vec2<f32>(cos(turn), sin(turn)) * length(q);
    let tip = params.crown.z;
    let low = tip * 0.84 * vec2<f32>(cos(share / 2.0), sin(share / 2.0));
    let across = normalize(vec2<f32>(low.y, tip - low.x));
    let off = (dot(at, across) - tip * across.x) / 1.15;
    return 1.15 * sqrt(max(1.0 - off * off, 0.0));
}

// The room as gilding mirrors it to an eye overhead: a tall window to the upper left, its light on the far wall, and dark.
fn room(normal: vec3<f32>) -> f32 {
    let looks = 2.0 * normal.z * normal.xy;
    let to_window = dot(looks, vec2<f32>(-0.643, -0.766));
    let beside = dot(looks, vec2<f32>(-0.766, 0.643));
    let pane = smoothstep(0.15, 0.6, to_window) * (1.0 - smoothstep(0.85, 1.05, to_window))
        * (1.0 - smoothstep(0.35, 0.8, abs(beside)));
    return pane + 0.16 * smoothstep(0.3, 0.8, -to_window) + 0.05;
}

// What a lamp gives a place: how much falls on it, and how much is thrown back to the eye overhead.
fn lamp(p: vec2<f32>, high: f32, normal: vec3<f32>, at: vec3<f32>, reach: f32, gloss: f32) -> vec2<f32> {
    let off = vec3<f32>(at.xy - p, at.z - high);
    let far = length(off);
    let toward = off / far;
    let fades = 1.0 / (1.0 + (far * far) / (reach * reach));
    let half_way = normalize(toward + vec3<f32>(0.0, 0.0, 1.0));
    return vec2<f32>(max(dot(normal, toward), 0.0), pow(max(dot(normal, half_way), 0.0), gloss)) * fades * fades;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let stands = sample(input0, uv);
    var lean = (stands.rg - 0.5) * 2.0 * STEEP;
    let high = stands.b * 20.0 - 2.0;
    var cold = pow(sample(input1, uv).rgb, vec3<f32>(2.2));
    let takes = sample(input2, uv);
    let near = sample(input3, uv);
    let around = sample(input4, uv).b * 20.0 - 2.0;

    let own = takes.r / max(takes.g + takes.b, 0.001) * params.farthest;
    // The key at the foot shows the three states at any time, so for it the flame has long gone by.
    let gone = select(params.gone, params.farthest + 500.0, p.y > 600.0 && p.x > 550.0);
    let age = gone - own;
    let come = smoothstep(0.0, 26.0, age);
    // Gilding wears through to the bronze where it stands proudest, and lies thin here and there.
    let rubbed = smoothstep(0.60, 0.78, noise(p * 0.55) * 0.6 + noise(p * 1.7 + 9.0) * 0.4) * smoothstep(1.0, 4.0, high - around);
    var gilt = come * (takes.g * (1.0 - 0.65 * rubbed) + takes.b * 0.30);
    let hot = (takes.g + 0.4 * takes.b) * come * exp(-max(age - 26.0, 0.0) / 60.0);

    var crowned = 0.0;
    if distance(p, params.crown.xy) < params.crown.z + 2.0 {
        let wire = crown(p);
        crowned = smoothstep(0.0, 0.5, wire);
        let bends = vec2<f32>(crown(p + vec2<f32>(0.3, 0.0)) - crown(p - vec2<f32>(0.3, 0.0)),
                              crown(p + vec2<f32>(0.0, 0.3)) - crown(p - vec2<f32>(0.0, 0.3))) / 0.6;
        lean = mix(lean, clamp(bends, vec2<f32>(-STEEP), vec2<f32>(STEEP)), crowned);
        gilt = mix(gilt, params.crowned, crowned);
    }
    let normal = normalize(vec3<f32>(-lean, 1.0));
    let gold = pow(params.gold.rgb, vec3<f32>(2.2));
    let face = mix(cold, gold * 0.32, gilt);
    let gloss = mix(26.0, 34.0, gilt);
    // Metal throws back more than it takes in, and black bronze a cold skin of light over that.
    let shine = mix(mix(vec3<f32>(0.10), cold * 2.0, 0.6), gold * 1.5, gilt);

    // A foot is dark where something stands over it.
    let sunk = 1.0 - 0.62 * smoothstep(0.2, 3.4, around - high) * (1.0 - crowned);
    // And whatever stands between a place and the window keeps its light from it.
    var shade_of = 0.0;
    for (var step = 1; step < 9; step++) {
        let far = f32(step) * 1.5;
        let there = sample(input0, uv - vec2<f32>(0.643, 0.766) * far / params.size).b * 20.0 - 2.0;
        shade_of = max(shade_of, smoothstep(0.0, 1.6, there - high - far * 0.72));
    }
    shade_of = max(shade_of, 0.8 * smoothstep(0.1, 0.9, crown(p - vec2<f32>(3.8, 4.6))) * (1.0 - crowned));
    let open = 1.0 - 0.75 * shade_of * (1.0 - crowned);

    // The window: high, to the left, and cold.
    let from_window = normalize(vec3<f32>(-0.52, -0.62, 0.58));
    let window = pow(params.window.rgb, vec3<f32>(2.2));
    let falls = 1.12 - 0.62 * length((uv - vec2<f32>(0.42, 0.40)) * vec2<f32>(1.1, 0.9));
    let glance = max(dot(normal, normalize(from_window + vec3<f32>(0.0, 0.0, 1.0))), 0.0);
    var light = window * falls * (face * (0.34 + 1.35 * open * max(dot(normal, from_window), 0.0))
        + shine * 1.6 * open * mix(pow(glance, 16.0), room(normal), gilt));

    // The flame: a lamp in every skill that is taken, one in what goes along the way, and one let loose on the widest orbit.
    let fire = pow(params.flame.rgb, vec3<f32>(2.2));
    var burns = vec3<f32>(0.0);
    for (var row = 0; row < i32(params.lamps_count); row++) {
        let one = params.lamps[row];
        let gives = lamp(p, high, normal, vec3<f32>(one.xy, 24.0), 70.0, gloss);
        light += fire * one.w * (face * 3.0 * gives.x + shine * 3.4 * gives.y);
        // Its own well is lit from within, the enamel with it.
        let off = distance(p, one.xy) / one.z;
        burns += (cold * 9.0 + fire * 0.012) * one.w * exp(-pow(off, 6.0) * 1.5) * (1.0 - takes.g);
        burns += fire * 0.04 * one.w * exp(-pow(off * 0.55, 2.0));
    }
    for (var row = 0; row < i32(params.found_count); row++) {
        let one = params.found[row];
        let far = distance(p, one.xy) - one.z;
        let green = pow(params.seen.rgb, vec3<f32>(2.2)) * params.searching;
        let ring = lamp(p, high, normal, vec3<f32>(one.xy + normalize(p - one.xy + 0.001) * one.z, 7.0), 9.0, gloss);
        light += green * (face * 1.6 * ring.x + shine * 1.6 * ring.y);
        burns += green * (0.95 * exp(-far * far / 0.45) + 0.10 * exp(-abs(far) / 2.6));
    }

    // What is hot gives light, and what is gilt goes on giving a little.
    let about = max(near.g + near.b, 0.001);
    let halo = near.g / about * smoothstep(0.0, 40.0, gone - near.r / about * params.farthest);
    burns += fire * (1.9 * hot * hot + 0.03 * takes.g * come + 0.13 * near.g * halo * (1.0 - 0.8 * takes.g));
    let white_hot = fire + vec3<f32>(0.5, 0.33, 0.14);
    burns += white_hot * takes.g * come * 1.5 * exp(-pow((params.packet - own) / 20.0, 2.0));

    // The spark on the orbit, and the tail it draws.
    let q = p - params.orbit.xy;
    let behind = fract((params.spark - atan2(q.y, q.x)) / 6.2831853);
    let track = length(q) - params.orbit.z;
    let tail = exp(-behind * 11.0) * smoothstep(1.0, 0.985, behind);
    // It runs in the channel, under every socket that it comes to.
    var under = 1.0;
    for (var row = 0; row < i32(params.passes_count); row++) {
        under *= smoothstep(params.passes[row].z - 1.0, params.passes[row].z + 1.0, distance(p, params.passes[row].xy));
    }
    let head = distance(p, params.orbit.xy + params.orbit.z * vec2<f32>(cos(params.spark), sin(params.spark)));
    burns += mix(fire, white_hot, tail) * under * tail * (1.1 * exp(-track * track / 3.0) + 0.14 * exp(-abs(track) / 5.0));
    burns += white_hot * under * (1.6 * exp(-head * head / 7.0) + 0.16 * exp(-head / 7.0));

    // The eye takes in only so much. What is brighter keeps its colour until it is brighter still.
    let all = (light * sunk + burns) * 1.35;
    let most = max(all.r, max(all.g, all.b)) + 0.0001;
    let kept = all / most * (1.0 - exp(-most));
    let color = mix(kept, 1.0 - exp(-all), 0.6);
    return vec4<f32>(pow(color, vec3<f32>(1.0 / 2.2)), 1.0);
}
"""

SHEET = [
    rule(".page", font_family=FACE, color=ASH, font_size=11),
    rule(".caps", font_variant_caps="all-small-caps", letter_spacing=1.6),
    rule(".search", position="absolute", left=38, top=92, flex_direction="row", align_items="center", gap=9, padding="3px 10px",
         background="#0b0908b0", border=(1, "solid", "#8ae68266")),
    rule(".card", position="absolute", left=34, bottom=20, width=268, padding="10px 12px 12px",
         align_items="center", background="#0b0908e8", border=(1, "solid", "#7d6640"), outline=(1, "solid", "#0b0908"),
         box_shadow=[Shadow(0, 6, 18, color="#000000cc"), Shadow(0, 0, 0, 3, "#4a3c26", inset=True)]),
    rule(".name", font_variant_caps="small-caps", font_size=20, letter_spacing=1.6, color="#ffc970"),
    rule(".stat", font_size=12, color=STAT, line_height=1.35, text_align="center"),
    rule(".flavour", font_size=12, font_style="italic", color=FLAVOUR, margin="5px 0 0"),
]


def metalwork(cutting: Graphics, standing: Graphics):
    """The tree in cold metal: how it leans and stands, its colour, and what of it the flame will gild."""
    ends = {place: SIZE[skill["kind"]] for place, skill in enumerate(SKILLS)}
    ropes = []
    for rope in ROPES:
        one, other = rope.ends
        taken = (one in TAKEN) + (other in TAKEN)
        ropes += [(*rope.start, *rope.end), (*rope.middle, rope.radius, rope.angle),
                  (rope.sweep, rope.length, ends[one], ends[other]),
                  (REACHED.get(one, 0) if taken else 0, REACHED.get(other, 0) if taken else 0, taken, 0)]
    for state, left in enumerate(KEY):  # the key at the foot, each a length of the rope itself
        ropes += [(left, 606, left + 44, 606), (0, 0, 0, 0), (0, 44, -8, -8), (0, 0, state, 0)]
    skills = []
    for place, skill in enumerate(SKILLS):
        state = 2 if place in TAKEN else 1 if place in REACHED else 0
        skills += [(*skill["at"], SIZE[skill["kind"]], KINDS.index(skill["kind"])), (REACHED.get(place, 0), state, 0, 0)]
    enamel = [ENAMEL.get(skill["name"], DARK) for skill in SKILLS]
    return [shader(FORMS, cutting, standing, size=(WIDTH, HEIGHT), wanted=wanted, rim=RIM, hub=HUB, plates=PLATES, ropes=ropes,
                   skills=skills, enamel=enamel, farthest=FARTHEST, ground=GROUND, bronze=BRONZE, bare=BARE, dark=DARK, bone=BONE,
                   flame=FLAME) for wanted in range(3)]


def card(shown: Computed[int], spent: Computed[int]):
    """What is said of a skill: its name, what it is, a line for all that it changes, and for a keystone a saying."""
    def of(place):
        skill = SKILLS[place]
        said = TREE["texts"].get(skill["name"], {})
        return {**skill, "stats": said.get("stats", []), "flavour": [said["flavour"]] if "flavour" in said else []}

    def needs():
        more = len(shortest(TAKEN[:max(spent(), 1)], shown())) - 1
        kind = {"minor": "skill"}.get(of(shown())["kind"], of(shown())["kind"])
        return f"{kind}, {more} more point{'s' * (more > 1)}" if more else kind

    return box(
        text(computed(lambda: of(shown())["name"].title()), classes="name"),
        text(computed(needs), classes="caps"),
        box(height=1, margin="8px 0 9px", align_self="stretch",
            background=linear_gradient("90deg", "transparent", "#a98a55", "transparent")),
        each(computed(lambda: of(shown())["stats"]), lambda line: text(line, classes="stat")),
        each(computed(lambda: of(shown())["flavour"]), lambda line: text(line, classes="flavour")),
        classes="card")


@sketch(size=(WIDTH, HEIGHT), capture_at=8.6, pixel_ratio=2, tags=("Geometry/Diagrams", "Interfaces/Game"))
def passive_tree():
    time = use_time()
    hovered = signal(None)
    cutting, standing = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
    cut(cutting)
    raised(standing)
    leaning, cold, taking = metalwork(cutting, standing)
    halo, about = taking.blurred(5), leaning.blurred(2.2)
    widest = max(PLATES, key=lambda plate: plate[2])
    passes = [(*skill["at"], SIZE[skill["kind"]]) for skill in SKILLS if skill["orbit"] and GROUPS[skill["group"]] == widest[:2]]

    def taken():
        gone = flame(time())
        return [place for place in TAKEN if gone > REACHED[place] + 4]

    def told():
        """The skill the card tells of: the one under the pointer, or else the last the flame came to."""
        return hovered() if hovered() is not None else (taken() or TAKEN)[-1 if taken() else 0]

    spent, shown = computed(lambda: len(taken())), computed(told)

    def lit():
        now, gone = time(), flame(time())
        lamps = []
        for place in TAKEN:
            skill = SKILLS[place]
            on = min(max((gone - REACHED[place]) / 30, 0), 1)
            waver = 1 + 0.07 * sin(now * 7.3 + place * 2) * sin(now * 4.1 + place)
            size = SIZE[skill["kind"]]
            lamps.append((*skill["at"], size * 0.68, on * waver * (0.6 + size / 80)))
        rides = (now % 2.8 - 1.1) / 1.1 * (WAY + 80) - 40 if gone > WAY else -200
        at, size = SKILLS[shown()]["at"], SIZE[SKILLS[shown()]["kind"]]
        return shader(LIGHT, leaning, cold, taking, halo, about, size=(WIDTH, HEIGHT), gone=gone, farthest=FARTHEST,
                      lamps=lamps, found=[(*SKILLS[place]["at"], SIZE[SKILLS[place]["kind"]] + 6) for place in FOUND],
                      searching=0.35 + 0.65 * (0.5 + 0.5 * sin(now * 3)), packet=rides, orbit=(*widest[:3], 0),
                      spark=now * pi % tau, passes=passes, crown=(*at, size * 1.1 + 14, radians(now * 22 % 360)),
                      crowned=1.0 if shown() in taken() else 0.45,
                      gold=GOLD, flame=FLAME, window=WINDOW, seen=SEEN)

    skills = [box(position="absolute", left=skill["at"][0] - SIZE[skill["kind"]], top=skill["at"][1] - SIZE[skill["kind"]],
                  width=2 * SIZE[skill["kind"]], height=2 * SIZE[skill["kind"]], border_radius="50%",
                  on_pointer_enter=lambda place=place: hovered.set(place), on_pointer_leave=lambda: hovered.set(None))
              for place, skill in enumerate(SKILLS)]
    tale = card(shown, spent)
    held = use_bounds(tale)

    def leads(pen: Graphics):
        """The line from the card to what it tells of, and the ropes that are still to be taken to come there."""
        (x, y), size = SKILLS[shown()]["at"], SIZE[SKILLS[shown()]["kind"]] * 1.1 + 15
        corner = held().x + held().width, held().y + 26
        far = dist((x, y), corner)
        pen.no_fill()
        pen.stroke("#c9a96a80")
        if held().width and far > size:
            pen.line(*corner, x + (corner[0] - x) * size / far, y + (corner[1] - y) * size / far)
        way = shortest(taken() or TAKEN[:1], shown())
        pen.stroke([("#ffe3a6", 1.2), ("#ffb45a66", 5)])
        for one, other in zip(way, way[1:]):
            pen.path(JOINED[one][other].path())

    return box(
        box(position="absolute", inset=0, background=computed(lit)),
        text("passive cluster — real orbit geometry, four frames, three states", position="absolute", left=39, top=66,
             font_size=10.8),
        box(text("search", classes="caps"), text(SEARCH, color=SEEN, font_size=13), text(f"{len(FOUND)} matched", classes="caps"),
            classes="search"),
        box(text(spent, f" / {POINTS}", font_size=23, color=BONE, letter_spacing=1), text("passive points"),
            position="absolute", top=24, right=22, align_items="flex-end"),
        *(text(state, position="absolute", left=left + 52, top=599) for left, state in KEY.items()),
        canvas(leads, position="absolute", inset=0, pointer_events="none"), tale, *skills, classes="page", stylesheet=SHEET)
