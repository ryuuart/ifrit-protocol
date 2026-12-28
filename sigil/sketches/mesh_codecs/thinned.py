"""The new volute in fewer and fewer triangles: half of each in the light and half as the lines it is made of, and how far it moved."""

from typing import NamedTuple

import numpy as np

from sigil import Graphics, io, kit, scales, solids
from sigil.elements import Element, box, canvas, text
from sigil.plot import dots, label, line, rules
from sigil.world import Mesh, camera, material, model, texture

from mesh_codecs import writers
from mesh_codecs.drawing import ASH, INK, PAPER, RED
from mesh_codecs.dyed import dyed
from mesh_codecs.fewer import away, crossed, fewer
from mesh_codecs.pictures import picture
from mesh_codecs.relief import REACH, VOLUTE
from mesh_codecs.shelf import LOST, Shelf, counted, weighed
from mesh_codecs.skin import facing
from mesh_codecs.stone import RIDGE, mill, pieces

GOALS = 50_000, 25_000, 12_000, 6_000, 3_000, 1_500, 600
SHOWN = 25_000, 6_000, 1_500, 600       # those of them that have pictures
WIDE, HIGH = 256, 330
SEEN = 0.236                            # how much of the stone a picture is high
MAPPED = 300, 386                       # the drawing that says how the full surface faced
FULL = 0.5                              # millimetres off at which a map is fully red
PLINTH, FACE = 0.051, 0.044             # how high the block at the foot is, and the flat of it above its lowest point
FACETED = material("#e4e0d8", roughness=0.62)


class Step(NamedTuple):
    """The volute in so many triangles, and how far each of the first points lies from it, in millimetres."""

    points: np.ndarray
    triangles: np.ndarray
    moved: np.ndarray

    @property
    def count(self) -> int:
        return len(self.triangles)


class Reduced:
    """The volute, about its own middle, as it was cut and at each count, and which of its first points are of which part."""

    def __init__(self) -> None:
        made = pieces()["volute"]
        x, y, _ = made.points.T
        broken, front = mill().outside(made.points) < -LOST, made.normals[:, 2] > 0.3
        plinth, scroll = y < PLINTH, np.hypot(x - VOLUTE[0], y - VOLUTE[1]) < REACH
        self.parts = {"the break": broken, "the scroll": ~broken & front & scroll & ~plinth, "the leaves": ~broken & front & ~scroll & ~plinth, "the plinth, with the mill's marks": ~broken & front & plinth}
        self.made = made.moved(-(made.points.min(0) + made.points.max(0)) / 2)
        self.first = Step(self.made.points, self.made.triangles, np.zeros(len(made.points)))
        self.steps, step = {}, self.first
        for goal in GOALS:
            points, triangles = fewer(step.points, step.triangles, goal)
            step = self.steps[goal] = Step(points, triangles, 1000 * away(self.made.points, points, triangles))


def from_front(points, across: float = WIDE, up: float = HIGH):
    """Where on a picture each place is, seen straight from the front with no perspective."""
    unit = up / SEEN
    return np.column_stack([across / 2 + unit * points[:, 0], up / 2 - unit * points[:, 1]])


def lines_of(points, triangles) -> Element:
    """The right half of a surface as the edges of its triangles, the nearer over the farther."""
    front = crossed(points, triangles)[:, 2] > 0
    corners = points[triangles[front]]
    corners = corners[corners[:, :, 0].max(1) > 0]
    corners = corners[np.argsort(corners[:, :, 2].mean(1))]
    places = from_front(corners.reshape(-1, 3)).reshape(-1, 3, 2) - (WIDE / 2, 0)
    width = 0.75 if len(corners) < 2500 else 0.5 if len(corners) < 8000 else 0.3

    def draw(pen: Graphics) -> None:
        pen.fill(PAPER)
        pen.stroke(INK)
        pen.stroke_width(width)
        for triangle in places.tolist():
            pen.polygon(triangle)

    # What a triangle has to the left of the middle is cut off there, so that the other half stays lit.
    return box(canvas(draw, width=WIDE / 2, height=HIGH), position="absolute", left=WIDE / 2, top=0, width=WIDE / 2, height=HIGH, overflow="hidden")


