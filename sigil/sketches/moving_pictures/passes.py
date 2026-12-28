"""What another program hands over for one shot, made here in the forms such programs write: numbered pictures with coverage, straight and multiplied, colour
and coverage each as a picture of its own, and how far every pixel goes, as four planes of numbers in one OpenEXR file.
"""

from functools import cache
from math import radians
from pathlib import Path
from struct import pack, unpack_from

import numpy as np

from sigil import Image, render, sketch
from sigil.io import image as picture, save as save_image, to_array
from sigil.world import Mesh, camera, material, model, scene, texture

from . import darter
from .films import FRAMES, WHOLE, dial, kept, shot

SIZE = 640, 360
EVERY = 6                                       # frames from one handed over to the next
REACH = 64                                      # pixels a frame that the ends of the ramp stand for
PLANES = "Vector.X", "Vector.Y", "Vector.Z", "Vector.W"         # to where a thing is in the next frame, across and up, and to where it was in the one before


def pixels(image: Image) -> np.ndarray:
    return np.array(to_array(image), dtype=np.uint8)


def motion(frame: float, step: float) -> tuple[np.ndarray, np.ndarray]:
    """How far what is seen at each pixel goes from one frame to another, in pixels right and down, and where there is anything.

    The scene is drawn once more with nothing lit. Each corner has its own way across the picture as its place on a ramp from black to red and from
    black to green, so that a colour is a distance, and what is in front is drawn in front. Eight bits hold it to half a pixel.
    """
    from_, to_ = darter.sheets(frame / FRAMES), darter.sheets((frame + step) / FRAMES)
    width, height = SIZE
    ways = np.zeros((256, 256, 4), np.uint8)
    ways[..., 0], ways[..., 1], ways[..., 3] = np.arange(256)[None], np.arange(256)[:, None], 255
    ramp = material(color_texture=texture(picture(ways), 256, 256), unlit=True, double_sided=True)
    things = []
    for before, after in zip(from_, to_):
        rows, columns = before.shape[:2]
        corner = np.arange(rows * columns).reshape(rows, columns)
        faces = np.stack([corner[:-1, :-1], corner[1:, :-1], corner[:-1, 1:], corner[:-1, 1:], corner[1:, :-1], corner[1:, 1:]], -1)
        gone = darter.seen(after.reshape(-1, 3), width, height) - darter.seen(before.reshape(-1, 3), width, height)
        places = np.clip(0.5 + gone / 2 / REACH, 0.004, 0.996)
        things.append(model(Mesh.triangles(before.reshape(-1, 3).tolist(), faces.ravel().tolist(), uvs=places.tolist()), material=ramp))

    @sketch(size=SIZE)
    def alone():
        return scene(*things, camera(darter.EYE, darter.TARGET, fov=radians(darter.VIEW)), tonemap="none", samples=1, width=width, height=height)

    drawn = pixels(render(alone)).astype(float)
    there = drawn[..., 3] > 127
    return np.where(there[..., None], (drawn[..., :2] / 255 - 0.5) * 2 * REACH, 0), there


def write_planes(path: Path, planes: dict[str, np.ndarray]) -> None:
    """Planes of numbers by name as an OpenEXR file of half floats, uncompressed: a header, where each row starts, and the rows."""
    names = sorted(planes)
    rows = np.stack([planes[name] for name in names], axis=1).astype("<f2")
    height, _, width = rows.shape
    window = pack("<4i", 0, 0, width - 1, height - 1)
    stated = [("channels", "chlist", b"".join(name.encode() + pack("<x4i", 1, 0, 1, 1) for name in names) + b"\0"), ("compression", "compression", b"\0"),
              ("dataWindow", "box2i", window), ("displayWindow", "box2i", window), ("lineOrder", "lineOrder", b"\0"), ("pixelAspectRatio", "float", pack("<f", 1)),
              ("screenWindowCenter", "v2f", pack("<2f", 0, 0)), ("screenWindowWidth", "float", pack("<f", 1))]
    header = pack("<2i", 20000630, 2) + b"".join(f"{name}\0{kind}\0".encode() + pack("<i", len(value)) + value for name, kind, value in stated) + b"\0"
    lines = [pack("<2i", y, row.nbytes) + row.tobytes() for y, row in enumerate(rows)]
    first = len(header) + 8 * height
    path.write_bytes(header + pack(f"<{height}q", *(first + y * len(lines[0]) for y in range(height))) + b"".join(lines))


def read_planes(path: Path) -> dict[str, np.ndarray]:
    """The planes of a file as ``write_planes`` makes one, by name."""
    file, stated, at = path.read_bytes(), {}, 8
    while file[at]:
        name, kind, _ = file[at:at + 64].split(b"\0", 2)
        at += len(name) + len(kind) + 2
        length, = unpack_from("<i", file, at)
        stated[name.decode()] = file[at + 4:at + 4 + length]
        at += 4 + length
    names, rest = [], stated["channels"]
    while rest[0]:
        name, rest = rest.split(b"\0", 1)
        names.append(name.decode())
        rest = rest[16:]
    left, top, right, bottom = unpack_from("<4i", stated["dataWindow"])
    width, height = right - left + 1, bottom - top + 1
    starts = unpack_from(f"<{height}q", file, at + 1)
    rows = np.stack([np.frombuffer(file, "<f2", len(names) * width, start + 8).reshape(-1, width) for start in starts], axis=1)
    return dict(zip(names, rows))


@cache
def handed_over() -> Path:
    """The folder of files, made where it is not there: ``darter.1001.png`` and on, each with its coverage, multiplied, and as a colour and a matte; and one ``.exr`` a frame."""
    folder = kept("handed_over", "darter.py", "passes.py", shot, dial)
    done = folder / "done"
    if not done.exists():
        folder.mkdir(parents=True, exist_ok=True)
        for number, frame in enumerate(shot(WHOLE, FRAMES, SIZE, dialled=False)):
            if number % EVERY and number != EVERY + 1:
                continue
            straight = pixels(frame)
            save_image(picture(straight), folder / f"darter.{1001 + number}.png")
            multiplied = straight.copy()
            multiplied[..., :3] = np.round(straight[..., :3] * (straight[..., 3:] / 255))
            save_image(picture(multiplied), folder / f"darter_multiplied.{1001 + number}.png")
            colour = straight.copy()
            colour[..., 3] = 255
            save_image(picture(colour), folder / f"darter_colour.{1001 + number}.png")
            matte = np.full_like(straight, 255)
            matte[..., :3] = straight[..., 3:]
            save_image(picture(matte), folder / f"darter_matte.{1001 + number}.png")
            (onward, _), (back, _) = motion(number, 1), motion(number, -1)
            # A picture of numbers has its first row at the top here, and its distances up and not down, as a camera's axes go.
            write_planes(folder / f"darter.{1001 + number}.exr", dict(zip(PLANES, (onward[..., 0], -onward[..., 1], back[..., 0], -back[..., 1]))))
        done.write_text("", encoding="utf-8")
    return folder
