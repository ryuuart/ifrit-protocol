"""What cuts a picture: coverage, light or colour, what may be a matte, and how much of a colour counts as light."""

from functools import cache
from math import radians

import numpy as np

from sigil import Gradient, Graphics, Image, Path, kit
from sigil.compositor import layer, solid, stack
from sigil.elements import Element, box, canvas, image, linear_gradient, radial_gradient, text
from sigil.fills import frame, region
from sigil.io import to_array
from sigil.masks import mask
from sigil.signals import Readable, computed

from .form import shown as as_picture
from .look import CHECKER, INK, RED, pixel, shown, still
from .plates import FROM, GREEN, LOOSE, SIZE, bare_wall, card, embers, garbage, leaf_on_nothing, shot_on_blue, shot_on_green, sprig
from .shot import BLUE, HEIGHT, LEAF, WIDTH, cut, growth, keyed, moment, night, pen, without_the_wall

CELL = 150, 112


@cache
def scene_for_the_card() -> Image:
    return cut(moment(), 562, 40, *SIZE)


def readings(picture, plate, wall: str) -> list:
    """One picture through one plate, read three ways, each kept and removed."""
    return [mask(picture, by, mode=mode, invert=invert) for by, mode in ((plate, "alpha"), (plate, "luminance"), (keyed(plate, wall), "alpha")) for invert in (False, True)]


# Each plate: what it is, the picture that it cuts, the colour of its wall, which of the three ways serve, if any do, and what is seen.
PLATES = (
    ("A chart", card, scene_for_the_card, BLUE, (0, 2), "Greys that are opaque, beside white that goes clear. Coverage sees the right half alone, and light sees no difference. No grey has more blue than red or green, so by colour it comes out as by coverage."),
    ("Embers on black", embers, embers, BLUE, (1,), "The black is as opaque as the fire. It has no outline, only light."),
    ("A leaf on nothing", leaf_on_nothing, leaf_on_nothing, BLUE, (0, 2), "It was drawn, and drawn alone, and there is no wall for a key to take. Read by light its veins let the page through."),
    ("The spray, on blue", shot_on_blue, shot_on_blue, BLUE, (2,), "By light a wall as dark as {wall} of 255 is not gone, and what is in the shade is no lighter. By colour the wall goes and no leaf does."),
    ("The spray, on green", shot_on_green, shot_on_green, GREEN, (), "Nothing serves. By colour the leaf goes with the wall, which is why no plant is shot before green."),
)
WAYS = (("by coverage", "mask(picture, plate)"), ("by light", 'mask(…, mode="luminance")'), ("by colour", "mask(picture, keyed(plate, wall))"))


def crossing() -> Element:
    cells = [text("")] + [text("the plate", classes="over")] + [
        box(text(name, classes="over"), text(code, classes="code"), grid_column="span 2", gap=2) for name, code in WAYS]
    for name, plate, picture, wall, serves, said in PLATES:
        cells += [box(text(name, classes="label"), text(said.format(wall=let_through(wall)), classes="caption"), gap=4), shown(plate(), *CELL)]
        for place, made in enumerate(readings(picture(), plate(), wall)):
            right = place % 2 == 0 and place // 2 in serves
            cells.append(shown(made, *CELL, outline=(2, "solid", RED) if right else None, outline_offset=2 if right else None))
    feet = [text(""), text("")] + [text(word, classes="caption", color=RED if place == -1 else None) for place in range(3) for word in ("kept", "invert=True, removed")]
    return box(*cells, *feet, display="grid", grid_template_columns=f"1fr repeat(7, {CELL[0]}px)", column_gap=10, row_gap=12, align_items="start")


# From the wall to the night.

def loose_line(graphics: Graphics) -> None:
    graphics.image(shot_on_blue(), 0, 0, graphics.width, graphics.height)
    graphics.scale(graphics.width / SIZE[0])
    graphics.no_fill()
    graphics.stroke(RED)
    graphics.stroke_width(4)
    graphics.path(LOOSE)


