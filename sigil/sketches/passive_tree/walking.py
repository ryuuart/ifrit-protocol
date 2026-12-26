"""The two ways through the tree: how the nearest one to a skill is searched for, on a map of what lies about it, and in what
order all that is taken can be given back."""

from collections import Counter, defaultdict
from functools import cache, partial
from math import hypot, inf

from sigil import Path
from sigil.color import mix
from sigil.elements import canvas
from sigil.motion import clamp
from sigil.signals import computed

from .medallion import INNER, OUTER
from .page import NOTE, WORDS, cells, figure, number, points, say, within
from .tree import GATE, JOINED, LESSER, LINES, SKILLS, spread

SEARCH, BACK = cells(5, 0, 1, 4), cells(5, 4, 1, 3)
MAP = 236  # how tall the map is, over the bars
NEAREST, FARTHEST = 0.05, 0.16  # the scales between which a map is drawn, in pixels to a unit
SPREADS = 1.6  # seconds that a search is seen to take, or about a third of the time that its goal is looked at where that is less


class Asking:
    """One search, outward from all that is ``taken`` and that the points of ``hand`` may go on from, a point at a time, until
    the skill that is asked for is come to and with it all that is as near."""

    def __init__(self, play, taken, goal, hand):
        roots, closed = play.standing(taken, hand)
        came, self.far = spread(roots, goal, closed)
        self.way = [goal] if goal in came else []
        while self.way and came[self.way[-1]] is not None:
            self.way.append(came[self.way[-1]])
        self.way.reverse()
        self.steps = Counter(self.far.values())
        self.off = len(self.way) - 1
        # Its map is as large as has all of the way in it, with room about that for what else was asked.
        width = SEARCH.width
        xs, ys = zip(*(SKILLS[one].at for one in self.way))
        self.scale = clamp(min((width - 70) / max(max(xs) - min(xs), 1), (MAP - 64) / max(max(ys) - min(ys), 1)), NEAREST, FARTHEST)
        self.origin = width / 2 - (max(xs) + min(xs)) / 2 * self.scale, MAP / 2 - (max(ys) + min(ys)) / 2 * self.scale
        inside = lambda at: all(-30 < part < most + 30 for part, most in zip(self.on_map(at), (width, MAP)))
        self.inside = {one for one, skill in enumerate(SKILLS) if (skill.kind >= LESSER) == (SKILLS[goal].kind >= LESSER) and inside(skill.at)}
        self.lines = [line for line in LINES if line.ends[0] in self.inside or line.ends[1] in self.inside]

    def on_map(self, at):
        return tuple(part * self.scale + start for part, start in zip(at, self.origin))


def color_of(one, showing):
    return showing.hands[showing.play.hands[one]]


def beside_the_way(places):
    """Where each number of a way is written: on its own skill where there is room, or else beside that, clear of the rest."""
    written = []

    def crowding(spot, at):
        (px, py), (x, y) = spot, places[at]
        near = [hypot(px - ox, py - oy) for ox, oy in written]
        others = [hypot(px - ox, py - oy) for other, (ox, oy) in enumerate(places) if other != at]
        return 40 * sum(max(0, 21 - away) for away in near) + 6 * sum(max(0, 17 - away) for away in others) + hypot(px - x, py - y) \
            + (0 if 11 < px < SEARCH.width - 11 and 11 < py < MAP - 11 else 900)

    for at, (x, y) in enumerate(places):
        spots = [(x, y), *((x + away * ox, y + away * oy) for away in (17, 24) for ox, oy in
                           ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)))]
        written.append(min(spots, key=partial(crowding, at=at)))
    return written


