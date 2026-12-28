"""The picture as it is handed out, in bytes: what each format keeps of it, what that costs, and what is left after it has been saved again and again."""

import tempfile
from io import BytesIO
from pathlib import Path

import numpy as np

from sigil import Image, io, kit
from sigil.elements import Element, box, text

from float_planes.drawing import picture

QUALITY = 0.24                          # what the lossy ones are asked for
ENCODED = {"PNG": ("png", None), "WebP, whole": ("webp", 1.0), "WebP": ("webp", QUALITY), "AVIF": ("avif", QUALITY), "JPEG": ("jpeg", QUALITY)}
BY_A_TABLE = "PNG, by a table"
EDGE = slice(655, 687), slice(997, 1049)                    # a candle that is sharp, before stone that is not
SMOOTH = slice(20, 118), slice(806, 966)                    # a wall out of focus, with a beam of light across it
FOUND = {
    "A hard edge": "JPEG rings: fainter copies of the edge stand round the flame, as far as its square of 8 pixels goes. WebP and AVIF smear the flame, and keep the stone beside it clean. By a table the edge stays where it was, but one colour of the table does for the flames and for what the window throws on the floor, so the flame is pink.",
    "A smooth ramp": "JPEG breaks the ramp into squares of 8 pixels, each of nearly one level. WebP breaks it too, into fainter ones. AVIF keeps it nearly smooth. By a table it goes down in steps, each with an outline.",
    "What is lost": "WebP, AVIF and JPEG let go of what is finest first: the grain of the floor, and every edge. A table is off by whole surfaces, since every pixel is given one of its colours. An even grey is nothing lost.",
}
TABLED = 64                             # how many colours the table has
STRETCH, TIMES = 6, 8
SAVES = 12


def _levels(shown: Image) -> np.ndarray:
    return io.to_array(shown)[..., :3].astype(np.float32) / 255


def _off(one: np.ndarray, other: np.ndarray) -> float:
    """How far two pictures are apart, in levels of 255: the root of the mean of the squares."""
    return float(np.sqrt(np.mean((one - other) ** 2)) * 255)


def _stretched(levels: np.ndarray, about: float) -> np.ndarray:
    """Light and dark alone, spread out about their middle."""
    return np.clip((levels.mean(axis=2, keepdims=True) - about) * STRETCH + 0.5, 0, 1).repeat(3, axis=2)


def _by_a_table(shown: Image) -> bytes:
    """A PNG that holds a list of colours, and for each pixel a number that says which. ``io.encode`` has no word for how many: Pillow has."""
    file = BytesIO()
    io.to_pil(shown).convert("RGB").quantize(TABLED).save(file, "PNG", optimize=True)
    return file.getvalue()


def section(print_: np.ndarray) -> list[Element]:
    source = io.image(np.round(print_ * 255).astype(np.uint8))
    before = _levels(source)
    about = float(np.median(before[SMOOTH].mean(axis=2)))
    columns = [("What goes in", before, f"{before.size:,} bytes", "three to a pixel")]
    written = {name: (io.encode(source, form, quality=quality), "takes no quality" if quality is None else f"quality={quality:g}")
               for name, (form, quality) in ENCODED.items()}
    for name, (data, asked) in (written | {BY_A_TABLE: (_by_a_table(source), f"{TABLED} colours")}).items():
        after = io.image(data)
        columns.append((name, _levels(after), f"{len(data):,} bytes", f'{asked}, {"nothing lost" if io.difference(source, after, channels="rgb").differing == 0 else f"off by {_off(before, _levels(after)):.1f} levels"}'))
    cells = []
    for name, *_ in [("",), *columns]:
        cells.append(text(name, classes="at_side"))
    for said, more, cut in (("A hard edge", "52 pixels by 32", lambda levels: levels[EDGE]), ("A smooth ramp", f"its contrast × {STRETCH}", lambda levels: _stretched(levels[SMOOTH], about)),
                            ("What is lost", f"× {TIMES}, over grey", lambda levels: np.clip((levels - before)[::2, ::2] * TIMES + 0.5, 0, 1))):
        cells.append(box(text(said, classes="at_side"), text(more, classes="at_side small"), classes="tight", align_self="center"))
        cells += [picture(cut(levels), 110, pixelated=said != "What is lost") for _, levels, *_ in columns]
        cells += [box(), text(FOUND[said], classes="found", grid_column="2 / -1", margin_bottom=8)]
    cells.append(box())
    cells += [box(text(much, classes="at_side"), text(asked, classes="at_side small"), classes="tight") for *_, much, asked in columns]
    return [box(*cells, display="grid", grid_template_columns="100px repeat(7, minmax(0, 1fr))", gap="8px 7px"), kit.columns(_curve(source, before), _again(before), _through_a_file(source), spans=(4, 5, 3))]


