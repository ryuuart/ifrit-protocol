"""The new volute in fewer and fewer triangles: half of each in the light and half as the lines it is made of, and how far it moved."""

import numpy as np

from sigil import Graphics, io, kit, scales, solids
from sigil.elements import Element, box, canvas
from sigil.plot import label, rules
from sigil.world import Mesh, camera, material, model, texture

from mesh_codecs import writers
from mesh_codecs.drawing import ASH, INK, PAPER
from mesh_codecs.fewer import away, crossed, fewer
from mesh_codecs.pictures import picture
from mesh_codecs.shelf import Shelf, counted, weighed
from mesh_codecs.skin import facing
from mesh_codecs.stone import pieces
from mesh_codecs.weather import laid, spread

GOALS = 25_000, 6_000, 1_500, 600
ASKED = 9000                            # how many of the first points are asked how far they are from each
WIDE, HIGH = 256, 330
SEEN = 0.236                            # how much of the stone a picture is high
MAPPED = 300, 386                       # the drawing that says how the full surface faced
FACETED = material("#e4e0d8", roughness=0.62)


class Reduced:
    """The volute, about its own middle, at each count, with how far the first points lie from it in millimetres."""

    def __init__(self) -> None:
        made = pieces()["volute"]
        self.middle = (made.points.min(0) + made.points.max(0)) / 2
        self.made = made.moved(-self.middle)
        chance = np.random.default_rng(4)
        self.asked = self.made.points[chance.choice(len(self.made.points), ASKED, replace=False)]
        self.steps, step = [(self.made.points, self.made.triangles)], (self.made.points, self.made.triangles)
        for goal in GOALS:
            step = fewer(*step, goal)
            self.steps.append(step)
        self.moved = [np.zeros(ASKED), *(1000 * away(self.asked, *step) for step in self.steps[1:])]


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

    return canvas(draw, position="absolute", left=WIDE / 2, top=0, width=WIDE / 2, height=HIGH)


def in_two(points, triangles) -> Element:
    """A surface half lit, each of its triangles flat, and half in lines."""
    corners = points[triangles]
    mesh = Mesh.triangles(corners.reshape(-1, 3), np.arange(3 * len(corners)), np.repeat(crossed(points, triangles), 3, 0) + (0, 0, 1e-15))
    seen = camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
    lit = picture(model(mesh, material=FACETED), height=HIGH, view=seen, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)
    return box(box(lit, position="absolute", left=0, top=0, width=WIDE, height=HIGH), box(background=PAPER, position="absolute", left=WIDE / 2, top=0, width=WIDE / 2, height=HIGH),
               lines_of(points, triangles), classes="picture", width=WIDE, height=HIGH)


def map_of(made, asked, moved) -> Element:
    """The first surface, white where the new one lies on it and red where it lies more than half a millimetre off."""
    share = np.clip(moved / 0.5, 0, 1)[:, None] ** 0.6
    ink, ground = np.array((0.86, 0.0, 0.16)), np.array((0.95, 0.94, 0.91))
    front = asked[:, 2] > np.interp(asked[:, 0], (-0.08, 0.08), (-0.02, -0.02))
    drawing = laid(on_front(asked[front]), (ground + (ink - ground) * share)[front], 84, 108)
    mesh = Mesh.triangles(made.points, made.triangles.ravel(), made.normals, on_front(made.points))
    seen = camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
    return picture(model(mesh, material=material(color_texture=drawing, roughness=0.8)), height=HIGH * 0.8, view=seen, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)


def on_front(points):
    """Where on a drawing laid flat over the volute from the front each place is."""
    return from_front(points) / (WIDE, HIGH)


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
    return texture(io.image(np.ascontiguousarray(0.5 + 0.5 * told).astype("f4")), across, up)


