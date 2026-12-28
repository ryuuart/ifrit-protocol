"""Light as numbers: the curve a screen has, how a picture is developed, and what is averaged on the way."""

import numpy as np


def linear(shown: np.ndarray) -> np.ndarray:
    """What a screen makes of a level from 0 to 1, as light."""
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def lit(light: np.ndarray) -> np.ndarray:
    """The level that shows an amount of light: cut off at white, and along the curve of sRGB."""
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


def blurred(values: np.ndarray, spread: float) -> np.ndarray:
    """Every place an average of those about it: three runs of a plain average each way, which comes close to a bell of that spread."""
    reach = max(1, round((np.sqrt(4 * spread * spread + 1) - 1) / 2))
    for axis in (0, 1):
        for _ in range(3):
            edge = [(0, 0)] * values.ndim
            edge[axis] = (reach + 1, reach)
            sums = np.cumsum(np.pad(values, edge, mode="edge"), axis=axis, dtype=np.float64)
            count = values.shape[axis]
            upper, lower = np.take(sums, range(2 * reach + 1, 2 * reach + 1 + count), axis), np.take(sums, range(count), axis)
            values = ((upper - lower) / (2 * reach + 1)).astype(np.float32)
    return values


def developed(light: np.ndarray) -> np.ndarray:
    """Light as levels, along a curve on the brightest of its three colours, so that a bright red stays red."""
    top = np.maximum(light.max(axis=-1, keepdims=True), 1e-9)
    return lit(light / top * np.clip(top * (2.51 * top + 0.03) / (top * (2.43 * top + 0.59) + 0.14), 0, 1))


def glowing(light: np.ndarray, much: float = 0.05) -> np.ndarray:
    """A lens spreads a little of whatever is bright: some of the light goes a short way, less of it far."""
    small = light[: light.shape[0] // 4 * 4, : light.shape[1] // 4 * 4]
    small = small.reshape(small.shape[0] // 4, 4, small.shape[1] // 4, 4, 3).mean((1, 3))
    spread = sum(share * blurred(small, wide * light.shape[1] / 5440) for share, wide in ((0.5, 5), (0.32, 20), (0.18, 75)))
    return (1 - much) * light + much * enlarged(spread, 4)


def mixed(values: np.ndarray, y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """A picture asked between its pixels, at rows y and columns x."""
    y, x = y.clip(0, values.shape[0] - 1), x.clip(0, values.shape[1] - 1)
    row, column = y.astype(int).clip(0, values.shape[0] - 2), x.astype(int).clip(0, values.shape[1] - 2)
    down, over = (y - row)[:, None, None].astype(np.float32), (x - column)[None, :, None].astype(np.float32)
    top = values[row][:, column] * (1 - over) + values[row][:, column + 1] * over
    return top * (1 - down) + (values[row + 1][:, column] * (1 - over) + values[row + 1][:, column + 1] * over) * down


def enlarged(values: np.ndarray, times: int) -> np.ndarray:
    """A picture so many times as large, mixed between its pixels."""
    rows, columns = (np.arange(count * times) + 0.5 for count in values.shape[:2])
    return mixed(values, rows / times - 0.5, columns / times - 0.5)