def _curve(source: Image, before: np.ndarray) -> Element:
    """How near each format comes for its bytes, over the qualities it can be asked for."""
    lines = {}
    for name, form in (("JPEG", "jpeg"), ("WebP", "webp"), ("AVIF", "avif")):
        found = []
        for quality in (0.05, 0.12, 0.24, 0.4, 0.6, 0.8, 0.92):
            data = io.encode(source, form, quality=quality)
            found.append((np.log10(len(data) / 1000), _off(before, _levels(io.image(data)))))
        lines[name] = found
    ticks = {np.log10(much): f"{much}k" for much in (5, 10, 30, 100)}
    return kit.figure(kit.well(kit.chart(lines, marked="JPEG", names_at={'JPEG': 1.62, 'WebP': 1.36, 'AVIF': 0.9}, y=(0, 6), y_ticks=(0, 2, 4, 6), x_ticks=ticks), height=190, padding=16, place="stretch"),
                      label="Levels off, against bytes", code="for quality in (0.05, … 0.92)", caption="Lower and farther left is better. Each line is one format, asked for less and for more; the same number asks for different things of each.")


def _again(before: np.ndarray) -> Element:
    """The picture saved over itself: as it stands, and with a few pixels cut off its corner between one save and the next."""
    lines, last = {}, {}
    for name, step in (("as it stands", 0), ("cut", 3)):
        levels, found = before[480:800, 700:1120], []
        now = io.image(levels)
        for k in range(1, SAVES + 1):
            if step:
                now = io.image(io.to_array(now)[step:, step:, :3])
            now = io.image(io.encode(now, "jpeg", quality=QUALITY))
            found.append((k, _off(levels[k * step:, k * step:], _levels(now))))
        lines[name], last[name] = found, _levels(now)
    top, left = 118, 188                  # a place in what is left, wherever its corner is now
    closes = [kit.figure(picture(shown[top - gone:top - gone + 56, left - gone:left - gone + 60], 142, pixelated=True), caption=said)
              for said, shown, gone in (("once", _levels(io.image(io.encode(io.image(before[480:800, 700:1120]), "jpeg", quality=QUALITY))), 0), (f"{SAVES} times, as it stands", last["as it stands"], 0),
                                        (f"{SAVES} times, cut between", last["cut"], 3 * SAVES))]
    return kit.figure(box(kit.well(kit.chart(lines, marked="cut", names_at={"as it stands": 8, "cut": 9.6}, y=(0, 18), x=(1, SAVES), y_ticks=(0, 5, 10, 15), x_ticks=(1, SAVES)), height=190, padding=16, place="stretch"), *closes, display="grid", grid_template_columns="1.7fr 1fr 1fr 1fr", gap=8),
                      label=f"Saved {SAVES} times as a JPEG", code=f'io.encode(image, "jpeg", quality={QUALITY:g})',
                      caption="Saved over itself it settles: the squares fall where they fell. With 3 pixels cut off between one save and the next they never do, and each loses more.")


def _through_a_file(source: Image) -> Element:
    """The picture written to a file and read again."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "church.png")
        io.save(source, path)
        length, read = path.stat().st_size, io.image(path)
        differing, same = io.difference(source, read).differing, path.read_bytes() == source.to_png()
    return kit.figure(picture(read, 142), kit.table([("bytes in the file", f"{length:,}"), ("read again", f"{read.width} × {read.height}"), ("pixels that differ", f"{differing}")]),
                      label="Through a file and back", code='io.save(image, "church.png")', caption=f"A name's ending picks the format. The bytes in it are {'those' if same else 'not those'} that image.to_png() answers.")
