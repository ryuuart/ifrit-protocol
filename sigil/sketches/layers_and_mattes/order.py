"""Where a layer lies among others, where it is put, and one shot in six orders, with a seventh to make."""

from collections.abc import Callable
from functools import cache
from math import radians

from sigil import Graphics, Image, Path, kit
from sigil.compositor import layer, stack
from sigil.elements import Element, box, canvas, image, row, text
from sigil.geometry import Transform
from sigil.signals import computed, signal

from .daylight import berry, husk, leaf
from .husk import Husk
from .leaf import Leaf
from .look import INK, RED, shown, still
from .shot import HEIGHT, MOMENT, WIDTH, cut, pen, strips

TABLE = 170, 156                                # what is laid out on paper
THINGS = "husk", "leaf", "berry"


@cache
def thing(name: str) -> Image:
    """One of the three, laid so that each hides a part of the next."""
    if name == "husk":
        return husk(TABLE, Husk((74, 12, 0), 45, tilt=12, turn=22))
    if name == "leaf":
        return leaf(TABLE, Leaf((24, 128, 0), -34, 138, pitch=4, roll=10, droop=34, curl=8, seed=2))
    return berry(TABLE, 104, 108, 23)


def set_out(name: str, **declared) -> Element:
    return image(thing(name), width=TABLE[0], height=TABLE[1], position="absolute", left=0, top=0, **declared)


def lies() -> Element:
    def on_paper(*held: Element) -> Element:
        return kit.well(*held, height=TABLE[1], position="relative", padding=0, overflow="hidden")

    def tray(*held: Element, **declared) -> Element:
        return box(*held, position="absolute", inset=0, **declared)

    return kit.comparison(
        kit.figure(on_paper(*(set_out(name) for name in THINGS)), label="As written", code="husk, leaf, berry", caption="The last lies on top."),
        kit.figure(on_paper(set_out("husk", z_index=1), set_out("leaf"), set_out("berry")), label="By z_index", code="z_index=1, husk", caption="The husk is brought before those beside it."),
        kit.figure(on_paper(tray(set_out("husk", z_index=5), set_out("leaf")), tray(set_out("berry"))), label="Within a box", code="z_index=5, husk", caption="Before the leaf that shares its box, and behind the box that comes after."),
        kit.figure(kit.well(canvas(trays, width=162, height=140), height=TABLE[1], padding=0), label="As trays", caption="A box is a tray of what it holds. A number moves a thing within its tray."))


def trays(graphics: Graphics) -> None:
    """The third of them from the side: two boxes, and what each holds from the bottom up."""
    def sheet(x: float, y: float, wide: float, color, word: str) -> None:
        graphics.fill(color)
        graphics.stroke(INK)
        graphics.stroke_width(1)
        graphics.quad(x, y, x + wide, y, x + wide + 26, y - 20, x + 26, y - 20)
        graphics.no_stroke()
        graphics.fill(INK)
        graphics.text(word, x + 24, y - 6, font_family=kit.SANS, font_size=10.5)

    paper = kit.PALETTE.background
    for x, y, wide, color, word in ((4, 134, 124, "#c9b9a0", "a box"), (22, 112, 78, paper, "leaf"), (22, 90, 78, paper, "husk, 5"), (4, 58, 124, "#c9b9a0", "a box"), (22, 36, 78, paper, "berry")):
        sheet(x, y, wide, color, word)


# Put about a point.

STRIP = 92, 69
WELL = 148
STALK = 8, 58                                   # where in the strip the stalk of the leaf ends


@cache
def pressed(alone: bool) -> Image:
    """A leaf pressed on pale blue, or the leaf alone."""
    drawing = pen(*STRIP)
    if not alone:
        drawing.fill("#bcd3dc")
        drawing.rect(0, 0, *STRIP)
    drawing.stroke("#6d7a3a")
    drawing.stroke_width(1.6)
    drawing.line(*STALK, 17, 51)
    drawing.image(leaf(STRIP, Leaf((15, 52, 0), -36, 76, pitch=4, roll=8, droop=26, curl=6, seed=1)), 0, 0, *STRIP)
    return still(drawing, *STRIP, fine=3)


