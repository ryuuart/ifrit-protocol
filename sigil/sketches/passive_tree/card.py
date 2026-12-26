"""The card of a skill: what it says, and where on the screen it is held so that it is read as that skill's and hides little."""

from itertools import pairwise
from math import cos, hypot, sin, tau
from textwrap import wrap

from sigil.elements import box, span, text
from sigil.motion import clamp
from sigil.signals import computed, when

from .choosing import choice_middle
from .medallion import INNER, OUTER, polar
from .metal import reach_of
from .page import NOTE, TITLE, WORDS, numeral, points
from .tree import (
    ATTRIBUTE,
    GREATER,
    JOINED,
    LESSER,
    NAMED,
    PILLAR,
    SETTING,
    SKILLS,
    TREE,
)
from .tree import WORDS as SAID

WIDE, LINE = 272, 33  # how wide a card is, and how many letters a line of it takes
HELD = 40  # how far from the frame of its skill a card may be, at most


def plain(line):
    return line.replace("[", "").replace("]", "")


def said_on(one, taken, settled, reach):
    """The name and the lines of a skill's card."""
    skill = SKILLS[one]
    if skill.kind == ATTRIBUTE and one in settled:
        return skill.name, [SAID["attribute"]["chosen"].format(settled[one].title())]
    if skill.kind == SETTING and taken:
        return SAID["stone"]["name"], [line.format(reach=reach) for line in SAID["stone"]["lines"]]
    return skill.name, skill.lines


def to_edge(x, y, left, top, wide, tall):
    """How far a place is from a card, or nothing where it is under it."""
    return hypot(max(left - x, 0, x - left - wide), max(top - y, 0, y - top - tall))


class Holding:
    """Where cards are held on one view: ``plates`` are never gone under, and what is ``found`` by the search is kept clear."""

    def __init__(self, view, visible, found, plates, hour):
        self.view, self.plates = view, plates
        self.around = [(one, *view.to_page(SKILLS[one].at), reach_of(SKILLS[one].kind) * view.scale) for one in visible]
        self.found = {one for one in found if one in set(visible)}
        self.gate = [(view.to_page(polar((INNER + OUTER) / 2, 60 * hour + turn)), 1.5) for turn in range(-28, 29, 4)]
        self.held = {}

    def along(self, line, count=7):
        return [self.view.to_page(line.path.point_at_length(line.path.length() * at / (count - 1))[:2]) for at in range(count)]

    def under(self, left):
        """How far down a card begins at least, for the plates that are over it."""
        return max([14, *(top + tall + 10 for at, top, wide, tall in self.plates if at - WIDE - 8 < left < at + wide + 8)])

    def place(self, one, way, taken, lines):
        key = one, way, taken, len(lines)
        if key not in self.held:
            self.held[key] = self.find(one, way, taken, lines)
        return self.held[key]

    def find(self, one, way, taken, lines):
        """The place about a skill, within ``HELD`` of its frame, from which its card hides least of what matters.

        That is the way to it, what is taken already, what the search finds and any other pillar. A place is a bad one if
        another skill that is left in sight lies nearer to the card than its own does, for the card would be read as that
        one's. Small skills that are not taken may be hidden."""
        skill = SKILLS[one]
        x, y = self.view.to_page(skill.at)
        own = reach_of(skill.kind) * self.view.scale
        tall = 92 + 21 * sum(len(wrap(plain(line), LINE)) for line in lines) + (21 * len(wrap(skill.saying, LINE + 3)) + 9 if skill.saying else 0)
        keep = [(point, 6) for first, second in pairwise(way) for point in self.along(JOINED[first][second])]
        keep += [(point, 1) for other in taken for beside, line in JOINED[other].items() if beside in taken for point in self.along(line, 5)]
        keep += [*self.gate, *((self.view.to_page(choice_middle(other)), 6) for other in way if SKILLS[other].kind == ATTRIBUTE)]
        best = None
        for step in range(48):
            turn = tau * step / 48
            across, down = sin(turn), -cos(turn)
            for off in (5, 14, 26, HELD - 2):
                # The card touches a round about the skill with the side or the corner that faces it.
                left = clamp(x + across * (own + off) + (across - 1) * WIDE / 2, 14, self.view.width - WIDE - 14)
                under = self.under(left)
                top = clamp(y + down * (own + off) + (down - 1) * tall / 2, under, self.view.height - tall - 14)
                away = to_edge(x, y, left, top, WIDE, tall) - own
                if not 2 < away <= HELD:
                    continue
                hides = sum(weight for (px, py), weight in keep if to_edge(px, py, left, top, WIDE, tall) < 8) + 0.05 * off + 0.4 * (abs(across) < 0.4)
                for other, px, py, reach in self.around:
                    if other == one:
                        continue
                    kind, apart = SKILLS[other].kind, to_edge(px, py, left, top, WIDE, tall)
                    if apart < reach:
                        hides += 9 if kind == PILLAR or other in way else 4 if other in taken or other in self.found else 1.6 if kind == NAMED else 0.7
                    elif apart - reach < away:
                        hides += 14 if kind in (PILLAR, NAMED) else 5
                if best is None or hides < best[0]:
                    above = down < -0.3 and top > under
                    best = hides, left, top + tall if above else top, above
        if best is None:
            # What is out of view has its card at the edge it is nearest to.
            left = clamp(x + own + 8, 14, self.view.width - WIDE - 14)
            return {"left": left, "top": clamp(y, self.under(left), self.view.height - tall - 14)}
        _, left, edge, above = best
        return {"left": left, **({"bottom": self.view.height - edge} if above else {"top": edge})}


CARD = {
    ".card": {"position": "absolute", "padding": "9px 13px 11px", "align_items": "center", "text_align": "center", "gap": 1},
    ".name": {"line_height": 1.16, "font_size": TITLE},
    ".kind": {"font_size": NOTE, "margin": "0 0 4px"},
    ".stat": {"font_size": WORDS, "line_height": 1.24},
    ".saying": {"font_size": WORDS, "font_style": "italic", "line_height": 1.22, "margin": "6px 0 0"},
    ".cost": {"font_size": NOTE, "margin": "6px 0 0"},
}


def with_key_words(line):
    """A line of a card, with the words underlined that a player may ask the meaning of."""
    pieces = line.replace("]", "[").split("[")
    return [span(piece, text_decoration="underline 0.8px", text_underline_offset=2) if at % 2 else piece
            for at, piece in enumerate(pieces) if piece]


def tells(one, said, costs, figure_of_it, colors, place):
    """The card of a skill: its name, what kind it is, a line for each thing it gives, a pillar's saying, and what the way to
    it costs. It carries the number of the figure that takes it apart."""
    skill, (name, lines) = SKILLS[one], said
    kind = {LESSER: "small", GREATER: "named"}.get(skill.kind, TREE["kinds"][skill.kind])
    return box(text(name, classes="name", color=colors.cream), text(SAID["kinds"][kind] if name != SAID["stone"]["name"] else "Stone", classes="kind"),
               [text(with_key_words(line), classes="stat", color=colors.gives) for line in lines],
               text(skill.saying, classes="saying", color=colors.saying) if skill.saying else None,
               when(computed(lambda: costs() > 0), lambda: text(computed(lambda: f"{points(costs())} to take"), classes="cost", color=colors.pale)),
               box(numeral(figure_of_it, colors), position="absolute", right=5, top=5),
               classes="plate card", width=WIDE, **place)
