"""How a paragraph is opened: a letter let down into its first lines, a voice that ends by a rule, and two kinds of margin.

One passage is set three times over the same letter three lines tall: the
letter alone, with its first five words in small capitals, and with all of it
up to the first comma. Every few seconds somebody edits the copy, and the new
voice ends where its rule finds the end now.

Below is how large such a letter is. It stands on one baseline and reaches the
height of the first line's capitals, so it is as tall as the lines between and
one capital, and its type is as large as makes a capital of the face that
tall. At the foot the same passage is set round a star that turns and holds its
letter, and a list keeps its numbers out in a margin that its other lines never
enter.

EDIT THESE FIRST
  EDITS: the opening words, one version after another.
  WORDS, MARK: how many words speak in the other voice, and the mark that ends it instead.
  VOICE: what that voice is.
  LINES: how many lines tall the measured letter is, and when.
  STANDOFF, LEVEL: the room kept round the letter and the star, and how far in each level of the list goes.
"""

from functools import cache
from math import ceil, pi
from operator import eq
from os.path import commonprefix
from re import finditer

from sigil import Frame, Graphics, kit, shapes, sketch, use_frame, use_time
from sigil.elements import box, canvas, rule, span, text
from sigil.motion import keyframes, sine, smoothstep
from sigil.signals import computed, signal
from sigil.text import layout

INK, RED, ROSE, GREY = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash"))
FACE = "'Iowan Old Style', Palatino, Georgia, serif"
SIZE, LEADING = 17, 24
STANDOFF, LEVEL = 8, 22

EDITS = ["When the first words", "When the first few words", "When words", "As words", "As the first words"]
REST = (" set the tone, the reader finds a way into the page. An opening can carry a quiet initial, a change of voice, "
        "or a mark at the margin. The paragraph keeps its own rhythm.")
HOLD, KEYSTROKE = 4.8, 0.14
PERIOD = HOLD * len(EDITS)

WORDS, MARK = 5, ","
VOICE = dict(font_variant_caps="small-caps", letter_spacing=0.35, color=RED)
LINES = keyframes([(0, 3), (7, 3), (8.4, 4), (14, 4), (16.4, 2), (21.6, 2), (23, 3)], easing="ease-in-out")

ITEMS = ["The marker holds its own margin.",
         "Wrapped lines return to the text edge, leaving the marker clear while the paragraph carries on below it."]
INNER = "An inner level adds one more indent."

TYPE = dict(font_family=FACE, font_size=SIZE, line_height=f"{LEADING}px")
STYLESHEET = [
    kit.STYLESHEET,
    rule(".passage", **TYPE, initial_letter_wrap="first"),
    rule(".list", text_indent=f"{LEVEL}px hanging each-line", tab_stops=[LEVEL]),
    rule(".over", position="absolute", inset=0),
]
CAPITAL = layout("H", font_family=FACE, font_size=1000).outline().bounds()[3] / 1000     # as a share of the size


@cache
def keystrokes(edition):
    """The copy after every key that makes one version of it the next, and how far along it the last was struck."""
    before, after = EDITS[edition - 1], EDITS[edition]
    same = len(commonprefix([before, after]))
    tail = len(commonprefix([before[same:][::-1], after[same:][::-1]]))
    typed = after[same:len(after) - tail]
    return [(after[:same] + typed[:count] + after[len(after) - tail:] + REST, same + count)
            for count in range(1 if typed else 0, len(typed) + 1)]


def words(copy):
    """Where the last of the words that open it ends."""
    return [word.end() for word in finditer(r"\w+", copy)][WORDS - 1]


def through(copy):
    """Where the mark that ends the opening ends, the mark among them."""
    return copy.index(MARK) + len(MARK)


def opening(copy, struck, number, name, code, caption, reach=None):
    """The passage with its letter let into three lines, and as far as ``reach`` says in the other voice."""
    end = computed(lambda: reach(copy()) if reach else 1)

    def spoken():
        whole = copy()
        letter = dict(initial_letter=3, letter_spacing=STANDOFF, color=RED if reach else INK)
        return [span(whole[0], **letter), span(whole[1:end()], **VOICE) if reach else "", whole[end():]]

    passage, caret = text(computed(spoken), classes="passage", width=320), signal(None, equals=eq)

    @use_frame
    def follow(_: Frame):
        at = struck()
        if at is None:
            return caret.set(None)
        # The caret is before the next letter, or behind the last where the next is a space a line was broken at.
        ahead, behind = passage.text_rects(at, at + 1), passage.text_rects(at - 1, at)
        across, top = (ahead[0].x, ahead[0].y) if ahead else (behind[0].x + behind[0].width, behind[0].y)
        caret.set(field.to_local(across, top))

    def draw(pen: Graphics):
        if caret():
            pen.no_stroke()
            pen.fill(INK)
            pen.rect(caret()[0], caret()[1], 1.5, LEADING)

    field = kit.well(passage, canvas(draw, classes="over"), height=204, padding=20, place="start", position="relative")
    return kit.figure(field, index=number, label=name, code=computed(lambda: code.format(end=end())),
                      caption=computed(lambda: caption.format(last=copy()[:end()].split()[-1])))


