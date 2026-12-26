"""The five films the sketch shows, made once by programs of this folder and kept in the machine's temporary folder.

They stand in for footage: a sky of clouds and a sky of stars run fast, dust
and thrown paint filmed on black, and a dancer filmed on nothing. Each
program draws one frame from the time in the film, and a film ends as it
began, so that it comes round without a seam.
"""

import hashlib
import tempfile
from dataclasses import dataclass, field
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random

import sigil
from sigil import Graphics, sketch
from sigil.compositor import shader
from sigil.elements import box

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Footage:
    """A film to be made: its program, its size in pixels, its rate and length, and what the program is told."""

    program: str
    size: tuple[int, int]
    fps: int
    seconds: int
    told: dict = field(default_factory=dict)
    clear: bool = False  # whether what is not in the picture is clear, for which the file must keep alpha

    def file(self) -> Path:
        """Where the film is, once it has been made. It is named for what makes it, so an edit is another film."""
        program = (HERE / f"{self.program}.wgsl").read_text()
        made_of = f"{program}{self}{Path(__file__).read_text()}"
        name = f"{self.program}-{hashlib.sha256(made_of.encode()).hexdigest()[:12]}.{'mov' if self.clear else 'mp4'}"
        path = Path(tempfile.gettempdir(), "sigil", name)
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            sigil.render_video(self.sketch(program), path, frames=self.fps * self.seconds)
        return path

    def sketch(self, program: str):
        width, height = self.size

        @sketch(size=self.size, fps=self.fps, pixel_ratio=1)
        def film():
            shown = [joshua_tree(width, height)] if self.program == "night_sky" else []
            frame = shader(program, *shown, aspect=width / height, length=self.seconds, **self.told)
            return box(width=width, height=height, background=frame)

        return film


DAY_SKY = Footage("day_sky", (1280, 720), 24, 8, dict(high="#0a2348", low="#4f86ad", sun="#fff1dc", shade="#5b6b86"))
NIGHT_SKY = Footage("night_sky", (960, 540), 24, 8, dict(turn=tau / 24 / 4))
DUST = Footage("dust", (960, 540), 30, 8, dict(warm="#ffc27a", pale="#fff4e2"))
BURST = Footage("burst", (960, 540), 30, 5, dict(begins=0.2, inks=["#18c6ea", "#b05ae0", "#f4f6ff"]))
DANCER = Footage("dancer", (640, 640), 30, 4, dict(shutter=1 / 60, skin="#c98a68", dress="#8e1a30", hair="#241614"), clear=True)


# ------------------------------------------------------------------ the tree

def joshua_tree(width: float, height: float) -> Graphics:
    """A tree as it grows: an arm goes straight on until it flowers, and forks there, and every arm ends in a head of leaves.

    The old leaves die where they are and hang down along the arm, so the arm is as shaggy as it is old. It is lit
    by one warm lamp from below on the left.
    """
    pen, chance = Graphics(width, height), Random(8)
    pen.no_stroke()
    unit = height / 540
    heads = []

    def blade(x: float, y: float, angle: float, length: float, wide: float, color):
        across, down = cos(angle), sin(angle)
        pen.fill(color)
        pen.polygon([(x - down * wide, y + across * wide), (x + across * length, y + down * length), (x + down * wide, y - across * wide)])

    def lit(angle: float, share: float, tones) -> tuple[float, float, float]:
        """The colour of a leaf that points somewhere: the lamp is below on the left, and a leaf is flat, with a dark side."""
        light = 0.30 + 0.70 * max(0.0, cos(angle - 0.78 * pi)) + chance.uniform(-0.10, 0.16)
        dark, bright = tones
        return tuple(share * (low + (high - low) * light) for low, high in zip(dark, bright))

    def grow(x: float, y: float, angle: float, length: float, wide: float, forks: int):
        bend, steps = chance.uniform(-0.5, 0.5), int(length / 3)
        for step in range(steps):
            angle += bend / steps
            x, y = x + 3 * unit * cos(angle), y + 3 * unit * sin(angle)
            girth = wide * (1 - 0.22 * step / steps)
            for _ in range(int(4 + girth)):
                aside = chance.uniform(-1, 1)
                shade = 0.95 - 0.62 * max(0.0, aside * 0.8 + 0.2)  # the right side is away from the lamp
                hang = angle + pi - aside * 0.9 * chance.uniform(0.3, 1)
                blade(x - sin(angle) * aside * girth * unit, y + cos(angle) * aside * girth * unit, hang,
                      chance.uniform(8, 17) * unit, 1.3 * unit, lit(hang, shade, ((0.13, 0.05, 0.02), (0.86, 0.49, 0.20))))
        if forks:
            count = 2 if chance.random() < 0.7 else 3
            for arm in range(count):
                spread = (arm / (count - 1) - 0.5) * chance.uniform(1.25, 1.7)
                upward = -0.5 * pi + 0.62 * (angle + spread + 0.5 * pi)
                grow(x, y, upward + chance.uniform(-0.15, 0.15), length * chance.uniform(0.52, 0.76), wide * 0.74, forks - 1)
        else:
            heads.append((x, y, angle, chance.uniform(40, 52)))

    grow(width * 0.60, height * 1.03, -0.56 * pi, 190, 25, 3)
    for x, y, angle, reach in sorted(heads, key=lambda head: head[1]):
        # The leaves stand out on all sides of the growing point; those toward the viewer are seen short, and lie over.
        leaves = []
        for _ in range(230):
            toward = chance.uniform(-0.55, 1)
            leaves.append((toward, angle + chance.gauss(0, 1.15)))
        for toward, way in sorted(leaves):
            long = reach * (1 - toward * toward) ** 0.5 * chance.uniform(0.85, 1.1) + 5
            shade = 0.50 + 0.50 * (toward + 0.55) / 1.55
            blade(x, y, way, long * unit, 2.0 * unit, lit(way, shade, ((0.08, 0.08, 0.03), (0.92, 0.80, 0.42))))
    return pen
