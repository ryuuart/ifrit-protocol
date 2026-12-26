"""The passive skill screen of a game, and round it on the same sheet how its tree is made: grown, divided, set out, struck and spent.

The tree is a plan of groups. A group is a point; round it lie orbits of
fixed radius, each cut into 1, 12, 24, 72 or 144 slots; and a skill stands
in a slot. Two skills are joined by a straight line, along the orbit they
share, or on an arc of some orbit's radius. A small skill is a picture in a
thin ring; a named one is half as wide again; a pillar is twice as wide and
stands alone at the end of one line. Six roads begin on the rim of a painted
medallion, sixty degrees apart, and a calling has a small tree of its own on
the painting.

Nothing on the ground gives light but what is taken, and one cold light falls
from the upper left. Untaken metal is dull and its picture grey; what the next
point could be spent on has a brass frame; a way that is looked at is blue all
at once; what is paid for is gold, or red and green where it is of one weapon
set alone; a named skill that is taken lights the picture behind its cluster;
what a search finds blinks white at its frame. A build is paid for a point at a
time, an attribute is chosen out of three wherever the way takes one, and then
all of it is given back from its tips inward.

Round the screen stand twelve figures on one grid. Those at the left and under it say how the tree is made, those at the
right how it is used, and along the foot is the build, point by point. The numbers of the figures stand on the frame of the
screen too, each on a line from the place that its figure explains. One clock moves the screen and the figures.

The pointer over any skill shows its card and the nearest way to it.

The tree is grown, and is in passive_tree/tree.json. It is grown again by

    python sketches/passive_tree/grow.py        the same tree
    python sketches/passive_tree/grow.py 7      another

EDIT THESE FIRST
  HOUR: which of the six gates it begins at, clockwise from the top. The view, the goals and the costs follow.
  BUILD, AIM: what is gone for, in order, and whose points pay: common, one weapon set's, or the calling's. A subject
    ("venom"), "named", "setting" or "pillar" is the nearest of those not yet taken, one that is in view before one that
    is not; the name of a skill is that one.
  SEARCH: the word that is looked for on every card.
  SCALE: how large the tree is seen, in pixels to a unit of it.
  LOOK, PACE, ASKS, HOLD, BACK: seconds a goal is looked at, a point takes, the first attribute is thought about, the
    last goal is held, and a point takes to be given back.
  GOLD, WAY, FIRST, SECOND, NEXT, IRON: what is taken, looked at, of either set, within reach, and not taken.
"""

from collections import Counter
from functools import cache
from itertools import pairwise, product
from math import cos, dist, hypot, pi, sin, tau
from textwrap import wrap

from passive_tree.account import account
from passive_tree.dividing import dividing, worked
from passive_tree.growing import MAIN, growing, on_sheet
from passive_tree.medallion import INNER, OUTER, SEEN, THROUGH, gate, medallion, polar
from passive_tree.metal import FRAMES, bar, lit, reach_of, relief, struck
from passive_tree.page import FACE, SCREEN, Colors, Showing, Tie, moulding, numeral, ties
from passive_tree.page import HEIGHT as SHEET_HEIGHT
from passive_tree.page import WIDTH as SHEET_WIDTH
from passive_tree.pictures import ATTRIBUTES, emblem, put, seen_of
from passive_tree.picturing import picturing
from passive_tree.play import Play
from passive_tree.setting_out import forms, hanging, middle_of, set_out_from, setting_out
from passive_tree.striking import metal, states
from passive_tree.telling import key, title, told
from passive_tree.tree import (
    ATTRIBUTE,
    GATE,
    GREATER,
    JOINED,
    LESSER,
    LINES,
    MARK,
    NAMED,
    PILLAR,
    SETTING,
    SKILLS,
    SMALL,
    SUBJECTS,
    TREE,
    WORDS,
)
from passive_tree.walking import given_back, searched
from sigil.color import mix, with_alpha
from sigil.elements import box, canvas, row, rule, span, text
from sigil.motion import clamp, smoothstep
from sigil.signals import computed, each, signal, when

from sigil import Frame, Gradient, Graphics, Path, sketch, use_frame, use_time

HOUR = 1
BUILD = [("slip", "common"), ("snare", "common"), ("hours", "calling"), ("ruin", "common"), ("named", "common"), ("staff", "calling"),
         ("setting", "common"), ("bow", "common"), ("haste", "common"), ("bow", "common"), ("hours", "common"),
         ("hound", "first"), ("hours", "first"), ("ruin", "second"), ("named", "second")]
AIM = "pillar"
SEARCH = "Venom"
SCALE = 0.168
BEGINS, LOOK, PACE, ASKS, HOLD, BACK = 0.4, 0.25, 0.14, 1.4, 5.0, 0.06

