"""Where a layer lies among others, where it is put, and one shot in six orders, with a seventh to make."""

from collections.abc import Callable
from functools import cache
from math import radians

from sigil import Graphics, Image, Path, kit
from sigil.compositor import layer, stack
from sigil.elements import Element, box, canvas, image, row
from sigil.geometry import Transform
from sigil.signals import computed, signal

from .look import INK, RED, shown, still
from .shot import HEIGHT, LAMP, MOMENT, TALL, WIDTH, cup, cut, lamp, letter, of_her, pen, strips

TABLE = 170, 156                                # what stands on the sill, seen close
THINGS = "lamp", "letter", "cup"


@cache
def thing(name: str) -> Image:
    """One of the three that stand on the sill of the shot, brought together so that each hides a part of the next."""
    drawing = pen(*TABLE)
    if name == "lamp":
        drawing.image(lamp(), -LAMP * 0.62 + 66, -218, WIDTH * 0.62, TALL * 0.62)
    elif name == "letter":
        drawing.translate(-596 + 50, -574 * 1.15 + 116)
        drawing.scale(0.96, 1.15)
        letter(drawing)
    else:
        drawing.translate(-482 + 96, -544 + 86)
        cup(drawing)
    return still(drawing, *TABLE, fine=2)


def set_out(name: str, **declared) -> Element:
    return image(thing(name), width=TABLE[0], height=TABLE[1], position="absolute", left=0, top=0, **declared)


