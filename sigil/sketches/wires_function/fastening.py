"""Two things joined: by the room they take on the page, by their outline and by a port, and by every kind of wire."""

from collections.abc import Callable
from math import hypot, radians, sin

from sigil import Frame, Graphics, arrange, kit, route, use_bounds, use_frame, use_time
from sigil.elements import Element, Shadow, box, canvas, grid, linear_gradient, text
from sigil.signals import Readable, computed, signal
from wires_function.cords import Port, leaving, port

PALETTE = kit.PALETTE
METAL = linear_gradient("to bottom right", "#f4f2ec", "#c9c5ba")
CAST = Shadow(2, 4, 6, color="#17130c55")


def small(name: str, *more, wide: float = 76, high: float = 46, facing: str = "right", **declared) -> tuple[Element, Port]:
    """A small box with a socket in the middle of one side, and the port of that."""
    is_right = facing == "right"
    marks, made = port(wide if is_right else 0, high / 2, (1 if is_right else -1, 0))
    hole = box(position="absolute", top=high / 2 - 8, width=7, height=16, background=PALETTE.foreground, **{facing: 0})
    return box(text(name, font_size=11, font_weight=600), hole, *marks, *more, width=wide, height=high, position="absolute",
               background=METAL, color=PALETTE.foreground, outline="1px solid #8f897b",
               align_items="center", justify_content="center", box_shadow=CAST, **declared), made


def drawn_over(*things: Element, height: float, draw: Callable[[Graphics], None], **declared) -> Element:
    """Things in a field, and over them a drawing that counts from the corner of the page as every answer does."""
    def shifted(pen: Graphics):
        pen.translate(-hold().x, -hold().y)
        draw(pen)

    field = box(*things, canvas(shifted, position="absolute", inset=0, pointer_events="none"), position="relative", height=height,
                background=PALETTE.cell, overflow="hidden", **declared)
    hold = use_bounds(field)
    return field


def head(pen: Graphics, path) -> None:
    pen.no_stroke()
    with pen.state():
        pen.apply(arrange.on_path(path, "100%").transform)
        pen.triangle(-10, -4.5, 0, 0, -10, 4.5)


# Where a thing can be taken hold of.


def by_bounds(thing: Element, at: Readable, made: Port, to: Port) -> Callable:
    """The room it takes on the page: an upright rectangle, and the middle of a side of that."""
    return lambda: route.wire(at(), (*to.place(), 0, 0), kind="curve")


def by_shape(thing: Element, at: Readable, made: Port, to: Port) -> Callable:
    """Its outline, at the place nearest to where the wire goes. An outline is asked for in a frame, and is no live value."""
    nearest = signal((0.0, 0.0))

    @use_frame
    def ask(_: Frame):
        nearest.set(tuple(thing.shape.nearest(*to.place())[:2]))

    return lambda: route.wire((*nearest(), 0, 0), (*to.place(), 0, 0), kind="curve", source_side="right", target_side="left")


def by_port(thing: Element, at: Readable, made: Port, to: Port) -> Callable:
    """A place that was marked on it by hand, and the way that faces."""
    return lambda: leaving(made, to, "curve")


ASKED = [(by_bounds, "Its bounds", "use_bounds(box)"), (by_shape, "Its shape", "shape.nearest(x, y)"), (by_port, "Its port", "by hand: two marks\non it, 10 apart")]


def undergone() -> list[tuple[str, dict, dict | None]]:
    """What is done to the box, slowly, and what to the holder it is in."""
    time = use_time()

    def swung(middle: float, by: float, turn: float = 0) -> Readable[float]:
        return computed(lambda: radians(middle + by * sin(0.7 * time() + turn)))

    return [
        ("Upright", {"translate_y": computed(lambda: 6 * sin(0.7 * time()))}, None),
        ("Turned", {"rotate": swung(38, 9)}, None),
        ("A square, a quarter round", {"wide": 58, "high": 58, "rotate": "90deg"}, None),
        ("Leaned", {"skew_x": swung(27, 7, 1), "skew_y": "-14deg"}, None),
        ("Round", {"wide": 70, "high": 70, "border_radius": 35, "rotate": swung(52, 12, 2)}, None),
        ("Both, in a turned holder", {"rotate": swung(24, 9, 3)}, {"rotate": swung(24, 5), "scale": 1.18}),
    ]


