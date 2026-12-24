"""A page of HTML and CSS standing in the sheet, a drawing standing in it, and one document driven four ways.

The panel is a page with no background, so the sheet and the shadow behind
it show between its cards, and the disc in one of them is a drawing in the
flow of the page. The four figures under it are pages given one document: as
it is, with other words and fills, moved up as a wheel would move it, and
pressed. A page has no script, no wheel and no button of its own, so the
sketch does those by describing the document again, and what each caption
ends with is read back from the page once it is laid out.

EDIT THESE FIRST
  panel(), PANEL: the panel and its CSS.
  document(), DOCUMENT: the document the four figures share.
  SCROLLED: how far down the third page is read, in units.
  PRESSED_AT: the point the fourth is pressed at; off the button it leaves no mark.
"""

from sigil import arrange, kit, page, sketch
from sigil.elements import box, image, row, rule, text

SCROLLED = 220
PRESSED_AT = 150, 203
ROWS = [f"row {number}" for number in range(1, 15)]

PANEL = """
body { margin: 0; font-family: system-ui, 'Helvetica Neue', sans-serif; }
.board { height: 100vh; padding: 22px; display: grid; gap: 14px;
         grid-template-columns: repeat(3, 1fr); grid-template-rows: auto 1fr 1fr; }
h1 { grid-column: 1 / -1; margin: 0; font-size: 30px; font-weight: 800; color: #7ee8ff; letter-spacing: -0.4px; }
h1 em { color: #b18cff; font-style: normal; }
.card { background: rgba(16, 20, 34, 0.82); border-radius: 14px; padding: 14px;
        border: 1px solid rgba(126, 232, 255, 0.25); box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
        display: flex; flex-direction: column; justify-content: space-between; }
.wide { grid-column: span 2; }
.slot { align-items: center; text-align: center; }
h2 { margin: 0 0 6px; font-size: 16px; color: #eef3ff; }
p { margin: 0; font-size: 12px; line-height: 1.45; color: #a9b4cc; }
.tag { align-self: flex-start; margin-top: 10px; padding: 3px 9px; border-radius: 999px; font-size: 11px;
       font-weight: 600; color: #061018; background: linear-gradient(135deg, #7ee8ff, #b18cff); }
"""

DOCUMENT = """
body { margin: 0; background: #f7f2e7; color: #1d1a15; font: 13px/1.4 system-ui, Helvetica, Arial, sans-serif; }
h1 { margin: 0; padding: 11px 14px; font-size: 12px; line-height: 16px; letter-spacing: 2.4px;
     background: #1d1a15; color: #f7f2e7; }
.row { height: 35px; padding: 7px 14px; border-bottom: 1px solid #ddd4c2; }
.button { height: 34px; margin: 12px 14px; border: 1px solid #8a7a5c; border-radius: 6px; background: #efe6d4;
          font-size: 13px; line-height: 32px; letter-spacing: 1.4px; text-align: center; }
.button.hit { background: #a4441f; color: #fdf6e8; border-color: #a4441f; }
"""

# The kit's plain sheet, set in the system's text face and Menlo with wider gaps and no hairlines, then the
# shade under the panel and the remarks beside it, which are this sketch's own.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=30),
    rule(".hairline", display="none"),
    rule(".heading, .code", font_family="Menlo, monospace"),
    rule(".comparison", gap=24),
    rule(".shade", position="absolute", inset=0, translate_y=10, border_radius=16, background="#0000008c", blur=13),
    rule(".remark", width=300, padding=14, gap=6),
    rule(".remark_heading", font_family="Menlo, monospace", font_size=14, letter_spacing=1.4),
]


def disc(graphics):
    """Three rings, and two triangles that meet the outer one at six points."""
    graphics.scale(graphics.width / 168)
    graphics.no_fill()
    for diameter, color, width in ((155, "#7ee8ff", 3), (118, "#b18cff", 2), (81, "#7ee8ff", 1)):
        graphics.stroke(color)
        graphics.stroke_width(width)
        graphics.circle(84, 84, diameter / 2)
    graphics.stroke("#7ee8ffb3")
    graphics.stroke_width(1.4)
    corners = [(place.x, place.y) for place in arrange.ring(84, 84, 77, 6, start=0)]
    graphics.polygon(corners[::2])
    graphics.polygon(corners[1::2])


def card(heading, *content, tag, shape=""):
    return page.div(page.div(page.h2(heading), content), page.span(tag, classes="tag"), classes=f"card {shape}")