def lies() -> Element:
    def on_the_sill(*held: Element) -> Element:
        return kit.well(box(position="absolute", left=0, right=0, bottom=0, height=64, background="#c9b9a0"), *held, height=TABLE[1], position="relative", padding=0, overflow="hidden")

    def tray(*held: Element, **declared) -> Element:
        return box(*held, position="absolute", inset=0, **declared)

    return kit.comparison(
        kit.figure(on_the_sill(*(set_out(name) for name in THINGS)), label="As written", code="lamp, letter, cup", caption="The last lies on top."),
        kit.figure(on_the_sill(set_out("lamp", z_index=1), set_out("letter"), set_out("cup")), label="By z_index", code="z_index=1, lamp", caption="The lamp is brought before those beside it."),
        kit.figure(on_the_sill(tray(set_out("lamp", z_index=5), set_out("letter")), tray(set_out("cup"))), label="Within a box", code="z_index=5, lamp", caption="Before the letter that shares its box, and behind the box that comes after."),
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
    for x, y, wide, color, word in ((4, 134, 124, "#c9b9a0", "a box"), (22, 112, 78, paper, "letter"), (22, 90, 78, paper, "lamp, 5"), (4, 58, 124, "#c9b9a0", "a box"), (22, 36, 78, paper, "cup")):
        sheet(x, y, wide, color, word)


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


def about(name: str, words: dict, origin: str | None, still_at: tuple[float, float] | None, transform: Transform) -> Element:
    """A strip put somewhere, over where it was, with the point that held still. A rectangle put there by the compositor's own words for it is drawn over it in red."""
    width, height = STRIP
    code = ", ".join(f'{key}="{value}"' if isinstance(value, str) else f"{key}={value}" for key, value in words.items())
    if origin is not None:
        words = {**words, "transform_origin": origin}
        code += f',\ntransform_origin="{origin}"'
    here = {"position": "absolute", "left": 38, "top": 38, "width": width, "height": height}

    def over(graphics: Graphics) -> None:
        graphics.translate(38, 38)
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(1.2)
        graphics.path(Path.rect(0, 0, width, height).transformed(transform))
        if still_at is not None:
            x, y = still_at
            graphics.line(x - 6, y, x + 6, y)
            graphics.line(x, y - 6, x, y + 6)

    return kit.figure(kit.well(box(**here, border=(1, "solid", kit.PALETTE.sky)), image(slide(), **here, **words), canvas(over, position="absolute", inset=0),
                               height=146, position="relative", padding=0), label=name, code=code)


def put() -> Element:
    width, height = STRIP
    middle, left, corner = (width / 2, height / 2), (0, height / 2), (0, 0)
    leaned = Transform.translate(*middle) @ Transform.skew(radians(-20), 0) @ Transform.translate(-middle[0], -middle[1])
    return kit.comparison(
        about("Turned", {"rotate": "20deg"}, "center", middle, Transform.rotate(radians(20), origin=middle)),
        about("Smaller", {"scale": 0.6}, "center", middle, Transform.scale(0.6, 0.6, origin=middle)),
        about("Narrowed from the left", {"scale_x": 0.4}, "left", left, Transform.scale(0.4, 1, origin=left)),
        about("Leaned", {"skew_x": "-20deg"}, "center", middle, leaned),
        about("Moved by half of itself", {"translate_x": "50%"}, None, None, Transform.translate(width / 2, 0)),
        about("Turned about a corner", {"rotate": "20deg"}, "0 0", corner, Transform.rotate(radians(20), origin=corner)))


def absent() -> Element:
    def three(**middle) -> Element:
        return row(*(box(image(slide(), width=57, height=88, object_fit="cover", object_position="10% 50%"), **(middle if place == 1 else {})) for place in range(3)), gap=6)
    return kit.comparison(
        kit.figure(kit.well(three(), height=140), label="Three", caption="As they stand."),
        kit.figure(kit.well(three(opacity=0), height=140), label="Unseen", code="opacity=0", caption="It keeps its place."),
        kit.figure(kit.well(three(display="none"), height=140), label="Not there", code='display="none"', caption="The others close up."))


TRACK = "M 24 10 C 44 38 2 58 26 88 C 48 116 10 136 34 162"


def runs(time) -> Element:
    """A drop on each of four tracks down the pane, a fourth of the way apart, turned in three ways as it goes."""
    curves = [Path.from_svg(TRACK).transformed(Transform.translate(across, 0)) for across in (0, 45, 90, 135)]
    # Its point is up, so that a turn of nothing leaves it as it hangs.
    drop = Path.from_svg("M 8 0 C 9.5 7 15 13 15 18 C 15 27 1 27 1 18 C 1 13 6.5 7 8 0 Z")

    def track(graphics: Graphics) -> None:
        graphics.no_fill()
        graphics.stroke(kit.PALETTE.sky)
        for curve in curves:
            graphics.path(curve)

    def one(turn: str, said: str) -> Element:
        drops = [box(width=16, height=25, border_shape=drop, background=INK, position="absolute", offset_path=curve, offset_rotate=turn,
                     offset_distance=computed(lambda lead=25 * place: f"{4 + (14 * time() + lead) % 92:.2f}%")) for place, curve in enumerate(curves)]
        return kit.figure(kit.well(canvas(track, position="absolute", inset=0), *drops, height=172, padding=0, position="relative"), code=f'offset_rotate="{turn}"', caption=said)
    return kit.comparison(one("auto", "The right of it goes first, so it lies across its way."), one("auto -90deg", "Turned back by a quarter: its foot goes first and its tail trails."),
                          one("0deg", "It hangs, whichever way it goes."))


# One shot in six orders, with a seventh to make.

RIGHT = ("street", "rain", "room", "figure", "light")
# What is seen closer, under each: where its corner is in the shot. Her front by the lamp, the sill, a bar of the window before her, her sleeve, and the shade.
FRONT, SILL, BAR, BACK, CLOTH = (318, 330), (622, 504), (430, 262), (480, 330), (176, 262)
NEAR = 170, 84
ORDERS = (
    (RIGHT, None, "Right", "Its light lies over her dress.", FRONT),
    (("street", "rain", "room", "light", "figure"), "light", "She is before the light", "She is cut from it, dark-edged.", FRONT),
    (("street", "room", "rain", "figure", "light"), "rain", "The rain is before the wall", "It rains indoors.", SILL),
    (("street", "rain", "figure", "room", "light"), "figure", "She is behind the wall", "She stands outside.", BAR),
    (("street", "room", "figure", "rain", "light"), "rain", "The rain is before her", "Now it rains on her too.", BACK),
    (("light", "street", "rain", "room", "figure"), "light", "The light is at the bottom", "And is covered. The lamp gives none.", CLOTH),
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


def in_order(order, close: tuple[int, int] = FRONT) -> tuple[Image, Image]:
    """The five in some order, and one place of it at its own size."""
    layers = [layer(picture, blend_mode=mode, opacity=opacity) for picture, mode, opacity in (small_strips()[name] for name in order)]
    whole = still(stack(*layers), WIDTH, HEIGHT)
    drawing = pen(2 * SMALL[0], 2 * SMALL[1])
    drawing.image(whole, -122, -62, WIDTH * 0.62, HEIGHT * 0.62)
    return still(drawing, 2 * SMALL[0], 2 * SMALL[1]), cut(whole, *close, *NEAR)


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

    def both(whole, close) -> Element:
        return box(shown(whole, *SMALL), shown(close, *NEAR), gap=6)

    figures = [kit.figure(both(*in_order(each, close)), canvas(ranks(lambda each=each: each, lambda moved=moved: moved), width=SMALL[0], height=92), label=name, caption=said)
               for each, moved, name, said, close in ORDERS]
    figures.append(kit.figure(both(computed(lambda: pictures()[0]), computed(lambda: pictures()[1])), box(canvas(ranks(order, furthest), width=SMALL[0], height=92), names(), position="relative"),
                              label="Yours", caption="Press a name, and it goes up by one."))
    return kit.comparison(*figures, gap=15)
