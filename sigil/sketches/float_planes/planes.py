"""The one file the whole sheet is drawn from: what lies in it, as Blender lays out a frame, and its planes once it is read back."""

from dataclasses import dataclass

import numpy as np

from float_planes import exr
from float_planes.taken import Taken, taken

LAYER = "ViewLayer."
EMPTY = 1e10                            # how far off nothing is


@dataclass(frozen=True)
class Planes:
    """What was read. What is not of the file itself is at one pixel to a unit, 1360 by 960, and is worked out from it."""

    file: bytes                         # as it was written, one row after another
    starts: np.ndarray                  # the byte that each row begins at
    read: dict[str, np.ndarray]         # every plane under its name, 2720 by 1920
    church: np.ndarray                  # light, how many times white: of the stone, the candles and the air
    window: np.ndarray                  # and of the glass
    light: np.ndarray                   # the two together
    glass: np.ndarray                   # the share of each pixel that is window
    depth: np.ndarray                   # metres before the camera. A pane has none, and is given that of the wall it is in
    facing: np.ndarray                  # which way the stone faces: right, up and toward the camera


def filed(made: Taken) -> dict[str, np.ndarray]:
    """The church as a renderer hands it on with its window left open: how much of a pixel is stone, light in halves, and what is measured in floats.

    What is seen past the stone, the glass, is a pass of its own. Light that hangs in the air before it stays with the
    church, where there is no cover under it. Blender's rooms stand on X and Y, and their Z is up.
    """
    x, y, z = np.moveaxis(np.where(made.pane[..., None], 0, made.facing), 2, 0)
    named = {f"Combined.{name}": plane for name, plane in zip("RGBA", (*np.moveaxis(made.church, 2, 0), 1 - made.glass))}
    named |= {f"Environment.{name}": plane for name, plane in zip("RGB", np.moveaxis(made.window, 2, 0))}
    halves = {LAYER + name: plane.astype(np.float16) for name, plane in named.items()}
    return halves | {LAYER + name: plane.astype(np.float32) for name, plane in
                     {"Depth.Z": np.where(made.pane, EMPTY, made.depth), "Normal.X": x, "Normal.Y": -z, "Normal.Z": y}.items()}


def halved(values: np.ndarray) -> np.ndarray:
    """Every four pixels as one: their average, which is right of light and of a share."""
    rows, columns = values.shape[:2]
    return values.reshape(rows // 2, 2, columns // 2, 2, *values.shape[2:]).mean((1, 3), dtype=np.float32)


def together(read: dict[str, np.ndarray], passed: str, names: str = "RGB") -> np.ndarray:
    """The channels of one pass as one array."""
    return np.dstack([read[f"{LAYER}{passed}.{name}"] for name in names])


def planes() -> Planes:
    file = exr.write(filed(taken()))
    read, starts = exr.read(file)
    church, window = (halved(together(read, passed)) for passed in ("Combined", "Environment"))
    # A depth and a direction are not averaged. One pixel of each four is taken as it is.
    deep = read[LAYER + "Depth.Z"]
    depth = np.where(deep < EMPTY, deep, deep[deep < EMPTY].max())[::2, ::2]
    x, y, z = (read[f"{LAYER}Normal.{name}"][::2, ::2] for name in "XYZ")
    return Planes(file, starts, read, church, window, church + window, 1 - halved(read[LAYER + "Combined.A"]), depth, np.dstack([x, z, -y]))
