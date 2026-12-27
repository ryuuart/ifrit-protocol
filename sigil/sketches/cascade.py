"""What flows down a tree: one text, written once by what its parts are, and how it looks said above it.

An article about the tide names its parts and nothing else. A sheet for the
series states type once, and five voices over it, a book, a newspaper, an
interface, a poster and night, each state only what they have otherwise. The
sections after it ask how that comes about: how much of what is seen is said
nowhere near it, which of two rules has a line, when an em or a name is
worked out, what goes over in time and what at once, what a kept picture
keeps, and where the same text as HTML and CSS comes out otherwise.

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

from cascade import claims, disputes, fade, gauge, harbour, measures, silence, web
from cascade.articles import advice, article, heading, notice, rule_of_twelfths, timetable, verse
from cascade.clock import tide_clock
from cascade.tide import clock
from cascade.trial import tried
from cascade.voices import BOOK, NIGHT, RULES, VOICES, Voice, book, interface, night, series, set_in, told, written
from sigil import Frame, Graphics, kit, sketch, use_frame, use_time
from sigil.elements import Tree, box, canvas, grid, image, row, rule, span, text
from sigil.signals import computed, each, signal

EVERY = 4
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash
WIDE, HIGH = 256, 884                           # the measure that every voice is given
TOLD = "the one after   h2 + p", "a balanced title by a rule", "a sum   calc()"    # the refusals that are shown in full
AN_HOUR = 6                                     # how many seconds an hour of the tide lasts here

TITLES = [
    ("High water", "It comes fifty minutes later every day.", lambda: []),
    ("Fog", "Nobody goes out and nobody comes in.",
     lambda: [rule(".article", variables={"paper": "#d3d6d3"}), rule(".title", font_size="3.6em", letter_spacing="-0.06em")]),
    ("The light at the end of the old pier", "It is lit by hand, by whoever is nearest.", lambda: [rule(".title", font_size="1.7em")]),
    ("Slack", "Eight minutes in which it does neither.", lambda: [rule(".title", font_size=30)]),
]


# The voices.

def as_written(sheet, columns: int = 1):
    """The rules of a sheet in their author's words, each selector over what it states."""
    rules = [box(text(selector, font_weight=700, color=INK), text(", ".join(f"{name}={value}" for name, value in words.items())), classes="written")
             for selector, words in written(sheet)]
    share = -(-len(rules) // columns)
    return grid((box(rules[at:at + share], gap=4) for at in range(0, len(rules), share)), grid_template_columns=f"repeat({columns}, minmax(0px, 1fr))",
                column_gap=20, classes="sheet")


def voiced(voice: Voice, part):
    """The article in a voice, whose parts are pressed, over the sheet that makes it that voice."""
    tree = set_in(voice, article, WIDE, HIGH, height="100%")

    def press(event):
        found = tree.hit_test(*shown.to_local(event.x, event.y))
        while found is not None and found.key is None:
            found = found.parent
        if found is not None:
            part.set(found.key)

    def marked(pen: Graphics):
        x, y, width, high = tree.bounds(part())
        pen.no_fill()
        pen.stroke([(RED, 1.5), ("#ffffff", 4.5)])
        pen.rect(x - 4, y - 4, width + 8, high + 8)

    shown = image(tree, on_click=press)
    sheet = voice.sheets[-1]
    return kit.figure(
        box(shown, canvas(marked, position="absolute", inset=0, pointer_events="none"), position="relative"),
        text(f"{told(sheet)}", span(f"  words of its own, over {told(series) + sum(map(told, voice.sheets[:-1]))} above it", font_size=11.5,
                                    font_weight=400), classes="count"),
        as_written(sheet), label=voice.name)


# What is left unsaid.

def unsaid():
    """The book as two sheets say it, beside itself with every word on every part, and which of those words a sheet has to say."""
    by_sheets = set_in(BOOK, article, WIDE, HIGH, height="100%")
    counted = silence.Counted(by_sheets)

    def small(tree: Tree):
        picture = tree.picture()

        def show(pen: Graphics):
            pen.scale(0.6)
            pen.draw(picture)
        return canvas(show, width=0.6 * WIDE, height=0.6 * HIGH)

    def reading(value, said: str):
        return box(text(f"{value}", classes="figures"), text(said, classes="caption"), gap=2)

    return box(
        row(kit.figure(small(counted.spelled), label="All on every part"), kit.figure(small(by_sheets), label="By two sheets"),
            canvas(lambda pen: silence.said_and_taken(pen, counted), flex_grow=1, height=silence.HEAD + silence.ROW * len(counted.parts)), gap=20),
        grid(reading(counted.all_said, "words, where every one of them is written on every part"),
             reading(counted.by_rule, "of them stated by a rule. The rest are the dashes, taken from above"),
             reading(counted.apart, "pixels in which the two pictures differ"),
             reading(f"{counted.of_ink} : 1", "words to change for another ink, on the parts and in the sheet"),
             grid_template_columns="repeat(4, 1fr)", column_gap=20),
        gap=18)


def titled(title: str, lead: str, said: Callable[[], list]):
    """One title of the series as the series has it, and with the series a third larger, over what it says for itself."""
    def at(size: float):
        tree = Tree(212, 134, stylesheet=RULES[series])
        tree.render(heading(title, lead, stylesheet=[*BOOK.rules, rule(".article", font_size=size), *said()], height="100%"))
        tree.lay_out()
        return image(tree), tree.find("title").inherited["font_size"]

    (now, before), (larger, after) = at(8.5), at(11.33)
    words = kit.source(said).strip("[]").replace("), rule(", ")\nrule(")
    return box(row(now, larger, gap=16),
               row(text(words or "says nothing of its own", font_family=kit.MONO, font_size=9.5, line_height=1.4, color=GREY, flex_grow=1, flex_basis=0),
                   text(f"title {before:.4g} to {after:.4g}", color=RED if before == after else INK, font_weight=700, font_size=11.5), gap=12),
               gap=6)


# Any text, any voice.

def crossing(content, voices, label: str, code: str, said: str | None = None):
    """A text in every voice, each as tall as it comes to there."""
    def cell(voice: Voice):
        tree = set_in(voice, content, WIDE, 900)
        high = round(tree.bounds("article").height)
        tree.resize(WIDE, high)
        return kit.figure(image(tree), caption=f"{voice.name}, {high} high")

    return kit.section(label, kit.comparison(map(cell, voices), columns=5), code=code, note=said, minor=True)


NIGHTS = [Voice(f"Night over {voice.name[0].lower()}{voice.name[1:]}", (*voice.sheets, night)) for voice in VOICES[:4]]
NIGHTS.append(Voice("An interface over the night", (book, night, interface)))


@sketch(size=(1440, 9860), capture_at=4.4, pixel_ratio=1.65)
def cascade():
    time, part = use_time(), signal("eyebrow")
    is_night, turned_at = signal(False), signal(0.0)
    hour = computed(lambda: 8.5 + time() / AN_HOUR)

    def turn():
        is_night.set(not is_night())
        turned_at.set(time())

    @use_frame
    def by_itself(frame: Frame):
        if frame.time - turned_at() >= EVERY:
            turn()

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
    room = tide_clock(computed(lambda: clock(hour())), hour, 551, 736)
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

    return kit.stage(
        kit.section("One article, five voices", kit.comparison(voiced(voice, part) for voice in VOICES),
                    kit.section("The series they all stand on", as_written(series, 5), minor=True, note="Type is stated once, on the article. Every size is a share of it."),
                    note="It is written once, by what its parts are. Each voice says only what it has otherwise. "
                         "The teal phrase states its own ink, which none of them reaches. Press a part.",
                    code="article(stylesheet=voice.rules)"),
        kit.columns(
            kit.section("What a sheet may leave unsaid", unsaid(), note="Black is said by the series, red by the book."),
            kit.section("What a single title may change", *(titled(*each) for each in TITLES), note="As it is, and with the series larger."),
            spans=(8, 4)),
        kit.columns(
            kit.section("Who states, and who takes", canvas(lambda pen: claims.lanes(pen, asked, part()), height=34 + claims.ROW * len([*parts]) + 12),
                        note="Night over the book. A dot is where a word is stated, a line how far it reaches."),
            kit.section(computed(lambda: f"Where the {part()} has it from"),
                        box(each(computed(lambda: [part()]), lambda name: claims.inspected(asked, name))), note="Every claim, weakest first."),
            spans=(8, 4)),
        kit.section("When two rules claim a line", disputes.in_order(), kit.comparison(map(disputes.settled, disputes.DISPUTES), columns=4, row_gap=24),
                    note="They are asked one after another, until one of them tells. The number before a case is the one that did."),
        kit.section("When a word is worked out", measures.cases(), note="Some where they are written, some where they land."),
        kit.section("Any text, any voice",
                    crossing(timetable, VOICES, "A timetable", "timetable()"), crossing(verse, VOICES, "A verse", "verse()"),
                    crossing(rule_of_twelfths, VOICES, "A table", "rule_of_twelfths()"), crossing(notice, VOICES, "A notice", "notice()"),
                    crossing(advice, NIGHTS, "Night over any of them", "Voice(name, (*voice.sheets, night))",
                             "What a sheet states in figures no night turns, and what it leaves out it takes from the one under it, as the last does its ink."),
                    note="No voice was written for any of these."),
        kit.columns(
            kit.section("A second sheet, laid over", harbour.harbour(stylesheet=[harbour.DAY, computed(lambda: harbour.NIGHT if is_night() else None)],
                                                                     on_click=turn, height=330),
                        note="Press it.", code="stylesheet=[DAY, computed(lambda: NIGHT if is_night() else None)]"),
            kit.section("And taken away on its way", harbour.turned_back(), note="The disc goes back from where it is."),
            spans=(8, 4)),
        kit.section("What goes over, and what does not",
                    grid(map(still, seen.pictures), grid_template_columns="repeat(6, 1fr)", gap=16),
                    canvas(lambda pen: harbour.in_time(pen, seen), height=22 * 6 + 74), minor=True,
                    note="Only what states a time has one. The words state none, and are the night’s before it is night."),
        kit.columns(
            kit.section("A color on its way", fade.card(is_night), note="The card is told once.", code=f'transition="color {fade.FADE}s {fade.EASING}"'),
            kit.section("Every color it has on the way", fade.way_over(computed(lambda: time() - turned_at()))),
            kit.section("A child with a time of its own", fade.of_its_own(), text("A page begins its child’s anew in every frame.", classes="caption")),
            spans=(6, 3, 3)),
        kit.columns(
            kit.section("Drawn afresh, or kept", *gauge.gauges(is_night, 2 * EVERY), note="A tide gauge, twice. It turns to night at the line."),
            kit.section("Inside a drawing", kit.well(gauge.scopes, height=404, color=RED), note="Its color is the well’s."),
            spans=(8, 4)),
        kit.columns(
            kit.section("The same article as HTML", image(web.with_makers(room, 900, web.HIGH)), note="A file of HTML, a file of CSS, and two makers in the flow.",
                        code="page.image(room)"),
            kit.section("The tree over the page",
                        row(box(image(page), image(tree, position="absolute", inset=0, mix_blend_mode="multiply"), position="relative", width=web.WIDE),
                            canvas(web.beside_them(where), flex_grow=1, height=web.HIGH), gap=14),
                        text("On the tree every text is a whole number of units high, and the parts under it move down.", classes="caption"),
                        note="The page is red."),
            spans=(8, 4)),
        kit.section("One document, driven", kit.comparison(
            kit.figure(image(loaded), label="Loaded", caption=f"The page counts {loaded.count('.row')} rows."),
            kit.figure(image(tomorrow), label="Written again", caption=f"All of it is {tomorrow.bounds('#document')[3]:.0f} high."),
            kit.figure(image(moved), label="Moved up", caption=f"It begins {-moved.bounds('#document')[1]:.0f} above the frame."),
            kit.figure(driven, label="Pressed", caption=computed(lambda: f"Row {chosen() + 1} of it is .hit. Press another.")))),
        kit.section("What each can say", kit.comparison(
            kit.table([(name, mark(on_tree), mark(on_page)) for name, on_tree, _, on_page in forms[at:at + share]], heads=("tried", "tree", "page"))
            for at in range(0, len(forms), share)),
            kit.comparison(kit.figure(text(refused[name], classes="sheet"), label=f"Refused: {name}") for name in TOLD),
            note="Tried as this sheet is made, and judged by the picture. Red is what was taken and did nothing."),
        title="What flows down a tree",
        subtitle="One text, written once by what its parts are. How it looks is said above it.",
        stylesheet=[
            kit.STYLESHEET, *fade.SHEET, *gauge.SHEET,
            rule(".title", font_size=72),
            rule(".content", gap=34),
            rule(".sheet", font_family=kit.MONO, font_size=9, line_height=1.35, color=GREY),
            rule(".count, .figures", font_size=22, font_weight=700, letter_spacing=-0.4, font_variant_numeric="tabular-nums"),
        ],
    )
