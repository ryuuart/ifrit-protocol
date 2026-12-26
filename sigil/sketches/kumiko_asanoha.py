"""A transom of kumiko, the hemp leaf on a square grid, joined strip by strip by daylight; then its lamp is lit.

Kumiko is the work of the joiners of Japan who make its doors and screens,
the tateguya, and it is a living craft: thin strips are slit, planed and
pushed together, and hold by their cuts. The hemp leaf, asanoha, is one of
its common patterns and is nobody's own design. The panel here copies no
maker's work, and is a drawing of how the joints go together, not a
workshop's practice.

Every strip is a solid that is cut to its place. The uprights of the grid are
notched half through at each crossing and the rails drop into the notches.
Each cell then takes seven leaves: a strut from corner to corner, and in each
of the two triangles it leaves, three leaves that run from the corners to
the middle of the circle that touches its sides. The four long leaves meet
there in pairs, and the short ones come down the last corner with a notch in
their end, the snake's mouth, that closes on the pair and holds it. The
strut turns from one cell to the next, so eight of its points meet in a star.

The strips are taken up in the order they can be joined: frame, ring, ties,
uprights, rails, then the leaves from one corner to the other. Paper is
pasted behind, the day goes, and a lamp that stands low behind the paper
shows the wood from its other side: the faces go dark, and each strip's depth
is lit by as much of the paper as it can see.

Below is the board such a panel is planned on, in ink, with vermilion for
what is only construction. The rod along its top carries every upright at
its own place, straight under the panel, named in the order of the iroha.
Then one cell at twice the size, whose diagonal is measured on the back of
the steel square, where every sun is √2 long; the three blocks a chisel is
guided by, for the three angles all the ends are cut at; the joint, many
times its size; and what has to be cut. When the lamp is lit the cell on the
board is taken apart. Every length and count written there is worked out
from the numbers below.

The boards, the paper and the lamp are made by the sketch, and stand in for
no particular ones.

EDIT THESE FIRST
  COLUMNS, ROWS, PITCH: how many cells, and how far apart the grid is, in sun of 30.3 millimetres.
  GRID, LEAF, DEPTH: how thick the strips of the grid and the leaves are, and how deep the panel is.
  REGISTER, RING, FRAME: the row of small squares round the field, the ring round that, and the frame.
  LAMP: where the lamp stands behind the paper, from its middle.
  UPRIGHTS_AT, RAILS_AT, LEAVES_AT, PAPER_AT, LAMP_AT: when each part of the work begins, in a round of PERIOD seconds.
  HINOKI, KEYAKI, CEDAR, OAK, AGED: early and late wood of each board; board() says how it was sawn from its log.
"""

from math import atan, cos, pi, radians, sin, sqrt, tan

import numpy as np

from sigil import Frame, Graphics, motion, shapes, sketch, use_frame
from sigil.color import mix
from sigil.compositor import shader
from sigil.elements import Element, box
from sigil.signals import computed, signal
from sigil.world import (Mesh, camera, directional_light, instances, lumens, material, model, plane, rect_light, scene,
                         texture)

# The panel, in sun: ten to a shaku.
COLUMNS, ROWS, PITCH = 10, 6, 2.5
GRID, LEAF, DEPTH = 0.22, 0.15, 0.55
REGISTER, RING, FRAME = PITCH / 2, 0.18, 1.25
LAMP = (0.3, -3.6, 15.0)
MILLIMETRES = 1000 / 33  # in a sun

# The page, and how long a sun is on it. The room is seen from EYE away, where what lies in its plane keeps its size.
WIDTH, ROOM, BAND, SUN, EYE = 1400, 1000, 364, 36, 1700
SUNBEAM, TONEMAP = (0.75, -0.85, -0.8), "aces"

PERIOD, LIFT = 6.4, 170  # LIFT is how far before the panel a strip is taken up
FRAME_AT, RING_AT, UPRIGHTS_AT, RAILS_AT = 0.0, 0.45, 0.95, 1.28
LEAVES_AT, PAPER_AT, LAMP_AT, DRAWING_AT = 1.62, 2.62, 2.78, 3.05
SWEEP, AFTER = 0.62, {"strut": 0.0, "long": 0.09, "other": 0.12, "short": 0.17}

HINOKI, KEYAKI, CEDAR = ("#ecd6a8", "#bd9252"), ("#a8683a", "#64331a"), ("#d3b083", "#b0814f")
OAK, AGED = ("#8f6a45", "#5d4027"), ("#5b3d28", "#2f1d12")
INK, VERMILION = "#17130f", "#b02a18"
FACE = "Hiragino Mincho ProN, YuMincho, serif"

CELLS = COLUMNS * ROWS
ACROSS, DOWN = COLUMNS * PITCH, ROWS * PITCH
WIDE, TALL = ACROSS / 2 + REGISTER + FRAME, DOWN / 2 + REGISTER + FRAME  # half of the whole panel
UPRIGHTS = [column * PITCH - ACROSS / 2 for column in range(COLUMNS + 1)]
RAILS = [DOWN / 2 - row * PITCH for row in range(ROWS + 1)]

