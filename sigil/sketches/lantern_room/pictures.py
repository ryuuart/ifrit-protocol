"""Pictures that a sketch takes of its own scenes, to be read, added and shown."""

import gc
from collections.abc import Callable

import numpy as np

from sigil import Image, Session, sketch, use_time
from sigil.signals import computed

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
EXPOSURE = 1.0


def linear(color: str) -> np.ndarray:
    """A colour as light, from 0 to 1."""
    return decoded(np.array([int(color[at:at + 2], 16) for at in (1, 3, 5)]) / 255)


def decoded(shown: np.ndarray) -> np.ndarray:
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def coded(light: np.ndarray) -> tuple:
    return tuple(float(part) for part in encoded(light))


def encoded(light: np.ndarray) -> np.ndarray:
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


def taken(width: int, height: int, scenes: list[Callable], steps: int = 1, **said) -> list[np.ndarray]:
    """Pictures of scenes as light: rows of pixels of red, green and blue, where 1 is white and more is brighter than white.

    Each is taken twice, as a photographer brackets, and what is burnt out in the first is read from the second. The first may be
    many frames laid over one another, for a scene that is told which of its ``steps`` it is at.
    """
    given = {"tonemap": "none", "bloom": 0, "ambient_intensity": 0, "samples": 4} | said

    def one(made):
        @sketch(size=(width, height))
        def picture():
            time = use_time()                   # a second is a frame, and the one before the first is the dark one
            at = {"step": computed(lambda: max(0, round(time()) - 1))} if steps > 1 else {}
            return made(exposure=computed(lambda: UNIT * EXPOSURE / (12 if time() < 0.5 else 1)), **at, **given)

        session = Session(picture)

        def frame(at):
            return decoded(np.frombuffer(session.frame(at).draw("device", pixel_ratio=1).image().rgba8(), np.uint8)
                           .reshape(height, width, 4)[..., :3] / 255)

        short, long = frame(0), sum(frame(at + 1) for at in range(steps)) / steps
        gc.collect()                            # a session is a ring of references, and keeps its renderer until those are collected
        return np.where(long.max(-1, keepdims=True) < 0.9, long, short * 12)

    return [one(made) for made in scenes]


def developed(light: np.ndarray) -> Image:
    """Light as a picture, by the curve of a film: each part of it short of white however bright it is."""
    shown = np.clip(255 * encoded(1 - np.exp(-1.7 * light)), 0, 255).astype(np.uint8)
    height, width, _ = shown.shape
    return Image.from_rgba8(width, height, np.dstack([shown, np.full((height, width), 255, np.uint8)]).tobytes())
