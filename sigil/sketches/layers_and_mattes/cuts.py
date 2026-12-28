"""What cuts a picture: coverage, light or colour, what may be a matte, and how much of a colour counts as light."""

from functools import cache

from sigil import Gradient, Graphics, Image, Path, kit
from sigil.compositor import layer, solid, stack
from sigil.elements import Element, box, canvas, image, linear_gradient, radial_gradient, text
from sigil.fills import frame, region
from sigil.masks import mask
from sigil.signals import Readable, computed

from .look import CHECKER, INK, RED, pixel, shown, still
from .plates import LOOSE, SIZE, card, flame, garbage, keyed, shot_on_green, unspilled
from .shot import TALL, WIDTH, cut, her, moment, pen, towers

CELL = 150, 112


@cache
def scene_for_the_card() -> Image:
    return cut(moment(), 176, 150, *SIZE)


def readings(picture, plate) -> list:
    """One picture through one plate, read three ways, each kept and removed."""
    return [mask(picture, by, mode=mode, invert=invert) for by, mode in ((plate, "alpha"), (plate, "luminance"), (keyed(plate), "alpha")) for invert in (False, True)]


PLATES = (
    ("A chart", card, scene_for_the_card, 0, "Greys that are opaque, beside white that goes clear. Coverage sees the right half alone, and light sees no difference. There is no green in it, so by colour it comes out as by coverage."),
    ("A match on black", flame, flame, 1, "The black is as opaque as the fire. It has no outline, only light."),
    ("Her, on green", shot_on_green, shot_on_green, 2, "Brighter than the wall in the face and darker in the hair, so no one level of light parts them. Only colour does."),
)
WAYS = (("by coverage", "mask(picture, plate)"), ("by light", 'mask(…, mode="luminance")'), ("by colour", "mask(picture, keyed(plate))"))


def crossing() -> Element:
    cells = [text("")] + [text("the plate", classes="over")] + [
        box(text(name, classes="over"), text(code, classes="code"), grid_column="span 2", gap=2) for name, code in WAYS]
    for name, plate, picture, serves, said in PLATES:
        cells += [box(text(name, classes="label"), text(said, classes="caption"), gap=4), shown(plate(), *CELL)]
        for place, made in enumerate(readings(picture(), plate())):
            right = place == 2 * serves
            cells.append(shown(made, *CELL, outline=(2, "solid", RED) if right else None, outline_offset=2 if right else None))
    feet = [text(""), text("")] + [text(word, classes="caption", color=RED if place == -1 else None) for place in range(3) for word in ("kept", "invert=True, removed")]
    return box(*cells, *feet, display="grid", grid_template_columns=f"1fr repeat(7, {CELL[0]}px)", column_gap=10, row_gap=12, align_items="start")


# From the wall to the window.

def loose_line(graphics: Graphics) -> None:
    graphics.image(shot_on_green(), 0, 0, graphics.width, graphics.height)
    graphics.scale(graphics.width / SIZE[0])
    graphics.no_fill()
    graphics.stroke(RED)
    graphics.stroke_width(4)
    graphics.path(LOOSE)


@cache
def night() -> Image:
    return cut(towers(), 576, 206, *SIZE)


HAIR = 257, 175, 24, 12                         # where a loose hair leaves the pins, and how many pixels of the plate are shown of it
TIMES = 8


def from_the_wall() -> Element:
    """A loose matte and an exact one, then what is not her held out of the ground, and at last the light of the wall taken out of her.

    Under each picture stands one loose hair of it, larger.
    """
    size = 24 * TIMES, 144
    plate = shot_on_green()
    exact = mask(plate, keyed(plate))
    clean = mask(exact, garbage())
    held = mask(night(), clean, invert=True)
    printed, mended = (still(stack(held, layer(strip, blend_mode="plus-lighter")), *SIZE) for strip in (clean, unspilled(clean)))

    def step(whole, picture, name: str, code: str, said: str) -> Element:
        near = box(image(region(picture if isinstance(picture, Image) else still(picture, *SIZE), *HAIR), width=HAIR[2] * TIMES, height=HAIR[3] * TIMES, image_rendering="pixelated"),
                   background=CHECKER, width=HAIR[2] * TIMES, height=HAIR[3] * TIMES)
        return kit.figure(box(whole, near, gap=6), label=name, code=code, caption=said)

    steps = ((exact, "By colour alone", "mask(plate, keyed(plate))", "The stand and the end of the wall are not green, so they stay."),
             (clean, "Both", "mask(mask(…), garbage)", "Two mattes, one within the other."),
             (held, "The holdout", "mask(…, invert=True)", "The same matte, turned round. No ground is laid where she will be."),
             (printed, "Printed", "plus-lighter", "Two parts of one frame, each printed once. But the wall came with thin hair and every edge, in green: its spill."),
             (mended, "The spill taken out", "green ≤ (red + blue) / 2", "Green is held to the middle of the other two, and the hair is brown. The matte is as it was."))
    return kit.comparison(
        step(canvas(loose_line, width=size[0], height=size[1]), plate, "Drawn loose", "garbage = pen.path(…)", "It may be rough, so long as it touches nothing of her."),
        *(step(shown(picture, *size), picture, *said) for picture, *said in steps), grid_auto_columns=f"{size[0]}px", justify_content="space-between", gap=None)


