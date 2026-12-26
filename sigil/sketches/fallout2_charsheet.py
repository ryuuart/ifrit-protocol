"""The character sheet of Fallout 2, worked out by the game's rules and built as the machine it is drawn to be.

The sheet is arithmetic. A player shares forty points among seven primaries, takes traits and tags three skills; the
game's rules turn that into every other figure, each level gives points to spend on skills at a price that rises with
the skill, and every third level gives a perk to those who come up to what it asks. A card says how a figure is come
by. The screen is 640 by 480 pixels, each a colour out of a table.

It is drawn as a machine someone built to last in the future the nineteen-fifties imagined, and is put together here in
the order the drawing at its foot gives: two sheets in a dark coat, a strip of raw steel riveted over each seam, plates
in a pale enamel screwed on, tubes let in from behind through a plated frame, counters whose wheels turn each other by
a pin, letters cast in brass, and a lamp under a cap for a button. The steel is one height map, cut and stacked a piece
at a time. Water gets in at the joints of the strips and where a rivet is lost, and rusts what it finds bare round
there; only then is the whole lit. The tubes show the screen's own table of pixels, a line at a time, on glass that is a
piece of a ball. The cards are stock torn off a block, folded in four and laid too near the lamps, which never go out.

The game has no wheel beside its + and -: that one is this sketch's, and shows what the next press costs.

`character.json` holds only what a player chose, `cards.json` the words and the pose of each card, and `art.json` the
dots of the tubes' letters.

EDIT THESE FIRST
  character.json — the primaries as they were chosen, the traits, the perks, the tags, the experience, and how many
    steps of each skill were bought. What the rules do not allow is refused, with the reason.
  VISITS, PRESSES, CANCEL — when the cursor comes to an entry, the + is pressed and CANCEL takes it all back.
  EFFECTS, ASKS, DERIVED, SKILLS — the rules: what each trait and perk adds, what a perk asks, and what each figure is
    worked out from.
  STOCK, BRASS, RUST — what the machine is of. THICK — how thick each part of it is.
  LOST — the rivets that have gone. Water gets in there, and all the rust near by follows.
  sheet_work() — what is cut and fastened, in order.
"""

import json
from collections import Counter
from functools import cache
from math import cos, pi, sin
from pathlib import Path as File
from typing import NamedTuple

import numpy as np

import sigil
from sigil import Graphics, Path, brush, io, motion, paths, shapes, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, box, canvas, image, row, rule, text
from sigil.signals import access, computed

DATA = File(__file__).with_suffix("")
WHO, CARDS, ART = (json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
                   for name in ("character", "cards", "art"))

WIDTH, HEIGHT, FOOT = 640, 480, 78      # the screen, and the strip under it that says how it is built
LOOP, PASSES = 10, 3                    # how long the whole takes, and how often the slow beam goes down in it
VISITS = [(0.0, "ST"), (1.6, "Small Guns"), (3.0, "Doctor"), (4.2, "Melee Weapons")]
PRESSES, CANCEL = (4.8, 5.3, 5.8), 9.1
TURN, DEAL, AFTERGLOW = 0.16, 0.34, 0.16  # seconds a numeral takes to turn, a card to be laid, the phosphor to fade
EASED = "sine-in-out"

# The colours the screen's own table gives what is lit: a row, one that is tagged, one that is chosen, both, and one
# that says nothing of this character.
LIT, TAGGED, CHOSEN, BOTH, UNLIT = 1, 2, 3, 4, 5
PALETTE = {LIT: "#3cf800", TAGGED: "#a4a4a4", CHOSEN: "#fcfc5c", BOTH: "#fcfcfc", UNLIT: "#1f6a13"}
# What a part is of: its colour, and how bare a metal it is: 0 under a coat, 0.5 raw, 1 plated.
STOCK = {"coat": ("#3b2c1e", 0), "enamel": ("#6c6446", 0), "raw": ("#6f6350", 0.5), "plated": ("#b3a27c", 1)}
STEEL, BRASS, RUST, STAIN = "#9a9184", "#c0913a", "#2a140d", "#a4541c"
INK = "#1c1206"
# How thick each part is, in units of the sheet it stands on.
THICK = {"sheet": 1.0, "strip": 2.0, "plate": 3.4, "frame": 3.2, "letter": 2.4}

STAMP = "Impact, DIN Condensed, sans-serif"
TYPED = "American Typewriter, Courier New, monospace"
SLAB = "Superclarendon, Rockwell, serif"


# The rules.


