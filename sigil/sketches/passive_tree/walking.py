"""The two ways through the tree: how the nearest one to a skill is searched for, on the very piece of the tree that is on the
screen, and in what order all that is taken can be given back."""

from collections import Counter, defaultdict
from functools import cache
from math import hypot

import numpy as np
from sigil.color import mix
from sigil.elements import canvas
from sigil.motion import clamp
from sigil.signals import computed

from sigil import Path

from .medallion import INNER, OUTER
from .page import NOTE, SCREEN, cells, figure, number, say, within
from .tree import GATE, JOINED, LESSER, LINES, SKILLS, spread

SEARCH, BACK = cells(5, 0, 1, 2), cells(5, 2)
NEAR = 7
SPREADS = 1.6  # seconds that a search is seen to take, or as long as its goal is looked at where that is less


class Asking:
    """One search: outward from all that is ``taken``, a point at a time, until the skill that is asked for is come to. When
    none is asked for it tells what lies near, as far off as a goal of the build may be."""

    def __init__(self, play, taken, goal, hand):
        # A set grows from what is common, and what another purse has paid for is no way through.
        self.roots = [one for one in taken if play.hands[one] == hand or (play.hands[one] == "common" and hand in ("first", "second"))]
        self.closed = [one for one in taken if one not in self.roots]
        came, self.far = spread(self.roots, goal, self.closed)
        if goal is None:
            self.far = {one: steps for one, steps in self.far.items() if steps <= NEAR}
        self.way = [goal] if goal is not None else []
        while self.way and came.get(self.way[-1]) is not None:
            self.way.append(came[self.way[-1]])
        self.way.reverse()
        self.steps = Counter(self.far.values())
        self.off = len(self.way) - 1 if self.way else NEAR


def on_map(room_width, showing):
    """The scale of a map as wide as a figure, and where the middle of the tree is on it."""
    scale = room_width / SCREEN.width * showing.scale
    return scale, (room_width / 2 - showing.middle[0] * scale, SCREEN.height / SCREEN.width * room_width / 2 - showing.middle[1] * scale)


