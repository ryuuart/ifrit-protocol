"""The six files: written once, and read back as anybody's would be.

``DRAWN`` says which picture goes into which kind of file and how long each of its frames is held. Put the path of a GIF,
a WebP, an AVIF or a WebM of your own in ``opened`` and everything on the sheet, its numbers too, is worked out from that.
"""

import hashlib
import tempfile
from bisect import bisect
from dataclasses import replace
from itertools import accumulate
from pathlib import Path as File

import numpy as np
from PIL import Image as Bitmap
from PIL import ImageSequence
from video_compose.films import DANCER

from sigil.io import image
from sigil.video import Video
from sticker_collection import pictures

# The picture, and the milliseconds that each of its frames is held.
DRAWN = {
    "star.gif": (pictures.star, [120] * 8),
    "square.avif": (pictures.film, [100] * 12),
    "sparkles.webp": (pictures.sparkles, [240] + [80] * 11),
    "diamond.webp": (pictures.diamond, [90] * 14),
    "heart.webp": (pictures.heart, [80] * 14 + [200]),
}
# The dancer who is filmed for another sketch, two seconds of him, square and as a WebM with alpha.
DANCED = replace(DANCER, size=(512, 512), seconds=2, kind="webm")


class Sequence:
    """A GIF, a WebP or an AVIF, decoded whole: every frame a picture of its own, and when in the loop it begins.

    Pillow decodes it. `sigil.io.image` answers the first picture of such a file alone, and `sigil.video.Video` shows a
    moving AVIF still and without its alpha.
    """

    def __init__(self, path: File):
        with Bitmap.open(path) as file:
            frames = []
            for frame in ImageSequence.Iterator(file):
                frame.load()                                # what a frame says of itself is known once it is decoded
                frames.append((frame.convert("RGBA"), frame.info["duration"]))
        self.path = path
        self.images = [image(frame) for frame, _ in frames]
        self.durations = [duration / 1000 for _, duration in frames]
        *self.starts, self.duration = accumulate(self.durations, initial=0)
        alpha = np.stack([np.asarray(frame)[..., 3] for frame, _ in frames])
        self.count = len(frames)
        self.fades = f"{len(np.unique(alpha))} steps of alpha"
        #: How much of what is not empty is neither there nor not there.
        self.sheer = np.count_nonzero((alpha > 4) & (alpha < 251)) / np.count_nonzero(alpha > 4)

    def held(self, index: int) -> str:
        return f"{self.durations[index] * 1000:.0f}"

    def index(self, time: float) -> int:
        return bisect(self.starts, time % self.duration) - 1

    def frame(self, time: float):
        return self.images[self.index(time)]


class Film(Video):
    """A WebM, decoded as it is asked for. Its strip shows only some of its frames."""

    STEP = 0.2
    sheer = 0.0
    fades = "alpha is a second film"

    def __init__(self, path: File):
        super().__init__(path, loop=True)
        self.path = path
        # A place in the middle of a frame, so that no rounding answers the one before.
        self.starts = [index * self.STEP for index in range(8)]
        self.images = [self.frame(start + 0.5 / self.fps) for start in self.starts]
        self.durations = [self.STEP] * len(self.starts)
        self.count = round(self.duration * self.fps)

    def held(self, index: int) -> str:
        return f"{self.STEP * self.fps:.0f} × {1000 / self.fps:.0f}"

    def index(self, time: float) -> int:
        return int(time % self.duration / self.STEP)


def written() -> list[File]:
    """The paths of the files, drawn and written where no sketch like this one has done so before."""
    # Named for what draws them, so that an edit there makes them anew.
    source = File(pictures.__file__).read_bytes() + repr([held for _, held in DRAWN.values()]).encode()
    folder = File(tempfile.gettempdir(), "sigil", f"stickers-{hashlib.sha256(source).hexdigest()[:16]}")
    folder.mkdir(parents=True, exist_ok=True)
    for name, (draw, durations) in DRAWN.items():
        path = folder / name
        if path.exists():
            continue
        first, *rest = (draw(index / len(durations)) for index in range(len(durations)))
        said = {".gif": {"disposal": 2}, ".webp": {"quality": 88}, ".avif": {"quality": 90}}[path.suffix]
        half = folder / f"half-{name}"                      # a run that is stopped leaves no file that looks whole
        first.save(half, save_all=True, append_images=rest, duration=durations, loop=0, **said)
        half.replace(path)
    return [*(folder / name for name in DRAWN), DANCED.file()]


def opened() -> list[Sequence | Film]:
    return [Film(path) if path.suffix == ".webm" else Sequence(path) for path in written()]
