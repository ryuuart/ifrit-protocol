"""The page and its files, each drawn and saved, and what has come of them down the line at any moment."""

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import art
from .browser import Document, Picture, transfers
from .gif import PASSES, Gif, on_screen, saved

FOLDER = Path(__file__).parent
PAGE = 640, 822                     # the room that the window has for the page
FIRST_VISITOR = 482913


@dataclass
class File:
    """One thing that the page asks for."""

    name: str
    size: int                       # in bytes, as the page's own server gave it
    marks: list                     # when its pace changes, and the bytes in by then
    is_interlaced: bool = False
    picture: Picture | None = None
    drawing: np.ndarray | None = None
    gif: Gif | None = None
    here: int = 0                   # its size as it was saved here, all of its frames
    screen: np.ndarray | None = None        # its pixels as the screen has them
    lit: np.ndarray | None = None           # the same under the pointer

    def share(self, seconds):
        """How much of it is in, from 0 to 1."""
        times, sizes = zip(*self.marks)
        return float(np.interp(seconds, times, sizes)) / self.size

    def rows(self, seconds):
        return self.gif.rows_at(self.share(seconds))

    @property
    def passes(self):
        """How many rows are out after each of four parts of it: its passes, or its quarters."""
        height = len(self.gif.rows)
        if not self.is_interlaced:
            return [height * quarter // 4 for quarter in (1, 2, 3, 4)]
        return np.cumsum([len(range(first, height, step)) for first, step, _ in PASSES]).tolist()


class Site:
    """The document laid out, and its files in the order they are asked for."""

    def __init__(self, bytes_per_second, connect, dithered):
        self.document = Document((FOLDER / "page.html").read_text(encoding="utf-8"), PAGE[0])
        self.dithered = dithered
        with open(FOLDER / "served.csv", encoding="utf-8", newline="") as file:
            self.record = {line["name"]: line for line in csv.DictReader(file)}
        sizes = [int(line["bytes"]) for line in self.record.values()]
        pictures = {each.name: each for each in self.document.pictures}
        self.files = {name: File(name, size, marks, self.record[name]["interlaced"] == "1", pictures.get(name))
                      for name, size, marks in zip(self.record, sizes, transfers(sizes, bytes_per_second, connect))}
        self.total, self.ends = sum(sizes), max(file.marks[-1][0] for file in self.files.values())

        self.pictures = [file for file in self.files.values() if file.picture]
        for file in self.pictures:
            if file.name not in ("fastbreak", "counter"):
                line = self.record[file.name]
                size = file.picture.width, file.picture.height
                self.save(file, art.picture(file.name, size, line["label"], f"#{line['ink']}" if line["ink"] else art.YELLOW))
        ball = self.files["fastbreak"]
        frames = [art.bouncing(index) for index in range(art.FRAMES)]
        self.save(ball, frames[0])
        bounce = [saved(frame, False) for frame in frames]
        ball.here = sum(len(gif.data) for gif in bounce)
        self.bounce = [self.seen(gif.pixels, ball.picture) for gif in bounce]
        self.count(0)
        tile = art.sky()
        self.sky = on_screen(np.tile(tile, (PAGE[1] // art.TILE + 1, PAGE[0] // art.TILE + 1, 1))[:PAGE[1], :PAGE[0], :3], dithered)

    def count(self, visit):
        """The counter's picture is made anew for whoever comes."""
        self.visit = visit
        self.save(self.files["counter"], art.odometer(f"{FIRST_VISITOR + visit:07}"))

    def seen(self, pixels, at):
        return np.dstack([on_screen(pixels[..., :3], self.dithered, at.x, at.y), pixels[..., 3]])

    def save(self, file, drawing):
        file.drawing, file.gif = drawing, saved(drawing, file.is_interlaced)
        file.here = len(file.gif.data)
        file.screen = self.seen(file.gif.pixels, file.picture)
        if file.picture.href:
            bright = drawing.copy()
            bright[..., :3] = np.minimum(bright[..., :3] * 1.45 + 12, 255)
            there = drawing[..., 3] >= 128
            wide = np.pad(there, 1)
            near = np.logical_or.reduce([np.roll(wide, (down, across), (0, 1)) for down in (-1, 0, 1) for across in (-1, 0, 1)])[1:-1, 1:-1]
            near[:12] = False                   # its name stays as it is
            bright[near & ~there] = 255, 255, 51, 255
            file.lit = self.seen(saved(bright, False).pixels, file.picture)

    def off(self):
        """How far each picture stands from where the page's own had it, the farther of the two ways."""
        return [max(abs(file.picture.x - int(self.record[file.name]["x"])), abs(file.picture.y - int(self.record[file.name]["y"])))
                for file in self.pictures if self.record[file.name]["label"] or file.name in ("jamlogo", "fastbreak")]
