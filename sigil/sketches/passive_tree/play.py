"""The round: a build gone for goal by goal and paid for a point at a time, an attribute chosen on the way, and all given back.

What is gone for, which skills the way takes and when each is paid for all follow from the gate it begins at and the build.
"""

from bisect import bisect_right
from typing import NamedTuple

from .tree import (
    ATTRIBUTE,
    CENTRE,
    GATES,
    GREATER,
    JOINED,
    LESSER,
    NAMED,
    PILLAR,
    SETTING,
    SKILLS,
    SUBJECTS,
    nearest_way,
    spread,
)

HANDS = ("common", "calling", "first", "second")
KINDS = {"setting": (SETTING,), "pillar": (PILLAR,), "named": (NAMED, GREATER)}
CALLED = {skill.name: one for one, skill in enumerate(SKILLS) if skill.kind in (NAMED, PILLAR, GREATER)}


class Aim(NamedTuple):
    begins: float
    goal: int
    way: list
    hand: str


class Play:
    """Who holds each skill that is taken, when it was taken, chosen and given back, and what was aimed at and when.

    ``build`` is what is gone for and whose points pay. What is gone for is the name of a skill; or a subject, ``"named"``,
    ``"setting"`` or ``"pillar"``, for the nearest of those that is not yet taken, nearest by the points it costs. Of those the skills are
    taken first that ``at_home`` says yes to, such as the ones that are in view."""

    def __init__(self, hour, build, aim, at_home, *, begins, look, pace, asks, hold, back):
        time = begins
        self.gate, self.at_home = GATES[hour % len(GATES)], at_home
        self.hands = {self.gate: "common", CENTRE: "calling"}
        self.taken_at, self.given_at, self.asked_at, self.aims = {}, {}, {}, []
        self.asks, last = asks, len(build)
        for place, (wanted, hand) in enumerate([*build, (aim, "common")]):
            if hand not in HANDS:
                raise ValueError(f"{wanted!r} is to be paid for by {hand!r}, which is none of {', '.join(map(repr, HANDS))}")
            roots, closed = self.standing(self.hands, hand)
            goal = self.find(wanted, roots, closed)
            if hand in ("first", "second") and SKILLS[goal].kind in (SETTING, PILLAR):
                raise ValueError(f"{SKILLS[goal].name!r} is a setting or a pillar, which belongs to both sets of weapons: pay for it with 'common'")
            way = nearest_way(roots, goal, closed)
            if not way:
                raise ValueError(f"no way leads to {SKILLS[goal].name!r} with the points of {hand!r}")
            self.aims.append(Aim(time, goal, way, hand))
            time += hold if place == last else look
            for one in way[1:]:
                self.hands[one] = hand
                self.taken_at[one] = time
                time += pace
                if SKILLS[one].kind == ATTRIBUTE:
                    # The first choice is made slowly, and those after it by one who has made up his mind.
                    self.asked_at[one] = time
                    time += asks if len(self.asked_at) == 1 else asks * 0.22
            time += pace
        self.all_taken = time
        time += 1.6
        for one in reversed(self.taken_at):
            self.given_at[one] = time
            time += back
        self.applied = time + 0.7
        self.round = self.applied + 1.2
        self.changes = sorted({0.0, *self.taken_at.values(), *self.given_at.values(), self.applied, *(aim.begins for aim in self.aims),
                               *(took + 0.65 for took in self.taken_at.values()),
                               *(asked + self.asking(one) for one, asked in self.asked_at.items())})
        self.chosen = self.choices()

    def standing(self, taken, hand):
        """From which of the skills that are taken a point of ``hand`` may go on, and which it may not go through. A set of
        its own grows from what is common, and nothing grows from it but itself; what another purse has paid for is no way
        through."""
        roots = [one for one in taken if self.hands[one] == hand or (self.hands[one] == "common" and hand in ("first", "second"))]
        return roots, set(taken) - set(roots)

    def way_to(self, taken, one):
        """The nearest way to a skill that a pointer is on, and whose points go it: the way that is drawn, that its card counts,
        and that the search is shown finding. The points are those that serve both sets, or where no way of theirs leads, since
        it is a set's own skills that stand before it, those of that set. The calling's skills are asked for with its own."""
        if one not in taken:
            for hand in ("calling",) if SKILLS[one].kind >= LESSER else ("common", "first", "second"):
                roots, closed = self.standing(taken, hand)
                if way := nearest_way(roots, one, closed):
                    return way, hand
        return [], None

    def find(self, wanted, roots, closed):
        """The skill that is gone for, by its name or as the nearest of a subject or a kind."""
        if wanted in CALLED:
            return CALLED[wanted]
        if wanted not in SUBJECTS and wanted not in KINDS:
            raise ValueError(f"{wanted!r} is no skill's name, no subject and none of {', '.join(map(repr, KINDS))}; "
                             f"the subjects are {', '.join(SUBJECTS)}")
        kinds = KINDS.get(wanted, KINDS["named"])
        subjects = {SKILLS[one].subject for one in self.hands}
        _, far = spread(roots, closed=closed)
        # Those at home go before the rest, and for any named skill a subject it has none of yet.
        for at_home, fresh in ((True, True), (True, False), (False, False)):
            for one in far:
                skill = SKILLS[one]
                if one in self.hands or skill.kind not in kinds or wanted in SUBJECTS and skill.subject != wanted:
                    continue
                if at_home and skill.kind != GREATER and not self.at_home(skill):
                    continue
                if not (fresh and wanted == "named" and skill.subject in subjects):
                    return one
        raise ValueError(f"no {wanted!r} is left that can be come to")

    def choices(self):
        """Which attribute each skill of them is made: that of the set it is for, or the two of this country in turn."""
        hour = GATES.index(self.gate)
        turn = [("intelligence", "strength"), ("dexterity", "intelligence"), ("dexterity", "intelligence"),
                ("dexterity", "strength"), ("strength", "dexterity"), ("strength", "intelligence")][hour]
        return {one: {"first": "strength", "second": "dexterity"}.get(self.hands[one], turn[place % 2])
                for place, one in enumerate(self.asked_at)}

    def asking(self, one):
        """How long the choice of an attribute stays open."""
        return self.asks if one == next(iter(self.asked_at)) else self.asks * 0.22

    def taken(self, time):
        """How long each skill that is taken has been so."""
        return {one: time - self.taken_at.get(one, -9) for one in self.hands
                if self.taken_at.get(one, -9) <= time < self.given_at.get(one, self.round + 9)}

    def settled(self, time):
        """What has been chosen by now, by skill."""
        return {one: self.chosen[one] for one, asked in self.asked_at.items() if asked + self.asking(one) <= time < self.given_at[one]}

    def open(self, time):
        """The attribute skill whose choice is open, and for what share of its time it has been, or none."""
        return next(((one, (time - asked) / self.asking(one)) for one, asked in self.asked_at.items() if 0 <= time - asked < self.asking(one)), None)

    def aim(self, time):
        """What is gone for just now, until a little after it is taken."""
        aim = next((aim for aim in reversed(self.aims) if aim.begins <= time), None)
        return aim if aim and (aim is not self.aims[-1] or time < self.taken_at[aim.goal] + 1.2) else None

    def last(self, time):
        """What was gone for last, whether or not it is taken by now; before anything is, what will be first."""
        return next((aim for aim in reversed(self.aims) if aim.begins <= time), self.aims[0])

    def way(self, time, now, hovered=None):
        """The way that is looked at, from a skill that is taken to the one the pointer is on."""
        if hovered is not None:
            return self.way_to(now, hovered)[0]
        aim = self.aim(time)
        return aim.way if aim and aim.goal not in now else []

    def moment(self, time):
        """The time as far as the tree is concerned, which stands while nothing on it changes of itself."""
        time %= self.round
        if self.open(time) or any(0 <= time - at < 0.65 for at in self.taken_at.values()):
            return time
        return self.changes[bisect_right(self.changes, time) - 1]

    def next_to(self, now, left):
        """The skills that the next point may be spent on: whatever is joined to what the same purse has paid for, of the
        purses that have a point ``left``."""
        return {beside for one in now if left.get(self.hands[one], 0) > 0 for beside in JOINED[one] if beside not in now and beside not in GATES}
