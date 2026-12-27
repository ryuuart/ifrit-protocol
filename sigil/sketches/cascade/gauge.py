"""A tide gauge drawn twice: once from the start in every frame, and once by a pen whose paper is kept."""

from sigil import Frame, Graphics, kit, use_frame, use_time
from sigil.color import rgba
from sigil.compositor import previous, solid, stack
from sigil.elements import box, canvas, image, rule
from sigil.signals import signal

from .tide import height

INK, RED, GREY, FIELD = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.cell
WIDE, HIGH = 900, 118

SHEET = [
    rule(".gauge", position="relative", width=WIDE, height=HIGH, background=FIELD, color=INK),
    rule(".gauge.lit", color=RED),
]


def gauges(is_night, round_in: float):
    """Both of them, a day of the tide in ``round_in`` seconds. Their paper is told one class, by day and by night."""
    time, ink = use_time(), signal(rgba(INK))

    def pen_at(second: float) -> tuple[float, float]:
        within = second % round_in / round_in
        return WIDE * within, HIGH - 18 - (HIGH - 36) * height(24 * within) / 5.8

    def afresh(pen: Graphics):
        began = time() - time() % round_in
        count = max(2, int(400 * (time() - began) / round_in))
        pen.no_fill()
        pen.stroke(ink())
        pen.stroke_width(3)
        pen.stroke_linecap("round")
        pen.polygon([pen_at(began + (time() - began) * at / count) for at in range(count + 1)], closed=False)

    def the_turn(pen: Graphics):
        pen.stroke(GREY)
        pen.stroke_width(1)
        pen.stroke_dasharray((3, 3))
        pen.line(WIDE / 2, 0, WIDE / 2, HIGH)

    def turn():
        return canvas(the_turn, position="absolute", inset=0)

    upper = box(canvas(afresh, position="absolute", inset=0), turn(), classes=["gauge", {"lit": is_night}])
    stretch, last = Graphics(WIDE, HIGH), []

    @use_frame
    def add(frame: Frame):
        """Draws the stretch from where the pen was to where it is, and wipes the paper ahead of it for the next time round."""
        here = pen_at(frame.time)
        ink.set(upper.computed_style.color)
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

    kept = box(image(stack(solid(FIELD), previous(), stretch), width=WIDE, height=HIGH), turn(), classes="gauge")
    return (kit.figure(upper, label="Drawn afresh", code="canvas(draw)", caption="All of it is in the ink there is now."),
            kit.figure(kept, label="Kept", code="stack(solid(FIELD), previous(), pen)", caption="What was drawn by day stays as it was drawn."))


def scopes(pen: Graphics) -> None:
    """A pen that is told nothing, one that is told an ink inside a state, and the first again."""
    pen.no_stroke()
    pen.text_style(font_size=13)
    for at, (ink, words) in enumerate(((None, "In the color and type it stands in"), (INK, "In a state of its own"), (None, "And what was before it is back"))):
        with pen.state():
            if ink is not None:
                pen.fill(ink)
            y = pen.height * (at + 0.5) / 3
            pen.circle(34, y, 15)
            pen.text(words, 64, y + 4.5)
