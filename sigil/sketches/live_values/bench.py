"""Nine pieces of the works laid on a bench and joined by wire, and a probe that asks what lies under it."""

from collections.abc import Callable
from functools import cache
from math import cos, pi, radians, sin

from sigil import Frame, Graphics, Path, kit, on_mount, paths, shapes, use_bounds, use_frame
from sigil.arrange import Rectangle
from sigil.elements import Element, box, canvas, rule, text
from sigil.events import PointerEvent
from sigil.motion import smoothstep
from sigil.signals import computed, signal

from live_values.works import QUIET, Works

INK, RED, ASH, HAIR, SKY, CELL, ROSE = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell", "rose"))
HIGH = 336
STAY, GO = 1.6, 0.7             # how long the probe stands at a place, and is on its way to the next

STYLESHEET = [
    rule(".piece", position="absolute", background=INK, transition="background 160ms"),
    rule(".piece.joined", background="#dc7f7a"),
    rule(".piece.on", background=RED),
    rule(".named", position="absolute", font_size=10.5, font_weight=600, transform_origin="50% 50%"),
]


# The outlines, each in a box of its own. A hole is a hole and a bay is a bay.

def lever_outline(width: float, height: float) -> Path:
    grip = shapes.xywh(width / 2 - 7, 0, 14, 0.36 * height, corner_radius=7)
    shank = Path.polygon([(width / 2 - 6, 0.34 * height), (width / 2 + 6, 0.34 * height), (width / 2 + 13, height - 16), (width / 2 - 13, height - 16)])
    foot = Path.circle(width / 2, height - 18, 18)
    catch = shapes.xywh(width / 2 + 11, 0.05 * height, 5, 0.27 * height, corner_radius=2.5)
    arm = shapes.xywh(width / 2, 0.27 * height, 14, 6)
    return paths.subtract(paths.union(grip, shank, foot, catch, arm), Path.circle(width / 2, height - 18, 7))


def tail_outline(width: float, height: float) -> Path:
    bar = Path.polygon([(12, height / 2 - 11), (width - 12, height / 2 - 7), (width - 12, height / 2 + 7), (12, height / 2 + 11)])
    whole = paths.union(bar, Path.circle(height / 2, height / 2, height / 2), Path.circle(width - 12, height / 2, 12))
    return paths.subtract(whole, Path.circle(height / 2, height / 2, 7), Path.circle(width - 12, height / 2, 4.5), *(Path.circle(0.45 * width + 17 * at, height / 2, 3) for at in range(3)))


def crank_outline(width: float, height: float) -> Path:
    arms = Path.polygon([(12, height - 30), (width - 30, height - 30), (width - 30, 12), (width - 6, 12), (width - 2, height - 20), (width - 20, height - 2), (12, height - 6)])
    ends = [Path.circle(12, height - 18, 12), Path.circle(width - 18, 12, 12), Path.circle(width - 20, height - 20, 20)]
    return paths.subtract(paths.union(arms, *ends), Path.circle(12, height - 18, 4.5), Path.circle(width - 18, 12, 4.5), Path.circle(width - 20, height - 20, 7))


def wheel_outline(spokes: int, teeth: int = 0) -> Callable[[float, float], Path]:
    def outline(width: float, height: float) -> Path:
        middle, radius = width / 2, width / 2
        rim = Path.circle(middle, middle, radius - (6 if teeth else 0))
        if teeth:
            points = []
            for at in range(teeth):
                for turn, far in ((0, radius - 7), (0.22, radius), (0.5, radius), (0.72, radius - 7)):
                    angle = 2 * pi * (at + turn) / teeth
                    points.append((middle + far * cos(angle), middle + far * sin(angle)))
            rim = Path.polygon(points)
        openings = [shapes.sector(start=2 * pi * at / spokes + 0.13, end=2 * pi * (at + 1) / spokes - 0.13, inner_radius=0.36, radius=0.76 * radius, x=middle, y=middle) for at in range(spokes)]
        return paths.subtract(rim, *openings, Path.circle(middle, middle, 5))

    return outline


