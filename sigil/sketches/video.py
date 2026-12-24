"""One video file shown three ways: fitted by an element, drawn by a pen, worn by a surface of a scene.

The film is written by the sketch, once, into the folder this machine
keeps temporary files in: three seconds of a sun over water that end as
they began, with the time run along the foot. An element fits it to a
box as a page fits an image; a pen draws the frames of eight stated
times at once, each under a tint, as a strip that runs behind the
present; and half a drum in a lit scene has it for its colour.

A still shows exactly the frame of its time in all three. Live, nothing
waits for a decoder.

EDIT THESE FIRST
  footage() — the film: a frame of it at a share of the way through, the same at 0 and 1.
  PLAYBACK_RATE — how fast it plays; below 0 it runs backward.
  STEP, TINTS — how far apart the frames of the strip are, in the film's seconds, and the tint of each.
"""

import hashlib
import tempfile
from math import cos, pi, radians, sin, tau
from pathlib import Path as File

from sigil import Gradient, Graphics, Image, kit, render_cpu, sketch
from sigil.arrange import cells
from sigil.elements import box, image, rule
from sigil.shapes import curve
from sigil.solids import lathe
from sigil.video import Video, save
from sigil.world import World, camera, directional_light, material, model, plane, scene

WIDTH, HEIGHT, SECONDS, FPS = 480, 270, 3, 30
PLAYBACK_RATE = 0.8
STEP = 0.25
TINTS = ["#ffffff", "#ffd9c0", "#ffb59a", "#ff8f86", "#e07a9c", "#b46fb8", "#8069c4", "#5560b8"]

STYLESHEET = [
    kit.stylesheet(plain=True),
    rule(".well", padding=0, border_radius=0),
    rule(".content", gap=26),
]


def footage(share: float) -> Image:
    """The film's frame at ``share`` of the way through it: swells that roll by, and a sun that sinks and comes back."""
    canvas = Graphics(WIDTH, HEIGHT)
    low = 0.5 - 0.5 * cos(tau * share)
    horizon = HEIGHT * 0.58
    canvas.no_stroke()
    canvas.fill(Gradient.linear(0, 0, 0, horizon, [((0.10, 0.12, 0.27), 0), ((0.62, 0.30, 0.42), 0.62),
                                                   ((0.98, 0.66 - 0.18 * low, 0.40), 1)]))
    canvas.rect(0, 0, WIDTH, HEIGHT)
    x, y = WIDTH * (0.5 + 0.22 * sin(tau * share)), HEIGHT * (0.22 + 0.34 * low)
    canvas.fill(Gradient.radial(x, y, 120, [((1, 0.86, 0.60, 0.55), 0), ((1, 0.70, 0.45, 0), 1)]))
    canvas.circle(x, y, 120)
    canvas.fill((1, 0.93, 0.76))
    canvas.circle(x, y, 30)
    for index in range(7):
        depth = index / 6
        top, swell = horizon + (HEIGHT - horizon) * 0.86 * depth ** 1.4, 1.5 + 9 * depth
        # Each swell passes a whole number of its waves in the film, which is what lets the film come round.
        waves, passed = 7 - index * 0.8, 1 + index % 2
        crest = [(x, top + swell * sin(tau * (waves * x / WIDTH - passed * share) + 1.7 * index)
                  + 0.4 * swell * sin(tau * (2.3 * waves * x / WIDTH + share) + index)) for x in range(-20, WIDTH + 41, 20)]
        water = curve(crest)
        water.line_to(WIDTH + 40, HEIGHT)
        water.line_to(-20, HEIGHT)
        water.close()
        canvas.fill((0.44 - 0.38 * depth, 0.27 - 0.18 * depth, 0.42 - 0.20 * depth))
        canvas.path(water)
    canvas.fill((1, 0.93, 0.76))
    canvas.rect(0, HEIGHT - 5, WIDTH * share, 5)
    return render_cpu(canvas.finish(), WIDTH, HEIGHT)


def film() -> File:
    """The file of the film, written where no sketch like this one has written it before."""
    # Named for what this file says, so that an edit to it is another film.
    name = hashlib.sha256(File(__file__).read_bytes()).hexdigest()[:16]
    path = File(tempfile.gettempdir(), "sigil", f"video-{name}.mp4")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        frames = SECONDS * FPS
        save((footage(index / frames) for index in range(frames)), path, fps=FPS)
    return path


# Half a drum as wide round as the film is, to its height.
DRUM = lathe([(1.5, 0), (1.5, 1.5 * pi * HEIGHT / WIDTH)], start="-90deg", end="90deg")


@sketch(size=(1100, 720), capture_at=1.0)
class VideoThreeWays:
    def setup(self):
        self.film = Video(film(), loop=True, playback_rate=PLAYBACK_RATE)
        self.world = World(540, 330, scale=2.0)

    def draw(self):
        self.world.render(self.stand())
        return kit.stage(
            box(
                kit.figure(
                    kit.well(image(self.film, width="100%", height="100%", object_fit="cover"), height=330),
                    label="AN ELEMENT, COVER", code='image(film, object_fit="cover")',
                    caption="The box is filled, and the sides of the film are cut off.", width=230),
                kit.figure(
                    kit.well(image(self.film, width="100%", height="100%", object_fit="contain"), height=330),
                    label="AN ELEMENT, CONTAIN", code='image(film, object_fit="contain")',
                    caption="The whole film, with the box seen past it.", width=230),
                kit.figure(
                    kit.well(image(self.world, width="100%", height="100%"), height=330),
                    label="A SURFACE", code="material(color_texture=film)",
                    caption="Half a drum, lit from its left, wears the film as its colour.", flex_grow=1),
                flex_direction="row", gap=20,
            ),
            kit.figure(kit.well(self.draw_strip, height=72), label="A PEN", code="canvas.image(film.frame(time), ...)",
                       caption="Eight stated times of the one file, each a quarter of a second before the one at its left."),
            title="One film, three ways",
            subtitle="The same open file is an element, a pen's image and the colour of a surface.",
            stylesheet=STYLESHEET,
        )

    def stand(self):
        """Half a drum that sways in front of a dark floor, the film for its colour."""
        sway = 0.4 * sin(0.7 * self.context.clock.time)
        return scene(
            model(DRUM, rotation=(0, sway, 0), material=material(color_texture=self.film, roughness=0.4)),
            plane(40, 40, position=(0, 0, 0), rotation=(radians(-90), 0, 0), material=material("#0b0a10", roughness=0.9)),
            directional_light((0.75, -0.55, -0.75), color="#ffe9d2", intensity=7000, shadows=True),
            camera(position=(0, 1.9, 6.0), target=(0, 1.2, 0), fov=radians(36)),
            background="#0c0c13", ambient_intensity=900,
        )

    def draw_strip(self, canvas):
        now = PLAYBACK_RATE * self.context.clock.time
        for index, (x, y, width, height) in enumerate(cells(0, 0, canvas.width, canvas.height, columns=8, gap=4)):
            canvas.image(self.film.frame(now - index * STEP), x, y, width, height)
            with canvas.layer(blend_mode="multiply"):
                canvas.no_stroke()
                canvas.fill(TINTS[index])
                canvas.rect(x, y, width, height)