GROUND, IRON, DIM, NEXT = "#0a0a0b", "#625c52", "#5f5a50", "#6e5b36"
GOLD, WAY, FIRST, SECOND, FOUND = "#f2c14e", "#5b8dff", "#f0503a", "#4fc46a", "#ffffff"
CREAM, ASH, STAT, SAYING = "#f8e6ca", "#9c917c", "#9b9ef8", "#c9743a"

# Points beyond one for each level are given for tasks. Giving a point back costs so much for each level the player has.
FOR_TASKS, PRICE_A_LEVEL, PURSE, OF_THE_CALLING = 9, 12, 52480, 8
# How far a stone reaches from the setting it is in.
REACH = 966

WIDTH, FIELD = round(SCREEN.width), round(SCREEN.height)
COUNTER, LENS, TITLE = (WIDTH - 214, 14, 200, 128), (WIDTH - 214 - 214, 14, 204, 34), (14, 14, 200, 34)


def looked_from():
    """The middle of what is in view: on from the middle of the tree toward the gate the build begins at. To either side it
    goes as far as leaves the whole medallion in view, and for a gate straight up or down far enough to have half of it."""
    turn = tau * HOUR / 6
    side = 1 if sin(turn) > 0.1 else -1 if sin(turn) < -0.1 else 0
    return side * max(WIDTH / SCALE / 2 - 2140, 0), -cos(turn) ** 5 * (FIELD / SCALE / 2 - 100)


MIDDLE = looked_from()


def to_page(point):
    return (point[0] - MIDDLE[0]) * SCALE + WIDTH / 2, (point[1] - MIDDLE[1]) * SCALE + FIELD / 2


def into_view(pen):
    pen.translate(*to_page((0, 0)))
    pen.scale(SCALE)


def shown(point, margin=0):
    x, y = to_page(point)
    return -margin < x < WIDTH + margin and -margin < y < FIELD + margin


def at_home(skill):
    """Whether a skill is well inside of what is in view, and none of the plates lies over it."""
    x, y = to_page(skill.at)
    return 40 < x < WIDTH - 60 and 40 < y < FIELD - 50 and not any(
        left - 40 < x < left + wide + 40 and y < top + tall + 40 for left, top, wide, tall in (COUNTER, LENS, TITLE))


HANDS = {"common": GOLD, "calling": GOLD, "first": FIRST, "second": SECOND}
PLAY = Play(HOUR, BUILD, AIM, at_home, begins=BEGINS, look=LOOK, pace=PACE, asks=ASKS, hold=HOLD, back=BACK)
CAPTURE = PLAY.aims[-1].begins + 3.25
SPENDS = Counter(PLAY.hands[one] for one in PLAY.taken_at)
# The build takes all there is, so that before its last goal just what the way there costs is left. A set has a point or two over.
POOLS = {"common": SPENDS["common"], "first": max(SPENDS["first"], SPENDS["second"]) + 2,
         "second": max(SPENDS["first"], SPENDS["second"]) + 2, "calling": max(OF_THE_CALLING, SPENDS["calling"])}
LEVEL = max(POOLS["common"] - FOR_TASKS + 1, 1)
PRICE = LEVEL * PRICE_A_LEVEL


VISIBLE = [one for one, skill in enumerate(SKILLS) if shown(skill.at, 20)]
VISIBLE_LINES = [line for line in LINES if shown(line.start, 160) or shown(line.end, 160)]
BEHIND = [picture for picture in TREE["pictures"] if shown(picture[:2], picture[2] * SCALE)]


# The tree on the screen: first as it is with nothing taken, then what is lit on it.

def by_look(skills, awake, chosen=None):
    """The places of skills by what is seen in their wells, so that each look is drawn once for all that have it."""
    looks = {}
    for one in skills:
        looks.setdefault((SKILLS[one].kind, seen_of(SKILLS[one], awake, (chosen or {}).get(one))), []).append(SKILLS[one].at)
    return looks


def cold_line(pen, line):
    pen.no_fill()
    for paint, width in ((GROUND, 24), (DIM, 9)):
        pen.stroke(paint)
        pen.stroke_width(width)
        pen.path(line.path)


