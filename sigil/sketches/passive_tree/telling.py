"""What the page says in words: its title, the states as a key to their colours, and the card of a skill taken apart."""

from collections import Counter

from sigil.color import with_alpha
from sigil.elements import box, canvas, row, span, text
from sigil.signals import computed, each

from .card import plain
from .page import (
    COLUMN,
    DISPLAY,
    MARGIN,
    NOTE,
    SCREEN,
    TITLE,
    WIDTH,
    WORDS,
    cells,
    figure,
    number,
    points,
)
from .tree import CALLINGS, LINES, MAIN, MAIN_LINES, PILLAR, SKILLS, TREE

CARD = cells(5, 7, 1, 3)


def key(showing):
    """What each colour means, by the state that has it, each shown as the screen shows it: a line with a skill on it, or
    letters of the card."""
    colors = showing.colors
    entries = [(colors.iron, "Not taken", "there, and not yours"), (colors.reach, "Within reach", "of your next point"), (colors.way, "Looked at", "what a click spends"),
               (colors.taken, "Taken", "for either set"), (colors.first, "Taken", "for weapons I"), (colors.second, "Taken", "for weapons II"),
               (colors.found, "Found", "by the search"), (colors.gives, "What it gives", "on the card"), (colors.saying, "Its saying", "on a pillar's card")]

    def sample(color):
        def draw(pen):
            pen.no_fill()
            pen.stroke([(color, 2), (with_alpha(color, 0.22), 6)])
            pen.line(0, 19, 26, 19)
            pen.fill(colors.ground)
            pen.stroke([(color, 2.4), (with_alpha(color, 0.22), 7)])
            pen.circle(13, 19, 6)
        return draw

    def entry(at, color, name, meaning):
        letters = at >= len(entries) - 2
        first = text("Aa", color=color, font_size=20, font_style="italic" if at == len(entries) - 1 else "normal", width=26, text_align="center",
                     line_height=1.7) if letters else canvas(sample(color), width=26, height=38)
        return row(first, box(text(name, color=colors.cream, font_size=WORDS), text(meaning, color=colors.ash, font_size=NOTE), gap=1, line_height=1.15,
                              white_space="nowrap"), gap=8, align_items="center")

    return row(*[entry(at, *one) for at, one in enumerate(entries)], position="absolute", left=SCREEN.left, top=38, width=SCREEN.width, height=42,
               justify_content="space-between")


def title(colors, words, under):
    calling = f"a calling adds {len(CALLINGS)} skills, {len(LINES) - len(MAIN_LINES)} lines"
    return [box(text(words, font_size=DISPLAY, color=colors.cream, line_height=1), text(under, font_size=WORDS, color=colors.ash, line_height=1.2),
                position="absolute", left=MARGIN, top=27, width=COLUMN, gap=3),
            box(text(f"{number(len(MAIN))} skills, {number(len(MAIN_LINES))} lines", color=colors.cream, font_size=WORDS),
                text(f"seed {TREE['seed']}; {calling}", color=colors.ash, font_size=NOTE), position="absolute", left=WIDTH - MARGIN - COLUMN, top=39,
                width=COLUMN, align_items="flex-end", gap=1, line_height=1.15)]


def key_word(lines):
    """The first word of a card that a player may ask the meaning of."""
    marked = [line.split("[")[1].split("]")[0] for line in lines if "[" in line]
    return marked[0] if marked else None


def told(number_of, showing, said_on, settled):
    """The parts of the card that is on the screen, each in its own colour and hand, and opposite each what it is."""
    colors, left = showing.colors, 186
    called = Counter(skill.name for skill in SKILLS)
    alone = sum(many == 1 for many in called.values())
    pillars = sum(skill.kind == PILLAR for skill in SKILLS)

    def parts(of):
        one, taken = of
        skill = SKILLS[one]
        name, lines = said_on(one, taken, settled.peek())
        word, many = key_word(lines), called[skill.name]
        short = lambda words, size=WORDS, **style: text(words, max_lines=2, text_overflow="ellipsis", width=left - 12, font_size=size, line_height=1.18, **style)
        rows = [(short(name, TITLE if len(name) < 14 else WORDS, color=colors.cream), "its name", f"one of {many:,} called so" if many > 1 else f"one of {alone:,} used once"),
                (short(plain(lines[0]), color=colors.gives), "what it gives", f"line 1 of {len(lines)}") if lines else None,
                (short([span(word, text_decoration="underline 0.8px", text_underline_offset=2)], color=colors.gives), "a word to ask about", "it has rules of its own") if word else None,
                (short(skill.saying, color=colors.saying, font_style="italic"), "its saying", f"the {pillars} pillars alone") if skill.saying else None,
                (short(computed(lambda: f"{points(showing.costs())} to take" if showing.costs() else "taken" if one in showing.now() else "\u2013"), color=colors.pale),
                 "what the way costs", computed(lambda: "from the nearest you have" if showing.costs() else "nothing, once it is yours"))]
        return box(*[row(box(said, width=left), box(text(what, color=colors.cream, font_size=WORDS), text(why, color=colors.ash, font_size=NOTE), line_height=1.15),
                         align_items="center", padding="6px 0", min_height=50, border_top=(1, "solid", "#2a251b") if at else None)
                     for at, (said, what, why) in enumerate(filter(None, rows))], position="absolute", inset=0)

    return figure(number_of, "The card, line by line", "each line has the colour of what it does", CARD, colors, each(computed(lambda: [showing.told()]), parts))