def in_two(points, triangles) -> Element:
    """A surface half lit, each of its triangles flat, and half in lines."""
    corners = points[triangles]
    mesh = Mesh.triangles(corners.reshape(-1, 3), np.arange(3 * len(corners)), np.repeat(crossed(points, triangles), 3, 0) + (0, 0, 1e-15))
    seen = camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
    lit = picture(model(mesh, material=FACETED), height=HIGH, view=seen, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)
    return box(box(lit, position="absolute", left=0, top=0, width=WIDE, height=HIGH), lines_of(points, triangles), classes="picture", width=WIDE, height=HIGH)


def map_of(made, moved) -> Element:
    """The first surface, white where the new one lies on it and red where that lies half a millimetre off or more."""
    ink, ground = np.array((0.86, 0.0, 0.16)), np.array((0.95, 0.94, 0.91))
    mesh = Mesh.triangles(made.points, made.triangles.ravel(), made.normals)
    seen = camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
    return picture(dyed(mesh, ground + (ink - ground) * np.clip(moved / FULL, 0, 1)[:, None] ** 0.6), height=HIGH * 0.8, view=seen, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)


def on_front(points):
    """Where on a drawing laid flat over the volute from the front each place is."""
    return from_front(points) / (WIDE, HIGH)


def spread(on_texture, values, across: int, up: int):
    """Numbers given at points as rows of a drawing, each where its point is on a texture, and between them what is nearest about."""
    values = np.asarray(values, float).reshape(len(on_texture), -1)
    column, row = ((on_texture[:, place] * size).astype(int).clip(0, size - 1) for place, size in ((0, across), (1, up)))
    cell, count = row * across + column, up * across
    weight = np.bincount(cell, minlength=count).astype(float)
    total = np.stack([np.bincount(cell, values[:, part], count) for part in range(values.shape[1])], axis=1)
    weight, total = weight.reshape(up, across), total.reshape(up, across, -1)
    for _ in range(24):                                     # what has none takes it of its neighbours
        empty = weight == 0
        if not empty.any():
            break
        near = sum(np.roll(weight, way, axis) for axis in (0, 1) for way in (-1, 1))
        sums = sum(np.roll(total, way, axis) for axis in (0, 1) for way in (-1, 1))
        weight, total = np.where(empty, near, weight), np.where(empty[..., None], sums, total)
    return total / np.maximum(weight, 1e-9)[..., None]


def baked(made, points, triangles):
    """The way the full surface faces, as a drawing for the lesser one to wear: told from how that one faces at the same place."""
    across, up = MAPPED
    front = made.normals[:, 2] > 0
    full = spread(on_front(made.points[front]), made.normals[front], across, up)
    normals, own = facing(points, triangles), np.zeros((up, across, 3))
    own[..., 2] = 1
    high = np.full((up, across), -np.inf)
    places = on_front(points) * (across, up) - 0.5
    for triangle in triangles[crossed(points, triangles)[:, 2] > 0]:
        corners = places[triangle]
        low, top = np.maximum(np.floor(corners.min(0)).astype(int), 0), np.minimum(np.ceil(corners.max(0)).astype(int) + 1, (across, up))
        if (top <= low).any():
            continue
        x, y = np.meshgrid(np.arange(low[0], top[0]), np.arange(low[1], top[1]))
        (ax, ay), (bx, by), (cx, cy) = corners
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        second, third = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole, ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
        shares = np.stack([1 - second - third, second, third], axis=-1)
        depth, part = shares @ points[triangle][:, 2], np.s_[low[1]:top[1], low[0]:top[0]]
        nearer = (shares.min(-1) >= -0.02) & (depth > high[part])
        high[part][nearer] = depth[nearer]
        own[part][nearer] = (shares @ normals[triangle])[nearer]

    def one_long(ways):
        return ways / np.maximum(np.linalg.norm(ways, axis=-1, keepdims=True), 1e-9)

    # The drawing goes to the right along x, and its green is up along y, as far as the surface lets them.
    own, full = one_long(own), one_long(full)
    right = one_long(np.array((1.0, 0, 0)) - own * own[..., :1])
    upward = np.cross(own, right)
    told = one_long(np.stack([(full * way).sum(-1) for way in (right, upward, own)], axis=-1))
    # Where another part hides the one below it, the two of them say nothing of each other.
    told[told[..., 2] < 0.45] = 0, 0, 1
    return texture(io.image(np.ascontiguousarray(0.5 + 0.5 * told).astype("f4")), across, up)


