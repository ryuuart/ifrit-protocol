"""Pictures that a sketch takes of its own scenes, to be read, added and shown."""

import gc
from collections.abc import Callable

import numpy as np

from sigil import Image, Session, sketch, use_time
from sigil.color import rgba
from sigil.signals import computed

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
EXPOSURE = 1.0
LUMINANCE = np.array([0.2126, 0.7152, 0.0722])   # how bright to the eye is the red, the green and the blue of white light


def linear(color) -> np.ndarray:
    """A colour as light, from 0 to 1."""
    return decoded(np.array(rgba(color)[:3]))


def luminance(color) -> float:
    """How bright the light of a colour is to the eye, where that of white is 1."""
    return float(linear(color) @ LUMINANCE)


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
    """Light as a picture, by the curve that a scene's ``tonemap="neutral"`` has: a colour stays as it is until it nears white."""
    least = light.min(-1, keepdims=True)
    light = light - np.where(least < 0.08, least - 6.25 * least ** 2, 0.04)
    most = light.max(-1, keepdims=True)
    held = np.where(most < 0.76, most, 1 - 0.24 ** 2 / np.maximum(most - 0.52, 0.24))
    light = held + (light * held / np.maximum(most, 1e-9) - held) / (0.15 * (most - held) + 1)
    shown = np.clip(255 * encoded(light), 0, 255).astype(np.uint8)
    height, width, _ = shown.shape
    return Image.from_rgba8(width, height, np.dstack([shown, np.full((height, width), 255, np.uint8)]).tobytes())