def chart():
    """All of the tree that is in view, untaken: its colours, and how high it stands."""
    cold, stands = Graphics(WIDTH, FIELD), Graphics(WIDTH, FIELD)
    for pen, color in (cold, GROUND), (stands, "#000000"):
        pen.no_stroke()
        pen.fill(color)
        pen.rect(0, 0, WIDTH, FIELD)
        into_view(pen)
    for x, y, size, name, _, _ in BEHIND:
        with cold.state():
            cold.translate(x, y)
            emblem(cold, name, size, "#8f9db84d", 0.9, "#8f9db80a")
    medallion(cold, stands, HOUR % 6, lambda line: cold_line(cold, line))
    for line in VISIBLE_LINES:
        if line not in THROUGH:
            cold_line(cold, line)
    for (kind, seen), places in by_look(VISIBLE, False).items():
        cold.instances(struck(kind, "flat"), places, tint=[IRON] * len(places))
        put(cold, seen, kind, places)
        stands.instances(struck(kind, "flat"), places, tint=["#000000"] * len(places))
        stands.instances(struck(kind, "raised"), places)
    return cold, stands


def light_lines(dress, glow, lines, color, strength=1.0):
    def lay(of):
        for line in of:
            dress.no_fill()
            dress.stroke([(mix(color, "#ffffff", 0.3), 5), (color, 12)])
            dress.path(line.path)
            glow.no_fill()
            glow.stroke(with_alpha(color, 0.85 * strength))
            glow.stroke_width(20)
            glow.path(line.path)

    lines = set(lines)
    lay(lines - THROUGH)
    if through := lines & THROUGH:
        with dress.layer(clip=SEEN), glow.layer(clip=SEEN):
            lay(through)


def light_skills(dress, glow, skills, color, chosen=None, strength=1.0, taken=True):
    # A setting that is only looked at has no stone in it yet.
    bare = [one for one in skills if SKILLS[one].kind == SETTING and not taken]
    looks = [*by_look([one for one in skills if one not in bare], True, chosen).items(), *by_look(bare, False).items()]
    for (kind, seen), places in looks:
        dress.instances(struck(kind, "flat"), places, tint=[color] * len(places))
        put(dress, seen, kind, places)
        glow.instances(struck(kind, "bare"), places, tint=[with_alpha(color, 0.55 * strength)] * len(places))


def light_picture(dress, glow, behind, now):
    """The picture behind a cluster, its light coming from the named skill of it that was taken last."""
    x, y, size, name, subject, named = behind
    ages = {one: now[one] for one in named if one in now}
    if not ages:
        return
    latest = min(ages, key=ages.get)
    rises = min(ages[latest] / 0.6, 1)
    hue = mix(SUBJECTS[subject]["hue"], HANDS[PLAY.hands[latest]], 0.22)
    across, down = ((to - from_) / size * 100 for to, from_ in zip(SKILLS[latest].at, (x, y)))
    for pen, bright, weight, ground in (dress, 0.80, 1.15, 0.30), (glow, 0.40, 2.6, 0.10):
        with pen.state():
            pen.translate(x, y)
            line, fill = (Gradient.radial(across, down, reach, [(with_alpha(hue, alpha * rises), 0), (with_alpha(hue, alpha * rises * far), 1)])
                          for reach, alpha, far in ((105, bright, 0.42), (95, ground, 0.12)))
            emblem(pen, name, size, line, weight, fill)


def state(dress, glow, time, hovered=None):
    """Everything on the tree that is not as it was made: what is taken, what may be next, what is looked at."""
    now, settled = PLAY.taken(time), PLAY.settled(time)
    for behind in BEHIND:
        light_picture(dress, glow, behind, now)
    # The gate of the beginning whose tree this is stands gilt.
    for pen, color, width in (dress, with_alpha(GOLD, 0.42), 34), (glow, with_alpha(GOLD, 0.22), 34):
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        pen.path(gate(HOUR))
    way = PLAY.way(time, now, hovered)
    nearby = [one for one in PLAY.next_to(now) if one not in way and shown(SKILLS[one].at, 20)]
    for (kind, seen), places in by_look(nearby, False).items():
        dress.instances(struck(kind, "flat"), places, tint=[NEXT] * len(places))
        put(dress, seen, kind, places)
    worn = {}
    for one in now:
        worn.setdefault(HANDS[PLAY.hands[one]], []).append(one)
    for color, mine in worn.items():
        # A line is of the set that its further end is of, so the way out of the common trunk is the set's already.
        light_lines(dress, glow, [line for one in mine for other, line in JOINED[one].items()
                                  if other in now and HANDS[PLAY.hands[other]] in (color, GOLD)], color)
    light_lines(dress, glow, [JOINED[one][other] for one, other in pairwise(way) if other not in now], WAY)
    for one in now:
        if SKILLS[one].kind == SETTING:
            for pen, color, width in (dress, "#5fd39b", 5), (glow, "#5fd39b60", 16):
                pen.no_fill()
                pen.stroke(color)
                pen.stroke_width(width)
                pen.stroke_dasharray((34, 22))
                pen.circle(*SKILLS[one].at, REACH)
                pen.stroke_dasharray(None)
    for color, mine in worn.items():
        light_skills(dress, glow, mine, color, settled)
    light_skills(dress, glow, [one for one in way if one not in now], WAY, taken=False)
    # A point that has just been spent flares at its frame.
    for one, age in now.items():
        if 0 <= age < 0.5 and one in PLAY.taken_at:
            glow.no_fill()
            glow.stroke(with_alpha("#fff2cf", (1 - age / 0.5) ** 2))
            glow.stroke_width(40)
            glow.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + 10 + 60 * age)



