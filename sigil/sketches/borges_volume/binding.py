"""How a volume is bound: quires sewn round hemp cords, pasteboard laced to the cords, and one calf skin over all.

The cords stand up under the skin as five bands. A frame of pasteboard was laid on each cover while iron water was knocked off a
brush over it, so what lay under the frame stayed plain; the edges of the frame were then run round with a hot tool. Gold leaf was
laid on the back and pressed in with others. Whatever stands proud has been rubbed ever since: there the gold goes first, then the
grain of the skin. All drawings here are in millimetres, all places in centimetres.
"""

from math import cos, pi, sin

import numpy as np

from sigil import Graphics, Path, color, paths
from sigil.compositor import shader
from sigil.curves import curve, tube
from sigil.solids import extrude
from sigil.surface import normal
from sigil.world import cuboid, group, material, model, plane, texture

from .lying import LEAVES
from .pages import QUIRE, ROMAN, edges
from .surface import lengths, sheet

BOARD, SQUARE, SKIN = 0.3, 0.4, 0.1                          # the pasteboard, how far it stands out past the leaves, and the calf
CORDS = np.linspace(0.14, 0.83, 5)                           # where they are, as shares of the back from its head to its tail

#: Calf after a hundred years of hands. ``input0`` is what was done to the skin and ``input1`` what was pressed into it: red where
#: there was gold, green how proud a place stands and blue how deep a tool went. It answers the colour, the height or the shine.
CALF = """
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
// How near a place is to the line between two cells: skin that has dried cracks along such lines.
fn cracks(p: vec2<f32>) -> f32 {
    let i = floor(p); var first = 9.0; var second = 9.0;
    for (var y = -1; y < 2; y++) { for (var x = -1; x < 2; x++) {
        let cell = i + vec2(f32(x), f32(y));
        let away = length(cell + 0.15 + 0.7 * vec2(hash(cell), hash(cell + 57.0)) - p);
        if away < first { second = first; first = away; } else if away < second { second = away; }
    } }
    return 1.0 - smoothstep(0.02, 0.14, second - first);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size + params.seed;
    let facts = sample(input1, uv);
    let skin = cloud(at * 0.045) - 0.5;
    let small = cloud(at * 0.6 + 40.0) - 0.5;
    // Rubbing is by strokes of cloth and shelf, so what it leaves lies in streaks along the back.
    let strokes = cloud(vec2(at.x * 0.10, at.y * 0.9) + 90.0) - 0.5;
    let rubbed = smoothstep(0.34, 0.86, facts.g + 0.55 * small + 0.5 * skin + 0.35 * strokes);
    let through = smoothstep(0.80, 1.16, facts.g + 0.7 * small + 0.3 * strokes);
    let dry = cracks(at * vec2(0.50, 0.85) + 1.4 * vec2(cloud(at * 0.3), cloud(at * 0.3 + 9.0))) * smoothstep(-0.05, 0.25, skin + 0.35 * facts.g);
    let gold = facts.r * (1.0 - smoothstep(0.30, 0.52, 0.62 * facts.g * facts.g + 0.75 * (small + 0.5) * 0.6 + 0.4 * strokes + 0.10 * dry));
    let pores = noise(at * 3.2);
    if params.answers == 1.0 {
        // The height: tools and cracks go in, pores a little, and worn skin is smooth.
        let up = 0.60 + 0.12 * small * (1.0 - rubbed) - 0.40 * facts.b * (1.0 - 0.5 * through) - 0.10 * dry - 0.08 * pores * (1.0 - rubbed);
        return vec4(vec3(clamp(up, 0.0, 1.0)), 1.0);
    }
    if params.answers == 2.0 { return vec4(vec3(gold), 1.0); }
    if params.answers == 3.0 { return vec4(vec3(mix(mix(0.62 + 0.3 * small, 0.46, rubbed), 0.92, through) * (1.0 - gold) + 0.30 * gold), 1.0); }
    var color = sample(input0, uv).rgb;
    // The skin is not of one tone: it took more of the dye where the beast's back was, and hands have oiled it since.
    color *= 1.0 + 1.1 * skin + 0.55 * small;
    color = mix(color, vec3(0.42, 0.23, 0.11), 0.55 * rubbed);                   // the dark dressing gone, the tan shows
    color = mix(color, vec3(0.66, 0.46, 0.29) * (0.8 + 0.6 * small), 0.75 * through);   // the grain gone, the flesh of it shows
    color = mix(color, color * 0.34, 0.75 * dry);
    color *= 1.0 - 0.72 * facts.b * (1.0 - facts.r) * (1.0 - 0.7 * through);    // a hot tool browns what it presses
    color = mix(color, vec3(0.95, 0.74, 0.36), gold);
    return vec4(clamp(color, vec3(0.0), vec3(1.0)), 1.0);
}
"""


