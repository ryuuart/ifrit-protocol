"""The planes of the file with one row of them read at a time, and that row as it lies in the bytes."""

import numpy as np

from sigil import Graphics, Path, kit
from sigil.elements import Element, canvas
from sigil.io import image
from sigil.motion import keyframes
from sigil.signals import computed

from float_planes import exr
from float_planes.drawing import ASH, HAIR, INK, RED, filled, stroked, words
from float_planes.light import lit
from float_planes.planes import Planes

READING, REST, AROUND = 6.0, 414, 16.0         # the seconds the file takes to read, the row the line comes back to, and the seconds until it all begins again
LAYER = "ViewLayer."
SHOWN = ("Combined.R", "Combined.G", "Combined.B", "Combined.A", "Depth.Z", "Normal.X", "Normal.Y", "Normal.Z")
TOLD = {
    "Combined.R": "Red light, most of it from the candles. Past white it is red here.", "Combined.G": "Green light, which is most of what looks bright.", "Combined.B": "Blue light, which is what dusk sends through the glass.",
    "Combined.A": "How much of the pixel is stone. The panes are holes.", "Depth.Z": "Metres before the camera. Past an empty pane: 10,000,000,000.", "Normal.X": "Faces right above the line, left below it.",
    "Normal.Y": "Faces up: all of the floor, none of the walls.", "Normal.Z": "Faces the camera: most of what can be seen.",
}
FIELD = kit.PALETTE.cell
EMPTY = 1e10                            # how far off nothing is


def filed(planes: Planes, step: int = 2) -> dict[str, np.ndarray]:
    """What a renderer would hand on of the church with its window taken out: light already multiplied by how much stone there is, in halves, and the rest in floats."""
    church = sum(planes.layers[name] for name in ("Sky", "Sun", "Candles"))
    stone = 1 - planes.glass
    # Where there is no more than glass there is nothing, and nothing is lit.
    light, cover = (church * stone[..., None])[::step, ::step], stone[::step, ::step]
    deep = np.where(planes.glass > 0.5, EMPTY, planes.depth)[::step, ::step].astype(np.float32)
    facing = np.where(planes.glass[..., None] > 0.5, 0, planes.facing)[::step, ::step].astype(np.float32)
    made = {f"{LAYER}Combined.{name}": plane.astype(np.float16) for name, plane in zip("RGBA", (*np.moveaxis(light, 2, 0), cover))}
    return made | {f"{LAYER}Depth.Z": deep} | {f"{LAYER}Normal.{name}": facing[..., place] for place, name in enumerate("XYZ")}


def _levels(name: str, plane: np.ndarray) -> np.ndarray:
    """A plane as a picture: light a little opened up, a depth as a share of the room, a direction with its nothing at a middle grey."""
    if name.startswith("Combined"):
        return lit(plane * (1 if name.endswith("A") else 6))
    return np.clip(plane / 16.2, 0, 1) if name.startswith("Depth") else plane / 2 + 0.5


def section(planes: Planes, time) -> list[Element]:
    file = exr.write(filed(planes))
    values, starts = exr.read(file)
    height, width = values[LAYER + "Depth.Z"].shape
    going = keyframes([(0, 0), (READING, height - 1), (READING + 2, REST, "cubic-in-out")])
    row = computed(lambda: int(going(time() % AROUND)))
    arrived = computed(lambda: height if time() % AROUND >= READING else row() + 1)
    figures = [kit.figure(kit.well(canvas(_plane(name, values[LAYER + name], arrived, row)), height=356, padding=0, place="stretch"), label=name,
                          code=f'planes["{LAYER}{name}"]', caption=TOLD[name]) for name in SHOWN]
    said = computed(lambda: f"Row {row()} starts at byte {starts[row()]:,}, with its number and its length. Its planes lie end to end, by the alphabet.")
    return [kit.comparison(*figures, columns=4), kit.figure(canvas(_strip(values, starts, row), height=62), caption=said)]


def _plane(name: str, plane: np.ndarray, arrived, row):
    """A plane as far as it has been read, and under it the numbers of the row the line is at."""
    shown, light = image(_levels(name, plane)), name in SHOWN[:3]
    height, width = plane.shape

    def draw(pen: Graphics) -> None:
        wide = pen.width
        high = wide * height / width
        scale = wide / width
        pen.image(shown, 0, 0, wide, arrived() * scale, source_rect=(0, 0, width, arrived()))
        top, foot = high + 14, pen.height - 12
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
            if said:                            # light on what is dark there, and dark on what is light
                at, ends = float(place(value)) - 4, place(run[-width // 14:])
                dark = np.mean((np.minimum(ends, float(place(base))) < at - 4) & (np.maximum(ends, float(place(base))) > at - 4)) > 0.5
                words(pen, said, wide - 6, at, FIELD if dark else ASH, align="right", size=10)
        filled(pen, RED)
        pen.rect(0, row() * scale - 1, wide, 2)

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