def says(skill, word):
    """Whether a word is in the name of a skill or on its card."""
    return word.lower() in " ".join((skill.name, *skill.lines)).replace("[", "").replace("]", "").lower()


FOUND_SKILLS = [one for one in VISIBLE if SKILLS[one].kind not in (GATE, MARK) and says(SKILLS[one], SEARCH)]
TYPES = PLAY.aims[-1].begins + 1.3, PLAY.aims[-1].begins + HOLD  # when the word is written, and when it is wiped out again
KEY = 0.12


def typed(time):
    return SEARCH[:max(0, int((time - TYPES[0]) / KEY))] if TYPES[0] <= time < TYPES[1] else ""


def rings(pen):
    """A soft white ring at the frame of each skill that the search finds."""
    into_view(pen)
    pen.no_fill()
    pen.stroke([(with_alpha(FOUND, alpha), width) for alpha, width in ((0.95, 4), (0.2, 13), (0.1, 24), (0.06, 38), (0.03, 54))])
    for one in FOUND_SKILLS:
        pen.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + (24 if SKILLS[one].kind in (SMALL, ATTRIBUTE) else 36))


# The choice an attribute asks: a ring whose nearest place is the skill itself, and the three it may be at the other places.
CHOICE, DISC = 190, 290  # how far the four places are from the middle of the ring, and the dark ground they lie on


def choice_middle(one):
    """Where the ring lies: on from the skill, away from the medallion."""
    x, y = SKILLS[one].at
    away = hypot(x, y)
    return x + x / away * CHOICE, y + y / away * CHOICE


def choice_at(one, which):
    """Where one of the three is on the ring, from the middle of that."""
    x, y = SKILLS[one].at
    turn = (which + 1) * pi / 2
    across, down = -x / hypot(x, y) * CHOICE, -y / hypot(x, y) * CHOICE
    return across * cos(turn) - down * sin(turn), across * sin(turn) + down * cos(turn)


def choosing(one, share):
    """The ring of three, as a picture lit on its own: it lies over whatever of the tree is under it."""
    size = 2 * DISC * SCALE
    pens = [Graphics(size, size) for _ in range(4)]
    cold, stands, dress, glow = pens
    for pen in pens:
        pen.translate(size / 2, size / 2)
        pen.scale(SCALE)
        pen.no_stroke()
    cold.fill("#0c0c0f")
    cold.circle(0, 0, DISC)
    stands.fill("#000000")
    stands.circle(0, 0, DISC)
    cold.no_fill()
    cold.stroke(NEXT)
    for reach, width in ((CHOICE, 13), (DISC - 12, 16)):
        cold.stroke_width(width)
        cold.circle(0, 0, reach)
        bar(stands, Path.circle(0, 0, reach), width, 0.1, 0.6)
    for which, attribute in enumerate(ATTRIBUTES):
        at, picked = [choice_at(one, which)], share() > 0.55 and attribute == PLAY.chosen[one]
        cold.instances(struck(ATTRIBUTE, "flat"), at, tint=[NEXT], scale=1.5)
        stands.instances(struck(ATTRIBUTE, "raised"), at, scale=1.5)
        seen = seen_of(SKILLS[one], picked or share() <= 0.55, attribute)
        dress.instances(seen, at, scale=1.5)
        if picked:
            dress.instances(struck(ATTRIBUTE, "bare"), at, tint=[GOLD], scale=1.5)
            glow.instances(struck(ATTRIBUTE, "bare"), at, tint=[with_alpha(GOLD, 0.8)], scale=1.5)
    stem = tuple(part - middle for part, middle in zip(SKILLS[one].at, choice_middle(one)))
    dress.instances(struck(ATTRIBUTE, "flat"), [stem], tint=[HANDS[PLAY.hands[one]]])
    dress.instances(seen_of(SKILLS[one], True), [stem])
    return lit(cold, relief(stands), stands, dress, glow, (size, size))


# What lies over the tree.