WOOD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // A board is a cut through a log: how far each place of it was from the pith says which year it grew in.
    let q = uv * params.size;
    let bend = vec2<f32>(noise(vec2<f32>(q.x / 700.0, params.seed + 3.0)),
                         noise(vec2<f32>(q.x / 520.0, params.seed + 9.0))) - 0.5;
    let out = q.y - params.pith.x + bend.x * params.sway;
    let deep = params.pith.y + q.x * params.lean + bend.y * params.sway;
    let ripple = 0.45 * noise(q * vec2<f32>(0.006, 0.05) + params.seed) + 0.12 * noise(q * vec2<f32>(0.05, 0.3));
    let radius = length(vec2<f32>(out, deep)) / params.year + ripple;
    let years = radius + 1.8 * noise(vec2<f32>(radius * 0.17, params.seed));
    let year = fract(years);
    let good = 0.4 + 0.6 * chance(vec2<f32>(floor(years), params.seed));
    let late = smoothstep(0.35, 0.92, year) * (1.0 - smoothstep(0.93, 1.0, year)) * good;
    let fibre = 0.6 * noise(q * vec2<f32>(0.03, 1.7) + params.seed * 31.0) + 0.4 * noise(q * vec2<f32>(0.08, 3.9));
    let vessel = smoothstep(0.6, 0.78, noise(q * vec2<f32>(0.09, 1.9))) * (1.0 - smoothstep(0.0, 0.45, year));
    let color = mix(params.early.rgb, params.late.rgb, late) * (0.88 + 0.24 * fibre) * (1.0 - params.pores * vessel);
    return vec4<f32>(color, 1.0);
}
"""

PAPER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let q = uv * params.size;
    let fibres = sample(input0, uv);
    let cloud = 0.55 * noise(q / 46.0) + 0.3 * noise(q / 19.0 + 7.0) + 0.15 * noise(q / 7.0);
    let mould = 0.5 + 0.5 * cos(q.x * 2.4);
    let lap = 1.0 - smoothstep(params.lap - 0.6, params.lap, abs(fract(q.y / params.sheet + 0.5) - 0.5) * params.sheet);
    var through = 1.0 - 0.17 * (cloud - 0.35) - 0.03 * mould - 0.20 * lap;
    through *= 1.0 - 0.34 * fibres.a;
    // The lamp's light falls off by the square of its distance, and by how aslant it meets the sheet.
    let far = length(vec3<f32>(q - params.lamp.xy, params.lamp.z));
    let falls = pow(params.lamp.z / far, 3.0);
    let warm = mix(vec3<f32>(1.0, 0.56, 0.17), vec3<f32>(1.0, 0.83, 0.48), clamp(falls * 1.25 - 0.2, 0.0, 1.0));
    let lit = mix(vec3<f32>(1.0), warm * falls, params.is_lit);
    let tone = mix(vec3<f32>(1.0), vec3<f32>(1.0, 0.95, 0.86), 1.0 - through);
    return vec4<f32>(params.paper.rgb * through * tone * lit, 1.0);
}
"""

FLANK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // Half of what a flank could see of the paper from here is hidden by the strip across the gap.
    let from_paper = (1.0 - uv.y) * params.depth;
    let seen = 1.0 - from_paper / length(vec2<f32>(from_paper, params.gap));
    return vec4<f32>(sample(input0, uv).rgb * (0.10 + 0.90 * seen), 1.0);
}
"""

INKED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let q = uv / unit;
    // Ink creeps along the fibres, further in one than in the next, and stands thinner on the hard late wood.
    let creeps = vec2<f32>(0.3 + 0.8 * noise(q * vec2<f32>(0.12, 1.6)), 0.0) * unit;
    let ink = sample(input1, uv);
    let beside = max(sample(input1, uv - creeps).a, sample(input1, uv + creeps).a) * 0.22;
    let wood = sample(input0, uv).rgb;
    let dry = 0.84 + 0.16 * smoothstep(0.25, 0.6, noise(q * vec2<f32>(0.10, 1.7)));
    let color = select(params.ink.rgb, ink.rgb / max(ink.a, 0.01), ink.a > 0.02);
    return vec4<f32>(mix(wood, wood * 0.10 + color * 0.90, max(ink.a, beside * step(ink.a, beside)) * dry), 1.0);
}
"""


def board(width, height, tones, year, pith, *, lean=0.0, sway=16.0, pores=0.0, seed=1.0):
    """A sawn board: how wide a year is, where the pith lay (across the board, and below it) and how the log leans."""
    return shader(WOOD, size=(width, height), early=tones[0], late=tones[1], pith=pith, year=year, lean=lean, sway=sway,
                  pores=pores, seed=seed)


def cot(degrees):
    return 1 / tan(radians(degrees))


