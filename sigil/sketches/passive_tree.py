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

Round the screen stand thirteen figures on one grid. Those at the left and under it say how the tree is made, those at the
right how it is used, and along the foot is the build, point by point. A place of the screen that a figure explains has its
number beside it, and the frame of the screen has it again on the side where that figure stands. One clock moves the screen
and the figures.

The pointer over any skill shows its card and the nearest way to it.

The tree is grown, and is in passive_tree/tree.json. It is grown again by

    python sketches/passive_tree/grow.py        the same tree
    python sketches/passive_tree/grow.py 7      another

EDIT THESE FIRST
  HOUR: which of the six gates it begins at, 0 to 5, clockwise from the top. The view, the goals and the costs follow.
  BUILD, AIM: what is gone for, in order, and whose points pay: "common", "first" or "second" for one weapon set's, or
    "calling". A subject ("venom"), "named", "setting" or "pillar" is the nearest of those not yet taken, one that is in
    view before one that is not; the name of a skill is that one. BUILD may be empty.
  SEARCH: the word that is looked for on every card. An empty one looks for nothing.
  SCALE: how large the tree is seen, in pixels to a unit of it, from 0.11 to 0.22.
  LOOK, PACE, ASKS, HOLD, BACK: seconds a goal is looked at, a point takes, the first attribute is thought about, the last
    goal is held while the word is written and the whole tree is looked at, and a point takes to be given back.
  GOLD, WAY, FIRST, SECOND, NEXT, IRON: what is taken, looked at, of either set, within reach, and not taken.
