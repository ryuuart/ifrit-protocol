"""A sheet of pictures as the tool that packed it describes it: each by its name, and the runs of them that move."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from sigil._checked import numbers
from sigil._native import Image

from .sheets import _inside

__all__ = ["Spritesheet"]


class Spritesheet:
    """The pictures of a sheet by name, and the runs of them that move, as the tool that packed it describes them.

    ``description`` is the JSON TexturePacker or Aseprite writes beside
    the image: its text, or what ``json.load`` made of it::

        hero = Spritesheet(io.image("hero.png"), Path("hero.json").read_text())
        canvas.image(hero.frame("walk", time * 12), 40, 40)

    ``frames`` is every picture by the name it has there, and
    ``animations`` every run of them by its own: the tags of an Aseprite
    file, played the way each says, or the ``animations`` TexturePacker
    writes for some engines. Where the description has neither, frames
    named alike up to a number at the end are a run, in the order of their
    numbers: ``walk_01.png`` and ``walk_02.png`` are ``"walk"``, and frames
    named by a number alone ``"all"``. A picture the tool turned or
    trimmed to fit the sheet is upright and whole again.
    """

    __slots__ = ("animations", "frames")

    #: Every picture of the sheet by its name.
    frames: dict[str, Image]
    #: The pictures of each run, in the order they are played.
    animations: dict[str, tuple[Image, ...]]

    def __init__(self, image: Image, description: str | bytes | Mapping[str, Any]):
        described = _described(description)
        meta = described.get("meta") or {}
        size = meta.get("size")
        if size and (size["w"], size["h"]) != (image.width, image.height):
            raise ValueError(f"the description is of a sheet of {size['w']} by {size['h']} pixels, and the image is "
                             f"{image.width} by {image.height}")
        entries = described["frames"]
        if isinstance(entries, Mapping):
            entries = [{"filename": name, **entry} for name, entry in entries.items()]
        pixels = memoryview(image.rgba8()).cast("I")
        names = [entry["filename"] for entry in entries]
        pictures = [_unpacked(image, pixels, entry) for entry in entries]
        self.frames = dict(zip(names, pictures))
        if meta.get("frameTags"):
            runs = {tag["name"]: _played(pictures[tag["from"]:tag["to"] + 1], tag) for tag in meta["frameTags"]}
        elif described.get("animations"):
            runs = {name: [self.frames[each] for each in run] for name, run in described["animations"].items()}
        else:
            runs = _numbered(names, pictures)
        self.animations = {name: tuple(run) for name, run in runs.items()}

    def frame(self, name: str, index: float = 0) -> Image:
        """The picture at ``index`` of the run called ``name``; one past the last goes round again.

        An index between two is the first of them, so a clock's time
        times the frames a second plays the run.
        """
        run = self.animations.get(name)
        if not run:
            raise ValueError(f"{name!r} is not a run of this sheet, which has {', '.join(self.animations) or 'none'}")
        numbers(index=index)
        return run[math.floor(index) % len(run)]


def _described(description: str | bytes | Mapping[str, Any]) -> Mapping[str, Any]:
    if isinstance(description, (str, bytes)):
        try:
            description = json.loads(description)
        except ValueError as problem:
            raise ValueError(f"a sheet is described by the text of its JSON file, read first, and this is none: "
                             f"{problem}") from None
    elif not isinstance(description, Mapping):
        raise TypeError(f"a sheet is described by the text of its JSON file or what json.load makes of it, "
                        f"not {description!r}")
    if not isinstance(description, Mapping) or not description.get("frames"):
        raise ValueError("a sheet's description has 'frames', as TexturePacker's and Aseprite's JSON do, "
                         "and this has none")
    return description


def _unpacked(image: Image, pixels: memoryview, entry: Mapping[str, Any]) -> Image:
    """One picture as it was before it was packed: ``pixels`` is the sheet's, a whole number to each."""
    x, y, width, height = (entry["frame"][side] for side in "xywh")
    if not entry.get("rotated"):
        _inside(image, x, y, width, height)
        rows = [pixels[start:start + width].tobytes()
                for start in range(y * image.width + x, (y + height) * image.width + x, image.width)]
    else:
        # It was turned a quarter clockwise, so its rows from the top are the sheet's columns from the right.
        _inside(image, x, y, height, width)
        corner = y * image.width + x
        rows = [pixels[corner + column:corner + column + width * image.width:image.width].tobytes()
                for column in range(height)]
        rows.reverse()
    if entry.get("trimmed"):
        left, top = entry["spriteSourceSize"]["x"], entry["spriteSourceSize"]["y"]
        across, down = entry["sourceSize"]["w"], entry["sourceSize"]["h"]
        clear = bytes(across * 4)
        rows = [clear] * top + [bytes(left * 4) + row + bytes((across - left - width) * 4) for row in rows]
        rows += [clear] * (down - len(rows))
        width, height = across, down
    return Image.from_rgba8(width, height, b"".join(rows))


def _played(run: list[Image], tag: Mapping[str, Any]) -> list[Image]:
    """The pictures of an Aseprite tag once through, in the direction it says."""
    direction = tag.get("direction", "forward")
    if direction not in ("forward", "reverse", "pingpong", "pingpong_reverse"):
        raise ValueError(f"the tag {tag['name']!r} is played {direction!r}, which is not a direction of Aseprite's")
    if direction.endswith("reverse"):
        run = run[::-1]
    # There and back, each end shown once.
    return run + run[-2:0:-1] if direction.startswith("pingpong") else run


def _numbered(names: Sequence[str], pictures: Sequence[Image]) -> dict[str, list[Image]]:
    """The pictures whose names are alike up to a number at the end, in the order of the numbers."""
    runs: dict[str, list[tuple[int, Image]]] = {}
    for name, picture in zip(names, pictures):
        stem, number = _NUMBERED.fullmatch(name).groups()
        runs.setdefault(stem or "all", []).append((int(number or -1), picture))
    return {stem: [picture for _, picture in sorted(run, key=lambda each: each[0])] for stem, run in runs.items()}


#: A frame's name: what it is called, its number and the ending of the file it was.
_NUMBERED = re.compile(r"(.*?)[-_/. ]*(\d*)(?:\.[A-Za-z]\w*)?", re.DOTALL)
