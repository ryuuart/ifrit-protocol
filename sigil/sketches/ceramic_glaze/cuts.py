"""Drawings of a coat cut through: the clay in grey and the glass on it in red, in the measure of what is over them."""

from collections.abc import Callable

import numpy as np

from sigil import Graphics, Path, kit

from .coat import Coat
from .forms import MILLIMETRE
from .nets import Crack, Joint

INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
CLAY, PAPER = "#a9a294", "#f4f2ed"


def half(coat: Coat, units: float, times: float = 4, puddle: float = 0) -> Callable[[Graphics], None]:
    """Half a pot cut from its lip to its foot, so many units high, with its glaze drawn so many times too deep. ``puddle`` is what has
    run on the shelf: how far past the foot it reaches."""
    def draw(pen: Graphics):
        size, grid = pen.height / units, coat.grid
        foot, left = pen.height - 14, 8
        line = np.stack([grid.line[:, 0] * size + left, foot - grid.line[:, 1] * size], 1)
        wide = round(0.13 / grid.step)
        smooth = np.stack([np.convolve(np.pad(line[:, part], wide, "reflect", reflect_type="odd"), np.ones(2 * wide + 1) / (2 * wide + 1), "valid")
                           for part in (0, 1)], 1)
        out = np.gradient(smooth, axis=0)
        out /= np.maximum(np.hypot(*out.T), 1e-9)[:, None]
        deep = coat.depth.mean(1) * MILLIMETRE * times * size
        face = line + np.stack([out[:, 1], -out[:, 0]], 1) * deep[:, None]
        # What lies on the floor inside is level, from the middle out to where it comes to the wall.
        level = line[0, 1] - deep[0]
        wall = int(np.argmax(line[:grid.lip, 1] < level))
        face[:wall] = np.stack([line[:wall, 0], np.full(wall, level)], 1)
        pen.no_stroke()
        pen.fill(RED)
        edge = float(line[grid.line[:, 1] < 0.02, 0].max())
        with pen.layer(clip=Path.rect(left, 0, pen.width - left, foot)):
            pen.polygon(np.concatenate([line, face[::-1]]))
        with pen.layer(clip=Path.rect(edge - 3, 0, pen.width - edge + 3, foot)):
            pen.ellipse(edge, foot, 2 * puddle * size, 4 * MILLIMETRE * times * size)
        pen.fill(CLAY)
        pen.polygon(line)
        pen.fill(INK)
        pen.rect(0, foot, pen.width, 1.5)
        pen.rect(left - 0.8, foot - (coat.form.high + 0.05) * size, 0.8, (coat.form.high + 0.05) * size)
    return draw


def close(coat: Coat, *, down: float = 0.5, across: float = 0.2, times: float = 1.5, along: bool = False, bubbles: float = 0,
          grains: np.ndarray | None = None) -> Callable[[Graphics], None]:
    """What lies under a line over a piece of glaze: ``across`` units of it, with the glaze so many times too deep.

    The line goes over what there is most of near a place so far ``down``. ``along`` cuts it down the wall and not across it.
    ``bubbles`` are those that did not come up, and ``grains`` where there is something at the surface, as a sheet of 0 and 1.
    """
    grid, (rows, columns) = coat.grid, coat.depth.shape
    seen = coat.depth if grains is None else grains
    if along:
        far = np.arange(rows) * grid.step
        inside = np.abs(far - far[round(down * (rows - 1))]) <= across / 2
        # Down the finger that came farthest, of those in the picture, and with it as it wanders.
        near = np.abs(np.linspace(-0.5, 0.5, columns)) * grid.round.max() < 0.4 * across
        at = int(((coat.depth[inside] > 0.4).sum(0) * near).argmax())
        depth, over = coat.depth[inside][:, max(at - 9, 0):at + 10].max(1), seen[inside, at]
    else:
        far = np.linspace(-0.5, 0.5, columns) * coat.form.width
        inside = np.abs(far) <= across / 2
        near = np.arange(round((down - 0.07) * rows), round((down + 0.07) * rows))
        row = near[seen[near][:, inside].std(1).argmax()]
        depth, over = coat.depth[row, inside], seen[row, inside]
    x = np.linspace(0, 1, len(depth))

    def draw(pen: Graphics):
        size, level = pen.width / across, pen.height * 0.74
        here, face = x * pen.width, level - depth * MILLIMETRE * size * times
        pen.no_stroke()
        pen.fill(CLAY)
        pen.rect(0, level, pen.width, pen.height - level)
        pen.fill(RED)
        pen.polygon([(0, level), *zip(here, np.maximum(face, 0)), (pen.width, level)])
        luck = np.random.default_rng(2)
        pen.fill(PAPER)
        top = int(depth.argmax())
        if bubbles and level - face[top] > 24:
            # What stands up is hollow.
            pen.circle(here[top], (level + face[top]) / 2 - 1, (level - face[top]) * 0.40)
        for place in luck.random(round(34 * bubbles)):
            at = int(place * (len(here) - 1))
            high = level - face[at]
            if 6 < high < 24:
                pen.circle(here[at], level - high * (0.2 + 0.5 * luck.random()), min(high * 0.3, 1 + 4 * luck.random() * bubbles))
        if grains is not None:
            pen.stroke(PAPER)
            pen.stroke_width(1)
            for at in np.linspace(0, len(here) - 1, round(pen.width / 3)).astype(int):
                if over[at] > 0.5 and level - face[at] > 2:
                    pen.line(here[at], face[at] + 1, here[at], face[at] + 1 + (level - face[at]) * 0.45)
    return draw