"""

from collections import Counter
from itertools import pairwise
from math import cos, dist, hypot, tau

from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box, canvas, rule
from sigil.motion import clamp, smoothstep
from sigil.signals import computed, each, signal

from passive_tree.account import account
from passive_tree.card import CARD, Holding, said_on, tells
from passive_tree.choosing import DISC, choice_middle, choosing
from passive_tree.dividing import dividing, worked
from passive_tree.furniture import (
    COUNTER,
    PLATES,
    REFUND,
    Hand,
    counter,
    refunding,
    search,
    whose,
)
from passive_tree.growing import growing
from passive_tree.medallion import INNER, OUTER, polar
from passive_tree.metal import FRAMES, reach_of
from passive_tree.page import (
    FACE,
    NOTE,
    NUMERAL,
    SCREEN,
    Colors,
    Mark,
    Showing,
    mark,
    moulding,
    numeral,
    on_frame,
)
from passive_tree.page import HEIGHT as SHEET_HEIGHT
from passive_tree.page import WIDTH as SHEET_WIDTH
from passive_tree.picturing import picturing
from passive_tree.play import Play
from passive_tree.ring import ring_of
from passive_tree.screen import (
    HEIGHT,
    WIDTH,
    Screen,
    drawn_back,
    found_by,
    rings,
    view_of,
)
from passive_tree.setting_out import forms, hanging, set_out_from, setting_out
from passive_tree.striking import metal, states
from passive_tree.telling import key, title, told
from passive_tree.tree import GATE, GREATER, JOINED, MARK, NAMED, PILLAR, SKILLS
from passive_tree.walking import given_back, searched

HOUR = 1
BUILD = [("slip", "common"), ("snare", "common"), ("hours", "calling"), ("ruin", "common"), ("named", "common"), ("staff", "calling"),
         ("setting", "common"), ("bow", "common"), ("haste", "common"), ("bow", "common"), ("hours", "common"),
         ("hound", "first"), ("hours", "first"), ("ruin", "second"), ("named", "second")]
AIM = "pillar"
SEARCH = "Venom"
SCALE = 0.168
BEGINS, LOOK, PACE, ASKS, HOLD, BACK = 0.4, 0.25, 0.14, 1.4, 8.0, 0.06

GROUND, IRON, DIM, NEXT = "#0a0a0b", "#625c52", "#5f5a50", "#6e5b36"
GOLD, WAY, FIRST, SECOND, FOUND = "#f2c14e", "#5b8dff", "#f0503a", "#4fc46a", "#ffffff"
CREAM, ASH, STAT, SAYING = "#f8e6ca", "#b5aa94", "#a6a9fb", "#d9824a"

# Points beyond one for each level are given for tasks. Giving a point back costs so much for each level the player has, and
# when all are given back so much is left in the purse.
FOR_TASKS, PRICE_A_LEVEL, LEFT_OVER, OF_THE_CALLING = 9, 12, 11560, 8
# How far a stone reaches from the setting it is in.
REACH = 966

HOME = view_of(HOUR, SCALE)


def at_home(skill):
    """Whether a skill is well inside of what is in view, and none of the plates lies over it."""
    x, y = HOME.to_page(skill.at)
    return 40 < x < WIDTH - 60 and 40 < y < HEIGHT - 50 and not any(
        left - 40 < x < left + wide + 40 and y < top + tall + 40 for left, top, wide, tall in PLATES)


COLORS = Colors(GROUND, IRON, DIM, NEXT, GOLD, WAY, FIRST, SECOND, FOUND, CREAM, ASH, STAT, SAYING)
HANDS = {"common": GOLD, "calling": GOLD, "first": FIRST, "second": SECOND}
PLAY = Play(HOUR, BUILD, AIM, at_home, begins=BEGINS, look=LOOK, pace=PACE, asks=ASKS, hold=HOLD, back=BACK)
if not at_home(SKILLS[PLAY.aims[-1].goal]):
    # The last goal is held in view with its card, so where none was there to be gone for the view goes on to it.
    HOME = HOME.moved_to(SKILLS[PLAY.aims[-1].goal].at, PLATES)
SPENDS = Counter(PLAY.hands[one] for one in PLAY.taken_at)
# The build takes all there is, so that before its last goal just what the way there costs is left. A set has a point or two over.
POOLS = {"common": SPENDS["common"], "first": max(SPENDS["first"], SPENDS["second"]) + 2,
         "second": max(SPENDS["first"], SPENDS["second"]) + 2, "calling": max(OF_THE_CALLING, SPENDS["calling"])}
LEVEL = max(POOLS["common"] - FOR_TASKS + 1, 1)
PRICE = LEVEL * PRICE_A_LEVEL
PURSE = PRICE * len(PLAY.taken_at) + LEFT_OVER

# While the last goal is held the word is written, then the whole tree is looked at from far off to see what has it, and the
# screen comes home again. Each has its share of the time.
HELD = PLAY.aims[-1].begins
WRITES, CAPTURE, AWAY, HOME_AGAIN = (HELD + HOLD * share for share in (0.16, 0.4, 0.46, 0.94))
LETTER = min(0.12, 0.12 * HOLD / max(len(SEARCH), 1))
FOUND_SKILLS = found_by(SEARCH)


def typed(time):
    return SEARCH[:max(0, int((time - WRITES) / LETTER))] if WRITES <= time < HELD + HOLD else ""


def back_from(time):
    """How far back the view is drawn, from none to all: not at all where nothing is found that could be looked for."""
    if not FOUND_SKILLS or not AWAY < time < HOME_AGAIN:
        return 0.0
    takes = (HOME_AGAIN - AWAY) * 0.34
    return round(float(smoothstep(0, takes, time - AWAY) * smoothstep(0, takes, HOME_AGAIN - time)), 4)


SHEET = [
    rule(".page", font_family=FACE, color=ASH, font_size=NOTE, font_variant_numeric="lining-nums"),
    rule(".plate", background="#08080af2", border=(1, "solid", "#5b4c31"), outline=(1, "solid", "#000000")),
    *(rule(name, **declared) for name, declared in CARD.items()),
]

CLUSTER = set_out_from(PLAY, at_home, HOME)
VISIBLE = [one for one, skill in enumerate(SKILLS) if HOME.shows(skill.at, 20)]


def first_pictured():
    """The named skill whose picture is made first: of the calling's that the build takes, the one nearest the left of the screen."""
    named = [one for one in PLAY.taken_at if SKILLS[one].kind == GREATER] or [one for one in VISIBLE if SKILLS[one].kind == GREATER]
    return min(named, key=lambda one: SKILLS[one].at[0])


PICTURED = first_pictured()


def about(numbers, one):
    """The mark of a skill that figures explain."""
    half = reach_of(SKILLS[one].kind) * SCALE + 4
    return Mark(numbers, *HOME.to_page(SKILLS[one].at), half, half)


