"""A second line round a thing, a stated distance outside the first: the bleed that is printed past a cut, and what else is drawn beside it."""

import numpy as np

from outlines.drawn import CARD, INK, RED, code, crossing, drawing, filled, lined, placed, small
from sigil import Path, arrange, paths, shapes
from sigil.elements import Element, column, text

WIDE, HIGH, RADIUS, OUT = 160, 90, 30, 12       # of a plate, of its corners, and how far outside it the second line is to be
NEAR = 0.35                                     # of a unit, within which it is said to be so far

WORDS = ("round", "squircle", "bevel", "scoop", "notch")
WAYS = {
    "Made larger": ("plate.transformed(scale)", "By one share across and another down."),
    "Asked again, 24 larger": ("inset(160 + 24, 90 + 24, corner_radius=30)", "Its corners are as large as they were."),
    "And its radius with it": ("inset(160 + 24, 90 + 24, corner_radius=42)", "Right for a circle, and for nothing else."),
    "Offset": ('paths.offset(plate, 12, linejoin="round")', "Every place of the first, moved straight out."),
}


def _beside(word: str) -> tuple[Path, dict[str, Path]]:
    plate = shapes.inset(WIDE, HIGH, corner_radius=RADIUS, corner_shape=word)
    wide, high = WIDE + 2 * OUT, HIGH + 2 * OUT

    def asked(radius: float) -> Path:
        return placed(shapes.inset(wide, high, corner_radius=radius, corner_shape=word), -OUT, -OUT)
    return plate, dict(zip(WAYS, (plate.transformed((wide / WIDE, 0, 0, high / HIGH, -OUT, -OUT)), asked(RADIUS), asked(RADIUS + OUT),
                                  paths.offset(plate, OUT, linejoin="round"))))


def _apart(outline: Path, plate: Path, count: int = 160) -> tuple[np.ndarray, np.ndarray]:
    """Places along a line, and how far each is from the plate."""
    places = np.array([outline.point_at_length(at)[:2] for at in np.linspace(0, outline.length(), count)])
    return places, np.array([np.hypot(*(np.array((near.x, near.y)) - place)) for place in places for near in (arrange.nearest(plate, *place),)])


def ways() -> Element:
    """Five corners by four ways of drawing a line beside them. The line is red wherever it is not as far away as was asked."""
    cells = {}
    for word in WORDS:
        plate, lines = _beside(word)
        for way, outline in lines.items():
            places, far = _apart(outline, plate)
            off = np.abs(far - OUT) > NEAR
            wrong = Path.lines([(*places[at], *places[at + 1]) for at in range(len(places) - 1) if off[at] and off[at + 1]])
            least, most = far.min(), far.max()
            good = not off.any()
            said = f"{OUT} everywhere" if good else f"{least:.1f} to {most:.1f}"
            cells[word, way] = column(drawing(*filled(outline, "#fbe9e6" if not good else "#f2efe4"), *filled(plate, CARD), *lined(plate, INK, 1.5), *lined(outline, INK, 1.25), *lined(wrong, RED, 3),
                                              of=(-OUT - 8, -OUT - 8, WIDE + 2 * OUT + 16, HIGH + 2 * OUT + 16), height=118),
                                      small(said, color=INK if good else RED, font_weight=700 if good else 400), gap=6)
    return crossing([text(word, classes="label") for word in WORDS],
                    [(column(text(way, classes="label"), code(call), small(remark), gap=5), *(cells[word, way] for word in WORDS)) for way, (call, remark) in WAYS.items()],
                    lead=210, gap=(16, 14))
