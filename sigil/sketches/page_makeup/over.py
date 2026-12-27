"""Lines over: how many the page has no room for wherever the whale is, the four ways a column may end when its story does not, and what every remedy wins and costs."""

from dataclasses import replace
from typing import NamedTuple

from page_makeup.spread import FOOT, FURTHEST, HIGH, INK, PAGE, RED, ROSE, SET, SLIVER, Makeup, counted, frames, furniture, headline, over, picture, story
from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed

KEPT, ABOVE = 4, 12                              # how many of the last lines of the sixth column are shown, and how many of them over those that have no room


class Remedy(NamedTuple):
    """What may be done about copy that is over, who pays for it, and where the whale is then."""

    makeup: Makeup
    payer: str
    place: int = FURTHEST

    @property
    def came_to(self) -> tuple[int, int, int]:
        """The lines that are over, those left empty at the foot of the last column, and the stretches too narrow to read."""
        columns = counted(self.makeup, self.place)
        deep = int(frames(self.makeup)[5].height / self.makeup.leading + 0.01)
        return columns[-1].lines, deep - columns[5].lines if not columns[-1].lines else 0, sum(column.narrow for column in columns[:6])


REMEDIES = {
    "The whale back over the gutter": Remedy(SET, "Nobody. It is where the page was made up with it.", 0),
    "Type of 13.5 on 17.5 px": Remedy(replace(SET, size=13.5, leading=17.5), "The reader, by a little of each."),
    "The whale at 70 %": Remedy(replace(SET, whale=0.7 * SET.whale), "The picture, and the lines on either side of it, which it now lets in."),
    "The last paragraph cut": Remedy(replace(SET, paragraphs=8), "The writer. The phrase that is pulled out was in it."),
    "Type of 13 on 17 px": Remedy(replace(SET, size=13, leading=17), "The reader, on every line of both pages."),
    "Lines of 17 px": Remedy(replace(SET, leading=17), "The white between the lines."),
    "Type of 13.5 px": Remedy(replace(SET, size=13.5), "The reader, by a little."),
    "Every column a line deeper": Remedy(replace(SET, lines=tuple(lines + 1 for lines in SET.lines)), "The margin at the foot."),
    "The gutters at 18 px": Remedy(replace(SET, gutter=18), "The columns, which stand closer by a quarter."),
    "A tenth of a px less between letters": Remedy(replace(SET, tracking=-0.1), "The evenness of the page, which is a little darker."),
    "The phrase out": Remedy(replace(SET, phrase=False), "The right page. Nothing stops the eye at its head."),
    "Six px round the whale, not ten": Remedy(replace(SET, standoff=6), "The engraving, which is crowded."),
    "No word broken": Remedy(replace(SET, hyphens=False), "It costs lines instead."),
}


