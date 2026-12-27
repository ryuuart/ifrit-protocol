"""Each thing at four sizes, and any thing by any way of making it larger. Ink is where it is as it was drawn, red where it is not."""

from collections.abc import Callable
from functools import lru_cache
from math import dist
from typing import NamedTuple

from outlines import gilt
from outlines.drawn import ASH, CARD, INK, RED, code, crossing, filled, lined, placed, small, two_inks
from outlines.measured import Parted, parted, parted_by_place
from outlines.nine import Framed, draw_nine, nine, shared, times
from outlines.nine import share as shrunk
from outlines.things import HEART, At, Balloon, Stamp, Tag, Ticket, laid
from sigil import Graphics, Image, Path, kit, paths, render_cpu, shapes
from sigil.elements import Element, box, column, image, text
from sigil.plot import label, path, plot

HIGH = 158                                      # of the wells that the four sizes stand in
NEARER = 46                                     # of the page to a millimetre, in the lens beside a stamp
MOUTH = (3, 31)                                 # where somebody stands, from the corner of what he says


class Thing(NamedTuple):
    """A thing, its call as it is written, what of it a tool makes, and what is counted of it at a size. The first size is the one it was drawn at."""

    shape: Callable[[float, float], Path]
    call: str
    keeps: str
    sizes: tuple[tuple[float, float], ...]
    counted: Callable[[float, float], str]


def _stamp(width, height):
    across, down = STAMP.teeth(width, height)
    return f"{across} × {down} teeth, {width / across:.2f} by {height / down:.2f}"


def _ticket(width, height):
    count, stub = len(TICKET.cuts(width, height)), width - TICKET.tears(width)
    return f"stub {stub:.3g}{'' if stub == TICKET.stub else ', which is half'}, {count} cuts {(height - 2 * TICKET.bite) / count:.2f} apart"


def _tag(width, height):
    left = min(height / 2, TAG.stands) - TAG.eyelet / 2
    return f"eyelet {TAG.eyelet}, {left:.1f} of card round it"


def _balloon(width, height):
    (x, y), (to_x, to_y) = BALLOON.rooted(width, height)
    root = abs(x - to_x) + abs(y - to_y)
    return f"root {root:.3g}, and the tip where it was"


def _frame(width, height):
    corner = shared(gilt.CORNER, width, height)
    turns = [times(gilt.RUN * corner / gilt.CORNER, room - 2 * corner, "round") * gilt.RUN // gilt.ROPE if room > 2 * corner else 0
             for room in (width, height)]
    size = f"corners {corner:.3g}" + (f" of {gilt.CORNER}" if corner < gilt.CORNER else "")
    return f"{size}, {turns[0]} × {turns[1]} turns of rope" if turns[1] else f"{size}, {turns[0]} turns across, none down"


STAMP, TICKET, TAG, BALLOON = Stamp(), Ticket(), Tag(), Balloon(to=MOUTH)
THINGS = {
    "Stamp": Thing(STAMP, "Stamp(gauge=14)", "The pin, 1 mm. A larger one has more of them, and what is over is hundredths, which the card between two takes up.",
                   ((24, 30), (42, 26), (20, 39), (4, 4)), _stamp),
    "Ticket": Thing(TICKET, "Ticket(stub=16, bite=2.5)", "The stub and its two bites. The card before it gives, and each cut of the tear line by a few hundredths.",
                    ((57, 30), (82, 24), (40, 46), (22, 9)), _ticket),
    "Tag": Thing(TAG, "Tag(eyelet=4.8)", "The eyelet, which is as large as the string, and how far from the end it stands.",
                 ((95, 48), (140, 34), (44, 70), (24, 8)), _tag),
    "Balloon": Thing(BALLOON, "Balloon(to=mouth)", "The corners and the root of the tail. Its tip belongs to a mouth, which has not moved.",
                     ((44, 22), (68, 17), (24, 27), (11, 7)), _balloon),
}
FRAME = Thing(lambda width, height: Path.rect(0, 0, width, height), "Framed(picture, cut=12)", "The corner, and one turn of the rope. The opening gives.",
              ((60, 45), (96, 36), (38, 54), (20, 13)), _frame)
PICTURE, PAINTING = gilt.frame(8), gilt.seascape(600, 420)