def compensator_outline(width: float, height: float) -> Path:
    """Two wheels in one frame, with a weight that takes up what the sun lengthens."""
    small = height * 0.29
    beam = shapes.xywh(small, small - 3.5, width - 2 * small, 7)
    weight, stem = shapes.xywh(width / 2 - 21, height - 38, 42, 38, corner_radius=4), shapes.xywh(width / 2 - 2.5, small, 5, height - small - 30)
    wheels = [Path.circle(small, small, small), Path.circle(width - small, small, small)]
    holes = [Path.circle(x, small, 0.62 * small) for x in (small, width - small)]
    hubs = [Path.circle(x, small, 7) for x in (small, width - small)]
    return paths.union(paths.subtract(paths.union(*wheels), *holes), beam, stem, weight, *hubs)


def arm_outline(notch: float) -> Callable[[float, float], Path]:
    def outline(width: float, height: float) -> Path:
        blade = Path.polygon([(0, 0), (width - 14, 0), (width - 14, height), (0, height), *([(notch, height / 2)] if notch else [])])
        return paths.subtract(paths.union(blade, Path.circle(width - 14, height / 2, 15)), Path.circle(width - 14, height / 2, 5))

    return outline


def spectacle_outline(width: float, height: float) -> Path:
    plate = paths.union(Path.circle(width / 2, width / 2, width / 2), Path.circle(width / 2, height - width / 2, width / 2), shapes.xywh(0.12 * width, width / 2, 0.76 * width, height - width))
    lug = shapes.xywh(width - 12, height / 2 - 9, 26, 18, corner_radius=5)
    return paths.subtract(paths.union(plate, lug), Path.circle(width / 2, width / 2, 0.36 * width), Path.circle(width / 2, height - width / 2, 0.36 * width), Path.circle(width + 6, height / 2, 4))


#: Each piece: how its outline is drawn, where its box is and how large, how it is turned, where in the box its wires are made fast,
#: the one that comes to it and the one that goes on, and where its name is.
PIECES: dict[str, tuple] = {
    "lever 3": (lever_outline, 44, 30, 62, 246, 9, (31, 228), (31, 228), (98, 176)),
    "tail": (tail_outline, 156, 250, 150, 44, -6, (22, 22), (138, 22), (188, 304)),
    "bell crank": (crank_outline, 326, 150, 112, 112, 0, (12, 94), (94, 12), (352, 272)),
    "pulley": (wheel_outline(5), 478, 44, 78, 78, 0, (0, 39), (78, 39), (497, 24)),
    "compensator": (compensator_outline, 556, 164, 136, 124, 0, (36, 0), (136, 36), (586, 298)),
    "chain wheel": (wheel_outline(6, 22), 712, 40, 112, 112, 0, (2, 56), (110, 56), (736, 20)),
    "stop arm": (arm_outline(0), 822, 206, 164, 30, 45, (14, 15), (150, 15), (838, 268)),
    "distant arm": (arm_outline(20), 926, 44, 164, 30, 0, (150, 15), (150, 15), (962, 24)),
    "spectacle": (spectacle_outline, 1052, 156, 62, 134, 14, (31, 3), (31, 3), (1044, 304)),
}
NAMES = list(PIECES)
WIRES = [*zip(NAMES, NAMES[1:])]


#: Where a wire ends on a pin and not on a rim.
PINNED = ("lever 3", "tail", "bell crank", "stop arm", "distant arm")


def on_bench(name: str, x: float, y: float) -> tuple[float, float]:
    """Where a point of a piece's own box is on the bench, turned as the piece is about its middle."""
    _, left, top, width, height, turn, *_ = PIECES[name]
    angle, across, down = radians(turn), x - width / 2, y - height / 2
    return left + width / 2 + across * cos(angle) - down * sin(angle), top + height / 2 + across * sin(angle) + down * cos(angle)