def searched(number_of, showing):
    colors, play, (width, height) = showing.colors, showing.play, within(SEARCH)
    search_of = cache(lambda at, goal, hand: Asking(play, play.taken(at + 0.001), goal, hand))

    def asked():
        """The search in hand, and how many points off it has come to: that for a skill under a real pointer, or the one the round
        made last, which stays until the next begins."""
        seconds, over = showing.seconds(), showing.hovered()
        if over is not None:
            taken_at = max((at for at in play.changes if at <= seconds), default=0)
            _, hand = play.way_to(play.taken(taken_at + 0.001), over)
            if hand:
                search = search_of(taken_at, over, hand)
                return search, search.off
        aim = play.last(seconds)
        search = search_of(aim.begins, aim.goal, aim.hand)
        until = play.taken_at[aim.way[1]]
        gone = clamp((seconds - aim.begins) / min(SPREADS, max(0.35 * (until - aim.begins), 0.05)), 0, 1)
        return search, max(1, min(int(gone * search.off + 1.001), search.off))

    asked = computed(asked)

    def shade(steps, off):
        """The way's own colour, darker the further out."""
        return mix(colors.way, colors.ground, 0.25 + 0.5 * clamp((steps - 1) / max(off, 1), 0, 1))

    def spreading(pen):
        search, front = asked()
        now, scale, off = showing.now(), search.scale, search.off
        with pen.state(), pen.layer(clip=Path.rect(0, 0, width, MAP)):
            pen.translate(*search.origin)
            pen.scale(scale)
            pen.no_fill()
            pen.stroke("#2c2619")
            pen.stroke_width(OUTER - INNER)
            pen.circle(0, 0, (OUTER + INNER) / 2)
            pen.stroke("#38332a")
            pen.stroke_width(1 / scale)
            for line in search.lines:
                pen.path(line.path)
            reached = {one: steps for one, steps in search.far.items() if 0 < steps <= front and one not in now and one in search.inside}
            pen.stroke_width(1.5 / scale)
            for one, steps in reached.items():
                pen.stroke(shade(steps, off))
                for other, line in JOINED[one].items():
                    if search.far.get(other, inf) < steps:
                        pen.path(line.path)
            if front >= off:
                pen.stroke([(colors.way, 3 / scale), (colors.ground, 6 / scale)])
                for one, other in zip(search.way, search.way[1:]):
                    pen.path(JOINED[one][other].path)
            pen.stroke_width(2.4 / scale)
            for one in now:
                for other, line in JOINED[one].items():
                    if other in now and other > one:
                        # The end that is not common says whose the line is.
                        pen.stroke(color_of(max(one, other, key=lambda end: play.hands[end] != "common"), showing))
                        pen.path(line.path)
            pen.no_stroke()
            for one in search.inside:
                steps = reached.get(one)
                pen.fill(color_of(one, showing) if one in now else shade(steps, off) if steps else "#4a4336")
                pen.circle(*SKILLS[one].at, (4 if SKILLS[one].kind == GATE else 2.8 if one in now or steps else 1.8) / scale)
        if front >= off:
            steps = search.way[1:]
            places = [search.on_map(SKILLS[one].at) for one in steps]
            for at, (one, (x, y), (px, py)) in enumerate(zip(steps, places, beside_the_way(places)), 1):
                color = color_of(one, showing) if one in now else colors.way
                pen.no_stroke()
                pen.fill(color)
                pen.circle(x, y, 4)
                pen.stroke(colors.ground)
                pen.stroke_width(1.5)
                pen.circle(px, py, 10.5)
                say(pen, str(at), px, py + 5, "#17120a" if one in now else "#ffffff", NOTE, "center", font_weight=700)

    def counted(pen):
        """How many skills the search came to with each point, as far as it has gone."""
        search, front = asked()
        foot, room, off = pen.height - 20, pen.height - 66, max(search.off, 1)
        step = min(width / off, 60)
        most = max(search.steps[steps] for steps in range(1, off + 1))
        come = sum(search.steps[steps] for steps in range(1, front + 1))
        say(pen, f"{number(come)} skill{'s' * (come != 1)} within {points(front)}", 0, 14, colors.cream, WORDS)
        say(pen, "reached with each point", width, 14, colors.ash, NOTE, "right")
        pen.stroke(colors.faint)
        pen.stroke_width(1)
        pen.line(0, foot + 0.5, width, foot + 0.5)
        for steps in range(1, off + 1):
            x = (steps - 0.5) * step
            say(pen, str(steps), x, pen.height - 4, colors.ash, NOTE, "center")
            if steps <= front:
                many = search.steps[steps]
                tall = many / most * room
                pen.no_stroke()
                pen.fill(shade(steps, off))
                pen.rect(x - 11, foot - tall, 22, tall)
                # Of those that were come to, the one that is on the way stands at the foot, gold once it is paid for.
                if front >= off:
                    pen.fill(color_of(search.way[steps], showing) if search.way[steps] in showing.now() else colors.way)
                    pen.rect(x - 11, foot - 3, 22, 3)
                say(pen, number(many), x, foot - tall - 5, colors.cream, NOTE, "center")

    def heading():
        search, front = asked()
        paid = sum(one in showing.now() for one in search.way[1:])
        return f"{paid} paid, {search.off - paid} to take" if front >= search.off else "asking"

    return figure(number_of, "The nearest way", "outward from all that you have", SEARCH, colors,
                  canvas(spreading, position="absolute", left=0, top=0, width=width, height=MAP),
                  canvas(counted, position="absolute", left=0, top=MAP + 8, width=width, height=height - MAP - 8),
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
    step, apart = (width - 40) / max((off for off, _ in place.values()), default=1), (height - 4) / max(many_lanes, 1)
    at = lambda one: (5 + place[one][0] * step, (place[one][1] + 0.5) * apart)
    # What is taken now in the order it can go: the last first, so that nothing goes that something else stands on.
    order = computed(lambda: [one for one in reversed(play.taken_at) if one in showing.now()])

    def leaving(pen):
        turns, way, many = {one: turn for turn, one in enumerate(order(), 1)}, showing.way(), max(len(order()), 1)

        def branch(ones, weight, color):
            pen.no_fill()
            pen.stroke_width(weight)
            for one in ones:
                (x0, y0), (x1, y1) = at(came[one]), at(one)
                pen.stroke(color(one))
                pen.path(Path.line(x0, y0, x1, y1) if y0 == y1 else Path.from_svg(f"M{x0} {y0}V{y1 - 4}Q{x0} {y1} {x0 + 4} {y1}H{x1}"))

        # What is not taken lies under what is, and the way that is looked at over both. The nearer its turn, the darker it is.
        branch([one for one in came if one not in turns and one not in way], 1, lambda one: "#38332a")
        branch([one for one in came if one in turns], 2, lambda one: mix(color_of(one, showing), "#17130c", 0.6 * (1 - turns[one] / many)))
        branch([one for one in came if one in way and one not in turns], 2, lambda one: colors.way)
        for one in came:
            x, y = at(one)
            if one in turns and not any(other in turns for other in beyond[one]):
                pen.no_stroke()
                pen.fill(colors.ground)
                pen.rect(x - 4, y - 8, 12 + 9 * len(str(turns[one])), 16)
                pen.stroke(color_of(one, showing))
                pen.stroke_width(1.6)
                pen.circle(x, y, 3.8)
                say(pen, str(turns[one]), x + 8, y + 5, colors.cream, NOTE)
            else:
                pen.no_stroke()
                pen.fill(color_of(one, showing) if one in turns else colors.way if one in way else "#4a4434")
                pen.circle(x, y, 2.4)
        for root in {before for before in came.values() if before not in came}:
            pen.no_stroke()
            pen.fill(colors.cream)
            pen.circle(*at(root), 4)

    return figure(number_of, "Given back", "the last paid is the first to go", BACK, colors, canvas(leaving, position="absolute", inset=0),
                  count=computed(lambda: f"{points(len(order()))}, {number(len(order()) * showing.price)} gold"))
