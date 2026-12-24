"""One picture put through four encoders and straight back, with the bytes each one took.

Every picture on the sheet but the first is decoded from encoded bytes, so
it shows what they hold and not what went in: a smooth ramp and hard edges
are what the lossy codecs disagree about. Under them the PNG is written to
a file, read back and shown at three quarters of its size. PNG is encoded
by the package, WebP and JPEG by Pillow.

EDIT THESE FIRST
  draw_source() — the picture that is encoded.
  LOSSY — the quality the two lossy figures ask for, from 0 to 100.
"""

import io
import tempfile
from pathlib import Path

import sigil
from sigil import Gradient, Graphics, kit, sketch
from sigil.elements import Tree, box, image, row, rule, text
from sigil.io import image as decode, to_pil

SIDE, LOSSY = 176, 24
PAPER, PUPIL = (0.98, 0.97, 0.94), (0.05, 0.05, 0.08)

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_size=11, line_height=1.18),
    rule(".stage", padding="34px 40px 24px"),
    rule(".header.ruled", padding_bottom=13, margin_bottom=12, gap=7),
    rule(".footer.ruled", padding_top=12),
    rule(".content", gap=30),
    rule(".comparison", gap=18),
    rule(".well", align_items="center", justify_content="center"),
    rule(".readout", letter_spacing=0.5, color=kit.PALETTE.figure),
]


def draw_source() -> sigil.Image:
    """A smooth ramp under fine rules and a hard-edged eye."""
    drawing = Graphics(SIDE, SIDE)
    drawing.clear(Gradient.linear(0, 0, SIDE, SIDE, [((0.10, 0.16, 0.30), 0), ((0.92, 0.62, 0.30), 1)]))
    drawing.no_stroke()
    drawing.fill(PAPER)
    for index in range(9):
        drawing.rect(14, 18 + index * 8, index * 15 % 120, 2.5)
    for color, share in ((PUPIL, 0.22), (PAPER, 0.11)):
        drawing.fill(color)
        drawing.circle(SIDE * 0.62, SIDE * 0.64, SIDE * share)
    return sigil.render_cpu(drawing.finish(), SIDE, SIDE)


def encode(picture: sigil.Image, form: str, quality: int = 100) -> bytes:
    """A picture's bytes in a format. PNG ignores the quality, and WebP at 100 is lossless."""
    if form == "PNG":
        return picture.to_png()
    encoded = io.BytesIO()
    to_pil(picture).convert("RGB").save(encoded, form, quality=quality, lossless=quality == 100, optimize=True)
    return encoded.getvalue()


def shown(picture: sigil.Image, label: str, code: str, caption: str):
    return kit.figure(kit.well(image(picture), height=190), label=label, code=code, caption=caption)


def encoded(picture: sigil.Image, form: str, code: str, quality: int = 100):
    """What a format's bytes hold, over how many there are."""
    data = encode(picture, form, quality)
    return shown(decode(data), form, code, f"{len(data)} bytes")


@sketch(size=(1100, 700), capture_at=0.05)
class EncodeWrite:
    def setup(self):
        source = draw_source()
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "plate.png")
            data = encode(source, "PNG")
            wrote = file.write_bytes(data) == len(data)
            read = decode(file)

        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET, font_family="SF Pro Text, system-ui")
        self.tree.render(kit.stage(
            kit.comparison(
                shown(source, "SOURCE", f"{SIDE} × {SIDE} · RGBA8",
                      "Fine rules, a smooth ramp and a hard circular edge."),
                encoded(source, "PNG", "Lossless"),
                encoded(source, "WEBP", "quality = 100 · lossless"),
                encoded(source, "WEBP", f"quality = {LOSSY} · lossy", LOSSY),
                encoded(source, "JPEG", f"quality = {LOSSY} · lossy", LOSSY),
            ),
            kit.section(
                "FROM PIXELS TO A FILE",
                row(
                    kit.well(image(read, width=132, height=132), width=150, height=150),
                    box(
                        text("WRITE THE ENCODED BYTES", classes="label"),
                        text("Image.to_png → Path.write_bytes → sigil.io.image", classes="readout"),
                        text(file.name, classes="caption"),
                        text("The file is read back from the same path. Encoding chooses the representation; the "
                             "path chooses its destination."),
                        width=390, gap=12,
                    ),
                    kit.well(
                        text("READ AFTER WRITE", classes="label"),
                        text(f"write {wrote}\nread back {read == source} · {read.width}×{read.height}".lower(),
                             classes="readout"),
                        text("Each read decodes the file as it then stands."),
                        place="start", width=424, height=150, padding=20, gap=16,
                    ),
                    gap=28,
                ),
                gap=30,
            ),
            title="What the encoder keeps",
            subtitle="One source, four decoded results. Compare the fine edges before reading the byte counts.",
            footer="PNG ignores quality. WebP at 100 selects its lossless codec; "
                   "lower values select lossy compression.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