SHEET = [
    rule(".page", font_family=FACE, color=ASH, font_size=12, font_variant_numeric="lining-nums"),
    rule(".plate", background="#08080af2", border=(1, "solid", "#5b4c31"), outline=(1, "solid", "#000000")),
    rule(".card", position="absolute", padding="10px 14px 12px", align_items="center", text_align="center", gap=2),
    rule(".name", font_size=18, color=CREAM, line_height=1.2),
    rule(".kind", font_size=10.5, color=ASH, margin="0 0 5px"),
    rule(".stat", font_size=12.5, color=STAT, line_height=1.34),
    rule(".saying", font_size=12.5, font_style="italic", color=SAYING, line_height=1.32, margin="7px 0 0"),
    rule(".cost", font_size=11.5, color="#a9c4ff", margin="8px 0 0"),
]
CARD = 224


def said_on(one, taken, settled):
    """The name and the lines of a skill's card."""
    skill = SKILLS[one]
    if skill.kind == ATTRIBUTE and one in settled:
        return skill.name, [WORDS["attribute"]["chosen"].format(settled[one].title())]
    if skill.kind == SETTING and taken:
        return WORDS["stone"]["name"], [line.format(reach=REACH) for line in WORDS["stone"]["lines"]]
    return skill.name, skill.lines


def along(line, count=7):
    return [line.path.point_at_length(line.path.length() * at / (count - 1))[:2] for at in range(count)]


@cache
def card_place(one, way, taken):
    """Which corner of a card is put where: of the places round a skill, near and a little further off, the one from which
    it hides least of what matters.

    That is the way to the skill, what is ``taken`` already, what the search finds, and the skill's own cluster. It never
    goes under a plate."""
    skill = SKILLS[one]
    x, y = to_page(skill.at)
    clear = reach_of(skill.kind) * SCALE + 9
    lines = [line.replace("[", "").replace("]", "") for line in (*skill.lines, skill.saying or "")]
    tall = 98 + 17 * sum(len(wrap(line, 31)) for line in lines) + (9 if skill.saying else 0)
    keep = [(to_page(point), 6) for first, second in pairwise(way) for point in along(JOINED[first][second])]
    keep += [(to_page(SKILLS[other].at), 3) for other in taken]
    keep += [(to_page(point), 1) for other in taken for beside, line in JOINED[other].items() if beside in taken
             for point in along(line, 5)]
    keep += [(to_page(SKILLS[other].at), 3) for other in FOUND_SKILLS]
    # A pillar stands by itself, and what is about it is no cluster of its own; but no other pillar is hidden either.
    if skill.kind != PILLAR:
        keep += [(to_page(SKILLS[other].at), 2) for other in VISIBLE if dist(SKILLS[other].at, skill.at) < 560]
    keep += [(to_page(SKILLS[other].at), 4) for other in VISIBLE if SKILLS[other].kind == PILLAR]
    # Nor the gate it all began at, nor the ring of three that an attribute on the way is going to ask with.
    keep += [(to_page(polar((INNER + OUTER) / 2, 60 * HOUR + turn)), 2) for turn in range(-28, 29, 4)]
    keep += [(to_page(choice_middle(other)), 6) for other in way if SKILLS[other].kind == ATTRIBUTE]
    best = None
    for turn, off in product(range(24), (0, 18, 40, 70, 105, 145)):
        across, down = sin(tau * turn / 24), -cos(tau * turn / 24)
        # The card touches a round about the skill with the side or the corner that faces it.
        left = x + across * (clear + off) + (across - 1) * CARD / 2
        top = y + down * (clear + off) + (down - 1) * tall / 2
        left = clamp(left, 14, WIDTH - CARD - 14)
        under = max([14, *(py + high + 10 for px, py, wide, high in (COUNTER, LENS, TITLE) if px - CARD - 8 < left < px + wide + 8)])
        top = clamp(top, under, FIELD - tall - 14)
        hides = sum(weight for (px, py), weight in keep if left - 9 < px < left + CARD + 9 and top - 9 < py < top + tall + 9)
        hides += 60 * (abs(left + CARD / 2 - x) < CARD / 2 + clear - 4 and abs(top + tall / 2 - y) < tall / 2 + clear - 4)
        hides += 0.4 * (abs(across) < 0.5) + 0.05 * off
        if best is None or hides < best[0]:
            above = down < -0.3 and top > under
            best = hides, left, top + tall if above else top, above
    _, left, edge, above = best
    return {"left": left, **({"bottom": FIELD - edge} if above else {"top": edge})}


def with_key_words(line):
    """A line of a card, with the words underlined that a player may ask the meaning of."""
    pieces = line.replace("]", "[").split("[")
    return [span(piece, text_decoration="underline 0.8px", text_underline_offset=2) if at % 2 else piece
            for at, piece in enumerate(pieces) if piece]