STALK = 366, 74, 24, 12                         # where the thin stalk is, and how many pixels of the plate are shown of it
TIMES = 8


def astray(own: float) -> float:
    """Of the pixels that the plant covers in part, the share where a key is more than a tenth away from how much that is, which is known here because it was drawn."""
    plate = shot_on_blue()
    key, known = mask(mask(plate, keyed(plate, own=own)), garbage()), mask(cut(sprig(), *FROM, *SIZE), garbage())
    one, other = (np.asarray(to_array(still(each, *SIZE)))[..., 3] / 255 for each in (key, known))
    edge = (other > 0.02) & (other < 0.98)
    return float((np.abs(one - other) > 0.1)[edge].mean())


def from_the_wall() -> Element:
    """A loose matte and an exact one, then the night with a hole in it for the spray, and at last the wall's share taken out of the colour of the spray.

    Under each picture stands a piece of the thin stalk, larger.
    """
    size = 24 * TIMES, 144
    plate, ground = shot_on_blue(), cut(night(), *FROM, *SIZE)
    key = keyed(plate, own=LEAF)
    exact = mask(plate, key)
    clean = mask(exact, garbage())
    held = mask(ground, clean, invert=True)
    printed, mended = (still(stack(held, layer(strip, blend_mode="plus-lighter")), *SIZE) for strip in (clean, mask(mask(without_the_wall(plate, bare_wall(), key, SIZE), key, size=SIZE), garbage())))

    def step(whole, picture, name: str, code: str, said: str) -> Element:
        near = box(image(region(picture if isinstance(picture, Image) else still(picture, *SIZE), *STALK), width=STALK[2] * TIMES, height=STALK[3] * TIMES, image_rendering="pixelated"),
                   background=CHECKER, width=STALK[2] * TIMES, height=STALK[3] * TIMES)
        return kit.figure(box(whole, near, gap=6), label=name, code=code, caption=said)

    steps = ((exact, "By colour alone", "keyed(plate, own=0.3)", "The clamp, its stand and the dark past the wall are not blue, so they stay."),
             (clean, "Both", "mask(mask(…), garbage)", f"Two mattes, one within the other. The key takes a leaf to have {LEAF:.0%} of the blue that a grey has, and {astray(LEAF):.0%} of the edge is then more than a tenth away from what the plant covers. Taken for a grey, {astray(1):.0%} is."),
             (held, "The holdout", "mask(night, …, invert=True)", "The same matte, turned round. No night is laid where the spray will be."),
             (printed, "Printed", "plus-lighter", "Two parts of one frame, each printed once. But a pixel that the plant half covers was seen half in blue, and that came with it."),
             (mended, "The wall taken out", "seen − (1 − matte) × wall", "The wall was shot with nothing before it too, and its share is taken off. Blue is then held to the middle of the other two. The matte is as it was."))
    return kit.comparison(
        step(canvas(loose_line, width=size[0], height=size[1]), plate, "Drawn loose", "garbage = pen.path(…)", "It may be rough, so long as it touches nothing that is wanted."),
        *(step(shown(picture, *size), picture, *said) for picture, *said in steps), grid_auto_columns=f"{size[0]}px", justify_content="space-between", gap=None)


# What may be one.

MATTE = 194, 124


@cache
def behind_it() -> Image:
    return cut(moment(), 548, 50, 2.6 * MATTE[0], 2.6 * MATTE[1])


@cache
def word() -> Graphics:
    drawing = pen(*MATTE)
    drawing.text_align("center", "middle")
    drawing.text("Ember", MATTE[0] / 2, MATTE[1] / 2 + 2, font_family=kit.SANS, font_size=59, font_weight=800, letter_spacing=-4)
    return drawing


SEED_LEAF = "M 0 0 C -3 -4 -13 -9 -19 -7 C -17 -1 -8 2.5 0 0 Z"
TRUE_LEAF = "M 0 0 C -5 -3 -7 -9 -5.5 -13 C -4 -15 -1.5 -18 0 -21 C 1.5 -18 4 -15 5.5 -13 C 7 -9 5 -3 0 0 Z"


