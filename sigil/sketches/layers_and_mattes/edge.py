"""The edge of a matte, sixteen times as large: what two strips come to where each covers half of a pixel."""

from functools import cache

from sigil import Graphics, Image, filters, kit
from sigil.compositor import Node, layer, solid, stack
from sigil.elements import Element, box, canvas, image, text
from sigil.fills import region
from sigil.masks import mask
from sigil.signals import computed, signal

from .look import INK, RED, pixel, still
from .plates import FROM, shot_on_green
from .shot import by_day, cut, of_her

SIZE = 168, 126
CORNER = 780, 98                                # where in the frame this piece of her is
CELLS, TIMES = 10, 16                           # so many pixels each way, and how many times as large
AT = 34, 84                                     # the first of them, in the piece: on the bridge of her nose
WINDOW = 39, 15                                 # and more of them, for the one that is pulled at
ROW = 5                                         # the row of them that is measured


@cache
def noon() -> Image:
    return cut(by_day(), *CORNER, *SIZE)


@cache
def cover() -> Image:
    return of_her(*CORNER, *SIZE)


@cache
def on_green() -> Image:
    drawing = Graphics(*SIZE)
    drawing.image(shot_on_green(), FROM[0] - CORNER[0], FROM[1] - CORNER[1])
    return still(drawing, *SIZE)


@cache
def past_her_edge() -> Image:
    """Her strip with its own colours carried on past her edge, so that what is seen there is the mattes' doing and not the strip's."""
    return still(stack(filters.morphology(cover(), "dilate", radius=4), cover()), *SIZE)


def by(hair: float) -> Node | Image:
    """Her matte, as many units larger or smaller."""
    return cover() if abs(hair) < 0.05 else filters.morphology(cover(), "dilate" if hair > 0 else "erode", radius=abs(hair))


def printed(strip, matte, holdout, blend_mode: str, ground=None) -> Node:
    """A ground with her held out of it, and her strip through her matte, over a frame that is black until something is laid on it."""
    held = mask(ground or noon(), holdout, invert=True, size=SIZE)
    return stack(solid("black"), held, layer(mask(strip, matte, size=SIZE), blend_mode=blend_mode))


def cases(hair: float) -> list[tuple]:
    """Each case: its name, its strip, its two mattes, how the second strip is laid, whether it is right, and what is seen."""
    clean, green = past_her_edge(), on_green()
    soft = stack(cover()).blurred(1.6)
    return [
        ("Right", clean, by(0), by(0), "plus-lighter", "One matte, kept and removed, and the two added. Each half is printed once."),
        ("Laid over", clean, by(0), by(0), "normal", "The mattes fit as before. What is laid over covers the half beneath it once more."),
        ("Holdout too large", clean, by(0), by(hair), "plus-lighter", "A line that neither strip reached. It is black, for nothing was printed."),
        ("Holdout too small", clean, by(0), by(-hair), "plus-lighter", "A line that both reached. It is brighter than either."),
        ("Matte too large", green, by(hair), by(hair), "plus-lighter", "The shares fit, so the line under it is flat. The fault is in what the strip carries: the wall that she was shot before."),
        ("Matte too small", green, by(-hair), by(-hair), "plus-lighter", "The wall is gone, and with it the outline of her nose and lips. The shares fit here too."),
        ("Softened", clean, soft, soft, "plus-lighter", "Added, a soft matte fits as a sharp one does. The street comes a little way into her."),
    ]


def shares(matte, holdout, blend_mode: str) -> list[tuple[float, float, float]]:
    """Along the row that is measured, how much of each pixel is ground, how much is her, and the two together: read from pictures of each in white."""
    ground = still(printed(solid("#000000"), matte, holdout, blend_mode, solid("white")), *SIZE)
    her = still(printed(solid("white"), matte, holdout, blend_mode, solid("#000000")), *SIZE)
    row = [(pixel(ground, AT[0] + x, AT[1] + ROW)[0] / 255, pixel(her, AT[0] + x, AT[1] + ROW)[0] / 255) for x in range(CELLS)]
    return [(one, other, one + other) for one, other in row]


def enlarged(picture: Image, width: float = CELLS * TIMES) -> Element:
    """The few pixels round one place, each a square, with a hairline between them."""
    def lines(graphics: Graphics) -> None:
        step = graphics.width / CELLS
        graphics.no_fill()
        graphics.stroke((0.5, 0.5, 0.5, 0.45))
        graphics.stroke_width(0.5)
        for place in range(1, CELLS):
            graphics.line(place * step, 0, place * step, graphics.height)
            graphics.line(0, place * step, graphics.width, place * step)
        graphics.no_stroke()
        graphics.fill(RED)
        graphics.triangle(0, ROW * step + step * 0.2, 0, ROW * step + step * 0.8, step * 0.4, (ROW + 0.5) * step)

    return box(image(region(picture, *AT, CELLS, CELLS), width=width, height=width, image_rendering="pixelated"),
               canvas(lines, position="absolute", inset=0), width=width, height=width, position="relative", flex_shrink=0)


def life_size(picture: Image, width: float) -> Element:
    share = width / SIZE[0]
    return box(image(picture, width=width, height=SIZE[1] * share),
               box(position="absolute", left=AT[0] * share - 1, top=AT[1] * share - 1, width=CELLS * share + 2, height=CELLS * share + 2, border=(1, "solid", RED)),
               position="relative", width=width, height=SIZE[1] * share)