def held() -> Element:
    """Every answer against everything that can be done to a box, with what is missed between the end of the wire and the socket."""
    done = undergone()

    def cell(asked: Callable, goes: dict, holder: dict | None) -> Element:
        thing, made = small("Clock", left=26, top=32, **goes)
        inner = box(thing, position="absolute", left=0, top=0, width=130, height=112, **(holder or {}))
        target, to = small("", wide=16, high=30, facing="left", right=0, top=52)
        at, true = use_bounds(thing), signal((0.0, 0.0))
        line = asked(thing, at, made, to)
        wide, high = goes.get("wide", 76), goes.get("high", 46)

        @use_frame
        def ask(_: Frame):
            true.set(tuple(thing.to_global(wide, high / 2)))        # where the socket is, by another way than any of the three

        def missed() -> float:
            (x, y), (is_at, down) = line().point_at_length(0)[:2], true()
            return hypot(is_at - x, down - y)

        def draw(pen: Graphics):
            path = line()
            pen.no_fill()
            if asked is by_bounds:
                pen.stroke(PALETTE.sky)
                pen.stroke_width(1)
                pen.stroke_dasharray((3, 3))
                pen.rect(at().x, at().y, at().width, at().height)
                pen.stroke_dasharray(None)
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(2.5)
            pen.path(path)
            x, y = path.point_at_length(0)[:2]
            if missed() > 0.5:
                pen.stroke(PALETTE.warm)
                pen.stroke_width(2)
                pen.line(x, y, *true())
                pen.no_stroke()
                pen.fill(PALETTE.warm)
                pen.circle(*true(), 3.5)
            pen.no_stroke()
            pen.fill(PALETTE.foreground)
            pen.circle(x, y, 3.5)

        number = text(computed(lambda: f"{missed():.1f}"), position="absolute", right=8, bottom=5, font_size=15, font_weight=700,
                      color=computed(lambda: PALETTE.warm if missed() > 0.5 else PALETTE.foreground), font_variant_numeric="tabular-nums")
        return drawn_over(inner, target, number, height=128, draw=draw)

    cells = [box(), *(text(name, classes="label") for name, *_ in done)]
    for asked, name, code in ASKED:
        cells.append(box(text(name, classes="label"), text(code, classes="code"), gap=3))
        cells += [cell(asked, dict(goes), holder) for _, goes, holder in done]
    return grid(cells, grid_template_columns="136px repeat(6, 1fr)", gap=10, align_items="start")


# Every kind of wire.


KINDS = ["elbow", "curve", "straight", "arc"]


def kinds() -> Element:
    """Four kinds down three ways of saying where they leave and arrive, on one pair of turned boxes."""
    time = use_time()

    def cell(kind: str, how: str) -> Element:
        source, one = small("Clock", wide=66, high=40, left=18, top=46, translate_y=computed(lambda: 7 * sin(0.8 * time())),
                            rotate=computed(lambda: 0.42 + 0.3 * sin(0.8 * time())))
        target, other = small("Strike", wide=66, high=40, right=30, top=112, facing="left", translate_x=computed(lambda: 10 * sin(0.8 * time() + 1)),
                              rotate=computed(lambda: -0.5 + 0.3 * sin(0.8 * time() + 2)))
        at, to = use_bounds(source), use_bounds(target)
        said = {"clearance": 14, **({"corner_radius": 10} if kind == "elbow" else {})}
        if how == "facing":
            line = computed(lambda: route.wire(at(), to(), kind=kind, **said))
        elif how == "said":
            line = computed(lambda: route.wire(at(), to(), kind=kind, source_side="top", target_side="right", **said))
        else:
            line = computed(lambda: leaving(one, other, kind))

        def missed() -> list[float]:
            path = line()
            ends = path.point_at_length(0)[:2], path.point_at_length(path.length())[:2]
            return [hypot(x - port.place()[0], y - port.place()[1]) for (x, y), port in zip(ends, (one, other))]

        def draw(pen: Graphics):
            path = line()
            pen.no_fill()
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(2)
            pen.path(path)
            pen.fill(PALETTE.foreground)
            head(pen, path)
            for distance, port, miss in zip((0, path.length()), (one, other), missed()):
                if miss > 0.5:
                    pen.stroke(PALETTE.warm)
                    pen.stroke_width(2)
                    pen.line(*path.point_at_length(distance)[:2], *port.place())
                    pen.no_stroke()
                    pen.fill(PALETTE.warm)
                    pen.circle(*port.place(), 3.5)

        length = text(computed(lambda: f"{line().length():.0f} long"), position="absolute", left=8, bottom=6, font_size=11, color=PALETTE.ash,
                      font_variant_numeric="tabular-nums")
        misses = text(computed(lambda: " and ".join(f"{miss:.0f}" for miss in missed())), position="absolute", right=8, bottom=5, font_size=13,
                      font_weight=700, color=computed(lambda: PALETTE.warm if max(missed()) > 0.5 else PALETTE.foreground),
                      font_variant_numeric="tabular-nums")
        return drawn_over(source, target, length, misses, height=184, draw=draw)

    says = [("facing", "The sides that face", "wire(at(), to(), kind=)"),
            ("said", "The sides that are said", "source_side=\"top\",\ntarget_side=\"right\""),
            ("ports", "The way each port faces", "by hand: leaving()")]
    cells = [box(), *(text(kind, classes="label") for kind in KINDS)]
    for how, name, code in says:
        cells.append(box(text(name, classes="label"), text(code, classes="code"), gap=3))
        cells += [cell(kind, how) for kind in KINDS]
    return grid(cells, grid_template_columns="168px repeat(4, 1fr)", gap=10, align_items="start")
