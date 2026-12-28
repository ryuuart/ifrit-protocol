"""The same sums on the light and on the picture made of it."""

import numpy as np

from sigil import kit
from sigil.elements import Element

from float_planes.drawing import pair
from float_planes.light import blurred, linear, lit
from float_planes.planes import Planes

BELOW = -4.5                            # the stops these are shown at
ROSE = slice(140, 460), slice(420, 850)
PIER = slice(758, 850), slice(924, 1054)        # candles before stone


def _small(values: np.ndarray, times: int) -> np.ndarray:
    rows, columns = (length // times * times for length in values.shape[:2])
    return values[:rows, :columns].reshape(rows // times, times, columns // times, times, *values.shape[2:]).mean((1, 3))


def section(planes: Planes) -> list[Element]:
    light = planes.light[ROSE]
    shown = lit(light * 2.0**BELOW)
    late = blurred(lit(light), 5.0)     # a picture already made at white, and burnt out where the glass is
    near = planes.depth[PIER].astype(np.float32)
    soft = blurred(near[..., None], 2.5)[..., 0]
    # An average is in the air where nothing round about is at that depth.
    around = np.stack([np.abs(np.roll(near, (dy, dx), (0, 1)) - soft) for dy in range(-4, 5) for dx in range(-4, 5)]).min(axis=0)
    air = around > 0.25

    def grey(metres: np.ndarray) -> np.ndarray:
        return np.repeat(np.clip(1 - (metres - near.min()) / (np.percentile(near, 99) - near.min()), 0, 1)[..., None], 3, axis=2)

    ring = grey(soft)
    ring[air] = (0.90, 0.0, 0.16)
    names = "after", "in light"
    return [kit.comparison(
        pair("Made smaller", "light.mean((1, 3))", np.clip(_small(shown, 9), 0, 1), lit(_small(light, 9) * 2.0**BELOW), "Nine pixels each way as one. A thin bright pane among leads is averaged as light, and stays as bright as it was.", True, 160, names),
        pair("Blurred", "blurred(light, 5)", lit(linear(late) * 2.0**BELOW), lit(blurred(light, 5.0) * 2.0**BELOW), "After the picture is made its brightest is white, and a blur of white is grey. The light had more to spread.", False, 160, names),
        pair("What may not be averaged", "blurred(depth, 2.5)", ring, grey(near), f"Between a candle and the stone behind it the average is a place in the air, with nothing there. Red marks it: {air.mean():.0%} of these pixels.", True, 160, ("averaged", "as it is")),
        columns=3)]