def openings(copy, struck):
    return kit.section(
        "Three ways to open it", kit.comparison(
            opening(copy, struck, 1, "Initial only", f"span(copy[0], initial_letter=3, letter_spacing={STANDOFF})",
                    f"Three lines tall, and {STANDOFF} px more than its own room after it."),
            opening(copy, struck, 2, "The first five words", "span(copy[1:{end}], **VOICE)",
                    "The voice ends after \u201c{last}\u201d; the paragraph goes on.", words),
            opening(copy, struck, 3, "Through the comma", "span(copy[1:{end}], **VOICE)",
                    "It ends at \u201c{last}\u201d and takes the mark in.", through)),
        note="One passage. While the copy is edited each voice still ends where its rule says.")


def upright(pen, across, top, bottom, said, ink):
    """A length from one line to another, ticked at both, with its number beside it."""
    pen.no_stroke()
    pen.fill(ink)
    pen.rect(across, top, 1, bottom - top)
    pen.rect(across - 4, top, 9, 1)
    pen.rect(across - 4, bottom, 9, 1)
    pen.text(said, across + 9, (top + bottom) / 2 + 4)


def measured(time, copy):
    """The letter enlarged on the lines it is set out by, and the sum that gives its size."""
    scale, left, first, measure = 2.5, 56, 74, 224
    right = left + measure * scale
    lines = computed(lambda: round(LINES(time() % PERIOD), 3))
    foot, tall = computed(lambda: ceil(lines())), computed(lambda: (lines() - 1) * LEADING + CAPITAL * SIZE)

    # A letter that grows stands on the line it is to stand on, and reaches up until its head is as high as a capital.
    setting = computed(lambda: layout(
        copy(), width=measure, max_lines=4, initial_letter_wrap="first", **TYPE,
        spans=[(0, 1, dict(initial_letter=f"{lines()} {foot()}", letter_spacing=STANDOFF, color=RED))]))

    def draw(pen: Graphics):
        levels = [first + line * LEADING * scale for line in range(4)]
        standing, head = levels[foot() - 1], first - CAPITAL * SIZE * scale
        pen.no_stroke()
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        for line, level in enumerate(levels, 1):
            pen.fill(RED if level == standing else GREY)
            pen.rect(left - 14, level, right - left + 14, 1 if level == standing else 0.5)
            pen.text(f"{line}", left - 32, level + 4)
        pen.fill(RED)
        pen.rect(left - 14, head, right - left + 14, 1)
        pen.push()
        pen.translate(left, first)
        pen.scale(scale)
        pen.fill(INK)
        pen.text(setting(), 0, 0)
        pen.pop()
        upright(pen, right + 12, head, first, f"{CAPITAL * SIZE:.1f}", INK)
        for above, below in zip(levels, levels[1:foot()]):
            upright(pen, right + 12, above, below, f"{LEADING:.1f}", INK)
        upright(pen, right + 62, standing - tall() * scale, standing, f"{tall():.1f}", RED)

    def said():
        return f"initial_letter={lines():g}" if lines() == foot() else f'initial_letter="{lines():.2f} {foot()}"'

    def summed():
        return [("lines under the first", f"{lines() - 1:.1f} \u00d7 {LEADING}", f"{(lines() - 1) * LEADING:.1f}"),
                ("and one capital", f"{CAPITAL:.3f} \u00d7 {SIZE}", f"{CAPITAL * SIZE:.1f}"),
                ("so it is tall", "", f"{tall():.1f}"),
                ("and its type is", f"{tall():.1f} / {CAPITAL:.3f}", f"{tall() / CAPITAL:.1f}")]

    return kit.columns(
        kit.section(
            "Where the letter stands", kit.figure(
                kit.well(draw, height=296, padding=0), code=computed(said),
                caption="The foot is on a baseline, and the head comes up to the height of the first line\u2019s capitals."),
            note=f"{SIZE} on {LEADING} px, drawn {scale:g} times as large."),
        kit.section(
            "How large that makes it",
            kit.numeral(computed(lambda: f"{tall() / CAPITAL:.0f}"), "px", caption="The size of the letter\u2019s type."),
            kit.table(computed(summed), marked=2)),
        spans=(8, 4))


