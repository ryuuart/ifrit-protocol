"""What the solver is let loose on: a corpse, four plants, a cloth and three chains, and what is done to them when."""

from collections import deque, namedtuple
from math import cos, sin, tau

from sigil import motion

from .solver import (
    HEAD, LEFT_ELBOW, LEFT_FOOT, LEFT_HAND, LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER, LEFT_WAIST, NECK, RIGHT_ELBOW, RIGHT_FOOT, RIGHT_HAND,
    RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER, RIGHT_WAIST, Body, distance, projected, push, satisfy, verlet,
)

STEP = 1 / 60
TALL = 100 / 0.20569                                         # the thigh is the paper's stick of length 100, and 0.20569 of the figure
#: Where the figure of the anatomy has its particles, in heights of it: up the middle, and then those of one side.
MIDDLE = {HEAD: 1.0000, NECK: 0.8846}
SIDES = {
    RIGHT_SHOULDER: (0.1727, 0.7598), RIGHT_ELBOW: (0.2308, 0.5960), RIGHT_HAND: (0.2308, 0.4424), RIGHT_WAIST: (0.1057, 0.5384),
    RIGHT_HIP: (0.1441, 0.4038), RIGHT_KNEE: (0.1827, 0.2018), RIGHT_FOOT: (0.1827, 0.0000),
}
#: Its 24 sticks.
STICKS = [
    # the head and the shoulders
    (HEAD, NECK), (NECK, RIGHT_SHOULDER), (NECK, LEFT_SHOULDER), (RIGHT_SHOULDER, LEFT_SHOULDER),
    # the chest, braced to the waist
    (NECK, RIGHT_WAIST), (NECK, LEFT_WAIST), (RIGHT_SHOULDER, RIGHT_WAIST), (LEFT_SHOULDER, LEFT_WAIST),
    (RIGHT_SHOULDER, LEFT_WAIST), (LEFT_SHOULDER, RIGHT_WAIST), (RIGHT_WAIST, LEFT_WAIST),
    # the waist, braced to the hips
    (RIGHT_WAIST, RIGHT_HIP), (LEFT_WAIST, LEFT_HIP), (RIGHT_WAIST, LEFT_HIP), (LEFT_WAIST, RIGHT_HIP), (RIGHT_HIP, LEFT_HIP),
    # the arms and the legs
    (RIGHT_SHOULDER, RIGHT_ELBOW), (LEFT_SHOULDER, LEFT_ELBOW), (RIGHT_ELBOW, RIGHT_HAND), (LEFT_ELBOW, LEFT_HAND),
    (RIGHT_HIP, RIGHT_KNEE), (LEFT_HIP, LEFT_KNEE), (RIGHT_KNEE, RIGHT_FOOT), (LEFT_KNEE, LEFT_FOOT),
]
CAPSULE = 14.0                                               # the radius of the capped cylinder that a stick is to the world
KNEES = 100.0                                                # they never come nearer than this, so the legs never cross

SPAWN, HIT, BOMB, DRAG, LET_GO, GONE, LOOP = 0.0, 1.10, 2.60, 6.20, 9.40, 10.40, 11.0      # seconds
STANDS = (300.0, CAPSULE, 520.0)
SITE = (100.0, -100.0, 440.0)                               # under the floor, so that it throws up what lies on it
BLAST, BLOW = 900_000.0, (-33.0, 0.0, -30.6)                 # what the bomb and what a shot in the shoulder move a particle by
TARGET = (120.0, 30.0, 700.0)                                # where the hand is dragged to
TRACED = (HEAD, LEFT_HAND, RIGHT_FOOT)                       # whose places are kept, a step to a dot

CHAIN, LINKS, CHAIN_GRAVITY = 12.0, 11, 0.11                 # how long a link is, how many there are, and their weight on the page
CHAINS, CHAIN_PLACES = (1, 4, 10), (60.0, 162.0, 264.0)      # how many rounds each chain is given, and where it hangs
SWING, SWINGS = 26, 1.8                                      # how far the hand goes that they hang from, and in how many seconds
#: A step as it went: after which round, how the corpse stood and how far its sticks were out.
Stage = namedtuple("Stage", "name places errors")