def centred(*layers: Callable, unit: float, over: tuple[Path, ...], across: str = "50%") -> Element:
    """Layers over a well at one scale, with the middle of some outlines in its middle, or so far ``across`` it.
    Each is asked for its lines with how far it is moved."""
    boxes = [outline.bounds() for outline in over]
    left, top = min(each[0] for each in boxes), min(each[1] for each in boxes)
    right, bottom = max(each[0] + each[2] for each in boxes), max(each[1] + each[3] for each in boxes)
    x, y = -(left + right) / 2, -(top + bottom) / 2
    return plot(*(line for layer in layers for line in layer(x, y)), origin=(across, "50%"), unit=unit, position="absolute", inset=0)


def together(parts: Parted) -> Path:
    whole = Path()
    whole.extend(parts.keeps)
    whole.extend(parts.gives)
    return whole


def share(parts: Parted) -> Element:
    return kit.meter((parts.share, 1 - parts.share), bar=(INK, RED), track=False)


def bracketed(width: float, height: float, corner: float, off: float = 2) -> Parted:
    """What keeps and what gives of a frame, as lines beside its top and its left. A corner that was made smaller has not kept."""
    ends = [(0, corner), (width - corner, width)], [(0, corner), (height - corner, height)]
    keeps = Path.lines([(start, -off, end, -off) for start, end in ends[0]] + [(-off, start, -off, end) for start, end in ends[1]])
    gives = Path.lines([(corner, -off, width - corner, -off)] * (width > 2 * corner) + [(-off, corner, -off, height - corner)] * (height > 2 * corner))
    return Parted(keeps, gives) if corner == gilt.CORNER else Parted(Path(), together(Parted(keeps, gives)))


def one_tooth(width: float, unit: float = NEARER) -> Element:
    """The card between two pins of a stamp's upper edge, from near, over how wide it was at first. In red, what it has taken up."""
    first_width = THINGS["Stamp"].sizes[0][0]
    first, now = (across / STAMP.teeth(across, 1)[0] for across in (first_width, width))
    pin, high = STAMP.pin / 2, 1.1
    card = paths.subtract(Path.rect(0, 0, now, high), Path.circle(0, 0, pin), Path.circle(now, 0, pin))
    arcs = Path.from_svg(f"M {pin} 0 A {pin} {pin} 0 0 1 0 {pin} M {now} {pin} A {pin} {pin} 0 0 1 {now - pin} 0")
    more = now - first
    over = Path.rect(min(first, now), pin, abs(more), high - pin)
    return plot(*filled(card, CARD), *(filled(over, RED) if more else []), *lined(arcs, INK, 2.25), *lined(Path.line(pin, 0, now - pin, 0), RED if more else INK, 2.25),
                *(path(Path.line(x, pin, x, high), stroke=ASH, stroke_width=1) for x in (0, now)),
                label(f"{now:.3f}", now / 2, 0.82, font_size=12, font_weight=700, color=INK),
                *([label(f"{more:+.3f}".replace("-", "−"), now / 2, high + 0.24, font_size=11, font_weight=700, color=RED)] if more else []),
                origin=(8, 42), unit=unit, position="absolute", right=10, top=0, width=86, height="100%")


def hung(width: float, height: float, unit: float) -> Element:
    """A painting in its frame, which is a fill that lies over it."""
    room = gilt.OPENING * shared(gilt.CORNER, width, height) / gilt.CORNER * unit
    return box(image(PAINTING, position="absolute", inset=room - 1, object_fit="cover", object_position="60% 62%"),
               box(position="absolute", inset=0, background=Framed(PICTURE, 96, 8 / unit)), width=width * unit, height=height * unit, position="relative")


@lru_cache
def hung_once(width: float, height: float, fine: int = 8) -> Image:
    """The same at one size, as one image."""
    pen, room = Graphics(width * fine, height * fine), gilt.OPENING * fine - 1
    across, down = width * fine - 2 * room, height * fine - 2 * room
    long = min(PAINTING.width, PAINTING.height * across / down)
    high = long * down / across
    pen.image(PAINTING, room, room, across, down, source_rect=((PAINTING.width - long) / 2, (PAINTING.height - high) / 2, long, high))
    draw_nine(pen, PICTURE, width * fine, height * fine, 12 * fine)
    return render_cpu(pen.finish(), width * fine, height * fine)


def framed(width: float, height: float, unit: float, parts: Parted) -> list[Element]:
    """A frame in the middle of a well, and beside it what of it keeps."""
    return [hung(width, height, unit),
            centred(lambda x, y: two_inks(parts, 2.5, x, y), unit=unit, over=(Path.rect(0, 0, width, height),))]


