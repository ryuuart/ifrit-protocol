"""Another program's picture on a screen that turns before a wall, in a bezel that catches the light.

The screen is unlit, as a screen is its own light. The bezel, the wall
and the floor are lit, which is what the turn is read by. The picture is
whatever is published on this machine under one name, stretched over the
face, and until something is, the screen wears a card that says what to
run. Nothing arrives in a still, so a still shows the card. For the
picture, run the line on the card and this beside it:

    python -m sigil watch sketches/guest_body.py

EDIT THESE FIRST
  PUBLICATION — the name the screen waits on; empty is any.
  APPLICATION — the one program it is taken from; empty is any.
  SCREEN — how wide and how high the screen stands.
  TURN — seconds for one whole turn.
"""

from math import radians, tau

from sigil import sketch
from sigil.elements import Tree, text
from sigil.guest import Guest
from sigil.kit import MONO, PALETTE
from sigil.world import World, camera, directional_light, group, material, plane, scene

PUBLICATION = "Guest"
APPLICATION = ""
SCREEN = (250, 250 * 9 / 16)
BEZEL = 12
TURN = 14

STEEL = material((0.60, 0.63, 0.67), metallic=0.9, roughness=0.34, double_sided=True)
ROOM = [
    plane(1100, 620, position=(0, 40, -240), material=material((0.055, 0.066, 0.094), roughness=0.85)),
    plane(1100, 520, position=(0, -108, -40), rotation=(radians(-90), 0, 0),
          material=material((0.07, 0.078, 0.10), roughness=0.6)),
    directional_light((-0.45, -0.55, -0.7), color=(0.98, 0.97, 0.94), intensity=3.4),
    directional_light((0.7, -0.2, 0.4), color=(0.42, 0.55, 0.78), intensity=0.9),
    camera((0, 54, 400), (0, 6, 0), fov=radians(40)),
]


def waiting() -> Tree:
    """The card the screen wears while nothing is published under the name."""
    card = Tree(768, 432, background=PALETTE.background, color=PALETTE.ash, font_family="SF Pro Text, system-ui",
                align_items="center", justify_content="center", gap=18)
    card.render([
        text(f"WAITING FOR “{PUBLICATION}”", font_size=32, letter_spacing=7, color=PALETTE.foreground),
        text("nothing on this machine is publishing under that name", font_size=17),
        text(f"python -m sigil watch sketches/flock.py --syphon {PUBLICATION}", font_size=16, font_family=MONO),
    ])
    return card


@sketch(size=(1000, 620), capture_at=1.2)
class GuestBody:
    def setup(self):
        self.world = World(*self.context.size)
        self.guest = Guest(PUBLICATION, APPLICATION)
        self.card = waiting()

    def draw(self):
        width, height = SCREEN
        picture = self.guest if self.guest.publishing else self.card
        body = group(
            # The bezel stands a little behind the screen, so that neither shows through the other.
            plane(width + 2 * BEZEL, height + 2 * BEZEL, position=(0, 0, -1.5), material=STEEL),
            plane(width, height, material=material(color_texture=picture, unlit=True)),
            position=(0, 6, 0), rotation=(0, tau * self.context.clock.time / TURN, 0),
        )
        # At an exposure of 998 a light of strength 1 shows a white wall that faces it at one part in pi of white.
        self.world.render(scene(ROOM, body, background=(0.016, 0.02, 0.031), ambient_intensity=0.05, exposure=998,
                                tonemap="reinhard-luminance"))
        return self.world
