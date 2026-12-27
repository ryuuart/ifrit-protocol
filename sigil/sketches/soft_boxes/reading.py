"""Pictures that are only measured. Each scene is taken at four exposures, so that a lamp in a mirror and a shaded wall are both read
as amounts of light, in times the white of the sheet."""

from collections.abc import Callable

import numpy as np

from sigil import Session, sketch, use_time
from sigil.elements import column, row
from sigil.signals import computed

STOPS = 1.0, 1 / 6, 1 / 36, 1 / 216
TO_THE_EYE = np.array([0.2126, 0.7152, 0.0722])


def read(scenes: list[Callable], unit: float, side: int = 144, across: int = 8) -> list[np.ndarray]:
    """How bright every place of each scene is. A scene is a function of the words it is to be taken with."""
    lines = [scenes[at:at + across] for at in range(0, len(scenes), across)]

    @sketch(size=(side * across, side * len(lines)))
    def sheet():
        time = use_time()
        taken = {"exposure": computed(lambda: unit * STOPS[round(time())]), "tonemap": "none", "width": side, "height": side,
                 "samples": 4}
        return column(row(make(**taken) for make in line) for line in lines)

    session, amounts = Session(sheet), None
    for at, stop in enumerate(STOPS):
        shown = np.frombuffer(session.frame(at).draw("device", pixel_ratio=1).image().rgba8(), np.uint8)
        shown = shown.reshape(side * len(lines), side * across, 4)[..., :3]
        light = np.where(shown <= 10, shown / 255 / 12.92, ((shown / 255 + 0.055) / 1.055) ** 2.4) @ TO_THE_EYE / stop
        amounts = light if amounts is None else np.where(burnt, light, amounts)
        burnt = shown.max(-1) > 250
    return [amounts[at // across * side:, at % across * side:][:side, :side] for at in range(len(scenes))]


def mark(picture: np.ndarray, whole: float) -> tuple[float, float]:
    """What of a body of so many pixels is at least half as bright as its brightest place, and how many times longer than wide that
    part is. One of less than ten pixels is a speck with no shape, and counts as round."""
    places = np.argwhere(picture >= picture.max() / 2)
    short, long = np.linalg.eigvalsh(np.cov(places.T, bias=True) + np.eye(2) / 12)
    return len(places) / whole, (long / short) ** 0.5 if len(places) > 9 else 1.0


def edge(picture: np.ndarray, wide: float) -> tuple[float, np.ndarray]:
    """How wide the edge of a shadow is that lies upright across a picture so many units wide, from a tenth of the light to nine
    tenths, and the light along that way, whole at 1. A pixel is the least there is of it, so a narrow one asks for a narrow picture."""
    middle = len(picture) // 2
    along = picture[middle - 8:middle + 8].mean(0)
    along = (along - along.min()) / np.ptp(along)
    if along[0] > along[-1]:
        along = along[::-1]
    first, last = (np.interp(share, np.maximum.accumulate(along), np.arange(len(along))) for share in (0.1, 0.9))
    return (last - first) * wide / len(along), along