def four_sizes() -> Element:
    """Every thing as it was drawn, wide, tall, and smaller than what it is made with."""
    unit = {"Stamp": 3.4, "Ticket": 2.9, "Tag": 1.8, "Balloon": 3.2}

    def cell(name: str, thing: Thing, size: tuple[float, float]) -> Element:
        first, outline = thing.shape(*thing.sizes[0]), thing.shape(*size)
        now, then = Path(), Path()              # with the cuts of a tear line, which are no part of an outline
        for whole, of in ((now, size), (then, thing.sizes[0])):
            whole.extend(thing.shape(*of))
            if name == "Ticket":
                whole.extend(Path.lines(TICKET.cuts(*of)))
        parts, stamped = parted(now, then), name == "Stamp"
        well = kit.well(centred(lambda x, y: [*(lined(placed(first, x, y)) if size != thing.sizes[0] else []),
                                              *filled(placed(outline, x, y), CARD), *two_inks(parts, 2.25, x, y)],
                                unit=unit[name], over=(first, outline), across="33%" if stamped else "50%"),
                        one_tooth(size[0]) if stamped else None, height=HIGH, position="relative")
        return column(well, share(parts), small(f"{size[0]} × {size[1]}   {thing.counted(*size)}"), gap=7)

    def frame(size: tuple[float, float]) -> Element:
        corner, scale = shared(gilt.CORNER, *size), 2.45
        parts = bracketed(*size, corner)
        if size == FRAME.sizes[0]:
            parts = Parted(together(parts), Path())
        return column(kit.well(*framed(*size, scale, parts), height=HIGH, position="relative"),
                      share(parts), small(f"{size[0]} × {size[1]}   {FRAME.counted(*size)}"), gap=7)

    def head(name: str, thing: Thing) -> Element:
        return column(text(name, classes="label"), code(thing.call), small(thing.keeps), gap=5)
    heads = [text(words, classes="label") for words in ("As it was drawn", "Wide and low", "Narrow and tall", "Smaller than its parts")]
    return crossing(heads, [(head(name, thing), *(cell(name, thing, size) for size in thing.sizes)) for name, thing in THINGS.items()]
                    + [(head("Frame", FRAME), *(frame(size) for size in FRAME.sizes))], lead=196, gap=(20, 16))


# Any thing, any way.

WIDER, LOWER = 1.8, 0.7                         # the box that everything is asked to fit, times as wide and as high as it was drawn
OVAL = laid(Path.circle(0, 0, 1), 40, 48)
MARK = laid(HEART, 40, 37)
FRAMED = {"stretched": 'image(object_fit="fill")', "contain": 'image(object_fit="contain")', "nine": "background=Framed(…)"}


class Case(NamedTuple):
    """A thing at the size it was drawn, where it would be cut into nine, what it is for, and what comes of it by each way."""

    path: Path
    corner: tuple[float, float]
    asked: Callable[[float, float], Path] | None
    said: dict[str, str]
    right: tuple[str, ...]


def _cases() -> dict[str, Case]:
    tooth, less = 20 / STAMP.gauge, min(WIDER, LOWER)

    def between(side: float, corner: float, times: float) -> float:
        """How much longer the middle of a side is, once its ends have kept."""
        return (side * times - 2 * corner) / (side - 2 * corner)
    below = MOUTH[1] - 22                       # how far the mouth is below a balloon, which is so whatever its size
    return {
        "Stamp": Case(STAMP(24, 30), (6, 6), STAMP, {
            "stretched": f"teeth {tooth * WIDER:.1f} across, {tooth * LOWER:.1f} down",
            "contain": f"teeth {tooth * less:.1f}: another gauge",
            "nine": f"teeth {tooth:.1f}, then {tooth * between(24, 6, WIDER):.1f}",
            "asked": f"{STAMP.teeth(24 * WIDER, 30 * LOWER)[0]} teeth, all alike"}, ("asked",)),
        "Ticket": Case(TICKET(57, 30), (19, 3), TICKET, {
            "stretched": f"stub {16 * WIDER:.1f}, bites are ovals",
            "contain": f"stub {16 * less:.1f}, card too short",
            "nine": "stub 16, bites round",
            "asked": "stub 16, bites round"}, ("nine", "asked")),
        "Tag": Case(TAG(95, 48), (15, 10), TAG, {
            "stretched": f"eyelet {4.8 * WIDER:.1f} by {4.8 * LOWER:.1f}",
            "contain": f"eyelet {4.8 * less:.1f}: no string goes in",
            "nine": f"eyelet {4.8:.1f} by {4.8 * between(48, 10, LOWER):.1f}",
            "asked": "eyelet 4.8, in the middle"}, ("asked",)),
        "Balloon": Case(BALLOON(44, 22), (12, 9), lambda width, height: Balloon(to=(MOUTH[0], height + below))(width, height), {
            "stretched": "points {off:.0f} off the mouth", "contain": "points {off:.0f} off the mouth",
            "nine": "points {off:.0f} off, corners at {kept:.0%}", "asked": "points at the mouth"}, ("asked",)),
        "Frame": Case(Path.rect(0, 0, 60, 45), (12, 12), None, {
            "stretched": f"corners {12 * WIDER:.1f} by {12 * LOWER:.1f}",
            "contain": "too small for the picture",
            "nine": "corners 12, rope whole",
            "asked": "a picture has no function"}, ("nine",)),
        "Oval": Case(OVAL, (16, 16), lambda width, height: Path.ellipse(width / 2, height / 2, width / 2, height / 2), {
            "stretched": "an oval is a stretched round",
            "contain": f"fills {less / WIDER:.0%} of its box",
            "nine": "flat along its sides",
            "asked": "the same oval, by two radii"}, ("stretched", "asked")),
        "Drawn heart": Case(MARK, (12, 12), None, {
            "stretched": f"{WIDER / LOWER:.1f} times too fat",
            "contain": "itself, only smaller",
            "nine": "its cleft is drawn out",
            "asked": "nobody wrote its rule"}, ("contain",)),
    }