def kept_as_light(reduced: Reduced) -> Element:
    """Fifteen hundred triangles that wear how the whole surface faced, from the front and from the side."""
    points, triangles, _ = reduced.steps[1_500]
    mesh = Mesh.triangles(points, triangles.ravel(), facing(points, triangles), on_front(points))
    worn = material("#e4e0d8", roughness=0.62, normal_texture=baked(reduced.made, points, triangles))
    whole = Mesh.triangles(reduced.made.points, reduced.made.triangles.ravel(), reduced.made.normals)

    def seen(body, side: bool) -> Element:
        view = camera((1.05, 0.34, 0.62), (0.010, -0.004, 0), fov="11.6deg") if side else camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
        return picture(body, height=HIGH, view=view, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)

    count = f"{len(triangles):,}"
    return kit.comparison(
        kit.figure(seen(model(mesh, material=FACETED), False), label=f"{count}, bare", code="facing(points, triangles)", caption="It is lit as one curve. The mill's marks and the edges of the fillets went with the triangles."),
        kit.figure(seen(model(mesh, material=worn), False), label=f"{count}, with a drawing of the rest", code="normal_texture=baked(...)", caption="At every place the drawing says how the full surface faced there. In the light it is whole again, but for specks where one fillet hides the next."),
        kit.figure(seen(model(mesh, material=worn), True), label="The same, from the side", code="normal_texture=baked(...)", caption="From here the outline gives it away. It is as coarse as the triangles are, whatever they wear."),
        kit.figure(seen(model(whole, material=FACETED), True), label=f"{len(reduced.made.triangles):,}, from there", code="Mesh.triangles(...)", caption="This has every triangle that the mill was given, and the outline that it cut."))


def crossing(steps, limit: float) -> float | None:
    """The fewest triangles with which no point is farther off than a limit, read between the counts, or None if none of them has enough."""
    counts, most = [step.count for step in steps][::-1], [float(step.moved.max()) for step in steps][::-1]
    return None if most[-1] > limit else float(np.exp(np.interp(-np.log(limit), -np.log(most), np.log(counts))))


