"""What a page is made of, the light it stands in, and a meter that reads the two in the picture itself.

A face is one call of a material, and a hall is how bright its walls are
with, in some, a window. What the eye has of the page, its white over its
ground, is not worked out from the words of the material: a page that is white on one side
and ground on the other is drawn on the same face in the same hall, a small
spot in the middle of it is looked at, and the light of the two is read.
"""

from collections.abc import Callable, Sequence
from math import atan, pi, radians
from typing import NamedTuple

import numpy as np

from sigil import Graphics, kit
from sigil.compositor import shader
from sigil.elements import grid
from sigil.io import to_array
from sigil.kit import LightPanel
from sigil.signals import signal
from sigil.testing import mount
from sigil.world import camera, material, plane, texture

from scene_surfaces.pages import DEEP, PALE, linear

PRINTED = float(np.dot(linear(PALE), (0.2126, 0.7152, 0.0722)) / np.dot(linear(DEEP), (0.2126, 0.7152, 0.0722)))      # the page's own white over its ground
FULL = 1000                                     # candela per square metre of what is drawn as white, at an exposure of 1
TURN = radians(20)                              # how far a face is turned from the eye, to its right


class Hall(NamedTuple):
    """The light a face stands in: how bright the walls are, in candela per square metre, and a window, if there is one."""

    said: str
    walls: float
    window: LightPanel | None = None
    exposure: float = 1.0

    @property
    def panels(self) -> dict:
        return {"Window": self.window} if self.window else {}

    def tone(self, share: float = 1.0) -> str:
        """The walls as a colour, or a share of them."""
        level = 255 * min(1, share * self.walls / FULL) ** (1 / 2.2)
        return f"rgb({level:.1f} {level:.1f} {level:.1f})"

    def shown(self, *things, fov: float, exposure: float | None = None, **said):
        """What stands in the hall, as the eye before it has it."""
        around = kit.studio_surroundings(self.panels, ground=self.tone(), ceiling=self.tone(), wall=self.tone(), white=FULL, diffuse=1.0)
        exposure = self.exposure if exposure is None else exposure
        return kit.studio(*things, camera((0, 0, 7), fov=fov), panels=self.panels, reach=1, environment=around, tonemap="none", exposure=exposure,
                          **said)


CELLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cells = params.size.xy / params.pitch;
    let at = fract(uv * cells) - 0.5;
    let color = sample(input0, (floor(uv * cells) + 0.5) / cells).rgb;
    return vec4(color * (1.0 - smoothstep(0.34, 0.44, length(at))), 1.0);
}
"""


def celled(page):
    """The page in points, as a wall of lights has it."""
    return texture(shader(CELLED, page.source, size=(page.width, page.height), pitch=4), page.width, page.height, density=1.5)


MADE_OF: dict[str, Callable] = {
    "Display, glass": lambda page: material("#030304", emissive_texture=page, roughness=0.6, clearcoat=1, clearcoat_roughness=0.01),
    "Display, matte": lambda page: material("#060607", emissive_texture=page, roughness=0.5),
    "Wall of lights": lambda page: material("#0a0a0b", emissive_texture=celled(page), emissive_strength=1.6, roughness=0.9),
    "Film, lit behind": lambda page: material(color_texture=page, emissive_texture=page, emissive_strength=0.55, roughness=0.6),
    "Print": lambda page: material(color_texture=page, roughness=1),
    "Print, laminated": lambda page: material(color_texture=page, roughness=1, clearcoat=1, clearcoat_roughness=0.01),
}
HALLS = {
    "Dark": Hall("The walls give back 2 cd/m².", 2),
    "Lit for work": Hall("Even light from every side.", 230, exposure=1.2),
    "A window it mirrors": Hall("Behind you, to the right.", 40, LightPanel("40deg", "2deg", 4, 0.62, 0.62, "#f2f6ff", 700)),
    "Sun from the side": Hall("A low sun through a door.", 300, LightPanel("80deg", "6deg", 4, 0.62, 0.62, "#fff1dc", 36000), 0.2),
}


# The meter.

SPOT, SIDE = 0.05, 16                           # how large a piece of the face it looks at, in metres, and in how many pixels
STOPS = (0.1, 1, 8, 64, 512)                       # the camera is opened so far, one after the other, and the last that burns nothing out counts


def halved(left: str, right: str):
    """A page of two colours, side by side."""
    pen = Graphics(900, 580)
    pen.clear(right)
    pen.no_stroke()
    pen.fill(left)
    pen.rect(0, 0, 450, 580)
    return texture(pen)


def metered(spots: Sequence[tuple[Callable, Hall]]) -> np.ndarray:
    """The light of the page's white and of its ground on each face in its hall, in candela per square metre."""
    opened = signal(STOPS[0])

    def looked():
        page = halved(PALE, DEEP)
        return grid([hall.shown(plane(1.35, 0.87, rotation=(0, TURN, 0), material=face(page)), fov=2 * atan(SPOT / 2 / 7), exposure=opened,
                                background="black", width=SIDE, height=SIDE) for face, hall in spots],
                    grid_template_columns=f"repeat({len(spots)}, {SIDE}px)")

    light = np.zeros((len(spots), 2))
    with mount(looked, size=(SIDE * len(spots), SIDE), pixel_ratio=1) as page:
        for stop in STOPS:
            opened.set(stop)
            page.advance()
            seen = to_array(page.image())[..., :3] / 255
            seen = np.where(seen <= 0.04045, seen / 12.92, ((seen + 0.055) / 1.055) ** 2.4)
            # The two columns in the middle are where one colour goes over into the other.
            halves = np.delete(seen.reshape(SIDE, len(spots), SIDE, 3), (SIDE // 2 - 1, SIDE // 2), axis=2)
            halves = np.stack(np.split(halves, 2, axis=2), axis=2)
            clear = halves.max(axis=(0, 3, 4)) < 0.98
            mean = halves.mean(axis=(0, 3)) @ (0.2126, 0.7152, 0.0722) * FULL / stop
            light = np.where(clear | (stop == STOPS[0]), mean, light)
    return light


class Seen(NamedTuple):
    """What an eye has of a page: the light of its white and of its ground."""

    white: float
    ground: float

    @property
    def contrast(self) -> float:
        return self.white / self.ground


BRIGHT = Hall("As light from every side as the page's own white.", FULL)


def read_all() -> tuple[dict[tuple[str, str], Seen], dict[str, float]]:
    """Each face in each hall, ``BRIGHT`` among them, and how many lux fall on it there, as a card that gives back a known share tells it."""
    def card(page):
        return material("white", roughness=1, specular=0)
    halls = HALLS | {"Bright": BRIGHT}
    cells = [(hall, face) for hall in halls for face in MADE_OF]
    light = metered([(MADE_OF[face], halls[hall]) for hall, face in cells] + [(card, hall) for hall in halls.values()])
    return {cell: Seen(*pair) for cell, pair in zip(cells, light.tolist())}, dict(zip(halls, (pi * light[len(cells):, 0]).tolist()))
