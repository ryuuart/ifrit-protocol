"""The five films the sketch shows, made by programs of this folder and kept in the machine's temporary folder.

They stand in for footage that somebody would have downloaded: clouds and a
starry sky run fast, dust and thrown paint shot on black, and a dancer shot on
nothing. A program draws one frame from its time in the film, and a film ends
as it began, so that it comes round without a seam.
"""

import hashlib
import inspect
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from math import tau
from pathlib import Path

import sigil
from sigil import Graphics, sketch
from sigil.compositor import shader
from sigil.elements import box
from video_compose import tree

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Footage:
    """A film to be made: its program, its size in pixels, its rate and length, and what the program is told."""

    program: str
    size: tuple[int, int]
    fps: int
    seconds: int
    told: dict = field(default_factory=dict)
    kind: str = "mp4"  # "mov" and "webm" keep alpha
    before: Callable[[float, float], Graphics] | None = None  # what stands before the camera, drawn once for a size

    def file(self) -> Path:
        """Where the film is, made where it was not. It is named for what makes it, so an edit to that is another film."""
        program = (HERE / f"{self.program}.wgsl").read_text(encoding="utf-8")
        drawn = self.before and inspect.getsource(inspect.getmodule(self.before))
        made_of = repr((program, drawn, self.size, self.fps, self.seconds, self.told))
        name = f"{self.program}-{hashlib.sha256(made_of.encode()).hexdigest()[:12]}.{self.kind}"
        path = Path(tempfile.gettempdir(), "sigil", name)
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            sigil.render_video(self.sketch(program), path, frames=self.fps * self.seconds)
        return path

    def sketch(self, program: str):
        width, height = self.size
        shown = [self.before(width, height)] if self.before else []

        @sketch(size=self.size, fps=self.fps, pixel_ratio=1)
        def film():
            return box(width=width, height=height, background=shader(program, *shown, **self.told))

        return film


DAY_SKY = Footage("day_sky", (1280, 720), 24, 8, dict(
    aspect=16 / 9, length=8, high="#0b2038", low="#2b678f", sun="#b4aca4", shade="#48566e"))
NIGHT_SKY = Footage("night_sky", (960, 540), 24, 8, dict(
    aspect=16 / 9, length=8, turn=tau / 24 / 4, zenith="#101c26", low="#10233c"), before=tree.joshua_tree)
DUST = Footage("dust", (960, 540), 30, 8, dict(aspect=16 / 9, length=8, warm="#ffc27a", pale="#fff4e2"))
BURST = Footage("burst", (960, 540), 30, 5, dict(aspect=16 / 9, length=5, begins=0.2, inks=["#1fc8ef", "#a45fe6", "#f2f6ff"]))
DANCER = Footage("dancer", (960, 540), 30, 4, dict(
    beat=1, high=2.07, shutter=1 / 60, skin="#b08669", shirt="#512431", denim="#44596c", hair="#241b16"), kind="mov")
