"""A binding of oxblood morocco, tooled in gold about a cartouche of vellum, under a lamp that wanders over it.

The gold is laid while it is watched: a guilloche, a row of beads and stars, and a vine that
rolls into scrolls run from the corners to the middle of each edge. Every tool was pressed
at a slant of its own, so the marks flash one after another as the lamp goes by, and a band
of light crosses the whole board. The four corner pieces turn against one another, dust of
the leaf drifts over, and every four seconds the seal changes its wax and their bosses flare.

All the gold is one drawing in which a colour is not a colour. ``laid(when, slant, tone)``
says when a mark is laid, which way it leans and how bright its leaf is, and ``GILDING``
makes metal of that.

EDIT THESE FIRST
  GOLD, BRONZE, OXBLOOD, VELLUM — the leaf, its shade, the leather and the panel.
  SCROLLS, AXIS — how many scrolls the vine has from a corner to each middle, and how far in it runs.
  LAYING — how many seconds the gold takes to be laid.
  NAME, MOTTO, CLOSING — the words.
"""

from math import pi, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, fills, motion, paths, shapes, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, Tree, box, canvas, image, linear_gradient, paint, rule, span, text
from sigil.signals import computed

NAME = "AURELIA"
MOTTO = ("A vine draws itself around the frame. Turning medallions and drifting gold catch the light; three "
         "weights of rule hold the border still around a breathing seal.")
CLOSING = "Carved frame · moving gilt · living vine"

WIDTH, HEIGHT = 900, 640
GOLD, BRIGHT, BRONZE = "#d9a74a", "#fff0b8", "#7a4a1c"
OXBLOOD, EDGE, DARK = "#430f15", "#110509", "#190709"
VELLUM, INK, RUBRIC = "#dcc798", "#35200f", "#9c2a22"
GEMS = ["#a5281f", "#2f5f8c", "#4d6b35", "#d9a63c"]

FRAME, AXIS, FIELD = 43, 107, 153           # how far in the guilloche, the vine and the bowed fillet run
SCROLLS = {WIDTH / 2: 5, HEIGHT / 2: 3}     # from a corner to the middle of an edge that long
LAYING = 4.0
PANEL = 224, 188, 452, 264                  # the cartouche
LABEL = 321, 210, 258, 60                   # the piece of leather its name is tooled on
MEDALLION = 84


# The gold: what every mark is drawn in, and the metal it is made into.


def laid(when=0.0, slant=0.0, tone=0.6):
    """A mark's colour, or those of many: when it is laid, which way it leans, and its leaf from bronze to bright."""
    return np.stack(np.broadcast_arrays(np.clip(when, 0, 1), np.mod(slant, 1), tone), axis=-1).astype(float)


def slants(count: int, seed: str):
    return motion.random(np.arange(count), seed=seed)