@cache
def seedling() -> Image:
    """A seed that comes up, in four frames of 48 by 32 pixels side by side: a hook, the hook with its coat on, two seed leaves, the first true ones."""
    drawing = pen(192, 32)

    def stalk(path: str, wide: float) -> None:
        drawing.no_fill()
        drawing.stroke("white")
        drawing.stroke_width(wide)
        drawing.stroke_linecap("round")
        drawing.path(Path.from_svg(path))
        drawing.no_stroke()
        drawing.fill("white")

    def blade(path: str, x: float, y: float, turn: float, large: float = 1, across: float = 1) -> None:
        with drawing.state():
            drawing.translate(x, y)
            drawing.rotate(radians(turn))
            drawing.scale(large * across, large)
            drawing.path(Path.from_svg(path))

    for frame_at in range(4):
        drawing.rect(48 * frame_at + 4, 30.4, 40, 1.6)
    stalk("M 20 31 C 20 20 30 20 30 28", 3)
    stalk("M 70 31 C 70 16 68 10 74 9 C 79 8 80 12 80 15", 2.8)
    blade("M 0 0 C 5 1 6 7 2 12 C -3 13 -6 7 -4 2 Z", 79, 12, -12)
    stalk("M 120 31 L 120 15", 2.6)
    for side in (1, -1):
        blade(SEED_LEAF, 120, 15, -8 * side, 1.0, side)
    stalk("M 168 31 L 168 14", 2.6)
    for side in (1, -1):
        blade(SEED_LEAF, 168, 21, 4 * side, 0.92, side)
        blade(TRUE_LEAF, 168, 15, 34 * side, 0.80, side)
    return still(drawing, 192, 32, fine=6)


@cache
def leaf_shape() -> Graphics:
    """The shape of the lit leaf, turned upright and brought to the middle."""
    drawing = pen(*MATTE)
    drawing.translate(MATTE[0] / 2, MATTE[1] / 2)
    drawing.rotate(radians(27))
    drawing.scale(0.43)
    drawing.image(as_picture(growth()["lit"]), -585, -158, WIDTH, HEIGHT)
    return drawing


def may_be_one(time) -> Element:
    picture, comes_up = still(behind_it(), *MATTE, fine=2), seedling()

    def wipe(at: float):
        return linear_gradient("100deg", ("black", at), ("transparent", at))

    def iris(at: float):
        return radial_gradient(("black", 0), ("black", at), ("transparent", at), ("transparent", 1), size="24px", spread_method="repeat")

    def there_and_back() -> float:
        return 0.5 - 0.5 * abs(1 - time() / 2 % 2) * 2 + 0.5

    def turn() -> float:
        return time() * 2 + 0.2

    def strip() -> Element:
        wide = MATTE[0] / 4
        return box(image(comes_up, width=MATTE[0], height=MATTE[0] / 6), box(position="absolute", top=0, width=wide, height=MATTE[0] / 6, left=computed(lambda: wide * (int(turn()) % 4)), border=(1.5, "solid", RED)),
                   width=MATTE[0], height=MATTE[0] / 6, background=INK, position="relative")

    figures = (
        ("A word", lambda: mask(picture, word(), size=MATTE), "mask(picture, word)", "Its letters are drawn by a pen, since a text is refused as a matte."),
        ("A soft edge", lambda: mask(picture, stack(word()).blurred(4), size=MATTE), "stack(word).blurred(4)", "The same word, blurred. An edge is as soft as its matte."),
        ("A wipe", computed(lambda: mask(picture, wipe(0.15 + 0.7 * there_and_back()))), "linear_gradient(…, t, t)", "Two stops at one place, moved by the clock."),
        ("Rings, as on water", computed(lambda: mask(picture, iris(0.25 + 0.6 * there_and_back()))), 'spread_method="repeat"', "The same two stops, again and again from the middle."),
        ("A figure", lambda: mask(picture, leaf_shape(), size=MATTE), "mask(picture, leaf)", "Whatever covers. A leaf is a window on the shot, teeth and all."),
        ("Drawn frame by frame", computed(lambda: mask(picture, frame(comes_up, turn(), columns=4), size=MATTE)), "frame(strip, t * 2)", "One of four drawings, by the clock: a seed comes up."),
    )
    return kit.comparison(kit.figure(shown(made if isinstance(made, Readable) else made(), *MATTE), strip() if code.startswith("frame") else None, label=name, code=code, caption=said)
                          for name, made, code, said in figures)


