"""What the whole sheet is drawn from: the picture's numbers at one pixel to a unit, and its halves at two for the picture at the head."""

from dataclasses import dataclass

import numpy as np

from float_planes.taken import taken


@dataclass(frozen=True)
class Planes:
    """One array for each thing that is known of the picture, 1360 pixels by 960."""

    light: np.ndarray                   # how many times white, in three colours
    layers: dict[str, np.ndarray]       # the same light, in the four parts it is the sum of
    depth: np.ndarray                   # metres before the camera
    facing: np.ndarray                  # which way the stone faces: right, up and toward the camera
    glass: np.ndarray                   # the share of each pixel that is window
    fine: tuple[np.ndarray, np.ndarray]         # the light of the church and the light of its window, in halves, at twice the pixels each way


def halved(values: np.ndarray) -> np.ndarray:
    """Every four pixels as one: their average, which is right of light and of a share."""
    rows, columns = values.shape[:2]
    return values.reshape(rows // 2, 2, columns // 2, 2, *values.shape[2:]).mean((1, 3), dtype=np.float32)


def planes() -> Planes:
    whole = taken()
    layers = {name: halved(layer) for name, layer in whole.layers.items()}
    church = (whole.layers["Sky"] + whole.layers["Sun"] + whole.layers["Candles"]).astype(np.float16)
    # A depth and a direction are not averaged. One pixel of each four is taken as it is.
    return Planes(sum(layers.values()), layers, whole.depth[::2, ::2].astype(np.float32), whole.facing[::2, ::2].astype(np.float32),
                  halved(whole.glass), (church, whole.layers["Window"].astype(np.float16)))