def tells(one, taken, costs, settled, beside):
    """The card of a skill: its name, what kind it is, a line for each thing it gives, a pillar's saying, and what the way to it costs."""
    skill = SKILLS[one]
    kind = {LESSER: "small", GREATER: "named"}.get(skill.kind, TREE["kinds"][skill.kind])
    name, lines = said_on(one, taken, settled)
    return box(text(name, classes="name"), text(WORDS["kinds"][kind] if name != WORDS["stone"]["name"] else "Stone", classes="kind"),
               [text(with_key_words(line), classes="stat") for line in lines],
               text(skill.saying, classes="saying") if skill.saying else None,
               when(computed(lambda: costs() > 0), lambda: text(
                   computed(lambda: f"{costs()} point{'s' * (costs() != 1)} to take"), classes="cost")),
               # The card carries the number of the figure that takes it apart.
               box(numeral(10, COLORS), position="absolute", right=6, top=6),
               classes="plate card", width=CARD, **card_place(one, *beside))


def furniture(spent, hand, word):
    """What stands in the corner: the points that are left, what is spent of each purse of them, and the search beside it."""
    def purse(label, name, color):
        return row(text(label, color=color if name != "calling" else ASH, font_size=12.5, flex=1),
                   text(computed(lambda: f"{spent()[name]}"), color=CREAM, font_size=13.5),
                   text(f"of {POOLS[name]}", font_size=11.5, width=38, text_align="right"), align_items="baseline", gap=5,
                   padding="1px 7px", background=computed(lambda: with_alpha(color, 0.17) if hand() == name else "#00000000"))

    def lens(pen):
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(1.4)
        pen.circle(6, 6, 4.4)
        pen.line(9.4, 9.4, 13.5, 13.5)

    left, top, wide, tall = COUNTER
    return [
        box(row(box(text("Points left", font_size=12.5, color=CREAM),
                    text(computed(lambda: f"{spent()['common']} of {POOLS['common']} spent"), font_size=11.5)),
                text(computed(lambda: str(POOLS["common"] - spent()["common"])), font_size=36, color=CREAM, line_height=1),
                justify_content="space-between", align_items="center", padding="0 7px 6px"),
            purse("Weapons I", "first", FIRST), purse("Weapons II", "second", SECOND), purse("Calling", "calling", GOLD),
            classes="plate", position="absolute", left=left, top=top, width=wide, height=tall, padding="9px 5px 6px", gap=1,
            justify_content="space-between"),
        row(canvas(lens, width=15, height=15),
            row(text(computed(lambda: word() or "Search"), color=computed(lambda: CREAM if word() else "#6f6654"), font_size=13),
                box(width=1, height=14, background=computed(lambda: CREAM if word() else "#00000000")), gap=1, align_items="center", flex=1),
            text(computed(lambda: f"{len(FOUND_SKILLS)} found" if word() == SEARCH else ""), font_size=11.5),
            classes="plate", position="absolute", left=LENS[0], top=LENS[1], width=LENS[2], height=LENS[3], padding="0 11px", gap=9,
            align_items="center"),
        row(text("Passive Skills", color=CREAM, font_size=15), text(f"level {LEVEL}", font_size=12), justify_content="space-between",
            classes="plate", position="absolute", left=TITLE[0], top=TITLE[1], width=TITLE[2], height=TITLE[3], padding="0 12px",
            align_items="center")]


def refunding(time):
    """What giving back costs so far, in the coin of the game, under the medallion while it is done, and the coin that is left."""
    many = len(PLAY.given_at)
    given = computed(lambda: sum(at <= time() % PLAY.round for at in PLAY.given_at.values()))
    paid = computed(lambda: time() % PLAY.round >= PLAY.applied)
    first = min(PLAY.given_at.values())
    return when(computed(lambda: time() % PLAY.round >= first), lambda: row(
        text(computed(lambda: f"{given()} points given back"), width=150, color=CREAM, font_size=13),
        text(computed(lambda: f"{PRICE} gold each"), width=84),
        text(computed(lambda: f"{given() * PRICE:,}"), color=GOLD, font_size=17, width=56, text_align="right"),
        text(computed(lambda: f"of {PURSE:,}" if not paid() else f"{PURSE - many * PRICE:,} left"), width=86),
        text(computed(lambda: "Apply" if not paid() else "Applied"), width=62, text_align="center", padding="2px 0", border=(1, "solid", "#6d5b3c"),
             color=computed(lambda: "#17120a" if paid() else CREAM if given() == many else "#6f644f"),
             background=computed(lambda: GOLD if paid() else "#00000000")),
        classes="plate", position="absolute", top=FIELD - 54, left=to_page((0, 0))[0] - 250, width=500, height=38, padding="0 14px", gap=9,
        align_items="center"))