def leaves():
    """Each kind of leaf as it is cut, its point at (0, 0), and their lengths."""
    half, clear = LEAF / 2, PITCH - GRID
    leg = clear - LEAF * sqrt(0.5)  # a side of the triangle that is left beside the strut
    incircle = leg * (2 - sqrt(2)) / 2
    strut, long, short = clear * sqrt(2), incircle / sin(radians(22.5)), incircle * sqrt(2)
    mouth = short - half / sin(radians(67.5))
    outlines = {
        "strut": [(0, 0), (half, -half), (strut - half, -half), (strut, 0), (strut - half, half), (half, half)],
        "long": [(0, 0), (half * cot(22.5), -half), (long + half * cot(67.5), -half), (long - half * cot(67.5), half),
                 (half * cot(22.5), half)],
        "short": [(0, 0), (half, -half), (mouth + half * cot(67.5), -half), (mouth, 0),
                  (mouth + half * cot(67.5), half), (half, half)],
    }
    # A pair of long leaves meets on a slant, so each is the other in a mirror.
    outlines["other"] = [(x, -y) for x, y in reversed(outlines["long"])]
    lengths = {kind: max(x for x, _ in outline) for kind, outline in outlines.items()}
    return outlines, lengths | {"incircle": incircle}


OUTLINES, LENGTHS = leaves()


def seats():
    """The seven leaves of one cell about its middle: which, where its point stands and its way in degrees."""
    corner, beside = (PITCH - GRID) / 2, (PITCH - GRID) / 2 - LEAF * sqrt(0.5)
    yield "strut", (-corner, -corner), 45
    for turn in (0, 180):
        sign = 1 - turn / 90
        yield "long", (-sign * beside, -sign * corner), turn + 22.5
        yield "other", (sign * corner, sign * beside), turn + 247.5
        yield "short", (sign * corner, -sign * corner), turn + 135


def turned(point, degrees):
    way = radians(degrees)
    return point[0] * cos(way) - point[1] * sin(way), point[0] * sin(way) + point[1] * cos(way)

def prism(outline, depth, chamfer, front, place, hub=None):
    """A strip as two meshes: its face, with the arrises planed off it, and its flanks.

    ``place`` says where on a board a point of the outline was cut from, and ``hub`` is a point that sees every corner,
    for an outline whose middle does not. The world's shapes are cuboids, turned ones and sheets, and none is raised
    from an outline, so the points are put down here.
    """
    outline = np.array(outline, float)
    after = np.roll(outline, -1, 0)
    if np.sum(outline[:, 0] * after[:, 1] - outline[:, 1] * after[:, 0]) < 0:
        outline = outline[::-1]
        after = np.roll(outline, -1, 0)
    way = (after - outline) / np.linalg.norm(after - outline, axis=1)[:, None]
    out = np.column_stack([way[:, 1], -way[:, 0]])
    behind = np.roll(out, 1, 0)
    inner = outline - chamfer * (out + behind) / (1 + np.sum(out * behind, 1))[:, None]
    middle = hub or tuple(inner.mean(0))
    faces, flanks = [], []
    for index, normal in enumerate(out):
        following = (index + 1) % len(outline)
        near, edge, next_edge, next_near = inner[index], outline[index], outline[following], inner[following]
        shoulder, back = front - chamfer, front - depth
        begins, ends = place(*edge)[0], place(*next_edge)[0]
        faces.append(([(*middle, front), (*near, front), (*next_near, front)], (0, 0, 1),
                      [place(*middle), place(*near), place(*next_near)]))
        faces.append(([(*near, front), (*edge, shoulder), (*next_edge, shoulder), (*next_near, front)],
                      (*normal * sqrt(0.5), sqrt(0.5)),
                      [place(*point) for point in (near, edge, next_edge, next_near)]))
        flanks.append(([(*edge, shoulder), (*edge, back), (*next_edge, back), (*next_edge, shoulder)],
                       (*normal, 0), [(begins, 0), (begins, 1), (ends, 1), (ends, 0)]))
    return joined(faces), joined(flanks)


def joined(polygons):
    """One mesh of flat polygons, each given as its corners, the way it faces and its corners' places on a texture."""
    points, normals, uvs, indices = [], [], [], []
    for corners, normal, places in polygons:
        first = len(points)
        points += corners
        normals += [normal] * len(corners)
        uvs += places
        for step in range(1, len(corners) - 1):
            indices += first, first + step, first + step + 1
    return Mesh.triangles(points, indices, normals, uvs)


def bar(length, width, *, mitre=0.0):
    """A strip that begins at (0, 0) and runs along x; ``mitre`` is how much shorter its lower edge is at either end."""
    return [(mitre, -width / 2), (length - mitre, -width / 2), (length, width / 2), (0, width / 2)]


PLANK = (1100, 300)  # the board that every strip of the panel is ripped from


def ripped(row, start=0.0):
    """Where on the plank a strip was ripped from it."""
    return lambda x, y: ((x + start) / PLANK[0], (row - y) / PLANK[1])