def crossed() -> Element:
    """Seven things in one wide, low box by four ways of putting them there."""
    ways = {
        "stretched": ("Stretched", "border_shape=path", "A path is laid by its own bounds, across and down apart."),
        "contain": ("Held to its proportions", "border_shape=contain(path)", "One share both ways, and what is left of the box stays empty."),
        "nine": ("Cut into nine", "border_shape=nine(path, …)", "Ends keep, middles give, by one rule of x and y."),
        "asked": ("Asked again", "border_shape=thing", "A function of the width and the height, called for this box."),
    }
    cases = _cases()

    def cell(name: str, way: str) -> Element:
        case = cases[name]
        _, _, wide, high = case.path.bounds()
        body = 22 if name == "Balloon" else high
        width, height = wide * WIDER, body * LOWER
        unit = min(150 / width, 74 / height)
        shape = {"stretched": case.path, "contain": shapes.contain(case.path), "nine": nine(case.path, *case.corner), "asked": case.asked}[way]
        good = way in case.right
        said, mouth = case.said[way], (MOUTH[0], height + MOUTH[1] - 22)
        if name == "Balloon":                   # its tip is the lowest place it has
            said = said.format(kept=shrunk(*case.corner, width, height), off=dist(mouth, max(laid(shape, width, height).points(), key=lambda place: place[1])))
        kept = shrunk(*case.corner, width, height)
        remark = small(said, color=INK if good else RED, font_weight=700 if good else 400)
        ground = {"background": kit.PALETTE.background, "outline": f"1px solid {INK}", "outline_offset": -1} if good else {}
        if shape is None:
            return column(kit.well(small("—", color=RED), height=104, background="transparent", outline=f"1px dashed {kit.PALETTE.rule}", outline_offset=-1), remark, gap=6)
        size = {"width": width * unit, "height": height * unit}
        if name == "Frame":
            shown = {"stretched": image(hung_once(60, 45), **size, object_fit="fill"), "contain": image(hung_once(60, 45), **size, object_fit="contain"),
                     "nine": hung(width, height, unit)}[way]
            return column(kit.well(shown, height=104, **ground), code(FRAMED[way], font_size=9.5), remark, gap=6)
        outline = laid(shape, width, height)
        parts = (parted_by_place(outline, width, height, *case.corner, kept == 1) if way == "nine" else parted(outline, case.path))
        return column(kit.well(box(**size, background=CARD, border_shape=At(shape, unit)),
                               plot(*two_inks(parts, 2, -width / 2, -height / 2),
                                    *([label("×", mouth[0] - width / 2, mouth[1] - height / 2, font_size=15, color=INK)] if name == "Balloon" else []), origin=("50%", "50%"), unit=unit, position="absolute", inset=0),
                               height=104, position="relative", **ground), remark, gap=6)
    return crossing([text(name, classes="label") for name in cases],
                    [(column(text(title, classes="label"), code(call), small(remark), gap=5), *(cell(name, way) for name in cases))
                     for way, (title, call, remark) in ways.items()], lead=170, gap=(18, 12))
