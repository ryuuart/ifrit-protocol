"""Surfaces made into pictures in light: a grid of places in space is lit, laid down a sample at a time, and only then made numbers.

Everything that grows in the shot is one of these grids. What a sample is lit by is worked out in amounts of light, which may be added
and multiplied. A colour's number is made of that last of all.
"""

from typing import NamedTuple

import numpy as np

from sigil import Image, io

FINE = 2                                        # pixels to a unit
LAMP = np.array([1.0, 0.58, 0.20])              # what the berry gives of red, green and blue
MOON = np.array([0.30, 0.52, 0.60])             # and what comes down from the sky


class Cast(NamedTuple):
    """What a surface comes to in the frame: its light, how much of each pixel it covers, what the lamp's light goes through on its way there."""
    light: np.ndarray                           # multiplied by the coverage
    cover: np.ndarray
    passed: np.ndarray                          # multiplied by the coverage too


def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def numbers(light):
    """Amounts of light as the numbers of a screen. What is brighter than white comes near it and does not reach it."""
    light = 1 - np.exp(-np.maximum(light, 0))
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.power(light, 1 / 2.4) - 0.055)


def picture(color, cover) -> Image:
    """Numbers from 0 to 1 and a coverage, as an image."""
    return io.image((np.clip(np.dstack([color, cover]), 0, 1) * 255 + 0.5).astype(np.uint8))


def shown(cast: Cast, exposure: float = 1.0) -> Image:
    return picture(numbers(exposure * cast.light / np.maximum(cast.cover, 1e-4)[..., None]), cast.cover)


