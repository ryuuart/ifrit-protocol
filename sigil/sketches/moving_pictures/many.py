"""Many moments at once: side by side on a contact sheet, over one another on a plate, and side by side within one picture, by a slit."""

from math import sin, tau

import numpy as np

from sigil import Graphics, Path, kit
from sigil.elements import Element, box, image, row, text
from sigil.io import image as picture, save as save_image
from sigil.video import Video

from . import darter, films
from .films import FINE, FRAMES, HIGH, WIDE
from .look import GOLD, INK, RED, pen, settled, still, taken, words

SECONDS = FINE / 60                             # of the fine film to a beat
MARKED = 10                                     # the frame of the contact sheet that somebody has ringed


# The plate at the head of the sheet.

EXPOSURES, APART = 12, 5                        # how many moments are on it, and how many frames there are from one to the next: five has no place in a beat of 24 twice
FIRST = 2                                       # the frame of the film that the first is
PLATE = 1280, 590
ACROSS = 556                                    # how wide a frame of the film is laid


def flown(share: float) -> tuple[float, float]:
    """The middle of the frame, at a share of the way over the plate: a way on which no head lies under a wing of another moment."""
    return 52 + 1056 * share, 446 - 300 * share - 30 * sin(tau * share)


def _beside_the_dial(left: float, top: float, wide: float, high: float) -> Path:
    """All of a frame but its lower left corner, where the dial is."""
    return Path.polygon([(left, top), (left + wide, top), (left + wide, top + high), (left + 0.12 * wide, top + high), (left + 0.12 * wide, top + 0.8 * high), (left, top + 0.8 * high)])


def plate(time):
    """Twelve moments of one film, each at its place on the way, added as light falls on a plate that is not wound on."""
    whole = films.beat()[0]
    moments = [taken(whole, (FIRST + place * APART) / FRAMES) for place in range(EXPOSURES)]
    high = ACROSS * HIGH / WIDE
    fine = np.linspace(0, 1, (EXPOSURES - 1) * APART * 10 + 1)

    def tip(share: float) -> tuple[float, float]:
        x, y = flown(share)
        beat = (FIRST + share * (EXPOSURES - 1) * APART) / FRAMES
        at = darter.seen(darter.tips(beat)[:1], ACROSS, high)[0]
        return x - ACROSS / 2 + at[0], y - high / 2 + at[1]

    path = [tip(share) for share in fine]

    def draw(graphics: Graphics):
        # The plate is changed every twelve seconds, and stands full for most of them.
        since = time() % 12
        fallen = min(int(since * 8) + 1, EXPOSURES)
        for place in range(fallen):
            share = place / (EXPOSURES - 1)
            x, y = flown(share)
            left, top = x - ACROSS / 2, y - high / 2
            strength = 1.0 if place == EXPOSURES - 1 else 0.40 + 0.38 * share
            with graphics.layer(blend_mode="plus-lighter", opacity=strength, clip=_beside_the_dial(left, top, ACROSS, high)):
                graphics.image(moments[place], left, top, ACROSS, high)
        line = path[:max(2, round((fallen - 1) / (EXPOSURES - 1) * (len(path) - 1)) + 1)]
        with graphics.layer(blend_mode="plus-lighter"):
            graphics.no_fill()
            for wide, color in ((9, "#ffb0400e"), (4, "#ffb04026"), (1.1, "#ffe0a0d8")):
                graphics.stroke(color)
                graphics.stroke_width(wide)
                graphics.polygon(line, closed=False)
            graphics.no_stroke()
            for place in range(fallen):
                x, y = path[min(place * APART * 10, len(path) - 1)]
                graphics.fill("#ffc56a50")
                graphics.circle(x, y, 5)
                graphics.fill("#fff2d0")
                graphics.circle(x, y, 2)
        words(graphics, 12, "#f4f2ed", 600)
        graphics.text("Twelve moments on one plate", 20, 30)
        words(graphics, 11.5, "#b3aea2")
        graphics.text("one film, asked for twelve of its frames:", 20, 47)
        words(graphics, 11.5, "#b3aea2")
        graphics.text("The gold line is where the tip of one wing was between them:", PLATE[0] - 330, PLATE[1] - 34)
        graphics.text("no frame of the film shows it.", PLATE[0] - 330, PLATE[1] - 18)
        graphics.text_style(kit.MONO, 11)
        graphics.text("graphics.image(film.frame(t), …)", 20, 64)

    return pen(draw, *PLATE, background="#050506")


