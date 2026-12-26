"""An image that is not a picture: one OpenEXR file of four named planes, written here, read a line at a time, and put to use.

An OpenEXR file keeps numbers, not colours, and keeps them in planes that
have names. R here is radiance that comes to four times white, G is how
rough a surface is, B a mask and A how much covers. A red line goes down the
file as it is read. Every row lies in it as four runs, one a plane, in the
order of the alphabet, and the curve under each plane is the run the line is
at. Then the same file is looked at as a colour and worn as a material, and
its radiance is kept once in halves and once in bytes: with the exposure
taken down, only the halves have anything past white left to show.

EDIT THESE FIRST
  PEAK: how many times white the radiance is at its middle.
  planes(): the four fields, a number for each pixel.
  READING, STOPS: how many seconds the file takes to read, and how far down the exposure is taken after it.
"""

from math import sin, tau
from struct import pack, unpack_from

import numpy as np

from sigil import Graphics, Path, kit, sketch, use_time
from sigil.elements import canvas, image
from sigil.io import image as picture
from sigil.motion import keyframes
from sigil.signals import computed
from sigil.world import camera, material, plane

SIZE, PEAK = 192, 4.0
READING, STOPS, AROUND = 6.0, -2.0, 16.0  # seconds, stops, seconds until it all begins again
REST = 88  # the row the line comes back to, which goes through the band of B
INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule


def planes() -> dict[str, np.ndarray]:
    down, across = (np.mgrid[:SIZE, :SIZE] + 0.5) / SIZE
    radius = 2 * np.hypot(across - 0.5, down - 0.5)
    rough = 0.5 + 0.34 * np.sin(9.4 * across) * np.cos(7.1 * down) + 0.12 * np.sin(88 * (across + down))
    band = (down > 0.42) & (down < 0.5)
    return {
        "R": PEAK * np.exp(-3.4 * radius**2),
        "G": rough.clip(0, 1),
        "B": np.where(radius < 0.78, np.where(band, 0.25, 1.0), 0.0),
        "A": np.ones_like(radius),
    }


# ------------------------------------------------------------------- the file

def write(planes: dict[str, np.ndarray]) -> bytes:
    """The planes as an OpenEXR file of half floats, uncompressed: a header, where each row starts, and the rows."""
    names = sorted(planes)
    rows = np.stack([planes[name] for name in names], axis=1).astype("<f2")
    height, _, width = rows.shape
    window = pack("<4i", 0, 0, width - 1, height - 1)
    stated = [
        ("channels", "chlist", b"".join(name.encode() + pack("<x4i", 1, 0, 1, 1) for name in names) + b"\0"),
        ("compression", "compression", b"\0"), ("dataWindow", "box2i", window), ("displayWindow", "box2i", window),
        ("lineOrder", "lineOrder", b"\0"), ("pixelAspectRatio", "float", pack("<f", 1)),
        ("screenWindowCenter", "v2f", pack("<2f", 0, 0)), ("screenWindowWidth", "float", pack("<f", 1)),
    ]
    header = pack("<2i", 20000630, 2) + b"".join(
        f"{name}\0{kind}\0".encode() + pack("<i", len(value)) + value for name, kind, value in stated) + b"\0"
    lines = [pack("<2i", y, row.nbytes) + row.tobytes() for y, row in enumerate(rows)]
    first = len(header) + 8 * height
    return header + pack(f"<{height}q", *(first + y * len(lines[0]) for y in range(height))) + b"".join(lines)


def probe(file: bytes) -> tuple[dict[str, bytes], int]:
    """What the header states, each by its name, and the byte the header ends at. No pixel is looked at."""
    stated, at = {}, 8
    while file[at]:
        name, kind, _ = file[at:at + 64].split(b"\0", 2)
        at += len(name) + len(kind) + 2
        length, = unpack_from("<i", file, at)
        stated[name.decode()] = file[at + 4:at + 4 + length]
        at += 4 + length
    return stated, at + 1


def channels(stated: dict[str, bytes]) -> list[str]:
    names, rest = [], stated["channels"]
    while rest[0]:
        name, rest = rest.split(b"\0", 1)
        names.append(name.decode())
        rest = rest[16:]  # what kind of number it is, and how many pixels apart
    return names


def read(file: bytes) -> tuple[dict[str, np.ndarray], tuple[int, ...]]:
    """The planes of a file as `write` makes one, by name, and the byte each row starts at."""
    stated, at = probe(file)
    names, (left, top, right, bottom) = channels(stated), unpack_from("<4i", stated["dataWindow"])
    width, height = right - left + 1, bottom - top + 1
    starts = unpack_from(f"<{height}q", file, at)
    rows = [np.frombuffer(file, "<f2", len(names) * width, start + 8).reshape(-1, width) for start in starts]
    return dict(zip(names, np.stack(rows, axis=1))), starts


