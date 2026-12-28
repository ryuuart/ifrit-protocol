"""Where a layer lies among others, where it is put, and one shot in six orders, with a seventh to make."""

from collections.abc import Callable
from functools import cache
from math import radians

from sigil import Graphics, Image, Path, kit
from sigil.compositor import layer, stack
from sigil.elements import Element, box, canvas, image, row, text
from sigil.geometry import Transform
from sigil.signals import computed, signal

from .look import INK, RED, shown, still
from .shot import HEIGHT, MOMENT, WIDTH, of_her, pen, strips

GELS = ("#e4002b", "#1f6fb2", "#f0b400")
GEL = 84, 62


def gel(place: int, **declared) -> Element:
    """A sheet of coloured film in a frame, with its number."""
    return box(text(str(place + 1), font_size=12, font_weight=700, color="#ffffff"), width=GEL[0], height=GEL[1], background=GELS[place], border=(4, "solid", "#ffffff"),
               padding=(3, 6), position="absolute", left=14 + 34 * place, top=12 + 26 * place, **declared)


def stacked(*gels: Element) -> Element:
    return kit.well(*gels, height=156, position="relative", padding=0)


def lies() -> Element:
    def tray(*held: Element, **declared) -> Element:
        return box(*held, position="absolute", inset=0, **declared)

    return kit.comparison(
        kit.figure(stacked(*(gel(place) for place in range(3))), label="As written", caption="The last lies on top."),
        kit.figure(stacked(gel(0, z_index=1), gel(1), gel(2)), label="By z_index", code="z_index=1 on the first", caption="It is brought over those beside it."),
        kit.figure(stacked(tray(gel(0, z_index=5), gel(1)), tray(gel(2))), label="Within a box", code="z_index=5, in another box", caption="Over all in its own box, and under the box that comes after."),
        kit.figure(kit.well(canvas(trays, width=162, height=140), height=156, padding=0), label="As trays", caption="A box is a tray of what it holds. A number moves a sheet within its tray."))


def trays(graphics: Graphics) -> None:
    def sheet(x: float, y: float, wide: float, color, line=INK) -> None:
        graphics.fill(color)
        graphics.stroke(line)
        graphics.stroke_width(1)
        graphics.quad(x, y, x + wide, y, x + wide + 26, y - 20, x + 26, y - 20)

    sheet(4, 126, 124, kit.PALETTE.background)
    sheet(34, 108, 72, GELS[1])
    sheet(24, 90, 72, GELS[0])
    sheet(4, 58, 124, kit.PALETTE.background)
    sheet(48, 40, 72, GELS[2])
    graphics.no_stroke()
    graphics.fill(INK)
    for y, word in ((150, "box 1"), (82, "box 2")):
        graphics.text(word, 4, y - 10, font_family=kit.SANS, font_size=10)


# Put about a point.

STRIP = 92, 69


@cache
def slide() -> Image:
    return still(stack(ground(), of_her(796, 34, 280, 210, fine=1)), 280, 210)


def ground() -> Graphics:
    drawing = pen(280, 210)
    drawing.fill("#7fa3b8")
    drawing.rect(0, 0, 280, 210)
    return drawing


def about(name: str, words: dict, origin: tuple[float, float] | None, transform: Transform) -> Element:
    """A strip put somewhere, over where it was, with the point that held still. A rectangle put there by the compositor's own words for it is drawn over it in red."""
    width, height = STRIP
    code = ", ".join(f'{key}="{value}"' if isinstance(value, str) else f"{key}={value}" for key, value in words.items())
    here = {"position": "absolute", "left": 38, "top": 38, "width": width, "height": height}

    def over(graphics: Graphics) -> None:
        graphics.translate(38, 38)
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(1.2)
        graphics.path(Path.rect(0, 0, width, height).transformed(transform))
        if origin is not None:
            x, y = origin
            graphics.line(x - 6, y, x + 6, y)
            graphics.line(x, y - 6, x, y + 6)

    return kit.figure(kit.well(box(**here, border=(1, "solid", kit.PALETTE.sky)), image(slide(), **here, transform_origin=origin or (0, 0), **words), canvas(over, position="absolute", inset=0),
                               height=146, position="relative", padding=0), label=name, code=code)


def put() -> Element:
    width, height = STRIP
    middle, left, corner = (width / 2, height / 2), (0, height / 2), (0, 0)
    leaned = Transform.translate(*middle) @ Transform.skew(radians(-20), 0) @ Transform.translate(-middle[0], -middle[1])
    return kit.comparison(
        about("Turned", {"rotate": "20deg"}, middle, Transform.rotate(radians(20), origin=middle)),
        about("Smaller", {"scale": 0.6}, middle, Transform.scale(0.6, 0.6, origin=middle)),
        about("Narrowed from the left", {"scale_x": 0.4}, left, Transform.scale(0.4, 1, origin=left)),
        about("Leaned", {"skew_x": "-20deg"}, middle, leaned),
        about("Moved by half of itself", {"translate_x": "50%"}, None, Transform.translate(width / 2, 0)),
        about("Turned about a corner", {"rotate": "20deg"}, corner, Transform.rotate(radians(20), origin=corner)))