@sketch(size=(WIDTH, ROOM + BAND), capture_at=4.2, pixel_ratio=2)
def kumiko_asanoha() -> Element:
    plank = board(*PLANK, HINOKI, 2.1, (-700, 60), sway=5)
    wood = material(color_texture=texture(plank, *PLANK, density=2), roughness=0.5)
    # A flank takes on the paper's light by its depth, which the plank under it is darkened for.
    glow = texture(shader(FLANK, plank, depth=DEPTH, gap=PITCH / 3), *PLANK, density=1)
    flank = material(color_texture=glow, emissive_texture=glow, emissive="#ffb163", emissive_strength=0, roughness=0.6)
    burr = texture(board(*PLANK, KEYAKI, 6.5, (140, 120), lean=0.035, sway=36, pores=0.5, seed=4), *PLANK, density=2)
    keyaki, reveal = material(color_texture=burr, roughness=0.38), material(color_texture=burr, roughness=0.5)
    held, seconds = [], signal(0.0)

    def seat(outline, where, starts, lasts, *, rows, depth=DEPTH, front=0.0, start=0.0, chamfer=0.7, of=(wood, flank)):
        """Cuts one kind of strip, from the plank's given rows, and has it brought to every place in turn."""
        where, starts = np.array(where, float), np.broadcast_to(starts, len(where))
        for turn, row in enumerate(rows):
            mine, begins = where[turn::len(rows)], starts[turn::len(rows)]
            at, taken = brought(seconds, mine, begins, lasts)
            for mesh, stuff in zip(prism(np.array(outline) * SUN, depth * SUN, chamfer, front, ripped(row, start)), of):
                held.append(instances(model(mesh, material=stuff), at, scale=taken,
                                      rotation=[(0, 0, radians(angle)) for *_, angle in mine]))

    # The frame closes round the work, and the ring in the frame, each mitred at its corners.
    for wide, tall, width, begins, step, lasts, rows, said in (
            (WIDE, TALL, FRAME, FRAME_AT, 0.1, 0.55, (45, 110, 175, 240),
             dict(depth=1.2, front=0.25 * SUN, chamfer=2.6, of=(keyaki, reveal))),
            (WIDE - FRAME, TALL - FRAME, RING, RING_AT, 0.03, 0.4, (20, 29, 38, 47), {})):
        for side, (corner, angle, long) in enumerate((((-wide, tall), 0, 2 * wide), ((wide, tall), -90, 2 * tall),
                                                      ((wide, -tall), 180, 2 * wide), ((-wide, -tall), 90, 2 * tall))):
            seat(bar(long, width, mitre=width), [(*np.add(corner, turned((0, -width / 2), angle)), angle)],
                 begins + step * side, lasts, rows=rows[side:side + 1], **said)
    # The short ties of the register, from the grid to the ring.
    tie = REGISTER - RING - GRID / 2
    ties = [(x + PITCH / 2, side * (DOWN / 2 + GRID / 2), side * 90) for x in UPRIGHTS[:-1] for side in (1, -1)]
    ties += [(side * (ACROSS / 2 + GRID / 2), y - PITCH / 2, 90 - 90 * side) for y in RAILS[:-1] for side in (1, -1)]
    seat(bar(tie, RING), ties, RING_AT + 0.008 * np.arange(len(ties)), 0.55, rows=(60, 68, 76))
    # The grid. An upright is whole in its back half, and in front it stands between the notches the rails drop into.
    run = DOWN + 2 * (REGISTER - RING)
    places = [(x, -run / 2, 90) for x in UPRIGHTS]
    begins = UPRIGHTS_AT + 0.012 * np.arange(len(places))
    seat(bar(run, GRID), places, begins, 0.42, depth=DEPTH / 2, front=-DEPTH * SUN / 2, rows=(90, 98, 106))
    ends = [0, *(edge for y in reversed(RAILS) for edge in (y + run / 2 - GRID / 2, y + run / 2 + GRID / 2)), run]
    for low, high in zip(ends[::2], ends[1::2]):
        seat(bar(high - low, GRID), [(x, y + low, angle) for x, y, angle in places], begins, 0.42, depth=DEPTH * 0.75,
             rows=(90, 98, 106), start=low * SUN)
    run = ACROSS + 2 * (REGISTER - RING)
    seat(bar(run, GRID), [(-run / 2, y, 0) for y in RAILS], RAILS_AT + 0.016 * np.arange(ROWS + 1), 0.42,
         rows=(120, 128, 136, 144))
    # The leaves, from the top left to the bottom right: in each cell the strut, then the long ones, then the short.
    kinds = {kind: ([], []) for kind in OUTLINES}
    for row, column in np.ndindex(ROWS, COLUMNS):
        middle = np.array([UPRIGHTS[column] + PITCH / 2, RAILS[row] - PITCH / 2])
        over = 90 * ((row + column + 1) % 2)
        for kind, point, angle in seats():
            kinds[kind][0].append((*(middle + turned(point, over)), angle + over))
            kinds[kind][1].append(LEAVES_AT + SWEEP * (row + column) / (ROWS + COLUMNS - 2) + AFTER[kind]
                                  + 0.02 * (angle >= 180))
    for index, (kind, (where, starts)) in enumerate(kinds.items()):
        seat(OUTLINES[kind], where, starts, 0.3, rows=[160 + 30 * index + 7 * turn for turn in range(4)],
             start=250 * index)

    # The opening it hangs in: a post at either side, the beam over it and the sill, and plaster round them.
    room_wood = texture(board(1400, 300, AGED, 5, (150, 120), lean=0.022, sway=40, seed=8), 1400, 300, density=2)
    beam = material(color_texture=room_wood, roughness=0.55)

    def timber(x, y, length, width, angle, front, row):
        for mesh in prism(bar(length, width), 200, 3, front, lambda x, y: (x / 1400, (row - y) / 300)):
            held.append(model(mesh, position=(x, y, 0), rotation=(0, 0, radians(angle)), material=beam))

    wide, tall = WIDE * SUN + 16, TALL * SUN + 16
    timber(-700, tall + 43, 1400, 86, 0, 34, 60)
    timber(-700, -tall - 62, 1400, 124, 0, 34, 190)
    timber(-wide - 71, -500, 1000, 142, 90, 14, 80)
    timber(wide + 71, -500, 1000, 142, 90, 14, 200)
    plaster = material("#8d7a58", roughness=1)
    held.append(plane(1400, 420 - tall, position=(0, (580 + tall) / 2, 0), material=plaster))
    held.extend(plane(700 - wide, 1000, position=(side * (700 + wide) / 2, 0, 0), material=plaster) for side in (-1, 1))

    # The paper, pasted on from behind.
    size = np.array([ACROSS + 2 * REGISTER, DOWN + 2 * REGISTER]) * SUN
    fibre = kozo(*size)
    lamp = (size[0] / 2 + LAMP[0] * SUN, size[1] / 2 - LAMP[1] * SUN, LAMP[2] * SUN)
    lit, plain = (texture(shader(PAPER, fibre, size=tuple(size), lamp=lamp, is_lit=is_lit, paper="#fbf1dc",
                                 sheet=7.5 * SUN, lap=0.21 * SUN), *size, density=1.5) for is_lit in (1.0, 0.0))
    paper = plane(*size, material=material(color_texture=plain, emissive="white", emissive_texture=lit,
                                           emissive_strength=0, roughness=1))
    daylight = directional_light(SUNBEAM, shadows=True, angular_size="3deg")
    spill = rect_light((0, 0, -DEPTH * SUN), (0, 0, 100), width=size[0], height=size[1], color="#ffb873", intensity=0)
    room = scene(*held, paper, daylight, spill, camera((0, 0, EYE), (0, 0, 0), fov=2 * atan(ROOM / 2 / EYE)),
                 bloom=0.035, tonemap=TONEMAP, width=WIDTH, height=ROOM)

    bench, workday, leaf_parts = plan_board(wood)

    @use_frame
    def work(frame: Frame):
        time = frame.time % PERIOD
        seconds.set(time)
        day = motion.smoothstep(0, 0.35, time) * (1 - motion.smoothstep(PAPER_AT, LAMP_AT + 0.6, time))
        ending = motion.tween(time - PERIOD + 0.4, 1, 0, 0.4)
        rises = ending * motion.tween(time - LAMP_AT, 0, 1, 0.6, easing="cubic-out")
        # A flame is never still: the paper, the flanks and the frame breathe with it.
        flame = rises * motion.noise(frame.time, 0.86, 1.04, frequency=4.5, seed=11, num_octaves=2, falloff=0.45)
        pasted = motion.tween(time - PAPER_AT, 0, 1, 0.3, easing="cubic-out")
        paper.position.z = -DEPTH * SUN - 260 * (1 - pasted)
        paper.visible = pasted > 0
        paper.material.color = (pasted, pasted, pasted)
        paper.material.emissive_strength = 19 * flame
        flank.emissive_strength = 6 * flame
        spill.intensity = lumens(170 * flame, 400, width=size[0], height=size[1])
        daylight.intensity, workday.intensity = 900 * rises + 6200 * day, 2700 * rises + 4300 * day
        daylight.color = workday.color = mix("#ffdfc0", "#fdf6ea", day)
        room.ambient_intensity, bench.ambient_intensity = 10 + 110 * rises + 300 * day, 10 + 150 * rises + 260 * day
        apart = motion.tween(time - DRAWING_AT, 0, 1, 0.7, easing="cubic-out") * ending
        for body, rest, away in leaf_parts:
            body.position = rest + apart * away

    return box(room, bench, width=WIDTH, height=ROOM + BAND, background="#0c0805", flex_direction="column")