def anatomy(tall=TALL, middle=(0.0, 0.0, 0.0)):
    """The sixteen particles of a figure standing up, facing the eye."""
    x, y, z = middle
    places = {index: (x, y + up * tall, z) for index, up in MIDDLE.items()}
    for index, (aside, up) in SIDES.items():
        places[index] = x - aside * tall, y + up * tall, z
        places[index + 1] = x + aside * tall, y + up * tall, z
    return [places[index] for index in range(16)]


def corpse():
    body = Body(anatomy(middle=STANDS), iterations=4, radius=CAPSULE, solid=True)
    for ends in STICKS:
        body.join(*ends)
    body.apart.append((RIGHT_KNEE, LEFT_KNEE, KNEES))
    return body


def cloth(across=5, down=5, apart=32.0, at=(776.0, 706.0, 300.0)):
    """A net of triangles, held by one particle, and gone through once a step."""
    x, y, z = at
    places = [(x + (column + 0.5 * (row % 2)) * apart, y - row * apart, z) for row in range(down) for column in range(across)]
    body = Body(places, pinned={0}, radius=3.0)
    for row in range(down):
        for column in range(across):
            here = row * across + column
            if column + 1 < across:
                body.join(here, here + 1)
            if row + 1 < down:
                body.join(here, here + across)
                aslant = column + (1 if row % 2 else -1)
                if 0 <= aslant < across:
                    body.join(here, here + across + aslant - column)
    return body


def plant(at, lean, turned, rows=5, storey=24.0, side=34.0):
    """A cloth of three columns closed to a mast. What has it stand is a support stick from each particle to the next but one over it,
    two that share a neighbour: without those it lies down, and with them it is gone through once and bends. Its lowest row is its root."""
    away, turns = side / 3**0.5, [turned + tau * corner / 3 for corner in range(3)]
    corners = [(away * cos(turn), away * sin(turn)) for turn in turns]
    places = [(at[0] + lean * row + x, storey * row, at[1] + z) for row in range(rows) for x, z in corners]
    body = Body(places, pinned={0, 1, 2}, radius=3.0)
    for row in range(rows):
        for corner in range(3):
            here, beside = row * 3 + corner, row * 3 + (corner + 1) % 3
            body.join(here, beside)
            if row + 1 < rows:
                body.join(here, here + 3)
                body.join(here, beside + 3)
                body.join(beside, here + 3)
            if row + 2 < rows:
                body.join(here, here + 6)
    return body


def chain(at, rounds, from_pin=False):
    """Its links listed from the free end up, or from the pin down. The second leaves a little less wrong and is no cure: a stick moves
    both of its ends, so each link that is put right pulls at the one before it."""
    body = Body([(at, 16.0 + CHAIN * index, 0.0) for index in range(LINKS + 1)], pinned={0}, iterations=rounds)
    for index in range(LINKS) if from_pin else reversed(range(LINKS)):
        body.join(index, index + 1)
    return body


STANDING = anatomy(middle=STANDS)
#: Where each plant stands, how far it leans from one storey to the next, and how it is turned.
PLANTED = [((700, 270), 1.1, 0.2), ((775, 430), -1.4, 1.1), ((852, 250), 1.1, 0.7), ((915, 400), -1.4, 1.8)]
OPENED = 3.8, 5.0, 6.9, 8.2, 9.6                             # besides the blow and the bomb, the seconds whose step is opened


