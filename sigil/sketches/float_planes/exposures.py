"""What bytes would hold of the light at nine exposures, and how far apart the ends of it lie."""

from math import log2

import numpy as np

from sigil import Graphics, Path, kit
from sigil.elements import Element, canvas

from float_planes.drawing import ASH, HAIR, INK, PAPER, RED, filled, line, picture, signed, stroked, words
from float_planes.light import linear, lit
from float_planes.planes import Planes

STOPS = (8, 6, 4, 2, 0, -2, -4, -6, -8)
COLUMN = 632                            # the column of the picture that the chart goes down
LEAST, MOST = 8, 250                    # the levels between which a byte is trusted


def _taken(light: np.ndarray, stop: float) -> np.ndarray:
    """The bytes that hold the light at an exposure."""
    return np.round(lit(light * 2.0**stop) * 255).astype(np.uint8)


def _said(take: np.ndarray) -> np.ndarray:
    brightest = take.max(axis=2)
    return (brightest >= LEAST) & (brightest <= MOST)


def _joined(takes: dict[float, np.ndarray]) -> np.ndarray:
    """One picture of light out of all the bytes, each believed the more the nearer it is to the middle of its range."""
    total = weight = 0
    for stop, take in takes.items():
        trust = np.maximum(1 - np.abs(take.max(axis=2) / 127.5 - 1), 1e-6)[..., None] * (take.max(axis=2, keepdims=True) < 252) + 1e-9
        total, weight = total + linear(take / 255) / 2.0**stop * trust, weight + trust
    return total / weight


def section(planes: Planes) -> list[Element]:
    light = planes.light
    takes = {stop: _taken(light, stop) for stop in STOPS}
    paper = np.array([int(PAPER[at:at + 2], 16) for at in (1, 3, 5)]) / 255
    strip = []
    for stop, take in takes.items():
        said, levels = _said(take), take / 255
        faded = np.where(said[..., None], levels, 0.16 * levels + 0.84 * paper)
        strip.append(kit.figure(picture(faded[::2, ::2], 101), label=f"{signed(stop)}", caption=f"holds {said.mean():.0%}"))

    brightest = light.max(axis=2)
    low, high = np.percentile(brightest, (0.1, 99.9))
    again = _joined(takes)
    off = np.abs(again - light).max(axis=2) / np.maximum(brightest, 1e-6)
    readings = [("brightest pane", f"{brightest.max():,.0f} × white"), ("half the picture is under", f"{np.median(brightest):.3f} × white"), ("darkest stone", f"{brightest.min():.5f} × white"),
                (f"one exposure in bytes, level {LEAST} to {MOST}", f"{log2(float(linear(np.array(MOST / 255)) / linear(np.array(LEAST / 255)))):.1f} stops"),
                ("the nine joined again, off by", f"{np.median(off):.1%}")]
    return [
        kit.comparison(*strip, columns=9, gap=8),
        kit.columns(
            kit.figure(kit.well(canvas(lambda pen: _chart(pen, brightest[:, COLUMN], takes)), height=350, padding=16, place="stretch"),
                       label="Down the middle of the picture, and what each exposure can hold of it", code=f"light[:, {COLUMN}].max(axis=1)",
                       caption=f"Each line across is ten times the one under it. Red is past white. A bar runs from level {LEAST} of an exposure to level {MOST}: under that its steps are too large to trust, and over it lies what is burnt out."),
            kit.section("How far apart its ends lie", kit.numeral(f"{log2(high / low):.1f}", caption="stops, each twice the light of the one before, from the darkest thousandth of the picture to the brightest"), kit.table(readings), minor=True),
            spans=(8, 4))]


def _chart(pen: Graphics, column: np.ndarray, takes) -> None:
    """The light down one column from the vault to the floor on a scale of tens, and beside it the span of every exposure."""
    foot, top, right = -4.3, 2.4, pen.width - 250

    def y(light) -> np.ndarray:
        return pen.height - 18 - (np.log10(np.maximum(light, 1e-9)) - foot) / (top - foot) * (pen.height - 24)

    for power in range(-4, 3):
        stroked(pen, ASH if power == 0 else HAIR, 1)
        pen.line(52, float(y(10.0**power)), pen.width, float(y(10.0**power)))
        words(pen, "white" if power == 0 else f"{10.0**power:g}", 44, float(y(10.0**power)) + 4, align="right")
    x = 56 + np.arange(len(column)) / len(column) * (right - 72)
    for color, clip in ((INK, (0, float(y(1.0)), right, pen.height)), (RED, (0, 0, right, float(y(1.0))))):
        with pen.layer(clip=Path.rect(clip[0], clip[1], clip[2], clip[3] - clip[1])):
            stroked(pen, color, 1.5)
            pen.stroke_linejoin("round")
            line(pen, np.column_stack([x, y(column)]))
    for name, share in (("vault", 0.045), ("rose", 0.32), ("wall", 0.545), ("lancet", 0.65), ("sun on the floor", 0.90)):
        words(pen, name, 56 + share * (right - 72), pen.height - 2, align="center")
    for place, stop in enumerate(takes):
        at = right + 10 + place * 26
        low, high = (float(y(float(linear(np.array(level / 255))) / 2.0**stop)) for level in (LEAST, MOST))
        filled(pen, INK)
        pen.rect(at, high, 14, low - high)
        words(pen, signed(stop), at + 7, high - 5, size=10, align="center")