class Rule(NamedTuple):
    """A figure as the game works it out: a start, and so many times each primary, all shared by `over`."""
    start: int
    times: dict
    over: int = 1
    least: int = 0

    def of(self, primaries):
        return max(self.least, self.start + sum(n * primaries[name] for name, n in self.times.items()) // self.over)

    def worked(self, primaries):
        """The rule with the primaries' own numbers in it."""
        words = str(self)
        for name in self.times:
            words = words.replace(name, str(primaries[name]))
        return words

    def __str__(self):
        """What is made of the primaries, in the words of the card, which are read off the same numbers."""
        many = set(self.times.values())
        names = " + ".join(self.times)
        if len(many) == 1 and len(self.times) > 1:
            names = names if many == {1} else f"{min(many)} x ({names})"
        else:
            names = " + ".join(name if n == 1 else f"{n} x {name}" for name, n in self.times.items())
        return f"({names}{f' / {self.over}' if self.over > 1 else ''})" if names else ""

    def whole(self):
        """The whole rule in words, with where it is rounded and where it stops."""
        made = str(self)[1:-1]
        made = f"{self.start} + {made}" if self.start > 0 else f"{made} - {-self.start}" if self.start < 0 else made
        return (made + ", rounded down" * (self.over > 1) + f", at least {self.least}" * (self.least > 0))


PRIMARIES = {"ST": "Strength", "PE": "Perception", "EN": "Endurance", "CH": "Charisma", "IN": "Intelligence",
             "AG": "Agility", "LK": "Luck"}
WORDS = ("Very Bad", "Bad", "Poor", "Fair", "Average", "Good", "Very Good", "Great", "Excellent", "Heroic")
CONDITIONS = ("Poisoned", "Radiated", "Eye Damage", "Crippled Right Arm", "Crippled Left Arm", "Crippled Right Leg",
              "Crippled Left Leg")
HIT_POINTS, HIT_POINTS_A_LEVEL = Rule(15, {"ST": 1, "EN": 2}), Rule(2, {"EN": 1}, over=2)
POINTS_A_LEVEL = Rule(5, {"IN": 2})
DERIVED = {
    "Armor Class": Rule(0, {"AG": 1}), "Action Points": Rule(5, {"AG": 1}, over=2),
    "Carry Weight": Rule(25, {"ST": 25}), "Melee Damage": Rule(-5, {"ST": 1}, least=1),
    "Damage Res.": Rule(0, {}), "Poison Res.": Rule(0, {"EN": 5}), "Radiation Res.": Rule(0, {"EN": 2}),
    "Sequence": Rule(0, {"PE": 2}), "Healing Rate": Rule(0, {"EN": 1}, over=3, least=1),
    "Critical Chance": Rule(0, {"LK": 1}),
}
SKILLS = {
    "Small Guns": Rule(5, {"AG": 4}), "Big Guns": Rule(0, {"AG": 2}), "Energy Weapons": Rule(0, {"AG": 2}),
    "Unarmed": Rule(30, {"AG": 2, "ST": 2}), "Melee Weapons": Rule(20, {"AG": 2, "ST": 2}),
    "Throwing": Rule(0, {"AG": 4}), "First Aid": Rule(0, {"PE": 2, "IN": 2}), "Doctor": Rule(5, {"PE": 1, "IN": 1}),
    "Sneak": Rule(5, {"AG": 3}), "Lockpick": Rule(10, {"PE": 1, "AG": 1}), "Steal": Rule(0, {"AG": 3}),
    "Traps": Rule(10, {"PE": 1, "AG": 1}), "Science": Rule(0, {"IN": 4}), "Repair": Rule(0, {"IN": 3}),
    "Speech": Rule(0, {"CH": 5}), "Barter": Rule(0, {"CH": 4}), "Gambling": Rule(0, {"LK": 5}),
    "Outdoorsman": Rule(0, {"EN": 2, "IN": 2}),
}
TAG, MOST = 20, 300                     # what a tag is worth at once, and where every skill ends
FIGHTING = tuple(SKILLS)[:6]            # the skills that lead the list are the ones that hurt someone
# What a trait or a perk is added to, by the name of the figure. "each" is every primary, "skills" every skill and
# "points" the points of a level. The table a critical hit is looked up on is no figure of the sheet, and is only told.
EFFECTS = {
    "Gifted": {"each": 1, "skills": -10, "points": -5}, "Heavy Handed": {"Melee Damage": 4, "criticals": -30},
    "Bruiser": {"ST": 2, "Action Points": -2},
    "Good Natured": {**dict.fromkeys(("First Aid", "Doctor", "Speech", "Barter"), 15),
                     **dict.fromkeys(FIGHTING, -10)},
    "Toughness": {"Damage Res.": 10}, "Strong Back": {"Carry Weight": 50}, "Bonus HtH Damage": {"Melee Damage": 2},
    "Earlier Sequence": {"Sequence": 2}, "Faster Healing": {"Healing Rate": 2}, "More Criticals": {"Critical Chance": 5},
    "Rad Resistance": {"Radiation Res.": 15},
}
# What a perk asks: the level it is first offered at, how often it may be taken, and the least of some primaries. What
# is in EFFECTS and not here is a trait.
ASKS = {
    "Toughness": (3, 3, {"EN": 6, "LK": 6}), "Strong Back": (3, 3, {"ST": 6, "EN": 6}),
    "Bonus HtH Damage": (3, 3, {"ST": 6, "AG": 6}), "Earlier Sequence": (3, 3, {"PE": 6}),
    "Faster Healing": (3, 3, {"EN": 6}), "More Criticals": (6, 3, {"LK": 6}), "Rad Resistance": (6, 2, {"EN": 6, "IN": 4}),
}
PERK_EVERY = 3                          # levels from one perk to the next
SAID = {"each": "each primary", "skills": "every skill", "points": "points a level", "fighting": "every fighting skill",
        "criticals": "on the critical table"}


def cost(value):
    """The points that the next step of a skill takes: one up to 100%, two from 101%, and one more every 25%."""
    return 1 if value <= 100 else min(6, 2 + (value - 101) // 25)


class Character:
    """All that the sheet says, worked out from what a player chose."""

    def __init__(self, chosen, traits=(), perks=(), tagged=(), experience=0, steps=None, name="", age=0, sex=""):
        self.name, self.age, self.sex, self.experience, self.tagged = name, age, sex, experience, tagged
        self.chosen, self.traits, self.perks, self.had = chosen, traits, perks, [*traits, *perks]
        for given, known in ((chosen, PRIMARIES), (traits, EFFECTS.keys() - ASKS), (perks, ASKS), (tagged, SKILLS),
                             (steps or {}, SKILLS)):
            for unknown in [each for each in given if each not in known]:
                raise ValueError(f"character.json names '{unknown}', and what may stand there is {', '.join(sorted(known))}")
        self.primaries = {name: min(10, max(1, value + self.gains("each", name))) for name, value in chosen.items()}
        self.level = next((level for level in range(1, 99) if experience < self.reaches(level + 1)), 99)
        self.allow_perks()
        gained = self.level - 1
        self.hit_points = (HIT_POINTS.of(self.primaries) + gained * HIT_POINTS_A_LEVEL.of(self.primaries)
                           + self.gains("Hit Points"))
        self.derived = {name: rule.of(self.primaries) + self.gains(name) for name, rule in DERIVED.items()}
        self.earned = gained * (POINTS_A_LEVEL.of(self.primaries) + self.gains("points"))
        self.steps, self.paid = dict.fromkeys(SKILLS, 0), dict.fromkeys(SKILLS, 0)
        for name, count in (steps or {}).items():
            for step in range(count):
                if not self.press(name):
                    raise ValueError(f"character.json buys {count} steps of {name}, and only {step} can be had: of the "
                                     f"{self.earned} points earned by level {self.level}, {self.left} are left and the "
                                     f"next step costs {cost(self.skill(name))}")

    def allow_perks(self):
        """Refuses a perk this character could not have taken: too many, too soon, too often or asking too much."""
        if len(self.perks) > self.level // PERK_EVERY:
            raise ValueError(f"a character of level {self.level} has had {self.level // PERK_EVERY} perks, one every "
                             f"{PERK_EVERY} levels, and character.json lists {len(self.perks)}")
        for place, perk in enumerate(self.perks):
            level, often, least = ASKS[perk]
            if PERK_EVERY * (place + 1) < level or self.perks[:place + 1].count(perk) > often:
                raise ValueError(f"{perk} may be taken from level {level} and {often} times, not at {PERK_EVERY * (place + 1)}")
            for name in least:
                if self.primaries[name] < least[name]:
                    raise ValueError(f"{perk} asks for {name} {least[name]}, and this character has {self.primaries[name]}")

    @staticmethod
    def reaches(level):
        """The experience that reaches a level: a thousand for the second, two thousand more for the third, and on."""
        return 500 * level * (level - 1)

    def gains(self, *names):
        return sum(EFFECTS[had].get(name, 0) for had in self.had for name in names)

    def step(self, name):
        return 2 if name in self.tagged else 1

    def skill(self, name):
        return min(MOST, SKILLS[name].of(self.primaries) + self.gains("skills", name) + TAG * (name in self.tagged)
                   + self.step(name) * self.steps[name])

    @property
    def spent(self):
        return sum(self.paid.values())

    @property
    def left(self):
        return self.earned - self.spent

    def press(self, name):
        """One press of the + key, and whether it did anything: a step of the skill for what it costs, and nothing where
        too few points are left."""
        if name not in SKILLS:
            raise ValueError(f"the + is pressed while the cursor is on '{name}', and only a step of a skill can be bought")
        price = cost(self.skill(name))
        if price > self.left or self.skill(name) >= MOST:
            return False
        self.steps[name] += 1
        self.paid[name] += price
        return True


# What the hand does, and what follows from it.

CHANGES = sorted([start for start, _ in VISITS] + [*PRESSES, CANCEL])


def visited(time):
    return max(index for index, (start, _) in enumerate(VISITS) if time >= start)


@cache
def pressed(count):
    """The character after so many presses of the +, each on the skill the cursor is on."""
    who = Character(**WHO)
    for press in PRESSES[:count]:
        who.press(VISITS[visited(press)][1])
    return who


def presses(time):
    return sum(press <= time for press in PRESSES) if time < CANCEL else 0


def carriage_row(time):
    """Which row of the skills the carriage stands at. It slides from the one it was at."""
    names = list(SKILLS)
    rows = [(start, names.index(name)) for start, name in VISITS if name in SKILLS]
    at = rows[0][1]
    for (_, before), (start, after) in zip(rows, rows[1:]):
        if time >= start:
            at = motion.tween(time - start, before, after, 0.22, easing=EASED)
    return at


def points_left(time):
    """What the drums of the points stand at: on by what a press cost, and back by all of it at CANCEL."""
    left = pressed(0).left
    steps = [(press, pressed(count).left - pressed(count + 1).left) for count, press in enumerate(PRESSES)]
    if time >= CANCEL:
        return motion.tween(time - CANCEL, left - sum(price for _, price in steps), left, 0.35, easing=EASED)
    return left - sum(motion.tween(time - press, 0, price, TURN, easing=EASED) for press, price in steps)


# Where things stand: left, top, width, height.

PLAQUES = {"name": (12, 1, 140, 26), "age": (155, 1, 82, 26), "sex": (240, 1, 78, 26)}
TABS = {"KILLS": (204, 331, 92, 29), "KARMA": (108, 331, 94, 29), "PERKS": (22, 326, 84, 34)}  # the last is in front
SPECIAL, PITCH = (5, 33, 152, 235), 33  # the plate of the seven primaries, and from one to the next
STATUS, DERIVES, LEVEL = (178, 34, 142, 122), (178, 166, 142, 144), (20, 274, 137, 37)
FOLDER, LIST = (20, 358, 296, 114), (366, 21, 252, 203)
POINTS, CARD = (338, 228.5, 290, 31), (345, 266, 279, 172)
BUTTONS = {"PRINT": 350, "DONE": 463, "CANCEL": 559}
ROWS = [38 + PITCH * index for index in range(len(PRIMARIES))]            # the tops of the seven counters
GRADES = [(92, top + 4, 61, 18) for top in ROWS]
FACES = [STATUS, DERIVES, LEVEL, FOLDER, LIST]
COUNTERS = [*((57, top - 1, 30, 26) for top in ROWS), (522, 230.5, 30, 26)]
STRIPS = ((326, 0, 8, 480), (163, 30, 7, 244), (5, 316, 321, 7))
FASTENED = 24                           # from one rivet of a strip to the next
LOST = ((330, 156), (113, 319.5))       # rivets that have gone and left the hole
ARROWS = ((318, 360, 10, 12), (318, 458, 10, 12))
SLOT = (626, 26, 4, 197)                # what the carriage of the skills runs in
LINE = 11                               # from one row of the skills to the next
RIM, ROUND = 3.4, 9                     # how wide the frame of a large tube is, and how round the corner of its glass


# The metal. It is cut as solid work, in numbers: how high each point stands over the sheet, in units, what it is of
# and where its coat is broken. The water is then let in at the joints, and only then is it lit.

CELLS = 4                               # points of the work across a unit
LOW, TALL = -8.0, 24.0                  # the deepest that is kept, and how much there is from there to the highest


class Work:
    """A sheet of steel and all that is cut into it and fastened on it, in the order in which that is done.

    `sigil.filters.bevel` and `sigil.surface.relief` raise one drawing by one height, in the 256 steps a drawing has.
    Here one piece stands on another and shades it, and water has to find its way over all of them, so the heights are
    kept as numbers until the whole is lit.
    """

    def __init__(self, width, height, stock="coat"):
        self.width, self.height = width, height
        shape = height * CELLS, width * CELLS
        self.stands, self.broken, self.brass, self.sunk, self.handled, self.upright, self.bare, self.sheds = (
            np.zeros((8, *shape), np.float32))
        self.color = np.zeros((*shape, 3), np.float32)
        self.of(np.s_[:, :], True, stock)
        self.count = Counter()
        self.leaks, self.sources = [], []

    def near(self, x, y, width, height, margin):
        """The part of the sheet round a place, and there how far each point is right of and below its corner."""
        left, top = max(0, int((x - margin) * CELLS)), max(0, int((y - margin) * CELLS))
        right, bottom = (int((end + margin) * CELLS) + 1 for end in (x + width, y + height))
        part = np.s_[top:min(bottom, self.stands.shape[0]), left:min(right, self.stands.shape[1])]
        down, across = np.mgrid[part].astype(np.float32)
        return part, (across + 0.5) / CELLS - x, (down + 0.5) / CELLS - y

    def inside(self, place, radius, margin=2.0):
        """How far each point is inside a rectangle with round corners, less than 0 outside it."""
        x, y, width, height = place
        part, across, down = self.near(x, y, width, height, margin)
        across, down = abs(across - width / 2) - width / 2 + radius, abs(down - height / 2) - height / 2 + radius
        return part, radius - np.hypot(across.clip(0), down.clip(0)) - np.maximum(across, down).clip(None, 0)

    def of(self, part, where, stock, shade=1.0):
        """Says what a part of the work is of, by its name in STOCK."""
        color, bare = STOCK[stock]
        self.color[part][where] = shade * np.array(list(bytes.fromhex(color[1:]))) / 255
        self.bare[part][where] = bare

    def plate(self, place, thick, stock, *, kind="plates", radius=1.6, bevel=1.0, shade=1.0):
        """A plate laid on what is there, its edge bevelled. A coat is thin on the edge, and breaks there first."""
        part, inside = self.inside(place, radius)
        self.stands[part] += thick * (inside / bevel).clip(0, 1)
        self.of(part, inside > 0, stock, shade)
        self.broken[part] = np.where(inside > bevel + 0.6, 0.0,
                                     np.maximum(self.broken[part], 0.5 * np.exp(-((inside - 0.3) / 0.7) ** 2)))
        self.count[kind] += 1

    def hole(self, place, floor, *, radius=1.4):
        """A hole cut through, its edge left bare by the saw."""
        part, inside = self.inside(place, radius)
        self.stands[part] = np.where(inside > 0, floor, self.stands[part])
        self.broken[part] = np.maximum(self.broken[part], 0.4 * np.exp(-((inside + 0.4) / 0.5) ** 2))
        self.sunk[part] = np.maximum(self.sunk[part], (inside * 3).clip(0, 1))

    def tube(self, place, rim, rise, round_):
        """A tube from behind: a hole, a plated frame cast in one piece, a seal of black rubber, then the glass.

        The glass is rounder at its corners than the frame, which leaves the frame room for a screw in each.
        """
        x, y, width, height = place
        part, out = self.inside((x - rim, y - rim, width + 2 * rim, height + 2 * rim), 2.6, 1)
        _, inside = self.inside(place, round_, rim + 1)
        frame = (out > 0) & (inside <= 0)
        slope = np.minimum(out / 0.9, 0.5 - inside / 3.0).clip(0, 1)
        self.stands[part] = np.where(frame, np.maximum(self.stands[part], THICK["sheet"]) + rise * slope, self.stands[part])
        self.of(part, frame, "plated")
        self.broken[part] = np.where(out > 0, 0, self.broken[part])
        seal = np.sqrt((1 - ((inside - 0.9) / 0.9) ** 2).clip(0))
        self.stands[part] = np.where(inside > 0, 1.4 * seal - (3 * (inside - 1.8)).clip(0, 1.2), self.stands[part])
        self.sunk[part] = np.maximum(self.sunk[part], (inside * 3).clip(0, 1))
        self.count["tubes"] += 1

    def dome(self, x, y, radius, rise):
        part, across, down = self.near(x, y, 0, 0, radius + 2)
        away = np.hypot(across, down)
        return part, across, down, away, rise * np.sqrt((1 - (away / radius) ** 2).clip(0))

    def rivet(self, x, y, radius=2.1):
        """A head closed by a hammer, or the hole it has left, which lets the water in behind."""
        part, _, _, away, dome = self.dome(x, y, radius, 1.9)
        if (x, y) in LOST:
            self.stands[part] = np.where(away < 1.4, -3, self.stands[part] - 0.5 * (away < 2.0))
            self.broken[part] = np.maximum(self.broken[part], np.exp(-(away / 2.6) ** 2))
            self.color[part] *= np.where(away < 1.4, 0.12, 1)[..., None]
            self.sources.append((x, y + 1.6, 1.0))
            self.count["lost"] += 1
            return
        self.stands[part] += dome
        self.sheds[part] = np.maximum(self.sheds[part], (radius + 0.6 - away).clip(0, 1))        # water runs off round it
        wet = self.damp(np.float32(x), np.float32(y))
        self.broken[part] = np.maximum(self.broken[part], wet * np.exp(-((away - radius) / 0.6) ** 2))
        if wet > 0.5:
            self.sources.append((x, y + radius, 0.6 * float(wet)))
        self.color[part] *= (1 - 0.6 * np.exp(-((away - radius - 0.3) / 0.45) ** 2))[..., None]   # dirt round its foot
        self.count["rivets"] += 1

    def screw(self, x, y, radius=2.4):
        """A plated head in its sink, its slot left as the driver left it. It rusts if the water comes to it."""
        part, across, down, away, dome = self.dome(x, y, radius, 1.2)
        turn = motion.random((int(x), int(y)), 0, pi)
        slot = np.abs(across * sin(turn) - down * cos(turn)) < 0.42
        self.stands[part] = np.where(away < radius, self.stands[part] + np.where(slot, -0.9, dome),
                                     self.stands[part] - 0.9 * (away < radius + 0.6))
        wet = self.damp(np.float32(x), np.float32(y))
        self.of(part, away < radius, "plated", 1.0 - 0.35 * wet)
        self.color[part] *= np.where((away < radius) & slot, 0.18, 1)[..., None]
        self.color[part] *= (1 - 0.65 * np.exp(-((away - radius - 0.3) / 0.4) ** 2))[..., None]
        self.broken[part] = np.where(away < radius, 0.9 * wet, np.maximum(
            self.broken[part], (0.35 + 0.65 * wet) * np.exp(-((away - radius - 0.4) / 0.7) ** 2)))
        if wet > 0.35:
            self.sources.append((x, y + radius, 0.9 * float(wet)))
        self.count["screws"] += 1

    def chip(self, x, y, wide, tall):
        """A blow that has taken the coat off a corner or an edge. The steel is bare there, and holds the wet."""
        part, across, down = self.near(x, y, 0, 0, 2 * max(wide, tall))
        ragged = motion.noise((across / wide * 1.7 + x, down / tall * 1.7 + y), -0.75, 0.75, num_octaves=3, seed=4)
        off = (1.0 - np.hypot(across / wide, down / tall) + ragged).clip(0, 1)
        middle = self.color[part][tuple(side // 2 for side in off.shape)]
        same = (self.color[part] == middle).all(-1)                           # it is this plate that was struck
        self.broken[part] = np.maximum(self.broken[part], (4 * off).clip(0, 1) * same)
        self.leaks.append((x, y + 0.5 * tall, 0.46, 1.8 * max(wide, tall)))
        self.sources.append((x, y + 0.6 * tall, 0.8))

    def nut(self, x, y):
        """The knurled ring that holds the cap of a lamp, and the well the cap sits in."""
        part, across, down, away, _ = self.dome(x, y, 9.4, 1)
        knurl = 0.75 + 0.25 * np.cos(28 * np.arctan2(down, across))
        ring = 2.6 * np.minimum((9.4 - away) / 1.4, (away - 6.3) / 0.7).clip(0, 1) * np.where(away > 8, knurl, 1)
        self.stands[part] = np.where(away < 6.3, -1.5, self.stands[part] + ring)
        self.of(part, away < 9.4, "plated")
        self.broken[part][away < 9.4] = 0
        self.sunk[part] = np.maximum(self.sunk[part], ((6.3 - away) * 3).clip(0, 1))
        self.count["lamps"] += 1

    def cast(self, place, drawing, *, rise=THICK["letter"], bevel=1.0, many=1):
        """What is drawn, cast in brass and pinned on. Its sides slope, or its pattern would not leave the sand.

        The slope is the mean of the shape pared down a step at a time. `sigil.filters.morphology` pares a drawing as
        well, but gives a picture back each time, and what is wanted here is a height.
        """
        x, y, width, height = place
        pen = Graphics(width, height)
        pen.no_stroke()
        pen.fill("#ffffff")
        drawing(pen)
        shape = io.to_array(sigil.render_cpu(pen.finish(), width, height, CELLS))[..., 3].astype(np.float32) / 255
        part = np.s_[int(y * CELLS):int((y + height) * CELLS), int(x * CELLS):int((x + width) * CELLS)]
        layers, left = [], shape
        for _ in range(round(bevel * CELLS)):
            layers.append(left)
            left = np.minimum.reduce([left, *(np.roll(left, way, axis) for axis in (0, 1) for way in (-1, 1))])
        self.stands[part] += rise * np.mean(layers, 0)
        self.brass[part] = np.maximum(self.brass[part], shape)
        self.broken[part] *= 1 - shape
        self.count["castings"] += many

    def letters(self, words, size, place, *, room=None, **cast):
        """Words cast a letter at a time. A long word is set narrower, so that it stays within its room."""
        def drawing(pen):
            style = dict(letter_spacing=0.3, horizontal_scale=0.88)
            pen.text_style(STAMP, size, **style)
            wide = pen.text_layout(words).width
            if wide > (room or pen.width):
                pen.text_style(STAMP, size, **{**style, "horizontal_scale": 0.88 * (room or pen.width) / wide})
            pen.text_align("center", "middle")
            pen.text(words, pen.width / 2, pen.height / 2)

        self.cast(place, drawing, many=len(words.replace(" ", "")), **cast)

    def touched(self, x, y, reach, amount=1.0):
        """Where fingers come. They keep it bright, wear the coat off what stands out and leave no water on it."""
        part, across, down = self.near(x, y, 0, 0, 3 * reach)
        self.handled[part] = np.maximum(self.handled[part], amount * np.exp(-(across ** 2 + down ** 2) / reach ** 2))

    # The water.

    def damp(self, across, down):
        """How wet a place is kept: by the leaks, each less with the way from it, and further below it than above."""
        wet = np.zeros(np.broadcast(across, down).shape, np.float32)
        for x, y, amount, reach in self.leaks:
            below = np.where(down > y, (down - y) / 1.7, (y - down) * 1.8)
            np.maximum(wet, amount * np.exp(-((across - x) ** 2 + below ** 2) / reach ** 2), out=wet)
        return wet

    def weathered(self):
        """What the water has done: rust where it met bare steel, the runs it left on its way down, and where it stays.

        A ledge holds it, and it creeps a little way up from there; at a lower edge it hangs. So it stays longest in the
        recesses near a leak, and dust lies on every ledge.
        """
        stands, broken = self.stands[::2, ::2], self.broken[::2, ::2] * (1 - self.handled[::2, ::2])
        rows, columns = stands.shape
        steps = np.diff(stands, axis=0, append=stands[-1:])
        held = ((2 * steps).clip(0, 1) + 0.6 * (-2 * steps).clip(0, 1)) * (1 - self.sheds[::2, ::2])
        lies = np.maximum.reduce([0.8 ** up * np.roll(held, -up, 0) for up in range(12)])
        damp = self.damp(np.arange(columns)[None] * 2 / CELLS, np.arange(rows)[:, None] * 2 / CELLS)
        rust = 1.15 * broken * damp + 0.95 * lies.clip(0, 1) * damp ** 1.3
        stain = np.zeros_like(stands)
        for number, (x, y, amount) in enumerate(self.sources):
            self.run_down(stain, stands, number, x, y, amount)
        return np.dstack([rust.clip(0, 1), stain, np.maximum(0.3 * lies, lies * damp).clip(0, 1)])

    def run_down(self, stain, stands, number, x, y, amount):
        """The run of iron from one place: thin where it sets out, wider as it wanders, fading, then a thread that ends
        in the last drop. Glass has a seal round it and a ledge has an edge, and it goes over neither."""
        each = CELLS / 2                                       # points of what is written on across a unit
        for strand in range(3):
            tall = amount * motion.random((number, strand), 20, 62) * (1, 0.6, 0.45)[strand]
            begins, turns = x + (0, -0.8, 0.9)[strand] * amount, motion.random((number, strand, 5), 0, 50)
            for step in range(int(tall * each)):
                row_at, part = int(y * each) + step, step / (tall * each)
                middle = (begins + 1.6 * part * motion.noise(turns + step / each / 7)) * each
                if not 0 <= row_at < stain.shape[0] or not 0 <= int(middle) < stain.shape[1]:
                    break
                here, above = stands[row_at, int(middle)], stands[row_at - 1, int(middle)]
                if self.sunk[2 * row_at, 2 * int(middle)] > 0.5 or here > above + 1.2:
                    break
                wide = each * (0.35 + 1.35 * amount * min(1, 6 * part) * (1 - part) ** 1.5)
                drop = np.exp(-((1 - part) * tall / 0.7) ** 2)
                left, right = max(0, int(middle - 4 * wide)), int(middle + 4 * wide) + 2
                across = (np.arange(left, min(right, stain.shape[1])) - middle) / (wide * (1 + 0.5 * drop))
                laid = (amount * (1 - part) ** 0.9 * 0.95 + 0.35 * drop) * np.exp(-across ** 2)
                stain[row_at, left:left + len(across)] = np.maximum(stain[row_at, left:left + len(across)], laid)

    def drawings(self):
        """The work as `METAL` reads it: how it leans and stands, what the water did, what it is of, and how it is used."""
        down, across = np.gradient(self.stands, 1 / CELLS)
        size = 1 / np.sqrt(across ** 2 + down ** 2 + 1)
        return [numbers(self.width, self.height, *channels) for channels in (
            (0.5 - 0.5 * across * size, 0.5 - 0.5 * down * size, (self.stands - LOW) / TALL), (self.weathered(),),
            (self.bare, self.brass, self.sunk), (self.broken, self.handled, self.upright), (self.color,))]

    def lit(self, tubes=None, origin=(0, 0)):
        shape, water, kind, use, color = self.drawings()
        glow = tubes or Graphics(self.width, self.height)
        return shader(METAL, shape, stack(shape).blurred(2.2), water, kind, use, stack(glow).blurred(7),
                      stack(water).blurred(1.1), color, steel=STEEL, brass=BRASS, rusty=RUST, stained=STAIN,
                      origin=origin, lamps=tuple(BUTTONS.values()))


def numbers(width, height, *channels):
    """Three or four numbers of each point as a drawing that a program can read."""
    whole = channels[0] if len(channels) == 1 else np.dstack(channels)
    sheet = Graphics(width, height)
    sheet.image(io.image((255 * whole.clip(0, 1) + 0.5).astype(np.uint8)), 0, 0, width, height)
    return sheet


NOISE = """
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = fract(at) * fract(at) * (3.0 - 2.0 * fract(at));
    return mix(mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), part.x),
               mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + 1.0), part.x), part.y);
}
fn cloud(at: vec2<f32>) -> f32 {
    return 0.5 * noise(at) + 0.25 * noise(at * 2.1 + 5.0) + 0.15 * noise(at * 4.3 + 9.0) + 0.1 * noise(at * 8.7);
}
// The room in front of the plate: dark, with a lamp hung to the left over it and a window of six panes beyond that.
fn room(way: vec2<f32>) -> vec3<f32> {
    let pane = (way - vec2<f32>(-0.62, -0.72)) / vec2<f32>(0.40, 0.46);
    let bars = smoothstep(vec2<f32>(0.0), vec2<f32>(0.05), abs(fract(pane * vec2<f32>(2.0, 3.0) + 0.5) - 0.5) - 0.03);
    let open = step(0.0, pane.x) * step(pane.x, 1.0) * step(0.0, pane.y) * step(pane.y, 1.0);
    return vec3<f32>(0.10, 0.085, 0.066) * (1.2 - 0.9 * way.y) + vec3<f32>(0.80, 0.86, 0.88) * open * bars.x * bars.y;
}
// What a lamp under its cap throws on what stands round it.
fn from_lamp(at: vec2<f32>, normal: vec3<f32>, lamp: vec2<f32>) -> vec3<f32> {
    let way = vec3<f32>(lamp - at, 5.0);
    let near = length(way);
    let falls = max(dot(normal, way / near), 0.0) * 70.0 / (40.0 + near * near) * smoothstep(80.0, 20.0, near);
    return vec3<f32>(1.0, 0.23, 0.11) * falls;
}
"""

METAL = NOISE + f"""
fn stands(uv: vec2<f32>) -> f32 {{ return sample(input0, uv).b * {TALL:.1f} + {LOW:.1f}; }}
const LAMPS_DOWN = {461.0};
""" + """
// How far rust has gone past the edge of the coat: it creeps on under it from where it started, by flakes that are
// broad where there is much of it.
fn gone(uv: vec2<f32>, at: vec2<f32>) -> f32 {
    let water = sample(input2, uv);
    let creep = sample(input6, uv);
    let flake = 0.62 * cloud(at / 6.5 + 7.0) + 0.38 * cloud(at / 1.8 + 3.0);
    return max(0.95 * water.r, 1.55 * creep.r) - 0.24 - 0.62 * flake + 0.20 * creep.r;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit + params.origin;
    let shape = sample(input0, uv);
    let here = stands(uv);
    let around = sample(input1, uv).b * 24.0 - 8.0;
    let water = sample(input2, uv).rgb;
    let kind = sample(input3, uv).rgb;                  // how bare a metal, how much of it brass, how far sunk
    let use_ = sample(input4, uv).rgb;                  // how broken its coat, how handled, which way it is rubbed
    let stock = sample(input7, uv).rgb;
    let coated = (1.0 - smoothstep(0.1, 0.4, kind.r)) * (1.0 - kind.g);
    let plated = smoothstep(0.6, 0.9, kind.r) * (1.0 - kind.g);
    var lean = (shape.rg - 0.5) * 2.0;

    // The coat was sprayed on and has the skin of an orange; steel and brass have the lines they were rubbed along.
    let along = mix(vec2<f32>(0.35, 6.5), vec2<f32>(6.5, 0.35), use_.z);
    let grain = noise(at * along) - 0.5;
    let skin = vec2<f32>(noise(at * 1.7) - 0.5, noise(at * 1.7 + 31.0) - 0.5) * 0.05;

    // Rust lifts the coat before it breaks it, and leaves a lip round what it has eaten. Plating holds out longer.
    let rusts = (1.0 - kind.g) * (1.0 - kind.b);
    let past = gone(uv, at) - 0.10 * plated;
    let step_ = vec2<f32>(0.3, 0.0);
    let rises = vec2<f32>(gone(uv + step_.xy * unit, at + step_.xy) - gone(uv - step_.xy * unit, at - step_.xy),
                          gone(uv + step_.yx * unit, at + step_.yx) - gone(uv - step_.yx * unit, at - step_.yx)) / 0.6;
    let swells = smoothstep(-0.16, -0.05, past) * (1.0 - smoothstep(-0.02, 0.01, past));
    let falls_in = smoothstep(-0.02, 0.01, past) * (1.0 - smoothstep(0.03, 0.07, past));
    lean += clamp(rises * (falls_in * 2.4 - swells * 0.7), vec2<f32>(-0.6), vec2<f32>(0.6)) * rusts;
    let eaten = smoothstep(0.0, 0.03, past) * rusts;
    let bloom = smoothstep(-0.20, 0.0, past) * rusts;

    let proud = smoothstep(0.15, 0.9, here - around);
    let flake = cloud(at / 2.6 + 7.0);
    let rubbed = smoothstep(0.35, 0.75, use_.y * (0.45 + 0.8 * proud) + 0.35 * grain);
    let worn = clamp(max(rubbed, smoothstep(0.42, 0.62, use_.x * (0.75 + 0.7 * flake))) - eaten, 0.0, 1.0) * coated;

    let normal = normalize(vec3<f32>(lean + skin * coated + vec2<f32>(0.0, grain * 0.10 * max(worn, 1.0 - coated)),
                                     sqrt(max(0.02, 1.0 - dot(lean, lean)))));
    let lamp = normalize(vec3<f32>(-0.52, -0.66, 0.74));
    // Whether something nearer the lamp stands in the way of its light.
    var hidden = 0.0;
    for (var step_up = 1; step_up <= 26; step_up++) {
        let up = 0.32 * f32(step_up);
        let there = stands(uv + lamp.xy / lamp.z * up * unit);
        hidden = max(hidden, smoothstep(0.0, 0.35 + 0.10 * up, there - here - up));
    }
    let direct = max(dot(normal, lamp), 0.0) * (1.0 - hidden);
    let away = distance(at, vec2<f32>(190.0, 110.0)) / 640.0;
    let falls = 1.30 / (1.0 + 1.3 * away * away);
    let open = clamp(1.0 - 0.26 * max(around - here, 0.0), 0.10, 1.0);
    let halfway = normalize(lamp + vec3<f32>(0.0, 0.0, 1.0));
    let shine = max(dot(normal, halfway), 0.0);

    // What is under a coat, and the steel where the coat is off.
    let iron = params.steel.rgb * (0.62 + 0.55 * noise(at * vec2<f32>(0.3, 5.0)));
    var color = stock * (1.0 + 0.16 * (cloud(at / 30.0) - 0.5));
    color = mix(color, color * vec3<f32>(0.86, 0.60, 0.42), 0.75 * bloom);
    color = mix(color, iron, worn);
    // What a run laid down is thin, and dark only where there is much of it.
    let laid = clamp(water.g * (0.75 + 0.5 * noise(vec2<f32>(at.x * 2.3, at.y * 0.12))), 0.0, 1.0) * rusts;
    let iron_run = mix(params.stained.rgb * 0.9, params.rusty.rgb * 1.5, smoothstep(0.30, 0.80, laid));
    color = mix(color, iron_run, smoothstep(0.02, 0.60, laid) * 0.92);
    // Dust comes to rest on what faces up.
    let dust = smoothstep(0.12, 0.35, water.b) * (1.0 - use_.y) * (0.4 + 0.6 * noise(at * 1.3));
    color = mix(color, vec3<f32>(0.40, 0.36, 0.29), 0.20 * dust * coated);
    // Old rust is a black scale with cracks in it, brown at its edge, and orange and loose only where it is still wet.
    let thick = smoothstep(0.05, 0.22, past);
    let scale = params.rusty.rgb * (0.55 + 0.9 * smoothstep(0.25, 0.7, cloud(at / 1.5 + 3.0)));
    let wet = smoothstep(0.42, 0.85, water.b) * smoothstep(0.45, 0.75, cloud(at / 2.2 + 41.0));
    let crust = mix(mix(params.stained.rgb * 0.52, scale, thick), params.stained.rgb * 1.25, 0.8 * wet);
    color = mix(color, crust * (0.75 + 0.5 * noise(at * 3.1)), eaten);

    let wax = (0.12 * pow(shine, 22.0) + 0.14 * pow(shine, 90.0)) * (1.0 - eaten) * (1.0 - worn) * (1.0 - 0.8 * laid);
    var light = color * (0.24 * open + 1.22 * direct)
        + vec3<f32>(1.0, 0.92, 0.78) * (wax + 0.55 * pow(shine, 34.0) * worn) * (1.0 - hidden);

    // A bare metal gives back the room: plate most of it, raw steel what a dull thing can.
    let back = reflect(vec3<f32>(0.0, 0.0, -1.0), normal);
    let looks = back.xy + (at - vec2<f32>(320.0, 240.0)) / 900.0;
    let polish = mix(0.45, 1.0, plated) * (1.0 - 0.8 * bloom);
    let drawn = 1.0 + 0.5 * grain * mix(1.6, 0.7, plated);
    let gives = (0.20 * open + 0.72 * direct) * drawn + room(looks) * 1.1 * polish * open
        + (1.0 - hidden) * (1.2 * pow(shine, 40.0) + 0.22 * pow(shine, 8.0)) * polish;
    light = mix(light, mix(stock, color, max(bloom, laid)) * gives, (1.0 - coated) * (1.0 - eaten) * (1.0 - kind.g));
    // Brass does too, brown where it has dulled and yellow where it is rubbed.
    let tarnish = 0.75 * smoothstep(0.35, 0.7, cloud(at / 9.0 + 17.0)) + 0.5 * (1.0 - open);
    let dull = clamp(tarnish - 0.9 * use_.y, 0.0, 1.0);
    let metal = mix(params.brass.rgb, params.brass.rgb * vec3<f32>(0.50, 0.44, 0.40), dull);
    let brassy = room(back.xy) * (1.0 - 0.75 * dull) * 1.7 + 0.16 * open + 1.02 * direct
        + (1.0 - 0.8 * dull) * 0.9 * pow(shine, 26.0) * (1.0 - hidden);
    light = mix(light, metal * brassy, kind.g);
    let rubber = vec3<f32>(0.022, 0.021, 0.019) + 0.05 * direct + 0.10 * pow(shine, 14.0) * (1.0 - hidden);
    light = mix(light, rubber, kind.b);

    light *= falls;
    let shows = mix(mix(color, stock * 1.4, 1.0 - coated), metal * 1.3, kind.g) * (1.0 - kind.b);
    light += shows * vec3<f32>(0.10, 0.52, 0.05) * sample(input5, uv).g * (0.5 + 0.9 * length(lean));
    for (var button = 0; button < 3; button++) {
        light += shows * from_lamp(at, normal, vec2<f32>(params.lamps[button], LAMPS_DOWN)) * mix(0.60, 0.30, plated);
    }
    return vec4<f32>(clamp(light, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def sheet_work() -> Work:
    """The whole plate, from the two sheets it is of to the letters, in the order it was put together."""
    work = Work(WIDTH, HEIGHT)
    # The water comes in where one strip butts on another or ends, and through the holes of the rivets that are lost. What
    # drips from the plate of the name lands on the screw below its corner.
    along, across, below = STRIPS
    for x, y, amount, reach in ((along[0] + 2, 319, 1, 26), (across[0] + 3, 33, 0.75, 12), (across[0] + 3, 273, 0.8, 16),
                                (below[0], 319, 0.8, 20), (9, 35, 0.75, 9), (along[0] + 4, 0, 0.8, 26), (along[0] + 4, HEIGHT, 0.75, 30),
                                *((*hole, 1, 32) for hole in LOST[:1]), *((*hole, 0.9, 15) for hole in LOST[1:])):
        work.leaks.append((x, y, amount, reach))
    work.plate((1.5, 1.5, 324, HEIGHT - 3), THICK["sheet"], "coat", kind="sheets")
    work.plate((328, 1.5, WIDTH - 329.5, HEIGHT - 3), THICK["sheet"], "coat", kind="sheets")
    # Strips over the seams, and rivets through all three.
    for place in STRIPS:
        work.plate(place, THICK["strip"], "raw", kind="strips", radius=1)
    # Plates on the sheets, and the tabs of the folder each over the one behind it.
    for place in (SPECIAL, POINTS, *PLAQUES.values()):
        work.plate(place, THICK["plate"], "enamel")
    for index, (tab, (x, y, width, height)) in enumerate(TABS.items()):
        work.plate((x, y, width, height + 6), 1.4 + 1.0 * index, "enamel", radius=3, shade=(0.62, 0.70, 1)[index])
    # Where something has struck an edge.
    for chipped in ((SPECIAL[0] + 1, 262, 2.2, 6), (SPECIAL[0] + 118, 267, 6, 1.8), (POINTS[0] + 1, 257.5, 3, 3),
                    (POINTS[0] + 236, 258.9, 6, 1.6), (PLAQUES["name"][0] + 1, 25, 3, 3), (103.4, 333, 2, 4)):
        work.chip(*chipped)
    # What is cut through them: louvres pressed out over the slot under each, windows, and tubes from behind.
    for y in range(40, 214, 9):
        part, across, down = work.near(341, y, 16, 7, 0)
        hood = np.minimum(across, 16 - across).clip(0, 1.4) / 1.4 * (down / 5).clip(0, 1)
        work.stands[part] = np.where(down < 5, work.stands[part] + 2.6 * hood, work.stands[part] - 3 * (hood > 0.3))
        work.broken[part] = np.maximum(work.broken[part], 0.75 * hood * np.exp(-((down - 5) / 0.5) ** 2))
        work.count["louvres"] += 1
    for place in COUNTERS:
        work.plate([place[0] - 1.6, place[1] - 1.6, place[2] + 3.2, place[3] + 3.2], 1.2, "raw", kind="counters", bevel=0.8)
        work.hole(place, -3.0)
    for place in FACES:
        work.tube(place, RIM, THICK["frame"], ROUND)
    for place in GRADES:
        work.tube(place, 2.0, 1.6, 4)
    work.hole(SLOT, -4.0, radius=2)
    for x in BUTTONS.values():
        work.nut(x, 461)
    for place in ARROWS:
        work.plate(place, 2.8, "plated", kind="keys")
    # What holds them.
    for x, y, width, height in STRIPS:
        for at in range(12, max(width, height) - 6, FASTENED):
            work.rivet(*((x + at, y + height / 2) if width > height else (x + width / 2, y + at)))
    for x, y, width, height in PLAQUES.values():
        for at in (x + 5, x + width - 5):
            work.screw(at, y + height / 2, 1.8)
    for corners, inset in ((FACES, 3.2 - RIM), ((SPECIAL, POINTS), 4.1)):
        for x, y, width, height in corners:
            for at in (x + inset, x + width - inset):
                for down in (y + inset, y + height - inset):
                    work.screw(at, down, 2.3 if inset < 0 else 2.6)
    # The letters.
    for key, words in ("name", WHO["name"]), ("age", f"AGE {WHO['age']}"), ("sex", WHO["sex"]):
        work.letters(words, 23, PLAQUES[key], room=PLAQUES[key][2] - 18)
    for tab, (x, y, width, _) in TABS.items():
        work.letters(tab, 21 if tab == "PERKS" else 19, (x, y + 1, width, 26), rise=2.4 if tab == "PERKS" else 1.5)
    for place, corners in zip(ARROWS, ([(2, 8), (5, 3.5), (8, 8)], [(2, 4), (8, 4), (5, 8.5)])):
        work.cast(place, lambda pen: pen.path(Path.polygon(corners)), rise=0.9, bevel=0.5)
    for name, top in zip(PRIMARIES, ROWS):
        work.letters(name + "-", 28, (13, top - 3, 42, 30))
    work.letters("SKILLS", 19, (372, 0, 72, 18))
    work.letters("SKILL POINTS", 23, (392, 230, 124, 28))
    for name, x in BUTTONS.items():
        work.letters(name, 22, (x + 11, 448, {"PRINT": 52, "DONE": 48, "CANCEL": 62}[name], 26))
    # Hands.
    for x in BUTTONS.values():
        work.touched(x, 461, 13)
        work.touched(x + 34, 461, 26, 0.45)
    for x, y, width, height in ARROWS:
        work.touched(x + width / 2, y + height / 2, 9)
    for x, y, width, height in TABS.values():
        work.touched(x + width / 2, y + 8, 26, 0.55)
    for y in range(int(SLOT[1]), int(SLOT[1] + SLOT[3]), 5):
        work.touched(SLOT[0] + 2, y, 3, 0.7)
    work.upright[:, (SLOT[0] - 6) * CELLS:] = 1              # the carriage rubs down it and not across
    return work


# The tubes. What is lit is a table of numbers, one for each of the screen's 640 by 480 pixels, each a colour of
# `PALETTE`; the beam then writes it on the glass a line at a time.

GENERATOR = {}
for block in ART["generator"]:
    drawn = np.array([list(line) for line in block["rows"]]) == "#"
    ends = [-1, *(at for at, character in enumerate(block["rows"][0]) if character == " "), drawn.shape[1]]
    GENERATOR |= {letter: drawn[:, start + 1:end] for letter, start, end in zip(block["of"], ends, ends[1:])}


def wide(words):
    return sum(GENERATOR[letter].shape[1] + 1 for letter in words) - 1


def write(table, x, y, words, color):
    """Words from the generator, each letter as wide as its own dots and one pixel from the next."""
    for letter in words:
        dots = GENERATOR[letter]
        table[y:y + dots.shape[0], x:x + dots.shape[1]][dots] = color
        x += dots.shape[1] + 1


def counted(name):
    """Whether a figure is so many in a hundred."""
    return name in (*SKILLS, "skills", "fighting") or "Res." in name or "Chance" in name


def effects(had, room):
    """What a trait or a perk adds, in as many lines as it takes in so many pixels. What is added alike is said once for
    all that follow on a line."""
    adds, lines, last = dict(EFFECTS[had]), [], None
    if len(fighting := {adds.get(name) for name in FIGHTING}) == 1 and None not in fighting:
        adds = {name: amount for name, amount in adds.items() if name not in FIGHTING} | {"fighting": fighting.pop()}
    for name, amount in adds.items():
        added = f"{amount:+}{'%' if counted(name) else ''}"
        part = f"{added} {SAID.get(name, name)}"
        more = f"{lines[-1]}, {SAID.get(name, name) if added == last else part}" if lines else part
        lines = [*lines[:-1], more] if wide(more) <= room else [*lines, part]
        last = added
    return lines


@cache
def screen(on, count):
    """The table of all that is lit: the cursor on one entry, after so many presses."""
    who, table = pressed(count), np.zeros((HEIGHT, WIDTH), np.uint8)

    def listed(place, inset, pitch, value_at, rows):
        for index, (name, value, color) in enumerate(rows):
            write(table, place[0] + inset[0], place[1] + inset[1] + pitch * index, name, color)
            write(table, place[0] + value_at, place[1] + inset[1] + pitch * index, value, color)

    listed(LIST, (14, 4), LINE, 207, [
        (name, f"{who.skill(name)}%", {(0, 0): LIT, (1, 0): TAGGED, (0, 1): CHOSEN, (1, 1): BOTH}[
            name in who.tagged, name == on]) for name in SKILLS])
    listed(STATUS, (10, 11), 13, 84, [("Hit Points", f"{who.hit_points}/{who.hit_points}", LIT),
                                      *((name, "", UNLIT) for name in CONDITIONS)])
    listed(DERIVES, (10, 9), 13, 100, [
        (name, f"{value}{'%' if counted(name) else ''}", LIT) for name, value in who.derived.items()])
    listed(LEVEL, (9, 4), LINE, 0, [(f"Level: {who.level}", "", LIT), (f"Exp: {who.experience:,}", "", LIT),
                                    (f"Next Level: {who.reaches(who.level + 1):,}", "", LIT)])
    for place, (name, value) in zip(GRADES, who.primaries.items()):
        write(table, place[0] + 5, place[1] + 5, WORDS[value - 1], CHOSEN if name == on else LIT)
    left, right, y = FOLDER[0] + 10, FOLDER[0] + FOLDER[2] - 10, FOLDER[1] + 7
    for kind, listed_ in ("perks", who.perks), ("traits", who.traits):
        heading(table, y, kind.upper(), left, right)
        for place, had in enumerate(listed_):
            write(table, left, y + 11, had, LIT)
            told = effects(had, right - left - 98)
            if had in ASKS:                                  # when it was taken, and what it asked for then
                needs = ", ".join(f"{name} {least}" for name, least in ASKS[had][2].items())
                asks = f"at {PERK_EVERY * (place + 1)}: {needs}"
                beside = wide(told[0]) + 8 + wide(asks) <= right - left - 98
                write(table, right - wide(asks), y + (11 if beside else 21), asks, LIT)
                told += [] if beside or len(told) > 1 else [""]
            for line in told:
                y += 10
                write(table, left + 98, y + 1, line, LIT)
        y += 14
    return table


def heading(table, y, words, left, right):
    """A word in the middle of a line across the folder."""
    start = (left + right - wide(words)) // 2
    table[y + 3, left:right] = LIT
    table[y + 3, start - 4:start + wide(words) + 4] = 0
    write(table, start, y, words, LIT)


def burnt():
    """Where the phosphor has worn: under all that is lit, where it is not seen, and where something stood for long and
    no longer does: the skills' figures before any step was bought, and at the foot of the folder the headings of its
    other two pages, each under its own tab."""
    fresh = Character(**{**WHO, "steps": None, "perks": [], "experience": 0})
    table = np.minimum(screen(None, 0), 1)
    for index, name in enumerate(SKILLS):
        write(table, LIST[0] + 207, LIST[1] + 4 + LINE * index, f"{fresh.skill(name)}%", 1)
    for tab in ("KARMA", "KILLS"):
        heading(table, FOLDER[1] + 101, tab, TABS[tab][0] + 2, TABS[tab][0] + TABS[tab][2] - 2)
    return table.astype(np.float32)


def picture(table, colors):
    """A table as a drawing whose every pixel is a square, in its palette."""
    ink = [(0, 0, 0), *(tuple(bytes.fromhex(colors[at][1:])) for at in sorted(colors))]
    height, width = table.shape
    sheet = Graphics(width, height)
    sheet.image(io.image(np.array(ink, np.uint8)[table]), 0, 0, width, height, image_rendering="pixelated")
    return sheet


def glass(place):
    """What is seen of the front of a tube's glass, worked out once: the room in it, its dust, the shade of its frame.

    A tube's face is a piece of a ball, so it gives back the window and the lamp from where it turns toward them, and
    the rounder it is the more of the room is drawn into it.
    """
    x, y, width, height = place
    across, down = (np.arange(width * CELLS) + 0.5)[None] / CELLS, (np.arange(height * CELLS) + 0.5)[:, None] / CELLS
    u, v = across / width * 2 - 1, down / height * 2 - 1
    round_ = 4 if place in GRADES else ROUND
    aside, below = abs(across - width / 2) - width / 2 + round_, abs(down - height / 2) - height / 2 + round_
    inside = round_ - np.hypot(aside.clip(0), below.clip(0)) - np.maximum(aside, below).clip(None, 0) - 1.6
    covered = (inside * 3).clip(0, 1)
    # Dust is wiped off the middle and stays in the corners, most of it on the lower ledge.
    motes = motion.noise((down + y, across + x), 0.1, 0.9, frequency=1 / 7, num_octaves=4, seed=21)
    dust = (0.30 * (abs(u) ** 5 + abs(v) ** 5) / 2 * (0.55 + 0.45 * v) + 0.42 * np.exp(-(height - 1.8 - down).clip(0) / 1.6)) * motes
    shade = 0.75 * np.exp(-np.minimum(across - 1.6, down - 1.6).clip(0) / 2.6)
    pane_x = (u * (1 - 0.10 * v * v) + 0.86 - 0.05 * v) / 0.36
    pane_y = (v * (1 - 0.12 * u * u) + 0.84 - 0.10 * u) / 0.62
    soft = lambda edge: np.clip(edge * 16 + 0.5, 0, 1)
    window = soft(0.5 - abs(pane_x - 0.5)) * soft(0.5 - abs(pane_y - 0.5))
    window *= soft(abs((pane_x * 2 + 0.5) % 1 - 0.5) - 0.07) * soft(abs((pane_y * 3 + 0.5) % 1 - 0.5) - 0.10)
    gives = 0.055 * window * (1.1 - 0.5 * pane_y.clip(0, 1)) + 0.022 * (0.6 - 0.5 * v)
    light = gives[..., None] * np.array([0.82, 0.90, 0.88]) + dust[..., None] * np.array([0.50, 0.45, 0.34])
    alpha = 1 - (1 - shade) * (1 - gives) * (1 - dust)
    return numbers(width, height, light / np.maximum(alpha, 1e-3)[..., None], alpha * covered)


# `previous()` would keep the light of the frame before, but how fast it dies would then hang on how often a frame is
# drawn. So what was lit before the last change is handed over with how long ago that was.
#
# input0 is what is lit now, input1 the same spread, input2 what was lit before and input3 where the phosphor has worn.
TUBE = """
// One pixel of the screen, as the beam left it on its way across: soft along its line, sharp from line to line. What it
// lit before is dimmer at once, and its white goes to green before it goes out.
fn dot_at(at: vec2<f32>, unit: vec2<f32>) -> vec3<f32> {
    let middle = vec2<f32>(at.x, floor(at.y) + 0.5);
    let aside = vec2<f32>(0.30, 0.0);
    let now = max(sample(input0, (middle + aside) * unit).rgb, sample(input0, (middle - aside) * unit).rgb);
    let before = sample(input2, middle * unit).rgb;
    return max(now, before * 0.55 * exp(-params.since / (params.afterglow * vec3<f32>(0.45, 1.0, 0.4))));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let size = vec2<f32>(1.0) / unit;
    let place = uv * size;
    // The face is a piece of a ball, so the lines on it bow, and it is darker toward its edge.
    let out = abs(place - size * 0.5) - size * 0.5 + params.corner;
    let inside = params.corner - length(max(out, vec2<f32>(0.0))) - min(max(out.x, out.y), 0.0) - 1.6;
    if (inside < 0.0) { return vec4<f32>(0.0); }
    let from_middle = uv * 2.0 - 1.0;
    let round = dot(from_middle, from_middle);
    let at = size * 0.5 * (1.0 + from_middle * (1.0 + 0.012 * (round - 0.6)));
    let faces = (1.0 - 0.11 * pow(round, 1.5)) * min(1.0, 0.45 + inside / 3.0);

    // A bright spot is a wide one, so what is lit fills its line and runs a little into the next, and what is not
    // leaves it dark.
    let above = floor(at.y - 0.5) + 0.5;
    var drawn = vec3<f32>(0.0);
    for (var next = 0; next < 2; next++) {
        let line = above + f32(next);
        let lit = dot_at(vec2<f32>(at.x, line), unit);
        let off = 2.0 * (at.y - line);
        drawn = max(drawn, lit * exp(-off * off / (0.40 + 0.95 * max(lit.r, max(lit.g, lit.b)))));
    }
    let bright = max(drawn.r, max(drawn.g, drawn.b));
    let between = 2.0 * (fract(at.y) - 0.5);
    let beam = exp(-between * between / 0.45);
    // It passes from the top down, slowly enough to be followed, and what it lit dies away until it comes again.
    let left = 0.84 + 0.22 * exp(-fract(params.passed - at.y / 480.0) * 10.0);
    // Burnt phosphor is brown, and no longer answers the beam.
    let worn = smoothstep(0.1, 0.9, sample(input3, at * unit).r) * (1.0 - min(1.0, 5.0 * bright));
    // The set writes the row that is chosen on a brighter ground.
    let chosen = smoothstep(0.0, 0.6, at.y - params.band.x) * smoothstep(0.0, 0.6, params.band.y - at.y);
    let ground = vec3<f32>(0.016, 0.084, 0.020) + vec3<f32>(0.018, 0.105, 0.012) * chosen;
    let spread = sample(input1, at * unit).rgb;
    var color = mix(ground * (0.70 + 0.55 * beam), vec3<f32>(0.135, 0.108, 0.052), 0.75 * worn)
        + drawn * 1.18 + spread * 0.42;
    color *= left * faces;
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * smoothstep(0.0, 0.3, inside);
}
"""


def live(program, *inputs, **uniforms):
    """A program whose uniforms may be live. `shader` itself takes only what they come to."""
    return computed(lambda: shader(program, *inputs, **{name: access(value) for name, value in uniforms.items()}))


# The drums.

WINDOW, NUMERAL = 24, 18               # how deep the window of a counter is, and how far one numeral is from the next
STROKES = {                             # the line down the middle of each numeral, in a room of 10 by 18
    1: "M2 4.4 L5.4 1.6 L5.4 16.4 M2 16.4 L8.8 16.4", 7: "M1.2 1.6 L8.6 1.6 C6.2 6 4.5 11 4.3 16.6",
    2: "M1.5 5 C1.5 2.6 3 1.5 5 1.5 C7 1.5 8.5 2.7 8.5 5 C8.5 9 1.6 11.4 1.6 16.4 L8.9 16.4",
    3: "M1.5 4.6 C1.7 2.6 3.1 1.5 5 1.5 C7.2 1.5 8.3 2.9 8.3 5 C8.3 7.3 6.9 8.6 4.2 8.6 C7 8.6 8.5 10 8.5 12.6 "
       "C8.5 15.1 7.1 16.5 5 16.5 C3 16.5 1.6 15.4 1.5 13.2",
    4: "M6.7 16.8 L6.7 1.8 L1.3 11.9 L9.2 11.9", 5: "M8.4 1.6 L2.3 1.6 L1.9 8.2 C3 7.1 4 6.8 5.1 6.8 C7.4 6.8 8.5 8.6 "
       "8.5 11.5 C8.5 14.7 7.2 16.5 5 16.5 C3 16.5 1.7 15.4 1.5 13.4",
    6: "M8.2 4.2 C7.8 2.4 6.6 1.5 5.1 1.5 C2.6 1.5 1.5 3.6 1.5 8 L1.5 12.2 C1.5 15 3 16.5 5 16.5 C7 16.5 8.5 15 8.5 12 "
       "C8.5 9.2 7 7.8 5 7.8 C3 7.8 1.5 9.2 1.5 12",
    8: "M5 8.4 C2.9 8.4 1.8 7 1.8 5 C1.8 2.8 3.1 1.5 5 1.5 C6.9 1.5 8.2 2.8 8.2 5 C8.2 7 7.1 8.4 5 8.4 C2.7 8.4 1.5 10 "
       "1.5 12.4 C1.5 15 2.9 16.5 5 16.5 C7.1 16.5 8.5 15 8.5 12.4 C8.5 10 7.3 8.4 5 8.4 Z",
    0: "M5 1.5 C7.2 1.5 8.5 3 8.5 5.5 L8.5 12.5 C8.5 15 7.2 16.5 5 16.5 C2.8 16.5 1.5 15 1.5 12.5 L1.5 5.5 C1.5 3 2.8 "
       "1.5 5 1.5 Z",
}


def rim():
    """What is printed round a wheel, unrolled: the ten numerals, and the first again so that it joins."""
    strip = Graphics(14, NUMERAL * 11)
    strip.no_fill()
    strip.stroke("#ffffff")
    strip.stroke_width(3.0)
    strip.stroke_linejoin("round")
    for place in range(11):
        with strip.state():
            strip.translate(2.8, NUMERAL * place + 1.6)
            strip.scale(0.84, 0.82)
            numeral = Path.from_svg(STROKES[6 if place == 9 else place % 10])
            # A nine is a six stood on its head.
            strip.path(numeral.transformed((-1, 0, 0, -1, 10, 18)) if place == 9 else numeral)
    return strip


# Two wheels on one shaft, in a window that also lets the edge of the numeral before and the one after be seen. A numeral
# is a tenth of the way round, and the pin on the wheel of ones takes the wheel of tens on by one while it goes from
# nine to nought.
WHEELS = NOISE + f"""
const WINDOW = {WINDOW:.1f};
const NUMERAL = {NUMERAL:.1f};
""" + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit;
    if (at.y > WINDOW) { return vec4<f32>(0.0); }
    let wheel = floor(at.x / 14.0);
    let across = at.x - wheel * 14.0;
    let ones = params.count - 10.0 * floor(params.count / 10.0);
    var turned = floor(params.count / 10.0) + max(0.0, ones - 9.0);
    if (wheel == params.wheels - 1.0) { turned = ones; }
    let radius = NUMERAL * 10.0 / 6.2831853;
    let turn = asin((at.y - WINDOW * 0.5) / radius);
    let round = turned + 0.5 + turn * radius / NUMERAL;
    let place = round - 10.0 * floor(round / 10.0);
    let printed = sample(input0, vec2<f32>(across, place * NUMERAL) * unit).a;
    // A wheel has a rim of bright metal at either side, and turns clear of the next.
    let side = min(across, 14.0 - across);
    let there = smoothstep(0.25, 0.55, side);
    let metal = 1.0 - smoothstep(1.35, 1.6, side);
    let foot = 1.0 - 0.6 * exp(-max(side - 1.5, 0.0) * 1.9);
    // The drum leans away above and below, and the frame of the window stands between it and the lamp.
    let leans = vec3<f32>(0.0, sin(turn * 3.0), cos(turn * 3.0));
    let lamp = normalize(vec3<f32>(-0.42, -0.60, 0.80));
    let under = smoothstep(0.0, 6.5, at.y) * smoothstep(-2.5, 4.0, at.x);
    let direct = max(dot(leans, lamp), 0.0) * (0.12 + 0.88 * under) * (0.35 + 0.65 * leans.z);
    // White ink has yellowed, and is rubbed thin where one numeral runs against the next wheel's.
    let thin = 1.0 - 0.35 * smoothstep(0.55, 0.85, cloud(vec2<f32>(across * 0.9, place * 9.0) + wheel * 7.0));
    var color = mix(vec3<f32>(0.060, 0.056, 0.050), vec3<f32>(0.94, 0.90, 0.78), printed * thin) * foot;
    color = mix(color, vec3<f32>(0.62, 0.57, 0.46), metal);
    color *= 0.10 + 1.30 * direct;
    // One line of light lies along the round of it, and is broken only by the gap.
    let shine = max(dot(leans, normalize(lamp + vec3<f32>(0.42, 0.0, 1.0))), 0.0);
    color += vec3<f32>(1.0, 0.94, 0.82) * (0.20 * pow(shine, 90.0) + 0.05 * pow(shine, 14.0)) * (1.0 + 2.2 * metal) * under;
    return vec4<f32>(color * there, 1.0);
}
"""


# The lamps under their caps.
LAMP = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = (uv - 0.5) * 2.0 / (1.0 - 0.05 * params.lit);
    let away = length(at);
    let cover = 1.0 - smoothstep(0.93, 1.0, away);
    let rise = sqrt(max(0.0, 1.0 - away * away * 0.92));
    let normal = vec3<f32>(at * 0.96, rise);
    let lamp = normalize(vec3<f32>(-0.52, -0.66, 0.74));
    // Red glass is darker the more of it is looked through, and its back is cut in rings that throw the light forward.
    let rings = 0.92 + 0.08 * cos(away * 34.0);
    let through = exp(-2.2 * (1.0 - rise));
    let deep = params.glass.rgb * (0.20 + 0.60 * max(dot(normal, lamp), 0.0) * through) * rings;
    // The light that goes in at the upper left comes out at the lower right.
    let caught = params.glass.rgb * 0.75 * smoothstep(0.25, 0.8, dot(at, vec2<f32>(0.62, 0.78))) * through * rings;
    let coil = abs(at.y + 0.10 + 0.07 * sin(at.x * 34.0));
    let wire = exp(-coil * coil * 90.0) * smoothstep(0.52, 0.42, abs(at.x));
    // Low, it is the wire that is seen; full on, the whole of the glass burns.
    let burns = params.glass.rgb * (0.34 + 1.2 * params.lit) * (0.40 + 1.1 * exp(-away * away * 2.4)) * rings
        + vec3<f32>(1.0, 0.60, 0.30) * (wire * (0.75 + 0.5 * params.lit) + 0.75 * params.lit * exp(-away * away * 7.0));
    let back = reflect(vec3<f32>(0.0, 0.0, -1.0), normal);
    let front = room(back.xy) * (0.10 + 0.5 * pow(1.0 - rise, 3.0));
    return vec4<f32>(clamp(deep + caught + burns + front, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * cover;
}
"""

# What the lamp of a pressed button does to the metal round it: the same work, lit from there.
LAMPLIGHT = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let kind = sample(input1, uv).rgb;
    let lean = (sample(input0, uv).rg - 0.5) * 2.0;
    let normal = vec3<f32>(lean, sqrt(max(0.02, 1.0 - dot(lean, lean))));
    let metal = mix(sample(input2, uv).rgb, vec3<f32>(0.95, 0.72, 0.35), kind.g) * (1.0 - kind.b);
    let light = metal * from_lamp(uv / unit, normal, params.lamp) * 2.2;
    return vec4<f32>(light, max(light.r, max(light.g, light.b)));
}
"""


# The card.


def limb(*joints, wide):
    """A part of the body: a band through its joints, as wide at each length of it as `wide` says, round at both ends."""
    band = brush.ribbon(shapes.curve(joints, tension=0.35), [2 * each for each in wide])
    return paths.union(band, Path.circle(*joints[0], wide[0]), Path.circle(*joints[-1], wide[-1]))


# Where the elbow and the wrist of each arm are and which way its hand goes on, and the parts of what is held.
POSES = {
    "standing": (((26.5, 56), (29, 76), (2, 7)), ((72, 55), (72.5, 75), (-1, 7)), []),
    "strong": (((14, 40), (23, 20), (2, -6)), ((86, 39), (77, 19), (-2, -6)), []),
    "club": (((26.5, 56), (29, 76), (2, 7)), ((82, 48), (80, 29), (0, -6)),
             [limb((79.0, 28), (81.2, 20), (88, 1.5), wide=(2.1, 1.7, 2.9, 4.1))]),
    "rifle": (((22.5, 56), (32.5, 70), (6.5, -3)), ((82, 60), (71, 56.5), (-5, -5)),
              [limb((16, 80.6), (39, 67), wide=(5.4, 2.8)), limb((36, 68.7), (69, 49.2), wide=(2.6, 2.3)),
               limb((66, 51), (92, 35.6), wide=(1.3, 1.3))]),
    "bag": (((26.5, 56), (29, 76), (2, 7)), ((74, 56), (76, 76), (0, 6)),
            [Path.polygon([(67, 82), (86, 82), (90, 101), (63, 101)])]),
}


def person(pose):
    """The outline of a person, with no face and nothing that says who, and of what is held, in front of the body and
    behind the hands.

    The weight is on the leg to the left: that hip is up, the shoulder over it down, and the other knee is let go.
    """
    left, right, held = POSES[pose]
    trunk = shapes.curve([(45.6, 27), (37, 30.6), (34.6, 36), (38.2, 47), (39.6, 58), (37, 70), (38, 79), (49, 82),
                          (60.5, 81), (62, 72), (58.6, 58), (60.4, 46), (64.8, 34.5), (62, 28.6), (53.6, 26)],
                         tension=0.25, closed=True)
    left_shoe = [(39.6, 119), (46.6, 119), (47.4, 125.6), (33.4, 125.8), (32.6, 123.4)]
    right_shoe = [(60.2, 116), (66.8, 115.6), (76.4, 121.4), (75.4, 124), (61, 124.6)]
    parts = [Path.ellipse(49.2, 13, 7.4, 8.8), limb((49.4, 20), (49.6, 30), wide=(3.5, 4.2)), trunk,
             limb((44.2, 76), (42.8, 99), (43.2, 121), wide=(7.0, 5.0, 4.9, 3.2)),
             limb((55.4, 77), (61.4, 98), (63.6, 118), wide=(6.8, 4.8, 4.8, 3.1)),
             *(shapes.curve(shoe, tension=0.4, closed=True) for shoe in (left_shoe, right_shoe))]
    fists, hands = [], []
    for side, (elbow, wrist, on) in (-1, left), (1, right):
        shoulder = (39.4, 35.4) if side < 0 else (60.4, 33.6)
        sleeve = limb(shoulder, elbow, wrist, wide=(5.0, 4.3, 3.9, 4.0, 2.7))
        x, y = wrist
        fist = limb((x, y), (x + 0.5 * on[0], y + 0.5 * on[1]), (x + on[0], y + on[1]), wide=(2.6, 3.7, 3.0))
        parts += [sleeve, fist]
        fists.append(fist)
        hands.append(paths.subtract(fist, sleeve))
    # A collar, the line the coat is closed on, and a belt that leans as the hips do: bands with hardly any width, so
    # that what is held in front of them can be taken out of them.
    seams = [brush.ribbon(Path.from_svg(line), 0.15) for line in (
        "M44.4 27.4 Q49 31.6 54.6 26.8", "M49.2 30 Q50.4 48 49.6 65", "M38.4 64.6 Q49.4 67.4 60.4 66.4")]
    drawn = [paths.union(*parts), *seams]
    if held:
        tool = paths.subtract(paths.union(*held), paths.union(*fists))
        drawn = [*(paths.subtract(part, tool) for part in drawn), tool]
    lines = [line for part in (*drawn, *hands) for line in part.subpaths()]
    # Where two edges nearly meet, a cut leaves slivers, which are no part of him.
    return [line for line in lines if max(line.bounds()[2:]) > 4]


# The stock a card is of. `turn` tells one card from another.
PAPER = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let size = vec2<f32>(1.0) / unit;
    let at = uv * size;
    let own = at + params.turn * vec2<f32>(37.0, 53.0);
    let low = size - vec2<f32>(6.0);

    // Three sides were cut by a knife and are only rubbed round at the corners. The top was torn off a block.
    let half = (low - vec2<f32>(6.0)) * 0.5;
    let middle = low * 0.5 + 3.0;
    let corner = 3.0 + 4.0 * chance(vec2<f32>(params.turn, sign(at.x - middle.x) + 3.0 * sign(at.y - middle.y)));
    let out = abs(at - middle) - half + corner;
    var inside = corner - length(max(out, vec2<f32>(0.0))) - min(max(out.x, out.y), 0.0);
    inside += 0.5 * (noise(own / 2.0) - 0.5);
    let torn = at.y - 6.0 - 3.4 * noise(vec2<f32>(own.x / 5.0, params.turn)) - 1.6 * noise(own * vec2<f32>(0.9, 0.5));
    inside = min(inside, torn);

    // A lamp stands under its lower edge at three places, and has scorched it there.
    var heat = 0.0;
    for (var lamp = 0; lamp < 3; lamp++) {
        let beyond = (at - vec2<f32>(params.lamps[lamp], size.y + 15.0)) * vec2<f32>(0.8, 1.0);
        heat = max(heat, 1.0 - (length(beyond) + 9.0 * (cloud(own / 7.0) - 0.5)) / 40.0);
    }
    inside = min(inside, (0.42 - heat) * 60.0);
    let sheet = smoothstep(0.0, 0.5, inside);

    // Its fibres; the brown it has gone from the edges in, where the air came at it; the foxing, where damp stood.
    let fibre = noise(own * vec2<f32>(0.5, 3.0)) * 0.5 + noise(own * 2.3) * 0.5;
    var color = mix(vec3<f32>(0.70, 0.585, 0.385), vec3<f32>(0.44, 0.31, 0.165), exp(-inside / 10.0) * 0.85);
    color *= 0.90 + 0.13 * fibre + 0.10 * (cloud(own / 40.0) - 0.5);
    let damp = smoothstep(0.35, 1.0, at.y / size.y + 0.5 * (cloud(own / 50.0) - 0.5));
    let cell = floor(own / 11.0);
    var fox = 0.0;
    for (var place = 0; place < 9; place++) {
        let beside = cell + vec2<f32>(f32(place % 3) - 1.0, f32(place / 3) - 1.0);
        let spot = (beside + vec2<f32>(chance(beside), chance(beside + 9.0))) * 11.0;
        let grows = pow(chance(beside + 4.0), 5.0) * 4.6 * damp;
        let from_it = length(own - spot) + 0.8 * (noise(own) - 0.5);
        fox = max(fox, smoothstep(grows, grows * 0.25, from_it) * step(0.35, grows));
    }
    color = mix(color, vec3<f32>(0.40, 0.21, 0.09), 0.55 * fox);

    // It was folded in four to go in a pocket, not quite in the middle. Each quarter still leans away from the folds it
    // hangs by, most of all beside them, so one side of a fold is turned to the lamp and the other from it.
    let slip = (vec2<f32>(chance(vec2<f32>(params.turn, 3.0)), chance(vec2<f32>(params.turn, 8.0))) - 0.5) * 16.0;
    let fold = at - middle - slip + 1.2 * (vec2<f32>(noise(own.yy / 9.0), noise(own.xx / 9.0)) - 0.5);
    let turned = -sign(fold) * (exp(-abs(fold) / 26.0) * 0.12 + exp(-abs(fold) / 5.0) * 0.10);
    color *= 1.0 + turned.x + turned.y;
    // Hands have left grime along the folds, and a thumb has at the edge it was held by.
    let smear = exp(-abs(fold) / 3.4) * (0.25 + 0.9 * noise(own.yx / vec2<f32>(9.0, 9.0) + 3.0));
    color = mix(color, vec3<f32>(0.25, 0.19, 0.12), 0.34 * clamp(max(smear.x, smear.y), 0.0, 1.0));
    let thumb = (at - vec2<f32>(size.x - 12.0, size.y * 0.60)) * mat2x2<f32>(0.90, 0.44, -0.44, 0.90) / vec2<f32>(9.0, 12.5);
    let loops = thumb * vec2<f32>(10.0, 5.5) + vec2<f32>(3.0 * thumb.y * thumb.y, 4.5);
    let ridges = (0.5 + 0.5 * cos(length(loops) * 4.6 + 5.0 * noise(own / 6.0))) * smoothstep(0.15, 0.6, noise(own / 1.6));
    let pressed = smoothstep(1.0, 0.45, length(thumb) + 0.35 * (noise(own / 3.0) - 0.5));
    color = mix(color, vec3<f32>(0.22, 0.16, 0.10), 0.34 * pressed * ridges);
    // The skin is off along the folds, and where they cross it has gone through, with the fibres left standing in it.
    let line = exp(-fold * fold / 0.5);
    let worn = max(line.x, line.y) * (0.45 + 0.55 * noise(own / 3.0));
    color = mix(color, vec3<f32>(0.80, 0.71, 0.53), 0.60 * worn);
    let ditch = exp(-(fold - 1.1) * (fold - 1.1) / 0.9);
    color *= 1.0 - 0.26 * (ditch.x + ditch.y);
    let around = atan2(fold.y, fold.x);
    let reach = 2.5 + 2.2 * pow(abs(cos(around)), 14.0) + 1.3 * pow(abs(sin(around)), 18.0)
        + 3.4 * (noise(vec2<f32>(around * 1.7 + 9.0, params.turn)) - 0.5) - 1.6 * pow(noise(vec2<f32>(around * 11.0, 4.0)), 3.0);
    let split = length(fold) - reach;
    let through = smoothstep(0.30, -0.10, split);
    color = mix(color, vec3<f32>(0.84, 0.76, 0.58) * (0.65 + 0.5 * noise(own * 4.0)),
                smoothstep(1.5, 0.1, split + 1.6 * (noise(own * 1.7) - 0.35)) * 0.8);
    color *= 1.0 - 0.35 * smoothstep(3.4, 1.6, split) * smoothstep(1.2, 1.8, split);
    let tear = smoothstep(2.6, 0.4, torn);
    color = mix(color, vec3<f32>(0.80, 0.72, 0.55), 0.7 * tear);
    let char_ = smoothstep(0.10, 0.36, heat);
    color = mix(color, vec3<f32>(0.30, 0.15, 0.06), 0.85 * char_);
    color = mix(color, vec3<f32>(0.05, 0.035, 0.025), smoothstep(0.32, 0.41, heat));
    return vec4<f32>(color, 1.0) * sheet * (1.0 - through);
}
"""


def workings(on, who):
    """How the figure on a card is come by, a line for each part: what it is, and what it adds."""
    if on in SKILLS:
        rule = SKILLS[on]
        lines = [(f"{rule.start}% + {rule.worked(who.primaries)}", f"{rule.of(who.primaries)}%")]
        lines += [(had, f"{EFFECTS[had].get('skills', 0) + EFFECTS[had].get(on, 0):+}%") for had in who.had
                  if {"skills", on} & EFFECTS[had].keys()]
        lines += [("Tagged", f"+{TAG}%")] if on in who.tagged else []
        steps, paid = who.steps[on], who.paid[on]
        lines += [(f"{steps} step{'s' * (steps != 1)} of {who.step(on)}%, for {paid} point{'s' * (paid != 1)}",
                   f"+{steps * who.step(on)}%")]
        return [*lines, ("", f"{who.skill(on)}%")]
    given = [f"{had} {EFFECTS[had].get('each', 0) + EFFECTS[had].get(on, 0):+}" for had in who.had
             if {"each", on} & EFFECTS[had].keys()]
    rules = {"Hit Points at first": HIT_POINTS, "Hit Points a level": HIT_POINTS_A_LEVEL, "Points a level": POINTS_A_LEVEL,
             **DERIVED}
    gains = {**{name: who.gains(name) for name in DERIVED}, "Points a level": who.gains("points"),
             "Hit Points at first": who.gains("Hit Points")}
    return [(", ".join([f"Chosen {who.chosen[on]}", *given]), str(who.primaries[on])),
            *((name, rule.whole() + (f", {gains[name]:+}" if gains.get(name) else "")) for name, rule in rules.items()
              if on in rule.times)]


def remark(on, who):
    """What stands under the sum: what the next step of a skill takes, or which skills a primary goes into."""
    if on not in SKILLS:
        skills = [name for name, rule in SKILLS.items() if on in rule.times]
        return f"It goes into {len(skills)} skills: {', '.join(skills)}." if skills else ""
    value = who.skill(on)
    if value >= MOST:
        return f"No skill goes past {MOST}%."
    dearer = next((after for after in range(value, MOST) if cost(after) > cost(value)), None)
    return (f"The next step is +{who.step(on)}% and costs {cost(value)}" + (f", and {who.left} is left" * (cost(value) > who.left))
            + (f"; from {dearer}% it costs {cost(dearer)}." if dearer else "."))


def card(index, on, time):
    """The card of one entry, laid on the one before it when the cursor comes there. The one before is squared up under
    it as it comes down and is then taken from beneath, and the last goes with CANCEL. Its sum is worked again with each
    press."""
    start = VISITS[index][0]
    after = VISITS[index + 1][0] if index + 1 < len(VISITS) else None
    who = Character(**WHO)

    def laid(at):
        return motion.tween(time() - at, 0, 1, DEAL, easing="cubic-out") if time() >= at else 0

    gone = computed(lambda: motion.tween(time() - LOOP + 0.35, 0, 1, 0.35, easing="cubic-in") if after is None else 0)
    high = computed(lambda: 1 - laid(start) + gone())
    lies, next_lies = (motion.random((place % len(VISITS), 3), -0.014, 0.014) for place in (index, index + 1))
    named = on if on in SKILLS else PRIMARIES[on]
    beside = (f"{SKILLS[on].start}% + {SKILLS[on]}" if on in SKILLS
              else f"{who.primaries[on]} · {WORDS[who.primaries[on] - 1]}")
    figure = person(CARDS[on]["figure"])

    def drawing(pen: Graphics):
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.15)
        pen.stroke_linejoin("round")
        pen.stroke_linecap("round")
        pen.translate(0, 5)
        for line in figure:
            pen.path(line)

    lines = computed(lambda: workings(on, pressed(presses(time()))))

    def line(at, name, value):
        total = on in SKILLS and not name
        return row(text(computed(lambda: lines()[at][0]), classes="flow"),
                   box(classes=["flow", "leader", {"blank": not (name and value)}]),
                   text(computed(lambda: lines()[at][1]), classes="flow", font_weight=800 if total else None),
                   classes="flow working")

    return box(
        image(shader(PAPER, turn=index, lamps=[x - CARD[0] + 4 for x in BUTTONS.values()]), classes="whole"),
        box(text(named, classes="flow title"), text(beside, classes="flow", font_size=8), classes="entry"),
        box(left=12, top=35, width=265, height=1.6, background=INK),
        text(CARDS[on]["blurb"], classes="blurb"),
        box([line(at, *parts) for at, parts in enumerate(workings(on, who))],
            text(computed(lambda: remark(on, pressed(presses(time())))), classes="flow remark"), classes="workings"),
        canvas(drawing, left=184, top=38, width=100, height=134),
        classes="card",
        display=computed(lambda: "block" if time() >= start and (after is None or time() < after + DEAL) else "none"),
        opacity=computed(lambda: min(1, 6 * laid(start)) * (1 - gone())),
        rotate=computed(lambda: lies + 0.05 * (1 - laid(start)) + ((next_lies - lies) * laid(after) if after else 0)),
        scale=computed(lambda: 1 + 0.05 * high()),
        translate_x=computed(lambda: 10 * (1 - laid(start)) + 30 * gone()),
        translate_y=computed(lambda: 26 * (1 - laid(start)) + 60 * gone()),
        filter=computed(lambda: f"drop-shadow({1.6 + 7 * high():.2f}px {2.2 + 9 * high():.2f}px "
                                f"{1.6 + 5 * high():.2f}px #000000d8)"))


@cache
def carriage_work():
    """What runs beside the skills: a plate with its two keys, and a window for a wheel."""
    work = Work(40, 28)
    work.stands += LOW
    part, inside = work.inside((1, 1, 37, 25), 2.5)
    work.stands[part] = np.where(inside > 0, 3.0 * (inside / 1.0).clip(0, 1), LOW)
    work.of(np.s_[:, :], True, "enamel")
    work.count["plates"] += 1
    work.hole((6, 7, 9, 13), -2.5)
    for y in (3, 14):
        work.plate((21, y, 14, 9), 2.0, "plated", kind="keys", bevel=1.2)
        work.touched(28, y + 4, 9)
    for sign_, y in ("+", 3), ("−", 14):
        work.letters(sign_, 13, (21, y, 14, 9), rise=0.9, bevel=0.5)
    return work


def carriage(time):
    """The plate that goes to the row the cursor is on. The wheel in its window says what the next press costs."""
    first = min(start for start, on in VISITS if on in SKILLS)
    shows = computed(lambda: (time() >= first) * motion.tween(time() - first, 0, 1, 0.2))
    down = computed(lambda: float(any(press <= time() < press + 0.14 for press in PRESSES)))

    def price():
        on = VISITS[visited(time())][1]
        return cost(pressed(presses(time())).skill(on)) if on in SKILLS else 1

    return box(image(carriage_work().lit(origin=(598, 60)), classes="whole", border_radius=2.5),
               wheels(computed(price), 1, left=6, top=7, width=9, height=13, scale=9 / 14),
               box(left=21, top=3, width=14, height=9, border_radius=1.6, background="#00000066",
                   box_shadow=Shadow(0, 0.6, 1.2, color="#000000c0", inset=True), opacity=down),
               left=598, top=14, width=39, height=27, overflow="hidden", border_radius=2.5,
               translate_y=computed(lambda: LINE * carriage_row(time())), opacity=shows)


PRINTED = rim()


def wheels(count, many=2, *, scale=1, **placed):
    """Wheels behind a window. The program is given the room of the whole rim, since what it reads is cut off where its
    own picture ends."""
    room = dict(width=14 * many, height=WINDOW) | placed
    return box(image(live(WHEELS, PRINTED, count=count, wheels=many), width=14 * many, height=PRINTED.height, scale=scale,
                     transform_origin="0 0", top=(room["height"] - WINDOW * scale) / 2, left=0),
               overflow="hidden", **room)


def tubes(time):
    """The tubes, each a program of its own, so that one which shows the same as before is not drawn again until the
    beam comes to it."""
    states = [(VISITS[visited(at)][1], presses(at)) for at in CHANGES]
    change = computed(lambda: sum(at <= time() for at in CHANGES) - 1)
    chosen = computed(lambda: list(SKILLS).index(states[change()][0]) if states[change()][0] in SKILLS else None)
    burn = burnt()

    def tube(place):
        x, y, width, height = place
        part = np.s_[y:y + height, x:x + width]
        drawn = {}
        pictures = [drawn.setdefault(screen(*state)[part].tobytes(), picture(screen(*state)[part], PALETTE)) for state in states]
        worn = picture(burn[part].astype(np.uint8), {1: "#ffffff"})
        still = height / HEIGHT + 0.5                        # after this the beam has left nothing to be seen
        passed = computed(lambda: min(still, (time() * PASSES / LOOP - y / HEIGHT) % 1))

        def shown():
            now, before = pictures[change()], pictures[change() - 1]
            row_at = 3.5 + LINE * chosen() if place is LIST and chosen() is not None else -99
            return shader(TUBE, now, stack(now).blurred(1.6), before, worn, afterglow=AFTERGLOW, passed=passed(),
                          since=9 if now is before else min(9 * AFTERGLOW, time() - CHANGES[change()]),
                          band=(row_at, row_at + LINE), corner=4 if place in GRADES else ROUND)

        return box(image(computed(shown), classes="whole"), image(glass(place), classes="whole"),
                   left=x, top=y, width=width, height=height)

    return [tube(place) for place in (*FACES, *GRADES)]


# The foot. It is a section through the work, in the order in which it was put together.


def section(pen: Graphics):
    """A cut through the plate at each kind of part, as an engineer draws it: every part hatched its own way, its height
    the one it is cut with, enlarged."""
    up, base = 3.2, 27.0                                     # units of the drawing to one of the work, and its lower face
    line, fine = "#b9b48f", "#7f8f6c"
    pen.stroke_linejoin("round")

    def cut(part, angle, spacing=2.1, ink=fine):
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(0.32)
        pen.path(brush.hatch(part, spacing, angle=angle))
        pen.stroke(line)
        pen.stroke_width(0.62)
        pen.path(part)

    def outline(*corners):
        """The shape through its corners, each so far along and so high above the lower face of the sheet."""
        return Path.polygon([(x, base - high * up) for x, high in corners])

    def block(left, right, low, high):
        return outline((left, low), (left, high), (right, high), (right, low))

    def dome(x, half, low, rise):
        foot, head = base - low * up, base - (low + rise) * up
        return Path.from_svg(f"M{x - half} {foot} Q{x - half} {head} {x} {head} Q{x + half} {head} {x + half} {foot} Z")

    sheet, strip, plate = THICK["sheet"], THICK["strip"], THICK["plate"]
    # The sheets, with what is cut out of them.
    for left, right in (0, 24.3), (25.7, 121), (157, 172), (194, 284), (302, 318):
        cut(block(left, right, 0, sheet), "45deg")
    # 1. A strip over the seam, and a rivet through all of it.
    for left, right in (9, 14.2), (17.8, 32.2), (35.8, 41):
        cut(block(left, right, sheet, sheet + strip), "-45deg")
    for x in (16, 34):
        cut(paths.union(block(x - 1.8, x + 1.8, 0, sheet + strip), dome(x, 4, sheet + strip, 1.9), dome(x, 3.4, 0, -1.6)),
            "0deg", 1.5)
    # 2. A plate, and a screw into the sheet.
    top = sheet + plate
    cut(outline((58, sheet), (58, top - 1), (61, top), (70.4, top), (74, sheet + 1.6), (74, sheet)), "-45deg", 2.6)
    cut(outline((77.6, sheet), (77.6, sheet + 1.6), (81.2, top), (100, top), (103, top - 1), (103, sheet)), "-45deg", 2.6)
    head = outline((71, top), (80.6, top), (77.4, sheet + 1.4), (74.2, sheet + 1.4))
    cut(paths.union(head, block(74.2, 77.4, -2.4, sheet + 2)), "0deg", 1.5)
    # 3. A tube let in from behind, its frame in front, its seal between.
    frame = sheet + THICK["frame"]
    for side in (-1, 1):
        x = 139 + 18 * side
        cut(outline((x + 5 * side, sheet), (x + 4 * side, frame), (x - side, frame), (x - 6 * side, sheet + 1.2),
                    (x - 6 * side, sheet)), "-45deg", 1.7)
        cut(Path.circle(x - 5.4 * side, base - sheet * up + 2.2, 2.1), "0deg", 0.8)
    pen.no_fill()
    pen.stroke(line)
    pen.stroke_width(0.62)
    for inner in (0, 1.5):
        pen.path(Path.from_svg(
            f"M{122 + inner} {base + 1.6 + inner} Q139 {base - 3.6 + inner} {156 - inner} {base + 1.6 + inner} "
            f"L{144.5 - inner} {base + 15} L{144.5 - inner} {base + 20} "
            f"M{122 + inner} {base + 1.6 + inner} L{133.5 + inner} {base + 15} L{133.5 + inner} {base + 20}"))
    pen.stroke("#3cf800")
    pen.stroke_width(0.5)
    pen.path(Path.from_svg(f"M139 {base + 19} L139 {base + 14} L127 {base + 1.8} M139 {base + 14} L151 {base + 1.8}"))
    # 4. The wheel of a counter on its shaft, behind its window.
    for left, right in (166, 172), (194, 200):
        cut(block(left, right, sheet, sheet + 1.2), "-45deg", 1.7)
    wheel = paths.subtract(Path.circle(183, base + 6.4, 13), Path.circle(183, base + 6.4, 10.4))
    cut(wheel, "20deg", 1.6)
    cut(Path.circle(183, base + 6.4, 2), "45deg", 1.0)
    pen.stroke_width(0.62)
    for step in range(10):
        turn = 2 * pi * step / 10
        pen.line(183 + 10.4 * sin(turn), base + 6.4 - 10.4 * cos(turn), 183 + 13 * sin(turn), base + 6.4 - 13 * cos(turn))
    # 5. A letter in brass, its sides sloped, and the pins it is held by.
    letter = top + THICK["letter"]
    cut(block(222, 262, sheet, top), "-45deg", 2.6)
    for x in (231, 253):
        cut(outline((x - 5.6, top), (x - 4, letter), (x + 4, letter), (x + 5.6, top)), "45deg", 1.3, "#c8a450")
        cut(block(x - 0.9, x + 0.9, -0.8, top), "0deg", 1.1, "#c8a450")
    # 6. A lamp under its cap, in a ring.
    for side in (-1, 1):
        cut(outline((293 + 9 * side, sheet), (293 + 15 * side, sheet), (293 + 14 * side, sheet + 2.6),
                    (293 + 9 * side, sheet + 2.2)), "-45deg", 1.5)
    pen.no_fill()
    pen.stroke("#e8432c")
    pen.stroke_width(0.8)
    pen.path(Path.from_svg(f"M284.5 {base - 2} Q285 {base - 17} 293 {base - 17} Q301 {base - 17} 301.5 {base - 2}"))
    pen.stroke(line)
    pen.stroke_width(0.62)
    pen.path(Path.from_svg(f"M290 {base + 15} L290 {base + 9} C283 {base + 3} 287 {base - 8} 293 {base - 8} "
                           f"C299 {base - 8} 303 {base + 3} 296 {base + 9} L296 {base + 15}"))
    pen.path(Path.from_svg(f"M291.6 {base + 15} L290.4 {base} L291.7 {base - 3} L293 {base} "
                           f"L294.3 {base - 3} L295.6 {base} L294.4 {base + 15}"))


def foot(who, lights):
    """What the piece is, the player's sums, and the section with what was counted as the work was put together."""
    count = sheet_count() + carriage_work().count
    entries = [*PRIMARIES, *DERIVED, *SKILLS, "Hit Points", "Skill Points"]
    parts = [(25, f"{count['strips']} strips", f"{count['rivets']} rivets, {count['lost']} lost"),
             (80, f"{count['plates']} plates", f"{count['screws']} screws"),
             (135, f"{count['tubes']} tubes", "from behind"),
             (188, f"{count['counters']} counters", f"{2 * count['counters'] + 1} wheels"),
             (242, f"{count['castings']} castings", "in brass"), (293, f"{count['lamps']} lamps", "always lit")]
    return box(
        text("FALLOUT 2 · THE CHARACTER SHEET", left=14, top=8, font_family=SLAB, font_size=10.5, letter_spacing=0.7,
             color="#c8a450"),
        text(computed(lambda: f"After Black Isle Studios, 1998. The tubes show {WIDTH} × {HEIGHT} pixels, just now in "
                              f"{lights()} of the screen's 256 colours; all else is built, in the order drawn here."),
             left=14, top=25, width=284),
        text(f"{len(entries)} entries of the sheet rest by rule on {sum(who.chosen.values())} points shared among "
             f"{len(PRIMARIES)} primaries. {who.earned} points were earned in {who.level - 1} levels, and {who.spent} "
             "spent before the cursor came.",
             left=14, top=49, width=284),
        canvas(section, left=312, top=5, width=318, height=50),
        [box(text(f"{number} · {first}", classes="flow", color="#c8c39c"), text(second, classes="flow"), classes="part",
             left=312 + middle - 32)
         for number, (middle, first, second) in enumerate(parts, 1)],
        classes="foot")


STYLESHEET = [
    rule("*", position="absolute"),
    rule(".flow", position="static"),
    rule(".whole", inset=0),
    rule(".card", left=CARD[0] - 4, top=CARD[1] - 4, width=CARD[2] + 8, height=CARD[3] + 8, color=INK,
         font_family=TYPED, font_weight=600, font_size=7.6),
    rule(".entry", display="flex", flex_direction="row", left=12, top=10, width=265, align_items="baseline", gap=8,
         white_space="nowrap"),
    rule(".title", font_family=SLAB, font_weight=900, font_size=19, letter_spacing=-0.2, line_height=1.2),
    rule(".blurb", left=12, top=43, width=172, line_height="10.5px"),
    rule(".workings", left=12, top=100, width=168, font_size=6.6, white_space="nowrap", display="flex",
         flex_direction="column"),
    rule(".working", height=9.2, align_items="baseline", gap=3),
    rule(".leader", flex_grow=1, height=1, border_bottom=(1, "dotted", INK)),
    rule(".blank", border_bottom=(0, "none", INK)),
    rule(".remark", white_space="normal", font_size=6.4, line_height="8px", margin_top=3),
    rule(".foot", left=0, top=HEIGHT, width=WIDTH, height=FOOT, background="#0b0d08", color="#8aa67c",
         font_family=TYPED, font_size=6.4, line_height="9px"),
    rule(".part", top=57, width=64, font_size=5.6, line_height="7.4px", text_align="center", display="flex",
         flex_direction="column"),
]


@cache
def built():
    return sheet_work()


def sheet_count():
    return built().count


@sketch(size=(WIDTH, HEIGHT + FOOT), pixel_ratio=4, capture_at=6.6, duration=LOOP, tags=("Interfaces/Game",))
def fallout2_charsheet():
    clock = use_time()
    time = computed(lambda: clock() % LOOP)
    who = Character(**WHO)
    work = built()
    ringing = computed(lambda: motion.envelope(time() - CANCEL, 0.25, attack=0.04, release=0.5))
    shape, _, kind, _, color = work.drawings()
    lights = computed(lambda: len(np.unique(screen(VISITS[visited(time())][1], presses(time())))))
    return box(
        image(work.lit(picture(screen(None, 0), PALETTE)), width=WIDTH, height=HEIGHT),
        [wheels(value, left=place[0] + 1, top=place[1] + 1)
         for place, value in zip(COUNTERS, [*who.primaries.values(), computed(lambda: points_left(time()))])],
        tubes(time),
        carriage(time),
        [card(index, on, time) for index, (_, on) in enumerate(VISITS)],
        [image(live(LAMP, lit=ringing if name == "CANCEL" else 0, glass="#d8200e"), left=x - 6.3, top=461 - 6.3,
               width=12.6, height=12.6) for name, x in BUTTONS.items()],
        image(shader(LAMPLIGHT, shape, kind, color, lamp=(BUTTONS["CANCEL"], 461)),
              width=WIDTH, height=HEIGHT, mix_blend_mode="plus-lighter", opacity=ringing,
              display=computed(lambda: "block" if ringing() > 0 else "none")),
        foot(who, lights),
        stylesheet=STYLESHEET, background="#050604")