def brought(seconds, where, begins, lasts):
    """Where each strip is, on its way from the hand to its seat, and its scale, 0 until it is taken up."""
    part = computed(lambda: np.clip((seconds() - begins) / lasts, 0, 1), equals=np.array_equal)
    at = computed(lambda: np.column_stack([where[:, :2] * SUN, LIFT * (1 - part()) ** 3]))
    return at, computed(lambda: (part() > 0).astype(float), equals=np.array_equal)


def kozo(width, height):
    """The long fibres of the paper mulberry, as they settled in the mould."""
    pen = Graphics(width, height)
    chance = np.random.default_rng(3)
    pen.no_fill()
    for turn in range(9):
        bends = np.cumsum(chance.normal(0, 0.15, 9))
        curl = np.cumsum(np.column_stack([np.cos(bends), np.sin(bends)]) * chance.uniform(4, 9), 0)
        pen.stroke_width(chance.uniform(0.35, 0.8))
        pen.stroke(f"rgb(90 60 30 / {chance.uniform(0.3, 0.8):.2f})")
        pen.instances(shapes.curve(curl - curl.mean(0)), chance.uniform((0, 0), (width, height), (190, 2)),
                      rotate=chance.normal(pi / 2, 0.9, 190), stroke_scaling=False)
    return pen