def pointer(pen, time):
    """The hand of the player, going from one goal to the next, and to the attribute that is chosen on the way."""
    def reach(place, goal, since):
        share = float(smoothstep(-0.3, 0.0, since))
        return tuple(from_ + (to - from_) * share for from_, to in zip(place, goal))

    # The tip lies at the rim of the skill it points to, so that it hides nothing of the picture.
    def rim(one):
        x, y = to_page(SKILLS[one].at)
        away = (FRAMES[SKILLS[one].kind][0] + 22) * SCALE
        return x + away * 0.72, y + away * 0.72

    place = rim(PLAY.gate)
    for aim in PLAY.aims:
        place = reach(place, rim(aim.goal), time - aim.begins)
    for one, asked in PLAY.asked_at.items():
        ends = asked + PLAY.asking(one)
        if asked - 0.05 < time < ends + 0.3:
            middle = choice_middle(one)
            across, down = choice_at(one, list(ATTRIBUTES).index(PLAY.chosen[one]))
            goal = to_page((middle[0] + across + 24, middle[1] + down + 24))
            place = reach(place, goal, time - asked - 0.45 * PLAY.asking(one)) if time < ends else reach(goal, place, time - ends - 0.3)
    if time >= PLAY.all_taken:
        place = reach(place, (to_page((0, 0))[0] + 232, FIELD - 26), time - min(PLAY.given_at.values()))
    pen.translate(*place)
    dart = Path.polygon([(0, 0), (4.6, 18.5), (8, 11.8), (15.4, 10.6)])
    pen.stroke("#0a0908")
    pen.stroke_width(2.6)
    pen.fill(Gradient.linear(0, 0, 12, 14, [("#fff4d8", 0), ("#b79b64", 0.55), ("#6b5733", 1)]))
    pen.path(dart)
    pen.stroke("#f8e6ca")
    pen.stroke_width(0.7)
    pen.path(dart)


COLORS = Colors(GROUND, IRON, DIM, NEXT, GOLD, WAY, FIRST, SECOND, FOUND, CREAM, ASH, STAT, SAYING)
CLUSTER = set_out_from(PLAY, at_home, to_page)


def explained():
    """The places of the screen that the figures are of, each with the numbers of its figures."""
    def on(numbers, one, side):
        return Tie(numbers, *to_page(SKILLS[one].at), reach_of(SKILLS[one].kind) * SCALE + 3, side)

    aim, x = PLAY.aims[-1], to_page(middle_of(CLUSTER))[0]
    # A frame that stays iron, near the right edge and under all that the last goal has its line and its card beside.
    untaken = max((one for one in VISIBLE if SKILLS[one].kind in (PILLAR, NAMED) and one not in PLAY.taken_at and FIELD * 0.5 < to_page(SKILLS[one].at)[1] < FIELD - 60
                   and to_page(SKILLS[one].at)[0] < WIDTH - 40), key=lambda one: (SKILLS[one].kind == PILLAR, to_page(SKILLS[one].at)[0]))
    foot = max(to_page(SKILLS[one].at)[1] + reach_of(SKILLS[one].kind) * SCALE for one in CLUSTER.skills)
    return [Tie((1,), 0, on_sheet(MIDDLE[1]) - SCREEN.top, 0, "left"), on((2,), worked(), "left"), on((3,), PICTURED, "left"),
            Tie((4, 5, 6), x, foot + 4, 0, "foot"), Tie((12,), COUNTER[0] + COUNTER[2], COUNTER[1] + 40, 3, "right"),
            on((8,), aim.way[-2], "right"), on((9,), aim.goal, "right"), on((7, 11), untaken, "right")]


def first_pictured():
    """The named skill whose picture is made first: of the calling's that the build takes, the one nearest the left of the screen."""
    named = [one for one in PLAY.taken_at if SKILLS[one].kind == GREATER] or [one for one in VISIBLE if SKILLS[one].kind == GREATER]
    return min(named, key=lambda one: SKILLS[one].at[0])


PICTURED = first_pictured()