@cache
def standing() -> Image:
    """The leaf alone, upright, its stalk in the ground at the middle of the foot."""
    drawing = pen(*STRIP)
    drawing.stroke("#6d7a3a")
    drawing.stroke_width(1.6)
    drawing.line(46, 69, 46, 56)
    drawing.image(leaf(STRIP, Leaf((46, 60, 0), -92, 58, pitch=4, roll=10, droop=10, curl=6, seed=1)), 0, 0, *STRIP)
    return still(drawing, *STRIP, fine=3)


def about(name: str, words: dict, origin: str | None, still_at: tuple[float, float] | None, transform: Transform, of: Image | None = None, top: float = 38, left: float = (WELL - STRIP[0]) / 2, **looks) -> Element:
    """A strip put somewhere, over where it was, with the point that held still. A rectangle put there by the compositor's own words for it is drawn over it in red."""
    width, height = STRIP
    caption, code = None, ", ".join(f'{key}="{value}"' if isinstance(value, str) else f"{key}={value}" for key, value in words.items())
    if origin is not None:
        words = {**words, "transform_origin": origin}
        caption = f'transform_origin="{origin}"'
    here = {"position": "absolute", "left": left, "top": top, "width": width, "height": height}

    def over(graphics: Graphics) -> None:
        graphics.translate(left, top)
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(1.2)
        graphics.path(Path.rect(0, 0, width, height).transformed(transform))
        if still_at is not None:
            x, y = still_at
            graphics.line(x - 6, y, x + 6, y)
            graphics.line(x, y - 6, x, y + 6)

    was = image(of, **here) if of is not None else box(**here, border=(1, "solid", kit.PALETTE.sky))
    return kit.figure(kit.well(image(of or pressed(False), **here, **words, **looks), was, canvas(over, position="absolute", inset=0),
                               width=WELL, height=146, position="relative", padding=0, overflow="hidden"), label=name, code=code, caption=caption)


def put() -> Element:
    width, height = STRIP
    middle, left, foot = (width / 2, height / 2), (0, height / 2), (width / 2, height)
    leaned = Transform.translate(*middle) @ Transform.skew(radians(-20), 0) @ Transform.translate(-middle[0], -middle[1])
    thrown = Transform.translate(*foot) @ Transform.skew(radians(-40), 0) @ Transform.scale(1, 0.5) @ Transform.translate(-foot[0], -foot[1])
    return kit.comparison(
        about("Turned", {"rotate": "20deg"}, "center", middle, Transform.rotate(radians(20), origin=middle)),
        about("Smaller", {"scale": 0.6}, "center", middle, Transform.scale(0.6, 0.6, origin=middle)),
        about("Narrowed from the left", {"scale_x": 0.4}, "left", left, Transform.scale(0.4, 1, origin=left)),
        about("Leaned", {"skew_x": "-20deg"}, "center", middle, leaned),
        about("Moved by half of itself", {"translate_x": "50%"}, None, None, Transform.translate(width / 2, 0), left=5),
        about("Turned about its stalk", {"rotate": "20deg"}, f"{STALK[0]}px {STALK[1]}px", STALK, Transform.rotate(radians(20), origin=STALK)),
        about("Turned over, in water", {"scale_y": -1}, "bottom", foot, Transform.scale(1, -1, origin=foot), of=standing(), top=5, opacity=0.4),
        about("Laid down, a shadow", {"scale_y": 0.5, "skew_x": "-40deg"}, "bottom", foot, thrown, of=standing(), top=58, left=12, filter="brightness(0) blur(1px)", opacity=0.45),
        gap=13)