GILDING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit;
    let mark = sample(input0, uv);
    let said = mark.rgb / max(mark.a, 0.001);
    let soft = sample(input1, uv);
    let come = params.span * (1.0 - pow(1.0 - clamp(frame.time / params.laying, 0.0, 1.0), 2.2));

    // The groove a mark is pressed into, and the slant its tool was held at.
    let across = vec2<f32>(unit.x * 0.7, 0.0);
    let down = vec2<f32>(0.0, unit.y * 0.7);
    let slope = vec2<f32>(sample(input1, uv + across).a - sample(input1, uv - across).a,
                          sample(input1, uv + down).a - sample(input1, uv - down).a);
    let turn = 6.2832 * said.g;
    let normal = normalize(vec3<f32>(slope * 1.1 + 0.30 * vec2<f32>(cos(turn), sin(turn)), 1.0));
    let lamp = vec3<f32>(450.0 + 520.0 * sin(0.45 * frame.time - 0.9), 300.0 - 330.0 * cos(0.31 * frame.time), 330.0);
    let toward = normalize(lamp - vec3<f32>(at, 0.0));
    let glint = pow(max(dot(normal, normalize(toward + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 70.0);
    let sweep = (at.x + 0.2 * at.y - (180.0 * frame.time) % 1400.0 + 100.0) / 80.0;

    let worn = 0.86 + 0.14 * sin(at.x * 0.71 + 3.0 * sin(at.y * 0.23)) * sin(at.y * 0.53 + 2.0 * sin(at.x * 0.19));
    var leaf = mix(params.bronze.rgb, params.gold.rgb, smoothstep(0.0, 0.6, said.b));
    leaf = mix(leaf, params.bright.rgb, 0.7 * smoothstep(0.6, 1.0, said.b)) * (1.0 + 0.2 * said.b * said.b);
    leaf *= worn * (0.66 + 0.42 * max(dot(normal, toward), 0.0));
    let fresh = come - said.r;
    let hot = exp(-max(fresh, 0.0) * 22.0) * step(frame.time, params.laying);
    leaf += params.bright.rgb * (0.75 * glint + 0.30 * exp(-sweep * sweep) + 0.8 * hot);

    // The leather it is pressed into: dark at the brink toward the lamp, lit at the other.
    let pressed = smoothstep(0.0, 0.03, come - soft.r / max(soft.a, 0.001));
    let brink = dot(slope, normalize(toward.xy + vec2<f32>(0.0001)));
    let shadow = pressed * clamp(0.40 * soft.a + 0.9 * max(-brink, 0.0), 0.0, 0.8);
    let lit = pressed * 0.16 * max(brink, 0.0);
    let cover = mark.a * smoothstep(0.0, 0.03, fresh);
    let ground = vec4<f32>(params.bright.rgb * lit, shadow);
    return vec4<f32>(min(leaf, vec3<f32>(1.0)), 1.0) * cover + ground * (1.0 - cover);
}
"""

# Goatskin: pebbled by a noise, lit from the upper left, darker toward the edges of the board.
LEATHER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let here = sample(input0, uv).r;
    let lean = sample(input0, uv + unit * vec2<f32>(0.9, 1.1)).r - here;
    let away = length((uv - vec2<f32>(0.46, 0.42)) * vec2<f32>(1.0, 0.86));
    let color = mix(params.oxblood.rgb, params.edge.rgb, smoothstep(0.08, 0.72, away));
    return vec4<f32>(color * (0.80 + 0.45 * here + 1.7 * lean), 1.0);
}
"""


# The tools. Each is drawn about its own origin, and points along x where it points at all.

LEAF = Path.from_svg("M0 0C2.5 -3.6 7 -3.8 11 0C7 3.8 2.5 3.6 0 0ZM2.6 0L8.4 .45L8.4 -.45Z")
BEAD, LOZENGE = Path.circle(0, 0, 1), Path.polygon([(0, -2.4), (2.4, 0), (0, 2.4), (-2.4, 0)])
STAR = shapes.star(6, inner_radius=0.42)
TREFOIL = Path.from_svg("M0 .7L4 .7C3 4.6 7.4 5 7.6 1.6C9.6 3 12.6 1.6 14 0C12.6 -1.6 9.6 -3 7.6 -1.6"
                        "C7.4 -5 3 -4.6 4 -.7L0 -.7Z")


def stem(pen, points, width, when, tone=0.6):
    """A line through close points that is as wide at each as it is told and leans the way it runs.

    It is beads laid closer than they are wide, not a stroke: a stroke has
    one colour from end to end, and here a colour is where in the laying a
    part of the line comes and which way it leans.
    """
    along, down = np.gradient(points, axis=0).T
    pen.instances(BEAD, points, scale=np.broadcast_to(width, len(points)) / 2,
                  fill=laid(when, np.arctan2(down, along) / tau, tone))


def rosette(pen, x, y, radius, petals, when):
    """Petals round a boss, each leaning its own way."""
    turns = tau * np.arange(petals) / petals
    pen.instances(LEAF, np.full((petals, 2), (x, y), float), rotate=turns, scale=radius / 11,
                  fill=laid(when, turns / tau, 0.75))
    pen.instances(BEAD, [(x, y)], scale=0.22 * radius, fill=laid([when], 0.3, 1))


def scrolls(pen, half: float):
    """The vine from a corner to the middle of an edge: a stem over and under circles, and a volute into each."""
    count = SCROLLS[half]
    apart = (half - AXIS) / (count + 0.5)
    radius = apart / 2
    for index in range(count):
        x, side = AXIS + apart * (index + 1), 1 if index % 2 else -1
        begins = (0.12 + 0.8 * index / (count + 1), 0.12 + 0.8 * (index + 1) / (count + 1))

        def around(angle, reach):
            return np.stack([x + reach * np.cos(angle), AXIS + side * reach * np.sin(angle)], axis=-1)

        # The stem goes half way round the circle, and what branches from its end goes on round and inward.
        over, inward = np.linspace(pi, 0, 220), np.linspace(0, -2.35 * pi, 420)
        reach = 6 + (radius - 6) * (1 + inward / (2.35 * pi)) ** 1.15
        stem(pen, around(over, radius), 2.4, np.linspace(*begins, 220))
        stem(pen, around(inward, reach), np.linspace(2.2, 1.0, 420), begins[1] + np.linspace(0, 0.12, 420))
        rosette(pen, x, AXIS, 6.5, 6, begins[1] + 0.12)

        # Leaves on the outer side of both, each leaning on the way its stem goes and smaller as the volute closes.
        angles = np.array([0.84, 0.70, 0.54, 0.36, 0.2, -0.22, -0.42, -0.62, -0.82, -1.02, -1.24, -1.5, -1.8]) * pi
        out = np.interp(-angles, -inward, reach)
        # None grows where a sprig stands, nor where the last scroll meets its mirrored twin in the middle of the edge.
        clear = (angles < (0.8 if index else 1) * pi) & (np.abs(angles) > (0.3 if index == count - 1 else 0) * pi)
        angles, out = angles[clear], out[clear]
        when = np.interp(-angles, (-pi, 0, 2.35 * pi), (*begins, begins[1] + 0.12)) + 0.02
        pen.instances(LEAF, around(angles, out), rotate=side * (angles - 0.9),
                      scale=np.where(angles > 0, 1.1, 0.74) * (0.7 + out / 100),
                      fill=laid(when, slants(len(angles), f"leaf{half}{index}"), 0.55))

        # A sprig in the gap two circles leave, on a stalk from where the vine crosses its axis.
        foot = x - radius
        if index:
            pen.instances(TREFOIL, [(foot, AXIS + side * 11)], rotate=side * pi / 2, scale=0.95,
                          fill=laid([begins[0] + 0.05], 0.1 * index, 0.7))
        pen.instances(BEAD, [(foot, AXIS + side * (radius - 1)), (foot, AXIS - side * (radius - 1))], scale=1.3,
                      fill=laid([begins[0] + 0.05] * 2, 0.4, 0.9))


def edge(pen, half: float):
    """All that runs beside an edge from a corner to its middle: x goes along it, and y in from it."""
    start = FRAME + MEDALLION / 2

    def when(x):
        return 0.55 * (np.asarray(x, float) - start) / (half - start)

    # Three weights of rule.
    for y, width, tone in ((FRAME - 9, 2.4, 0.6), (FRAME + 9, 1.1, 0.5), (FRAME + 24, 0.6, 0.35)):
        x = np.arange(start - 6, half + 0.5, 0.5)
        stem(pen, np.stack([x, np.full_like(x, y)], axis=1), width, when(x), tone)

    # The guilloche: two strands that cross at every node, one of them broken there by turns.
    node = 13
    x = np.arange(start - 4, half + 0.2, 0.3)
    from_middle = (half - x) / node
    nearest = np.rint(from_middle)
    for strand in (0, 1):
        under = (np.abs(from_middle - nearest) < 0.2) & (nearest % 2 == strand)
        y = FRAME + (1 if strand else -1) * 4.6 * np.sin(pi * from_middle)
        stem(pen, np.stack([x, y], axis=1)[~under], 1.7, when(x)[~under], 0.6)
    eyes = np.arange(half - node / 2, start, -node)
    pen.instances(BEAD, np.stack([eyes, np.full_like(eyes, FRAME)], axis=1), scale=1.5,
                  fill=laid(when(eyes), slants(len(eyes), f"eye{half}"), 1))

    # A star, a dash, a bead and a dash, over and over.
    stars = np.arange(half, start + 4, -29.5)
    row = FRAME + 16.5
    pen.instances(STAR, np.stack([stars, np.full_like(stars, row)], axis=1), scale=4.6,
                  fill=laid(when(stars), slants(len(stars), f"star{half}"), 0.8))
    beads = stars[:-1] - 14.75
    pen.instances(LOZENGE, np.stack([beads, np.full_like(beads, row)], axis=1),
                  fill=laid(when(beads), slants(len(beads), f"bead{half}"), 0.9))
    dashes = np.concatenate([beads - 6.6, beads + 6.6])
    pen.instances(Path.rect(-2.4, -0.45, 4.8, 0.9), np.stack([dashes, np.full_like(dashes, row)], axis=1),
                  fill=laid(when(dashes), 0.25, 0.5))

    # Outside the frame a lace of trefoils, large and small by turns.
    crests = np.arange(half, start, -17.5)
    pen.instances(TREFOIL, np.stack([crests, np.full_like(crests, FRAME - 11)], axis=1), rotate=-pi / 2,
                  scale=np.where(np.arange(len(crests)) % 2, 0.8, 1.35),
                  fill=laid(when(crests), slants(len(crests), f"crest{half}"), 0.6))

    scrolls(pen, half)

    # The fillet round the open field, bowed inward, and what stands where two halves meet.
    x = np.arange(FIELD, half + 0.5, 0.5)
    for inset, width in ((0, 1.6), (4, 0.6)):
        bow = FIELD + inset + 11 * np.sin(pi / 2 * (x - FIELD) / (half - FIELD))
        stem(pen, np.stack([x, bow], axis=1), width, 0.5 + 0.4 * (x - FIELD) / (half - FIELD), 0.55)
    for facing in (-1, 1):
        pen.instances(TREFOIL, [(half, AXIS + facing * 9)], rotate=facing * pi / 2, scale=1.05,
                      fill=laid([0.93], 0.5, 0.75))
    pen.instances(STAR, [(half, AXIS)], scale=5.5, fill=laid([0.94], 0.2, 1))


def corner(pen):
    """What a corner has beside its two edges: a ring in which they begin, and the tools about it."""
    turn = np.linspace(0, tau, 420)
    stem(pen, np.stack([AXIS + 30.8 * np.cos(turn), AXIS + 30.8 * np.sin(turn)], axis=1), 2.4, 0.08)
    stem(pen, np.stack([AXIS + 24 * np.cos(turn), AXIS + 24 * np.sin(turn)], axis=1), 0.8, 0.1)
    rosette(pen, AXIS, AXIS, 21, 8, 0.12)
    around = tau * (np.arange(8) + 0.5) / 8
    pen.instances(BEAD, np.stack([AXIS + 18 * np.cos(around), AXIS + 18 * np.sin(around)], axis=1), scale=1.4,
                  fill=laid(0.14, around / tau, 0.9))
    # The scrolls begin at the ring on two sides, so its own tools stand on the diagonal between them.
    for tool, turns, away, scale in ((TREFOIL, [pi / 4], 34, 1.0), (BEAD, [0.12 * pi, 0.38 * pi], 36, 1.3)):
        pen.instances(tool, np.stack([AXIS + away * np.cos(turns), AXIS + away * np.sin(turns)], axis=1), rotate=turns,
                      scale=scale, fill=laid([0.16] * len(turns), 0.35, 0.8))
    pen.instances(STAR, [(FIELD, FIELD)], scale=4.4, fill=laid([0.5], 0.7, 0.9))


def beaded_line(pen):
    """A line of beads down the middle, from the frame through the vine to the panel; the field beside it is bare."""
    for side in (-1, 1):
        for begins, ends in ((FRAME + 28, AXIS - 25), (AXIS + 29, PANEL[1] - 12)):
            beads = HEIGHT / 2 + side * (HEIGHT / 2 - np.linspace(begins, ends, round((ends - begins) / 5.2) + 1))
            pen.instances(BEAD, np.stack([np.full_like(beads, WIDTH / 2), beads], axis=1), scale=1.4,
                          fill=laid(0.94, slants(len(beads), "line"), 0.85))


def cartouche_rules(pen):
    """Two fillets round the vellum, and a flower in each of its scooped corners."""
    x, y, width, height = PANEL
    outline = vellum(width, height).transformed((1, 0, 0, 1, x, y))
    pen.no_fill()
    for away, weight, tone in ((4, 2.6, 0.75), (8.5, 0.8, 0.5)):
        pen.stroke(tuple(laid(0.6, 0.1, tone)))
        pen.stroke_width(weight)
        pen.path(paths.offset(outline, away, linejoin="round"))
    pen.no_stroke()
    for across, down in ((x, y), (x + width, y), (x, y + height), (x + width, y + height)):
        rosette(pen, across, down, 11, 8, 0.7)


def gold(pen: Graphics):
    pen.no_stroke()
    for right in (1, -1):
        for lower in (1, -1):
            with pen.state():
                pen.apply((right, 0, 0, lower, 0 if right > 0 else WIDTH, 0 if lower > 0 else HEIGHT))
                corner(pen)
                edge(pen, WIDTH / 2)
                pen.apply((0, 1, 1, 0, 0, 0))       # the upright edge is the level one with x and y changed about
                edge(pen, HEIGHT / 2)
    beaded_line(pen)
    cartouche_rules(pen)
    # The fillet inside the scallops of the label, which follows them lobe for lobe.
    x, y, width, height = LABEL
    pen.no_fill()
    pen.stroke(tuple(laid(0.5, 0.1, 0.7)))
    pen.stroke_width(1.4)
    pen.path(paths.offset(scalloped(width, height), -3.5, linejoin="round").transformed((1, 0, 0, 1, x, y)))


def corner_piece(pen: Graphics):
    """A turning medallion: a cushion ruled with fine lines, in a wreath of twelve flames."""
    middle = MEDALLION / 2
    cushion = shapes.superellipse(1.6, radius=0.62 * middle, x=middle, y=middle)
    pen.no_fill()
    pen.stroke(tuple(laid(0, 0.3, 0.45)))
    pen.stroke_width(0.8)
    pen.path(brush.hatch(cushion, 3.2, angle="33deg"))
    for path, weight, tone in ((cushion, 2.2, 0.7), (Path.circle(middle, middle, 0.70 * middle), 0.7, 0.5)):
        pen.stroke(tuple(laid(0, 0.8, tone)))
        pen.stroke_width(weight)
        pen.path(path)
    pen.no_stroke()
    turns = tau * np.arange(24) / 24
    rim = np.stack([np.cos(turns), np.sin(turns)], axis=1) * 0.76 * middle + middle
    pen.instances(LEAF, rim[::2], rotate=turns[::2], scale=0.88, fill=laid(0.02, slants(12, "flame"), 0.75))
    pen.instances(BEAD, rim[1::2], scale=1.3, fill=laid(0.02, slants(12, "pearl"), 0.95))


# The panel.


def vellum(width, height):
    return shapes.inset(width, height, corner_radius=17, corner_shape="scoop")


def scalloped(width, height, lobe=12):
    """A box whose sides are runs of small lobes."""
    inset = lobe / 2
    corners = [(inset, inset), (width - inset, inset), (width - inset, height - inset), (inset, height - inset)]
    path = Path()
    path.move_to(*corners[0])
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        length = abs(x1 - x0) + abs(y1 - y0)
        along, down, lobes = (x1 - x0) / length, (y1 - y0) / length, round(length / lobe)
        for index in range(lobes):
            middle, end = (index + 0.5) * length / lobes, (index + 1) * length / lobes
            path.quadratic_curve_to(x0 + along * middle + down * 0.6 * lobe, y0 + down * middle - along * 0.6 * lobe,
                                    x0 + along * end, y0 + down * end)
    path.close()
    return path


def frieze(pen: Graphics):
    """Sixteen painted stones, each cut to four facets, on a hairline."""
    pen.stroke(INK)
    pen.stroke_width(0.5)
    pen.line(0, 8, pen.width, 8)
    pen.no_stroke()
    for index in range(16):
        with pen.state():
            pen.translate(9 + 18 * index, 8)
            pen.fill(INK)
            pen.polygon([(0, -7), (7, 0), (0, 7), (-7, 0)])
            for facet, light in (([(-6, 0), (0, -6), (0, 0)], "#ffffff80"), ([(0, -6), (6, 0), (0, 0)], "#ffffff26"),
                                 ([(6, 0), (0, 6), (0, 0)], "#00000059"), ([(0, 6), (-6, 0), (0, 0)], "#0000001a")):
                for color in (GEMS[index % 4], light):
                    pen.fill(color)
                    pen.polygon(facet)
            pen.fill("#ffffffcc")
            pen.circle(-1.8, -2.2, 0.8)


def strewn(pen: Graphics):
    """Thirty specks of leaf that came off on the vellum, one to a cell and off its middle."""
    cells = np.stack(np.divmod(np.arange(30), 6), axis=1)[:, ::-1]
    off = np.stack([slants(30, "across"), slants(30, "down")], axis=1)
    pen.no_stroke()
    pen.fill("#8a5a1e66")
    pen.instances(shapes.star(4, inner_radius=0.4), (cells + 0.15 + 0.7 * off) * (pen.width / 6, pen.height / 5),
                  scale=1.8)


def pressed(pen: Graphics):
    """What is stamped in the wax: a ring and a flower of six, each line dark on one side and lit on the other."""
    pen.no_fill()
    for off, color in ((-0.5, "#00000059"), (0.5, "#ffffff40")):
        with pen.state():
            pen.translate(22 + off, 22 + off)
            pen.stroke(color)
            pen.circle(0, 0, 13)
            for turn in range(6):
                pen.rotate(tau / 6)
                pen.path(LEAF)


SHEET = [
    rule(":root", font_family="Hoefler Text, Garamond, Georgia, serif", color=INK),
    rule(".over, .inlay, .panel, .label, .sheen", position="absolute"),
    rule(".over", inset=0),
    # The dark onlays the frame and the corner pieces are tooled on.
    rule(".band", position="absolute", inset=FRAME - 9, border=(18, "solid", DARK)),
    rule(".inlay", width=MEDALLION - 14, height=MEDALLION - 14, border_radius=MEDALLION, background="#2e190d",
         box_shadow=Shadow(0, 0, 3, 1, color="#00000099")),
    rule(".panel", left=PANEL[0], top=PANEL[1], width=PANEL[2], height=PANEL[3], border_shape=vellum,
         padding=(90, 34, 0), gap=9, align_items="center", box_shadow=[
             Shadow(0, 0, 26, color="#6b3f1290", inset=True), Shadow(0, 5, 16, color="#000000b0")]),
    rule(".label", left=LABEL[0], top=LABEL[1], width=LABEL[2], height=LABEL[3], border_shape=scalloped,
         background=linear_gradient("#6b191c", "#471013"), align_items="center", justify_content="center",
         box_shadow=[Shadow(0, 1, 4, color="#2a100880"), Shadow(0, 0, 9, color="#1a040680", inset=True)]),
    rule(".name", font_size=35, letter_spacing=6, padding_left=6, text_box_trim="trim-both",
         text_box_edge="cap alphabetic"),
    rule(".bloom", color="#ffc864", text_stroke=(2, "#ffc864"), blur=6, mix_blend_mode="plus-lighter"),
    rule(".seal", position="relative", width=44, height=44, background="#6f4720",
         border_shape=shapes.star(12, inner_radius=0.72), transition="background 600ms", stroke="#e8c678",
         stroke_width=1.2),
    rule(".seal.warm", background=RUBRIC),
    rule(".motto", font_size=13.5, line_height=1.32, text_align="justify"),
    rule(".closing", font_size=12.5, font_style="italic", color=RUBRIC, letter_spacing=0.2),
    rule(".sheen", top=0, left=-200, width=220, height="100%", skew_x="-12deg", mix_blend_mode="plus-lighter",
         background=linear_gradient("to right", "#ffd98a00", "#ffd98a30", "#ffd98a00")),
]


def flare(time: float) -> float:
    """How bright the bosses are: they come up as the gold is laid, and flash at every fourth second."""
    if time < 4:
        return min(time / 1.3, 1)
    return motion.tween(time % 4, 1, 0.55, 1.1, easing="quint-out")


@sketch(size=(WIDTH, HEIGHT), capture_at=6)
def flourish():
    time = use_time()
    corners = [(x, y) for y in (FRAME, HEIGHT - FRAME) for x in (FRAME, WIDTH - FRAME)]

    def turning(index: int, x: float, y: float):
        way = 1 if index in (0, 3) else -1
        return box(
            canvas(corner_piece, position="absolute", inset=0),
            box(position="absolute", inset=MEDALLION / 2 - 10, border_shape=shapes.star(8, inner_radius=0.5),
                background=tuple(laid(0.02, 0.15 * index, 1)), opacity=computed(lambda: flare(time()))),
            position="absolute", left=x - MEDALLION / 2, top=y - MEDALLION / 2, width=MEDALLION, height=MEDALLION,
            rotate=computed(lambda: way * tau * 7 / 360 * time()),
            scale=computed(lambda: 1 + 0.05 * sin(1.3 * time() + index * pi / 2)))

    # Everything that is gold, in the colours of `laid`. The program over it reads the time. The label and the name
    # are laid out here and again in the page, for the leather and the glow under the gold: the classes "label" and
    # "name" place both, so what moves one belongs in them.
    name = text(NAME, classes="name", color=tuple(laid(0.1, 0, 1)), transition="translate_y 1s quint-out",
                starting_style=dict(translate_y=-18))
    gilt = Tree(WIDTH, HEIGHT, stylesheet=SHEET)
    gilt.render([canvas(gold, classes="over"), [turning(index, *at) for index, at in enumerate(corners)],
                 box(name, classes="label", background="transparent", box_shadow=None)])
    metal = shader(GILDING, gilt, stack(gilt).blurred(0.9), gold=GOLD, bright=BRIGHT, bronze=BRONZE,
                   laying=LAYING, span=1.15)

    motes = np.random.default_rng(4).uniform((0, 0, 7, 0), (WIDTH, HEIGHT, 12, tau), (90, 4))

    def dust(pen: Graphics):
        x, y, speed, phase = motes.T
        at = np.stack([(x + speed * time()) % WIDTH, y + 10 * np.sin(0.7 * time() + phase)], axis=1)
        glow = 0.08 + 0.5 * (0.5 + 0.5 * np.sin(1.6 * time() + 3 * phase)) ** 3
        pen.no_stroke()
        pen.instances(BEAD, at, scale=0.5 + 0.09 * (speed - 7) ** 1.5, blend_mode="plus-lighter",
                      fill=np.column_stack([np.full((90, 3), (1, 0.84, 0.5)), glow]))

    grain = fills.turbulence(type="fractalNoise", base_frequency=0.32, num_octaves=3, seed=5)
    calf = fills.turbulence("#c5a970", ("#dcc798", 0.45), ("#ead9b0", 0.75), type="fractalNoise",
                            base_frequency=0.022, num_octaves=4, seed=7)
    initial, _, rest = MOTTO.partition(" ")
    panel = box(
        canvas(strewn, position="absolute", inset=22),
        box(canvas(pressed, position="absolute", inset=0),
            classes=["seal", {"warm": computed(lambda: int(time() / 4) % 2 == 1)}],
            scale=computed(lambda: 1 + 0.06 * sin(1.1 * time())), paint=[paint.box, paint.bevel(depth=1.2, size=4)]),
        text(span(initial, initial_letter=2, color=RUBRIC, letter_spacing=3), rest, classes="motto"),
        canvas(frieze, width=288, height=16),
        text(CLOSING, classes="closing"), classes="panel", background=calf)

    return box(
        image(shader(LEATHER, grain, oxblood=OXBLOOD, edge=EDGE), classes="over"),
        box(classes="band"),
        [box(classes="inlay", left=x - MEDALLION / 2 + 7, top=y - MEDALLION / 2 + 7) for x, y in corners],
        panel,
        box(text(NAME, classes="name bloom", transition="opacity 1.2s linear", starting_style=dict(opacity=0)),
            classes="label"),
        box(classes="sheen", translate_x=computed(lambda: 180 * time() % 1400 - 100)),
        image(metal, classes="over"),
        canvas(dust, classes="over"),
        background=EDGE, stylesheet=SHEET, overflow="hidden")
