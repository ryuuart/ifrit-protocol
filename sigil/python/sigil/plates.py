"""Plates: a sketch's still kept beside it, and checked against.

A plate is two files named after the sketch: a ``.txt`` transcript of the
frame (the composition and every drawing operation of each surface it
reads) and a ``.png`` of its pixels. The transcript says *what* changed
when a sketch drifts; the image says whether it shows. How many lines a
shader is written in is no drift: the transcript says it for whoever reads
one, and it is left out of the comparison, since a comment is a line too.
What a program draws is told by the image.

A sketch with no plate is reported missing, which fails the check, until
one is recorded with ``update``.

A frame the reference rasteriser can draw has the same pixels on every
machine and is compared exactly. A frame that needs a graphics device is
compared within a tolerance, since devices round differently, and is
skipped on a machine with no device.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from . import io, loader
from ._native import Image, compare_images
from ._reports import told
from .session import Session, has_device

__all__ = ["Result", "capture", "check", "TOLERANCE"]

#: How far a device frame may sit from its plate: the largest difference
#: of any channel on any pixel that is not an edge, and the mean over them.
TOLERANCE = {"max": 48, "mean": 3.0}


@dataclass
class Result:
    name: str
    #: match, missing, new, updated, changed, skipped or failed.
    status: str
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status in ("match", "new", "updated", "skipped")


def capture(path: str | os.PathLike) -> tuple[str, Image | None, bool]:
    """A sketch's still: its transcript, its image, and whether the image came from a device.

    The image is ``None`` when the frame needs a device and the machine has none.
    """
    session = Session(loader.load(path))
    frame = session.run_to(session.settings.capture_at)
    if frame.needs_device and not has_device():
        return frame.transcript(), None, True
    return frame.transcript(), frame.render("auto"), frame.needs_device


def check(paths, directory: str | os.PathLike | None = None, update: bool = False) -> list[Result]:
    """Compares each sketch's still with its plate.

    A sketch with no plate is ``missing``. With ``update`` a missing plate
    is written and one that differs is replaced. Plates live in
    ``directory``, or in a ``plates`` folder beside each sketch.
    """
    results = []
    for path in _sketches(paths):
        name = os.path.splitext(os.path.basename(path))[0]
        folder = os.fspath(directory) if directory else os.path.join(os.path.dirname(os.path.abspath(path)), "plates")
        try:
            results.append(_check(path, name, folder, update))
        except Exception as problem:
            results.append(Result(name, "failed", told(problem)))
    return results


def _sketches(paths) -> list[str]:
    found = []
    for path in paths:
        path = os.fspath(path)
        if os.path.isdir(path):
            found.extend(sorted(
                os.path.join(path, entry) for entry in os.listdir(path)
                if entry.endswith(".py") and not entry.startswith("_")))
        else:
            found.append(path)
    return found


def _check(path: str, name: str, folder: str, update: bool) -> Result:
    transcript, image, on_device = capture(path)
    text_plate = os.path.join(folder, name + ".txt")
    image_plate = os.path.join(folder, name + ".png")
    actual = os.path.join(folder, name + ".actual.png")

    def write(status: str) -> Result:
        os.makedirs(folder, exist_ok=True)
        with open(text_plate, "w", encoding="utf-8", newline="\n") as file:
            file.write(transcript)
        if image is not None:
            io.save(image, image_plate)
        if os.path.exists(actual):
            os.remove(actual)
        return Result(name, status)

    def missing() -> Result:
        if update:
            return write("new")
        return Result(name, "missing", f"no plate in {folder}; record one with --update")

    if not os.path.exists(text_plate):
        return missing()
    with open(text_plate, encoding="utf-8") as file:
        differences = _text_difference(file.read(), transcript)
    if image is None:
        if differences:
            return write("updated") if update else Result(name, "changed", differences)
        return Result(name, "skipped", "the frame needs a graphics device and this machine has none")
    if not os.path.exists(image_plate):
        return missing()
    report = compare_images(io.image(image_plate), image)
    pixels = _pixel_difference(report, on_device)
    if not differences and not pixels:
        if os.path.exists(actual):
            os.remove(actual)
        return Result(name, "match")
    if update:
        return write("updated")
    io.save(image, actual)
    return Result(name, "changed", "; ".join(part for part in (differences, pixels) if part))


#: How long the program of a shader is, on the line a transcript has for one.
_LENGTH = re.compile(r"^(\s*shader) of \d+ lines")


def _text_difference(plate: str, transcript: str) -> str:
    if plate == transcript:
        return ""
    before, after = plate.splitlines(), transcript.splitlines()
    for number, (old, new) in enumerate(zip(before, after), start=1):
        if _LENGTH.sub(r"\1", old) != _LENGTH.sub(r"\1", new):
            return f"transcript line {number}: plate has '{old.strip()}', sketch drew '{new.strip()}'"
    if len(before) != len(after):
        return f"transcript has {len(after)} lines where the plate has {len(before)}"
    return ""


def _pixel_difference(report: dict, on_device: bool) -> str:
    if report["identical"]:
        return ""
    content, clear = report["content"], report["clear"]
    if on_device:
        within = (content["max"] <= TOLERANCE["max"] and content["mean"] <= TOLERANCE["mean"]
                  and clear["max"] <= TOLERANCE["max"])
        if within:
            return ""
    differing = content["differing"] + clear["differing"] + report["graze"]["differing"]
    worst = max(content["max"], clear["max"], report["graze"]["max"])
    return f"{differing} pixels differ from the plate, the furthest by {worst} of 255"