def profile(measured, width: float, named: bool) -> Element:
    """The shares along the row: the ground in grey, her in ink, and the two together in red. One is a line across. The first of them says so."""
    def draw(graphics: Graphics) -> None:
        step, one = graphics.width / CELLS, graphics.height - 52
        foot = graphics.height - 4
        graphics.no_fill()
        for level in (foot, foot - one):
            graphics.stroke(kit.PALETTE.rule)
            graphics.stroke_width(1)
            graphics.line(0, level, graphics.width, level)
        for color, weight, which in ((kit.PALETTE.sky, 1.5, 0), (INK, 1.5, 1), (RED, 2, 2)):
            graphics.stroke(color)
            graphics.stroke_width(weight)
            places = [(end * step, foot - one * share[which]) for at, share in enumerate(measured) for end in (at, at + 1)]
            graphics.polygon(places, closed=False)
        graphics.no_stroke()
        for level, amount in ((foot, "0"), (foot - one, "1")):
            graphics.fill(kit.PALETTE.ash)
            graphics.text(amount, graphics.width - 7, level - 4, font_family=kit.SANS, font_size=9.5)
        for word, color, x, y in (("the ground", kit.PALETTE.ash, 2, foot - one + 14), ("she", INK, 96, foot - 16), ("the two together", RED, 2, foot - one - 6)) if named else ():
            graphics.fill(color)
            graphics.text(word, x, y, font_family=kit.SANS, font_size=10.5)
    return canvas(draw, width=width, height=100)


def seven(hair: float) -> Element:
    width = CELLS * TIMES
    figures = []
    for index, (name, strip, matte, holdout, blend_mode, said) in enumerate(cases(hair)):
        picture = still(printed(strip, matte, holdout, blend_mode), *SIZE)
        figures.append(kit.figure(box(life_size(picture, width), enlarged(picture), profile(shares(matte, holdout, blend_mode), width, index == 0), gap=8),
                                  index=str(index + 1), label=name, caption=said))
    return kit.comparison(*figures, grid_auto_columns=f"{width}px", justify_content="space-between", gap=None)


def dip() -> float:
    """How much of what is beneath everything shows where two mattes fit, each covers half, and the second is laid over: read from a picture."""
    half = solid("#ffffff80")
    laid = still(stack(solid("black"), mask(solid("white"), half, invert=True, size=(8, 8)), mask(solid("white"), half, size=(8, 8))), 8, 8)
    return 1 - pixel(laid, 4, 4)[0] / 255


def halves() -> Element:
    """The sum in squares: a pixel, what each strip puts there, and what is left."""
    def draw(added: bool):
        def squares(graphics: Graphics) -> None:
            side = graphics.height
            graphics.no_stroke()
            graphics.fill("#000000")
            graphics.rect(0, 0, side, side)
            graphics.fill("#8fb4cc")
            graphics.rect(0, 0, side / 2, side)
            graphics.fill("#e0a878")
            if added:
                graphics.rect(side / 2, 0, side / 2, side)
            else:
                graphics.rect(0, side / 2, side, side / 2)
        return canvas(squares, width=88, height=88, flex_shrink=0)

    def line(picture, code: str, said: str):
        return box(picture, box(text(code, font_family=kit.MONO, font_size=12.5), text(said, classes="caption"), gap=6, flex_shrink=1), flex_direction="row", gap=14, align_items="center")
    return box(line(draw(True), "1/2 + 1/2 = 1", "Added: the ground has its half and she has hers."),
               line(draw(False), "1/2 + 1/2 × 1/2 = 3/4", "Laid over: she covers half of all there is, and half of the ground with it. A quarter is still black."), gap=12)


def by_hand() -> Element:
    """One edge to pull at: how much larger than her matte the holdout is, from three units smaller to three larger."""
    reach, wide = 3.0, 380.0
    hair = signal(0.5)

    def made(value: float) -> Image:
        return still(printed(past_her_edge(), by(0), by(value), "plus-lighter"), *SIZE)

    picture = signal(made(0.5))
    track = box(box(height=1, background=INK, position="absolute", left=0, right=0, top=12),
                box(width=1, height=9, background=INK, position="absolute", left=wide / 2, top=8),
                box(width=13, height=25, background=RED, position="absolute", top=0, margin_left=-6.5, left=computed(lambda: wide * (0.5 + hair() / reach / 2))),
                width=wide, height=25, position="relative")

    def pull(event) -> None:
        if event.type == "pointer_down":
            # Kept, so that a hand that slips off the line still pulls.
            event.set_pointer_capture()
        if event.pressed:
            value = round(20 * max(-1.0, min(1.0, 2 * track.to_local(event.x, event.y)[0] / wide - 1)) * reach) / 20
            if value != hair.peek():
                hair.set(value)
                picture.set(made(value))

    track.on_pointer_down = track.on_pointer_move = pull

    def said() -> str:
        value = hair()
        return "The holdout fits." if abs(value) < 0.05 else f"The holdout is {abs(value):.2f} units {'larger' if value > 0 else 'smaller'} than she is."

    return box(box(image(computed(lambda: region(picture(), 24, 72, *WINDOW)), width=WINDOW[0] * 13, height=WINDOW[1] * 13, image_rendering="pixelated"), width=WINDOW[0] * 13, height=WINDOW[1] * 13),
               box(track, text(computed(said), classes="caption"), flex_direction="row", gap=20, align_items="center"), gap=12)
