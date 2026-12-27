"""What is written: five texts, each by what its parts are. No part of any says how it looks.

A part carries the name of what it is as its class, and those of the article
one more by which it is spoken of on the sheet, its key. The same names are
in every text, so any voice sets any of them.
"""

from sigil.elements import box, canvas, grid, row, span, text
from sigil.text import hyphenate

from .tide import clock, curve, height, later, turns, twelfths

OWN_INK = "#1f7a8c"                             # what the one phrase that states its own ink states
BOATS = [("06:40", "First ferry", "The deck is wet"), ("12:15", "Market boat", "Bring a basket"),
         ("21:50", "Last ferry", "The lamps are lit")]
MOONS = ("New or full moon: the sun pulls along, and the range is widest.",
         "Half moon: it pulls across, and the range is least.")


def said(words: str, name: str, **stated):
    return text(words, classes=name, key=stated.pop("key", name), **stated)


def waters(start: float = 0):
    """Today's four turns of the tide: which, when, and how high."""
    return grid(((text("High" if high else "Low", classes="cell", key=f"turn {at}"), text(clock(hour), classes="cell"),
                  text(f"{height(hour):.1f} m", classes="cell measure"))
                 for at, (hour, high) in enumerate(turns(start, start + 24), 1)), classes="waters", key="waters")


def article(title: str = "High water", **stated):
    return box(
        said("Tide notes 07", "eyebrow"),
        said(title, "title"),
        said("It comes some fifty minutes later every day, and nobody on the quay is surprised.", "lead"),
        box(classes="bar", key="bar"),
        canvas(curve, classes="figure", key="figure"),
        said(hyphenate("The moon goes round the way the earth turns. By the time a quay has turned once, the moon has gone on, and "
                       "the quay needs fifty minutes more to come under it again."), "body"),
        text(hyphenate("So a day of the tide is 24 hours 50 minutes long, and "), span("has two high waters in it", color=OWN_INK),
             ".", classes="body follow", key="follow"),
        said("Springs and neaps", "head"),
        box((row(text("–", classes="marker", key=f"marker {at}"), text(words, classes="item", key=f"item {at}"), classes="line")
             for at, words in enumerate(MOONS, 1)), classes="list", key="list"),
        waters(),
        box(said("The water does not come in. The quay goes round into it.", "saying"),
            said(f"Tomorrow it is {later()} minutes, not fifty: near springs the sun hurries it.", "margin"),
            classes="quote", key="quote"),
        said("Heights are over the lowest tide.", "remark accent", key="remark"),
        said("Mean lunar day 24 h 50 min 28 s", "foot"),
        classes="article", key="article", **stated)


def heading(title: str, lead: str, **stated):
    """The top of a title of the series."""
    return box(text("Tide notes", classes="eyebrow"), said(title, "title"), text(lead, classes="lead"), classes="article", key="article", **stated)


def timetable(**stated):
    return box(
        text("Harbour", classes="eyebrow"), text("Three boats", classes="title"), box(classes="bar"),
        grid(((text(hour, classes="cell measure first"), box(text(boat, classes="head entry"), text(note, classes="remark"), classes="cell"))
              for hour, boat, note in BOATS), classes="boats"),
        classes="article", key="article", **stated)


def verse(**stated):
    """Longfellow's first stanza, whose lines are his and hold in any measure."""
    lines = ("The tide rises, the tide falls,", "The twilight darkens, the curlew calls;", "Along the sea-sands damp and brown",
             "The traveller hastens toward the town,", "And the tide rises, the tide falls.")
    return box(text("Longfellow, 1880", classes="eyebrow"), text("The tide rises", classes="title"),
               box((text(line, classes="verse") for line in lines), classes="stanza"), classes="article", key="article", **stated)


def rule_of_twelfths(**stated):
    return box(
        text("Rule of twelfths", classes="eyebrow"), text("Six hours", classes="title"),
        text("How far it comes up in each of its six hours.", classes="lead"),
        grid([text(words, classes="cell heads", text_align=side) for words, side in (("hour", "left"), ("the rule", "center"), ("cosine", "right"))],
             ((text(f"{hour}", classes="cell"), text(f"{rule}", classes="cell", text_align="center"), text(f"{share:.1f}", classes="cell measure"))
              for hour, (rule, share) in enumerate(zip((1, 2, 3, 3, 2, 1), twelfths()), 1)), classes="waters"),
        classes="article", key="article", **stated)


def notice(**stated):
    """A title and a line, and nothing between them."""
    return box(text("Slack water", classes="title"), text("Eight minutes. Cross now.", classes="foot"), classes="article", key="article", **stated)


def advice(**stated):
    return box(
        text("From the pilot", classes="eyebrow"), text("Two tides", classes="title"),
        box((row(text("–", classes="marker"), text(words, classes="item"), classes="line") for words in MOONS), classes="list"),
        box(text("The water does not come in.", classes="saying"), classes="quote"), classes="article", key="article", **stated)
