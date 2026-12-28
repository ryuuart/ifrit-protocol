"""The planes of the file with one row of them read at a time, and that row as it lies in the bytes."""

import numpy as np

from sigil import Graphics, Path, kit
from sigil.elements import Element, canvas
from sigil.io import image
from sigil.motion import keyframes
from sigil.signals import computed

from float_planes.drawing import ASH, HAIR, INK, RED, filled, stroked, words
from float_planes.light import lit
from float_planes.planes import EMPTY, LAYER, Planes, halved

READING, REST, AROUND = 6.0, 1300, 16.0        # the seconds the file takes to read, the row the line comes back to, and the seconds until it all begins again
SHOWN = ("Combined.R", "Combined.G", "Combined.B", "Combined.A", "Environment.R", "Environment.G", "Environment.B", "Depth.Z", "Normal.X", "Normal.Y", "Normal.Z")
TOLD = {
    "Combined.R": "Red, of all but the window. More than half of it is the candles'. Past white it is red here.", "Combined.G": "Green, which is most of what looks bright.",
    "Combined.B": "Blue. More than half of it is late morning sun, come through blue glass.", "Combined.A": "How much of the pixel is stone. One minus this is the matte of the glass.",
    "Environment.R": "What is seen past the stone: the window's ruby and gold.", "Environment.G": "Its leaf, its pearl and its gold.", "Environment.B": "Its cobalt, which is most of it.",
    "Depth.Z": "Metres before the camera. An empty pane is ten thousand million off.", "Normal.X": "Faces right above the line, left below it.",
    "Normal.Y": "Faces away from the camera. What can be seen faces back.", "Normal.Z": "Faces up: all of the floor. Blender's rooms stand on X and Y.",
}
MARGIN = 34                             # beside each plane, for its scale


def _levels(name: str, plane: np.ndarray) -> np.ndarray:
    """A plane as a picture: light a little opened up, a depth as a share of the room, a direction with its nothing at a middle grey."""
    if name.endswith(".A"):
        return plane
    if name.startswith("Combined"):
        return lit(plane * 6)
    if name.startswith("Environment"):
        return lit(plane / 100)
    return np.clip(plane / 16.2, 0, 1) if name.startswith("Depth") else plane / 2 + 0.5


def section(planes: Planes, time) -> list[Element]:
    values, starts = planes.read, planes.starts
    height, width = values[LAYER + "Depth.Z"].shape
    going = keyframes([(0, 0), (READING, height - 1), (READING + 2, REST, "cubic-in-out")])
    row = computed(lambda: int(going(time() % AROUND)))
    arrived = computed(lambda: height if time() % AROUND >= READING else row() + 1)
    figures = [kit.figure(kit.well(canvas(_plane(name, values[LAYER + name], arrived, row)), height=236, padding=0, place="stretch"), label=name, caption=TOLD[name]) for name in SHOWN]
    said = computed(lambda: f"Row {row():,} starts at byte {starts[row()]:,}, with its number and its length. Its planes lie end to end, by the alphabet.")
    return [kit.comparison(*figures, _ends(values), columns=6), kit.figure(canvas(_strip(values, starts, row), height=62), caption=said)]


def _ends(values: dict[str, np.ndarray]) -> Element:
    """The least and the most in every pass."""
    def told(number: float) -> str:
        if number >= EMPTY:
            return "1e10"
        return f"{number:.0f}" if number >= 10 else f"{number:.6f}".rstrip("0") if 0 < number < 0.001 else f"{number:.2g}".replace("-", "\N{MINUS SIGN}")

    rows = []
    for name, held in {"Combined.RGB": SHOWN[:3], "Combined.A": SHOWN[3:4], "Environment.RGB": SHOWN[4:7], "Depth.Z": SHOWN[7:8], "Normal.XYZ": SHOWN[8:]}.items():
        rows.append((name, told(min(float(values[LAYER + each].min()) for each in held)), told(max(float(values[LAYER + each].max()) for each in held))))
    return kit.figure(kit.table(rows, heads=("plane", "least", "most")), label="The ends of each",
                      caption="A picture ends at 0 and 1. Only the cover does.")


def _plane(name: str, plane: np.ndarray, arrived, row):
    """A plane as far as it has been read, and under it the numbers of the row the line is at."""
    # The plane is drawn at a small part of its size, so it is averaged for that: light as light, and what is no light as it is shown. The row under it has all its numbers.
    light = name[0] in "CE" and name[-1] != "A"
    shown = image(_levels(name, halved(halved(plane))) if light else halved(halved(_levels(name, plane))))
    height, width = plane.shape

    def draw(pen: Graphics) -> None:
        wide = pen.width - MARGIN
        high = wide * height / width
        scale = wide / width
        pen.image(shown, 0, 0, wide, arrived() * scale, source_rect=(0, 0, width / 4, arrived() / 4))
        top, foot = high + 12, pen.height - 10
        run = plane[row()]
        x = np.linspace(0, wide, width)
        if light:                               # by tens, from a ten-thousandth of white to a hundred times it
            marks, place = {1e-4: "", 1e-2: "0.01", 1: "white", 100: "100"}, lambda value: foot - (np.log10(np.maximum(value, 1e-4)) + 4) / 6.3 * (foot - top)
        elif name == "Depth.Z":
            marks, place = {0: "0", 10: "10 m"}, lambda value: foot - np.minimum(value, 19) / 19 * (foot - top)
        elif name == "Combined.A":
            marks, place = {0: "0", 1: "1"}, lambda value: foot - value / 1.15 * (foot - top)
        else:
            marks, place = {-1: "\N{MINUS SIGN}1", 0: "0", 1: "1"}, lambda value: (top + foot) / 2 - value * (foot - top) / 2.15
        base = 1e-4 if light else 0
        for value, said in marks.items():
            stroked(pen, ASH if value == (1 if light else 0) else HAIR)
            pen.line(0, float(place(value)), wide, float(place(value)))
        edge = np.concatenate([[(0, float(place(base)))], np.column_stack([x, place(run)]), [(wide, float(place(base)))]])
        filled(pen, INK)
        pen.polygon(edge)
        if light:
            with pen.layer(clip=Path.rect(0, 0, wide, float(place(1)))):
                filled(pen, RED)
                pen.polygon(edge)
        for value, said in marks.items():
            words(pen, said, wide + 6, float(place(value)) + 3.5, size=10)
        filled(pen, RED)
        pen.rect(0, row() * scale - 1, wide, 2)
        words(pen, f"{row():,}", wide + 6, max(9.0, row() * scale + 3.5), RED, size=10)

    return draw


def _strip(values: dict[str, np.ndarray], starts, row):
    """One row as it lies in the file: a red mark for its number and length, then a run for each plane, as wide as the bytes it takes."""
    names = sorted(values)
    pictures = {name: image(_levels(name.removeprefix(LAYER), plane)) for name, plane in values.items()}

    def draw(pen: Graphics) -> None:
        whole = 8 + sum(values[name][0].nbytes for name in names)
        byte, at = pen.width / whole, 8
        filled(pen, RED)
        pen.rect(0, 0, max(2.0, 8 * byte), 30)
        for name in names:
            wide = values[name][0].nbytes
            pen.image(pictures[name], at * byte, 0, wide * byte, 30, source_rect=(0, row(), values[name].shape[1], 1), image_rendering="pixelated")
            filled(pen, RED)
            pen.rect(at * byte, 30, 1, 28)
            words(pen, name.removeprefix(LAYER), at * byte + 6, 43, INK, weight=600)
            words(pen, f"byte {starts[row()] + at:,}", at * byte + 6, 57, size=10)
            at += wide

    return draw
