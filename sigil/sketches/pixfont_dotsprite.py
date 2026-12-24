"""Letters of whole pixels and one white dot, each drawn into a few pixels once and shown many ways.

Text drawn at one pixel a unit with no smoothing is a mask: every pixel is
the letter's or it is not. The upper row draws one word into pixels at
three sizes, shows it as it is and three times as large, and lays a darker
copy under it. The lower row counts upward in letters kept as such masks,
set close and set wide, and stamps one soft-edged dot in three colours and
small along a line.

EDIT THESE FIRST
  SIZES — how tall the word is drawn into pixels. The smaller, the fewer pixels are left for the hole of its "e".
  LIT   — the colour the masks are shown in.
  TINTS — the colours the white dot is stamped in.
"""

from sigil import Graphics, Image, io, kit, render_cpu, sketch
from sigil import text as typesetting
from sigil.elements import canvas, row, rule, text
from sigil.signals import computed, signal

SIZES = 9, 12, 16
LIT = 0.62, 0.98, 0.72
SHADE = tuple(channel / 4 for channel in LIT)
TINTS = [(1, 1, 1), LIT, (1, 0.55, 0.35)]
LETTERS = dict(font_family="'Helvetica Neue', Helvetica, Arial, sans-serif", font_size=16)

# The title is in the interface face's cut for 20 units, which is wider than the one for the title's own size.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".header", gap=9),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=11),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content", gap=26),
    rule(".comparison", gap=24),
    rule(".figure", gap=7),
    rule(".well", height=190, padding=20, background="#0e110f", align_items="flex-start"),
    rule(".size", width=15, font_size=12, font_family=kit.MONO, color=kit.PALETTE.ash, text_align="right"),
]


def drawn(words: str, font_size: int, font_family: str = kit.MONO) -> Image:
    """The words in white, 4 pixels from the left and standing on row ``font_size``, each pixel theirs or not."""
    graphics = Graphics(len(words) * font_size + 8, 1.5 * font_size)
    graphics.fill("white")
    graphics.text_style(font_family=font_family, font_size=font_size, font_smooth="never")
    graphics.text(words, 4, font_size)
    return render_cpu(graphics.finish(), graphics.width, graphics.height)


def cropped(image: Image) -> Image:
    """The part of an image that shows."""
    pixels = io.to_array(image)
    down, across = pixels[..., 3].nonzero()
    return io.image(pixels[down.min():down.max() + 1, across.min():across.max() + 1])


def mask(image: Image, x: float = 0) -> Graphics:
    """An image as a mark whose pixels are squares at any size, its left edge ``x`` from the mark's place."""
    mark = Graphics(image.width, image.height)
    mark.image(image, x, image_rendering="pixelated")
    return mark


def shown(mark: Graphics, scale: int, *under):
    """A mask so many times as large, over a darker copy of it at each place given."""
    places, tints = [*under, (0, 0)], [SHADE] * len(under) + [LIT]
    return canvas(lambda graphics: graphics.instances(mark, places, scale=scale, tint=tints),
                  width=mark.width * scale, height=mark.height * scale)


def disc(pixels: int) -> Image:
    """A white disc with a soft edge, two pixels clear of the image's own."""
    graphics = Graphics(pixels, pixels)
    graphics.no_stroke()
    graphics.fill("white")
    graphics.circle(pixels / 2, pixels / 2, pixels - 4)
    return render_cpu(graphics.finish(), pixels, pixels)


def stamped(dot: Image):
    """The dot large in every tint, over a line of it small."""
    def draw(graphics):
        graphics.instances(dot, [(45 + 98 * index, 55) for index in range(3)], scale=90 / dot.width, tint=TINTS)
        graphics.instances(dot, [(7 + 38 * index, 123) for index in range(9)], scale=14 / dot.width, tint=[LIT] * 9)
    return draw


def example(label, code, caption, *content, **declared):
    return kit.figure(kit.well(*content, **declared), label=label, code=code, caption=caption)


@sketch(size=(1100, 840), capture_at=1.28, tags=("Typography/Lettering", "Media/Images"))
class PixfontDotsprite:
    def setup(self):
        self.count = signal(1100.0)
        # A letter is drawn into pixels once, and advances by whole pixels so that it always stands on them.
        self.letters = {letter: (mask(drawn(letter, **LETTERS), -4), round(typesetting.layout(letter, **LETTERS).width))
                        for letter in "0123456789px"}
        small, middle, large = (mask(cropped(drawn("3.eg", size))) for size in SIZES)

        return kit.stage(
            kit.section("01  FROM OUTLINE TO MASK", kit.comparison(
                example("CHOOSE THE BAKE SIZE", "9 / 12 / 16 px · shown at 2×",
                        "one run, three bake sizes, one present scale · at the smallest the counters hold "
                        "a pixel or two and barely open",
                        (row(text(str(size), classes="size"), shown(mark, 2), gap=10, align_items="center")
                         for size, mark in zip(SIZES, (small, middle, large)))),
                example("KEEP THE PIXELS SHARP", 'image_rendering="pixelated" · scale 1 and 3',
                        "the same 1-bit mask at 1× and at 3× · nearest sampling, so a bake stays a bake",
                        shown(large, 1), shown(large, 3), gap=18),
                example("ADD A SECOND PASS", "instances(mask, [(3, 3), (0, 0)], tint=)",
                        "one extra pass under the mask, offset in destination px and multiplied by a quarter · "
                        "one bake, two draws",
                        shown(large, 3), shown(large, 3, (3, 3)), gap=20),
            )),
            kit.section("02  REUSE THE BAKE", kit.comparison(
                example("A LIVE NUMBER", "one mask a letter · track 1 and 5",
                        "Digits, x-height and a descender share one baseline.\n"
                        "The live readout uses baked glyphs at two tracking widths.",
                        canvas(computed(lambda: self.readout(f"{self.count():04.0f}px")), width=456, height=150)),
                example("ONE WHITE STAMP, MANY TINTS", "instances(dot, places, scale=, tint=)",
                        "One antialiased white disc, baked once and tinted per point.\n"
                        "The transparent ring prevents square edges.",
                        stamped(disc(32))),
                gap=28,
            )),
            title="Bake once. Place on the pixel grid.",
            subtitle="A binary glyph mask, an integer enlargement and two ways to reuse a baked image.",
            footer="Aliased shaping already produces binary coverage. Font size chooses the pixels; "
                   "threshold cannot recover a closed counter.",
            ruled=True, stylesheet=STYLESHEET,
        )

    def readout(self, words):
        """The words in the kept letters at twice their size, set close and, under that, set wide."""
        def draw(graphics):
            graphics.scale(2)
            for y, tracking in ((-1, 1), (25, 5)):
                x = 0
                for letter in words:
                    mark, advance = self.letters[letter]
                    graphics.instances(mark, [(x, y)], tint=[LIT])
                    x += advance + tracking
        return draw

    def update(self):
        self.count.set(1100 + 111 * self.context.clock.time)