def field(pen, scale, inside, colors, color):
    """The screen's piece of the tree with nothing told of it."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(0.8 / scale)
    for line in LINES:
        if (line.ends[0] in inside or line.ends[1] in inside) and SKILLS[line.ends[0]].kind < LESSER:
            pen.path(line.path)
    pen.no_stroke()
    pen.fill(color)
    pen.instances(Path.circle(0, 0, 1.4 / scale), np.array([SKILLS[one].at for one in inside]))
    pen.no_fill()
    pen.stroke("#2c2619")
    pen.stroke_width(OUTER - INNER)
    pen.circle(0, 0, (OUTER + INNER) / 2)


def color_of(one, showing):
    return showing.hands[showing.play.hands[one]]


def searched(number_of, showing, visible):
    colors, play, (width, height) = showing.colors, showing.play, within(SEARCH)
    scale, origin = on_map(width, showing)
    tall = SCREEN.height / SCREEN.width * width
    inside = {one for one in visible if SKILLS[one].kind < LESSER}
    search_of = cache(lambda at, goal, hand: Asking(play, play.taken(at + 0.001), goal, hand))

    def asked():
        """The search in hand, and how many points off it has come to: that for a skill under a real pointer, or the round's own."""
        seconds = showing.seconds()
        if showing.hovered() is not None:
            one = showing.hovered()
            taken_at = max((at for at in play.changes if at <= seconds), default=0)
            hand = "calling" if LESSER <= SKILLS[one].kind else "common"
            return (search_of(taken_at, None, "common") if one in play.taken(taken_at) else search_of(taken_at, one, hand)), 99
        aim = play.aim(seconds)
        if aim is None:
            return search_of(max((at for at in play.changes if at <= seconds), default=0), None, "common"), NEAR
        search = search_of(aim.begins, aim.goal, aim.hand)
        until = next((play.taken_at[one] for one in aim.way if one in play.taken_at and play.taken_at[one] >= aim.begins), aim.begins + SPREADS)
        return search, int(clamp((seconds - aim.begins) / min(SPREADS, max(until - aim.begins, 0.1)), 0, 1) * (search.off + 0.999))

    asked = computed(asked)

    def still(pen):
        with pen.state(), pen.layer(clip=Path.rect(0, 0, width, tall)):
            pen.translate(*origin)
            pen.scale(scale)
            field(pen, scale, inside, colors, "#38332a")

    def shade(steps, off):
        return mix("#5876c4", "#202a4c", clamp((steps - 1) / max(off, 1), 0, 1))

    def spreading(pen):
        search, front = asked()
        now = showing.now()
        with pen.state(), pen.layer(clip=Path.rect(0, 0, width, tall)):
            pen.translate(*origin)
            pen.scale(scale)
            pen.no_fill()
            off = search.off
            reached = {one: steps for one, steps in search.far.items() if 0 < steps <= front and one not in now}
            pen.stroke_width(1.1 / scale)
            for one, steps in reached.items():
                if one not in inside:
                    continue
                pen.stroke(shade(steps, off))
                for other, line in JOINED[one].items():
                    if other in search.far and search.far[other] < steps:
                        pen.path(line.path)
            pen.stroke_width(1.5 / scale)
            for one in now:
                for other, line in JOINED[one].items():
                    if other in now and other > one:
                        # The end that is not common says whose the line is.
                        pen.stroke(mix(color_of(max(one, other, key=lambda end: play.hands[end] != "common"), showing), "#000000", 0.25))
                        pen.path(line.path)
            pen.no_stroke()
            for one, steps in reached.items():
                if one in inside:
                    pen.fill(shade(steps, off))
                    pen.circle(*SKILLS[one].at, 2.0 / scale)
            for one in now:
                if SKILLS[one].kind != GATE:
                    pen.fill(mix(color_of(one, showing), "#000000", 0.2))
                    pen.circle(*SKILLS[one].at, 1.9 / scale)
            if search.way and front >= off:
                pen.no_fill()
                pen.stroke([(colors.way, 2.4 / scale), ("#0a0a0b", 5 / scale)])
                for one, other in zip(search.way, search.way[1:]):
                    pen.path(JOINED[one][other].path)
        if front >= off:
            numbered = []
            # From the goal back, a number to each that has room for one, and to the rest a dot.
            for steps, one in reversed(list(enumerate(search.way[1:], 1))):
                x, y = (at * scale + start for at, start in zip(SKILLS[one].at, origin))
                if not (0 < x < width and 0 < y < tall):
                    continue
                pen.no_stroke()
                pen.fill(colors.way)
                if any(hypot(x - px, y - py) < 15.5 for px, py in numbered):
                    pen.circle(x, y, 2.6)
                    continue
                numbered.append((x, y))
                pen.circle(x, y, 7.4)
                say(pen, str(steps), x, y + 4, "#ffffff", 12, "center", font_weight=700)

    def counted(pen):
        """How many skills the search came to at each number of points off, as far as it has gone."""
        search, front = asked()
        foot, room = pen.height - 17, pen.height - 56
        off = max(search.off, 1)
        step = min(width / off, 72)
        most = max((many for steps, many in search.steps.items() if steps), default=1)
        pen.stroke(colors.faint)
        pen.stroke_width(1)
        pen.line(0, foot + 0.5, width, foot + 0.5)
        for steps in range(1, off + 1):
            x = (steps - 0.5) * step
            say(pen, str(steps), x, pen.height - 2, colors.ash, NOTE, "center")
            if steps <= front:
                many = search.steps[steps]
                tall = many / most * room
                # Of those that were come to, the one that is on the way stands at the foot.
                pen.no_stroke()
                pen.fill(shade(steps, off))
                pen.rect(x - 9, foot - tall, 18, tall)
                if search.way and front >= off:
                    pen.fill(colors.way)
                    pen.rect(x - 9, foot - 2, 18, 2)
                say(pen, str(many), x, foot - tall - 5, colors.cream, NOTE, "center")
        say(pen, "skills come to at each number of points", 0, 12, colors.ash, NOTE)

    def heading():
        search, front = asked()
        off = search.off
        come = sum(many for steps, many in search.steps.items() if 0 < steps <= front)
        if not search.way:
            return f"{come} within {NEAR} points"
        return f"{come} come to" + (f", {off} point{'s' * (off != 1)}" if front >= off else "")

    return figure(number_of, "The nearest way", "every skill is asked, a point further out each time", SEARCH, colors,
                  canvas(still, position="absolute", left=0, top=0, width=width, height=tall),
                  canvas(spreading, position="absolute", left=0, top=0, width=width, height=tall),
                  canvas(counted, position="absolute", left=0, top=tall + 10, width=width, height=height - tall - 10),
                  count=computed(heading))


