"""Two cubes that turn, each a call of one component, under light from all round and light from one side.

`cube` runs once for each. What it calls answers the body itself, which is
there from then on, and in every frame `turn` adds to how far it is turned.
The second is brought up to full size and back by a value that follows the
time, and nothing in a frame assigns to that.

EDIT THESE FIRST
  RED — the colour of the cube on the right, and of the line that says how large it is.
  The numbers cube() is called with — where each stands, and how far it turns in a second.
"""

from math import cos

from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box, row, text
from sigil.signals import Readable, computed
from sigil.world import camera, cuboid, directional_light, material, scene

INK, RED, GROUND, HAIR = "#111111", "#e4002b", "#f5f5f2", "#c9c9c4"


def cube(x: float, speed: float, color: str, scale: float | Readable[float] = 1.0):
    body = cuboid(1, 1, 1, position=(x, 0, 0), scale=scale, material=material(color, roughness=0.6))

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += 0.5 * speed * frame.delta
        body.rotation.y += speed * frame.delta

    return body


@sketch(size=(960, 540), capture_at=1.0)
def turning():
    time = use_time()
    size = computed(lambda: 1.25 - 0.35 * cos(1.2 * time()))

    return box(
        scene(
            cube(-1.3, 0.9, INK), cube(1.3, 0.6, RED, scale=size),
            directional_light((-1, -1.6, -1.2), intensity=9000),
            camera((0, 0, 7), fov=0.6),
            ambient_intensity=500, tonemap="neutral",
        ),
        row(
            text("Turning", font_weight=700),
            text("by 0.9 a second"),
            text(computed(lambda: f"by 0.6 a second, {size():.2f} across"), color=RED),
            justify_content="space-between", padding=(14, 32), border_top=(1, "solid", INK),
        ),
        background=GROUND, color=INK, font_family="Helvetica Neue", font_size=13,
    )
