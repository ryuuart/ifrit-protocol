"""The church as another program hands it on, its layers and passes in one file: what goes wrong with it, what the file says of itself, and what the page's own reader answers."""

from io import BytesIO

import numpy as np
from PIL import Image as Pillow

from sigil import io, kit
from sigil.elements import Element, box, text

from float_planes import exr
from float_planes.drawing import RED, pair
from float_planes.light import lit
from float_planes.rows import EMPTY, LAYER

SKY = np.array((0.60, 0.74, 0.92))      # what the empty window is laid over, as light
CLOSE = slice(66, 90), slice(282, 312)          # tracery at the left of the rose
GIVEN = (0.0, 0.5, 1.0, 4.0)            # what goes into every kind of file below


def _wrongs(planes: dict[str, np.ndarray]) -> Element:
    light = np.dstack([planes[f"{LAYER}Combined.{name}"] for name in "RGB"]).astype(np.float32) * 30
    cover, deep = planes[f"{LAYER}Combined.A"].astype(np.float32)[..., None], planes[f"{LAYER}Depth.Z"]
    facing = np.dstack([planes[f"{LAYER}Normal.{name}"] for name in "XYZ"])
    there = deep < EMPTY / 2
    shade = 1 - np.clip((deep - deep.min()) / (deep[there].max() - deep.min()), 0, 1)
    with np.errstate(over="ignore", invalid="ignore"):
        halves = np.cumsum(deep.astype(np.float16).astype(np.float32), axis=1)
        soft = (halves[:, 9:] - halves[:, :-9]) / 9
    share, much = (np.cumsum(np.pad(plane, ((0, 0), (9, 0))), axis=1) for plane in (there.astype(np.float32), np.where(there, deep, 0)))
    held = (much[:, 9:] - much[:, :-9]) / np.maximum(share[:, 9:] - share[:, :-9], 1)
    lost = np.where(np.isfinite(soft)[..., None], (1 - soft / 17)[..., None].clip(0, 1), np.array([int(RED[at:at + 2], 16) for at in (1, 3, 5)]) / 255)

    def grey(plane: np.ndarray) -> np.ndarray:
        return np.repeat(plane[..., None], 3, axis=2)

    return kit.comparison(
        pair("How far off nothing is", "depth / depth.max()", grey(1 - deep / deep.max()), grey(shade), f"Blender writes {EMPTY:,.0f} where a ray meets nothing, and every wall is as near as every other."),
        pair("Light already multiplied", "light + sky * (1 - cover)", lit(light * cover + SKY * (1 - cover))[CLOSE], lit(light + SKY * (1 - cover))[CLOSE], "Multiplied by its cover a second time, every edge of the stone gets a dark rim.", True),
        pair("A direction is not a colour", "facing / 2 + 0.5", lit(facing), facing / 2 + 0.5, "Taken for light, half of the ways to face are black, and what is left is on the wrong curve."),
        pair("Nothing, in halves", 'depth.astype("<f2")', lost, grey(1 - held / 17), "A half ends at 65,504, so an empty pane is infinitely far. Smoothed by a running sum, a row past its first pane is no number: red."),
        columns=4)


# ------------------------------------------------------------------ what the page's own reader answers

def _saved(picture_, form: str, **said) -> bytes:
    file = BytesIO()
    picture_.save(file, form, **said)
    return file.getvalue()


def _answered(source) -> str:
    try:
        return ", ".join(str(level) for level in io.to_array(io.image(source))[0, :, 0])
    except Exception as refusal:            # whatever it says no with is what is asked
        return f"no: {type(refusal).__name__}"