# ------------------------------------------------------------------ the sheet

def lit(light: np.ndarray) -> np.ndarray:
    """Light as a screen is given it: cut off at white, and along the curve of sRGB."""
    light = light.clip(0, 1)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)


def specimen(values: np.ndarray, arrived, line):
    """A plane as far as it has been read, and under it the row the line is at, measured against white."""
    shown = picture(values)

    def draw(pen: Graphics):
        left, foot, white = (pen.width - SIZE) / 2, pen.height - 22, 96 / PEAK
        y, rows = line(), arrived()
        if rows:
            pen.image(shown, left, 18, SIZE, rows, source_rect=(0, 0, SIZE, rows))
        pen.no_fill()
        pen.stroke(HAIR)
        pen.rect(left - 0.5, 17.5, SIZE + 1, SIZE + 1)
        for number in (0, PEAK):
            pen.line(left, foot - white * number, left + SIZE, foot - white * number)
        pen.stroke(GREY)
        pen.line(left, foot - white, left + SIZE, foot - white)
        heights = np.repeat(white * values[y], 2)
        run = [(left, foot), *zip(left + np.repeat(np.arange(SIZE + 1), 2)[1:-1], foot - heights), (left + SIZE, foot)]
        pen.no_stroke()
        pen.fill(INK)
        pen.polygon(run)
        with pen.layer(clip=Path.rect(left, 0, SIZE, foot - white)):
            pen.fill(RED)
            pen.polygon(run)
        pen.fill(RED)
        pen.rect(left - 12, 17.5 + y, SIZE + 24, 2)
        pen.fill(GREY)
        pen.text_style("Helvetica Neue", 11)
        for number in (0, 1, PEAK):
            pen.text(f"{number:.0f}", left - 12, foot - white * number + 4)

    return canvas(draw)


def run_of(values: dict[str, np.ndarray], starts, line):
    """One row as it lies in the file: 8 bytes for its number and its length, then a run for each plane, a bar for each half."""
    rows = picture(np.hstack(list(values.values())))

    def draw(pen: Graphics):
        byte = pen.width / (8 + 2 * rows.width)
        pen.no_stroke()
        pen.fill(RED)
        pen.rect(0, 0, 8 * byte, 30)
        pen.image(rows, 8 * byte, 0, pen.width - 8 * byte, 30,
                  source_rect=(0, line(), rows.width, 1), image_rendering="pixelated")
        pen.text_style("Helvetica Neue", 11)
        for place, name in enumerate(values):
            first = 8 + 2 * SIZE * place
            pen.fill(RED)
            pen.rect(first * byte, 30, 1, 12)
            pen.fill(GREY)
            pen.text(f"{name} from byte {starts[line()] + first:,}", first * byte + 6, 42)

    return canvas(draw, height=46)


