"""The church as another program hands it on, its layers and passes in one file: what goes wrong with it, what the file says of itself, and what sigil.io.image answers."""

from io import BytesIO

import numpy as np
from PIL import Image as Pillow

from sigil import io, kit
from sigil.elements import Element, box, text

from float_planes import exr
from float_planes.drawing import RED, checkered, pair
from float_planes.light import lit
from float_planes.planes import EMPTY, LAYER, Planes, halved, together
from float_planes.taken import places

SKY = np.array((0.30, 0.40, 0.52))      # what the empty window is laid over, as light
NIGHT = np.array((0.004, 0.007, 0.016))         # and the same after dark
WINDOW = slice(40, 340), slice(118, 518)        # the wall with the window, at a quarter of the file's size
CLOSE = slice(66, 89), slice(282, 312)          # tracery at the left of the rose, at the same size
LANCETS = slice(1030, 1390), slice(860, 1340)    # the tall lights, at the file's own
GIVEN = (0.0, 0.5, 1.0, 4.0)            # what goes into every kind of file below


def _grey(plane: np.ndarray) -> np.ndarray:
    return np.repeat(np.clip(plane, 0, 1)[..., None], 3, axis=2)


def _nothing(deep: np.ndarray) -> tuple[Element, Element]:
    """A distance that is no distance, taken for one: as the scale of a picture, and in a sum."""
    there = deep < EMPTY / 2
    shade = 1.15 - deep / 16.5
    with np.errstate(over="ignore", invalid="ignore"):
        halves = np.cumsum(deep.astype(np.float16).astype(np.float32), axis=1)
        soft = np.pad((halves[:, 9:] - halves[:, :-9]) / 9, ((0, 0), (5, 4)), mode="edge")
    # Only what is there is summed, and divided by how many that were.
    share, much = (np.cumsum(np.pad(plane, ((0, 0), (5, 4)), mode="edge"), axis=1) for plane in (there.astype(np.float32), np.where(there, deep, 0)))
    held = (much[:, 9:] - much[:, :-9]) / np.maximum(share[:, 9:] - share[:, :-9], 1)
    lost = np.where(np.isfinite(soft)[..., None], _grey(1.15 - np.nan_to_num(soft) / 16.5), np.array([int(RED[at:at + 2], 16) for at in (1, 3, 5)]) / 255)
    return (pair("How far off nothing is", "depth / depth.max()", _grey(1 - deep / deep.max())[WINDOW], checkered(_grey(shade), ~there)[WINDOW],
                 f"Near is light. Blender writes {EMPTY:,.0f} where a ray meets nothing, and beside that every wall is as near as every other. The checker is nothing.", height=164),
            pair("Nothing, in halves", 'depth.astype("<f2")', lost[WINDOW], checkered(_grey(1.15 - held / 16.5), ~there)[WINDOW],
                 "A half ends at 65,504, so an empty pane is infinitely far. Smoothed by a running sum, a row past its first pane is no number: red.", height=164))


def _covered(planes: Planes) -> tuple[Element, Element]:
    """Light that was multiplied by its cover before it was filed: multiplied again, and divided by a cover of nothing."""
    light, cover = together(planes.read, "Combined").astype(np.float32), planes.read[LAYER + "Combined.A"].astype(np.float32)[..., None]
    near, over = halved(halved(light))[CLOSE] * 16, halved(halved(cover))[CLOSE]
    beams, open_ = light[LANCETS] * 3, cover[LANCETS]
    # An image keeps a colour and how much of it covers, so the light is divided by the cover, and where that is nothing no light can be said.
    kept = io.to_array(io.image(np.dstack([lit(beams / np.maximum(open_, 1e-6) * (open_ > 0)), open_]))) / 255
    straight = np.where(kept[..., :3] <= 0.04045, kept[..., :3] / 12.92, ((kept[..., :3] + 0.055) / 1.055) ** 2.4) * kept[..., 3:]
    return (pair("Light already multiplied", "light + sky * (1 - cover)", lit(near * over + SKY * (1 - over)), lit(near + SKY * (1 - over)),
                 "The file has light already multiplied by its cover. Multiplied a second time, every edge of the stone gets a dark rim.", True, 164),
            pair("Light with no cover", "io.image(light / cover, cover)", lit(straight + NIGHT * (1 - open_)), lit(beams + NIGHT * (1 - open_)),
                 "The sunbeams hang before the open panes: light, and no cover. An image keeps a colour and its cover, so there the beams are cut out.", height=164))


