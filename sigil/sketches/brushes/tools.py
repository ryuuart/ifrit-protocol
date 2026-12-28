"""Eighteen tools and their inks: the ten in stock, called as they are, and eight that are one of them with a few words changed."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

import numpy as np

from sigil import Graphics, Path, brush, kit
from sigil.brush import Brush, Drive

from brushes.forms import Line

SOOT, SANGUINE, CHALK = "#17181c", "#a5452a", "#fbf8ee"
PETROL, GREEN, VERMILION, OCHRE, VIOLET, BROWN = "#1f526b", "#2f6b46", "#cf4329", "#a8701c", "#6a3f78", "#54402c"

LEAD = replace(brush.pencil, bristles=7, scatter=0.45, size_by=(), dab_by=Drive("random", (0.4, 1, 1.9)))
DIAMOND = Path.polygon([(0.5, 0), (0, 0.5), (-0.5, 0), (0, -0.5)])

#: A stick of charcoal that is drawn with its point where it is held upright and with its side where it is laid down.
STICK = replace(brush.charcoal, size=11, hardness=1, bristles=11, size_by=(Drive("pressure", (0.6, 1)), Drive("tilt", (1, 2.6))),
                dab_by=(Drive("random", (0.3, 0.8, 2)), Drive("tilt", (1, 0.5))))


@dataclass
class Tool:
    """A brush by its name, what it is used in, how a paper meets it, and what it cannot do."""
    name: str
    call: Callable[[], Brush]
    ink: str
    how: str                                    # "dry", "wet" or "ink": what a paper makes of it
    way: str                                    # how it tells a tone: "press", "lines", "steps" or "mist"
    cannot: str
    size: float | None = None                   # the size it is drawn at here, where that is not its own

    def __post_init__(self):
        self.brush = self.call() if self.size is None else replace(self.call(), size=self.size)
        # A stock brush that multiplies does so over what is on the sheet, which is where it meets anything.
        self.multiply = self.brush.blend_mode == "multiply"

    def code(self) -> str:
        return kit.source(self.call)


TOOLS = [
    Tool("Pencil", lambda: brush.pencil, "#26272c", "dry", "press", "Never black: it shines first."),
    Tool("Ink", lambda: brush.ink, SOOT, "ink", "lines", "No grey. The line swells instead.", 3.4),
    Tool("Nib", lambda: brush.nib, SOOT, "ink", "lines", "Pressing does nothing. Its way does.", 4.6),
    Tool("Marker", lambda: brush.marker, "#8d9a93", "ink", "steps", "One grey, and twice that over itself.", 15),
    Tool("Charcoal", lambda: brush.charcoal, SOOT, "dry", "press", "No clean edge, but it can be lifted.", 11),
    Tool("Pastel", lambda: brush.pastel, GREEN, "dry", "press", "No line: it is all side.", 13),
    Tool("Crayon", lambda: brush.crayon, VERMILION, "dry", "press", "Nothing wet lies over it.", 9),
    Tool("Dry brush", lambda: brush.dry_brush, PETROL, "dry", "press", "It runs out by the way it has gone.", 17),
    Tool("Watercolour", lambda: brush.watercolor, PETROL, "wet", "steps", "Never lighter than it was.", 24),
    Tool("Spray", lambda: brush.spray, VIOLET, "ink", "mist", "It cannot keep to an edge.", 22),
    Tool("2B", lambda: replace(LEAD, size=6, density=0.9, flow=0.5), "#26272c", "dry", "press", "No fine line for long."),
    Tool("2H", lambda: replace(LEAD, size=3, density=0.6, flow=0.4), "#3a3d45", "dry", "press", "No dark, however it is pressed."),
    Tool("Coloured pencil", lambda: replace(LEAD, size=5, dab=0.4, flow=0.3), OCHRE, "dry", "press", "It cannot be lifted again."),
    Tool("Technical pen", lambda: replace(brush.ink, size=1.1, size_by=()), SOOT, "ink", "lines", "One width. Only closeness is left."),
    Tool("Broad marker", lambda: replace(brush.marker, size=26, opacity=0.5), "#b0793a", "ink", "steps", "No corner smaller than itself."),
    Tool("Diamond", lambda: Brush(size=5, tip=DIAMOND, spacing="4.6px"), BROWN, "ink", "lines", "No line: a row of stamps."),
    Tool("White charcoal", lambda: brush.charcoal, CHALK, "dry", "press", "Nothing at all on white paper.", 11),
    Tool("Black and white", lambda: brush.charcoal, SOOT, "dry", "press", "The two make mud where they touch.", 11),
]
STOCK = TOOLS[:10]


def named(name: str) -> Tool:
    return next(tool for tool in TOOLS if tool.name == name)


# How a light becomes a hand. Each answers a pressure for every place of a line.


def darker(light: np.ndarray, white: float = 0.56, bend: float = 1.25, most: float = 0.92) -> np.ndarray:
    """Harder the darker it is, and not at all where it is lighter than ``white``."""
    return most * np.clip((white - light) / (white - 0.05), 0, 1) ** bend


def lighter(light: np.ndarray, grey: float = 0.60, most: float = 0.9) -> np.ndarray:
    """Harder the lighter it is, from the grey of the paper up."""
    return most * np.clip((light - grey) / (0.93 - grey), 0, 1) ** 1.3


def drawn(pen: Graphics, lines: Iterable[Line], tool: Brush, press: Callable[[np.ndarray], np.ndarray], *, least: float = 0.03,
          seed: int = 0, **hand) -> None:
    """Every line by one tool, pressed as its light has it, and lifted where that comes to less than ``least``.

    A stock brush marks the paper at a pressure of nothing, so a line is cut where the hand leaves it.
    """
    for number, line in enumerate(lines):
        for part in line.where(press(line.light) > least):
            brush.paint(pen, part.path(), tool, color="white", pressure=press(part.light), at=part.along, seed=seed + number, **hand)