def absent() -> Element:
    def three(**middle) -> Element:
        return row(*(box(image(slide(), width=57, height=88, object_fit="cover", object_position="10% 50%"), **(middle if place == 1 else {})) for place in range(3)), gap=6)
    return kit.comparison(
        kit.figure(kit.well(three(), height=140), label="Three", caption="As they stand."),
        kit.figure(kit.well(three(opacity=0), height=140), label="Unseen", code="opacity=0", caption="It keeps its place."),
        kit.figure(kit.well(three(display="none"), height=140), label="Not there", code='display="none"', caption="The others close up."))


TRACK = "M 24 12 C 44 40 2 56 30 88 C 54 116 14 132 40 160"


def runs(time) -> Element:
    """A drop at five places of its run down the pane, turned along the way or kept upright."""
    curves = [Path.from_svg(TRACK).transformed(Transform.translate(across, 0)) for across in (18, 91, 164, 237)]
    drop = Path.from_svg("M 9 0 C 11 6 18 12 18 18 C 18 27 0 27 0 18 C 0 12 7 6 9 0 Z")

    def track(graphics: Graphics) -> None:
        graphics.no_fill()
        graphics.stroke(kit.PALETTE.sky)
        for curve in curves:
            graphics.path(curve)

    def one(name: str, code: str, **words) -> Element:
        drops = [box(width=18, height=24, border_shape=drop, background=RED if at is None else INK, position="absolute", offset_path=curve,
                     offset_distance=computed(lambda lead=31 * place: f"{(20 * time() + lead) % 100:.2f}%") if at is None else f"{at}%", **words)
                 for place, curve in enumerate(curves) for at in ((6 + 7 * place, 34 + 5 * place, 66 + 4 * place, None))]
        return kit.figure(kit.well(canvas(track, position="absolute", inset=0), *drops, height=170, padding=0, position="relative"), code=code, caption=name)
    return kit.comparison(one("It turns with its way.", "offset_path=curve"), one("It hangs as a drop does.", 'offset_rotate="0deg"', offset_rotate="0deg"))


# One shot in six orders, with a seventh to make.

RIGHT = ("street", "rain", "room", "figure", "light")
ORDERS = (
    (RIGHT, None, "Right", "The light is before her."),
    (("street", "rain", "room", "light", "figure"), "light", "She is before the light", "And is cut from it, dark-edged."),
    (("street", "room", "rain", "figure", "light"), "rain", "The rain is before the wall", "It rains indoors."),
    (("street", "rain", "figure", "room", "light"), "figure", "She is behind the wall", "She stands outside."),
    (("street", "room", "figure", "rain", "light"), "rain", "The rain is before all", "Now it rains on her too."),
    (("light", "street", "rain", "room", "figure"), "light", "The light is at the bottom", "And is covered. The lamp gives none."),
)
SMALL = 170, 128
NEARER = 470                                    # she is brought to the lamp, where its light lies over her


@cache
def small_strips() -> dict:
    """The five for a small picture, each done at the size of the shot."""
    done = {}
    for name, strip in strips(MOMENT).items():
        if name in RIGHT:
            drawing = pen()
            drawing.image(still(stack(strip.node), WIDTH, HEIGHT), -NEARER if name == "figure" else 0, 0)
            picture = still(drawing, WIDTH, HEIGHT)
            # Rain that is thin at the size of the shot is lost at this one, so it is laid on itself.
            done[name] = still(stack(*[layer(picture, blend_mode="plus-lighter")] * 3), WIDTH, HEIGHT) if name == "rain" else picture, strip.blend_mode, strip.opacity
    return done


def in_order(order) -> Image:
    layers = [layer(picture, blend_mode=mode, opacity=opacity) for picture, mode, opacity in (small_strips()[name] for name in order)]
    drawing = pen(2 * SMALL[0], 2 * SMALL[1])
    drawing.image(still(stack(*layers), WIDTH, HEIGHT), -122, -62, WIDTH * 0.62, HEIGHT * 0.62)
    return still(drawing, 2 * SMALL[0], 2 * SMALL[1])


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
    picture = signal(in_order(RIGHT))

    def lift(name: str) -> Callable[[], None]:
        def up() -> None:
            now = list(order())
            place = now.index(name)
            # The topmost goes round to the bottom.
            now.insert(place + 1 if place < len(now) - 1 else 0, now.pop(place))
            order.set(tuple(now))
            picture.set(in_order(now))
        return up

    def furthest() -> str | None:
        name = max(RIGHT, key=lambda name: abs(order().index(name) - RIGHT.index(name)))
        return name if order() != RIGHT else None

    def names() -> Element:
        return box(*(box(width=SMALL[0] - 100, height=18, position="absolute", left=100, top=computed(lambda name=name: 18 * (len(RIGHT) - 1 - order().index(name))), on_click=lift(name), key=f"raise {name}") for name in RIGHT),
                   position="absolute", inset=0)

    figures = [kit.figure(shown(in_order(each), *SMALL), canvas(ranks(lambda each=each: each, lambda moved=moved: moved), width=SMALL[0], height=92), label=name, caption=said)
               for each, moved, name, said in ORDERS]
    figures.append(kit.figure(shown(computed(picture), *SMALL), box(canvas(ranks(order, furthest), width=SMALL[0], height=92), names(), position="relative"), label="Yours",
                              caption="Press a name, and it goes up by one."))
    return kit.comparison(*figures, gap=15)