def hung(one: str, other: str) -> Path:
    """A wire from where it leaves a piece to where it is made fast to the next, hanging a little."""
    (x, y), (to_x, to_y) = on_bench(one, *PIECES[one][7]), on_bench(other, *PIECES[other][6])
    path = Path()
    path.move_to(x, y)
    path.quadratic_curve_to((x + to_x) / 2, max(y, to_y) + 12, to_x, to_y)
    return path


WAYS = {ends: hung(*ends) for ends in WIRES}
#: Where the probe goes: a piece, and a point of its own box, or of the box that lies round it as it is turned where that is nothing.
PLACES = {
    "on the shank": ("lever 3", 31, 150), "in the bay of the crank": ("bell crank", 36, 36), "on a tooth of the wheel": ("chain wheel", 104, 56),
    "between two spokes": ("chain wheel", 56, 26), "in the box of the arm at 45\N{DEGREE SIGN}": ("stop arm", None, None),
    "in the notch": ("distant arm", 5, 15), "in a hole of the spectacle": ("spectacle", 31, 31),
}


def contains(rectangle: Rectangle, x: float, y: float) -> bool:
    return rectangle.x <= x <= rectangle.x + rectangle.width and rectangle.y <= y <= rectangle.y + rectangle.height


class Bench:
    """The bench, and what is under its probe. The probe walks from one of PLACES to the next, or goes with a pointer that is over the bench."""

    def __init__(self, works: Works):
        self.works = works
        self.at = signal((-50.0, -50.0))
        self.on = signal(None)                  # the piece whose outline holds the probe
        self.near = signal(("", 0.0))           # the wire nearest to it, and how far off
        self.boxes = signal(())                 # the pieces whose boxes do
        self.rows = signal([])
        self.pieces = {name: self._piece(name) for name in PIECES}
        self.bounds = {name: use_bounds(piece) for name, piece in self.pieces.items()}
        self.places: list[tuple[float, float]] = []
        self.hand = -QUIET
        self.pointed = None
        surface = box(canvas(self._wires, position="absolute", inset=0), *self.pieces.values(),
                      *(self._name(name) for name in PIECES), canvas(self._probe, position="absolute", inset=0, pointer_events="none"),
                      position="absolute", inset=0, on_pointer_move=self._point, on_pointer_leave=self._leave)
        self.surface, self.ground = surface, use_bounds(surface)
        self.element = kit.well(surface, height=HIGH, padding=0, place="stretch", position="relative", overflow="hidden")
        on_mount(self._ask_each)
        use_frame(self._walk)

    def _piece(self, name: str) -> Element:
        outline, x, y, width, height, turn, *_ = PIECES[name]
        beside = {other for ends in WIRES if name in ends for other in ends} - {name}
        lit = computed(lambda: self.on() == name or name == "lever 3" and self.works.chosen() == 3)
        joined = computed(lambda: self.on() in beside)
        # Every question asked of a piece works its outline out again, so it is kept for the size it was worked out for.
        return box(classes=["piece", {"on": lit, "joined": joined}], left=x, top=y, width=width, height=height, border_shape=cache(outline), rotate=radians(turn), key=name)

    def _name(self, name: str) -> Element:
        left, top = PIECES[name][8]
        return text(name, classes="named", left=left, top=top, color=computed(lambda: RED if self.on() == name else ASH))

    # What is asked of the page. A place is found once, and every question is put to the pieces as they lie.

    def ask(self, x: float, y: float) -> tuple[tuple[str, ...], str | None, tuple[str, float]]:
        """By the boxes, by the outlines, and the nearest wire, for a point of the bench."""
        origin = self.surface.bounds
        page_x, page_y = x + origin.x, y + origin.y
        boxes = tuple(name for name, piece in self.pieces.items() if contains(piece.bounds, page_x, page_y))
        on = next((name for name, piece in reversed(self.pieces.items()) if piece.contains_point(page_x, page_y)), None)
        near = min(((" \N{EN DASH} ".join(ends), WAYS[ends].nearest(x, y)[3]) for ends in WIRES), key=lambda found: found[1])
        return boxes, on, near

    def _ask_each(self) -> None:
        origin = self.surface.bounds
        rows = []
        for words, (name, across, down) in PLACES.items():
            bounds = self.pieces[name].bounds
            x, y = on_bench(name, across, down) if across is not None else (
                bounds.x + 0.74 * bounds.width - origin.x, bounds.y + 0.2 * bounds.height - origin.y)
            self.places.append((x, y))
            boxes, on, (wire, far) = self.ask(x, y)
            rows.append((words, ", ".join(boxes) or "\N{EM DASH}", on or "\N{EM DASH}", f"{far:.0f}  {wire}"))
        self.rows.set(rows)

    def _walk(self, frame: Frame) -> None:
        if not self.places:                     # the first picture is not laid out yet
            return
        if self.pointed is not None:
            place = self.pointed
        else:
            turns = frame.time / (STAY + GO)
            index, into = int(turns), turns % 1 * (STAY + GO)
            here, there = self.places[index % len(PLACES)], self.places[(index + 1) % len(PLACES)]
            share = smoothstep(STAY, STAY + GO, into)
            place = tuple(a + (b - a) * share for a, b in zip(here, there))
        self.at.set(place)
        boxes, on, near = self.ask(*place)
        self.boxes.set(boxes)
        if self.pointed is not None:
            self.works.chosen.set(on)
        self.on.set(on)
        self.works.probed.set(on)
        self.near.set((near[0], round(near[1])))

    def _point(self, event: PointerEvent) -> None:
        origin = self.surface.bounds
        self.pointed = event.x - origin.x, event.y - origin.y

    def _leave(self) -> None:
        self.pointed = None
        self.works.chosen.set(None)

    # What is drawn over and under the pieces.

    def _wires(self, pen: Graphics) -> None:
        on = self.on()
        pen.no_fill()
        for ends in WIRES:
            touched = on in ends
            pen.stroke(RED if touched else ASH)
            pen.stroke_width(2.4 if touched else 1.4)
            pen.path(WAYS[ends])

    def _probe(self, pen: Graphics) -> None:
        origin = self.ground()
        x, y = self.at()
        pen.no_stroke()
        for ends in WIRES:
            for name, (at_x, at_y) in zip(ends, (PIECES[ends[0]][7], PIECES[ends[1]][6])):
                if name in PINNED:
                    pen.fill(RED if self.on() in ends else ASH)
                    pen.circle(*on_bench(name, at_x, at_y), 4)
        pen.no_fill()
        pen.stroke_width(1.2)
        pen.stroke_dasharray((4, 3))
        for name in self.boxes():
            bounds = self.bounds[name]()
            pen.stroke(RED if name == self.on() else INK)
            pen.rect(bounds.x - origin.x, bounds.y - origin.y, bounds.width, bounds.height)
        pen.stroke_dasharray(None)
        near = self.near()[0]
        for ends in WIRES:
            if " \N{EN DASH} ".join(ends) == near and self.on() is None:
                to_x, to_y, *_ = WAYS[ends].nearest(x, y)
                pen.stroke(RED)
                pen.line(x, y, to_x, to_y)
                pen.circle(to_x, to_y, 2.5)
        pen.stroke("white")
        pen.stroke_width(5)
        pen.circle(x, y, 8)
        pen.stroke(RED)
        pen.stroke_width(2)
        pen.circle(x, y, 8)
        pen.line(x - 14, y, x - 4, y)
        pen.line(x + 4, y, x + 14, y)
        pen.line(x, y - 14, x, y - 4)
        pen.line(x, y + 4, x, y + 14)

    def table(self) -> Element:
        return kit.table(self.rows, heads=("the point is", "by its box", "by its outline", "from the nearest wire"), left=[1, 2, 3], min_rows=len(PLACES),
                         grid_template_columns="1fr 1fr 1fr 1.1fr")

    def says(self) -> str:
        on, boxes = self.on(), self.boxes()
        name = on or (boxes[0] if boxes else None)
        if name is None:
            return "The probe is on nothing."
        name = name if name == "lever 3" else f"the {name}"
        return f"The probe is on {name}." if on else f"The probe is in the box of {name}, and on nothing."
