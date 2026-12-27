"""The voice after the letter: small capitals that end by a count of words or by a mark while the copy is edited, and what else a run of words can carry."""

from functools import cache
from operator import eq
from os.path import commonprefix
from re import finditer

from page_makeup import whale
from page_makeup.passages import PASSAGES
from page_makeup.spread import FACE, GREY, HAIR, INK, RED, ROSE
from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, rule, span, text
from sigil.signals import computed, signal
from sigil.text import InlineBox, hyphenate, layout

LEADING, MEASURE = 21, 392

# The opening of the chapter as a sub-editor turns it about. The last version is the one that was printed.
EDITS = ["Already we are launched upon the deep;", "We are launched upon the deep;", "We are boldly launched upon the deep;", "Already we are boldly launched upon the deep;"]
REST = hyphenate(PASSAGES["cetology"][0][len(EDITS[-1]):])
HOLD, KEYSTROKE = 4.1, 0.2
WORDS, MARK = 5, ";"

SAID, RUN = "To be short, then, a whale is a spouting fish with a horizontal tail. There you have him.", "a spouting fish with a horizontal tail"
STAMP, DROP = (68, 25), 5                       # the room a stamp takes in its line, and how far it goes under the baseline
AFTER = "There"

STYLESHEET = [rule(".voice", font_family=FACE, font_size=15.5, line_height=f"{LEADING}px", lang="en-US", initial_letter_wrap="first")]


@cache
def keystrokes(edition: int) -> list[tuple[str, int]]:
    """The copy after every key that makes one version of it the next, and how far along it the last was struck."""
    before, after = EDITS[edition - 1], EDITS[edition]
    same = len(commonprefix([before, after]))
    tail = len(commonprefix([before[same:][::-1], after[same:][::-1]]))
    typed = after[same:len(after) - tail]
    return [(after[:same] + typed[:count] + after[len(after) - tail:] + REST, same + count) for count in range(1 if typed else 0, len(typed) + 1)]


def words(copy: str) -> int:
    """Where the last of the words that open it ends."""
    return [word.end() for word in finditer(r"\w+", copy)][WORDS - 1]


def through(copy: str) -> int:
    """Where the mark that ends the opening ends, the mark among them."""
    return copy.index(MARK) + len(MARK)


def opening(copy, struck, name: str, code: str, caption: str, reach=None) -> Element:
    """The passage with its letter let into three lines, and as far as ``reach`` says in small capitals."""
    end = computed(lambda: reach(copy()) if reach else 1)

    def spoken():
        whole = copy()
        voiced = span(whole[1:end()], font_variant_caps="small-caps", letter_spacing=0.4, color=RED) if reach else ""
        return [span(whole[0], initial_letter=3, letter_spacing=4), voiced, whole[end():]]
    passage, caret = text(computed(spoken), classes="voice", width=MEASURE, height=6 * LEADING, column_count=1), signal(None, equals=eq)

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
            pen.fill(RED)
            pen.rect(caret()[0] - 0.5, caret()[1], 1.75, LEADING)
    # What a column has no room for goes on in another beside it, so the room is closed at its right.
    field = kit.well(box(passage, width=MEASURE, overflow="hidden"), canvas(draw, position="absolute", inset=0), height=6 * LEADING + 36, padding=(18, 20), place="start", position="relative")
    return kit.figure(field, label=name, code=computed(lambda: code.format(end=end())), caption=computed(lambda: caption.format(last=copy()[:end()].split()[-1])))