def kept_as_light(reduced: Reduced) -> Element:
    """Fifteen hundred triangles that wear how the whole surface faced, from the front and from the side."""
    points, triangles = reduced.steps[3]
    mesh = Mesh.triangles(points, triangles.ravel(), facing(points, triangles), on_front(points))
    worn = material("#e4e0d8", roughness=0.62, normal_texture=baked(reduced.made, points, triangles))
    whole = Mesh.triangles(reduced.made.points, reduced.made.triangles.ravel(), reduced.made.normals)

    def seen(body, side: bool) -> Element:
        view = camera((1.05, 0.34, 0.62), (0.010, -0.004, 0), fov="11.6deg") if side else camera((0, 0, 2), (0, 0, 0), orthographic=SEEN)
        return picture(body, height=HIGH, view=view, target=(0, 0, 0), floor=None, background=PAPER, exposure=1.3)

    count = f"{len(triangles):,}"
    return kit.comparison(
        kit.figure(seen(model(mesh, material=FACETED), False), label=f"{count}, bare", code="facing(points, triangles)", caption="Lit as one curve. The mill's marks and the edges of the fillets went with the triangles."),
        kit.figure(seen(model(mesh, material=worn), False), label=f"{count}, with a drawing of the rest", code="normal_texture=baked(...)", caption="At every place the drawing says how the full surface faced there. In the light it is whole again, but for specks where one fillet hides the next."),
        kit.figure(seen(model(mesh, material=worn), True), label="The same, from the side", code="normal_texture=baked(...)", caption="The outline can. It is as coarse as the triangles, whatever they wear."),
        kit.figure(seen(model(whole, material=FACETED), True), label=f"{len(reduced.made.triangles):,}, from there", code="Mesh.triangles(...)", caption="Every triangle as it was cut."))


def thinned(shelf: Shelf) -> Element:
    """The row of five, a map of each, the chart of them all, and what a drawing keeps."""
    reduced = Reduced()
    first = len(reduced.made.triangles)
    counts = [len(triangles) for _, triangles in reduced.steps]
    most = [float(np.max(moved)) for moved in reduced.moved]
    figures = []
    for (points, triangles), moved, count, worst in zip(reduced.steps, reduced.moved, counts, most):
        size = len(writers.stl(points, triangles))
        said = f"{weighed(size)} as an .stl. {first - counted(solids.read(shelf.volute))[1]} of them have no area, and are left out when it is read." if count == first else f"{count / first:.1%} of them, {weighed(size)}. Moved {np.median(moved):.2f} mm in the middle and {worst:.1f} at most."
        figures.append(kit.figure(in_two(points, triangles), label=f"{count:,} triangles", caption=said))
    maps = [kit.figure(map_of(reduced.made, reduced.asked, moved), caption=caption)
            for moved, caption in zip(reduced.moved[1:], ("The cutter's marks go first.", "Then the arrises give.", "Then the hollows of the scroll.", "At last the whole outline is another."))]
    chart = kit.chart(list(zip(counts[1:], most[1:])), *(rules(y=high, stroke=ASH, stroke_dasharray=(3, 3)) for high, name in KNOWN),
                      *(label(name, 420, high, text_align="left", offset=(0, -11), font_size=11, color=ASH) for high, name in KNOWN),
                      x=scales.log((400, 40_000)), y=scales.log((0.03, 10)), x_ticks={500: "500", 1500: "1,500", 6000: "6,000", 25_000: "25,000 triangles"},
                      y_ticks={0.1: "0.1 mm", 1: "1 mm", 10: "10 mm"}, height=280)
    return box(
        kit.comparison(*figures),
        kit.columns(
            box(kit.section("How far, against how few", chart, minor=True, note="The farthest of nine thousand points, from the nearest triangle."), min_width=0),
            box(kit.section("Where it moved", kit.comparison(*maps), minor=True, note="White: where it was. Full red: half a millimetre off, or more."), min_width=0),
            spans=(4, 8)),
        kit.section("What goes from the shape may stay as light", kept_as_light(reduced), minor=True),
        gap=22)


#: Lengths a maker knows, in millimetres.
KNOWN = (0.05, "a finger feels it on polish"), (0.4, "a printer's layer"), (4.5, "from pass to pass of the mill")