def _turned(planes: Planes) -> tuple[Element, Element]:
    """A direction taken for a colour, and one taken for a direction in a room that stands another way up."""
    facing, came = planes.facing[::2, ::2], together(planes.read, "Normal", "XYZ")[::4, ::4]
    way = np.array((0.5, 9.0, 7.0)) - places(planes.depth)[::2, ::2]
    far = (way * way).sum(axis=2)

    def under_a_lamp(directions: np.ndarray) -> np.ndarray:
        return lit(np.maximum((directions * way).sum(axis=2) / np.sqrt(far), 0)[..., None] / far[..., None] * 26 * np.array((1.0, 0.80, 0.58)))

    whole = slice(80, 470), slice(60, 580)
    return (pair("A direction is not a colour", "facing / 2 + 0.5", lit(facing)[whole], (facing / 2 + 0.5)[whole],
                 "Taken for light, half of the ways to face are black, and what is left is on the wrong curve.", height=164),
            pair("Up is another letter", "np.dstack([x, z, -y])", under_a_lamp(came)[whole], under_a_lamp(facing)[whole],
                 "A lamp hung under the vault. Blender's up is Z and ours is Y: with X, Y, Z as they come the far wall faces down and is black, and the floor stands up and faces you.", height=164))


def _wrongs(planes: Planes) -> Element:
    (far, halves), (twice, none), (colour, up) = _nothing(planes.read[LAYER + "Depth.Z"][::4, ::4]), _covered(planes), _turned(planes)
    return kit.comparison(far, twice, colour, halves, none, up, columns=3)


# ------------------------------------------------------------------ what sigil.io.image answers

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
    return kit.figure(kit.table(rows, heads=("0, 0.5, 1 and 4 times white", "sigil.io.image answers")), label="What sigil.io.image makes of them",
                      caption="An image is bytes along sRGB, so nothing here comes through past white. The OpenEXR of this sheet is read by the sheet's own code, exr.py.")


# ------------------------------------------------------------------ what the file says of itself

def header(file: bytes, planes: dict[str, np.ndarray]) -> list[Element]:
    """The file's own account of itself, its first bytes, and what each pass packs down to."""
    asked = exr.probe(file)
    kinds = {name: {"f": "float"}.get(kind.kind, "") and ("half" if kind.itemsize == 2 else "float") for name, kind in asked.channels.items()}
    facts = [("size", f"{asked.size[0]} × {asked.size[1]}"), ("layer", LAYER[:-1]), *((passed, ", ".join(f"{name.rsplit('.', 1)[1]} {kind}" for name, kind in kinds.items() if f".{passed}." in name)) for passed in ("Combined", "Environment", "Depth", "Normal")),
             ("packed", f"{asked.packing}, {exr.PACKINGS[asked.packing][1]} rows together"), ("header ends at byte", f"{asked.end:,}"), ("bytes in the file", f"{len(file):,}")]
    lines = []
    for start in range(0, 80, 10):
        part = file[start:start + 10]
        lines.append(f"{start:04x}  {part.hex(' ')}  {''.join(chr(byte) if 32 <= byte < 127 else '·' for byte in part)}")
    bars = []
    for told in ("Combined.RGB", "Combined.A", "Environment.RGB", "Depth.Z", "Normal.XYZ"):
        passed, channels = told.split(".")
        held = {name: planes[name] for name in (f"{LAYER}{passed}.{channel}" for channel in channels)}
        sizes = {packing: len(exr.write(held, packing)) for packing in exr.PACKINGS}
        bars.append((told, "half" if next(iter(held.values())).dtype == np.float16 else "float", f"{sizes['none'] // 1000:,}", *(f"{sizes[packing] / sizes['none']:.0%}" for packing in ("ZIPS", "ZIP"))))
    bits = [("76 2f 31 01", "an OpenEXR"), ("02", "version 2"), (f"{exr.LONG_NAMES:#x}", "names over 31 letters" if asked.version & exr.LONG_NAMES else "names over 31 letters: no")]
    return [
        kit.figure(kit.table(facts), label="What it says before a pixel is read", code="exr.probe(file)"),
        kit.figure(box(*(text(line, classes="code", white_space="pre", color=RED if at == 0 else None) for at, line in enumerate(lines)), gap=3), kit.table(bits), label="Its first bytes", caption="Every value has a name, a kind and a length, so what is not known can be stepped over."),
        kit.figure(kit.table(bars, heads=("plane", "", "kB", "ZIPS", "ZIP")), label="What each pass packs down to", caption="By one row, and by sixteen together. A cover of all or nothing packs to next to none. Here walls are flat and shafts straight, so a depth and a direction go by even steps and pack well; bent by a bump or a noise they would not. Light has the grain of all it fell on, and packs worst."),
    ]


def section(planes: Planes) -> list[Element]:
    first, second, third = header(exr.write(planes.read, "ZIP"), planes.read)
    return [_wrongs(planes), kit.columns(first, second, third, answers(), spans=(3, 3, 3, 3))]