# The same, declared.

def declared() -> Element:
    picture, (width, height) = still(behind_it(), *MATTE, fine=2), MATTE
    twice = pen(2 * width, 2 * height)
    twice.fill(Gradient.radial(width, height, height, [("black", 0), ("black", 0.86), ("transparent", 1)]))
    twice.rect(0, 0, 2 * width, 2 * height)
    figures = (
        ("mask_image", {"mask_image": linear_gradient("100deg", ("black", 0.5), ("transparent", 0.8))}, "Read by coverage, where nothing else is said."),
        ("mask_mode", {"mask_image": linear_gradient("100deg", ("white", 0.5), ("black", 0.8)), "mask_mode": "luminance"}, "Black is as opaque as white, and is dark."),
        ("mask_size unsaid", {"mask_image": twice}, "A drawing twice as wide as the box, at its own size: one corner of it."),
        ("mask_size", {"mask_image": twice, "mask_size": "cover"}, "The same drawing, made to cover the box."),
    )
    return kit.comparison(
        kit.figure(box(image(picture, width=width, height=height, **words), background=CHECKER, width=width, height=height), label=name,
                   code="mask_image=vignette" if name == "mask_size unsaid" else f'{list(words)[-1]}="{list(words.values())[-1]}"' if len(words) > 1 else "mask_image=gradient",
                   caption=said) for name, words, said in figures)


# How light a colour is.

COLORS = (("red", "#ff0000"), ("green", "#00ff00"), ("blue", "#0000ff"), ("white, half clear", "#ffffff80"))


def let_through(color: str) -> int:
    """How much a colour lets through as a matte read by light, of 255, read from the picture it makes."""
    return pixel(still(mask(solid("white"), solid(color), mode="luminance", size=(8, 8)), 8, 8), 4, 4)[3]


def as_luminosity(color: str) -> int:
    """The grey that a colour leaves of a middle grey, blended into it by its luminosity."""
    drawing = pen(8, 8)
    drawing.fill("#808080")
    drawing.rect(0, 0, 8, 8)
    with drawing.layer(blend_mode="luminosity"):
        drawing.fill(color)
        drawing.rect(0, 0, 8, 8)
    return pixel(still(drawing, 8, 8), 4, 4)[0]


def weights() -> Element:
    """Four colours, the grey that lets as much through, and how much that is, with a mark where another law has it."""
    def line(name: str, color: str) -> list:
        amount, other = let_through(color), as_luminosity(color)
        opaque = not name.startswith("white")
        return [
            text(name, font_size=12), box(background=color, height=26, border=(1, "solid", "#00000022")),
            box(background=(amount / 255,) * 3, height=26),
            box(box(width=f"{100 * amount / 255:.2f}%", height="100%", background=INK),
                box(position="absolute", left=f"{100 * other / 255:.2f}%", top=-3, bottom=-3, width=2, background=RED) if opaque else None,
                height=26, background=kit.PALETTE.rule, position="relative"),
            text(str(amount), font_size=12, font_weight=600, text_align="right"),
            text(str(other) if opaque else "", font_size=12, color=RED, text_align="right")]

    heads = [text(word, classes="caption") for word in ("a colour", "", "a grey", "lets through, of 255", "matte", "blend")]
    table = box(*heads, *(cell for name, color in COLORS for cell in line(name, color)), display="grid",
               grid_template_columns="88px 34px 34px 1fr 30px 30px", column_gap=8, row_gap=8, align_items="center")
    return box(table, text("A matte that is read by light weighs the three as a screen shines with them. A blend by luminosity has other weights, in red, that are older than such screens.", classes="caption"), gap=12)
