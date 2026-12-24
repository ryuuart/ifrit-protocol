"""One document tree set twice, in two editorial voices it inherits from a stylesheet.

passage() describes an article by what its parts are: an eyebrow, a
heading, a lead, a section, a list, a quotation, a footer. It names no
face, size or colour. voice() writes the rules of one reading voice under
a class, and the same tree under two classes is the same words in a book
face on paper and in an interface face at night.

EDIT THESE FIRST
  passage() — the content of both documents.
  voice() — what a voice sets: the face, the sizes and the three inks.
  PAPER, NIGHT — each document's ground and the voice it is read in.
"""

from sigil import kit, sketch
from sigil.page import Element, Page, article, blockquote, div, footer, h1, h2, hr, li, p, row, section, ul
from sigil.compositor import solid, stack

BOOK = "'Hoefler Text', Baskerville, 'Iowan Old Style', Georgia, 'Liberation Serif', 'DejaVu Serif', serif"

# How an article is laid out whatever voice it is read in: its parts one
# under another a line apart, a list's items closer, a quotation set in.
ARTICLE = f"""
article {{ display: flex; flex-direction: column; gap: 1em; line-height: 1.45; }}
article section {{ display: flex; flex-direction: column; gap: 1em; }}
article h1, article h2, article ul, article blockquote {{ margin: 0; }}
article hr {{ width: 100%; height: 1px; margin: 0; border: 0; background: currentColor; opacity: 0.25; }}
article ul {{ display: flex; flex-direction: column; gap: 0.4em; padding-left: 1.5em; }}
article blockquote {{ padding: 0 1em; }}
article .eyebrow {{ font-family: {kit.MONO}; white-space: pre; }}
article footer {{ font-family: {kit.SANS}; }}
"""


def voice(name: str, ink: str, muted: str, accent: str, *, size: float, face: str) -> str:
    """The rules of one reading voice, for every article of class ``name``."""
    return f"""
.{name} {{ font-family: {face}; font-size: {size}px; color: {ink}; }}
.{name} h1 {{ font-size: 34px; font-weight: 600; letter-spacing: 0; color: {accent}; }}
.{name} h2 {{ font-size: 19px; font-weight: 600; letter-spacing: 0; }}
.{name} .lead {{ font-size: 17px; color: {muted}; }}
.{name} .eyebrow {{ font-size: 10px; letter-spacing: 1.1px; color: {muted}; }}
.{name} blockquote {{ color: {accent}; }}
.{name} footer {{ font-size: 10px; color: {muted}; }}
"""


PAPER = voice("paper", "#2a4037", "#66786b", "#8c492d", size=15, face=BOOK)
NIGHT = voice("night", "#d7e6dd", "#9fb7aa", "#e5bd78", size=15, face=kit.SANS)


def passage(**style) -> Element:
    return article(
        div("FIELD JOURNAL  /  07", classes="eyebrow"),
        h1("A field worth noticing."),
        p("A small observation becomes a story when its parts find a rhythm.", classes="lead"),
        hr(),
        section(
            h2("Begin with the ordinary"),
            p("The light crosses the table. A leaf turns toward the window. "
              "The words stay the same in both columns; their voice belongs "
              "to the document that holds them."),
        ),
        ul(
            li("Give each thought a place."),
            li("Let supporting details stay close."),
            li("Leave the measure comfortable to read."),
        ),
        blockquote("A theme changes the voice. The document keeps its meaning."),
        footer("Same content · native roles · two inherited stylesheets"),
        width=498, padding=28, border_radius=5, **style,
    )


@sketch(size=(1100, 800), capture_at=0.05)
class Document:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET + ARTICLE + PAPER + NIGHT)

    def draw(self):
        self.page.render(kit.page(
            row(
                passage(classes="paper", background="#f6f1e7"),
                passage(classes="night", background="#132a2a"),
                gap=24, align_items="stretch",
            ),
            title="One document, two voices",
            subtitle="Python components carry meaning. A style sheet sets the reading voice.",
            footer="Edit voice() to restyle a subtree; edit passage() to change both documents.",
        ))
        return stack(solid(kit.PALETTE.background), self.page)