def specimen(setting) -> Element:
    """The definition on its baselines with the width of every word under it."""
    body = whale.set_down((whale.whale(),), STAMP[0])[0][0]

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(HAIR)
        for line in setting.lines:
            pen.rect(0, line.baseline, pen.width, 1)
        pen.fill(INK)
        pen.text(setting, 0, setting.baseline)
        pen.text_style(kit.SANS, 9.5, font_variant_numeric="tabular-nums")
        pen.text_align("center")
        start = setting.text.index(RUN)
        for word in setting.words:
            letters = [glyph for glyph in word if setting.text[glyph.character] not in " \ufffc"]
            if letters:
                spoken = start <= letters[0].character < start + len(RUN)
                left, right, base = letters[0].x, letters[-1].x + letters[-1].advance, setting.lines[letters[0].line].baseline
                measured(pen, left, right, base, spoken and not setting.inline_boxes)
        for placed in setting.inline_boxes:
            measured(pen, placed.x, placed.x + placed.width, setting.lines[placed.line].baseline, True)
            pen.fill(INK)
            pen.translate(placed.x, placed.y)
            pen.path(body)
    return canvas(draw, width=MEASURE, height=2 * 44 + 6)


def measured(pen, left, right, baseline, spoken):
    """A width marked under the line, in red where it is what is spoken of."""
    pen.fill(RED if spoken else GREY)
    pen.rect(left, baseline + 8, right - left, 2 if spoken else 1)
    pen.text(f"{right - left:.0f}", (left + right) / 2, baseline + 21)


def runs() -> Element:
    """The definition three times: a run in italic, a stamp among the words, and a range picked out."""
    kind = dict(font_family=FACE, font_size=19, line_height="44px", width=MEASURE)
    reach = SAID.index(RUN), SAID.index(RUN) + len(RUN)

    def follows(setting) -> float:
        place = setting.text.index(AFTER)
        return next(glyph.x for glyph in setting.glyphs if glyph.character == place)
    plain, voiced, picked = (layout(SAID, spans=[(*reach, style)], **kind) for style in (
        {}, dict(font_style="italic"), dict(font_weight=700, background=ROSE)))
    stamped = layout(SAID.replace("a whale is", "a \ufffc is"), inline_boxes=[InlineBox(*STAMP, vertical_align=-DROP)], **kind)

    def carried(name: str, setting, code: str, caption: str) -> Element:
        return kit.figure(kit.well(specimen(setting), height=110, padding=(8, 20), place="start"), label=name, code=code,
                          caption=f"{caption} \u201c{AFTER}\u201d begins {follows(setting):.1f} px into its line, and {follows(plain):.1f} where nothing is changed.")
    return kit.section("What a run can carry", kit.comparison(
        carried("Another voice", voiced, 'spans=[(start, end, {"font_style": "italic"})]', "The definition in italic, as the book has it."),
        carried("A stamp", stamped, f"InlineBox({STAMP[0]}, {STAMP[1]}, vertical_align=-{DROP})", "The mark a mate cut for his log, in place of the word. The line keeps room for it."),
        carried("A range picked out", picked, 'spans=[(start, end, {"font_weight": 700, \u2026})]', "Weight, and a colour behind it.")),
        minor=True, note="Under each word is its width in px, and what is spoken of is in red")


def section(time) -> Element:
    def edited():
        edition, since = divmod(time() % (HOLD * len(EDITS)), HOLD)
        states = keystrokes(int(edition))
        key = int(since / KEYSTROKE)
        # A caret stays a moment after the last key and is gone.
        return (states[min(key, len(states) - 1)][0], states[min(key, len(states) - 1)][1] if key < len(states) + 4 else None)
    copy, struck = computed(lambda: edited()[0]), computed(lambda: edited()[1])
    return kit.section(
        "The voice after the letter",
        kit.comparison(
            opening(copy, struck, "The letter only", "span(copy[0], initial_letter=3, letter_spacing=4)", "From three lines tall to the size of the page in one step."),
            opening(copy, struck, "The first five words", "span(copy[1:{end}], font_variant_caps=\"small-caps\")", "It ends after \u201c{last}\u201d, wherever that leaves the sentence.", words),
            opening(copy, struck, "Through the semicolon", "span(copy[1:{end}], font_variant_caps=\"small-caps\")", 
                    "It ends at \u201c{last}\u201d and takes the mark in, however long that is.", through)),
        runs(), index=8, note="A sub-editor is at the copy. Each voice still ends where its rule says")