# The plan board, in units of the band with y running down, and the cell on it, drawn twice as large as the panel's.
DOUBLE = 2 * SUN
SIDE = PITCH * DOUBLE
CELL = np.array((172, 84))
SQUARE = CELL[1] + SIDE  # the line that the steel square is laid to
# The block for each angle: where it begins, how long the strip on it is, and which ends are cut on it.
JIGS = {22.5: (462, 40, ("the points of", "the long leaves")),
        45: (636, 52, ("both ends of the strut,", "the short leaf's point")),
        67.5: (776, 62, ("the joint at", "the middle"))}
BLOCK, TOE = 46, 24  # how deep a block is, and how large the arc in its toe
KANJI = "一二三四五六七八九十"
# The steel square: its long arm lies along the foot of the cell, and its short one runs off the board.
SQUARE_OUTLINE = [(CELL[0], SQUARE), (CELL[0] + 15 * SUN, SQUARE), (CELL[0] + 15 * SUN, SQUARE + 18),
                  (CELL[0] + 18, SQUARE + 18), (CELL[0] + 18, BAND + 12), (CELL[0], BAND + 12)]
# What has to be cut: which leaf, its name, where it lies on the board and how many a cell takes.
CUTS = ("strut", "strut", 84, 1), ("long", "long leaf", 122, 4), ("short", "short leaf", 160, 2)


def plan_board(wood):
    """The board with its drawing and the things that lie on it: the scene, its light and the loose leaves."""
    drawn, laid = Graphics(WIDTH, BAND), Graphics(WIDTH, BAND)
    set_out(drawn)
    cedar = board(WIDTH, BAND, CEDAR, 5.5, (150, 150), lean=0.030, sway=40, seed=6)
    top = texture(shader(INKED, cedar, drawn, ink=INK), WIDTH, BAND, density=2)
    solids = [plane(WIDTH, BAND, material=material(color_texture=top, roughness=0.6))]

    # What is written on a thing that lies on the board is drawn where it lies, and it wears that part of the sheet.
    def lay(corners, thick, face, side, hub=None):
        outline = [(x - WIDTH / 2, BAND / 2 - y) for x, y in corners]
        hub = hub and (hub[0] - WIDTH / 2, hub[1])
        meshes = prism(outline, thick, 1, thick, lambda x, y: ((x + WIDTH / 2) / WIDTH, (BAND / 2 - y) / BAND), hub=hub)
        solids.extend(model(mesh, material=stuff) for mesh, stuff in zip(meshes, (face, side)))

    rod(laid)
    steel_square(laid)
    laid.no_fill()
    laid.stroke("#f0dcb4")
    laid.stroke_width(1)
    for angle, (left, long, _) in JIGS.items():
        laid.arc(left + long + BLOCK * cot(angle), CELL[1] + BLOCK, TOE, TOE, pi, pi + radians(angle))
    pine = board(WIDTH, BAND, HINOKI, 2.6, (-500, 60), sway=5, seed=3)
    marked = material(color_texture=texture(shader(INKED, pine, laid, ink=INK), WIDTH, BAND, density=2), roughness=0.45)
    block = board(WIDTH, BAND, OAK, 7, (60, 40), lean=0.02, pores=0.6, seed=5)
    oak = material(color_texture=texture(shader(INKED, block, laid, ink=INK), WIDTH, BAND, density=2), roughness=0.5)
    pale = material(HINOKI[1])
    metal = material(color_texture=texture(laid, WIDTH, BAND, density=2), roughness=0.32, specular=1)
    lay([(144, 11), (1256, 11), (1256, 38), (144, 38)], 9, marked, pale)
    lay(SQUARE_OUTLINE, 3, metal, material("#6d6f70", roughness=0.4), hub=(CELL[0] + 9, BAND / 2 - SQUARE - 9))
    y, half = CELL[1], LEAF * DOUBLE
    for angle, (left, long, _) in JIGS.items():
        slope = cot(angle)
        lay([(left, y + half), (left + long + half * slope, y + half), (left + long + BLOCK * slope, y + BLOCK),
             (left, y + BLOCK)], 16, oak, material(OAK[1]))
        lay([(left + 6, y), (left + long, y), (left + long + half * slope, y + half), (left + 6, y + half)],
            13, marked, pale)
    for kind, _, y, _ in CUTS:
        lay([(884 + x * DOUBLE, y - out * DOUBLE) for x, out in OUTLINES[kind]], 9, marked, pale)

    # The seven leaves of a cell lie on their drawing until it is taken apart.
    parts = []
    middle = CELL + SIDE / 2 - (WIDTH / 2, BAND / 2)
    for index, (kind, point, angle) in enumerate(seats()):
        rest = np.array([middle[0] + point[0] * DOUBLE, -middle[1] + point[1] * DOUBLE, 9.0])
        away = (np.array(point) + turned((LENGTHS[kind] / 2, 0), angle)) * 0.40 * DOUBLE
        for mesh in prism(np.array(OUTLINES[kind]) * DOUBLE, 9, 1, 0, ripped(30 + 34 * index, 60 * index)):
            body = model(mesh, position=tuple(rest), rotation=(0, 0, radians(angle)), material=wood)
            solids.append(body)
            parts.append((body, rest, np.array([*away, 0])))
    light = directional_light(SUNBEAM, shadows=True, angular_size="3deg")
    bench = scene(solids, light, camera((0, 0, 800), (0, 0, 0), orthographic=BAND), tonemap=TONEMAP, width=WIDTH,
                  height=BAND)
    return bench, light, parts