def absent() -> Element:
    size = 57, 88

    def three(**middle) -> Element:
        return row(*(box(image(husk(size, Husk((28, 8, 0), 24, tilt=(4, -5, 7)[place], turn=20 + 50 * place)), width=size[0], height=size[1]), **(middle if place == 1 else {})) for place in range(3)), gap=6)
    return kit.comparison(
        kit.figure(kit.well(three(), height=140), label="Three", caption="As they hang."),
        kit.figure(kit.well(three(opacity=0), height=140), label="Unseen", code="opacity=0", caption="It keeps its place."),
        kit.figure(kit.well(three(display="none"), height=140), label="Not there", code='display="none"', caption="The others close up."))


FALLEN = 30, 48
TRACK = "M 24 10 C 44 38 2 58 26 88 C 48 116 10 136 34 162"


@cache
def hanging() -> Image:
    """The leaf as it hangs, its stalk up, so that a turn of nothing leaves it as it hung."""
    drawing = pen(*FALLEN)
    drawing.stroke("#6d7a3a")
    drawing.stroke_width(1.6)
    drawing.line(FALLEN[0] / 2, 0, FALLEN[0] / 2, 7)
    drawing.image(leaf(FALLEN, Leaf((FALLEN[0] / 2, 6, 0), 88, FALLEN[1] - 8, pitch=4, roll=10, droop=8, curl=6, seed=1)), 0, 0, *FALLEN)
    return still(drawing, *FALLEN, fine=3)


def runs(time) -> Element:
    """The leaf on each of three ways down through the air, a third of the way apart, turned in three ways as it goes."""
    curves = [Path.from_svg(TRACK).transformed(Transform.translate(across, 0)) for across in (8, 69, 130)]

    def track(graphics: Graphics) -> None:
        graphics.no_fill()
        graphics.stroke(kit.PALETTE.sky)
        for curve in curves:
            graphics.path(curve)

    def one(turn: str, said: str) -> Element:
        leaves = [image(hanging(), width=FALLEN[0], height=FALLEN[1], position="absolute", offset_path=curve, offset_rotate=turn,
                     offset_distance=computed(lambda lead=31 * place: f"{10 + (14 * time() + lead) % 80:.2f}%")) for place, curve in enumerate(curves)]
        return kit.figure(kit.well(canvas(track, position="absolute", inset=0), *leaves, height=172, padding=0, position="relative"), code=f'offset_rotate="{turn}"', caption=said)
    return kit.comparison(one("auto", "The right of it goes first, so it lies across its way."), one("auto -90deg", "Turned back by a quarter: its tip goes first and its stalk trails."),
                          one("0deg", "It hangs as it hung, whichever way it goes."))


# One shot in six orders, with a seventh to make.

RIGHT = ("night", "spray", "lantern", "sparks", "glow")
NEAR = 82, 84
# Under each is one place of it at its own size, in the right order and in this one: where the place's corner is in the shot.
BESIDE, OVER, BERRY_AT, BELOW = (704, 104), (744, 66), (760, 194), (742, 268)
ORDERS = (
    (RIGHT, None, "Right", "Two leaves are behind the husk, and are seen through its net.", BESIDE),
    (("night", "lantern", "spray", "sparks", "glow"), "lantern", "Lantern behind spray", "Those two come before it, and it is their lit faces that we see. Before a lamp a leaf shows its other side, and glows.", BESIDE),
    (("night", "sparks", "spray", "lantern", "glow"), "sparks", "Sparks behind spray", "Those that crossed the leaves are gone, and the fire is behind the plant.", OVER),
    (("night", "spray", "glow", "lantern", "sparks"), "glow", "Glow behind lantern", "The net and the berry are sharp and dry, for no air before them is lit.", BERRY_AT),
    (("glow", "night", "spray", "lantern", "sparks"), "glow", "Glow at the bottom", "And is covered. It burns and lights no air.", BELOW),
    (("spray", "night", "lantern", "sparks", "glow"), "night", "Night over spray", "No leaf, no stem. It hangs from nothing.", BESIDE),
)
SMALL = 170, 128


