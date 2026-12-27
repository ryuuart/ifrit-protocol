"""Lines over: how many the page has no room for, the four ways a column may end when its story does not, and what every remedy wins and costs."""

from dataclasses import replace

from page_makeup.chain import PLACES
from page_makeup.spread import HIGH, INK, PAGE, RED, ROSE, SET, at_rest, counted, frames, furniture, headline, over, picture, story, words
from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed

MIDWAY = 48                                      # where the whale is when the remedies are priced
KEPT, SHOWN = 5, 4                               # how many lines of the last column are shown, and how many of what has no room

# What may be done, and who pays for it.
REMEDIES = {
    "Cut the last paragraph": (replace(SET, paragraphs=8), "The writer. The phrase that is pulled out was in it."),
    "Type of 13 on 17 px": (replace(SET, size=13, leading=17), "The reader, on every line of both pages."),
    "The whale at 80 %": (replace(SET, whale=488), "The picture. It hardly lies over the sixth column any more."),
    "The phrase out": (replace(SET, phrase=False), "The right page. Nothing stops the eye at its head."),
    "Type of 13.5 px": (replace(SET, size=13.5), "The reader, by a little."),
    "Lines of 17 px": (replace(SET, leading=17), "The white between the lines."),
    "Every column a line deeper": (replace(SET, lines=(23, 23, 7, 46, 46, 39)), "The margin at the foot."),
    "The gutters at 18 px": (replace(SET, gutter=18), "The columns, which stand closer by a quarter."),
    "A tenth of a px less between letters": (replace(SET, tracking=-0.1), "The evenness of the page, which is a little darker."),
    "Six px round the whale, not ten": (replace(SET, standoff=6), "The engraving, which is crowded."),
    "No word broken": (replace(SET, hyphens=False), "It costs lines. The words stay whole over the fold."),
}


def endings() -> Element:
    """The foot of the sixth column in four ways, from the lines that stand there."""
    whole, width, leading = words(SET), frames(SET)[5].width, SET.leading
    start = counted(SET, MIDWAY)[5].starts[-KEPT]

    def foot(**said) -> Element:
        return text(whole[start:].lstrip("\t"), classes="story", font_size=SET.size, line_height=f"{leading}px", width=width, column_count=1, initial_letter_wrap="none", **said)

    def cell(name: str, code: str, caption: str, *content, behind: int = 0) -> Element:
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(ROSE)
            pen.rect(-4, KEPT * leading, width + 8, behind * leading)
            pen.fill(INK)
            if not behind:
                pen.rect(0, KEPT * leading + 2, width, 1)
        return kit.figure(kit.well(box(canvas(draw, position="absolute", inset=0), *content, position="relative", width=width, height=(KEPT + SHOWN) * leading),
                                   height=(KEPT + SHOWN) * leading + 28, padding=14, place="start"), label=name, code=code, caption=caption)
    kept = KEPT * leading
    return kit.comparison(
        cell("It runs on", "no height", "In rose, what lies under the foot.", foot(height=(KEPT + SHOWN) * leading), behind=SHOWN),
        # A comma or a hyphen hangs a little out of the column, so the room that is closed is a little wider than it.
        cell("It is cut", 'overflow="hidden"', "Nobody is told that there is more.", box(foot(height=kept), width=width + 6, overflow="hidden")),
        cell("Three points", 'text_overflow="ellipsis"', "They come after a letter, inside a word if need be.", foot(height=kept, text_overflow="ellipsis")),
        cell("A turn line", 'text_overflow=" (more)"', "Words of your own say so.", foot(height=kept, text_overflow=" (more)")))


def won() -> Element:
    """What each remedy wins of the lines that are over, a mark to a line, the most first."""
    start = over(SET, MIDWAY)
    step, thick, long = 25, 5, 19
    left = {name: over(makeup, MIDWAY) for name, (makeup, _) in REMEDIES.items()}

    def marks(still: int) -> Element:
        def draw(pen: Graphics):
            pen.no_stroke()
            for line in range(max(start, still)):
                pen.fill(INK if line < start - still else RED)
                pen.rect(line * step, 7, long, thick)
        return canvas(draw, width=step * (max(left.values()) + 1), height=19)
    return kit.table([(name, REMEDIES[name][1], marks(left[name]), f"{start - left[name]:+d}".replace("-", "\u2212")) for name in sorted(REMEDIES, key=left.get)],
                     heads=("remedy", "who pays", "won, and in red still over", "lines"), left=[1, 2], grid_template_columns="minmax(0, 4fr) minmax(0, 6fr) auto 60px")


def small(name: str, remedy: str) -> Element:
    """The whole spread under one remedy, small."""
    makeup, width = REMEDIES[remedy][0], 440
    left = counted(makeup, MIDWAY)
    page = box(headline(), *furniture(makeup), picture(makeup, at_rest(makeup) + MIDWAY), *story(makeup, name=name), classes="spread")
    empty = int(frames(makeup)[5].height // makeup.leading) - left[5].lines
    if left[-1].lines:
        came_to = f"{left[-1].lines} lines still over."
    else:
        came_to = f"All in, and the last column ends {empty} lines early." if empty > 1 else "All in, to the foot of the last column."
    return kit.figure(kit.thumbnail(page, size=(2 * PAGE, HIGH), width=width), label=remedy, caption=came_to)


def section(place) -> Element:
    live = {at: over(SET, at) for at in PLACES}
    many = computed(lambda: live[min(PLACES, key=lambda at: abs(at - place()))])
    return kit.section(
        "The page is too short for its copy",
        kit.columns(
            kit.numeral(many, "lines", font_size=300, caption="that no column has room for, with the whale where it is now. "
                        "The sentence that is pulled out large at the head of the last column is among them, so the page quotes words it does not print."),
            endings(), spans=(4, 8)),
        kit.section("What would bring it in", won(), minor=True, note="Each by itself, counted by setting the whole spread again"),
        kit.comparison(small("cut", "Cut the last paragraph"), small("smaller", "Type of 13 on 17 px"), small("whale", "The whale at 80 %")),
        index=9, note="The story is longer than its six columns", code='text_overflow="ellipsis"')