def panel():
    return page.div(
        page.h1("Web layout — ", page.em("on the scene canvas")),
        card("Grid, flexbox, gradients, shadows",
             page.p("This panel is HTML and CSS laid out by the web engine and handed over as an image, drawn into "
                    "the box the surrounding layout gave it — the same Element vocabulary as everything around it."),
             tag="image(page)", shape="wide"),
        card("Transparent",
             page.p("The page paints no background, so the scene's own gradient is what shows between these cards."),
             tag="no background"),
        card("And the other way",
             page.canvas(disc, width=104, height=104, margin="0 auto"),
             page.p("A drawing, into a slot this page lays out."),
             tag="canvas(draw)", shape="slot"),
        card("Frames are snapshots",
             page.p("Each repaint publishes one immutable frame. The leaf always paints the newest; a static document "
                    "publishes the same one every time, which is what makes a still of it reproducible."),
             tag="paint()", shape="wide"),
        classes="board",
    )


def document(head="A LIVE DOCUMENT", rows=ROWS, *, fill=None, scrolled=0, pressed=None):
    """The document: a heading and rows with a button after the fourth, which tells where it was pressed."""
    lines = [page.div(words, classes="row", background=fill and fill[index % 2]) for index, words in enumerate(rows)]
    button = page.div("PRESSED AT {}, {}".format(*pressed) if pressed else "PRESS ME",
                      classes="button hit" if pressed else "button")
    return page.div(page.h1(head), lines[:4], button, lines[4:], id="document", margin_top=-scrolled)


def laid_out(tree, width=300, height=236, stylesheet=DOCUMENT):
    made = page.Page(width, height, stylesheet=stylesheet)
    made.render(tree)
    return made


def press(shown, x, y):
    """Marks the button of a page where the point lies on it."""
    left, top, width, height = shown.bounds(".button")
    if left <= x < left + width and top <= y < top + height:
        shown.render(document(pressed=(x, y)))


def remark(heading, words):
    return kit.well(text(heading, classes="remark_heading"), text(words, classes="caption"), classes="remark")


@sketch(size=(1360, 1120), capture_at=1)
class WebPanel:
    def setup(self):
        plain = laid_out(document())
        rewritten = laid_out(document("EVALUATED", [f"{words} — rewritten" for words in ROWS],
                                      fill=("#f2ece0", "#e6dccb")))
        scrolled = laid_out(document(scrolled=SCROLLED))
        pressed = laid_out(document())
        press(pressed, *PRESSED_AT)

        def driven(shown, label, code, caption):
            return kit.figure(image(shown, align_self="center"), label=label, code=code, caption=caption)

        return kit.stage(
            kit.section(
                "BOTH DIRECTIONS",
                row(
                    box(box(classes="shade"),
                        image(laid_out(panel(), 640, 470, PANEL), border_radius=16), position="relative"),
                    box(
                        remark("HTML → canvas", "The engine publishes each repaint as a frame; the leaf draws "
                                                "the newest one into the bounds the layout gave it."),
                        remark("canvas → HTML", "A slot the page lays out, filled by drawing into the canvas that "
                                                "is handed over at the size of the slot."),
                        remark("one renderer", "A process loads exactly one engine, so the package holds it "
                                               "rather than the sketch that makes the pages."),
                        gap=14),
                    gap=28, align_items="flex-start"),
                note="image(page) draws the page's newest frame; the page's background is transparent"),
            kit.section(
                "ONE DOCUMENT, DRIVEN FOUR WAYS",
                kit.comparison(
                    driven(plain, "LOAD", "render(document())",
                           f"The reference · {plain.count('.row')} rows laid out"),
                    driven(rewritten, "EVALUATE", "document(head, rows, fill=…)",
                           f"Heading, rows and fills rewritten · rewrote {rewritten.count('.row')} rows"),
                    driven(scrolled, "SCROLL", f"document(scrolled={SCROLLED})",
                           f"Only the viewport moves · scrollY {-scrolled.bounds('#document')[1]:.0f}"),
                    driven(pressed, "PRESS", "bounds('.button'), then render",
                           "The sketch's own handler marks the button · "
                           f"class {'hit' if pressed.count('.button.hit') else 'none'}")),
                note="each page renders the same document; one call changes its words, viewport or interaction state"),
            title="A page as a leaf",
            subtitle="HTML laid out by the web engine inside the sheet, a drawing inside the page, then one document "
                     "driven four ways",
            footer="Every page has answered and the views have finished painting.",
            stylesheet=STYLESHEET,
        )
