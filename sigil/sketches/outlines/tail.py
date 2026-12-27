"""A tail points at somebody. Where he stands is no part of how large the balloon is, so it has to be told."""

from math import cos, dist, pi, sin, tau

import numpy as np

from outlines.drawn import ASH, CARD, INK, RED, drawing, filled, lined, placed, wrong
from outlines.things import At, Balloon
from sigil import Path, kit, paths, use_bounds, use_time
from sigil.elements import Element, box, text
from sigil.plot import label, path, plot
from sigil.signals import computed, signal


def face(x: float, y: float, color=INK, toward: float | None = None) -> list:
    """Somebody, with his mouth open toward a direction, or a place alone."""
    if toward is None:
        return [path(Path.circle(x, y, 1), fill=color)]
    mouth = Path.polygon([(0.3 * cos(toward), 0.3 * sin(toward)), (3 * cos(toward - 0.42), 3 * sin(toward - 0.42)), (3 * cos(toward + 0.42), 3 * sin(toward + 0.42))])
    return [path(placed(paths.subtract(Path.circle(0, 0, 2), mouth), x, y), fill=color)]


def round_one() -> Element:
    """One balloon, and somebody who goes round it."""
    width, height = 46, 24
    places = [(-13, -12), (23, -15), (60, -12), (63, 12), (59, 36), (23, 39), (-13, 36), (-16, 12)]
    layers = []
    for at, (x, y) in enumerate(places):
        column, line = at % 4, at // 4
        dx, dy = column * 100, line * 62
        balloon = Balloon(to=(x, y), root=7)
        inward = np.arctan2(12 - y, 23 - x)
        layers += [*filled(placed(balloon(width, height), dx, dy), CARD), *lined(placed(balloon(width, height), dx, dy), INK, 1.75),
                   *lined(placed(Path.line(*balloon.rooted(width, height)[0], *balloon.rooted(width, height)[1]), dx, dy), RED, 3.5),
                   *face(dx + x - 2.6 * cos(inward), dy + y - 2.6 * sin(inward), toward=inward)]
    return kit.figure(drawing(*layers, of=(-26, -26, 400, 138), height=236), label="Eight places of a mouth", code="Balloon(to=mouth, root=7)",
                      caption="The box is 46 × 24 mm in all of them. The root, in red, is on the side that he is beyond. It is as near him as the corners let it be, and always 7 mm.")


def followed(loop: float) -> Element:
    """A balloon that points at the pointer, or while that is elsewhere at a place that goes round it by itself."""
    time, hand = use_time(), signal(None)

    def mouth() -> tuple[float, float]:
        """Where he is, in millimetres from the middle of the balloon."""
        if hand() is None:
            turn = tau * (time() / loop + 0.62)
            return 38 * cos(turn), 18 * sin(turn)
        unit = min(at().width / 92, at().height / 44) or 1
        return (hand()[0] - at().x - at().width / 2) / unit, (hand()[1] - at().y - at().height / 2) / unit

    def drawn() -> list:
        x, y = mouth()
        outline = placed(Balloon(to=(x + 17, y + 8.5), root=6, corner=6)(34, 17), -17, -8.5)
        far = dist((x, y), (min(max(x, -17), 17), min(max(y, -8.5), 8.5)))
        words = f"{far:.0f} mm away" if far > 0 else "in here"
        return [*filled(outline, CARD), *lined(outline, INK, 1.75), *face(x, y, RED), label(words, 0, 0, font_size=17, font_weight=700, color=INK)]
    well = drawing(computed(drawn), of=(-46, -22, 92, 44), height=236, on_pointer_move=lambda event: hand.set((event.x, event.y)), on_pointer_leave=lambda: hand.set(None))
    at = use_bounds(well)
    return kit.figure(well, label="It follows you", caption="The box stays, and only the tip is told. Put the pointer in here. A tip that is inside the balloon needs no tail.")


def hard() -> Element:
    """A tail that belongs to the drawing, a balloon too small for its root, and one that two people say."""
    drawn = Balloon(to=(8, 34), root=7)(46, 22)     # with its tail, and so a third higher than its body
    _, _, wide, high = drawn.bounds()

    unit, left, top = 4.2, 36, 20

    def spoken(shape, edge: str, *over) -> Element:
        """An element with words in it that wears a shape. The dashed line is its box, which is where the words are set."""
        size = {"width": 58 * unit, "height": 25 * unit, "position": "absolute", "left": left, "top": top}
        return kit.well(box(text("It is the box\nthat is asked for,\nand not the body", font_size=17, font_weight=700, line_height=1.45, white_space="pre-line", text_align="center", color=INK),
                            **size, align_items="center", justify_content="center", border_shape=shape, background=CARD, stroke=INK, stroke_width=1.75),
                        box(**size, outline=f"1px dashed {edge}"), plot(*over, origin=(left, top), unit=unit, position="absolute", inset=0), height=208, position="relative")

    small = []
    for x, width in ((0, 24), (34, 14), (56, 7), (71, 4)):
        balloon = Balloon(to=(-3, 27), root=6, corner=5)
        outline = placed(balloon(width, 12), x, 0)
        (start, _), (end, _) = balloon.rooted(width, 12)
        small += [*filled(outline, CARD), *lined(outline, INK, 1.75), *lined(Path.line(x + start, 12, x + end, 12), RED if abs(start - end) < 6 else INK, 3.5),
                  label(f"{abs(start - end):.3g}", x + width / 2, -3.4, font_size=13, font_weight=700, color=RED if abs(start - end) < 6 else INK), *face(x - 3.6, 29.6, toward=-1.1)]

    both = paths.union(Balloon(to=(7, 34), root=6)(58, 20), Balloon(to=(52, 36), root=6)(58, 20))
    two = [*filled(both, CARD), *lined(both, INK, 1.75), label("We say it together", 29, 10, font_size=17, font_weight=700, color=INK), *face(5.6, 36.6, toward=-1), *face(53.4, 38.6, toward=pi + 1)]
    seen = {"height": 208}
    return kit.comparison(
        kit.figure(spoken(drawn, RED), label=wrong("A path has its tail in its box"), code="box(words, border_shape=path)",
                   caption=f"The body is {22 / high:.0%} of the path's height, so it ends above the last line. The words are set in all of the box. There is no word for which part of a path the box is."),
        kit.figure(spoken(At(Balloon(to=(8, 38), root=7), unit), ASH, *face(6.4, 40.4, toward=-1)), label="The box is the body", code="box(words, border_shape=Balloon(to=mouth))", caption="The tail goes out of the box, as a shadow does, and takes no room."),
        kit.figure(drawing(*small, of=(-7, -7, 86, 41), **seen), label="Narrower than its root", code="Balloon(to=mouth, root=6)", caption="6 mm as long as there are 6. Then it is as wide as the balloon, and the figure is red."),
        kit.figure(drawing(*two, of=(-5, -5, 68, 49), **seen), label="Two mouths", code="paths.union(Balloon(to=one), Balloon(to=other))", caption="Two balloons of one box, one area. Neither knows of the other."))