def contact() -> Element:
    moments = [taken(films.beat()[1], number / FRAMES) for number in range(FRAMES)]
    wide, high, gap, edge = 98, 55, 5, 15

    def draw(graphics: Graphics):
        for strip in range(3):
            top = strip * (high + 2 * edge + 7)
            graphics.no_stroke()
            graphics.fill("#0c0c0b")
            graphics.rect(0, top, graphics.width, high + 2 * edge)
            for place in range(8):
                number, left = strip * 8 + place, 10 + place * (wide + gap)
                graphics.image(moments[number], left, top + edge, wide, high)
                words(graphics, 8, GOLD, 600)
                graphics.text(f"{number}", left + 2, top + 11)
                graphics.text(f"{number}A", left + wide / 2, top + 11)
                graphics.text("▸", left + wide / 2 + 14, top + 11)
                if strip == 0 and place in (1, 5):
                    graphics.text("SAFETY FILM", left + 26, top + high + 2 * edge - 4)
        strip, place = divmod(MARKED, 8)
        x, y = 10 + place * (wide + gap) + wide / 2, strip * (high + 2 * edge + 7) + edge + high / 2
        graphics.no_fill()
        graphics.stroke("#e4002bdd")
        graphics.stroke_width(3)
        graphics.stroke_linecap("round")
        ring = [(x + (wide * 0.56 + 2.5 * sin(3 * turn) + 0.8 * turn) * np.cos(turn), y + (high * 0.60 + 2 * sin(2 * turn + 1) + 0.6 * turn) * np.sin(turn)) for turn in np.linspace(-1.9, tau - 1.3, 90)]
        graphics.polygon(ring, closed=False)

    width = 20 + 8 * wide + 7 * gap
    return pen(draw, width, 3 * (high + 2 * edge) + 14 + 2)


def eights() -> Element:
    """Every frame of the film of the gilded marks, one over another."""
    film = Video(films.tips())

    def draw(graphics: Graphics):
        wide = graphics.height * 16 / 9 * 1.02
        for number in range(2 * FRAMES):
            with graphics.layer(blend_mode="plus-lighter"):
                graphics.image(film.frame(number / FRAMES), -wide * 0.06, -3, wide, wide * 9 / 16)

    return settled(pen(draw, 412, 265, background="#000000"), 412, 265)


def grounds() -> Element:
    """Eight moments laid two ways on two grounds."""
    film = Video(films.beat()[1], loop=True)

    def one(blend, ground, label, caption):
        def draw(graphics: Graphics):
            wide = 268
            high = wide * 9 / 16
            for place in range(8):
                left, top = -62 + place * 21, 12 - place * 2.5
                with graphics.layer(blend_mode=blend, clip=_beside_the_dial(left, top, wide, high)):
                    graphics.image(film.frame((2 + 5 * place) / FRAMES), left, top, wide, high)
        return kit.figure(pen(draw, 305, 156, background=ground), label=label, code=f'blend_mode="{blend}"', caption=caption)

    return kit.comparison(
        one("plus-lighter", "#050506", "Added, on black", "Black adds nothing, so every moment is there. It takes a dark ground and a thing that is mostly clear or dark."),
        one("normal", "#050506", "Laid over, on black", "The newest hides the one before it. The wings are clear enough to let it through, and the bodies are not."),
        one("normal", kit.PALETTE.cell, "Laid over, on paper", "The clear skin of a wing, lit, is about as pale as the paper. What is left is a row of bodies."),
        one("plus-lighter", kit.PALETTE.cell, "Added, on paper", "Paper is nearly all the light that there can be. It has room for a little more, and then it is white."))


# Slits.

def slit_drawing(across: bool, travels: bool, flies: bool = False):
    """Which part of the frame is taken, and which way it goes."""
    def draw(graphics: Graphics):
        w, h = graphics.width, graphics.height
        graphics.no_fill()
        graphics.stroke(INK)
        graphics.stroke_width(1)
        graphics.rect(0.5, 0.5, w - 1, h - 1)
        graphics.no_stroke()
        graphics.fill(RED)
        if across:
            graphics.rect(1, h * 0.3, w - 2, 2.5)
        else:
            graphics.rect(w * 0.55, 1, 2.5, h - 2)
        graphics.fill(INK)
        if travels:
            graphics.rect(w / 2 - 0.5, h * 0.44, 1, h * 0.28)
            graphics.polygon([(w / 2 - 4, h * 0.70), (w / 2 + 4, h * 0.70), (w / 2, h * 0.86)])
        if flies:
            graphics.rect(w * 0.12, h / 2 - 0.5, w * 0.24, 1)
            graphics.polygon([(w * 0.34, h / 2 - 4), (w * 0.34, h / 2 + 4), (w * 0.46, h / 2)])
    return pen(draw, 58, 33)


