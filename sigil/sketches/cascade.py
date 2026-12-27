"""What flows down a tree: one text, written once by what its parts are, and how it looks said above it.

An article about the tide names its parts and nothing else. A sheet for the
series states type once, and five voices over it, a book, a newspaper, an
interface, a poster and night, each state only what differs. The sheet has
four chapters: the voices and what they leave unsaid, where a part has a word
from and which of two rules it obeys, what changes in time and what at once,
and the same text as HTML and CSS.

Every figure is asked of the tree or of the page that is shown. Press a part of
an article for where each of its words is from, press the harbour to turn it
from day to night, and press a sailing in the last of the timetables. Left
alone the harbour turns by itself.

EDIT THESE FIRST
  cascade/voices.py: a voice is a function that answers its rules. Change one, or write a sixth and name it in VOICES.
  cascade/articles.py: a text is a function of its parts. Any text goes in any voice.
  TITLES: what a single title of the series says for itself.
  EVERY: how many seconds a day or a night lasts. cascade/fade.py has how long a color takes to go over, and how.
"""

from collections.abc import Callable
from typing import NamedTuple

from cascade import claims, disputes, fade, gauge, harbour, measures, silence, web
from cascade.articles import OWN_INK, advice, article, heading, timetable, verse
from cascade.clock import tide_clock
from cascade.tide import clock
from cascade.trial import tried
from cascade.voices import (BOOK, NIGHT, RULES, VOICES, Voice, book, contrast, interface, mended, newspaper, night, poster, series, set_in, told,
                            words_of, written)
from sigil import Frame, Graphics, kit, sketch, use_frame, use_time
from sigil.elements import Tree, box, canvas, grid, image, row, rule, span, text, var
from sigil.signals import computed, each, signal

EVERY = 4
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash
WIDE, HIGH = 256, 904                           # the measure that every voice is given
SHOWN = 4                                       # how many of a voice's rules are printed under it
PHRASE = "has two high waters in it"            # the words that state an ink of their own
TOLD = "the one after   h2 + p", "a balanced title by a rule", "a sum   calc()"    # the refusals that are shown in full
AN_HOUR = 6                                     # how many seconds an hour of the tide lasts here


class Title(NamedTuple):
    """One title of the series, what it says for itself, and what to see in it."""
    title: str
    lead: str
    stated: Callable[[], list]
    said: str


TITLES = [
    Title("Fog", "Nobody goes out and nobody comes in.",
          lambda: [rule(".article", variables={"paper": "#d3d6d3"}), rule(".title", font_size="3.6em", letter_spacing="-0.06em")],
          "Two rules of its own, and it still grows with the series."),
    Title("The light at the end of the old pier", "It is lit by hand, by whoever is nearest.", lambda: [rule(".title", font_size="1.7em")],
          "One word is left on a line. No rule can balance a title: text_wrap is told to the text itself."),
    Title("Slack", "Eight minutes in which it does neither.", lambda: [rule(".title", font_size=30)],
          "A size in units does not grow with the series."),
]


# The voices.

