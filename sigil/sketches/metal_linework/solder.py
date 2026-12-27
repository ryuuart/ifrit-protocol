"""Solder: the shape it takes round a pin, by the angle at which it wets."""

from math import cos, pi, radians, sin

import numpy as np

from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import Material, group, lathe, material, texture

from metal_linework.platings import plain


def fillet(pin: float, wets: float, volume: float, steps: int = 26) -> np.ndarray:
    """The side of a joint, as pairs of a radius and a height, for the angle at which solder meets metal and for how much there is of it.

    It meets the pad and the pin at one angle, and between them it is an arc, so it climbs the pin as far as it runs out over the pad.
    How far that is follows from the volume.
    """
    turn = np.radians(np.linspace(wets, 90 - wets, steps))
    chord = cos(radians(wets)) - sin(radians(wets))
    if abs(chord) < 1e-3:                       # at 45 degrees the arc is a straight line
        shape = np.stack([np.linspace(1, 0, steps), np.linspace(0, 1, steps)], 1)
    else:
        shape = np.stack([1 - (np.sin(turn) - np.sin(turn[0])) / chord, (np.cos(turn[0]) - np.cos(turn)) / chord], 1)

    def side(size: float) -> np.ndarray:
        return np.stack([pin + size * shape[:, 0], size * shape[:, 1]], 1)

    def held(size: float) -> float:
        radii, heights = side(size).T
        return pi * (np.diff(heights) * ((radii[1:] + radii[:-1]) / 2) ** 2).sum() - pi * pin ** 2 * size

    low, high = 0.01, 30.0
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if held(middle) < volume else (low, middle)
    return side(low)


def grainy(seed: float) -> Material:
    """Solder that moved while it set."""
    rough = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { let at = uv * vec2(46.0, 14.0) + params.seed; "
                   "return vec4(vec3(noise(at) * 0.5 + noise(at * 2.7) * 0.5), 1.0); }", seed=seed)
    return material("#a9aaa8", metallic=1, roughness=0.42, normal_texture=texture(normal(rough, depth=9), 512, 160))


def joint(x: float, y: float, *, pin=0.6, wets=25.0, volume=6.0, tall=4.2, pad=2.2, up=0.25, solder: Material | None = None):
    """A pin through a pad, and the solder that holds it."""
    return group(
        lathe([(0, up), (pad - 0.05, up), (pad, up - 0.06), (pad + 0.06, 0)], material=plain("Tin", 0.22)),
        lathe([*map(tuple, fillet(pin, wets, volume))], segments=96, position=(0, up, 0), material=solder or plain("Tin", 0.1)),
        lathe([(0, tall), (0.6 * pin, tall), (pin, tall - 0.5 * pin), (pin, 0)], segments=48, material=plain("Gold", 0.2)),
        position=(x, 0, y))