def standing_marks():
    """The places that are explained and stay where they are: a gate, the picture that is made, the cluster that is set out, a
    frame that stays iron, and the nearest way."""
    gates = [polar((INNER + OUTER) / 2, 60 * hour) for hour in range(6) if hour != HOUR % 6]
    gate = HOME.to_page(max((at for at in gates if HOME.shows(at, -60)), key=lambda at: at[1], default=polar((INNER + OUTER) / 2, 60 * HOUR)))
    bounds = [(*HOME.to_page(SKILLS[one].at), reach_of(SKILLS[one].kind) * SCALE + 6) for one in CLUSTER.skills]
    left, right = min(x - r for x, _, r in bounds), max(x + r for x, _, r in bounds)
    top, foot = min(y - r for _, y, r in bounds), max(y + r for _, y, r in bounds)
    way = PLAY.aims[-1].way
    clear = [one for one in VISIBLE if SKILLS[one].kind in (PILLAR, NAMED) and one not in PLAY.taken_at and at_home(SKILLS[one])
             and dist(SKILLS[one].at, SKILLS[way[-1]].at) > 1400 and all(dist(SKILLS[one].at, SKILLS[other].at) > 420 for other in PLAY.taken_at)]
    untaken = max(clear or [one for one in VISIBLE if one not in PLAY.taken_at], key=lambda one: (SKILLS[one].kind == PILLAR, SKILLS[one].at[1]))
    return [Mark((4,), *gate, 34, 34), about((3,), PICTURED), Mark((5, 6, 7), (left + right) / 2, (top + foot) / 2, (right - left) / 2, (foot - top) / 2),
            about((8, 12), untaken), about((9,), way[len(way) // 2])]


@sketch(size=(SHEET_WIDTH, SHEET_HEIGHT), capture_at=CAPTURE, pixel_ratio=2, tags=("Interfaces/Game", "Geometry/Diagrams"))
def passive_tree():
    time = use_time()
    hovered = signal(None)
    tree = Screen(HOME, HOUR % 6, PLAY, COLORS, HANDS, REACH, NEXT)
    seconds = computed(lambda: time() % PLAY.round)
    moment = computed(lambda: PLAY.moment(time()))
    now = computed(lambda: PLAY.taken(moment()))
    settled = computed(lambda: PLAY.settled(moment()))
    share = computed(lambda: back_from(seconds()))
    view = computed(lambda: drawn_back(HOME, share()) if share() else HOME)
    # What belongs to the screen where it rests is gone while the view is drawn back.
    at_rest = computed(lambda: clamp(1 - 8 * share(), 0, 1))
    aim = computed(lambda: PLAY.aim(seconds()))
    way = computed(lambda: PLAY.way(seconds(), now(), hovered()))

    def spent():
        paid = Counter(PLAY.hands[one] for one in now() if one in PLAY.taken_at)
        return {hand: paid[hand] for hand in HANDS}

    spent = computed(spent)

    def spoken_of():
        """The skill the card is of, and whether it is taken: the one under the pointer, or the one the round goes for."""
        one = hovered() if hovered() is not None else aim().goal if aim() else None
        return [] if one is None else [(one, one in now())]

    def told_of():
        """The same, or while no card is up what was gone for last."""
        one = PLAY.last(seconds()).goal
        return spoken_of()[0] if spoken_of() else (one, one in now())

    def costs():
        going = way() if hovered() is not None or seconds() >= PLAY.all_taken else PLAY.last(seconds()).way
        return sum(one not in now() for one in going)

    spoken_of, told_of, costs = computed(spoken_of), computed(told_of), computed(costs)
    holding = Holding(HOME, VISIBLE, FOUND_SKILLS, PLATES, HOUR % 6)
    says_on = lambda one, taken, chosen: said_on(one, taken, chosen, REACH)

    def card(of):
        """The card keeps clear of the way to its skill, and of what was taken when that was first gone for, so that it stays put."""
        one, taken = of
        said = says_on(one, taken, settled.peek())
        going = aim.peek()
        clear_of = (tuple(going.way), frozenset(PLAY.taken(going.begins))) if hovered.peek() is None and going else (tuple(way.peek()), frozenset(now.peek()))
        return tells(one, said, costs, 11, COLORS, holding.place(one, *clear_of, (*said[1],)))

    reaches = [(one, *HOME.to_page(SKILLS[one].at), FRAMES[SKILLS[one].kind][0] * SCALE + 6) for one in VISIBLE if SKILLS[one].kind not in (GATE, MARK)]

    @use_frame
    def feel(frame: Frame):
        """The skill under the pointer, found among those in view: they are drawn, and no element of the page is one of them."""
        x, y = frame.pointer.x - SCREEN.left, frame.pointer.y - SCREEN.top
        near = frame.pointer.inside and 0 <= x < WIDTH and 0 <= y < HEIGHT and not share.peek()
        hovered.set(next((one for one, left, top, reach in reaches if hypot(x - left, y - top) < reach), None) if near else None)

    asked = computed(lambda: [found[0]] if (found := PLAY.open(seconds())) else [])
    gone = computed(lambda: (PLAY.open(seconds()) or (None, 1.0))[1])

    def ring(one):
        (x, y), half = HOME.to_page(choice_middle(one)), DISC * SCALE
        return box(position="absolute", left=x - half, top=y - half, width=2 * half, height=2 * half, border_radius=half, overflow="hidden",
                   background=computed(lambda: choosing(one, gone(), PLAY.chosen[one], HANDS[PLAY.hands[one]], COLORS, SCALE)))

    word = computed(lambda: typed(seconds()))
    searching = computed(lambda: bool(SEARCH) and word() == SEARCH)
    showing = Showing(PLAY, COLORS, HANDS, SCALE, HOME.middle, PRICE, FOUND_SKILLS, seconds, moment, hovered, now, told_of, way, costs, searching,
                      computed(lambda: (view().middle, WIDTH / view().scale, HEIGHT / view().scale)))

    standing = standing_marks()
    # What the numbers of the marks are kept off: the frames, and more so those of the build with the lines between them.
    crowd = [(*HOME.to_page(SKILLS[one].at), reach_of(SKILLS[one].kind) * SCALE + 14 * (one in PLAY.taken_at)) for one in VISIBLE]
    crowd += [(*point, 8) for going in PLAY.aims for ends in pairwise(going.way) for point in holding.along(JOINED[ends[0]][ends[1]])]

    def moving():
        """The marks that go with the build: the skill whose place is worked out, and the one that would be given back first."""
        last = next((one for one in reversed(PLAY.taken_at) if one in now()), None)
        placed = worked(now())
        if asked():
            # The ring of three lies over the skill that asks, and its mark would stand half under that.
            return []
        return [about((2, 10), last)] if placed == last else [about((2,), placed), *([about((10,), last)] if last is not None else [])]

    drawn = lambda place: box(*mark(place, crowd, COLORS), position="absolute", inset=0)
    marks = box(*map(drawn, standing), each(computed(moving), drawn), position="absolute", inset=0, opacity=at_rest)
    plate = clamp(HOME.to_page((0, 0))[0] - REFUND / 2, 14, WIDTH - REFUND - 14)
    hand = Hand(PLAY, HOME, (plate + REFUND - 48, HEIGHT - 32))
    left, top, _, tall = COUNTER
    screen = box(
        box(position="absolute", left=0, top=0, width=WIDTH, height=HEIGHT, background=computed(lambda: tree.shown(view(), moment(), left_of(spent()), hovered()))), marks,
        # What blinks lies over the light on a drawing of its own, so that the tree is not lit again for it.
        box(canvas(lambda pen: rings(pen, view(), FOUND_SKILLS, FOUND), position="absolute", inset=0), position="absolute", left=0, top=0, width=WIDTH, height=HEIGHT,
            overflow="hidden", opacity=computed(lambda: 0.5 + 0.5 * cos((time() - CAPTURE) * tau) if searching() else 0)),
        box(each(asked, ring), each(spoken_of, card), position="absolute", inset=0, opacity=at_rest),
        whose(SKILLS[PLAY.gate].name, LEVEL, COLORS), counter(spent, POOLS, computed(lambda: aim().hand if aim() else None), COLORS),
        numeral(13, COLORS, position="absolute", left=left - NUMERAL / 2, top=top + tall - NUMERAL / 2),
        search(word, searching, computed(lambda: sum(view().shows(SKILLS[one].at, 0) for one in FOUND_SKILLS)), len(FOUND_SKILLS), COLORS),
        refunding(seconds, PLAY, PRICE, PURSE, plate, COLORS),
        canvas(lambda pen: hand.draw(pen, seconds()), position="absolute", inset=0, opacity=at_rest),
        **SCREEN.where, overflow="hidden")
    return box(
        *title(COLORS, "The passive tree", "a screen of a game, and how it is made"), key(showing), moulding(), screen, box(*frame_numbers(), **SCREEN.where),
        growing(1, showing), dividing(2, showing), picturing(3, showing, PICTURED, VISIBLE),
        ring_of(4, showing, HOUR % 6), setting_out(5, showing, CLUSTER), forms(6, showing, CLUSTER), hanging(7, showing, CLUSTER), metal(8, showing),
        searched(9, showing), given_back(10, showing), told(11, showing, says_on, settled),
        states(12, showing, CLUSTER, next((one for one in VISIBLE if SKILLS[one].kind == PILLAR), PLAY.aims[-1].goal) if SKILLS[PLAY.aims[-1].goal].kind != PILLAR else PLAY.aims[-1].goal),
        account(13, showing, says_on, REACH, POOLS),
        classes="page", stylesheet=SHEET, background=GROUND)


def left_of(spent):
    """The points that each purse still has."""
    return {hand: POOLS[hand] - spent[hand] for hand in POOLS}


def frame_numbers():
    """The numbers of the figures on the frame of the screen, each on the side where its figure stands and in that order."""
    down = lambda row: row / 8 * HEIGHT
    column = WIDTH / 4
    return [*(on_frame((number,), "left", y, COLORS) for number, y in ((1, down(3)), (2, down(6.6)), (3, down(7.7)))),
            *(on_frame((number,), "right", y, COLORS) for number, y in ((9, down(2)), (10, down(5.5)), (11, down(7.5)), (12, down(7.84)))),
            *(on_frame(numbers, "foot", x, COLORS) for numbers, x in (((4, 6), column * 0.5), ((5, 7), column * 2.5), ((8,), column * 3.5)))]