@cache
def small_strips() -> dict:
    """The five for a small picture, each done at the size of the shot."""
    return {name: (still(stack(strip.node), WIDTH, HEIGHT), strip.blend_mode, strip.opacity) for name, strip in strips(MOMENT).items() if name in RIGHT}


def entire(order) -> Image:
    """The five in some order, at the size of the shot."""
    layers = [layer(picture, blend_mode=mode, opacity=opacity) for picture, mode, opacity in (small_strips()[name] for name in order)]
    return still(stack(*layers), WIDTH, HEIGHT)


def in_order(order, close: tuple[int, int] = BESIDE) -> tuple[Image, Image]:
    """The part of it round the lantern, and one place of it."""
    whole = entire(order)
    return cut(whole, 612, 12, 2.4 * SMALL[0], 2.4 * SMALL[1]), cut(whole, *close, *NEAR)


def ranks(order: Callable[[], tuple], moved: Callable[[], str | None]) -> Callable[[Graphics], None]:
    """The five names from the top down, each joined to its place in the right order."""
    def draw(graphics: Graphics) -> None:
        for rank, name in enumerate(reversed(order())):
            was, color = len(RIGHT) - 1 - RIGHT.index(name), RED if name == moved() else INK
            graphics.no_fill()
            graphics.stroke(color)
            graphics.stroke_width(1.8 if color == RED else 1)
            start, end = 9 + 18 * was, 9 + 18 * rank
            graphics.bezier(4, start, 44, start, 58, end, 98, end)
            graphics.no_stroke()
            graphics.fill(color)
            graphics.circle(4, start, 2.5)
            graphics.text(name, 105, end + 4, font_family=kit.SANS, font_size=12, font_weight=700 if color == RED else 400)
    return draw


def seven() -> Element:
    order = signal(RIGHT)
    pictures = signal(in_order(RIGHT))

    def lift(name: str) -> Callable[[], None]:
        def up() -> None:
            now = list(order())
            place = now.index(name)
            # The topmost goes round to the bottom.
            now.insert(place + 1 if place < len(now) - 1 else 0, now.pop(place))
            order.set(tuple(now))
            pictures.set(in_order(now))
        return up

    def furthest() -> str | None:
        name = max(RIGHT, key=lambda name: abs(order().index(name) - RIGHT.index(name)))
        return name if order() != RIGHT else None

    def names() -> Element:
        return box(*(box(width=SMALL[0] - 100, height=18, position="absolute", left=100, top=computed(lambda name=name: 18 * (len(RIGHT) - 1 - order().index(name))), on_click=lift(name), key=f"raise {name}") for name in RIGHT),
                   position="absolute", inset=0)

    def both(whole, close, at: tuple[int, int]) -> Element:
        """The small picture, and under it the one place, right and as it is here."""
        return box(shown(whole, *SMALL), row(*(box(shown(picture, *NEAR), text(said, classes="caption"), gap=2) for picture, said in ((in_order(RIGHT, at)[1], "right"), (close, "here"))), gap=6), gap=6)

    figures = []
    for each, moved, name, said, at in ORDERS:
        whole, close = in_order(each, at)
        # The right one has nothing to stand beside, and shows more of the place.
        seen = both(whole, close, at) if moved else box(shown(whole, *SMALL), box(shown(cut(entire(each), *at, SMALL[0], NEAR[1]), SMALL[0], NEAR[1]), text("right", classes="caption"), gap=2), gap=6)
        figures.append(kit.figure(seen, canvas(ranks(lambda each=each: each, lambda moved=moved: moved), width=SMALL[0], height=92), label=name, caption=said))
    figures.append(kit.figure(both(computed(lambda: pictures()[0]), computed(lambda: pictures()[1]), BESIDE), box(canvas(ranks(order, furthest), width=SMALL[0], height=92), names(), position="relative"),
                              label="Yours", caption="Press a name, and it goes up by one."))
    return kit.comparison(*figures, gap=15)