def write(pen, words, x, y, size, **said):
    pen.no_stroke()
    pen.text(words, x, y, font_family=FACE, font_size=size, **said)


def set_out(pen):
    """What is drawn on the board itself, in ink, and in vermilion what the leaves were cut by."""
    left, top = CELL
    right, bottom = CELL + SIDE
    pen.no_fill()
    pen.stroke_linecap("butt")
    pen.stroke(INK)
    pen.stroke_width(1.1)
    half, past = GRID * DOUBLE / 2, 15
    for edge in (-half, half):
        for x in (left, right):
            pen.line(x + edge, top - past, x + edge, bottom + past)
        for y in (top, bottom):
            pen.line(left - past, y + edge, right + past, y + edge)
    # The diagonal, swung down about its foot to the edge of the square.
    pen.stroke(VERMILION)
    pen.stroke_width(1)
    pen.line(left, bottom, right, top)
    pen.arc(left, bottom, SIDE * sqrt(2), SIDE * sqrt(2), -pi / 4, 0)
    # In each of the triangles the strut leaves, the circle that touches its three sides, and the ways to its middle.
    middle, radius = CELL + SIDE / 2, LENGTHS["incircle"] * DOUBLE
    near = (PITCH - GRID) / 2 * DOUBLE
    for sign in (1, -1):
        heart = middle + sign * np.array((near - radius, near - radius))
        beside = near - LEAF * sqrt(0.5) * DOUBLE
        pen.circle(*heart, radius)
        for corner in ((near, near), (-beside, near), (near, -beside)):
            pen.line(*(middle + sign * np.array(corner)), *heart)
        pen.no_stroke()
        pen.fill(VERMILION)
        pen.circle(*heart, 2.6)
        pen.no_fill()
        pen.stroke(VERMILION)
    mouth(pen, 790, 250, 118)
    write(pen, "67.5°", 822, 262, 11.5)
    pen.fill(INK)
    write(pen, "蛇口   the snake's mouth", 738, 322, 11.5)
    write(pen, "麻の葉", 1262, 52, 58, writing_mode="vertical-rl", ruby=[(0, 1, "あさ"), (2, 3, "は")], letter_spacing=6)
    write(pen, "組子", 1176, 52, 58, writing_mode="vertical-rl", ruby=[(0, 1, "くみ"), (1, 2, "こ")], letter_spacing=6)
    write(pen, "倍尺   twice the size of the panel", left + 6, 62, 11.5)
    pen.fill(VERMILION)
    for line, words in enumerate((f"the diagonal: {2 * PITCH:g} again, on the back of",
                                  "the square, whose every sun is √2 long")):
        write(pen, words, left + SIDE * sqrt(2) + 8, SQUARE - 22 + 15 * line, 12)
    pen.fill(INK)
    for angle, (x, _, cuts) in JIGS.items():
        write(pen, f"{angle}°", x, CELL[1] + BLOCK + 25, 19)
        for line, words in enumerate(cuts):
            write(pen, words, x, CELL[1] + BLOCK + 42 + 14 * line, 11.5)
    for kind, name, y, many in CUTS:
        long = LENGTHS[kind]
        for words, x in ((name, 884), (f"{long:.2f} sun", 950), (f"{long * MILLIMETRES:.1f} mm", 1012),
                         (f"{many} × {CELLS} = {many * CELLS}", 1078)):
            write(pen, words, x, y + 20, 12)
    write(pen, f"7 to a cell, {CELLS} cells: {7 * CELLS} leaves", 884, 210, 15)
    for line, words in enumerate(("The strut cuts the cell into two right-angled",
                                  "triangles. In each, three leaves run from the",
                                  "corners to the middle of the circle that touches",
                                  "its sides, and every length and angle here", "falls out of that one rule.")):
        write(pen, words, 884, 231 + 16 * line, 12)
    share = LENGTHS["incircle"] / (PITCH - GRID - LEAF * sqrt(0.5))
    write(pen, f"r = s (2 − √2) / 2 = {share:.5f} s = {LENGTHS['incircle']:.3f} sun", 212, 306, 15)
    write(pen, "tan⁻¹ (√2 − 1) = 22.5°", 212, 328, 15)
    for line, words in enumerate(("Asanoha kumiko", "on a square grid,", "hinoki in keyaki",
                                  f"{2 * WIDE:g} × {2 * TALL:g} sun",
                                  f"{2 * WIDE * MILLIMETRES:.0f} × {2 * TALL * MILLIMETRES:.0f} mm")):
        write(pen, words, 1176, 283 + 16 * line, 12)


