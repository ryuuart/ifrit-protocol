"""One beat of the film put in the stores that hold frames without being a film: a GIF, a sheet of equal cells, a packed sheet, and the JSON beside each.

The packed sheet is as a packer leaves one. What is clear round a picture is cut away, some are turned a quarter so that they fit, and the JSON says for
each where it lies, whether it was turned, and where on the whole picture it was.
"""

import json
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image as Pillow

from sigil import Image
from sigil.io import image as picture, to_array

from .films import FRAMES, dial, kept, shot

CELL = 192, 144                                 # the pixels of one picture in a sheet
COLUMNS, ROWS = 6, 4
HELD_AT = 0, 4, 6, 8, 10, 15, 17, 19, 21        # which frames of the beat the GIF has, each held until the next: long where the wing turns, short where it flies
GLIDING = 4                                     # pictures of a second run, of the insect gliding with its wings all but still
TURNED = 3                                      # every so many pictures one is turned a quarter


def begins() -> list[int]:
    """When each picture of the GIF begins, and when the last ends, in milliseconds. A GIF counts in hundredths of a second."""
    return [round(100 * frame / FRAMES) * 10 for frame in (*HELD_AT, FRAMES)]


def _pixels(image: Image) -> np.ndarray:
    return np.array(to_array(image), dtype=np.uint8)


def _packed(pictures: dict[str, np.ndarray]) -> tuple[np.ndarray, dict]:
    """Pictures cut to what is seen of each and laid on shelves, tallest first, with what a packer says of them."""
    cut = {}
    for name, pixels in pictures.items():
        rows, columns = np.nonzero(pixels[..., 3].any(1))[0], np.nonzero(pixels[..., 3].any(0))[0]
        cut[name] = columns[0], rows[0], pixels[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    turned = {name for place, name in enumerate(pictures) if place % TURNED == 1}
    laid = {name: np.rot90(part, -1) if name in turned else part for name, (_, _, part) in cut.items()}
    wide, gap = 1024, 2
    x = y = shelf = 0
    places = {}
    for name in sorted(laid, key=lambda name: -laid[name].shape[0]):
        high, across = laid[name].shape[:2]
        if x + across > wide:
            x, y, shelf = 0, y + shelf + gap, 0
        places[name] = x, y
        x, shelf = x + across + gap, max(shelf, high)
    sheet, frames = np.zeros((y + shelf, wide, 4), np.uint8), {}
    for name, (left, top, part) in cut.items():
        x, y = places[name]
        lies = laid[name]
        sheet[y:y + lies.shape[0], x:x + lies.shape[1]] = lies
        high, across = part.shape[:2]
        whole_high, whole_wide = pictures[name].shape[:2]
        frames[f"{name}.png"] = {
            "frame": {"x": int(x), "y": int(y), "w": int(across), "h": int(high)}, "rotated": name in turned, "trimmed": True,
            "spriteSourceSize": {"x": int(left), "y": int(top), "w": int(across), "h": int(high)}, "sourceSize": {"w": int(whole_wide), "h": int(whole_high)}}
    return sheet, {"frames": frames, "meta": {"app": "written by the sketch as TexturePacker's hash", "image": "packed.png", "size": {"w": wide, "h": sheet.shape[0]}, "scale": "1"}}


def _tagged() -> dict:
    """What Aseprite says beside a sheet: a place for each picture, how long it is held, and tags, each with a direction."""
    width, height = CELL
    frames = [{"filename": f"darter {place}.aseprite", "frame": {"x": place % COLUMNS * width, "y": place // COLUMNS * height, "w": width, "h": height}, "rotated": False, "trimmed": False,
               "spriteSourceSize": {"x": 0, "y": 0, "w": width, "h": height}, "sourceSize": {"w": width, "h": height},
               "duration": 125 if place % (FRAMES // 2) == 0 else 40} for place in range(FRAMES)]
    tags = [{"name": "beat", "from": 0, "to": FRAMES - 1, "direction": "forward"}, {"name": "back", "from": 0, "to": FRAMES - 1, "direction": "reverse"},
            {"name": "to and fro", "from": 0, "to": FRAMES // 2, "direction": "pingpong"}]
    return {"frames": frames, "meta": {"app": "written by the sketch as Aseprite's array", "size": {"w": COLUMNS * width, "h": ROWS * height}, "frameTags": tags}}


@cache
def stores() -> dict[str, Path]:
    """The files, made where any of them is missing: the GIF, the sheet, the packed sheet and the JSON of the two."""
    made = "darter.py", "stored.py", shot, dial
    files = {name: kept(name, *made) for name in ("held.gif", "sheet.png", "packed.png", "packed.json", "tagged.json")}
    if all(path.exists() for path in files.values()):
        return files
    beat, bare = ([_pixels(frame) for frame in shot(FRAMES, FRAMES, CELL, dialled=dialled)] for dialled in (True, False))
    glide = [_pixels(frame) for frame in shot(GLIDING, GLIDING, CELL, effort=0.10, dialled=False)]
    ground = [Pillow.alpha_composite(Pillow.new("RGBA", CELL, "#0c0c0b"), Pillow.fromarray(beat[at])).convert("RGB") for at in HELD_AT]
    starts = begins()
    ground[0].save(files["held.gif"], save_all=True, append_images=ground[1:], duration=[after - before for before, after in zip(starts, starts[1:])], loop=0)
    rows = [np.concatenate(beat[row * COLUMNS:(row + 1) * COLUMNS], 1) for row in range(ROWS)]
    Pillow.fromarray(np.concatenate(rows)).save(files["sheet.png"])
    sheet, said = _packed({f"beat_{place + 1:02d}": pixels for place, pixels in enumerate(bare)} | {f"glide_{place + 1:02d}": pixels for place, pixels in enumerate(glide)})
    Pillow.fromarray(sheet).save(files["packed.png"])
    files["packed.json"].write_text(json.dumps(said, indent=1), encoding="utf-8")
    files["tagged.json"].write_text(json.dumps(_tagged(), indent=1), encoding="utf-8")
    return files


def opened(name: str) -> Image:
    return picture(stores()[name])
