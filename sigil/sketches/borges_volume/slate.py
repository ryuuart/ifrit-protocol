"""The desk: a slab of slate that slopes toward the reader, what is chalked on it, and the title that is cut in it.

Slate splits along one plane, for the mud it was once lay down so, and is then rubbed flat with sand and water: hence faint bands
where one year's mud was not another's, a few places that lay too deep for the rubbing, and fine scratches in bows about the elbow
of whoever rubbed. Whatever has been drawn over it since has left a pale line, straight, at any slant, over all the others. It has
served for sums. A sum is wiped off with a sleeve, which leaves the chalk in bows too. Chalk takes only on what stands up.
"""

from math import degrees, pi

import numpy as np
from borges_library.numbering import BOOKS, COLUMNS, FREE, LETTERS, LINES, SHELVES, SIDES, grouped

from sigil import Graphics, Path, color, fills, masks
from sigil.compositor import shader
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import cuboid, group, material, plane, texture

from .lying import LEAVES, along_leaf
from .pages import QUIRE
from .strip import count

LEFT, FAR, RIGHT, NEAR = -72, -46, 72, 26.3                  # the slab, in centimetres from the middle of the book
CHALK, RED = "#e9e6da", "#e8765a"
HAND = "Hoefler Text"
#: The stone stands up where this is over about a half: the same for what is chalked and for the slab under it.
TOOTH = dict(type="fractalNoise", base_frequency=1.3, num_octaves=2, seed=4)

