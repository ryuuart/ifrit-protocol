"""The character sheet of Fallout 2, worked out by the game's rules and built as the machine it is drawn to be.

The sheet is arithmetic. A player shares forty points among seven primaries, takes traits and tags three skills; the
game's rules turn that into every other figure, and each level gives points to spend on skills at a price that rises
with the skill. A card says how a figure is come by. The screen is 640 by 480 pixels, each a colour out of a table.

It is drawn as a machine someone built to last in the future the nineteen-fifties imagined: coated steel sheets with a
strip riveted over each seam and plates screwed on, letters cast in brass, counters whose wheels turn each other by a
pin, tubes let in from behind and a lamp under a cap for a button. So it is put together here in that order. The steel
is one height map, cut and stacked a piece at a time; water is run down it from the top and rusts what it finds bare,
and only then is it lit. The tubes show the screen's own table of pixels, a line at a time, on glass that is a piece of
a ball. The cards are stock torn off a block, folded in four and laid too near the lamps.

`character.json` holds only what a player chose, `cards.json` the words and the pose of each card, and `art.json` the
dots of the tubes' letters.

EDIT THESE FIRST
  character.json — the primaries as they were chosen, the traits, the tags, the experience and where points went.
  VISITS, PRESSES, CANCEL — when the cursor comes to an entry, the + is pressed and CANCEL takes it all back.
  EFFECTS, DERIVED, SKILLS — the rules: what each trait adds, and what each figure is worked out from.
  COAT, STEEL, BRASS, RUST — what the machine is of.
  sheet_work() — what is cut and fastened, in order. The water, the rust and the shadows follow from it.
"""

import json
from functools import cache
from math import cos, pi, sin
from pathlib import Path as File
from typing import NamedTuple

import numpy as np

import sigil
from sigil import Graphics, Path, brush, io, motion, paths, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, box, canvas, image, row, rule, text
from sigil.signals import access, computed

DATA = File(__file__).with_suffix("")
WHO, CARDS, ART = (json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
                   for name in ("character", "cards", "art"))

WIDTH, HEIGHT, FOOT = 640, 480, 40      # the screen, and the strip under it that says what it is
LOOP = 10
VISITS = [(0.0, "ST"), (1.6, "Small Guns"), (3.0, "Doctor"), (4.2, "Melee Weapons")]
PRESSES, CANCEL = (4.8, 5.3, 5.8), 9.1
TURN, DEAL, AFTERGLOW = 0.16, 0.34, 0.22  # seconds a numeral takes to turn, a card to be laid, the phosphor to fade
EASED = "sine-in-out"

# The colours the screen's own table gives what is lit: a row, one that is tagged, one that is chosen, both, and one
# that says nothing of this character.
LIT, TAGGED, CHOSEN, BOTH, UNLIT = 1, 2, 3, 4, 5
PALETTE = {LIT: "#3cf800", TAGGED: "#a4a4a4", CHOSEN: "#fcfc5c", BOTH: "#fcfcfc", UNLIT: "#1f6a13"}
COAT, STEEL, BRASS = "#4b3d2a", "#8d8273", "#b08a3c"
RUST, STAIN = "#33190e", "#8c4c22"
INK = "#1c1206"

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
        """The rule in the words of the card, which are read off the same numbers."""
        many = set(self.times.values())
        names = " + ".join(self.times)
        if len(many) == 1 and len(self.times) > 1:
            names = names if many == {1} else f"{min(many)} x ({names})"
        else:
            names = " + ".join(name if n == 1 else f"{n} x {name}" for name, n in self.times.items())
        return f"({names}{f' / {self.over}' if self.over > 1 else ''})" if names else ""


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
# What a trait or a perk is added to, by the name of the figure. "each" is every primary, "skills" every skill and
# "points" the points of a level.
EFFECTS = {"Gifted": {"each": 1, "skills": -10, "points": -5}, "Heavy Handed": {"Melee Damage": 4},
           "Toughness": {"Damage Res.": 10}}
SAID = {"each": "each primary", "skills": "every skill", "points": "points a level"}


