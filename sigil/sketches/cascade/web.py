"""The same article as a file of HTML and a file of CSS, on pages that the page engine lays out, and a timetable that is driven."""

from pathlib import Path

from sigil import Graphics, kit, page
from sigil.elements import Tree, rule

from .articles import article
from .tide import clock, curve, height, later, turns
from .voices import BOOK, RULES, series

HERE = Path(__file__).parent
CSS = (HERE / "book.css").read_text(encoding="utf-8")
CURVE = "<!-- the curve -->"
WIDE, HIGH = 325, 850

# The page over which the elements are laid: every ink of it red on white, so that the two are told apart where they part.
IN_RED = f""".article {{ --paper: #ffffff; --ink: {kit.PALETTE.warm}; --soft: {kit.PALETTE.warm}; --accent: {kit.PALETTE.warm}; --hair: {kit.PALETTE.warm}; }}
.own {{ color: {kit.PALETTE.warm}; }}"""
IN_INK = rule(".article", variables=dict.fromkeys(("ink", "soft", "accent", "hair"), "#141410") | {"paper": "#ffffff"})

# Each part of the article by its key on the tree, and by a selector on the page.
PARTS = {"eyebrow": ".eyebrow", "title": ".title", "lead": ".lead", "bar": ".bar", "figure": ".figure", "body": ".body", "follow": ".body + .body",
         "head": ".head", "list": ".list", "waters": ".waters", "quote": ".quote", "margin": ".margin", "remark": ".remark", "foot": ".foot"}


def markup() -> str:
    """The file of HTML with the day's figures in it, which are worked out and not written."""
    words = (HERE / "article.html").read_text(encoding="utf-8")
    cells = "".join(f"<span>{'High' if high else 'Low'}</span><span>{clock(hour)}</span><span>{height(hour):.1f} m</span>" for hour, high in turns(0, 24))
    return words.format(waters=cells, later=later())


def plain(*css: str) -> page.Page:
    """The two files as they are, with nothing where the curve goes."""
    made = page.Page.from_html(markup().replace(CURVE, '<div class="figure"></div>'), WIDE, HIGH)
    for sheet in (CSS, "html, body { height: 100%; }", *css):
        made.stylesheet(sheet)
    return made


def beside() -> tuple[Tree, page.Page]:
    """The elements in ink and the page in red, each the same article at the same size."""
    tree = Tree(WIDE, HIGH, stylesheet=RULES[series])
    tree.render(article(stylesheet=[*BOOK.rules, IN_INK], height="100%"))
    tree.lay_out()
    return tree, plain(IN_RED)


def apart(tree: Tree, shown: page.Page) -> list[tuple[str, float, float]]:
    """How far down each part begins, on the tree and on the page."""
    shown.update(0)
    return [(key, tree.bounds(key).y, shown.bounds(selector)[1]) for key, selector in PARTS.items()]


def beside_them(where: list[tuple[str, float, float]]):
    """At the height of each part, how much lower it begins on the tree than on the page."""
    def show(pen: Graphics):
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        for key, down, on_page in where:
            pen.no_stroke()
            pen.fill(kit.PALETTE.figure)
            pen.text(key, 0, down + 9)
            pen.text_align("right")
            pen.fill(kit.PALETTE.warm)
            pen.text(f"{down - on_page:+.1f}".replace("-", "−"), pen.width, down + 9)
            pen.text_align("left")
            if key == "eyebrow":
                pen.fill(kit.PALETTE.ash)
                pen.text("plain on the page", 0, down + 22)
    return show


def drawn_in(pen: Graphics) -> None:
    """The curve in a page, told its color and its type here: a drawing in a page begins in white and in type of its own."""
    pen.stroke("#b3261e")
    pen.fill("#b3261e")
    pen.text_style("Iowan Old Style, Georgia, serif")
    curve(pen)


def with_makers(room: Tree, wide: float, high: float) -> page.Page:
    """The article with two makers in its flow: the pen's curve where the markup leaves room for it, and the scene at its side.

    Markup has no place that a maker is put in, so the file is cut in two at its mark and the drawing stands between.
    """
    inside = markup().partition(">")[2].rpartition("</article>")[0]
    before, after = (page.html(each, display="contents") for each in inside.split(CURVE))
    made = page.Page(wide, high, stylesheet=CSS + """
.spread { display: grid; grid-template-columns: 325px 1fr; column-gap: 24px; height: 100%; }
.scene { overflow: hidden; }
.chain { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; padding-top: 14px; font: 12px/1.35 'Helvetica Neue', Arial, sans-serif; color: #66625a; }
.chain strong { display: block; color: #141410; font-size: 13px; }
.chain div { border-top: 1px solid #141410; padding-top: 6px; }
""")
    steps = (("The pen", "draws the face, once in ink, once as how smooth it is and once as how high."), ("The scene", "wears it on a body, among lamps."),
             ("The page", "lays the scene out as a picture beside its words."), ("The sheet", "shows the page, which paints no ground here."))
    made.render(page.div(
        page.article(before, page.canvas(drawn_in, classes="figure"), after, classes="article"),
        page.div(page.image(room, classes="scene", width=room.width, height=room.height),
                 page.div((page.div(page.strong(who), what) for who, what in steps), classes="chain")),
        classes="spread"))
    return made


# One document, driven.

TIMETABLE = """
body { margin: 0; color: #141410; font: 13px/1.4 'Iowan Old Style', Georgia, serif; font-variant-numeric: tabular-nums; }
.board { background: #f8f4ea; }
h3 { display: flex; justify-content: space-between; margin: 0; padding: 11px 14px; font-size: 15px; line-height: 18px; font-weight: 400; background: #141410; color: #f8f4ea; }
.row { display: grid; grid-template-columns: 52px 1fr auto; height: 36px; padding: 8px 14px; border-bottom: 1px solid #c9c2b2; }
.row strong { font-weight: 400; color: #6b675e; }
.row.hit { background: #b3261e; color: #f8f4ea; }
.row.hit strong { color: #f8f4ea; }
"""
SAILS = [(-1.6, "Pilot cutter out"), (-0.7, "Ferry to the island"), (0.3, "Coal barge in"), (1.2, "Ferry from the island"), (2.1, "Last over the bar")]


def sailings(day: int = 0) -> list[tuple[str, str, str]]:
    """What goes over the bar on a day, each by so many hours from the high water it goes on, with the water there is then."""
    return [(clock(hour + off), name, f"{height(hour + off):.1f} m") for hour, high in turns(24 * day, 24 * day + 24) if high for off, name in SAILS]


def document(day: int = 0, *, scrolled: float = 0, hit: int | None = None):
    rows = (page.div(page.span(at), page.span(name), page.strong(water), classes=f"row{' hit' if place == hit else ''}", key=place)
            for place, (at, name, water) in enumerate(sailings(day)))
    return page.div(page.h3(page.span(("Today", "Tomorrow")[day]), page.span("over the bar")), rows, classes="board", id="document", margin_top=-scrolled)


def laid_out(content, wide: float = 325, high: float = 236) -> page.Page:
    made = page.Page(wide, high, stylesheet=TIMETABLE)
    made.render(content)
    return made


def pressed(shown: page.Page, x: float, y: float) -> int | None:
    """Marks the row of a page that a point lies on, found by where the page has laid it out."""
    for place in range(shown.count(".row")):
        left, top, width, high = shown.bounds(f".row:nth-of-type({place + 1})")
        if left <= x < left + width and top <= y < top + high:
            shown.render(document(hit=place))
            return place
    return None