@sketch(size=(SHEET_WIDTH, SHEET_HEIGHT), capture_at=CAPTURE, pixel_ratio=2, tags=("Interfaces/Game", "Geometry/Diagrams"))
def passive_tree():
    time = use_time()
    hovered = signal(None)
    cold, stands = chart()
    leaning = relief(stands)
    dress, glow = Graphics(WIDTH, FIELD), Graphics(WIDTH, FIELD)
    moment = computed(lambda: PLAY.moment(time()))
    now = computed(lambda: PLAY.taken(moment()))

    def tree():
        for pen in (dress, glow):
            pen.clear()
        with dress.state(), glow.state():
            into_view(dress)
            into_view(glow)
            state(dress, glow, moment(), hovered())
        return lit(cold, leaning, stands, dress, glow, (WIDTH, FIELD))

    def spoken_of():
        """The skill the card is of, and whether it is taken: the one under the pointer, or the one the round goes for."""
        aim = PLAY.aim(time() % PLAY.round)
        one = hovered() if hovered() is not None else aim.goal if aim else None
        return [] if one is None else [(one, one in now())]

    spoken_of = computed(spoken_of)

    def beside():
        """What a card keeps clear of: the way to its skill, and what was taken when it was first gone for, so that it stays put."""
        aim = PLAY.aim(time.peek() % PLAY.round)
        if hovered.peek() is None and aim:
            return tuple(aim.way), frozenset(PLAY.taken(aim.begins))
        return tuple(way.peek()), frozenset(now.peek())

    way = computed(lambda: PLAY.way(time() % PLAY.round, now(), hovered()))
    costs = computed(lambda: sum(one not in now() for one in way()))
    asked = computed(lambda: [found[0]] if (found := PLAY.open(time() % PLAY.round)) else [])
    share = computed(lambda: (PLAY.open(time() % PLAY.round) or (None, 1.0))[1])

    def spent():
        paid = Counter(PLAY.hands[one] for one in now() if one in PLAY.taken_at)
        return {hand: paid[hand] for hand in HANDS}

    spent = computed(spent)
    hand = computed(lambda: aim.hand if (aim := PLAY.aim(time() % PLAY.round)) else None)
    reaches = [(one, *to_page(SKILLS[one].at), FRAMES[SKILLS[one].kind][0] * SCALE + 6)
               for one in VISIBLE if SKILLS[one].kind not in (GATE, MARK)]

    @use_frame
    def feel(frame: Frame):
        """The skill under the pointer, found among those in view: they are drawn, and no element of the page is one of them."""
        x, y = frame.pointer.x - SCREEN.left, frame.pointer.y - SCREEN.top
        near = frame.pointer.inside and 0 <= x < WIDTH and 0 <= y < FIELD
        hovered.set(next((one for one, left, top, reach in reaches if hypot(x - left, y - top) < reach), None) if near else None)

    def ring(one):
        x, y = to_page(choice_middle(one))
        half = DISC * SCALE
        return box(position="absolute", left=x - half, top=y - half, width=2 * half, height=2 * half, border_radius=half, overflow="hidden",
                   background=computed(lambda: choosing(one, share)))

    word = computed(lambda: typed(time() % PLAY.round))
    searching = computed(lambda: word() == SEARCH)
    settled = computed(lambda: PLAY.settled(moment()))
    showing = Showing(PLAY, COLORS, HANDS, SCALE, MIDDLE, (WIDTH / SCALE, FIELD / SCALE), PRICE,
                      [one for one in MAIN if SKILLS[one].kind != GATE and says(SKILLS[one], SEARCH)],
                      computed(lambda: time() % PLAY.round), moment, hovered, now, spoken_of, way, searching)
    lines, numbers = ties(explained(), VISIBLE, to_page, SCALE, COLORS)
    screen = box(
        box(position="absolute", left=0, top=0, width=WIDTH, height=FIELD, background=computed(tree)), lines,
        # What blinks lies over the light on a drawing of its own, so that the tree is not lit again for it.
        box(canvas(rings, position="absolute", inset=0), position="absolute", left=0, top=0, width=WIDTH, height=FIELD, overflow="hidden",
            opacity=computed(lambda: 0.5 + 0.5 * cos((time() - CAPTURE) * tau) if searching() else 0)),
        each(asked, ring), each(spoken_of, lambda of: tells(*of, costs, settled.peek(), beside())),
        *furniture(spent, hand, word), refunding(time),
        canvas(lambda pen: pointer(pen, time() % PLAY.round), position="absolute", inset=0),
        **SCREEN.where, overflow="hidden")
    main = TREE["stages"][-2]
    return box(
        *title(COLORS, "The passive tree, and its making", main["skills"], main["lines"], TREE["seed"]), key(showing),
        moulding(), screen, box(*numbers, **SCREEN.where),
        growing(1, showing), dividing(2, showing), picturing(3, showing, PICTURED, VISIBLE),
        setting_out(4, showing, CLUSTER), forms(5, showing, CLUSTER), hanging(6, showing, CLUSTER), metal(7, showing),
        searched(8, showing, VISIBLE), given_back(9, showing), told(10, showing, said_on, costs, settled),
        states(11, showing, CLUSTER, PLAY.aims[-1].goal), account(12, showing, said_on),
        classes="page", stylesheet=SHEET, background=GROUND)