def shaped(time, copy):
    """The passage round a turning star that holds its letter, and how far in each line of it begins."""
    side = 150

    @computed
    def outline():
        turns, into = divmod(time() / HOLD + 0.5, 1)
        return shapes.star(8, inner_radius=0.48, waist=0.12, start=pi / 8 * (turns + smoothstep(0, 0.4, into)))

    letter = text(computed(lambda: copy()[0]), font_family=FACE, font_size=44, color=kit.PALETTE.cell,
                  text_box_trim="trim-both", text_box_edge="cap alphabetic")
    star = box(letter, float="left", width=side, height=side, margin=(0, 24, 0, 0), background=INK, display="flex",
               align_items="center", justify_content="center",
               border_shape=computed(lambda: shapes.inscribed(outline())), shape_outside="border-box", shape_margin=STANDOFF)
    words, starts = text(computed(lambda: copy()[1:]), classes="passage"), signal([], equals=eq)

    @use_frame
    def follow(_: Frame):
        corner = field.to_local(*words.to_global(0, 0))
        starts.set([(corner[0] + line.left, corner[1] + line.baseline, line.left) for line in words.text.lines])

    def draw(pen: Graphics):
        pen.push()
        pen.translate(20 + side / 2, 20 + side / 2)
        pen.no_fill()
        pen.stroke(ROSE)
        pen.stroke_width(2 * STANDOFF)
        pen.stroke_linejoin("round")
        pen.path(outline().transformed((side / 2, 0, 0, side / 2, 0, 0)))
        pen.pop()
        pen.no_stroke()
        pen.fill(RED)
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        pen.text_align("right")
        for x, y, along in starts():
            pen.rect(x - 4, y - 13, 1.5, 17)
            pen.text(f"{along:.1f}", pen.width - 48, y)

    field = kit.well(canvas(draw, classes="over"), box(star, words, width=430), height=204, padding=20, place="start",
                     position="relative")
    return kit.figure(field, index=4, label="A shaped opening", code=f'shape_outside="border-box", shape_margin={STANDOFF}',
                      caption="The lines go into the notches of the star. At the right, how far in each begins.")


def hanging(time):
    """A list whose numbers stand out in its margin, on a measure that is drawn in and let out."""
    def items(marks, said, level, **own):
        return text("\n".join(f"{mark}\t{item}" for mark, item in zip(marks, said)), classes=["passage", "list"],
                    margin_left=level * LEVEL, paragraph_spacing=LEADING / 3, **own)

    outer, inner = items(("1.", "2."), ITEMS, 0), items(("\u2014",), [INNER], 1, color=GREY)
    measure = computed(lambda: round(sine(time() + PERIOD / 8, 342, 480, period=PERIOD)))
    returned, reaches = signal([], equals=eq), signal([(24, 24)] * 2, equals=eq)

    @use_frame
    def follow(_: Frame):
        found = []
        for part in (outer, inner):
            for line in part.text.lines:
                if line.start and part.text.text[line.start - 1] != "\n":
                    x, y = field.to_local(*part.to_global(line.left, line.baseline))
                    found.append((x, y))
        returned.set(found)
        tops = [field.to_local(*part.to_global(0, 0))[1] for part in (outer, inner)]
        reaches.set([(24, tops[0] + outer.bounds.height), (tops[1], tops[1] + inner.bounds.height)])

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        pen.text_align("center")
        pen.fill(GREY)
        # Each edge is ruled beside the lines that keep to it, and the measure beside all of them.
        for along, across, (top, bottom) in zip((LEVEL, 2 * LEVEL, measure()), (17, 17, 23), [*reaches(), (24, pen.height - 20)]):
            pen.rect(across + along, top, 0.75, bottom - top)
            pen.text(f"{along}", across + along, 18 if top < 30 else bottom + 14)
        pen.fill(RED)
        for x, y in returned():
            pen.rect(x - 4, y - 13, 2.5, 17)

    field = kit.well(canvas(draw, classes="over"), box(outer, inner, width=measure, gap=LEADING / 3), height=204,
                     padding=(28, 20, 20, 20), place="start", position="relative")
    return kit.figure(field, index=5, label="A hanging marker",
                      code=f'text_indent="{LEVEL}px hanging each-line", tab_stops=[{LEVEL}]',
                      caption="In red, the lines that come back to the edge of the text. The numbers stand outside it.")


@sketch(size=(1200, 1230), capture_at=2)
def bullets_dropcap():
    time = use_time()

    def now():
        """The copy as it stands and the place of the caret in it, or none while nobody edits."""
        if time() < HOLD:
            return EDITS[0] + REST, None
        edition, into = divmod(time() % PERIOD, HOLD)
        typed = keystrokes(int(edition))
        copy, struck = typed[min(int(into / KEYSTROKE), len(typed) - 1)]
        return copy, struck if into < KEYSTROKE * len(typed) + 0.6 else None

    current = computed(now)
    copy, struck = computed(lambda: current()[0]), computed(lambda: current()[1])
    return kit.stage(
        openings(copy, struck), measured(time, copy),
        kit.section("Two kinds of margin", kit.comparison(shaped(time, copy), hanging(time))),
        title="A way into the paragraph", subtitle="A letter let into the lines, a change of voice, and two kinds of margin.",
        footer="A letter goes by its lines, a voice by its words, and a list\u2019s indent belongs to every line.",
        stylesheet=STYLESHEET)