def answers() -> Element:
    """The same four amounts in every kind of file and of array, and what each comes to as an image."""
    numbers = np.array([GIVEN], np.float32)
    whole = np.round(numbers.clip(0, 1) * 65535).astype(np.uint16)
    turned = Pillow.new("L", (4, 2)).getexif()
    turned[274] = 6
    lying = io.image(_saved(Pillow.new("RGB", (4, 2)), "JPEG", exif=turned))
    rows = [("float32, as an array", _answered(numbers)), ("float32, in a TIFF", _answered(_saved(Pillow.fromarray(numbers), "TIFF"))),
            ("16 bits, in a PNG", _answered(_saved(Pillow.fromarray(whole), "PNG"))), ("16 bits, in a TIFF", _answered(_saved(Pillow.fromarray(whole), "TIFF"))),
            ("16 bits, as an array", _answered(whole)), ("true and false, as an array", _answered(numbers >= 1)),
            ("halves, in an OpenEXR", _answered(exr.write({name: numbers.astype(np.float16) for name in "RGB"}))),
            ("a JPEG on its side, 4 × 2", f"{lying.width} × {lying.height}")]
    return kit.figure(kit.table(rows, heads=("0, 0.5, 1 and 4 times white", "sigil.io.image answers")), label="What the page's own reader makes of them",
                      caption="An image is bytes along sRGB, so nothing here comes through past white. The files of this sheet are read by its own code and handed on as pictures.")


# ------------------------------------------------------------------ what the file says of itself

def header(file: bytes, planes: dict[str, np.ndarray]) -> list[Element]:
    """The file's own account of itself, its first bytes, and what each plane packs down to."""
    asked = exr.probe(file)
    kinds = {name: {"f": "float"}.get(kind.kind, "") and ("half" if kind.itemsize == 2 else "float") for name, kind in asked.channels.items()}
    facts = [("size", f"{asked.size[0]} × {asked.size[1]}"), ("layer", LAYER[:-1]), *((passed, ", ".join(f"{name.rsplit('.', 1)[1]} {kind}" for name, kind in kinds.items() if f".{passed}." in name)) for passed in ("Combined", "Depth", "Normal")),
             ("packed", f"{asked.packing}, {exr.PACKINGS[asked.packing][1]} rows together"), ("header ends at byte", f"{asked.end:,}"), ("bytes in the file", f"{len(file):,}")]
    lines = []
    for start in range(0, 80, 10):
        part = file[start:start + 10]
        lines.append(f"{start:04x}  {part.hex(' ')}  {''.join(chr(byte) if 32 <= byte < 127 else '·' for byte in part)}")
    bars = []
    for name in sorted(planes):
        sizes = {packing: len(exr.write({name: planes[name]}, packing)) for packing in exr.PACKINGS}
        bars.append((name.removeprefix(LAYER), "half" if planes[name].dtype == np.float16 else "float", f"{sizes['none'] // 1000:,}", *(f"{sizes[packing] / sizes['none']:.0%}" for packing in ("ZIPS", "ZIP"))))
    bits = [("76 2f 31 01", "an OpenEXR"), ("02", "version 2"), (f"{exr.LONG_NAMES:#x}", "names over 31 letters" if asked.version & exr.LONG_NAMES else "names over 31 letters: no")]
    return [
        kit.figure(kit.table(facts), label="What it says before a pixel is read", code="exr.probe(file)"),
        kit.figure(box(*(text(line, classes="code", white_space="pre", color=RED if at == 0 else None) for at, line in enumerate(lines)), gap=3), kit.table(bits), label="Its first bytes", caption="Every value has a name, a kind and a length, so what is not known can be stepped over."),
        kit.figure(kit.table(bars, heads=("plane", "", "kB", "ZIPS", "ZIP")), label="What each plane packs down to", caption="By one row, and by sixteen together. Light never repeats itself and packs worst; a cover of all or nothing packs to next to none."),
    ]


def section(planes: dict[str, np.ndarray]) -> list[Element]:
    file = exr.write(planes, "ZIP")
    read, _ = exr.read(file)
    first, second, third = header(file, read)
    return [_wrongs(read), kit.columns(first, second, third, answers(), spans=(3, 3, 3, 3))]