def mouth(pen, x, y, scale):
    """The joint at the middle, many times its size: the short leaf is notched for the corner of the two long ones."""
    half = LEAF / 2
    shoulder, notch, reach = half * cot(67.5), half / sin(radians(67.5)), 0.42
    pen.no_fill()
    pen.stroke_linejoin("miter")
    pen.stroke(INK)
    with pen.state():
        pen.translate(x, y)
        pen.scale(scale)
        pen.stroke_width(1.3 / scale)
        for side in (1, -1):
            with pen.state():
                pen.scale(1, side)
                pen.rotate(radians(67.5))
                pen.polygon([(reach, -half), (shoulder, -half), (-shoulder, half), (reach, half)], closed=False)
        lip = shoulder - notch
        pen.polygon([(-reach, -half), (lip, -half), (-notch, 0), (lip, half), (-reach, half)], closed=False)
        pen.stroke(VERMILION)
        pen.stroke_width(1 / scale)
        pen.arc(0, 0, 0.24, 0.24, 0, radians(67.5))
        pen.arc(-notch, 0, 0.17, 0.17, radians(-67.5), radians(67.5))
    pen.fill(VERMILION)


def rod(pen):
    """The rod the panel is set out by: every member of it at its own place, right under where it stands above."""
    pen.stroke(INK)
    pen.stroke_width(0.9)
    middle = WIDTH / 2
    opening = ACROSS / 2 + REGISTER
    for x in (opening + FRAME, opening, opening - RING):
        for side in (-1, 1):
            pen.line(middle + side * x * SUN, 11, middle + side * x * SUN, 38)
    for place, name in zip(UPRIGHTS, "いろはにほへとちりぬる"):
        pen.stroke(INK)
        for edge in (-GRID / 2, GRID / 2):
            pen.line(middle + (place + edge) * SUN, 11, middle + (place + edge) * SUN, 38)
        pen.fill(INK)
        write(pen, name, middle + (place + GRID) * SUN, 30, 14)
        if place != UPRIGHTS[-1]:
            pen.stroke(INK)
            for edge in (-RING / 2, RING / 2):
                pen.line(middle + (place + PITCH / 2 + edge) * SUN, 11, middle + (place + PITCH / 2 + edge) * SUN, 20)
    pen.fill(INK)
    write(pen, "尺杖", 167, 30, 14)
    write(pen, "三尺", 1203, 30, 14)


def steel_square(pen):
    """The back of a carpenter's square: along the outer edge suns that are √2 long, along the inner 1/π."""
    pen.no_stroke()
    pen.fill("#a9acab")
    pen.rect(0, SQUARE - 4, WIDTH, BAND)
    pen.stroke("#1c1e1f")
    for step in range(1, 106):
        x = CELL[0] + step * SUN * sqrt(2) / 10
        long = 9 if step % 10 == 0 else 6.5 if step % 5 == 0 else 4
        pen.stroke_width(0.8 if step % 10 == 0 else 0.5)
        pen.line(x, SQUARE, x, SQUARE + long)
    for step in range(5, 47):
        x = CELL[0] + step * SUN / pi
        pen.line(x, SQUARE + 18, x, SQUARE + (13.5 if step % 5 == 0 else 15.5))
    for step in range(1, 20):
        y = SQUARE + step * SUN / 5
        pen.line(CELL[0], y, CELL[0] + (8 if step % 5 == 0 else 4), y)
    pen.fill("#1c1e1f")
    for number in range(1, 11):
        write(pen, KANJI[number - 1], CELL[0] + number * SUN * sqrt(2) + 2, SQUARE + 12.5, 9)
    pen.fill(VERMILION)
    x = CELL[0] + SIDE * sqrt(2)
    pen.triangle(x, SQUARE + 1, x - 4, SQUARE + 9, x + 4, SQUARE + 9)

