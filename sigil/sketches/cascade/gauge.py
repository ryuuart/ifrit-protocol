"""A tide gauge drawn twice: once from the start in every frame, and once by a pen whose paper is kept."""

from sigil import Frame, Graphics, kit, use_frame, use_time
from sigil.color import rgba
from sigil.compositor import previous, solid, stack
from sigil.elements import box, canvas, image, rule
from sigil.signals import signal

from .tide import HIGHEST, height

INK, RED, GREY, FIELD = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.cell
WIDE, HIGH = 440, 118

SHEET = [
    rule(".gauge", position="relative", width="100%", height=HIGH, overflow="hidden", background=FIELD, color=INK),
    rule(".gauge.lit", color=RED),
]


def gauges(is_night, round_in: float):
    """Both of them, a day of the tide in ``round_in`` seconds. Their paper is told one class, by day and by night."""
    time, ink = use_time(), signal(rgba(INK))
    turns: list[tuple[float, bool]] = []        # when it was turned, and whether that was to night

    def pen_at(second: float) -> tuple[float, float]:
        within = second % round_in / round_in
        return WIDE * within, HIGH - 18 - (HIGH - 36) * height(24 * within) / HIGHEST

    def afresh(pen: Graphics):
        began = time() - time() % round_in
        count = max(2, int(400 * (time() - began) / round_in))
        pen.no_fill()
        pen.stroke(ink())
        pen.stroke_width(3)
        pen.stroke_linecap("round")
        pen.polygon([pen_at(began + (time() - began) * at / count) for at in range(count + 1)], closed=False)

    def the_turns(pen: Graphics):
        """A line at every turn whose ink is still on the paper: of this time round, and of the last where the pen has not come yet."""
        now, began = time(), time() - time() % round_in
        for second, to_night in turns:
            x = pen_at(second)[0]
            if second < began - round_in or second < began and x < pen_at(now)[0] + 28:
                continue
            pen.no_fill()
            pen.stroke(GREY)
            pen.stroke_width(1)
            pen.stroke_dasharray((3, 3))
            pen.line(x, 0, x, HIGH)
            pen.no_stroke()
            pen.fill(GREY)
            pen.text_style(kit.SANS, 10.5)
            pen.text("night" if to_night else "day", x + 5, 13)

    def turned():
        return canvas(the_turns, position="absolute", left=0, top=0, width=WIDE, height=HIGH)

    upper = box(canvas(afresh, position="absolute", left=0, top=0, width=WIDE, height=HIGH), classes=["gauge", {"lit": is_night}])
    stretch, last = Graphics(WIDE, HIGH), []

    @use_frame
    def add(frame: Frame):
        """Draws the stretch from where the pen was to where it is, and wipes the paper ahead of it for the next time round."""
        here, was = pen_at(frame.time), ink()
        ink.set(upper.computed_style.color)
        if was != ink():
            turns[:] = [*turns[-6:], (frame.time, is_night())]
        stretch.clear()
        stretch.no_stroke()
        stretch.fill(FIELD)
        stretch.rect(here[0] + 2, 0, 26, HIGH)
        if last and last[0][0] <= here[0]:
            stretch.stroke(ink())
            stretch.stroke_width(3)
            stretch.stroke_linecap("round")
            stretch.line(*last[0], *here)
        last[:] = [here]

    kept = box(image(stack(solid(FIELD), previous(), stretch), width=WIDE, height=HIGH), turned(), classes="gauge")
    return (kit.figure(kit.well(upper, place="stretch"), label="Drawn afresh", code="canvas(draw)", caption="One class recolors all of the line, the old with the new."),
            kit.figure(kit.well(kept, place="stretch"), label="Kept", code="stack(solid(FIELD), previous(), pen)", caption="Only the pen changes color. What it has drawn stays."))


def scopes(pen: Graphics) -> None:
    """A pen that is told nothing, one that is told an ink inside a state, and the first again."""
    pen.no_stroke()
    pen.text_style(font_size=12.5)
    for at, (ink, words) in enumerate(((None, "told nothing: the color it stands in"), (INK, "told an ink, in a state of its own"),
                                       (None, "told nothing again"))):
        with pen.state():
            if ink is not None:
                pen.fill(ink)
            y = pen.height * (at + 0.5) / 3
            pen.circle(26, y, 10)
            pen.text(words, 48, y + 4.5)
