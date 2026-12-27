"""Words and figures stood in columns inside a line, by tabs: each kind of stop, and four things that are set with them."""

from paragraph_setting.measured import setting
from paragraph_setting.words import FACE, GREY, HAIR, INK, RIVERS
from sigil import Graphics, kit
from sigil.elements import Element, canvas
from sigil.text import TabStop, layout

# William Morris, Signs of Change, 1888.
CONTENTS = [("How we live and how\u00a0we\u00a0might\u00a0live", 1), ("Whigs, democrats, and socialists", 37), ("Feudal England", 55), ("The hopes of civilization", 84),
            ("The aims of art", 117), ("Useful work versus useless toil", 141), ("Dawn of a new epoch", 174)]
# What a copy on paper was sold at, by S. C. Cockerell's list of the books: pounds, shillings and pence.
PRICES = [("The Glittering Plain", 2, 2, 0), ("The Nature of Gothic", 1, 10, 0), ("King Florus", 0, 7, 6), ("Gothic Architecture", 0, 2, 6), ("Chaucer", 20, 0, 0)]
CODE = "def leaded(lines):\n\tfor line in lines:\n\t\tyield line, 2"


def ruled(words: str, measure: float, size: float, stops: list[TabStop], pitch: float, **style) -> Element:
    """Words over their stops: a ruler such as a typewriter has, and a hairline down from each mark on it."""
    made = layout(words, width=measure, font_size=size, font_family=FACE, line_height=f"{pitch}px", tab_stops=stops, **style)
    top = 20

    def draw(pen: Graphics):
        pen.stroke(GREY)
        pen.line(0, 12, measure, 12)
        for tick in range(0, int(measure) + 1, 10):
            pen.line(tick, 12, tick, 8 if tick % 50 else 5)
        pen.stroke(HAIR)
        for stop in stops:
            pen.line(stop.position, 14, stop.position, top + made.height)
        pen.stroke(INK)
        pen.stroke_width(1.6)
        for stop in stops:
            x = stop.position
            pen.line(x, 3, x, 11)
            reach = {"left": (0, 6), "right": (-6, 0), "center": (-4, 4), "decimal": (-4, 4)}[stop.align.split()[0]]
            pen.line(x + reach[0], 11, x + reach[1], 11)
        pen.no_stroke()
        pen.fill(INK)
        for stop in stops:
            if stop.align.startswith("decimal"):
                pen.circle(stop.position + 4, 6, 1.5)
        pen.fill(INK)
        pen.text(made, 0, top + made.baseline)
    return canvas(draw, width=measure + 2, height=top + made.height)


def kinds() -> Element:
    _, squared = setting(RIVERS, 173, 11.5, text_align="justify")
    counted = [("Characters", f"{len(RIVERS):,}"), ("Lines", f"{len(squared.lines)}"), ("Widest gap", f"{squared.widest:.2f}"), ("A space", f"{squared.natural:.3f}")]
    words, shown = "\n".join("\t".join(each) for each in counted), []
    for align, code, caption in (("left", '(110, "left")', "Starts at the stop."), ("center", '(110, "center")', "Has its middle there."),
                                 ("right", '(110, "right")', "Ends there."),
                                 ("decimal", '(110, "decimal")', "Has its first full stop there, or its end where it has none."),
                                 ("right", '(110, "right", " .")', "What leads up to it is set over and over.")):
        leader = " ." if " ." in code else ""
        shown.append(kit.figure(kit.well(ruled(words, 170, 14, [TabStop(110, align, leader)], 20), padding=12), code=code, caption=caption))
    return kit.section("Five stops", kit.comparison(shown, column_gap=12), code="tab_stops=[…]", minor=True)


def contents() -> Element:
    measure = 262
    words = "\n".join(f"{title.upper()}\t{page}" for title, page in CONTENTS)
    return kit.figure(kit.well(ruled(words, measure, 13.5, [TabStop(measure, "right", " .")], 18, font_variant_numeric="oldstyle-nums",
                                     text_indent="18px hanging each-line", letter_spacing="0.04em"), padding=12),
                      label="The contents of a book", code='[(262, "right", " .")]\ntext_indent="18px hanging each-line"',
                      caption="A title too long is turned over under itself. Nothing keeps a line clear of the figures, so the first is held to a shorter one by no-break spaces.")


def reckoning() -> Element:
    pence = sum(240 * pounds + 12 * shillings + each for _, pounds, shillings, each in PRICES)
    rows = [("", "£", "s.", "d."), *PRICES, ("One of each", pence // 240, pence // 12 % 20, pence % 12)]
    words = "\n".join("\t".join(map(str, each)) for each in rows)
    last = words.rindex("\n") + 1
    stops = [TabStop(position, "right") for position in (214, 256, 298)]
    return kit.figure(kit.well(ruled(words, 300, 14, stops, 18, font_variant_numeric="lining-nums tabular-nums",
                                     spans=[(last, len(words), dict(font_weight=700))]), padding=14),
                      label="A reckoning", code='[(214, "right"), (256, "right"), (298, "right")]',
                      caption="Three stops, and every figure ends at its own. The last line is added up.")


def figures() -> Element:
    rows = ["text_wrap\tlines\tragged\twidest"]
    for wrap in ("wrap", "pretty", "balance"):
        _, ragged = setting(RIVERS, 173, 11.5, text_wrap=wrap)
        _, squared = setting(RIVERS, 173, 11.5, text_wrap=wrap, text_align="justify")
        rows.append(f"{wrap}\t{len(ragged.lines)}\t{ragged.rag:.2f}\t{squared.widest:.1f}")
    return kit.figure(kit.well(ruled("\n".join(rows), 310, 14, [TabStop(130, "center"), TabStop(204, "decimal"), TabStop(280, "decimal")], 18,
                                     font_variant_numeric="lining-nums tabular-nums"), padding=14),
                      label="Figures of this sheet", code='[(130, "center"), (204, "decimal"),\n (280, "decimal")]',
                      caption="Of the passage in part three. A word at such a stop ends there.")


def code() -> Element:
    def shown(size: int | str) -> Element:
        made = layout(CODE, font_size=11.5, font_family=kit.MONO, line_height="18px", tab_size=size)

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(kit.PALETTE.rose)
            for glyph in made.glyphs:
                if CODE[glyph.character] == "\t":
                    pen.rect(glyph.x + 1, glyph.y - 7, glyph.advance - 2, 7)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
        return kit.figure(kit.well(canvas(draw, width=190, height=made.height), padding=12, place="start"), code=f"tab_size={size!r}".replace("'", '"'))
    return kit.section("Where no stop is stated", kit.comparison(map(shown, (2, 4, 8, "3em")), column_gap=12), minor=True,
                       note="Stops stand one after another, so many spaces apart, or as far as a length says. Rose is a tab.")


def section() -> Element:
    return kit.section("Columns inside a line", kinds(), kit.comparison(contents(), reckoning(), figures()), code(), index=9,
                       note="A tab goes on to the next stop, and the stop says what of the words after it stands there.")