class Run:
    """All of it, a step at a time. What is drawn is read from here."""

    def __init__(self):
        self.steps, self.time, self.log = 0, 0.0, deque(maxlen=7)
        self.cloth = cloth()
        self.plants = [plant(*planted) for planted in PLANTED]
        self.chains = [chain(at, rounds) for at, rounds in zip(CHAIN_PLACES, CHAINS)]
        # The same three listed the other way, which are measured and not drawn.
        self.others = [chain(at, rounds, from_pin=True) for at, rounds in zip(CHAIN_PLACES, CHAINS)]
        self.mean, self.most, self.other_mean = [0.0] * 3, [0.0] * 3, [0.0] * 3
        self.opened, self.opened_at = [], 0
        # Of every step of the loop, the worst error and which time round it is of.
        self.round, self.history = 0, [(-1.0, 0)] * round(LOOP / STEP)
        self.spawn()

    def spawn(self):
        self.corpse, self.trail = corpse(), deque(maxlen=46)
        self.taken = self.held = None
        self.tell("spawn corpse 300 14 520")

    def tell(self, words):
        self.log.append((self.steps, words))

    @property
    def flash(self):
        """How much of the bomb is still alight."""
        return max(0.0, 1 - (self.time - BOMB) / 0.45) if self.time >= BOMB else 0.0

    @property
    def forced(self):
        """Whether the hand is held where the world has no room for it, so that the last of the constraints undoes the first."""
        return self.held is not None and projected(self.held, CAPSULE) is not None

    @property
    def shown(self):
        """How much of the corpse is there: it goes before another is put in its place."""
        return min(max((LOOP - 0.1 - self.time) / (LOOP - 0.1 - GONE), 0.0), 1.0)

    def step(self):
        """A sixtieth of a second. Everything that is done to a body is done to its places, before the integrator looks at them."""
        self.steps += 1
        before, self.time = self.time, self.time + STEP

        def due(moment):
            return before < moment <= self.time

        if self.time >= LOOP:
            self.time -= LOOP
            self.round += 1
            self.spawn()
        opens = False
        if due(HIT):
            shoulder = self.corpse.now[LEFT_SHOULDER]
            shoulder[:] = [here + gone for here, gone in zip(shoulder, BLOW)]
            self.tell(f"hit left_shoulder {distance(BLOW, (0.0, 0.0, 0.0)):.0f}")
            opens = True
        if due(BOMB):
            for body in (self.corpse, self.cloth, *self.plants):
                push(body, SITE, BLAST)
            self.tell("bomb {:.0f} {:.0f} {:.0f} k {:.0f}".format(*SITE, BLAST))
            opens = True
        if due(DRAG):
            self.taken = tuple(self.corpse.now[RIGHT_HAND])
            self.tell("drag right_hand to {:.0f} {:.0f} {:.0f}".format(*TARGET))
        if due(LET_GO):
            self.held = None
            self.tell("drop right_hand")
        if DRAG <= self.time < LET_GO and self.taken:
            along = motion.ease("cubic-in-out")((self.time - DRAG) / (LET_GO - DRAG))
            self.held = tuple(start + (end - start) * along for start, end in zip(self.taken, TARGET))
        if any(due(moment) for moment in OPENED):
            opens = True

        if self.time < HIT:                                  # until then he is no corpse, and stands by himself
            self.breathe()
        else:
            self.advance(opens)
        for body in (self.cloth, *self.plants):
            verlet(body)
            satisfy(body)
        aside = SWING * sin(tau * self.steps * STEP / SWINGS)
        for index, at in enumerate(CHAIN_PLACES):
            for body, mean in ((self.chains[index], self.mean), (self.others[index], self.other_mean)):
                body.now[0][0] = at + aside
                verlet(body, (0.0, CHAIN_GRAVITY, 0.0))
                satisfy(body)
                out = body.errors()                          # over about half a second, since they swing
                mean[index] += 0.033 * (sum(out) / len(out) - mean[index])
            self.most[index] = max(0.967 * self.most[index], max(self.chains[index].errors()))
        self.history[min(int(self.time / STEP), len(self.history) - 1)] = (max(self.corpse.errors()), self.round)
        self.trail.append([tuple(self.corpse.now[index]) for index in TRACED])

    def breathe(self):
        """A man on his feet, his weight going from one to the other. Where he is and where he was is all that is handed on, so that
        what he was doing goes on as he falls."""
        for index, x in enumerate(self.corpse.now):
            up = (STANDING[index][1] - CAPSULE) / TALL
            self.corpse.before[index][:] = x
            across, high, near = STANDING[index]
            x[:] = across + 9 * up * sin(tau * self.time / 1.9), high, near - 7 * up * cos(tau * self.time / 1.3)

    def advance(self, opens):
        """The corpse's own step, each stage of it kept where the step is to be opened."""
        body, stages = self.corpse, []

        def keep(name):
            stages.append(Stage(name, [tuple(point) for point in body.now], body.errors()))

        if opens:
            stages.append(Stage("x*", [tuple(point) for point in body.before], []))
            keep("x")
        verlet(body)
        if opens:
            keep("x'")

        def round_done(_):
            keep(str(len(stages) - 2))

        satisfy(body, (RIGHT_HAND, self.held) if self.held else None, round_done if opens else None)
        if opens:
            self.opened, self.opened_at = stages, self.steps
