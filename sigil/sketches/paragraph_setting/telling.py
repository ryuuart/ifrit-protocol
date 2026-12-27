"""How one paragraph is told from the next: a little white put at its head, its foot, its side or its end, drawn in rose, and a last line that is too short."""

from paragraph_setting.measured import read, whites
from paragraph_setting.opening import LIMITS
from paragraph_setting.words import FACE, INK, MINCHO, PRINCE, RED, RIVERS, ROSE, broken, ended_whole
from sigil import Graphics, kit
from sigil.elements import Element, Tree, box, canvas, text
from sigil.text import layout

SIZE, PITCH, MEASURE = 12, 16, 226
# From S. C. Cockerell's list of the lesser things the press printed.
FIRST = "Two forms of invitation to the annual gatherings of The Hammersmith Socialist Society on Jan. 30, 1892, and Feb. 11, 1893. Golden type."
SECOND = ("A four-page leaflet for the Ancoats Brotherhood, with the frontispiece from the Kelmscott Press edition of A Dream of John Ball on "
          "the first page.")
THIRD = "An address to Sir Lowthian Bell, Bart., from his employes, dated 30th June, 1894. 8 pages."
THREE = "\n".join((FIRST, SECOND, THIRD))
# The columns, and in Japanese what is said of them.
UPRIGHT = "行の間隔は段落ごとに決まり、縦に組めばそれが列の幅になる。\n段落の頭は一字下げる。"


def told(label: str, code: str, caption: str, *texts: tuple[str, dict]) -> Element:
    """One paragraph after another, with the white that tells them apart in rose: what stands before a line, over it, or at its two ends.

    A text's own ``inset`` is how far both its edges are brought in.
    """
    made, foot = [], 0.0
    for words, style in texts:
        inset = style.get("inset", 0)
        stated = {name: value for name, value in style.items() if name != "inset"}
        one = layout(words, **dict(width=MEASURE - 2 * inset, font_size=SIZE, font_family=FACE, line_height=f"{PITCH}px") | stated)
        made.append((one, inset, foot, inset or "text_align_last" in stated))
        foot += one.height

    def draw(pen: Graphics):
        for one, inset, down, both in made:
            pen.no_stroke()
            pen.fill(ROSE)
            for at, line in enumerate(one.lines):
                top, high = down + line.top, line.bottom - line.top
                if inset + line.left > 0.5:
                    pen.rect(0, top, inset + line.left - 3, high)
                    if both:
                        end = inset + (line.left + line.width if line.left else MEASURE - 2 * inset) + 3
                        pen.rect(end, top, MEASURE - end, high)
                if at and line.top - one.lines[at - 1].bottom > 0.5:
                    pen.rect(0, down + one.lines[at - 1].bottom + 1, MEASURE, line.top - one.lines[at - 1].bottom - 2)
            pen.fill(INK)
            pen.text(one, inset, down + one.baseline)
    return kit.figure(kit.well(canvas(draw, width=MEASURE, height=foot), padding=12, place="start"), label=label, code=code, caption=caption)


def ten() -> Element:
    listed = "\n".join(f"{at}\t{words}" for at, words in enumerate((FIRST, SECOND, THIRD), 1))
    run_on = f"{FIRST} ¶ {SECOND} ¶ {THIRD}"
    signs = [(at, at + 1, dict(font_weight=700)) for at, letter in enumerate(run_on) if letter == "¶"]
    return kit.comparison([
        told("Stepped in", 'text_indent="14px each-line"', "The first stands full out, for nothing is before it. It is a text of its own here.",
             (FIRST, {}), (f"{SECOND}\n{THIRD}", dict(text_indent="14px each-line"))),
        told("Parted", "paragraph_spacing=8", "Half a line between them.", (THREE, dict(paragraph_spacing=8))),
        told("Both at once", "the two of them", "The same thing told twice, and paid for twice.",
             (THREE, dict(text_indent="14px each-line", paragraph_spacing=8))),
        told("Hung", 'text_indent=\n  "14px hanging each-line"', "The first word stands out where the eye looks for it.",
             (THREE, dict(text_indent="14px hanging each-line"))),
        told("Numbered", "… tab_stops=[14]", "The same, and a tab after the number.", (listed, dict(text_indent="14px hanging each-line", tab_stops=[14]))),
        told("Run on", '" ¶ "', "No white at all. A sign does it, as it did before printers left room.", (run_on, dict(spans=signs))),
        told("Ended in the middle", 'text_align="justify"\ntext_align_last="center"', "A last line is told by both its ends.",
             (broken(THREE), dict(text_align="justify", text_align_last="center", text_wrap="pretty"))),
        told("Ended with a step", "last_line_indent=28", "The last line is stepped in in place of the first.", (THREE, dict(last_line_indent=28))),
        told("Drawn in at both ends", "margin=(0, 22)", "One that is somebody else’s words.",
             (FIRST, {}), (SECOND, dict(inset=22)), (THIRD, {})),
        told("Closed up", "unstated", "Only a short last line says where one ends, and none does if it is full.", (THREE, {})),
    ], columns=5, column_gap=12)