def cost(value):
    """The points that the next step of a skill takes: one up to 100%, two from 101%, and one more every 25%."""
    return 1 if value <= 100 else min(6, 2 + (value - 101) // 25)


class Character:
    """All that the sheet says, worked out from what a player chose."""

    def __init__(self, chosen, traits=(), perks=(), tagged=(), experience=0, points=None, **_):
        self.had = [*traits, *perks]
        self.tagged = tagged
        self.primaries = {name: min(10, value + self.gains("each")) for name, value in chosen.items()}
        self.level = next(level for level in range(1, 100) if experience < self.experience(level + 1))
        gained = self.level - 1
        self.hit_points = HIT_POINTS.of(self.primaries) + gained * HIT_POINTS_A_LEVEL.of(self.primaries)
        self.derived = {name: rule.of(self.primaries) + self.gains(name) for name, rule in DERIVED.items()}
        self.earned = gained * (POINTS_A_LEVEL.of(self.primaries) + self.gains("points"))
        self.put, self.spent = dict.fromkeys(SKILLS, 0), 0
        for name, count in (points or {}).items():
            for _ in range(count):
                self.press(name)

    @staticmethod
    def experience(level):
        """What reaches a level: a thousand for the second, two thousand more for the third, and so on."""
        return 500 * level * (level - 1)

    def gains(self, name):
        return sum(EFFECTS[had].get(name, 0) for had in self.had)

    def step(self, name):
        return 2 if name in self.tagged else 1

    def skill(self, name):
        return min(MOST, SKILLS[name].of(self.primaries) + self.gains("skills") + TAG * (name in self.tagged)
                   + self.step(name) * self.put[name])

    @property
    def left(self):
        return self.earned - self.spent

    def press(self, name):
        """One press of the + key: a step of the skill for what it costs, and nothing where too few points are left."""
        price = cost(self.skill(name))
        if price <= self.left and self.skill(name) < MOST:
            self.put[name] += 1
            self.spent += price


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
SPECIAL, PITCH = (5, 33, 152, 234), 33  # the plate of the seven primaries, and from one to the next
STATUS, DERIVES, LEVEL = (178, 34, 142, 122), (178, 166, 142, 144), (20, 274, 137, 38)
FOLDER, LIST = (20, 358, 296, 114), (366, 22, 252, 204)
POINTS, CARD = (338, 228, 290, 30), (345, 266, 279, 172)
BUTTONS = {"PRINT": 350, "DONE": 463, "CANCEL": 559}
ROWS = [38 + PITCH * index for index in range(len(PRIMARIES))]            # the tops of the seven counters
GRADES = [(96, top + 3, 56, 19) for top in ROWS]
TUBES = [STATUS, DERIVES, LEVEL, FOLDER, LIST, *GRADES]
COUNTERS = [*((57, top - 1, 30, 26) for top in ROWS), (522, 230, 30, 26)]
STRIPS = ((326, 0, 8, 480), (163, 30, 7, 244), (5, 316, 321, 7))
ARROWS = ((318, 360, 10, 12), (318, 458, 10, 12))
SLOT = (626, 26, 4, 198)                # what the carriage of the skills runs in
LINE = 11                               # from one row of the skills to the next


# The metal. It is cut as solid work, in numbers: how high each point stands over the sheet, in units, what it is of
# and where its coat is broken. The water is then run down it, and only then is it lit.

CELLS = 4                               # points of the work across a unit
LOW, TALL = -8.0, 24.0                  # the deepest that is kept, and how much there is from there to the highest


def scatter(shape, cell, seed):
    """Chance that changes slowly over a sheet, 0 to 1, a new number every `cell` points."""
    rows, columns = (int(side / cell) + 2 for side in shape)
    given = np.random.default_rng(seed).random((rows, columns), np.float32)
    down, across = np.arange(shape[0]) / cell, np.arange(shape[1]) / cell
    row_at, column_at = down.astype(int), across.astype(int)
    part_down, part_across = (down - row_at)[:, None].astype(np.float32), (across - column_at).astype(np.float32)
    upper = given[row_at][:, column_at] * (1 - part_across) + given[row_at][:, column_at + 1] * part_across
    lower = given[row_at + 1][:, column_at] * (1 - part_across) + given[row_at + 1][:, column_at + 1] * part_across
    return upper * (1 - part_down) + lower * part_down


class Work:
    """A sheet of steel and all that is cut into it and fastened on it, in the order in which that is done.

    `sigil.filters.bevel` and `sigil.surface.relief` raise one drawing by one height, in the 256 steps a drawing has.
    Here one piece stands on another and shades it, and water has to find its way down over all of them, so the heights
    are kept as numbers until the whole is lit.
    """

    def __init__(self, width, height, seed=0):
        self.width, self.height, self.seed = width, height, seed
        shape = height * CELLS, width * CELLS
        self.stands, self.tone, self.broken, self.brass, self.sunk = np.zeros((5, *shape), np.float32)
        self.handled, self.upright = np.zeros((2, *shape), np.float32)
        self.count = dict(plates=1, screws=0, rivets=0, letters=0)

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

    def plate(self, place, thick, *, radius=1.6, bevel=0.9, tone=0.0):
        """A plate laid on what is there, its edge bevelled. The coat is thin on the edge, and breaks there first."""
        part, inside = self.inside(place, radius)
        self.stands[part] += thick * (inside / bevel).clip(0, 1)
        self.tone[part][inside > 0] = tone
        self.broken[part] = np.where(inside > bevel + 0.6, 0.5 * self.broken[part],
                                     np.maximum(self.broken[part], 0.5 * np.exp(-((inside - 0.3) / 0.7) ** 2)))
        self.count["plates"] += 1

    def hole(self, place, floor, *, radius=1.4):
        """A hole cut through, its edge left bare by the saw."""
        part, inside = self.inside(place, radius)
        stands = self.stands[part]
        self.stands[part] = np.where(inside > 0, floor, stands)
        self.broken[part] = np.maximum(self.broken[part], 0.4 * np.exp(-((inside + 0.4) / 0.5) ** 2))
        self.sunk[part] = np.maximum(self.sunk[part], (inside * 3).clip(0, 1))

    def tube(self, place, rim, rise):
        """A tube from behind: a hole, a frame cast round it in one piece, a seal of black rubber, then the glass."""
        self.hole(place, 0.0, radius=3)
        part, inside = self.inside(place, 3, rim + 2)
        out = -inside / rim
        frame = rise * np.minimum((1 - out) * 3.2, 0.35 + out * 1.6).clip(0, 1)
        self.stands[part] = np.where((out > 0) & (out < 1), self.stands[part] + frame, self.stands[part])
        self.tone[part][(out > 0) & (out < 1)] = 0.5
        seal = np.sqrt((1 - ((inside - 0.9) / 0.9) ** 2).clip(0))
        self.stands[part] = np.where(inside > 0, 1.4 * seal - 2.5 * (inside > 1.8), self.stands[part])
        ridge = 0.30 * np.exp(-((out - 0.55) / 0.12) ** 2)
        self.broken[part] = np.where((out > 0) & (out < 1), ridge, self.broken[part])

    def dome(self, x, y, radius, rise):
        part, across, down = self.near(x, y, 0, 0, radius + 2)
        away = np.hypot(across, down)
        return part, across, down, away, rise * np.sqrt((1 - (away / radius) ** 2).clip(0))

    def rivet(self, x, y, radius=1.9):
        """A head closed by a hammer. Nothing turns it, so its coat breaks only where it meets the plate."""
        part, _, _, away, dome = self.dome(x, y, radius, 1.5)
        self.stands[part] += dome
        self.broken[part] = np.maximum(self.broken[part], self.share(x, y) * np.exp(-((away - radius) / 0.45) ** 2))
        self.count["rivets"] += 1

    def screw(self, x, y, radius=2.8):
        """A head in its sink, its slot left as the driver left it, which also took the coat off."""
        part, across, down, away, dome = self.dome(x, y, radius, 1.1)
        turn = motion.random((int(x), int(y), self.seed), 0, pi)
        slot = np.abs(across * sin(turn) - down * cos(turn)) < 0.42
        self.stands[part] = np.where(away < radius, self.stands[part] - 0.3 + np.where(slot, 0.1, dome),
                                     self.stands[part] - 0.7 * (away < radius + 0.7))
        bare = np.where(away < radius, 0.35 + 0.5 * np.exp(-((away - 1) / 1.3) ** 2), 0)
        self.broken[part] = np.maximum(self.broken[part], np.maximum(bare, np.exp(-((away - radius - 0.4) / 0.6) ** 2)))
        self.count["screws"] += 1

    def nut(self, x, y):
        """The knurled ring that holds the cap of a lamp, and the well the cap sits in."""
        part, across, down, away, _ = self.dome(x, y, 9.4, 1)
        knurl = 0.75 + 0.25 * np.cos(28 * np.arctan2(down, across))
        ring = 2.2 * np.minimum((9.4 - away) / 1.4, (away - 6.3) / 0.7).clip(0, 1) * np.where(away > 8, knurl, 1)
        self.stands[part] = np.where(away < 6.3, -1.5, self.stands[part] + ring)
        self.broken[part][away < 9.4] = 0.25
        self.sunk[part] = np.maximum(self.sunk[part], ((6.3 - away) * 3).clip(0, 1))

    def share(self, x, y):
        """How far one fastener has gone and not its neighbour."""
        return motion.random((int(x), int(y), 7), 0, 1) ** 3

    def cast(self, place, drawing, *, rise=2.0, bevel=1.0):
        """What is drawn, cast in brass and pinned on. Its sides slope, or its pattern would not leave the sand."""
        x, y, width, height = place
        pen = Graphics(width, height)
        pen.no_stroke()
        pen.fill("#ffffff")
        drawing(pen)
        shape = io.to_array(sigil.render_cpu(pen.finish(), width, height, CELLS))[..., 3].astype(np.float32) / 255
        part = np.s_[y * CELLS:(y + height) * CELLS, x * CELLS:(x + width) * CELLS]
        layers, left = [], shape
        for _ in range(round(bevel * CELLS)):
            layers.append(left)
            left = np.minimum.reduce([left, *(np.roll(left, way, axis) for axis in (0, 1) for way in (-1, 1))])
        self.stands[part] += rise * np.mean(layers, 0)
        self.brass[part] = np.maximum(self.brass[part], shape)
        self.broken[part] *= 1 - shape

    def letters(self, words, size, place, **cast):
        def drawing(pen):
            pen.text_style(STAMP, size, letter_spacing=0.3, horizontal_scale=0.88)
            pen.text_align("center", "middle")
            pen.text(words, pen.width / 2, pen.height / 2)

        self.cast(place, drawing, **cast)
        self.count["letters"] += len(words.replace(" ", "").replace("-", ""))

    def touched(self, x, y, reach, amount=1.0):
        """Where fingers come. They keep it bright, wear the coat off what stands out and leave no water on it."""
        part, across, down = self.near(x, y, 0, 0, 3 * reach)
        self.handled[part] = np.maximum(self.handled[part], amount * np.exp(-(across ** 2 + down ** 2) / reach ** 2))

    def weathered(self):
        """What water has done: rust where it met bare steel, the stain it carried off and dropped, and dust on ledges.

        It is let run down the work a row at a time. A ledge stops it, and there it stays; at a lower edge it gathers
        into drops, which leave from the same few places every time. Over bare steel it takes up iron and lays it
        down on the way.
        """
        stands, broken = self.stands[::2, ::2], self.broken[::2, ::2] * (1 - self.handled[::2, ::2])
        glass = self.sunk[::2, ::2] > 0.5
        rows, columns = stands.shape
        drops = scatter((1, columns), 2, self.seed + 1)[0] ** 6 * scatter((1, columns), 17, self.seed + 5)[0] ** 3
        drops *= 1 / drops.mean()
        lies, stain = np.zeros((2, rows, columns), np.float32)
        water, iron = np.full(columns, 0.3, np.float32), np.zeros(columns, np.float32)
        gather = np.hanning(17)[1:-1] / np.hanning(17).sum()
        steps = np.diff(stands, axis=0)
        fade = 0.93 + 0.055 * scatter((1, columns), 7, self.seed + 4)[0]        # one streak runs further than the next
        for y in range(1, rows):
            stopped, falls = (2 * steps[y - 1]).clip(0, 1), (-2 * steps[y - 1]).clip(0, 1)
            lies[y - 1] += water * stopped + 0.6 * falls
            water *= 1 - 0.9 * stopped
            iron *= 1 - 0.8 * stopped
            if falls.any():
                water += falls * (np.convolve(water + 0.15, gather, "same") * drops - water)
                iron += falls * (np.convolve(iron, gather, "same") * drops - iron)
            iron += broken[y] ** 3 * (0.12 + water) * 0.42
            water[glass[y]] = iron[glass[y]] = 0
            stain[y] = iron
            iron *= fade
            water += 0.002 - 0.004 * water
        for y in range(rows - 2, -1, -1):             # it creeps a little way up from where it is held
            np.maximum(lies[y], 0.72 * lies[y + 1], out=lies[y])
        damp = scatter((rows, columns), 44, self.seed + 2) ** 1.6 * 1.3
        rust = broken * (0.05 + 1.0 * damp + 1.1 * lies.clip(0, 1.2) * damp) + 0.35 * lies.clip(0, 1) * damp
        return np.dstack([rust.clip(0, 1), stain.clip(0, 1), lies.clip(0, 1)])

    def shown(self, *channels):
        """Three numbers of each point as a drawing that a program can read."""
        whole = channels[0] if len(channels) == 1 else np.dstack(channels)
        sheet = Graphics(self.width, self.height)
        sheet.image(io.image((255 * whole.clip(0, 1) + 0.5).astype(np.uint8)), 0, 0, self.width, self.height)
        return sheet

    def drawings(self):
        """The work as `METAL` reads it: how it leans and stands, what the water did, what it is of, how it is used."""
        down, across = np.gradient(self.stands, 1 / CELLS)
        size = 1 / np.sqrt(across ** 2 + down ** 2 + 1)
        return (self.shown(0.5 - 0.5 * across * size, 0.5 - 0.5 * down * size, (self.stands - LOW) / TALL),
                self.shown(self.weathered()), self.shown(self.tone, self.brass, self.sunk),
                self.shown(self.broken, self.handled, self.upright))

    def lit(self, tubes=None, origin=(0, 0)):
        shape, water, kind, use = self.drawings()
        glow = tubes or Graphics(self.width, self.height)
        return shader(METAL, shape, stack(shape).blurred(2.2), water, kind, use, stack(glow).blurred(7),
                      stack(water).blurred(1.3), coat=COAT, steel=STEEL, brass=BRASS, rusty=RUST, stained=STAIN,
                      origin=origin)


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
"""

METAL = NOISE + f"""
fn stands(uv: vec2<f32>) -> f32 {{ return sample(input0, uv).b * {TALL:.1f} + {LOW:.1f}; }}
""" + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit + params.origin;
    let shape = sample(input0, uv);
    let here = stands(uv);
    let around = sample(input1, uv).b * 24.0 - 8.0;
    // The runs waver as they go, and rust creeps on under the coat from where it started.
    let waver = vec2<f32>(1.1 * (noise(vec2<f32>(at.y / 9.0, at.x / 40.0)) - 0.5), 0.0) * unit;
    let water = vec3<f32>(sample(input2, uv).r, sample(input2, uv + waver).g, sample(input2, uv).b);
    let creep = sample(input6, uv).r;
    let kind = sample(input3, uv).rgb;
    let use_ = sample(input4, uv).rgb;
    var lean = (shape.rg - 0.5) * 2.0;

    // The coat was sprayed on and has the skin of an orange; steel and brass have the lines they were rubbed along.
    let along = mix(vec2<f32>(0.35, 6.5), vec2<f32>(6.5, 0.35), use_.z);
    let grain = noise(at * along) - 0.5;
    let skin = vec2<f32>(noise(at * 1.7) - 0.5, noise(at * 1.7 + 31.0) - 0.5) * 0.05;

    // Rust eats in from where the coat is broken, by flakes; hands take the coat off what stands out.
    let flake = cloud(at / 2.6 + 7.0);
    let gone = max(0.85 * water.r, 1.9 * creep) - 0.70 * flake;
    let eaten = smoothstep(0.03, 0.12, gone) * (1.0 - kind.g);
    let blister = smoothstep(-0.10, 0.04, gone) * (1.0 - kind.g);
    let proud = smoothstep(0.15, 0.9, here - around);
    let rubbed = smoothstep(0.35, 0.75, use_.y * (0.45 + 0.8 * proud) + 0.35 * grain) * (1.0 - kind.g);
    let bare = clamp(max(rubbed, smoothstep(0.42, 0.62, use_.x * (0.75 + 0.7 * flake))) - eaten, 0.0, 1.0);

    let normal = normalize(vec3<f32>(lean + skin * (1.0 - kind.g) + vec2<f32>(0.0, grain * 0.10 * max(bare, kind.g)),
                                     sqrt(max(0.02, 1.0 - dot(lean, lean)))));
    let lamp = normalize(vec3<f32>(-0.52, -0.66, 0.74));
    // Whether something nearer the lamp stands in the way of its light.
    var hidden = 0.0;
    for (var step_ = 1; step_ <= 22; step_++) {
        let up = 0.32 * f32(step_);
        let there = stands(uv + lamp.xy / lamp.z * up * unit);
        hidden = max(hidden, smoothstep(0.0, 0.35 + 0.14 * up, there - here - up));
    }
    let direct = max(dot(normal, lamp), 0.0) * (1.0 - hidden);
    let away = distance(at, vec2<f32>(190.0, 110.0)) / 640.0;
    let falls = 1.22 / (1.0 + 1.5 * away * away);
    let open = clamp(1.0 - 0.24 * max(around - here, 0.0), 0.16, 1.0);

    let iron = params.steel.rgb * (0.62 + 0.55 * noise(at * vec2<f32>(0.3, 5.0)));
    var color = params.coat.rgb * (0.86 + 0.42 * kind.r + 0.10 * (cloud(at / 30.0) - 0.5));
    // What the water laid down is thin, and takes the colour of what it lies on.
    let laid = clamp((1.0 - exp(-2.6 * water.g)) * (0.35 + 0.9 * noise(vec2<f32>(at.x * 1.7, at.y * 0.07))), 0.0, 1.0);
    color = mix(color, color * vec3<f32>(1.16, 0.76, 0.42) + 0.10 * params.stained.rgb, laid);
    color = mix(color, color * vec3<f32>(1.0, 0.72, 0.50), 0.75 * blister);
    color = mix(color, iron, bare);
    // Old rust is black and thick in its middle, and new rust orange and loose at its edge.
    let thick = smoothstep(0.05, 0.40, gone + 0.35 * (cloud(at / 1.3 + 3.0) - 0.5));
    let crust = mix(params.stained.rgb, params.rusty.rgb, thick);
    color = mix(color, crust * (0.65 + 0.7 * noise(at * 3.1)), eaten);
    // Dust comes to rest on what faces up.
    let dust = smoothstep(0.35, 1.0, water.b) * (1.0 - use_.y) * (0.4 + 0.6 * noise(at * 1.3));
    color = mix(color, vec3<f32>(0.42, 0.37, 0.29), 0.22 * dust * (1.0 - eaten));

    let halfway = normalize(lamp + vec3<f32>(0.0, 0.0, 1.0));
    let shine = max(dot(normal, halfway), 0.0);
    let wax = (0.10 * pow(shine, 22.0) + 0.10 * pow(shine, 90.0)) * (1.0 - eaten) * (1.0 - bare) * (1.0 - 0.7 * laid);
    let cut = 0.55 * pow(shine, 34.0) * bare;
    var light = color * (0.30 * open + 1.18 * direct) + vec3<f32>(1.0, 0.92, 0.78) * (wax + cut) * (1.0 - hidden);

    // Brass gives back the room, brown where it has dulled and yellow where it is rubbed.
    let back = reflect(vec3<f32>(0.0, 0.0, -1.0), normal);
    let tarnish = 0.75 * smoothstep(0.35, 0.7, cloud(at / 9.0 + 17.0)) + 0.5 * (1.0 - open);
    let dull = clamp(tarnish - 0.9 * use_.y, 0.0, 1.0);
    let metal = mix(params.brass.rgb, params.brass.rgb * vec3<f32>(0.50, 0.44, 0.40), dull);
    let gives = room(back.xy) * (1.0 - 0.75 * dull) * 1.7 + 0.16 * open + 1.02 * direct
        + (1.0 - 0.8 * dull) * 0.9 * pow(shine, 26.0) * (1.0 - hidden);
    light = mix(light, metal * gives, kind.g);
    let rubber = vec3<f32>(0.022, 0.021, 0.019) + 0.05 * direct + 0.10 * pow(shine, 14.0) * (1.0 - hidden);
    light = mix(light, rubber, kind.b);

    light *= falls;
    let shows = mix(color, metal * 1.3, kind.g);
    light += shows * vec3<f32>(0.10, 0.52, 0.05) * sample(input5, uv).g * (0.5 + 0.9 * length(lean)) * (1.0 - kind.b);
    return vec4<f32>(clamp(light, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def sheet_work() -> Work:
    """The whole plate, from the two sheets it is of to the letters, in the order it was put together."""
    work = Work(WIDTH, HEIGHT)
    work.plate((1.5, 1.5, 324, HEIGHT - 3), 1.0, tone=0.0)
    work.plate((328, 1.5, WIDTH - 329.5, HEIGHT - 3), 1.0, tone=0.12)
    # Strips over the seams, and rivets through all three.
    for x, y, width, height in STRIPS:
        work.plate((x, y, width, height), 1.6, radius=1, tone=0.3)
    # Plates on the sheets, and the tabs of the folder each over the one behind it.
    for place, thick in ((SPECIAL, 2.2), (POINTS, 2.2), *((plaque, 1.8) for plaque in PLAQUES.values())):
        work.plate(place, thick, tone=0.55, bevel=1.1)
    for index, (tab, (x, y, width, height)) in enumerate(TABS.items()):
        work.plate((x, y, width, height + 6), 1.0 + 0.9 * index, radius=3, tone=0.35 + 0.2 * index, bevel=1.1)
    # What is cut through them: louvres pressed out over the slot under each, windows, and tubes from behind.
    for y in range(40, 214, 9):
        part, across, down = work.near(341, y, 16, 7, 0)
        hood = np.minimum(across, 16 - across).clip(0, 1.4) / 1.4 * (down / 5).clip(0, 1)
        work.stands[part] = np.where(down < 5, work.stands[part] + 2.6 * hood, work.stands[part] - 3 * (hood > 0.3))
        work.broken[part] = np.maximum(work.broken[part], 0.75 * hood * np.exp(-((down - 5) / 0.5) ** 2))
    for place in COUNTERS:
        work.plate([place[0] - 1.6, place[1] - 1.6, place[2] + 3.2, place[3] + 3.2], 1.0, tone=0.8, bevel=0.8)
        work.hole(place, -3.0)
    for place in TUBES:
        small = place in GRADES
        work.tube(place, 2.0 if small else 3.6, 1.3 if small else 2.6)
    work.hole(SLOT, -4.0, radius=2)
    for x in BUTTONS.values():
        work.nut(x, 461)
    for place in ARROWS:
        work.plate(place, 2.4, tone=0.9, bevel=1.0)
    # What holds them.
    for x, y, width, height in STRIPS:
        for at in range(12, max(width, height) - 6, 24):
            work.rivet(*((x + at, y + height / 2) if width > height else (x + width / 2, y + at)))
    for x, y, width, height in PLAQUES.values():
        for at in (x + 5, x + width - 5):
            work.rivet(at, y + height / 2, 1.5)
    for x, y, width, height in TUBES[:5]:                    # the frame of a tube is drawn up from the front
        for at in (0.14, 0.86):
            for edge in (y - 1.8, y + height + 1.8):
                work.screw(x + at * width, edge, 1.5)
    for x, y, width, height in (SPECIAL, POINTS):
        for across in (x + 5, x + width - 5):
            for down in (y + 5, y + height - 5):
                work.screw(across, down)
    # The letters.
    for key, words in ("name", WHO["name"]), ("age", f"AGE {WHO['age']}"), ("sex", WHO["sex"]):
        work.letters(words, 23, PLAQUES[key])
    for tab, (x, y, width, _) in TABS.items():
        work.letters(tab, 21 if tab == "PERKS" else 19, (x, y + 1, width, 26), rise=2.0 if tab == "PERKS" else 1.5)
    for place, corners in zip(ARROWS, ([(2, 8), (5, 3.5), (8, 8)], [(2, 4), (8, 4), (5, 8.5)])):
        work.cast(place, lambda pen: pen.path(Path.polygon(corners)), rise=0.9, bevel=0.5)
    for name, top in zip(PRIMARIES, ROWS):
        work.letters(name + "-", 28, (13, top - 3, 42, 30))
    work.letters("SKILLS", 19, (372, 0, 72, 19))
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
    return name == "skills" or "Res." in name or "Chance" in name


def effects(had):
    """What a trait or a perk adds, a line for each two things it adds to."""
    parts = [f"{amount:+}{'%' if counted(name) else ''} {SAID.get(name, name)}"
             for name, amount in EFFECTS[had].items()]
    return [", ".join(parts[at:at + 2]) for at in range(0, len(parts), 2)]


@cache
def screen(on, count):
    """The table of all that is lit: the cursor on one entry, after so many presses."""
    who, table = pressed(count), np.zeros((HEIGHT, WIDTH), np.uint8)

    def listed(place, inset, pitch, value_at, rows):
        for index, (name, value, color) in enumerate(rows):
            write(table, place[0] + inset[0], place[1] + inset[1] + pitch * index, name, color)
            write(table, place[0] + value_at, place[1] + inset[1] + pitch * index, value, color)

    listed(LIST, (14, 5), LINE, 207, [
        (name, f"{who.skill(name)}%", {(0, 0): LIT, (1, 0): TAGGED, (0, 1): CHOSEN, (1, 1): BOTH}[
            name in who.tagged, name == on]) for name in SKILLS])
    listed(STATUS, (10, 11), 13, 84, [("Hit Points", f"{who.hit_points}/{who.hit_points}", LIT),
                                      *((name, "", UNLIT) for name in CONDITIONS)])
    listed(DERIVES, (10, 9), 13, 100, [
        (name, f"{value}{'%' if counted(name) else ''}", LIT) for name, value in who.derived.items()])
    listed(LEVEL, (9, 4), LINE, 0, [(f"Level: {who.level}", "", LIT), (f"Exp: {WHO['experience']:,}", "", LIT),
                                    (f"Next Level: {who.experience(who.level + 1):,}", "", LIT)])
    for place, (name, value) in zip(GRADES, who.primaries.items()):
        write(table, place[0] + 4, place[1] + 6, WORDS[value - 1], CHOSEN if name == on else LIT)
    y = FOLDER[1] + 7
    for kind in ("perks", "traits"):
        heading(table, y, kind.upper())
        for had in WHO[kind]:
            y += 12
            write(table, FOLDER[0] + 10, y, had, LIT)
            for line in effects(had):
                write(table, FOLDER[0] + 112, y, line, LIT)
                y += 10
            y -= 10
        y += 15
    return table


def heading(table, y, words):
    """A word in the middle of a line across the folder."""
    left, right = FOLDER[0] + 10, FOLDER[0] + FOLDER[2] - 10
    start = (left + right - wide(words)) // 2
    table[y + 3, left:right] = LIT
    table[y + 3, start - 4:start + wide(words) + 4] = 0
    write(table, start, y, words, LIT)


def burnt():
    """Where the phosphor has worn: under the words that never change, two pixels off since the beam has drifted, and
    under the headings of the folder's other two pages."""
    table = np.minimum(screen(None, 0), 1)
    for index in range(len(SKILLS)):
        table[LIST[1] + 5 + LINE * index:LIST[1] + 13 + LINE * index, LIST[0] + 200:] = 0
    for tab in ("KARMA", "KILLS"):
        heading(table, FOLDER[1] + 7, tab)
    return np.roll(table, (2, 2), (0, 1)).astype(np.float32)


def picture(table, colors=None):
    """A table as a drawing whose every pixel is a square, in its palette or as it is."""
    sheet = Graphics(WIDTH, HEIGHT)
    if colors:
        ink = [(0, 0, 0), *(tuple(bytes.fromhex(colors[at][1:])) for at in sorted(colors))]
        table = np.array(ink, np.uint8)[table]
    sheet.image(io.image(table), 0, 0, WIDTH, HEIGHT, image_rendering="pixelated")
    return sheet


def faces():
    """The glass of every tube: where on the screen each point of it looks, and what lies on it and in it.

    A tube's face is a piece of a ball. So the lines on it bow, it gives back the window and the lamp from where it
    turns toward them, and it is deepest in the shade of its frame at the upper left.
    """
    shape = HEIGHT * CELLS, WIDTH * CELLS
    looks, over = np.zeros((*shape, 3), np.float32), np.zeros((*shape, 4), np.float32)
    looks[..., :2] = 0.5
    motes = scatter(shape, 26, 21) * 0.5 + scatter(shape, 7, 22) * 0.3 + scatter(shape, 3, 23) * 0.2
    work = Work(WIDTH, HEIGHT)
    for place in TUBES:
        x, y, width, height = place
        part, inside = work.inside(place, 3, 0)
        _, across, down = work.near(x, y, width, height, 0)
        u, v = across / width * 2 - 1, down / height * 2 - 1
        bow = 1 + 0.012 * (u * u + v * v - 0.6)
        behind = np.minimum(1, (inside - 1.6) * 3).clip(0, 1)
        lit = behind * (1 - 0.30 * (u * u + v * v) ** 1.5 / 2.8) * np.minimum(1, 0.45 + (inside - 1.6) / 3)
        looks[part] = np.dstack([0.5 + u * width / 2 * (bow - 1) / 8, 0.5 + v * height / 2 * (bow - 1) / 8, lit])
        shade = 0.62 * np.exp(-np.minimum(across - 1.6, down - 1.6).clip(0) / 2.4)
        corner = (np.abs(u) ** 5 + np.abs(v) ** 5) / 2 * (0.55 + 0.45 * v)
        ledge = np.exp(-(height - 1.8 - down).clip(0) / 1.6)
        dust = (0.30 * corner + 0.42 * ledge) * motes[part]
        over[part] = np.dstack([u, v, dust * behind, np.maximum(shade, 0.002) * behind])
    return picture_of(looks), glass(over)


def picture_of(values):
    sheet = Graphics(WIDTH, HEIGHT)
    sheet.image(io.image((255 * values.clip(0, 1) + 0.5).astype(np.uint8)), 0, 0, WIDTH, HEIGHT)
    return sheet


def glass(over):
    """What is seen of the front of the glass, worked out once: the room in it, its dust and the shade of its frame."""
    u, v, dust, shade = np.moveaxis(over, 2, 0)
    covered = shade > 0
    # The rounder a face is the more of the room is drawn into it, and the more the window leans and bows.
    pane_x = (u * (1 - 0.10 * v * v) + 0.86 - 0.05 * v) / 0.36
    pane_y = (v * (1 - 0.12 * u * u) + 0.84 - 0.10 * u) / 0.62
    soft = lambda edge: np.clip(edge * 16 + 0.5, 0, 1)
    window = soft(0.5 - abs(pane_x - 0.5)) * soft(0.5 - abs(pane_y - 0.5))
    window *= soft(abs((pane_x * 2 + 0.5) % 1 - 0.5) - 0.07) * soft(abs((pane_y * 3 + 0.5) % 1 - 0.5) - 0.10)
    gives = covered * (0.055 * window * (1.1 - 0.5 * pane_y.clip(0, 1)) + 0.022 * (0.6 - 0.5 * v))
    light = gives[..., None] * np.array([0.82, 0.90, 0.88]) + dust[..., None] * np.array([0.50, 0.45, 0.34])
    alpha = 1 - (1 - shade * covered) * (1 - gives) * (1 - dust)
    color = light / np.maximum(alpha, 1e-3)[..., None]
    return picture_of(np.dstack([color, alpha]))


# `previous()` would keep the light of the frame before, but how fast it dies would then hang on how often a frame is
# drawn. So what was lit before the last change is handed over with how long ago that was.
#
# input0 is what is lit now, input1 the same spread, input2 what was lit before, input3 where the glass has worn and
# input4 where each point of it looks.
TUBE = """
// One pixel of the screen, as the beam left it on its way across: soft along its line, sharp from line to line.
fn dot_at(at: vec2<f32>, unit: vec2<f32>) -> vec3<f32> {
    let middle = vec2<f32>(at.x, floor(at.y) + 0.5);
    let aside = vec2<f32>(0.30, 0.0);
    let now = max(sample(input0, (middle + aside) * unit).rgb, sample(input0, (middle - aside) * unit).rgb);
    let before = sample(input2, middle * unit).rgb;
    return max(now, before * exp(-params.since / params.afterglow));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let looks = sample(input4, uv);
    if (looks.b < 0.004) { return vec4<f32>(0.0); }
    let at = uv / unit + (looks.rg - 0.5019608) * 8.0;
    let line = abs(fract(at.y) - 0.5) * 2.0;
    let drawn = dot_at(at, unit);
    let bright = max(drawn.r, max(drawn.g, drawn.b));
    // A bright spot is a wide one, so what is lit fills its line and what is not leaves it dark.
    let beam = exp(-line * line / (0.45 + 1.15 * bright));
    // It passes from the top down, slowly enough to be followed, and what it lit dies away until it comes again.
    let since = fract(params.sweep - at.y / 480.0);
    let left = 0.84 + 0.22 * exp(-since * 7.0);
    let worn = 1.0 - 0.70 * smoothstep(0.1, 0.9, sample(input3, at * unit).r);
    let raster = vec3<f32>(0.014, 0.066, 0.016) * worn;
    let spread = sample(input1, at * unit).rgb;
    var color = raster * (0.75 + 0.5 * beam) + drawn * beam * 1.16 * mix(1.0, worn, 0.25) + spread * 0.42;
    color *= left * smoothstep(0.0, 1.0, looks.b * 1.02);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * smoothstep(0.0, 0.2, looks.b);
}
"""


def live(program, *inputs, **uniforms):
    """A program whose uniforms may be live. `shader` itself takes only what they come to."""
    return computed(lambda: shader(program, *inputs, **{name: access(value) for name, value in uniforms.items()}))


# The drums.

DEEP = 24                               # from one numeral of a wheel to the next, as deep as the window they show in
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
    strip = Graphics(13, DEEP * 11)
    strip.no_fill()
    strip.stroke("#ffffff")
    strip.stroke_width(2.7)
    strip.stroke_linejoin("round")
    for place in range(11):
        with strip.state():
            strip.translate(1.5, DEEP * place + 3)
            numeral = Path.from_svg(STROKES[6 if place == 9 else place % 10])
            # A nine is a six stood on its head.
            strip.path(numeral.transformed((-1, 0, 0, -1, 10, 18)) if place == 9 else numeral)
    return strip


# Two wheels on one shaft, in a window. A numeral is a tenth of the way round, and the pin on the wheel of ones takes
# the wheel of tens on by one while it goes from nine to nought.
WHEELS = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit;
    if (at.y > 24.0) { return vec4<f32>(0.0); }
    let wheel = floor(at.x / 14.0);
    let across = at.x - wheel * 14.0;
    let ones = params.count - 10.0 * floor(params.count / 10.0);
    var turned = floor(params.count / 10.0) + max(0.0, ones - 9.0);
    if (wheel == params.wheels - 1.0) { turned = ones; }
    let radius = 24.0 * 10.0 / 6.2831853;
    let turn = asin((at.y - 12.0) / radius);
    let round = turned + 0.5 + turn * radius / 24.0;
    let place = round - 10.0 * floor(round / 10.0);
    let printed = sample(input0, vec2<f32>(across - 0.5, place * 24.0) * unit).a;
    let edge = smoothstep(0.25, 0.75, across) * (1.0 - smoothstep(13.25, 13.75, across));
    let round_edge = 1.0 - 0.55 * exp(-min(across, 14.0 - across) * 1.6);
    // The drum leans away above and below, and the frame of the window stands between it and the lamp.
    let leans = vec3<f32>(0.0, sin(turn * 2.6), cos(turn * 2.6));
    let lamp = normalize(vec3<f32>(-0.52, -0.66, 0.74));
    let under = smoothstep(0.5, 5.5, at.y) * smoothstep(-1.5, 4.0, at.x);
    let direct = max(dot(leans, lamp), 0.0) * (0.25 + 0.75 * under);
    // White ink has yellowed and is rubbed thin where one numeral runs against the next wheel's.
    let thin = 1.0 - 0.35 * smoothstep(0.55, 0.85, cloud(vec2<f32>(across * 0.9, place * 9.0) + wheel * 7.0));
    var color = mix(vec3<f32>(0.075, 0.070, 0.062), vec3<f32>(0.90, 0.86, 0.74), printed * thin);
    color *= 0.22 + 1.05 * direct;
    let shine = pow(max(dot(leans, normalize(lamp + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 60.0);
    color += vec3<f32>(0.16, 0.15, 0.13) * shine * under;
    color *= edge * round_edge;
    return vec4<f32>(color, 1.0);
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
    let deep = params.glass.rgb * (0.16 + 0.55 * max(dot(normal, lamp), 0.0) * through) * rings;
    // The light that goes in at the upper left comes out at the lower right.
    let caught = params.glass.rgb * 0.75 * smoothstep(0.25, 0.8, dot(at, vec2<f32>(0.62, 0.78))) * through * rings;
    let coil = abs(at.y + 0.10 + 0.07 * sin(at.x * 34.0));
    let wire = exp(-coil * coil * 90.0) * smoothstep(0.52, 0.42, abs(at.x));
    let burns = params.lit * (params.glass.rgb * (0.55 + 1.3 * exp(-away * away * 2.4)) * rings
        + vec3<f32>(1.0, 0.62, 0.34) * (1.1 * wire + 0.55 * exp(-away * away * 7.0)));
    let back = reflect(vec3<f32>(0.0, 0.0, -1.0), normal);
    let front = room(back.xy) * (0.10 + 0.5 * pow(1.0 - rise, 3.0));
    return vec4<f32>(clamp(deep + caught + burns + front, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * cover;
}
"""

# What the lamp of a pressed button does to the metal round it: the same work, lit from there.
LAMPLIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let kind = sample(input1, uv).rgb;
    let shape = sample(input0, uv).rgb;
    let lean = (shape.rg - 0.5) * 2.0;
    let normal = vec3<f32>(lean, sqrt(max(0.02, 1.0 - dot(lean, lean))));
    let way = vec3<f32>(params.lamp - uv / unit, 5.0);
    let near = length(way);
    let falls = max(dot(normal, way / near), 0.0) * 70.0 / (40.0 + near * near) * smoothstep(80.0, 20.0, near);
    let metal = mix(vec3<f32>(0.30, 0.24, 0.17), vec3<f32>(0.95, 0.72, 0.35), kind.g) * (1.0 - kind.b);
    let light = metal * params.color.rgb * falls * 2.2;
    return vec4<f32>(light, max(light.r, max(light.g, light.b)));
}
"""


# The card.


def limb(start, end, wide_start, wide_end):
    """A part of the body: a band from one joint to the next, and a round end at each."""
    band = brush.ribbon(Path.line(*start, *end), (2 * wide_start, 2 * wide_end))
    return paths.union(band, Path.circle(*start, wide_start), Path.circle(*end, wide_end))


# Where the elbow and the hand of each arm are, and the parts of what is held.
POSES = {
    "standing": (((27, 55), (30, 74)), ((73, 55), (70, 74)), []),
    "strong": (((15, 40), (24, 19)), ((85, 40), (76, 19)), []),
    "club": (((27, 55), (30, 74)), ((80, 52), (82, 32)), [limb((79, 42), (90, 3), 1.7, 4.4)]),
    "rifle": (((25, 57), (42, 68)), ((78, 54), (64, 53)),
              [limb((19, 80), (38, 70), 5, 3), limb((36, 71), (68, 51), 2.6, 2.2), limb((60, 56), (93, 35), 1.4, 1.2)]),
    "bag": (((27, 55), (30, 74)), ((76, 56), (77, 76)), [Path.polygon([(68, 83), (87, 83), (92, 101), (63, 101)])]),
}


def person(pose):
    """The outline of a person, with no face and nothing that says who, and of what is held, behind the hand."""
    left, right, held = POSES[pose]
    parts = [Path.circle(50, 15, 10.5), limb((50, 24), (50, 34), 4, 4.6),
             Path.polygon([(36.5, 30.8), (63.5, 30.8), (68, 37), (61, 60), (62.5, 80), (37.5, 80), (39, 60), (32, 37)])]
    for side, (elbow, hand) in (-1, left), (1, right):
        shoulder = 50 + 13.5 * side, 36
        parts += [limb(shoulder, elbow, 5.2, 4.0), limb(elbow, hand, 4.0, 3.2), Path.circle(*hand, 4.4)]
        hip, knee, ankle = (50 + 6.5 * side, 79), (50 + 8.5 * side, 101), (50 + 9 * side, 122)
        parts += [limb(hip, knee, 6.3, 5.0), limb(knee, ankle, 5.0, 3.8),
                  limb(ankle, (50 + 17 * side, 124.5), 3.0, 1.8)]
    body = paths.union(*parts)
    tool = [paths.subtract(paths.union(*held), body)] if held else []
    return [body, *tool, Path.from_svg("M40.2 66 L59.8 66 M43 45 Q50 49 57 45")]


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
    var color = mix(vec3<f32>(0.80, 0.67, 0.44), vec3<f32>(0.62, 0.45, 0.24), exp(-inside / 9.0) * 0.8);
    color *= 0.92 + 0.13 * fibre;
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
    color = mix(color, vec3<f32>(0.47, 0.25, 0.10), 0.55 * fox);

    // It was folded in four to go in a pocket, not quite in the middle. The skin is off along the folds, and where
    // they cross it has gone through.
    let slip = (vec2<f32>(chance(vec2<f32>(params.turn, 3.0)), chance(vec2<f32>(params.turn, 8.0))) - 0.5) * 16.0;
    let fold = at - middle - slip + 1.2 * (vec2<f32>(noise(own.yy / 9.0), noise(own.xx / 9.0)) - 0.5);
    let line = exp(-fold * fold / 0.5);
    let worn = max(line.x, line.y) * (0.45 + 0.55 * noise(own / 3.0));
    color = mix(color, vec3<f32>(0.90, 0.82, 0.64), 0.55 * worn);
    let ditch = exp(-(fold - 1.1) * (fold - 1.1) / 0.9);
    color *= 1.0 - 0.22 * (ditch.x + ditch.y);
    let split = length(fold * vec2<f32>(1.15, 0.75)) + 2.4 * (noise(own * 1.1) - 0.5);
    let through = smoothstep(1.35, 1.0, split);
    color = mix(color, vec3<f32>(0.92, 0.85, 0.68), 0.8 * smoothstep(2.7, 1.5, split));
    // Each quarter leans its own way since.
    let quarter = sign(fold);
    color *= 1.0 - 0.035 * quarter.x - 0.05 * quarter.y + 0.03 * quarter.x * quarter.y;
    let tear = smoothstep(2.6, 0.4, torn);
    color = mix(color, vec3<f32>(0.90, 0.83, 0.66), 0.7 * tear);
    let char_ = smoothstep(0.10, 0.36, heat);
    color = mix(color, vec3<f32>(0.36, 0.19, 0.08), 0.85 * char_);
    color = mix(color, vec3<f32>(0.06, 0.04, 0.03), smoothstep(0.32, 0.41, heat));
    return vec4<f32>(color, 1.0) * sheet * (1.0 - through);
}
"""


def workings(on, who):
    """How the figure on a card is come by, a line for each part: what it is, and what it adds."""
    if on in SKILLS:
        rule = SKILLS[on]
        lines = [(f"{rule.start}% + {rule.worked(who.primaries)}", f"{rule.of(who.primaries)}%")]
        lines += [(had, f"{EFFECTS[had]['skills']:+}%") for had in who.had if "skills" in EFFECTS[had]]
        lines += [("Tagged", f"+{TAG}%")] if on in who.tagged else []
        count = who.put[on]
        lines += [(f"{count} points, {who.step(on)}% each", f"+{count * who.step(on)}%")] if count else []
        return [*lines, ("", f"{who.skill(on)}%")]
    follows = {**DERIVED, **SKILLS, "Hit Points at first": HIT_POINTS, "Hit Points a level": HIT_POINTS_A_LEVEL,
               "Points a level": POINTS_A_LEVEL}
    rests = [(name, f"{rule.start} + {str(rule)[1:-1]}".removeprefix("0 + ") if rule.start >= 0
              else f"{str(rule)[1:-1]} - {-rule.start}") for name, rule in follows.items() if on in rule.times]
    return [("Worked out from it", ""), *rests[:6]]


def card(index, on, time):
    """The card of one entry, laid on those before it when the cursor comes there, and taken away with them at the end.
    Its sum is worked again with each press."""
    start = VISITS[index][0]
    who = Character(**WHO)
    laid = computed(lambda: motion.tween(time() - start, 0, 1, DEAL, easing="cubic-out") if time() >= start else 0)
    gone = computed(lambda: motion.tween(time() - LOOP + 0.35, 0, 1, 0.35, easing="cubic-in"))
    high = computed(lambda: 1 - laid() + gone())
    lies = motion.random((index, 3), -0.016, 0.016)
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
        for line in figure:
            pen.path(line)

    lines = computed(lambda: workings(on, pressed(presses(time()))))

    def note():
        now = pressed(presses(time()))
        return f"A point buys {now.step(on)}% and costs {cost(now.skill(on))}; above 100% it costs {cost(101)}."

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
        box([line(at, *parts) for at, parts in enumerate(workings(on, who))], classes="workings"),
        text(computed(note), classes="note", font_size=6.4) if on in SKILLS else None,
        canvas(drawing, left=184, top=42, width=100, height=130),
        # Those beneath go with the one on top and are not seen through it.
        classes="card", opacity=computed(lambda: min(1, 6 * laid()) * (1 - gone() if index == len(VISITS) - 1
                                                                      else float(gone() == 0))),
        rotate=computed(lambda: lies + 0.05 * (1 - laid())), scale=computed(lambda: 1 + 0.05 * high()),
        translate_x=computed(lambda: 10 * (1 - laid()) + 30 * gone()),
        translate_y=computed(lambda: 26 * (1 - laid()) + 60 * gone()),
        filter=computed(lambda: f"drop-shadow({1.2 + 7 * high():.2f}px {1.6 + 9 * high():.2f}px "
                                f"{1.4 + 5 * high():.2f}px #000000c8)"))


def carriage(time):
    """What runs beside the skills to the row the cursor is on: a plate with its two keys, and a wheel in a window that
    says what the next press costs."""
    work = Work(40, 28, seed=3)
    work.stands += LOW
    part, inside = work.inside((1, 1, 37, 25), 2.5)
    work.stands[part] = np.where(inside > 0, 2.6 * (inside / 1.0).clip(0, 1), LOW)
    work.tone[:] = 0.7
    work.hole((6, 7, 9, 13), -2.5)
    for y in (3, 14):
        work.plate((21, y, 14, 9), 1.8, bevel=1.2, tone=1.0)
        work.touched(28, y + 4, 9)
    for sign_, y in ("+", 3), ("−", 14):
        work.letters(sign_, 13, (21, y, 14, 9), rise=0.9, bevel=0.5)
    first = min(start for start, on in VISITS if on in SKILLS)
    shows = computed(lambda: (time() >= first) * motion.tween(time() - first, 0, 1, 0.2))
    down = computed(lambda: float(any(press <= time() < press + 0.14 for press in PRESSES)))

    def price():
        on = VISITS[visited(time())][1]
        return cost(pressed(presses(time())).skill(on)) if on in SKILLS else 1

    return box(image(work.lit(origin=(598, 60)), classes="whole", border_radius=2.5),
               wheels(computed(price), 1, left=3.5, top=1.5, scale=0.58),
               box(left=21, top=3, width=14, height=9, border_radius=1.6, background="#00000066",
                   box_shadow=Shadow(0, 0.6, 1.2, color="#000000c0", inset=True), opacity=down),
               left=598, top=15, width=39, height=27, overflow="hidden", border_radius=2.5,
               translate_y=computed(lambda: LINE * carriage_row(time())), opacity=shows)


RIM = rim()


def wheels(count, many=2, **placed):
    """Wheels behind a window that shows one numeral of each. The program is given the room of the whole rim, since
    what it reads is cut off where its own picture ends."""
    return box(image(live(WHEELS, RIM, count=count, wheels=many), width=14 * many, height=RIM.height),
               width=14 * many, height=DEEP, overflow="hidden", **placed)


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
    rule(".workings", left=12, top=102, width=166, font_size=6.8, white_space="nowrap"),
    rule(".working", height=9.6, align_items="baseline", gap=3),
    rule(".leader", flex_grow=1, height=1, border_bottom=(1, "dotted", INK)),
    rule(".blank", border_bottom=(0, "none", INK)),
    rule(".note", left=12, top=155, width=172),
    rule(".foot", left=0, top=HEIGHT, width=WIDTH, height=FOOT, background="#0b0d08", color="#8aa67c",
         font_family=TYPED, font_size=6.5),
]


@sketch(size=(WIDTH, HEIGHT + FOOT), pixel_ratio=4, capture_at=6, duration=LOOP, tags=("Interfaces/Game",))
def fallout2_charsheet():
    clock = use_time()
    time = computed(lambda: clock() % LOOP)
    who = Character(**WHO)
    work = sheet_work()

    # What is lit now and what was before the last change, which the phosphor still holds.
    states = [(VISITS[visited(at)][1], presses(at)) for at in CHANGES]
    pictures = {state: picture(screen(*state), PALETTE) for state in states}
    change = computed(lambda: sum(at <= time() for at in CHANGES) - 1)
    looks, over = faces()
    first = picture(screen(None, 0), PALETTE)

    def tubes():
        now, before = pictures[states[change()]], pictures[states[change() - 1]]
        return shader(TUBE, now, stack(now).blurred(1.6), before, worn, looks, since=time() - CHANGES[change()],
                      afterglow=AFTERGLOW, sweep=clock() / 3.0)

    worn = picture_of(burnt()[..., None].repeat(3, 2))
    ringing = computed(lambda: motion.envelope(time() - CANCEL, 0.25, attack=0.04, release=0.5))
    shape, _, kind, _ = work.drawings()
    return box(
        image(work.lit(first), width=WIDTH, height=HEIGHT),
        [wheels(value, left=place[0] + 1, top=place[1] + 1)
         for place, value in zip(COUNTERS, [*who.primaries.values(), computed(lambda: points_left(time()))])],
        image(computed(tubes), width=WIDTH, height=HEIGHT),
        image(over, width=WIDTH, height=HEIGHT),
        carriage(time),
        [card(index, on, time) for index, (_, on) in enumerate(VISITS)],
        [image(live(LAMP, lit=ringing if name == "CANCEL" else 0, glass="#d0180c"), left=x - 6.3, top=461 - 6.3,
               width=12.6, height=12.6) for name, x in BUTTONS.items()],
        image(shader(LAMPLIGHT, shape, kind, lamp=(BUTTONS["CANCEL"], 461), color="#ff3a1c"),
              width=WIDTH, height=HEIGHT, mix_blend_mode="plus-lighter", opacity=ringing),
        box(text("FALLOUT 2 · THE CHARACTER SHEET", left=14, top=8, font_family=SLAB, font_size=10.5,
                 letter_spacing=0.7, color="#c8a450"),
            text(f"After Black Isle Studios, 1998 · its light is 640×480 pixels, {len(PALETTE) + 1} of 256 colours; the "
                 "rest is steel, brass, glass and paper", left=14, top=24),
            text(f"{sum(WHO['chosen'].values())} points among {len(PRIMARIES)} primaries · {who.earned} earned in "
                 f"{who.level - 1} levels, {who.spent} spent before · {len(DERIVED) + len(SKILLS)} figures by rule",
                 right=14, top=10, text_align="right"),
            text(f"{work.count['plates']} plates · {work.count['screws']} screws · {work.count['rivets']} rivets · "
                 f"{work.count['letters']} brass letters", right=14, top=24, text_align="right"),
            classes="foot"),
        stylesheet=STYLESHEET, background="#050604")
