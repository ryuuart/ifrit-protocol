"""What the page says in words: the colours as a key, and the card of a skill taken apart."""

from collections import Counter

from sigil.color import with_alpha
from sigil.elements import box, canvas, row, span, text
from sigil.signals import computed, each

from .page import MARGIN, NOTE, SCREEN, WIDTH, WORDS, cells, figure, within
from .tree import PILLAR, SKILLS

CARD = cells(5, 3)


def key(showing):
    """What each colour means, each shown as the screen shows it: a line with a skill on it, or letters of the card."""
    colors = showing.colors
    entries = [(colors.iron, "Iron", "there, and not yours"), (colors.reach, "Brass", "the next point's reach"), (colors.way, "Blue", "what a click spends"),
               (colors.taken, "Gold", "yours, whichever set"), (colors.first, "Red", "yours with weapons I"), (colors.second, "Green", "yours with weapons II"),
               (colors.found, "White", "found by the search"), (colors.gives, "Violet", "what a skill gives"), (colors.saying, "Rust", "a pillar's saying")]
    step = SCREEN.width / len(entries)

    def sample(color, letters):
        def draw(pen):
            if letters:
                return
            pen.no_fill()
            pen.stroke([(color, 2), (with_alpha(color, 0.22), 6)])
            pen.line(0, 17, 26, 17)
            pen.fill(colors.ground)
            pen.stroke([(color, 2.4), (with_alpha(color, 0.22), 7)])
            pen.circle(13, 17, 6)
        return draw

    def entry(color, name, meaning):
        letters = color in (colors.gives, colors.saying)
        first = text("Aa", color=color, font_size=18, font_style="italic" if color == colors.saying else "normal", width=26, text_align="center",
                     line_height=1.7) if letters else canvas(sample(color, letters), width=26, height=34)
        return row(first, box(text(name, color=colors.cream, font_size=WORDS), text(meaning, color=colors.ash, font_size=NOTE), gap=1, line_height=1.15),
                   gap=9, width=step, align_items="center")

    return row(*[entry(*one) for one in entries], position="absolute", left=SCREEN.left, top=40, width=SCREEN.width, height=38)


def title(colors, words, skills, lines, seed):
    return [text(words, position="absolute", left=MARGIN, top=42, font_size=21, color=colors.cream, line_height=1.2),
            box(text(f"{skills:,} skills, {lines:,} lines", color=colors.cream, font_size=WORDS), text(f"grown from seed {seed}", color=colors.ash, font_size=NOTE),
                position="absolute", left=WIDTH - MARGIN - 364, top=43, width=364, align_items="flex-end", gap=1, line_height=1.15)]


def key_word(lines):
    """The first word of a card that a player may ask the meaning of."""
    marked = [line.split("[")[1].split("]")[0] for line in lines if "[" in line]
    return marked[0] if marked else None


def told(number_of, showing, said_on, costs, settled):
    """The parts of the card that is on the screen, each in its own colour and hand, and opposite each what it is."""
    colors, play, height = showing.colors, showing.play, within(CARD)[1]
    called = Counter(skill.name for skill in SKILLS)
    names = [name for name, many in called.items() if many == 1]
    pillars = sum(skill.kind == PILLAR for skill in SKILLS)
    left = 194

    def parts(of):
        one, taken = of
        skill = SKILLS[one]
        name, lines = said_on(one, taken, settled.peek())
        plain = lines[0].replace("[", "").replace("]", "") if lines else ""
        word = key_word(lines)
        none = lambda: text("\u2013", color=colors.ash, font_size=WORDS)
        short = lambda words, **style: text(words, max_lines=1, text_overflow="ellipsis", width=left - 14, **style)
        cost = computed(lambda: f"{costs()} point{'s' * (costs() != 1)} to take" if costs() else "\u2013")
        many = called[skill.name]
        rows = [(short(name, color=colors.cream, font_size=16), "its name", f"one of {many:,} called so" if many > 1 else f"{len(names):,} have one of their own"),
                (short(plain, color=colors.gives, font_size=WORDS) if plain else none(), "what it gives",
                 f"a line for each; here {len(lines)}" if lines else "nothing, it is a way through"),
                (text([span(word, text_decoration="underline 0.8px", text_underline_offset=2)], color=colors.gives, font_size=WORDS) if word else none(),
                 "a word to ask about", "it has rules of its own"),
                (short(skill.saying, color=colors.saying, font_size=WORDS, font_style="italic") if skill.saying else none(), "a saying",
                 f"only the {pillars} pillars have one"),
                (text(cost, color=colors.pale, font_size=WORDS), "what the way costs", "none, once it is taken")]
        tall = height / len(rows)
        return box(*[row(box(said, width=left, padding="0 0 0"), box(text(what, color=colors.cream, font_size=WORDS), text(why, color=colors.ash, font_size=NOTE),
                                                                     line_height=1.12), height=tall, align_items="center",
                         border_top=(1, "solid", "#2a251b") if at else None) for at, (said, what, why) in enumerate(rows)],
                   position="absolute", inset=0)

    # While no card is up it is the first goal's before the round goes for it, and the last one's after.
    of = computed(lambda: showing.told() or [(play.aims[0 if showing.seconds() < play.aims[0].begins else -1].goal, False)])
    return figure(number_of, "The card, line by line", "each line has the colour of what it does", CARD, colors, each(of, parts))
