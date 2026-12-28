"""Sixteen tools and their inks: the ten in stock, called as they are, and six that are one of them with a few words changed."""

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
    how: str                                    # how a paper meets it, a word of paper.MEETS
    way: str                                    # how it tells a tone: "press", "hatch", "lines", "steps" or "mist"
    cannot: str
    size: float | None = None                   # the size it is drawn at here, where that is not its own
    strength: float = 1.0                       # how much of the paper it hides where it lies whole
    gaps: tuple[float, ...] = ()                # for one that hatches: how far its lines stand apart, a number for each way they are laid

    def __post_init__(self):
        self.brush = self.call() if self.size is None else replace(self.call(), size=self.size)
        # A stock brush that multiplies does so over what is on the sheet, which is where it meets anything.
        self.multiply = self.brush.blend_mode == "multiply"

    def code(self) -> str:
        return f'"{self.how}"  {kit.source(self.call)}'


TOOLS = [
    Tool("Pencil", lambda: brush.pencil, "#34353a", "lead", "hatch", "Dark comes slowly, line over line.", 2.6, 0.86, (4.4, 4.8)),
    Tool("Ink", lambda: brush.ink, SOOT, "ink", "lines", "No grey. The line swells instead.", 3.4),
    Tool("Nib", lambda: brush.nib, SOOT, "ink", "lines", "Pressing does nothing. Its way does.", 4.6),
    Tool("Marker", lambda: brush.marker, "#8d9a93", "ink", "steps", "One grey, and twice that over itself.", 15),
    Tool("Charcoal", lambda: brush.charcoal, SOOT, "dry", "press", "No clean edge, but it can be lifted.", 11),
    Tool("Pastel", lambda: brush.pastel, GREEN, "powder", "press", "No line: it is all side.", 17, 0.96),
    Tool("Crayon", lambda: brush.crayon, VERMILION, "wax", "press", "It never gets to the bottom of the paper.", 9),
    Tool("Dry brush", lambda: brush.dry_brush, PETROL, "bristle", "press", "Every stroke runs dry, a short one too.", 17),
    Tool("Watercolour", lambda: brush.watercolor, PETROL, "wet", "steps", "Never lighter than it was.", 24),
    Tool("Spray", lambda: brush.spray, VIOLET, "ink", "mist", "It cannot keep to an edge.", 22),
    Tool("2B", lambda: replace(LEAD, size=4.6, density=0.9, flow=0.5), "#26272c", "lead", "hatch", "No fine line for long.", None, 0.95, (5.6,)),
    Tool("2H", lambda: replace(LEAD, size=1.6, density=0.8, flow=0.6), "#74767b", "lead", "hatch", "It covers in the end, and is grey still.", None, 0.75, (2.9, 3.2, 3.6)),
    Tool("Coloured pencil", lambda: replace(LEAD, size=4, dab=0.4, flow=0.3), OCHRE, "lead", "hatch", "It cannot be lifted again.", None, 0.9, (5.5, 5)),
    Tool("Technical pen", lambda: replace(brush.ink, size=1.1, size_by=()), SOOT, "ink", "lines", "One width. Only closeness is left."),
    Tool("Broad marker", lambda: replace(brush.marker, size=26, opacity=0.5), "#b0793a", "ink", "steps", "No soft edge, and no going back.", None),
    Tool("Diamond", lambda: Brush(size=5, tip=DIAMOND, spacing="4.6px"), BROWN, "ink", "lines", "No line: a row of stamps."),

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