def tension(pen: Graphics):
    """A glaze that is bound to a clay and shrinks more than it: how long each would be by itself, and what the glaze is pulled out to."""
    pen.text_style(font_family=kit.SANS, font_size=11)
    wide, top = pen.width, 26

    def bar(y, high, left, right, color, said, ink=INK):
        pen.no_stroke()
        pen.fill(color)
        pen.rect(left, y, right - left, high)
        pen.fill(ink)
        pen.text(said, left, y - 5)
    bar(top, 9, 0, wide, RED, "Set, at 600 °C: both are as long")
    bar(top + 9, 22, 0, wide, CLAY, "")
    y = top + 68
    bar(y, 9, 22, wide - 22, RED, "Cold, by itself: the glaze")
    bar(y + 34, 22, 9, wide - 9, CLAY, "Cold, by itself: the clay")
    y += 94
    bar(y, 9, 9, wide - 9, RED, "Cold, and bound: the glaze is pulled")
    bar(y + 9, 22, 9, wide - 9, CLAY, "")
    pen.stroke(PAPER)
    pen.stroke_width(1.6)
    for part in (0.21, 0.43, 0.6, 0.84):
        pen.line(9 + (wide - 18) * part, y, 9 + (wide - 18) * part, y + 9)
    pen.stroke(INK)
    pen.stroke_width(1)
    for left in (True, False):
        end, start = (12, 40) if left else (wide - 12, wide - 40)
        pen.line(start, y + 44, end, y + 44)
        pen.line(end, y + 44, end + (6 if left else -6), y + 40)
        pen.line(end, y + 44, end + (6 if left else -6), y + 48)


def net_of(net: tuple[Crack, ...], met: list[Joint], middle: tuple[float, float], wide: float, form_size: tuple[float, float]):
    """A net drawn as lines, the first cracks heavy, with a square at each joint that comes within twenty degrees of being one."""
    def draw(pen: Graphics):
        size = pen.width / wide
        pen.clear("#dfe5dd")
        pen.no_fill()

        def at(places):
            return (np.asarray(places) - middle) * np.array(form_size) * size + (pen.width / 2, pen.height / 2)
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            for crack in net:
                pen.stroke(INK if crack.early else "#96764f")
                pen.stroke_width(2 if crack.early else 1.1)
                pen.polygon(at(crack.path), closed=False)
            pen.stroke(RED)
            pen.stroke_width(1.4)
            for joint in met:
                x, y = at(joint.place)
                if abs(joint.square) < 20:
                    pen.rect(x - 4, y - 4, 8, 8)
                else:
                    pen.circle(x, y, 2)
    return draw


def scale(millimetres: float, across: float, color: str = PAPER) -> Callable[[Graphics], None]:
    """A bar so many millimetres long, for a picture that is ``across`` units wide."""
    def draw(pen: Graphics):
        long = millimetres * MILLIMETRE / across * pen.width
        pen.no_stroke()
        pen.fill(color)
        pen.rect(10, pen.height - 12, long, 2)
        pen.text_style(font_family=kit.SANS, font_size=10.5, font_weight=500)
        pen.text(f"{millimetres:g} mm", 10, pen.height - 17)
    return draw


def hours(at: tuple[float, ...], longest: float, margin: float) -> Callable[[Graphics], None]:
    """A line from each of some hours on a chart down to the middle of its place in a row of as many. ``margin`` is what the chart
    leaves at its right for its numbers."""
    def draw(pen: Graphics):
        pen.stroke(INK)
        pen.stroke_width(0.8)
        pen.no_fill()
        for place, hour in enumerate(at):
            x, to = hour / longest * (pen.width - margin), (place + 0.5) / len(at) * pen.width
            pen.polygon([(x, 0), (x, 5), (to, pen.height - 5), (to, pen.height)], closed=False)
    return draw