def ending(name: str, code: str, caption: str, kept: int = KEPT, below: int = 0, **said) -> Element:
    """The foot of the sixth column of the spread itself, with the whale at its furthest, and so many lines of room under it."""
    room, leading = frames(SET)[5], SET.leading
    high = (kept + below) * leading

    def behind(pen: Graphics):
        pen.no_stroke()
        pen.fill(ROSE)
        pen.rect(0, kept * leading, room.width + 12, below * leading)

    def over_it(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(4, kept * leading, room.width, 1)
    page = box(picture(SET, FURTHEST), *story(SET, name=name, open_ended=below > 0, **said),
               position="absolute", left=4 - room.x, top=kept * leading - FOOT, width=2 * PAGE, height=HIGH)
    return kit.figure(kit.well(box(canvas(behind, position="absolute", inset=0), page, canvas(over_it, position="absolute", inset=0),
                                   position="relative", width=room.width + 12, height=high + 1, overflow="hidden"), height=high + 25, padding=12, place="start center"),
                      label=name, code=code, caption=caption)


def bars(over_now: int, empty: int, start: int, most: int) -> Element:
    """A mark to a line: won, or still over, up to the foot at so many, and past it in outline the lines left empty."""
    step, long, high = 13, 9, 19

    def draw(pen: Graphics):
        pen.no_stroke()
        for line in range(max(start, over_now)):
            pen.fill(INK if line < start - over_now else RED)
            pen.rect(line * step, 7, long, 5)
        pen.fill(INK)
        pen.rect(start * step - 2.5, 0, 1, high)
        pen.no_fill()
        pen.stroke(INK)
        for line in range(start, start + empty):
            pen.rect(line * step + 0.5, 7.5, long - 1, 4)
    return canvas(draw, width=step * most, height=high)


def won() -> Element:
    """What each remedy wins of the lines that are over and what it leaves behind, the one that fits best first."""
    start, came = over(SET, FURTHEST), {name: remedy.came_to for name, remedy in REMEDIES.items()}
    most = max(max(start, still) + empty for still, empty, _ in came.values())
    return kit.table([(name, REMEDIES[name].payer, bars(still, empty, start, most), f"{still}", f"{empty}", f"{narrow}")
                      for name, (still, empty, narrow) in sorted(came.items(), key=lambda each: each[1])],
                     heads=("remedy", "who pays", "won, in red still over, in outline left empty", "over", "empty", "narrow"), left=[1, 2],
                     marked=0, grid_template_columns="minmax(0, 4fr) minmax(0, 6fr) auto 48px 48px 48px")


def small(name: str, remedy: str) -> Element:
    """The whole spread under one remedy, small."""
    makeup, _, place = REMEDIES[remedy]
    still, empty, narrow = REMEDIES[remedy].came_to
    page = box(headline(), *furniture(makeup), picture(makeup, place), *story(makeup, name=name), classes="spread")
    came = f"{still} lines are still over" if still else f"It is all in, and {empty} lines at the foot are empty" if empty else "It is all in, and every column is full"
    return kit.figure(kit.thumbnail(page, size=(2 * PAGE, HIGH), width=440), label=remedy, caption=f"{came}. Stretches too narrow: {narrow or 'none'}.")


def section(place) -> Element:
    live = {at: counted(SET, at) for at in range(FURTHEST + 1)}
    lost, narrow = {at: columns[-1].lines for at, columns in live.items()}, {at: sum(column.narrow for column in columns[:6]) for at, columns in live.items()}
    start = lost[FURTHEST]

    def now():
        at = round(place())
        return f"Now it is at {at} px: {lost[at] or 'none'} over, {narrow[at] or 'none'} too narrow."
    return kit.section(
        "The page is too short for its copy",
        kit.columns(
            box(kit.numeral(f"{start}", "\u00a0lines", font_size=210, caption=f"that no column has room for, with the whale at its furthest, {FURTHEST} px from the gutter. "
                            "The sentence that is pulled out at the head of the last column is among them, so the page quotes words it does not print."),
                kit.figure(kit.chart({"over": lost, "narrow": narrow}, at=place, marked="over", curve="step-after", height=250, x=(0, FURTHEST), y_ticks=5,
                                     x_ticks={0: "0", 24: "24", 48: "48", 72: "72", FURTHEST: f"{FURTHEST} px"}),
                           label="Why it rests where it does",
                           caption=computed(lambda: f"Lines over, and stretches of less than {SLIVER} px or that part a word, for every px the whale is drawn from the gutter. At rest there are none of "
                                            f"either, and the last column is full. One line is never over by itself, since two are kept together. {now()}")), gap=26),
            ending("It runs on", "text(flow_from=\u2026)", f"The sixth column with no height. In rose, all {start} lines that lie under the foot.", kept=ABOVE, below=start),
            box(ending("It is cut", 'text_overflow="clip"', "Nobody is told that there is more.", text_overflow="clip"),
                ending("Three points", 'text_overflow="ellipsis"', "As the spread has it. They come after a letter, inside a word if need be.", text_overflow="ellipsis"),
                ending("A turn line", 'text_overflow=" (more)"', "Words of your own say so. They too come inside a word if need be.", text_overflow=" (more)"), gap=20),
            spans=(6, 3, 3)),
        kit.section("What would bring it in", won(), minor=True,
                    note=f"{start} over, with the whale at {FURTHEST} px. Each by itself, counted by setting the whole spread again. The upright is the foot of the last column"),
        kit.comparison(*(small(name, remedy) for name, remedy in {"back": "The whale back over the gutter", "less": "Type of 13.5 on 17.5 px", "cut": "The last paragraph cut"}.items())),
        index=9, note="The story was made to fit its six columns with the whale at rest. Drawn aside, it takes room from them", code='text_overflow="ellipsis"')