def as_written(sheet, columns: int = 1, shown: int | None = None):
    """The rules of a sheet in their author's words, each selector over what it states, with the count of those that are not shown."""
    every = written(sheet)
    rules = [box(text(selector, font_weight=700), text(", ".join(f"{name}={value}" for name, value in words.items())))
             for selector, words in every[:shown]]
    if len(rules) < len(every):
        left = sum(words_of(each, words) for each, (_, words) in zip(RULES[sheet][shown:], every[shown:]))
        rules.append(text(f"and {len(every) - len(rules)} more, of {left} words", font_family=kit.SANS, font_size=11.5, color=GREY))
    # Columns of about one height, by how many lines each rule comes to.
    lines = [1.4 + len(", ".join(f"{name}={value}" for name, value in words.items())) // 36 for _, words in every[:shown]] + [1.0]
    held: list[list] = [[] for _ in range(columns)]
    for at, each in enumerate(rules):
        held[min(columns - 1, int(sum(lines[:at]) / sum(lines) * columns))].append(each)
    return grid((box(column, gap=5) for column in held), grid_template_columns=f"repeat({columns}, minmax(0px, 1fr))",
                column_gap=20, classes="sheet")


def ink_of_its_own(tree: Tree):
    """A row of white dots under the phrase that states its own ink, where the paper of the voice swallows it."""
    placed = tree.find("follow")
    first = placed.text.text.index(PHRASE)
    at = [glyph for glyph in placed.text.glyphs if first <= glyph.character < first + len(PHRASE)
          and placed.text.text[glyph.character] != " "]
    lines = [[glyph for glyph in at if glyph.line == line] for line in sorted({glyph.line for glyph in at})]

    def show(pen: Graphics):
        pen.no_fill()
        pen.stroke("#ffffff")
        pen.stroke_width(1.5)
        pen.stroke_dasharray((1.5, 2.5))
        for line in lines:
            y = placed.origin[1] + placed.text.lines[line[0].line].baseline + 3
            pen.line(placed.origin[0] + line[0].x, y, placed.origin[0] + line[-1].x + line[-1].advance, y)
    return canvas(show, position="absolute", inset=0, pointer_events="none")


def voiced(voice: Voice, part):
    """The article in a voice, whose parts are pressed, over the rules that make it that voice."""
    tree = set_in(voice, article, WIDE, HIGH, height="100%")

    def press(event):
        found = tree.hit_test(*shown.to_local(event.x, event.y))
        while found is not None and found.key is None:
            found = found.parent
        if found is not None:
            part.set(found.key)

    def marked(pen: Graphics):
        _, y, _, high = tree.bounds(part())
        pen.no_stroke()
        pen.fill(RED)
        pen.rect(0, y, 4, high)

    shown = image(tree, on_click=press)
    sheet = voice.sheets[-1]
    far = contrast(OWN_INK, tree.find("article").inherited["variables"]["paper"])
    lost = far < 2
    return kit.figure(
        box(shown, ink_of_its_own(tree) if lost else None, canvas(marked, position="absolute", left=-10, top=0, width=4, height=HIGH), position="relative"),
        text("The teal phrase ", span(f"{far:.1f} : 1", font_weight=700, color=RED if lost else INK), ", and no sheet can mend it" if lost else "",
             classes="caption"),
        text(f"{told(sheet)}", span(f"  words of its own, over {told(series) + sum(map(told, voice.sheets[:-1]))} above it", font_size=11.5,
                                    font_weight=400, letter_spacing=0), classes="count"),
        as_written(sheet, shown=SHOWN), label=voice.name)


# What is left unsaid.

def unsaid():
    """The book as two sheets say it, beside itself with every word on every part, and which of those words a sheet has to say."""
    by_sheets = set_in(BOOK, article, WIDE, HIGH, height="100%")
    counted = silence.Counted(by_sheets, (series, book))

    def small(tree: Tree):
        picture = tree.picture()

        def show(pen: Graphics):
            pen.scale(0.55)
            pen.draw(picture)
        return canvas(show, width=0.55 * WIDE, height=0.55 * HIGH)

    def reading(value, said: str):
        return box(text(f"{value}", classes="figures"), text(said, classes="caption"), gap=2)

    return box(
        row(kit.figure(small(counted.spelled), label="All on every part"), kit.figure(small(by_sheets), label="By two sheets"),
            canvas(lambda pen: silence.said_and_taken(pen, counted), flex_grow=1, height=silence.HEAD + silence.ROW * len(counted.kin)), gap=20),
        grid(reading(counted.all_said, "words, if every part states all that it shows"),
             reading(counted.by_rule, "of them a rule states of the part: the squares"),
             reading(counted.taken, "it takes from above: the dashes"),
             reading(counted.enough, "words in the two sheets are enough for all of it"),
             reading(counted.apart, "pixels differ between the two pictures"),
             reading(f"{counted.of_ink} : 1", "words to change for another ink, on the parts and in the sheet"),
             grid_template_columns="repeat(6, 1fr)", column_gap=20),
        gap=18)


def titled(title: Title):
    """One title of the series as the series has it, and with the series a third larger, over what it says for itself."""
    def at(size: float, high: float):
        tree = Tree(212, high, stylesheet=RULES[series])
        tree.render(heading(title.title, title.lead, stylesheet=[*BOOK.rules, rule(".article", font_size=size), *title.stated()], height="100%"))
        tree.lay_out()
        return image(tree), tree.find("title").inherited["font_size"]

    (now, before), (larger, after) = at(8.5, 112), at(11.33, 146)
    words = kit.source(title.stated).strip("[]").replace("), rule(", ")\nrule(")
    grows = before != after
    return box(row(now, larger, gap=16, align_items="flex-start"),
               row(text(words or "states nothing", classes="sheet", flex_grow=1, flex_basis=0),
                   text(f"{before:.4g} to {after:.4g}", color=INK if grows else RED, font_weight=700, font_size=11.5), gap=12),
               text(title.said, classes="caption"), gap=5)


# Any text, any voice.

def crossing(content, voices, label: str, code: str):
    """A text in every voice, each as tall as it comes to there, with its height or what is said of it."""
    def cell(voice: Voice, said: str | None = None):
        tree = set_in(voice, content, WIDE, 900)
        high = round(tree.bounds("article").height)
        tree.resize(WIDE, high)
        return kit.figure(image(tree), label=voice.name if said else None, caption=said or f"{voice.name}, {high} high")

    return kit.section(label, kit.comparison((cell(*each) if type(each) is tuple else cell(each) for each in voices), columns=5), code=code, minor=True,
                       variables={"heading": 12.5})


def nights():
    """Night laid over other voices, one that it cannot turn, the word that mends it, and the two sheets the other way about."""
    pale, white = (RULES[sheet][0].declared["variables"] for sheet in (night, interface))
    field, (selector, words) = RULES[interface][2].declared["background"], written(mended)[0]
    return [
        (Voice("Night over a newspaper", (newspaper, night)), "It turns. Every color in that sheet but one is a name."),
        (Voice("Night over a poster", (poster, night)), "The red was only its paper, and goes with it."),
        (Voice("Night over an interface", (interface, night)),
         f"The list’s field is {field} and not var(paper), so night cannot reach it: {contrast(pale['ink'], field):.1f} : 1."),
        (Voice("The same, one word mended", (interface, mended, night)),
         f"{selector} background={words['background']}, and night turns the field too: {contrast(pale['ink'], pale['hair']):.1f} : 1."),
        (Voice("The order reversed: an interface over night", (book, night, interface)),
         f"The interface states its paper and no ink. Night’s ink is left on white: {contrast(pale['ink'], white['paper']):.1f} : 1."),
    ]


@sketch(size=(1440, 9160), capture_at=4.4, pixel_ratio=1.65)
def cascade():
    time, part = use_time(), signal("lead")
    is_night, turned_at = signal(False), signal(0.0)
    hour = computed(lambda: 8.5 + time() / AN_HOUR)
    since = computed(lambda: time() - turned_at())

    def turn():
        is_night.set(not is_night())
        turned_at.set(time())

    @use_frame
    def by_itself(frame: Frame):
        if frame.time - turned_at() >= EVERY:
            turn()

    def under_way() -> str:
        now = "night" if is_night() else "day"
        return f"{since():.1f} s into {now}: the words have changed, the ground has not yet. Press it." if turned_at() and since() < harbour.FADE else f"All of it is {now}. Press it."

    # A tree of night over the book that is asked and never shown.
    asked = set_in(NIGHT, article, WIDE, HIGH, height="100%").find("article")
    parts = claims.parts_of(asked)

    # The harbour, turned once as it is made, for the stills of the change.
    seen = harbour.turned()

    def still(picture):
        def show(pen: Graphics):
            pen.scale(pen.width / harbour.SIZE[0])
            pen.draw(picture)
        return canvas(show, height=110)

    # The pages.
    tree, page = web.beside()
    where = web.apart(tree, page)
    room = tide_clock(computed(lambda: clock(hour())), hour, 551, 706)
    loaded, tomorrow, moved, hit = (web.laid_out(web.document(**said)) for said in ({}, {"day": 1}, {"scrolled": 130}, {}))
    chosen = signal(web.pressed(hit, 150, 130))

    def press(event):
        found = web.pressed(hit, *driven.to_local(event.x, event.y))
        if found is not None:
            chosen.set(found)

    driven = image(hit, on_click=press)
    forms = tried()
    share, refused = -(-len(forms) // 3), {name: words for name, _, words, _ in forms}

    def mark(what: str):
        return text(what, color={"nothing": RED, "drawn": INK}.get(what, GREY), font_weight=700 if what in ("nothing", "drawn") else 400)

    def chapter(name: str, said: str, *content):
        return kit.section(name, *content, note=said, gap=26)

    return kit.stage(
        chapter("Written once, set five ways", "The article names its parts. A voice is a sheet laid over it, and states only what differs. The teal phrase states its own ink. Press a part.",
                kit.comparison(voiced(voice, part) for voice in VOICES),
                kit.section("The series, under all five", as_written(series, 5), minor=True, code="article(stylesheet=voice.rules)",
                            note="Type is stated once, on the article. Every other size is a share of it, so one number makes a voice larger."),
                kit.columns(
                    kit.section("What a sheet may leave unsaid", unsaid(), minor=True, note="A black square is stated by the series, a red one by the book."),
                    kit.section("What a single title may change", box(map(titled, TITLES), gap=16), minor=True, note="Beside each, the series a third larger."),
                    spans=(8, 4)),
                kit.section("Any text, any voice",
                            crossing(timetable, VOICES, "A timetable", "timetable()"), crossing(verse, VOICES, "A verse", "verse()"),
                            crossing(advice, nights(), "Night laid over other voices", "Voice(name, (*voice.sheets, night))"),
                            minor=True, note="Other texts with the same names for their parts. No voice was changed for them.")),
        chapter("Where a part has a word from", "A word is stated of the part, or handed down to it. Where two rules state it, one wins.",
                kit.columns(
                    kit.section("Who states, and who takes", canvas(lambda pen: claims.lanes(pen, asked, part()), height=34 + claims.ROW * len([*parts]) + 12),
                                minor=True, note="Night over the book. A dot is where a word is stated, a line how far it reaches."),
                    kit.section(computed(lambda: f"The marked part: {part()}"),
                                box(each(computed(lambda: [part()]), lambda name: claims.inspected(asked, name))), minor=True,
                                note="The last claim wins."),
                    spans=(8, 4)),
                kit.section("When two rules state one word", disputes.in_order(), kit.comparison(map(disputes.settled, disputes.DISPUTES), columns=4, row_gap=22),
                            minor=True, note="Tested in this order; the first that differs decides. Each case has the number of the test that decided it."),
                kit.section("When a word becomes a number", measures.cases(), minor=True,
                            note="Some are worked out where they are written, some where they land. Red is measured.")),
        chapter("What changes, and when", "A second sheet is laid over the first and taken away again. A part that states a transition takes its time.",
                kit.columns(
                    kit.section("A second sheet, laid over", harbour.harbour(stylesheet=[harbour.DAY, computed(lambda: harbour.NIGHT if is_night() else None)],
                                                                             on_click=turn, height=300),
                                minor=True, note=computed(under_way), code="stylesheet=[DAY, computed(…)]"),
                    kit.section("And taken away halfway", harbour.turned_back(), minor=True, note="The disc goes back from where it is."),
                    spans=(8, 4)),
                kit.section("In time, or at once",
                            grid(map(still, seen.pictures), grid_template_columns="repeat(6, 1fr)", gap=16),
                            canvas(lambda pen: harbour.in_time(pen, seen), height=22 * 6 + 74), minor=True,
                            note="The words state no transition, so they are pale while the ground is still day."),
                kit.columns(
                    kit.section("A color on its way", fade.card(is_night), minor=True, note="The ring outside the text reads the color of this frame.",
                                code=f'transition="color {fade.FADE}s {fade.EASING}"'),
                    kit.section("Every color on the way", fade.way_over(since), minor=True),
                    kit.section("A child with its own transition", fade.of_its_own(), text("On the page the child starts again in every frame, and is late.", classes="caption"),
                                minor=True),
                    spans=(6, 3, 3)),
                kit.section("Drawn again, or kept", kit.comparison(
                    *gauge.gauges(is_night, 2 * EVERY),
                    kit.figure(kit.well(gauge.scopes, height=gauge.HIGH, color=RED), label="Inside one drawing", code="with pen.state(): pen.fill(INK)",
                               caption="A state ends, and the color it stands in is back.")),
                            minor=True, note="A tide gauge, twice. A dashed line is where the harbour was turned.")),
        chapter("The same article in HTML", "A file of HTML and a file of CSS, laid out by the page engine, beside the tree.",
                kit.columns(
                    kit.section("Two makers in its flow", image(web.with_makers(room, 900, web.HIGH)), minor=True,
                                note="A drawing and a lit scene. The hand is turned by the times in the table.", code="page.image(room)"),
                    kit.section("The tree over the page",
                                row(box(image(page), image(tree, position="absolute", inset=0, mix_blend_mode="multiply"), position="relative", width=web.WIDE),
                                    canvas(web.beside_them(where), flex_grow=1, height=web.HIGH), gap=14),
                                text("In red, how much lower a part is on the tree, where each text is a whole number of units high. The page knows no "
                                     "all-small-caps, so its eyebrow is in plain letters.", classes="caption"),
                                minor=True, note="The page is red."),
                    spans=(8, 4)),
                kit.section("One document, driven", kit.comparison(
                    kit.figure(image(loaded), label="Loaded", caption=f"The page counts {loaded.count('.row')} rows."),
                    kit.figure(image(tomorrow), label="Written again", caption=f"All of it is {tomorrow.bounds('#document')[3]:.0f} high."),
                    kit.figure(image(moved), label="Moved up", caption=f"It begins {-moved.bounds('#document')[1]:.0f} above the frame."),
                    kit.figure(driven, label="Pressed", caption=computed(lambda: f"Row {chosen() + 1} of it is .hit. Press another."))), minor=True),
                kit.section("What the tree and the page each understand", kit.comparison(
                    kit.table([(name, mark(on_tree), mark(on_page)) for name, on_tree, _, on_page in forms[at:at + share]], heads=("tried", "tree", "page"))
                    for at in range(0, len(forms), share)),
                    kit.comparison(kit.figure(text(refused[name], classes="sheet"), label=f"Refused: {name}") for name in TOLD), minor=True,
                    note="Each is tried now and judged by its picture. Red was accepted and did nothing, though CSS says it should. “Ignored” did nothing, as CSS says.")),
        title="What flows down a tree",
        subtitle="One text, written once by what its parts are. How it looks is said above it.",
        stylesheet=[
            kit.STYLESHEET, *fade.SHEET, *gauge.SHEET,
            rule(".title", font_size=72),
            rule(".content", gap=48),
            rule(".heading", font_size=34, letter_spacing="-0.03em"),
            rule(".heading.minor", font_size=var("heading", 15), letter_spacing="-0.01em"),
            rule(".sheet", font_family=kit.MONO, font_size=10.5, line_height=1.35, color=INK),
            rule(".count, .figures", font_size=22, font_weight=700, letter_spacing=-0.4, font_variant_numeric="tabular-nums"),
        ],
    )