@sketch(size=(1200, 1390), capture_at=11.0)
def float_planes():
    file = write(planes())
    stated, header = probe(file)
    values, starts = read(file)
    left, top, right, bottom = unpack_from("<4i", stated["dataWindow"])
    radiance = values["R"].astype(float)
    halves, stored = values["R"], (radiance.clip(0, 1) * 255).round().astype(np.uint8)
    middle = SIZE // 2
    kinds = ("whole, 32 bits", "half, 16 bits", "float, 32 bits")

    time = use_time()
    going = keyframes([(0, 0), (READING, SIZE - 1), (READING + 2, REST, "cubic-in-out")])
    exposing = keyframes([(READING + 2, 0), (READING + 4, STOPS, "cubic-in-out"), (AROUND - 3, STOPS), (AROUND - 1, 0, "cubic-in-out")])
    line = computed(lambda: int(going(time() % AROUND)))
    arrived = computed(lambda: SIZE if time() % AROUND >= READING else line() + 1)
    stops = computed(lambda: exposing(time() % AROUND))
    minus = "\N{MINUS SIGN}"

    def exposed(light: np.ndarray):
        def draw(pen: Graphics):
            pen.image(picture(lit(light * 2 ** stops())), (pen.width - SIZE) / 2, (pen.height - SIZE) / 2)
        return kit.well(canvas(draw), height=232, padding=0, place="stretch", dark=True)

    means = {
        "A": "How much each pixel covers: all of it.",
        "B": "A mask, with one band let down to a quarter.",
        "G": "How rough a surface is, scratches and all.",
        "R": "Radiance, and past one it goes on rising.",
    }
    rough = picture(values["G"])
    turn = computed(lambda: -0.22 + 0.3 * sin(tau * time() / 8))

    def slab(exposure=1.0, **made):
        body = plane(2, 2, rotation=(-0.37, 0, 0), material=material("#b9b4a8", roughness_texture=rough, **made))
        body.rotation.y = turn
        return kit.well(kit.studio(body, camera((0, 0, 6), fov="24deg"), reach=1.4, exposure=exposure),
                        height=232, padding=0, place="stretch", dark=exposure < 1)

    return kit.stage(
        kit.section(
            "Four planes, a row at a time",
            kit.comparison(
                kit.figure(kit.well(specimen(values[name], arrived, line), height=336, padding=0, place="stretch"),
                           label=f"{name}, to {values[name].max():.2f}", code=f'values["{name}"]', caption=means[name])
                for name in values),
            run_of(values, starts, line),
            note=computed(lambda: f"Row {line()} starts at byte {starts[line()]:,} with its number and its length, "
                                  "and the four runs of it lie end to end."), code="values, starts = read(file)"),
        kit.columns(
            kit.section(
                "A plane means what it is given to",
                kit.comparison(
                    kit.figure(kit.well(image(picture(lit(np.dstack([values[name] for name in "RGB"]))), width=SIZE, height=SIZE), height=232),
                               label="Three as a colour", code='np.dstack([R, G, B])', caption="R, G and B taken together, as light."),
                    kit.figure(slab(metallic=1), label="One as roughness", code="roughness_texture=G",
                               caption="One metal all over, dull where G is high."),
                    # A map is kept in bytes, so the radiance goes in as a share of its peak, and the peak as the strength.
                    kit.figure(slab(exposure=0.2, metallic_texture=picture(values["B"]), emissive="#ff3c10",
                                    emissive_texture=picture(lit(radiance / PEAK)), emissive_strength=8 * PEAK),
                               label="Each as its own", code=f"emissive_texture=R / {PEAK:g}", caption="R glows, G is rough, B is where it is metal.")),
            ),
            kit.section(
                "Asked before a pixel is read",
                kit.table([
                    ("size", f"{right - left + 1} × {bottom - top + 1}"), ("channels", ", ".join(channels(stated))),
                    ("a number", kinds[stated["channels"][2]]),
                    ("compression", ("none", "RLE", "ZIPS", "ZIP")[stated["compression"][0]]),
                    ("the header ends at", f"byte {header:,}"), ("the file ends at", f"byte {len(file):,}")]),
                kit.listing(*(f"{file[at:at + 12].hex(' ')}  {''.join(chr(byte) if 32 < byte < 127 else '.' for byte in file[at:at + 12])}"
                              for at in range(0, 60, 12)), font_size=11),
                code="probe(file)"),
            spans=(8, 4)),
        kit.columns(
            kit.section(
                "The store decides what is left past white",
                kit.comparison(
                    kit.figure(exposed(radiance), label="Kept in halves", code='R.astype("<f2")', caption="Taken down, the middle comes back."),
                    kit.figure(exposed(stored / 255), label="Kept in bytes", code="(255 * R.clip(0, 1)).round()",
                               caption="Taken down, a white disc is a grey disc."),
                    kit.figure(kit.well(kit.chart(
                        computed(lambda: {"halves": (2 ** stops() * radiance[middle]).clip(0, 1), "bytes": 2 ** stops() * stored[middle] / 255}),
                        marked="halves", names_at={"halves": 122, "bytes": 60}, y=(0, 1.1), y_ticks=(0, 0.5, 1), x_ticks=()),
                        height=232, padding=16, place="stretch"),
                        label="The middle row, as shown", code=computed(lambda: f"exposure {stops():.1f} stops".replace("-", minus)),
                        caption="As a share of white.")),
            ),
            kit.section(
                "R at the middle",
                kit.numeral(f"{halves[middle, middle]:.2f}", caption="times white, read back from the halves"),
                kit.table([("as it was made", f"{planes()['R'][middle, middle]:.4f}"), ("as a half", f"{halves[middle, middle]:.4f}"),
                           ("as a byte", f"{stored[middle, middle] / 255:.4f}")], marked=1)),
            spans=(8, 4)),
        title="An image is not always a picture",
        subtitle="An OpenEXR file keeps planes of numbers by name, and a number may be more than white.",
        footer="One part, and no layers named in it",
        stylesheet=kit.STYLESHEET,
    )