def lanes(play):
    """The build as what stands on what: how many points from its root each skill is, and the lane it lies in. The longest
    branch goes straight on from a skill, and each other one turns off into a lane of its own under it."""
    came = {one: before for aim in play.aims for before, one in zip(aim.way, aim.way[1:]) if one in play.taken_at}
    beyond = defaultdict(list)
    for one, before in came.items():
        beyond[before].append(one)
    long, place = {}, {}
    for one in reversed(play.taken_at):
        long[one] = 1 + max((long[other] for other in beyond[one]), default=0)
    lane = -1
    for root in dict.fromkeys(before for before in came.values() if before not in came):
        waiting = [(root, 0, None)]
        while waiting:
            one, off, on = waiting.pop()
            if on is None:
                lane += 1
                on = lane
            place[one] = off, on
            further = sorted(beyond[one], key=long.__getitem__)
            waiting += [(other, off + 1, None) for other in further[:-1]] + [(other, off + 1, on) for other in further[-1:]]
    return came, beyond, place, lane + 1


def given_back(number_of, showing):
    colors, play, (width, height) = showing.colors, showing.play, within(BACK)
    came, beyond, place, many_lanes = lanes(play)
    step, apart = (width - 34) / max(off for off, _ in place.values()), (height - 4) / many_lanes
    at = lambda one: (5 + place[one][0] * step, (place[one][1] + 0.5) * apart)
    # What is taken now in the order it can go: the last first, so that nothing goes that something else stands on.
    order = computed(lambda: [one for one in reversed(play.taken_at) if one in showing.now()])

    def leaving(pen):
        turns, way, many = {one: turn for turn, one in enumerate(order(), 1)}, showing.way(), max(len(order()), 1)
        for one, before in came.items():
            (x0, y0), (x1, y1) = at(before), at(one)
            # The nearer its turn, the darker it is already.
            color = mix(color_of(one, showing), "#17130c", 0.6 * (1 - turns[one] / many)) if one in turns else colors.way if one in way else "#38332a"
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1.6 if one in turns or one in way else 1)
            pen.path(Path.line(x0, y0, x1, y1) if y0 == y1 else Path.from_svg(f"M{x0} {y0}V{y1 - 4}Q{x0} {y1} {x0 + 4} {y1}H{x1}"))
        for one in came:
            x, y = at(one)
            if one in turns and not any(other in turns for other in beyond[one]):
                pen.no_stroke()
                pen.fill(colors.ground)
                pen.rect(x - 4, y - 5, 28, 10)
                pen.stroke(color_of(one, showing))
                pen.stroke_width(1.2)
                pen.circle(x, y, 3.2)
                say(pen, str(turns[one]), x + 7, y + 4.3, colors.cream, NOTE)
            else:
                pen.no_stroke()
                pen.fill(color_of(one, showing) if one in turns else colors.way if one in way else "#4a4434")
                pen.circle(x, y, 1.8)
        for root in {before for before in came.values() if before not in came}:
            pen.no_stroke()
            pen.fill(colors.cream)
            pen.circle(*at(root), 3)

    return figure(number_of, "Given back from the tips", f"only a tip can go, for {showing.price} gold; its number is its turn", BACK, colors,
                  canvas(leaving, position="absolute", inset=0),
                  count=computed(lambda: f"{len(order())} points, {number(len(order()) * showing.price)} gold"))