def normals(places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Which way a grid of places faces at each, and how much of the page each sample takes up."""
    down, across = np.gradient(places, axis=0), np.gradient(places, axis=1)
    facing = np.cross(down, across)
    large = np.linalg.norm(facing, axis=-1)
    return facing / np.maximum(large, 1e-9)[..., None], np.abs(facing[..., 2])


def laid(places, area, light, passed, size: tuple[float, float], keep=None, over: float = 1.06) -> Cast:
    """A grid of samples laid into a frame, each shared among the four pixels round it. ``keep`` leaves some of them out."""
    wide, high = int(size[0] * FINE), int(size[1] * FINE)
    x, y = places[..., 0].ravel() * FINE - 0.5, places[..., 1].ravel() * FINE - 0.5
    inside = (x > 0) & (x < wide - 1.01) & (y > 0) & (y < high - 1.01)
    if keep is not None:
        inside &= keep.ravel()
    x, y = x[inside], y[inside]
    column, row = x.astype(np.int64), y.astype(np.int64)
    right, low = x - column, y - row
    weight = (area.ravel() * FINE * FINE * over)[inside]
    values = [weight] + [weight * channel for grid in (light, passed) for channel in grid.reshape(-1, 3)[inside].T]
    sums = np.zeros((7, wide * high), np.float32)
    for share, place in (((1 - right) * (1 - low), row * wide + column), (right * (1 - low), row * wide + column + 1),
                         ((1 - right) * low, (row + 1) * wide + column), (right * low, (row + 1) * wide + column + 1)):
        for channel, value in enumerate(values):
            sums[channel] += np.bincount(place, share * value, wide * high).astype(np.float32)
    sums = sums.reshape(7, high, wide)
    cover = np.clip(sums[0], 0, 1)
    held = (cover / np.maximum(sums[0], 1e-6))[..., None]
    return Cast(np.moveaxis(sums[1:4], 0, -1) * held, cover, np.moveaxis(sums[4:7], 0, -1) * held)


def over(casts) -> Cast:
    """Several laid one on another, the last on top."""
    casts = list(casts)
    light, cover, passed = (part.copy() for part in casts[0])
    for cast in casts[1:]:
        left = (1 - cast.cover)[..., None]
        light, passed = cast.light + light * left, cast.passed + passed * left
        cover = cast.cover + cover * left[..., 0]
    return Cast(light, cover, passed)


def cells(across, down, seed: float, around: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """A net of many-sided cells, each about one unit wide: how far a place is from the nearest wall, and a number of its cell's own.

    One point stands somewhere in each square, and a wall is where two of them are as near as each other. With ``around`` the squares
    close into a ring of so many.
    """
    column, line = np.floor(across), np.floor(down)

    def chance(one, other, more):
        value = np.sin(one * 127.1 + other * 311.7 + seed * 17.3 + more) * 43758.5453
        return value - np.floor(value)

    near, second = np.full(across.shape, 9.0), np.full(across.shape, 9.0)
    near_x, near_y, second_x, second_y, own = (np.zeros(across.shape) for _ in range(5))
    for step in (-1, 0, 1):
        for fall in (-1, 0, 1):
            one, other = column + step, line + fall
            named = np.mod(one, around) if around else one
            x, y = one + 0.12 + 0.76 * chance(named, other, 0.0) - across, other + 0.12 + 0.76 * chance(named, other, 7.7) - down
            away = np.hypot(x, y)
            first, later = away < near, (away >= near) & (away < second)
            second, second_x, second_y = np.where(first, near, np.where(later, away, second)), np.where(first, near_x, np.where(later, x, second_x)), np.where(first, near_y, np.where(later, y, second_y))
            near, near_x, near_y, own = np.where(first, away, near), np.where(first, x, near_x), np.where(first, y, near_y), np.where(first, chance(named, other, 3.1), own)
    apart = np.maximum(np.hypot(second_x - near_x, second_y - near_y), 1e-6)
    return (second * second - near * near) / (2 * apart), own


def read(field: np.ndarray, down, across, around: bool = False) -> np.ndarray:
    """A grid of numbers read between its places: ``down`` and ``across`` are shares of it, from 0 to 1."""
    high, wide = field.shape
    y = np.clip(down, 0, 1) * (high - 1)
    x = np.mod(across, 1) * wide if around else np.clip(across, 0, 1) * (wide - 1)
    row, column = np.minimum(y.astype(np.int64), high - 2), x.astype(np.int64)
    column = np.mod(column, wide) if around else np.minimum(column, wide - 2)
    beside = np.mod(column + 1, wide) if around else column + 1
    low, right = y - row, x - np.floor(x) if around else x - column
    return ((field[row, column] * (1 - right) + field[row, beside] * right) * (1 - low)
            + (field[row + 1, column] * (1 - right) + field[row + 1, beside] * right) * low)


def tube(points, widths, size, lit) -> Cast:
    """A round stalk through some points, each ``(x, y, z)``, so wide at each, lit by a call that takes places and which way they face."""
    points, widths = np.asarray(points, float), np.asarray(widths, float)
    at = np.linspace(0, len(points) - 1, int(np.linalg.norm(np.diff(points, axis=0), axis=-1).sum() * FINE * 3))
    # A curve through the points, by Catmull and Rom: each piece leaves a point the way its neighbours lie.
    padded = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    piece = np.minimum(at.astype(int), len(points) - 2)
    share = (at - piece)[:, None]
    before, start, end, after = (padded[piece + place] for place in range(4))
    middle = 0.5 * (2 * start + (end - before) * share + (2 * before - 5 * start + 4 * end - after) * share ** 2 + (3 * start - before - 3 * end + after) * share ** 3)
    wide = np.interp(at, np.arange(len(points)), widths) / 2
    forward = np.gradient(middle, axis=0)
    forward /= np.linalg.norm(forward, axis=-1, keepdims=True)
    side = np.cross(forward, (0.0, 0.0, 1.0))
    side /= np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1e-6)
    toward = np.cross(side, forward)
    toward *= np.sign(toward[:, 2:3] + 1e-9)
    turn = np.linspace(-np.pi / 2, np.pi / 2, max(8, int(widths.max() * FINE * 3)))[None, :, None]
    away = side[:, None] * np.sin(turn) + toward[:, None] * np.cos(turn)
    places = middle[:, None] + away * wide[:, None, None]
    _, area = normals(places)
    return laid(places, area, lit(places, away), np.ones_like(places), size)
