"""The type of the paper: three faces, and the notation of its mathematics."""

from sigil.text import layout

SANS, SERIF, CODE = "Arial, sans-serif", "Times New Roman, serif", "Courier New, monospace"
TONER, FAINT = "#1b1a19", "#8d8a84"
INK = "#c4231c"  # a red ballpoint


def says(words, size=10.6, family=SANS, width=None, **style):
    return layout(words, font_family=family, font_size=size, width=width, **style)


def notation(words, size=15):
    """Mathematics: italic, with a vector ``|x|`` between bars bold and upright, the sign after
    a ``_`` below the line, and ``‖`` for the bars of a length."""
    plain, spans, bold = "", [], False
    signs = iter(words)
    for sign in signs:
        if sign == "|":
            bold = not bold
            continue
        style = {}
        if bold:
            style.update(font_weight=700, font_style="normal")
        if sign == "_":
            sign = next(signs)
            style.update(vertical_align="sub", font_size=0.68 * size)
        if sign.isdigit() or sign == "‖":
            sign = sign.replace("‖", "|")
            style.update(font_style="normal")
        if style:
            spans.append((len(plain), len(plain) + 1, style))
        plain += sign
    return says(plain, size, SERIF, font_style="italic", spans=spans)


def serif(pen, words, x, y, size=13):
    """A name in a figure, in the notation of the text."""
    set_down(pen, notation(words, size), x, y)


def small(pen, words, x, y, side=1, strong=False):
    """A number in a figure, to the right of a place, or to the left of it where ``side`` is -1."""
    made = says(words, 9.4, font_weight=700 if strong else 400)
    set_down(pen, made, x if side > 0 else x - made.width, y)


def set_down(pen, made, x, y):
    with pen.state():
        pen.no_stroke()
        pen.fill(TONER)
        pen.text(made, x, y)