STONE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p); let f = fract(p); let u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
fn cloud(p: vec2<f32>) -> f32 {
    var sum = 0.0; var part = 0.5; var at = p;
    for (var turn = 0; turn < 5; turn++) { sum += part * noise(at); at = mat2x2(1.6, 1.2, -1.2, 1.6) * at + 17.3; part *= 0.5; }
    return sum / 0.97;
}
// Scratches round an elbow: long along the bow, a hair across it. Each has its own depth, and most of the bow has none.
fn bows(at: vec2<f32>, elbow: vec2<f32>, fine: f32, few: f32) -> f32 {
    let away = at - elbow;
    let along = atan2(away.y, away.x) * length(away);
    let across = length(away) + 0.35 * noise(vec2(along * 0.05, 3.0));
    let lane = floor(across * fine);
    let part = noise(vec2(along * (0.10 + 0.25 * hash(vec2(lane, few))) + 91.0 * hash(vec2(lane, 7.0)), lane * 1.7));
    let there = smoothstep(few, few + 0.12, part * (0.55 + 0.45 * hash(vec2(lane, 3.0))));
    return there * (1.0 - abs(fract(across * fine) * 2.0 - 1.0));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = params.corner + uv * params.size;
    // Along the bands, which cross the slab at a slant.
    let bed = vec2(0.92 * at.x + 0.39 * at.y, -0.39 * at.x + 0.92 * at.y);
    let bands = cloud(bed * vec2(0.012, 0.11)) - 0.5;
    let layer = cloud(bed * vec2(0.05, 0.42) + 31.0) - 0.5;
    let grain = 0.6 * noise(at * 9.0) + 0.4 * noise(at * 17.0 + 3.0) - 0.5;
    let mica = smoothstep(0.90, 1.0, noise(at * 16.0 + 5.0));
    // Where a layer lay deeper than the rubbing went, its edge is a step.
    let deep = cloud(bed * vec2(0.035, 0.12) + 71.0);
    let flaw = smoothstep(0.655, 0.675, deep + 0.05 * (cloud(at * 1.3) - 0.5));
    let rubbed = 0.55 * bows(at, vec2(58.0, 70.0), 17.0, 0.50) + 0.45 * bows(at, vec2(-66.0, 62.0), 14.0, 0.56);
    let facts = sample(input0, uv);
    let drawn = facts.g * (0.45 + 0.9 * noise(at * 3.0));
    if params.answers == 1.0 {
        let up = 0.66 + 0.10 * layer - 0.34 * flaw + 0.05 * grain * (1.0 + 4.0 * flaw) - 0.10 * rubbed - 0.42 * min(drawn, 1.0);
        return vec4(vec3(clamp(up, 0.0, 1.0)), 1.0);
    }
    // A sleeve goes to and fro in bows, and presses more in some than in others.
    let away = at - vec2(34.0, 62.0);
    let bow = length(away) + 1.3 * (cloud(at * 0.09) - 0.5);
    let wiped = cloud(vec2(bow * 1.15, atan2(away.y, away.x) * 3.2) + 11.0) * cloud(vec2(bow * 0.35, atan2(away.y, away.x) * 2.0) + 53.0);
    let where_sums_were = smoothstep(0.20, 0.62, cloud(at * vec2(0.028, 0.04) + 7.0));
    let old = facts.r;
    let dust = clamp(0.62 * wiped * where_sums_were + 0.55 * old * (0.35 + 1.3 * wiped), 0.0, 1.0) * (1.0 - 0.7 * smoothstep(-0.1, 0.35, grain)) + 0.75 * min(drawn, 1.0);
    if params.answers == 3.0 {
        return vec4(vec3(clamp(0.50 + 0.25 * grain + 0.10 * layer + 0.25 * flaw + 0.5 * dust - 0.25 * mica, 0.12, 1.0)), 1.0);
    }
    var color = mix(vec3(0.118, 0.145, 0.160), vec3(0.208, 0.232, 0.240), 0.5 + 1.5 * bands + 0.7 * layer);
    // Iron in the mud has rusted where water got at it, from the edges in.
    let edge = min(min(at.x - params.corner.x, params.corner.x + params.size.x - at.x), min(at.y - params.corner.y, params.corner.y + params.size.y - at.y));
    color = mix(color, vec3(0.215, 0.165, 0.115), 0.55 * smoothstep(0.62, 0.86, cloud(at * 0.16 + 5.0) + 0.30 * exp(-edge * 0.25)));
    color *= 1.0 + 0.30 * grain - 0.16 * flaw + 0.10 * rubbed;
    color += vec3(0.16, 0.17, 0.17) * mica;
    color = mix(color, vec3(0.80, 0.81, 0.78), 0.42 * dust);
    return vec4(clamp(color, vec3(0.0), vec3(1.0)), 1.0);
}
"""


def used():
    """What was done to the slab before today: in red the sums that were wiped off it, of how many books a room has and how many
    letters those have between them, and in green what was scratched."""
    pen = Graphics((RIGHT - LEFT) * 10, (NEAR - FAR) * 10)
    pen.no_stroke()
    pen.fill("black")
    pen.rect(0, 0, pen.width, pen.height)
    chance = np.random.default_rng(11)
    many = 1100
    start, turn = chance.uniform((0, 0), (pen.width, pen.height), (many, 2)), chance.normal(-0.35, 0.75, many)
    long, bend = np.minimum(chance.pareto(1.1, many) * 16 + 5, 420), chance.normal(0, 0.10, many)
    scratches = np.array([[(x + run * long[k] * np.cos(turn[k] + bend[k] * run), y + run * long[k] * np.sin(turn[k] + bend[k] * run)) for run in np.linspace(0, 1, 7)] for k, (x, y) in enumerate(start)])
    pen.no_fill()
    for places, deep in zip(scratches, chance.beta(1.3, 3.2, many), strict=True):
        pen.stroke((0, float(deep), 0))
        pen.stroke_width(0.12 + 0.34 * float(deep))
        pen.path(Path.polygon(places, closed=False))
    pen.no_stroke()
    chips = chance.uniform((0, 0), (pen.width, pen.height), (520, 2))
    pen.instances(Path.polygon([(-1, -0.3), (0.2, -0.8), (1, 0.1), (-0.2, 0.6)]), chips, rotate=chance.uniform(0, 6.3, 520), scale=np.minimum(chance.pareto(2.2, 520) * 0.4 + 0.2, 2.6),
                  fill=np.column_stack([np.zeros(520), chance.uniform(0.3, 0.9, 520), np.zeros(520)]))
    room = (SIDES - FREE) * SHELVES * BOOKS
    pen.translate(-LEFT * 10, -FAR * 10)
    pen.text_align("right")
    for x, y, turned, size, lines in ((-335, -150, -0.05, 21, (f"{SIDES - FREE} × {SHELVES} × {BOOKS}", grouped(room))),
                                      (470, 40, 0.04, 23, (grouped(LETTERS), f"× {room}", grouped(LETTERS * room))),
                                      (-400, 215, 0.03, 19, (f"{LINES} × {COLUMNS}", grouped(LINES * COLUMNS)))):
        with pen.state(), pen.layer(blur=0.9, blend_mode="plus-lighter"):
            pen.fill("#ff0000")
            pen.translate(x, y)
            pen.rotate(turned)
            for index, line in enumerate(lines):
                pen.text(line, 0, index * size * 1.12, font_family=HAND, font_size=size, font_style="italic")
            pen.rect(-size * 4.6, (len(lines) - 1.78) * size * 1.12, size * 4.7, 0.9)
    return pen


def slab():
    """The stone itself, chipped along its edges as slate is, whose layers let go one by one."""
    wide, long, thick = RIGHT - LEFT, NEAR - FAR, 3.0
    facts = used()
    sized = lambda answers: shader(STONE, facts, answers=answers, corner=(LEFT, FAR), size=(wide, long))
    worn = lambda drawing: texture(drawing, wide * 10, long * 10, density=3.5)
    top = material(color_texture=worn(sized(0)), roughness_texture=worn(sized(3)), normal_texture=worn(normal(sized(1), depth=0.34)), specular=0.7)
    lines = Graphics(wide * 10, thick * 10)
    lines.no_stroke()
    lines.fill(fills.turbulence(("#141a1d", 0.25), ("#3b474c", 0.6), ("#6a777a", 0.85), type="fractalNoise", base_frequency=(0.012, 0.55), num_octaves=5, seed=9))
    lines.rect(0, 0, lines.width, lines.height)
    side = material(color_texture=texture(lines, density=2), roughness=0.8)
    middle = (LEFT + RIGHT) / 2, (FAR + NEAR) / 2
    return group(cuboid(wide, thick - 0.02, long, position=(middle[0], -thick / 2 - 0.02, middle[1]), radius=0.2, material=side),
                 plane(wide - 0.3, long - 0.3, position=(middle[0], 0, middle[1]), rotation=(-pi / 2, 0, 0), material=top, cast_shadow=False))


def chalked(draw, box, follows=None, up=0.012):
    """A drawing in chalk over a part of the slab, given in centimetres by its left, its far side, how wide and how long it is; the pen
    has millimetres from the middle of the book. With ``follows`` it goes by a signal, and is drawn again when that changes."""
    left, far, wide, long = box

    def marks(*said):
        pen = Graphics(wide * 10, long * 10)
        pen.translate(-left * 10, -far * 10)
        draw(pen, *said)
        return texture(masks.mask(pen, fills.turbulence(("#ffffff30", 0.40), ("#ffffff", 0.52), **TOOTH), size=(wide * 10, long * 10)), density=4)
    return plane(wide, long, position=(left + wide / 2, up, far + long / 2), rotation=(-pi / 2, 0, 0), cast_shadow=False,
                 material=material(roughness=1, specular=0, alpha_mode="blend", color_texture=marks() if follows is None else computed(lambda: marks(follows()))))


FOOT = 24.0                                                  # the line that the section stands on
SECTION = (-31, 16.6, 62.5, 8.2)


def section(lying, left_of):
    """The book cut across, at its own size, before its own tail: what was worked out of it before it was built. It is drawn to as
    many leaves as are laid, and ``left_of`` says of those how many go to the left."""
    def draw(pen, laid):
        onto = lambda places: np.column_stack([places[:, 0] * 10, (FOOT + lying.board - places[:, 1]) * 10])
        pen.no_fill()
        pen.stroke_linecap("round")
        parts = left_of(laid)
        for leaves, side in zip(parts, (-1, 1), strict=True):
            rows = lying.lies(leaves, side)
            pen.stroke(color.with_alpha(CHALK, 0.62))
            pen.stroke_width(0.26)
            for index in range(QUIRE, leaves, QUIRE):
                pen.path(Path.polygon(onto(rows[index]), closed=False))
            pen.stroke(CHALK)
            pen.stroke_width(0.62)
            for run in (rows[0], rows[-1], rows[:, -1], rows[:, 0]):
                pen.path(Path.polygon(onto(run), closed=False))
            thick, corner, _, _ = lying.part(leaves)
            at = corner * side * 10
            pen.stroke(RED)
            pen.stroke_width(0.5)
            pen.circle(at, FOOT * 10, 1.1)
            pen.line(at, FOOT * 10, at, (FOOT - thick) * 10)
            pen.line(at, (FOOT - thick) * 10, at + 4 * side, (FOOT - thick) * 10)
        pen.stroke(CHALK)
        pen.stroke_width(0.5)
        pen.line(-285, (FOOT + 0.15) * 10, 252, (FOOT + 0.15) * 10)
        pen.no_stroke()
        for leaves, x, y in zip(parts, (-287, 236), (186, 193), strict=True):
            thick, _, _, angle = lying.part(leaves)
            pen.text_style(HAND, 6.6, font_style="italic")
            pen.fill(CHALK)
            pen.text(f"{leaves} leaves, {thick * 10:.1f} mm", x, y)
            pen.fill(RED)
            pen.text(f"turned {degrees(angle):.0f}°, {thick * angle * 10:.0f} mm short" if leaves else "", x, y + 8.4)
    return draw


def ninths(lying, book):
    """Where the type falls: the ninths of the page on the right, brought down from the open leaf on to the stone."""
    def draw(pen, said):
        page = said[1]
        right = lying.lies(LEAVES - page // 2, 1)[-1]
        inner, wide = book.inner / 10, book.wide / 10
        at = [along_leaf(right, share)[0][0] * 10 for share in (0, inner, inner + wide * 2 / 3, wide)]
        pen.no_fill()
        pen.stroke(CHALK)
        pen.stroke_width(0.42)
        top = 178
        pen.line(at[0], top, at[-1], top)
        for place in at:
            pen.line(place, top - 7, place, top + 2.5)
        pen.no_stroke()
        pen.fill(CHALK)
        pen.text_style(HAND, 6.0, font_style="italic")
        pen.text_align("center")
        for start, end, told in zip(at, at[1:], (f"{book.inner:.0f}", f"{COLUMNS} letters of {book.body:.2f} mm are {book.wide * 2 / 3:.0f}", f"{book.wide * 2 / 9:.0f}"), strict=False):
            pen.text(told, (start + end) / 2, top - 2.6)
    return draw


def too_long(pen):
    """What the count of the books is in their own letters, in which a space is nothing and an a is one."""
    pen.no_stroke()
    pen.fill(CHALK)
    pen.text_style(HAND, 14.5, font_style="italic")
    lines = "How many books", "there are, in their", "own letters, is an a", f"and {grouped(LETTERS)} spaces:", "one letter too long", "for any of them."
    chance = np.random.default_rng(3)
    for row, told in enumerate(lines):
        with pen.state():
            pen.translate(-452 + 7 * row * 0.4 + chance.normal(0, 1.2), -62 + row * 17.5)
            pen.rotate(-0.035 + chance.normal(0, 0.004))
            pen.text(told, 0, 0)


def wound_up(strip):
    """What came of writing the count out in figures: how many, how long the strip is, and how wide it is wound."""
    def draw(pen):
        pen.no_stroke()
        pen.fill(CHALK)
        pen.text_style(HAND, 8.4, font_style="italic")
        for row, told in enumerate(("Written in figures", f"it takes {grouped(len(count()))},", f"{strip.long / 100:.0f} m of strip,", f"a reel {2 * strip.reel:.0f} cm across.")):
            pen.text(told, 268 + 4.4 * row, 86 + 10.6 * row)
    return draw


def title(left, far, lines, eye):
    """Lettering cut in the stone with a chisel, to a V. ``lines`` are words, how large, and how far down each stands, in millimetres.

    From where the ``eye`` is, the far end of the slab is seen very low, and what is cut there square looks crushed. So the letters are
    set out for that eye: longer away from it by as much as the slab is foreshortened there. The two sides of a cut meet in its
    middle, so it is deepest where a stroke is widest. Fresh slate is paler than what hands have been on, so what is cut needs no
    paint; the lines that were ruled to keep the letters level are still there."""
    over = np.hypot(np.hypot(left + 12 - eye[0], far + 7 - eye[2]), eye[1]) / eye[1]
    letters, ruled, wide = Path(), [], 0
    for told, size, down in lines:
        layout = Graphics(10, 10).text_layout(told, font_family="Iowan Old Style", font_weight=600, font_size=size, letter_spacing=size * 0.07)
        letters.extend(layout.outline().transformed((1, 0, 0, over, 3, (down - layout.baseline) * over)))
        ruled += [(0, (down - up) * over, layout.width + 6, (down - up) * over) for up in (0, size * 0.70)]
        wide = max(wide, layout.width + 6)
    long = (lines[-1][2] + 5) * over
    marks = Graphics(wide, long)
    marks.stroke("#c9cdc6a0")
    marks.stroke_width(0.22)
    marks.lines(np.array(ruled))
    marks.no_stroke()
    marks.fill(fills.turbulence(("#a3aeae", 0.2), ("#ccd2cd", 0.8), type="fractalNoise", base_frequency=(0.5, 0.9), num_octaves=4, seed=6))
    marks.path(letters)
    deepest = lines[0][1] * 0.085                            # half the widest stroke
    cut = fills.distance(letters, ("black", -deepest), ("white", 0))
    worn = lambda drawing: texture(drawing, wide, long, density=9)
    return plane(wide / 10, long / 10, position=(left + wide / 20, 0.014, far + long / 20), rotation=(-pi / 2, 0, 0), cast_shadow=False,
                 material=material(roughness=0.95, specular=0.3, alpha_mode="blend", color_texture=worn(marks), normal_texture=worn(normal(cut, depth=deepest * 0.8))))