def calf(skin, pressed, seed, density=2, depth=0.5):
    """The material of a skin that was painted and tooled so."""
    size = dict(size=(skin.width, skin.height), seed=(seed * 7.0, seed * 3.0))
    worn = lambda answers: shader(CALF, skin, pressed, answers=answers, **size)
    sized = lambda drawing: texture(drawing, skin.width, skin.height, density=density)
    return material(color_texture=sized(worn(0)), normal_texture=sized(normal(worn(1), depth=depth)), metallic_texture=sized(worn(2)),
                    roughness_texture=sized(worn(3)), clearcoat=0.12, clearcoat_roughness=0.4, double_sided=True)


# A volume that lies shut.


class Shut:
    """The skin of a shut volume with its back to the reader, spread out: from the edge of the upper board over the back to the edge
    of the lower one."""

    def __init__(self, lying):
        self.long, self.deep, self.tall = lying.long + 2 * SQUARE, lying.wide + SQUARE, lying.block + 2 * (BOARD + SKIN)
        tall, deep = self.tall, self.deep
        around = np.linspace(-0.97, 0.97, 33)
        back = np.column_stack([1.15 * np.sqrt(1 - around**2) - 0.28, -around / 0.97 * (tall / 2 - 0.12) + tall / 2])
        # A board ends short of the back, and in the joint between them the skin lies down.
        cover = np.array([(-deep, tall), (-deep * 0.5, tall), (-3, tall), (-1.6, tall), (-1.0, tall + 0.02), (-0.62, tall + 0.03), (-0.36, tall - 0.05), (-0.16, tall - 0.18)])
        self.section = np.concatenate([cover, back, (cover * (1, -1) + (0, tall))[::-1]])
        self.gone = lengths(self.section)
        self.top, self.foot = self.gone[len(cover)] * 10, self.gone[-len(cover) - 1] * 10
        self.width, self.height = self.long * 10, self.gone[-1] * 10
        self.covers = 6, self.height - deep * 10 + 14        # where on the drawing either cover begins

    def mesh(self):
        """The skin over boards, back and cords."""
        x = np.linspace(0, self.long, 220)
        band = lambda cord: 0.26 * np.exp(-np.abs((x - cord * self.long) / 0.25)**3.0) - 0.06 * np.exp(-((x - cord * self.long) / 0.75)**2)
        rise = sum(band(cord) for cord in CORDS) - 0.10 * np.exp(-(x / 0.3)**2) - 0.10 * np.exp(-((self.long - x) / 0.3)**2)
        middle = (len(self.section) - 1) / 2
        round_ = np.clip(4 * (1 - np.abs(np.arange(len(self.section)) - middle) / 19), 0, 1)
        slope = np.gradient(self.section, axis=0)
        outward = np.column_stack([-slope[:, 1], slope[:, 0]]) / np.hypot(*slope.T)[:, None]
        lifted = self.section[:, None] + outward[:, None] * (rise[None] * round_[:, None])[..., None]
        places = np.dstack([np.broadcast_to(x, lifted.shape[:2]), lifted[..., 1], lifted[..., 0]])
        return sheet(places, np.dstack(np.meshgrid(x / self.long, self.gone / self.gone[-1])))

    def frame(self, cover, inset):
        return Path.rect(6 + inset, cover + inset, self.width - 12 - 2 * inset, self.deep * 10 - 20 - 2 * inset)

    def dyed(self, seed):
        """What the binder did to the colour of the skin: the iron water, and the red label."""
        pen, chance = Graphics(self.width, self.height), np.random.default_rng(seed)
        pen.no_stroke()
        pen.fill("#7a4a26")
        pen.rect(0, 0, self.width, self.height)
        bare = Path.rect(0, 0, self.width, self.height)
        for cover in self.covers:
            bare = paths.subtract(bare, paths.subtract(self.frame(cover, 36), self.frame(cover, 62)))
        with pen.layer():
            pen.fill("#2c170ba8")
            pen.rect(0, 0, self.width, self.height)
            # Where a drop falls the iron turns the tan black. Small ones are many, and here and there two have run together.
            many = int(self.width * self.height * 0.42)
            size = np.minimum(chance.pareto(2.6, many) * 0.26 + 0.14, 1.9)
            shade = np.column_stack([np.tile((0.065, 0.035, 0.022), (many, 1)), chance.uniform(0.15, 0.75, many)])
            pen.instances(Path.circle(0, 0, 1), chance.uniform((0, 0), (self.width, self.height), (many, 2)), scale=size[:, None] * chance.uniform(0.7, 1.3, (many, 2)), fill=shade)
            with pen.layer(blend_mode="destination-in", blur=0.7):
                pen.fill("white")
                pen.path(bare)
        pen.fill("#24120988")                                # the back stood toward the lamps and was blacked again
        pen.rect(0, self.top - 5, self.width, self.foot - self.top + 10)
        pen.fill("#5a1912")
        pen.rect(self.label[0], self.top + 1, self.label[1] - self.label[0], self.foot - self.top - 2)
        return pen

    @property
    def label(self):
        return CORDS[0] * self.width + 6.5, CORDS[1] * self.width - 6.5

    def tooled(self, letters):
        """What was pressed in, as facts: gold in red, how proud a place stands in green, and how deep a tool went in blue."""
        pen = Graphics(self.width, self.height)
        pen.no_stroke()
        pen.fill("#002400")
        pen.rect(0, 0, self.width, self.height)
        high = self.foot - self.top
        with pen.layer(blur=2.2):                            # what hands and shelves come to: corners, edges, joints, caps and cords
            pen.fill("#00a000")
            for cover in self.covers:
                for corner_x in (0, self.width):
                    for corner_y in ((cover - 6) if cover == 6 else cover + self.deep * 10 - 14,):
                        pen.circle(corner_x, corner_y, 15)
            for edge in (0, self.height - 3):
                pen.rect(0, edge, self.width, 3)
            for edge in (0, self.width - 3.5):
                pen.rect(edge, 0, 3.5, self.height)
        with pen.layer(blur=0.9):
            pen.fill("#009600")
            for joint in (self.top, self.foot):
                pen.rect(0, joint - 1.3, self.width, 2.6)
            for cord in CORDS:
                pen.fill("#00b400")
                pen.rect(cord * self.width - 2.0, self.top - 4, 4.0, high + 8)
            pen.fill("#00c800")
            for cap in (0, self.width - 5):
                pen.rect(cap, self.top - 2, 5, high + 4)
        pen.no_fill()
        for cover in self.covers:                            # hot tools with no gold: the edges of the frame, and its mitres
            x, y, wide, tall = self.frame(cover, 0).bounds()
            pen.stroke("#0000ffc0")
            pen.stroke_width(0.8)
            for inset in (36, 38.4, 59.6, 62):
                pen.path(self.frame(cover, inset))
            for across, down in ((0, 0), (1, 0), (0, 1), (1, 1)):
                corner, into = np.array([x + across * wide, y + down * tall]), np.array([1 - 2 * across, 1 - 2 * down])
                pen.line(*(corner + into * 38.4), *(corner + into * 59.6))
            roll = Path.from_svg("M -2.4 0 A 2.4 2.4 0 1 1 2.4 0 M -1 0 A 1 1 0 1 1 1 0")
            steps = lambda room: np.arange(0, room, 5.2)
            level = [(x + 65 + at, y + end) for at in steps(wide - 128) for end in (65, tall - 65)]
            upright = [(x + end, y + 65 + at) for at in steps(tall - 130) for end in (65, wide - 65)]
            pen.stroke_width(0.7)
            pen.instances(roll, np.array(level + upright))
        self.gilt(pen, letters)
        return pen

    def gilt(self, pen, letters):
        """The back: a fillet on either side of every cord, six panels framed, and in each the room that the book is of, six
        sides about a well. Gold is red here and goes in a little, so there is some blue in it."""
        gold, high = "#ff0060", self.foot - self.top
        with pen.layer(blend_mode="plus-lighter"):
            pen.no_fill()
            pen.stroke(gold)
            pen.stroke_width(0.55)
            fillets = [(cord * self.width + side) for cord in CORDS for side in (-5.4, 5.4)] + [cap * self.width + side for cap in (0.012, 0.988) for side in (-0.7, 0.7)]
            pen.lines(np.array([(at, self.top - 1, at, self.foot + 1) for at in fillets]))
            ends = [0.018, *CORDS, 0.982]
            hexagon = lambda r: Path.polygon([(r * cos(k * pi / 3), r * sin(k * pi / 3)) for k in range(6)])
            leaf = Path.from_svg("M 0 0 C 3 0.4 5.6 1.6 7 4.6 C 4.4 3.4 3.4 3.4 4.6 7 C 1.6 5.6 0.4 3 0 0 Z")
            petal = Path.from_svg("M 0 -5.4 C 1.7 -6.6 1.7 -8 0 -9.4 C -1.7 -8 -1.7 -6.6 0 -5.4 Z")
            for panel in range(6):
                left, right = ends[panel] * self.width + 7.4, ends[panel + 1] * self.width - 7.4
                for inset, wide in ((0, 0.7), (1.7, 0.3)):
                    pen.no_fill()
                    pen.stroke_width(wide)
                    pen.rect(left + inset, self.top + 5 + inset, right - left - 2 * inset, high - 10 - 2 * inset)
                if panel == 1:
                    continue
                with pen.state():
                    pen.translate((left + right) / 2, self.top + high / 2)
                    pen.scale(min(1, (right - left) / 36))
                    for r, wide in ((12, 0.8), (10.4, 0.35), (4.6, 0.6)):
                        pen.stroke_width(wide)
                        pen.path(hexagon(r))
                    pen.no_stroke()
                    pen.fill(gold)
                    pen.instances(petal, np.zeros((6, 2)), rotate=np.arange(6) * pi / 3 + pi / 6)
                    pen.instances(Path.circle(0, -13.8, 0.7), np.zeros((6, 2)), rotate=np.arange(6) * pi / 3 + pi / 3)
                    pen.circle(0, 0, 1.3)
                for x, y, turn in ((left + 3.2, self.top + 8.2, 0), (right - 3.2, self.top + 8.2, pi / 2), (right - 3.2, self.foot - 8.2, pi), (left + 3.2, self.foot - 8.2, -pi / 2)):
                    with pen.state():
                        pen.translate(x, y)
                        pen.rotate(turn)
                        pen.path(leaf)
                pen.stroke(gold)
            pen.no_stroke()
            pen.fill(gold)
            pen.text_align("center")
            for index, line in enumerate(letters):
                with pen.state():
                    pen.translate(self.label[0] + (0.40 + 0.42 * index) * (self.label[1] - self.label[0]), self.top + high / 2)
                    pen.rotate(-pi / 2)
                    pen.text(line, 0, 0, font_family=ROMAN, font_size=7.0, letter_spacing=0.7)

    def skin(self, letters, seed):
        """The skin of one volume, no two of which took the dye alike, with its ``letters`` on the back."""
        return calf(self.dyed(seed), self.tooled(letters), seed)

    def volume(self, letters, seed, fore):
        """The whole of it: the skin, which may be changed for another's, and round what: the boards and the leaves between them.
        ``fore`` is how those look from the side."""
        middle, back = self.long / 2, -self.deep / 2 - 0.5
        board = material("#3c2212", roughness=0.75)
        boards = [cuboid(self.long - 0.1, BOARD, self.deep - 1.1, position=(middle, y, back), radius=0.08, material=board) for y in (SKIN + BOARD / 2, self.tall - SKIN - BOARD / 2)]
        leaves = cuboid(self.long - 2 * SQUARE, self.tall - 2 * (SKIN + BOARD), self.deep - 1.2, position=(middle, self.tall / 2, back + 0.1), material=material(roughness=0.95, color_texture=fore))
        coat = model(self.mesh(), material=self.skin(letters, seed))
        return coat, group(coat, *boards, leaves)