# What may be one.

MATTE = 194, 124


@cache
def behind_it() -> Image:
    return cut(moment(), 520, 40, 2.6 * MATTE[0], 2.6 * MATTE[1])


@cache
def word() -> Graphics:
    drawing = pen(*MATTE)
    drawing.text_align("center", "middle")
    drawing.text("Rain", MATTE[0] / 2, MATTE[1] / 2 + 2, font_family=kit.SANS, font_size=82, font_weight=800, letter_spacing=-4)
    return drawing


@cache
def splash() -> Image:
    """A drop that meets a sill, in four frames of 48 by 32 pixels side by side."""
    drawing = pen(192, 32)
    drawing.path(falling(24, 15))
    drawing.ellipse(72, 26, 13, 3)
    for lean, high in ((-9, 9), (0, 15), (9, 10)):
        drawing.triangle(72 + lean - 2.6, 26, 72 + lean + 2.6, 26, 72 + 1.5 * lean, 27 - high)
        drawing.circle(72 + 1.7 * lean, 23.5 - high, 1.2)
    drawing.ellipse(120, 27, 18, 3)
    for x, y, radius in ((103, 14, 2), (112, 7, 1.7), (121, 4, 2.2), (131, 9, 1.6), (138, 16, 2)):
        drawing.circle(x, y, radius)
    drawing.no_fill()
    drawing.stroke("white")
    drawing.stroke_width(1.6)
    drawing.ellipse(168, 27, 21, 3)
    return still(drawing, 192, 32, fine=6)


def falling(x: float, y: float) -> Path:
    return Path.from_svg(f"M {x} {y - 13} C {x + 2} {y - 5} {x + 7} {y} {x + 7} {y + 4} C {x + 7} {y + 12} {x - 7} {y + 12} {x - 7} {y + 4} C {x - 7} {y} {x - 2} {y - 5} {x} {y - 13} Z")


def may_be_one(time) -> Element:
    picture, drops = still(behind_it(), *MATTE, fine=2), splash()
    small_her = pen(*MATTE)
    small_her.scale(MATTE[1] / 300)
    small_her.image(her(), -730, -30, WIDTH, TALL)

    def wipe(at: float):
        return linear_gradient("100deg", ("black", at), ("transparent", at))

    def iris(at: float):
        return radial_gradient(("black", 0), ("black", at), ("transparent", at), ("transparent", 1), size="24px", spread_method="repeat")

    def there_and_back() -> float:
        return 0.5 - 0.5 * abs(1 - time() / 2 % 2) * 2 + 0.5

    def turn() -> float:
        return time() * 6 + 2

    def strip() -> Element:
        wide = MATTE[0] / 4
        return box(image(drops, width=MATTE[0], height=MATTE[0] / 6), box(position="absolute", top=0, width=wide, height=MATTE[0] / 6, left=computed(lambda: wide * (int(turn()) % 4)), border=(1.5, "solid", RED)),
                   width=MATTE[0], height=MATTE[0] / 6, background=INK, position="relative")

    figures = (
        ("A word", lambda: mask(picture, word(), size=MATTE), "mask(picture, word)", "Its letters are drawn by a pen, since a text is refused as a matte."),
        ("A soft edge", lambda: mask(picture, stack(word()).blurred(4), size=MATTE), "stack(word).blurred(4)", "The same word, blurred. An edge is as soft as its matte."),
        ("A wipe", computed(lambda: mask(picture, wipe(0.15 + 0.7 * there_and_back()))), "linear_gradient(…, t, t)", "Two stops at one place, moved by the clock."),
        ("Blinds, in rings", computed(lambda: mask(picture, iris(0.25 + 0.6 * there_and_back()))), 'spread_method="repeat"', "The same two stops, again and again from the middle."),
        ("A figure", lambda: mask(picture, small_her, size=MATTE), "mask(picture, her)", "Whatever covers. She is a window on the street."),
        ("Drawn frame by frame", computed(lambda: mask(picture, frame(drops, turn(), columns=4), size=MATTE)), "frame(strip, t * 6)", None),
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
