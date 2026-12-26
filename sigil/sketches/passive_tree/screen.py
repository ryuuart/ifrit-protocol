"""The screen itself: what piece of the tree it looks at, the tree as it stands with nothing taken, and all that is lit on it."""

from functools import cache, cached_property
from itertools import pairwise
from math import cos, dist, sin, tau

import numpy as np
from sigil import Gradient, Graphics, Path, paths
from sigil.color import mix, with_alpha
from sigil.motion import clamp

from .medallion import SEEN, THROUGH, gate, medallion
from .metal import FRAMES, lit, reach_of, relief, struck
from .page import SCREEN
from .pictures import emblem, put, seen_of
from .tree import (
    ATTRIBUTE,
    GATE,
    JOINED,
    LINES,
    MAIN,
    MARK,
    SETTING,
    SKILLS,
    SMALL,
    SUBJECTS,
    TREE,
)

WIDTH, HEIGHT = round(SCREEN.width), round(SCREEN.height)
LEAST, MOST = 0.11, 0.22  # the scales between which a goal is in view with its way, and the frames can be told apart
FARTHEST = max(float(np.hypot(*SKILLS[one].at)) for one in MAIN) + 130


class View:
    """A piece of the tree seen through a room: a scale in pixels to a unit, and the place of the tree in the middle of it."""

    def __init__(self, scale, middle, width=WIDTH, height=HEIGHT):
        self.scale, self.middle, self.width, self.height = scale, middle, width, height

    def to_page(self, point):
        return (point[0] - self.middle[0]) * self.scale + self.width / 2, (point[1] - self.middle[1]) * self.scale + self.height / 2

    def into(self, pen):
        pen.translate(*self.to_page((0, 0)))
        pen.scale(self.scale)

    def shows(self, point, margin=0):
        x, y = self.to_page(point)
        return -margin < x < self.width + margin and -margin < y < self.height + margin

    def moved_to(self, point, plates):
        """The view moved as little as puts a place well inside of it and below any plate that lies over it."""
        x, y = self.to_page(point)
        within, below = clamp(x, 70, self.width - 120), clamp(y, 70, self.height - 90)
        for left, top, wide, tall in plates:
            if left - 40 < within < left + wide + 40:
                below = max(below, top + tall + 60)
        return View(self.scale, (self.middle[0] + (x - within) / self.scale, self.middle[1] + (y - below) / self.scale), self.width, self.height)


def view_of(hour, scale):
    """What the screen looks at: on from the middle of the tree toward the gate the build begins at. To either side it goes as
    far as leaves the whole medallion in view, and for a gate straight up or down far enough to have half of it."""
    if not LEAST <= scale <= MOST:
        raise ValueError(f"SCALE is {scale}, and is to be from {LEAST} to {MOST}: beyond that the way to a goal is out of view or its frame is too small to read")
    turn = tau * hour / 6
    side = 1 if sin(turn) > 0.1 else -1 if sin(turn) < -0.1 else 0
    return View(scale, (side * max(WIDTH / scale / 2 - 2140, 0), -cos(turn) ** 5 * (HEIGHT / scale / 2 - 100)))


FAR = min(WIDTH, HEIGHT) / 2 / FARTHEST


def drawn_back(home, share):
    """The view on its way from where it rests to one of the whole tree: each part of the way takes as much off its scale."""
    scale = home.scale * (FAR / home.scale) ** share
    still = (1 / scale - 1 / FAR) / (1 / home.scale - 1 / FAR)
    return View(scale, tuple(part * still for part in home.middle))


def by_look(skills, awake, chosen=None):
    """The places of skills by what is seen in their wells, so that each look is drawn once for all that have it."""
    looks = {}
    for one in skills:
        looks.setdefault((SKILLS[one].kind, seen_of(SKILLS[one], awake, (chosen or {}).get(one))), []).append(SKILLS[one].at)
    return looks


@cache
def beyond_wells(place):
    """Where the picture behind a cluster may be seen when it is lit: anywhere but on the skills that stand on it."""
    x, y, size, *_ = TREE["pictures"][place]
    seen = Path.rect(-9e4, -9e4, 18e4, 18e4)
    wells = [Path.circle(*skill.at, FRAMES[skill.kind][0] + 14) for skill in SKILLS if dist(skill.at, (x, y)) < 0.75 * size + 80]
    return paths.subtract(seen, *wells)


@cache
def reached(one, reach):
    """How far a stone reaches, as a line that goes under every skill it meets."""
    x, y = SKILLS[one].at
    pieces, at_edge = [], [skill for skill in SKILLS if abs(dist(skill.at, (x, y)) - reach) < 140]
    clear = lambda px, py: all(dist(skill.at, (px, py)) > reach_of(skill.kind) + 4 for skill in at_edge)
    run = []
    for at in range(721):
        px, py = x + reach * sin(tau * at / 720), y - reach * cos(tau * at / 720)
        if clear(px, py):
            run.append((px, py))
        elif run:
            pieces, run = [*pieces, run], []
    return [Path.polygon(points, closed=False) for points in (*pieces, run) if len(points) > 1]