def slits() -> Element:
    fine, coarse = Video(films.fine(), loop=True), Video(films.beat()[0], loop=True)
    at = 0.505                                  # how far across the frame the slit stands: over the middle of the wings

    # Which wave is which, each named near where it is farthest from the body: the beat, and the line of 720.
    waves = (("far fore wing", 1.0, 40, 32, "left"), ("far hind wing", 0.5, 84, 0, "center"), ("near fore wing", 0.36, 640, 0, "center"), ("near hind wing", 1.0, 676, 0, "center"))

    def standing(film, moment, slices, names=()):
        def draw(graphics: Graphics):
            high = graphics.height
            wide, pitch = high * 16 / 9 * 1.0, graphics.width / slices
            for place in range(slices):
                with graphics.layer(clip=Path.rect(place * pitch, 0, pitch + 0.4, high)):
                    graphics.image(film.frame(moment(2 * (place + 0.5) / slices)), place * pitch - at * wide, 0, wide, high)
            words(graphics, 10.5, "#f4f2ed")
            for name, beat, line, aside, align in names:
                graphics.text_align(align)
                graphics.text(name, beat / 2 * graphics.width + aside, line / HIGH * high)
        return draw

    def rolling(graphics: Graphics):
        rows = 120
        pitch = graphics.height / rows
        for place in range(rows):
            with graphics.layer(clip=Path.rect(0, place * pitch, graphics.width, pitch + 0.4)):
                graphics.image(fine.frame((0.1 + place / rows) * SECONDS), 0, 0, graphics.width, graphics.height)

    def finish(speed):
        def draw(graphics: Graphics):
            slices = round(graphics.width / 2)
            pitch, wide, high = graphics.width / slices, 305, 172
            for place in range(slices):
                # The nose comes first. What is over the slit now is a place on the insect, and the film has gone on by its own speed.
                share = (place + 0.5) / slices
                source = share * wide * 0.80 + wide * 0.08
                with graphics.layer(clip=Path.rect(place * pitch, 0, pitch + 0.4, high)):
                    graphics.image(fine.frame((1.15 - share) * SECONDS), place * pitch - source, 0, wide, high)
        return draw

    def taken_by(name, slit, width, height):
        """What a slit has taken, which is read from hundreds of frames, and kept as a picture once it is there."""
        path = films.kept(f"slit_{name}.png", "darter.py", films.shot, films.dial, films.beat, films.fine, slits)
        if not path.exists():
            save_image(still(pen(slit, width, height, background="#000000"), width, height, fine=3), path)
        return image(picture(path), width=width, height=height, flex_shrink=0)

    def said(drawing, name, caption, width):
        return row(drawing, box(text(name, classes="label"), text(caption, classes="caption"), gap=3, flex_grow=1, flex_basis=0), gap=10, width=width, align_items="flex-start")

    first = row(
        box(taken_by("stands", standing(fine, lambda beat: beat * SECONDS, 315, waves), 630, 214),
            said(slit_drawing(False, False), "A slit that stands, for two beats", "Time goes from left to right. The body is a stripe, and a wing a wave. The near fore wing crosses the stripe twice in a beat. The near hind one is met below it, the far hind one above, and the far fore one only at the top of its stroke. 315 slices, of a film with 240 frames to a beat.", 630), gap=8),
        box(taken_by("in_stairs", standing(coarse, lambda beat: beat, 315), 630, 214),
            said(slit_drawing(False, False), "The same, from the film at 24 to a beat", "There is not a moment for every slice, so it goes in stairs, thirteen slices wide. A slit needs as many frames as the picture is to have columns.", 630), gap=8), gap=20)
    # All three have one height, and are as wide as the film went while the insect passed.
    second = row(
        box(taken_by("goes_down", rolling, 305, 172), said(slit_drawing(True, True), "A slit that goes down", "One beat from top to bottom, as a telephone reads its sensor. A wing is bent like a blade of a propeller.", 305), gap=8),
        box(taken_by("at_half", finish(0.5), 135, 172), text("The film at half", classes="label"), text("Short, and as high as it is.", classes="caption"), width=135, gap=8),
        box(taken_by("as_fast", finish(1), 270, 172), text("The film as fast as the insect", classes="label"), text("Its length is true. Its wings are of many moments.", classes="caption"), width=270, gap=8),
        box(taken_by("at_twice", finish(2), 520, 172),
            said(slit_drawing(False, False, True), "At twice", "A photo finish: the slit stands on the line, the insect flies past, and each column is when that part of it got there. Whoever goes slower than the film is long.", 520), gap=8), gap=16)
    return box(first, second, gap=16)