def last_lines() -> Element:
    """A paragraph that ends on a line shorter than the step the next begins with, and three ways to mend it."""
    measure, step = 222, 2 * SIZE
    justified = dict(text_align="justify", text_indent="2em each-line", line_height=f"{PITCH}px")
    after = RIVERS[:RIVERS.index(" Next")]
    held = PRINCE.replace("most ", "most\u00a0")

    def shown(label: str, code: str, words: str, caption: str, **stated) -> Element:
        made = layout(f"{words}\n{after}", width=measure, font_size=SIZE, font_family=FACE, max_lines=8, **justified | stated)
        last = next(line for line in made.lines if made.text[line.end - 1] == "\n")

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(ROSE)
            for line in made.lines:
                if line.left > 1:
                    pen.rect(0, line.top, line.left - 3, line.bottom - line.top)
            whites(pen, read(made, SIZE))
            if last.width < step:
                pen.fill(RED)
                pen.rect(last.width + 3, last.top, measure - last.width - 3, last.bottom - last.top)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
        lines = made.lines.index(last) + 1
        return kit.figure(kit.well(canvas(draw, width=measure, height=8 * PITCH), padding=12), label=label, code=code,
                          caption=f"{caption} {lines} lines, the last {last.width:.0f} long.")
    return kit.section("A last line too short", kit.comparison([
        shown("A stub", 'text_wrap="wrap"', broken(PRINCE), "Shorter than the step after it, it leaves a white line across the page."),
        shown("Its last word kept whole", "no soft hyphen in it", ended_whole(broken(PRINCE)), "One word, and longer than the step."),
        shown("Its last two kept together", r'"most\u00a0satisfactorily."', ended_whole(broken(held)), "Paid for in the line above."),
        shown("Taken back a line", "justification_limits=LIMITS", broken(PRINCE), "The lines are drawn together a little, and the end goes up.",
              justification_limits=LIMITS, text_wrap="pretty"),
    ], column_gap=12), minor=True, note=f"The step is {step}. Pretty leaves such a line at other measures, for no word asks how long a last one has to be.")


def between() -> Element:
    """What stands between two paragraphs that each keep room, by how they are laid one after the other."""
    pairs = [("One after the other", 'display="block"', dict(display="block"), 24, 10, "Margins of {1} and {2} leave {0:.0f}, the larger."),
             ("The other way about", 'display="block"', dict(display="block"), 6, 24, "Margins of {1} and {2} leave {0:.0f}, the larger again."),
             ("In a column", "column(…)", {}, 24, 10, "Margins of {1} and {2} leave {0:.0f}, both."),
             ("In a column with a gap", "column(…, gap=8)", dict(gap=8), 24, 10, "Margins of {1} and {2} leave {0:.0f}, both and the gap.")]

    def shown(label: str, code: str, stated: dict, below: int, above: int, caption: str) -> Element:
        words = dict(font_family=FACE, font_size=SIZE, line_height=f"{PITCH}px", color=INK, max_lines=2)

        def stack() -> Element:
            return box(text(FIRST, **words, margin=(0, 0, below, 0), key="upper"), text(SECOND, **words, margin=(above, 0, 0, 0), key="lower"), width=176, **stated)
        tree = Tree(176, 200)
        tree.render(stack())
        upper, lower = tree.bounds("upper"), tree.bounds("lower")
        top = upper.y + upper.height
        band = box(position="absolute", left=0, top=top + 1, width=176, height=lower.y - top - 2, background=ROSE)
        return kit.figure(kit.well(box(stack(), band, position="relative", width=176, height=104), padding=(12, 8), place="start"),
                          label=label, code=code, caption=caption.format(lower.y - top, below, above))
    return kit.section("Between two that each keep room", kit.comparison((shown(*pair) for pair in pairs), column_gap=12), minor=True)


def upright() -> Element:
    def draw(pen: Graphics):
        x = 236.0
        for words, size, style in (("縦組み", 24, dict(font_weight=600)), (UPRIGHT, 16, dict(line_margin=(14, 0), text_indent="1em each-line"))):
            made = layout(words, height=140, font_size=size, font_family=MINCHO, writing_mode="vertical-rl", **style)
            x -= made.width
            pen.no_stroke()
            pen.fill(ROSE)
            for glyph in made.glyphs:
                line = made.lines[glyph.line]
                # What a line downward is set in by is over it, and its letters stand across its width.
                if glyph.character == line.start and line.top > 0.5:
                    pen.rect(x + glyph.x, 0, size, line.top - 2)
            pen.fill(INK)
            pen.text(made, x, 0)
            x -= 10
    return kit.section("Set upright", kit.figure(kit.well(canvas(draw, width=236, height=142), padding=12),
                                               code='writing_mode="vertical-rl"\nline_margin=(14, 0), text_indent="1em each-line"',
                                               caption="Leading is the width of a column now, and a step in is one downward."), minor=True)


def section() -> Element:
    return kit.section("One paragraph told from the next", ten(), last_lines(), kit.columns(between(), upright(), spans=(9, 3)), index=8,
                       note="Rose is white that was put there to tell them apart, and red white that nobody asked for. One sign is enough.")