class Screen:
    """The tree in its light. ``hour`` is the gate whose tree this is, and ``reach`` how far a stone goes from its setting."""

    def __init__(self, home, hour, play, colors, hands, reach, next_color):
        self.home, self.hour, self.play, self.colors, self.hands, self.reach = home, hour, play, colors, hands, reach
        self.next_color = next_color
        self.visible = [one for one, skill in enumerate(SKILLS) if home.shows(skill.at, 20)]
        self.behind = [(place, picture) for place, picture in enumerate(TREE["pictures"]) if home.shows(picture[:2], picture[2] * home.scale)]
        lines = [line for line in LINES if home.shows(line.start, 160) or home.shows(line.end, 160)]
        self.cold, self.stands = self.chart(home, self.visible, lines, self.behind)
        self.leaning = relief(self.stands)
        self.dress, self.glow = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.far = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)

    @cached_property
    def far_lines(self):
        """The lines alone, as wide as they are to be from far off, where at their own width they would be lost."""
        pen = Graphics(0, 0)
        pen.no_fill()
        pen.stroke(mix(self.colors.line, self.colors.cream, 0.12))
        pen.stroke_width(24)
        for line in LINES:
            if line not in THROUGH:
                pen.path(line.path)
        return pen

    # The tree as it is with nothing taken.

    def cold_line(self, pen, line):
        pen.no_fill()
        for paint, width in ((self.colors.ground, 24), (self.colors.line, 9)):
            pen.stroke(paint)
            pen.stroke_width(width)
            pen.path(line.path)

    def chart(self, view, skills, lines, behind):
        """What of the tree is given, untaken: its colours, and how high it stands."""
        cold, stands = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        for pen, color in (cold, self.colors.ground), (stands, "#000000"):
            pen.no_stroke()
            pen.fill(color)
            pen.rect(0, 0, WIDTH, HEIGHT)
            view.into(pen)
        for _, (x, y, size, name, *_) in behind:
            with cold.state():
                cold.translate(x, y)
                emblem(cold, name, size, "#8f9db84a", 0.9, "#8f9db809")
        medallion(cold, stands, self.hour, lambda line: self.cold_line(cold, line))
        for line in lines:
            if line not in THROUGH:
                self.cold_line(cold, line)
        for (kind, seen), places in by_look(skills, False).items():
            cold.instances(struck(kind, "flat"), places, tint=[self.colors.iron] * len(places))
            put(cold, seen, kind, places)
            stands.instances(struck(kind, "flat"), places, tint=["#000000"] * len(places))
            stands.instances(struck(kind, "raised"), places)
        return cold, stands

    @cached_property
    def whole(self):
        """All of the tree as it stands, in its own units, for the view to be drawn back over."""
        return self.chart(View(1, (0, 0), 0, 0), range(len(SKILLS)), LINES, list(enumerate(TREE["pictures"])))

    # What is lit on it.

    def light_lines(self, lines, color):
        def lay(of):
            for line in of:
                self.dress.no_fill()
                self.dress.stroke([(mix(color, "#ffffff", 0.3), 5 * self.wider), (color, 12 * self.wider)])
                self.dress.path(line.path)
                self.glow.no_fill()
                self.glow.stroke(with_alpha(color, 0.85))
                self.glow.stroke_width(20 * self.wider)
                self.glow.path(line.path)

        lines = set(lines)
        lay(lines - THROUGH)
        if through := lines & THROUGH:
            with self.dress.layer(clip=SEEN), self.glow.layer(clip=SEEN):
                lay(through)

    def light_skills(self, skills, color, chosen=None, taken=True, strength=0.55):
        # A setting that is only looked at has no stone in it yet.
        bare = [one for one in skills if SKILLS[one].kind == SETTING and not taken]
        looks = [*by_look([one for one in skills if one not in bare], True, chosen).items(), *by_look(bare, False).items()]
        for (kind, seen), places in looks:
            self.dress.instances(struck(kind, "flat"), places, tint=[color] * len(places))
            put(self.dress, seen, kind, places)
            self.glow.instances(struck(kind, "bare"), places, tint=[with_alpha(color, strength)] * len(places))

    def light_picture(self, place, behind, now):
        """The picture behind a cluster, its light coming from the named skill of it that was taken last."""
        x, y, size, name, subject, named = behind
        ages = {one: now[one] for one in named if one in now}
        if not ages:
            return
        latest = min(ages, key=ages.get)
        rises = min(ages[latest] / 0.6, 1)
        hue = mix(SUBJECTS[subject]["hue"], self.hands[self.play.hands[latest]], 0.22)
        across, down = ((to - from_) / size * 100 for to, from_ in zip(SKILLS[latest].at, (x, y)))
        for pen, bright, weight, ground in (self.dress, 0.88, 1.1, 0.26), (self.glow, 0.34, 2.2, 0.09):
            with pen.state(), pen.layer(clip=beyond_wells(place)):
                pen.translate(x, y)
                line, fill = (Gradient.radial(across, down, reach, [(with_alpha(hue, alpha * rises), 0), (with_alpha(hue, alpha * rises * far), 1)])
                              for reach, alpha, far in ((110, bright, 0.5), (95, ground, 0.14)))
                emblem(pen, name, size, line, weight, fill)

    def light(self, time, left, hovered=None):
        """Everything on the tree that is not as it was made: what is taken, what may be next, what is looked at."""
        play, dress, glow, taken = self.play, self.dress, self.glow, self.colors.taken
        now, settled = play.taken(time), play.settled(time)
        for place, behind in self.behind:
            self.light_picture(place, behind, now)
        # The gate of the beginning whose tree this is stands gilt.
        for pen, color in (dress, with_alpha(taken, 0.42)), (glow, with_alpha(taken, 0.22)):
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(34)
            pen.path(gate(self.hour))
        fed = set()
        for one in now:
            if SKILLS[one].kind == SETTING:
                fed |= {other for other in now if SKILLS[other].kind == SMALL and dist(SKILLS[other].at, SKILLS[one].at) <= self.reach}
                dress.no_fill()
                dress.stroke("#5fd39b58")
                dress.stroke_width(1.3 / self.home.scale)
                for piece in reached(one, self.reach):
                    dress.path(piece)
        way = play.way(time, now, hovered)
        nearby = [one for one in play.next_to(now, left) if one not in way and self.home.shows(SKILLS[one].at, 20)]
        for (kind, seen), places in by_look(nearby, False).items():
            dress.instances(struck(kind, "flat"), places, tint=[self.next_color] * len(places))
            put(dress, seen, kind, places)
        worn = {}
        for one in now:
            worn.setdefault(self.hands[play.hands[one]], []).append(one)
        for color, mine in worn.items():
            # A line is of the set that its further end is of, so the way out of the common trunk is the set's already.
            self.light_lines([line for one in mine for other, line in JOINED[one].items()
                              if other in now and self.hands[play.hands[other]] in (color, taken)], color)
        self.light_lines([JOINED[one][other] for one, other in pairwise(way) if other not in now], self.colors.way)
        for color, mine in worn.items():
            self.light_skills([one for one in mine if one not in fed], color, settled)
            # What the stone gives to is a little brighter for it.
            self.light_skills([one for one in mine if one in fed], mix(color, "#ffffff", 0.42), settled, strength=0.95)
        self.light_skills([one for one in way if one not in now], self.colors.way, taken=False)
        # A point that has just been spent flares at its frame.
        for one, age in now.items():
            if 0 <= age < 0.5 and one in play.taken_at:
                glow.no_fill()
                glow.stroke(with_alpha("#fff2cf", (1 - age / 0.5) ** 2))
                glow.stroke_width(40)
                glow.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + 10 + 60 * age)

    def shown(self, view, time, left, hovered=None):
        """The picture of the tree at a time, from where the screen rests or, while it is drawn back, from further off."""
        # How far back the view is, from none to all, and how much wider what is lit is drawn for it.
        away = 0.0 if view is self.home else clamp((1 / view.scale - 1 / self.home.scale) / (1 / FAR - 1 / self.home.scale), 0, 1)
        self.wider = 1 + 2 * away
        for pen in (self.dress, self.glow):
            pen.clear()
        with self.dress.state(), self.glow.state():
            view.into(self.dress)
            view.into(self.glow)
            self.light(time, left, hovered)
        if view is self.home:
            return lit(self.cold, self.leaning, self.stands, self.dress, self.glow, (WIDTH, HEIGHT))
        for pen, drawn, color in zip(self.far, self.whole, (self.colors.ground, "#000000")):
            pen.clear()
            with pen.state():
                pen.no_stroke()
                pen.fill(color)
                pen.rect(0, 0, WIDTH, HEIGHT)
                view.into(pen)
                if pen is self.far[0]:
                    with pen.layer(opacity=away):
                        pen.draw(self.far_lines)
                pen.draw(drawn)
        cold, stands = self.far
        return lit(cold, relief(stands), stands, self.dress, self.glow, (WIDTH, HEIGHT))


def rings(pen, view, found, color):
    """A soft white ring at the frame of each skill that the search finds, which does not grow finer than the eye can see."""
    view.into(pen)
    more = max(1, 0.085 / view.scale)
    pen.no_fill()
    pen.stroke([(with_alpha(color, alpha), width * more) for alpha, width in ((0.95, 4), (0.2, 13), (0.1, 24), (0.06, 38), (0.03, 54))])
    for one in found:
        if view.shows(SKILLS[one].at, 20):
            pen.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + (24 if SKILLS[one].kind in (SMALL, ATTRIBUTE) else 36))


def says(skill, word):
    """Whether a word is in the name of a skill or on its card."""
    return bool(word) and word.lower() in " ".join((skill.name, *skill.lines)).replace("[", "").replace("]", "").lower()


def found_by(word):
    return [one for one in MAIN if SKILLS[one].kind not in (GATE, MARK) and says(SKILLS[one], word)]