# The volume that lies open: its boards, its back and what the quires are sewn to.


def pasteboard(lying, side):
    """The bare board, in millimetres: sheets of rag pulp pasted together. In the pulp are hairs and flecks of what the rags were. The
    skin that is turned in over the rim was wet with paste, and its tan has crept into the board and stopped at a brown line. The
    cords come over the edge at the joint, are frayed out and pasted down, and the paste round each has dried to a mark; and the
    board is creased along the joint, for there the cover is opened."""
    wide, long = lying.wide * 10 - 12, lying.long * 10 - 22
    pen, chance = Graphics(wide, long), np.random.default_rng(3 + side)
    joint, outward = (0, 1) if side > 0 else (wide, -1)
    pen.no_stroke()
    pen.fill("#ab9870")
    pen.rect(0, 0, wide, long)
    # Hairs lie every way, and more of them along the sheet, as it was drawn from the vat.
    hair = [Path.from_svg("M -1 0 C -0.4 0.35 0.3 -0.3 1 0.1"), Path.from_svg("M -1 0.2 C -0.2 -0.4 0.5 0.3 1 -0.2")]
    pen.stroke_linecap("round")
    pen.no_fill()
    for shape, tone, many, thick in ((hair[0], "#6d5636", 2600, 0.10), (hair[1], "#d6c79f", 2600, 0.12), (hair[0], "#4b5a6b", 170, 0.13), (hair[1], "#8a4436", 110, 0.13)):
        for longest in (1.6, 3.4):
            pen.stroke(color.with_alpha(tone, 0.55))
            pen.stroke_width(thick / longest * 1.6)
            pen.instances(shape, chance.uniform((0, 0), (wide, long), (many // 2, 2)), rotate=chance.normal(pi / 2, 0.9, many // 2), scale=chance.uniform(0.4, 1, many // 2) * longest)
    pen.no_stroke()
    fleck = Path.polygon([(-1, -0.2), (0.1, -0.7), (1, 0.2), (-0.1, 0.6)])
    for tone, many in (("#5a4327", 900), ("#cdbb8e", 700), ("#3e3a34", 160)):
        pen.fill(color.with_alpha(tone, 0.7))
        pen.instances(fleck, chance.uniform((0, 0), (wide, long), (many, 2)), rotate=chance.uniform(0, 6.3, many), scale=np.minimum(chance.pareto(2.4, many) * 0.16 + 0.10, 0.9))

    def front(start, end, inward, deep):
        """How far the tan has come from a rim, unevenly: a line of places from one corner to the other."""
        share = np.linspace(0, 1, 90)[:, None]
        steps = np.cumsum(chance.normal(0, 0.55, 90))
        off = deep + steps - np.linspace(steps[0], steps[-1], 90) + 1.2 * np.sin(share[:, 0] * 40 + chance.uniform(0, 6))
        return np.asarray(start) * (1 - share) + np.asarray(end) * share + np.asarray(inward) * np.maximum(off, 1.0)[:, None]
    rim = wide - joint
    for start, end, inward in (((0, 0), (wide, 0), (0, 1)), ((0, long), (wide, long), (0, -1)), ((rim, 0), (rim, long), (-outward, 0))):
        for deep, strong, soft in ((12, 0.30, 2.2), (6, 0.42, 1.6)):
            line = front(start, end, inward, deep)
            with pen.layer(blur=soft):
                pen.no_stroke()
                pen.fill(color.with_alpha("#5d3714", strong))
                pen.path(Path.polygon(np.concatenate([line, [end - np.multiply(inward, 9), start - np.multiply(inward, 9)]])))
        with pen.layer(blur=0.35):                           # it dried last at the line where it stopped, and left the most there
            pen.no_fill()
            pen.stroke("#4a2a0e58")
            pen.stroke_width(0.7)
            pen.path(Path.polygon(front(start, end, inward, 12.5), closed=False))
    for cord in CORDS:
        at = cord * (long + 30) - 15
        turn = np.linspace(0, 2 * pi, 60, endpoint=False)
        far = 1 + 0.10 * np.sin(3 * turn + chance.uniform(0, 6)) + 0.07 * np.sin(7 * turn + chance.uniform(0, 6)) + chance.normal(0, 0.015, 60)
        for size, tone, strong in ((1.0, "#7b6238", 0.45), (0.94, "#c3b286", 0.55)):
            pen.no_stroke()
            pen.fill(color.with_alpha(tone, strong))
            pen.path(Path.polygon(np.column_stack([joint + outward * (24 + 31 * far * size * np.cos(turn)), at + 17 * far * size * np.sin(turn)])))
        pen.no_fill()
        for start in (-2.1, 2.1):                            # the two strands of a cord, and the hemp that each comes apart into
            many = 34
            spread, reach = chance.normal(start * 0.03, 0.17, many), chance.uniform(20, 44, many)
            foot = np.array([joint, at + start])
            neck = foot + np.array([outward * 8, 0])
            tips = neck + np.column_stack([np.cos(spread) * reach * outward, np.sin(spread) * reach])
            for off, tone in ((0.25, "#5c472470"), (0.0, "#dccb9ec0")):
                pen.stroke(tone)
                pen.stroke_width(3.0)
                pen.line(foot[0], foot[1] + off, neck[0], neck[1] + off)
                pen.stroke_width(0.42)
                for tip in tips:
                    bend = (neck + tip) / 2 + chance.normal(0, 0.9, 2)
                    pen.bezier(neck[0], neck[1] + off, *(bend + (0, off)), *(bend + (0, off)), tip[0], tip[1] + off)
    for off, tone, thick in ((5.0, "#4a341c90", 0.7), (5.8, "#e0d1a880", 0.5), (3.2, "#4a341c50", 0.4)):
        pen.stroke(tone)
        pen.stroke_width(thick)
        places = np.column_stack([joint + outward * (off + np.cumsum(chance.normal(0, 0.05, 40))), np.linspace(0, long, 40)])
        pen.path(Path.polygon(places, closed=False))
    return texture(pen, density=3)


def inside(lying, side):
    """The inside of a board: the skin turned in over its rim with a gilt roll, and what it leaves bare of the pasteboard."""
    wide, long = (lying.wide + SQUARE + 0.1) * 10, (lying.long + 2 * SQUARE) * 10
    skin, pressed = Graphics(wide, long), Graphics(wide, long)
    skin.no_stroke()
    skin.fill("#5c3419")
    skin.rect(0, 0, wide, long)
    pressed.no_stroke()
    pressed.fill("#003000")
    pressed.rect(0, 0, wide, long)
    pressed.no_fill()
    pressed.stroke("#ff0050")
    pressed.stroke_width(0.5)
    pressed.rect(0.9, 0.9, wide - 1.8, long - 1.8)
    pressed.stroke_width(1.0)
    pressed.stroke_dasharray([0.7, 0.9])
    pressed.rect(2.4, 2.4, wide - 4.8, long - 4.8)
    bare = lying.wide - 1.2, lying.long - 2.2
    return [plane(wide / 10, long / 10, position=(side * wide / 20, BOARD + 0.004, 0), rotation=(-pi / 2, 0, 0), material=calf(skin, pressed, 5 + side, density=2, depth=0.3)),
            plane(*bare, position=(side * bare[0] / 2, BOARD + 0.010, 0), rotation=(-pi / 2, 0, 0), material=material(roughness=0.95, specular=0.15, color_texture=pasteboard(lying, side)))]


def boards(lying):
    """The two boards, each a group that is put where its leaves have their corner."""
    made = []
    for side in (-1, 1):
        wide, long = lying.wide + SQUARE + 0.1, lying.long + 2 * SQUARE
        slab = cuboid(wide, BOARD, long, position=(side * wide / 2, BOARD / 2, 0), radius=0.07, material=material("#4f2a13", roughness=0.5, clearcoat=0.2))
        made.append(group(slab, *inside(lying, side)))
    return made


def back_lines(lying, left, thrown_up=None):
    """The line on which the quires stand, and the skin of the back as it is bent up under them: lower by the cords, which lie between
    the two, and which are beaten flat toward the boards. The leaves throw the back up at the fold, ``thrown_up`` so far while they are
    not all there."""
    _, corner, up, _ = lying.part(left)
    up = up if thrown_up is None else thrown_up
    _, near, _, _ = lying.part(LEAVES - left)
    fold, foot = np.array([0, BOARD + up]), BOARD - 0.02
    line = np.concatenate([np.linspace((-corner - 0.25, 0.12), (-corner, foot), 5), np.linspace((-corner, foot), fold - (0.12, 0.03), 14)[1:],
                           np.linspace(fold + (0.12, -0.03), (near, foot), 10), np.linspace((near, foot), (near + 0.25, 0.12), 5)[1:]])
    deep = np.clip((line[:, 1] - foot) / max(up, 0.1), 0, 1)
    return line, line - np.column_stack([0 * deep, 0.10 + 0.26 * deep])


def flesh(lying):
    """The inside of the skin of the back, in millimetres across and along: the pale side of it, rough, with the paste that held it to
    the quires brushed over it, and in the paste the print of their folds."""
    wide, long = 60.0, (lying.long + 2 * SQUARE) * 10
    pen, chance = Graphics(wide, long), np.random.default_rng(6)
    pen.no_stroke()
    pen.fill("#8d6238")
    pen.rect(0, 0, wide, long)
    for tone, many in (("#c79a66", 2600), ("#5d3a1c", 1800)):    # the nap of it
        pen.fill(color.with_alpha(tone, 0.35))
        pen.instances(Path.rect(-0.5, -0.06, 1, 0.12), chance.uniform((0, 0), (wide, long), (many, 2)), rotate=chance.normal(pi / 2, 0.5, many), scale=chance.uniform(0.6, 2.2, many))
    for at in np.arange(2, long, 7.5):                       # the brush went across
        pen.fill(color.with_alpha("#d9c79a", float(chance.uniform(0.05, 0.20))))
        pen.rect(chance.uniform(0, 5), at + chance.normal(0, 1), wide - chance.uniform(4, 12), chance.uniform(3, 6.5))
    pen.no_fill()
    for at in np.linspace(3, wide - 3, LEAVES // QUIRE + 1) + chance.normal(0, 0.25, LEAVES // QUIRE + 1):
        for off, tone in ((0, "#4c2f1660"), (0.5, "#e6d6aa38")):
            pen.stroke(tone)
            pen.stroke_width(0.4)
            pen.line(at + off, 6, at + off, long - 6)
    return texture(pen, density=3)


def back_meshes(lying, left, thrown_up=None):
    """The shapes of the back: the skin, the side of it that is turned to the quires, the double cords that these are sewn round, and the
    bands sewn over at head and tail."""
    line, skin = back_lines(lying, left, thrown_up)
    long = lying.long + 2 * SQUARE
    along = lambda run, z, thick: tube(curve([(x, y, z) for x, y in run]), thick, radial_segments=10)
    outline = np.concatenate([skin, (skin - (0, 0.16))[::-1]])
    inner = sheet(np.stack([np.column_stack([skin[:, 0], skin[:, 1] + 0.012, np.full(len(skin), z)]) for z in np.linspace(-long / 2, long / 2, 3)]))
    cords = [along(line[4:-4] - (0, 0.15), (cord - 0.5) * long + beside, 0.13) for cord in CORDS for beside in (0, 0.30)]
    # The band sits on the ends of the quires, just over the skin, so that it is seen in the fold.
    bands = [along(line[4:-4] + (0, 0.10), end * (lying.long / 2 + 0.05), 0.12) for end in (1, -1)]
    return extrude(Path.polygon(np.column_stack([outline[:, 0], -outline[:, 1]])), long, bevel_size=0.03), inner, *cords, *bands


def back(lying, left):
    """The bodies of those shapes."""
    silk = Graphics(200, 8)
    silk.no_stroke()
    for index in range(100):                                 # two threads by turns, each wound twice before it goes under
        silk.fill("#9c2b20" if index % 4 < 2 else "#e6d08c")
        silk.rect(index * 2, 0, 1.7, 8)
    hemp = material("#c9b48a", roughness=0.95)
    looks = [material("#6b3a1a", roughness=0.55, clearcoat=0.2), material(roughness=0.95, specular=0.15, color_texture=flesh(lying)), *[hemp] * 10,
             *[material(roughness=0.6, color_texture=texture(silk, density=4))] * 2]
    return [model(mesh, material=look) for mesh, look in zip(back_meshes(lying, left), looks, strict=True)]


def thread(lying):
    """The linen thread of a quire, which is seen in the fold where the book lies open at its middle: it comes in through the fold beside
    a cord, runs on to the next and goes out again round it."""
    long, up = lying.long + 2 * SQUARE, BOARD + lying.part(LEAVES // 2)[2]
    holes = np.concatenate([[-lying.long / 2 + 1.3], *[((cord - 0.5) * long - 0.05, (cord - 0.5) * long + 0.35) for cord in CORDS], [lying.long / 2 - 1.3]])
    # The lamps do not reach down there: what light it has the two pages throw on it.
    linen, runs = material("#d9cba4", roughness=0.8, emissive="#d9b884", emissive_strength=7 / (998 * pi)), []
    for start, end in zip(holes[::2], holes[1::2], strict=True):
        z = np.linspace(start, end, 12)
        runs.append(model(tube(curve([(0.0, up + 0.075 - 0.16 * abs(2 * share - 1)**14, at) for share, at in zip(np.linspace(0, 1, 12), z, strict=True)]), 0.04, radial_segments=8), material=linen))
    return group(*runs, visible=False)


def fore_edges(lying):
    """The two edges of the leaves, along the tail and the head and along the fore edge."""
    return [edges(long, lying.leaf, seed) for long, seed in ((lying.wide, 2), (lying.long, 5))]