def far_against_few(reduced: Reduced) -> Element:
    """How far the farthest point and the point in the middle of the order have moved at each count, with lengths a maker knows, and where they are crossed."""
    steps = list(reduced.steps.values())
    crossed_at = {name: crossing(steps, high) for high, name in KNOWN}
    layers = [layer for (high, name), start in zip(KNOWN, (4600, 1750, 1750)) for layer in (
        rules(y=high, stroke=ASH, stroke_dasharray=(3, 3)),
        label(name, start, high, text_align="left", offset=(0, -8), font_size=11, color=ASH))]
    marks = [(count, high) for high, name in KNOWN if (count := crossed_at[name])]
    farthest, half = ([(step.count, float(over(step.moved))) for step in steps] for over in (np.max, np.median))
    chart = kit.chart(farthest, line(half, stroke=ASH), *layers, dots(marks, radius=4, fill=RED),
                      *(label(f"{round(count, -2):,.0f}", count, high, text_align="left", offset=(8, -9), font_size=12, font_weight=700, color=RED) for count, high in marks),
                      label("the farthest point", 1000, farthest[-1][1], text_align="left", font_size=12, font_weight=500),
                      label("half the points", 2100, 0.018, text_align="right", font_size=12, font_weight=500, color=ASH),
                      x=scales.log((450, 60_000)), y=scales.log((0.0003, 10)), x_ticks={600: "600", 1500: "1,500", 6000: "6,000", 25_000: "25,000"},
                      y_ticks={0.001: "0.001", 0.01: "0.01", 0.1: "0.1", 1: "1", 10: "10 mm"}, height=400)
    said = [f"It takes about {round(count, -2):,.0f} triangles to keep every point within {name}." if (count := crossed_at[name]) else
            f"Not even {steps[0].count:,} keep every point within {name}: the farthest is {steps[0].moved.max():.2f} mm off." for _, name in KNOWN]
    return box(chart, text(" ".join(said), classes="caption"), gap=10)


def thinned(shelf: Shelf) -> Element:
    """The row of five, the chart, a map of each with what moved, and what a drawing keeps."""
    reduced = Reduced()
    first, shown = reduced.first.count, [reduced.steps[goal] for goal in SHOWN]
    size = len(writers.stl(*reduced.first[:2]))
    figures = [kit.figure(in_two(*reduced.first[:2]), label=f"{first:,} triangles", caption=f"It is {weighed(size)} as an .stl. {first - counted(solids.read(shelf.volute))[1]} of them have no area, and are left out when it is read.")]
    figures += [kit.figure(in_two(step.points, step.triangles), label=f"{step.count:,} triangles",
                           caption=f"{step.count / first:.1%} of them, {weighed(len(writers.stl(*step[:2])))}. Half the points moved less than {np.median(step.moved):.3f} mm, and the farthest {step.moved.max():.1f}.") for step in shown]
    halves = {name: [float(np.median(step.moved[part])) for step in shown] for name, part in reduced.parts.items()}

    def block(step: Step) -> int:
        """How many triangles the face of the plinth is made of."""
        across = crossed(step.points, step.triangles)
        level = step.points[step.triangles][:, :, 1].mean(1) - reduced.made.points[:, 1].min()
        return int(((across[:, 2] > 0.8 * np.linalg.norm(across, axis=1)) & (level < FACE)).sum())

    captions = ("What is curved or broken gives first, all of it much alike. The plinth stands as it was cut, marks and all.",
                "The scroll has gone about four times as far. In the plinth long triangles still run along the marks.",
                f"Now the marks are gone: what was the face of the plinth is {block(shown[2])} triangles.",
                f"Nothing is where it was. The face of the plinth is {block(shown[3])} triangles.")
    maps = [kit.figure(map_of(reduced.made, step.moved), label=f"{step.count:,}", caption=caption) for step, caption in zip(shown, captions)]
    table = kit.table([(name, *("under 0.001" if value < 0.0005 else f"{value:.3f}" for value in values)) for name, values in halves.items()],
                      heads=("half of it moved less than, in mm", *(f"{step.count:,}" for step in shown)), grid_template_columns="260px repeat(4, 1fr)")
    return box(
        kit.comparison(*figures),
        kit.columns(
            box(kit.section("How far, against how few", far_against_few(reduced), minor=True, note="Every point of the first, to the nearest triangle."), min_width=0),
            box(kit.section("Where it moved", box(kit.comparison(*maps), table, gap=14), minor=True, note="White: where it was. Full red: half a millimetre off, or more."), min_width=0),
            spans=(4, 8)),
        kit.section("What goes from the shape may stay as light", kept_as_light(reduced), minor=True),
        gap=22)


#: Lengths a maker knows, in millimetres.
KNOWN = (0.05, "what a finger feels on polish"), (0.2, "a printer's layer"), (1000 * RIDGE, "the ridge that the mill left")
