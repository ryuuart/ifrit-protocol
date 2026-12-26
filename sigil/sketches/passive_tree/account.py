"""The build point by point: each skill in the order it is paid for, what was gone for, and what the points have come to."""

import re
from collections import defaultdict

from sigil.color import mix, with_alpha
from sigil.elements import box, canvas, row, text
from sigil.signals import computed

from .metal import struck
from .page import COLUMN, GUTTER, NOTE, WORDS, Bench, cells, figure, say, within
from .pictures import put, seen_of
from .tree import ATTRIBUTE, SETTING, SKILLS

ROOM = cells(0, 7, 6)
RANGE = COLUMN + GUTTER  # where the row of points begins, on the second column of the page
SHOWN, ROW, SCALE = 5, 19, 0.2


def gains_of(play, said_on):
    """Every kind of gain in the build, by its words with the number left out: what each point adds to it, and whose points."""
    gains = defaultdict(list)
    for at, one in enumerate(play.taken_at):
        for line in said_on(one, True, play.chosen)[1]:
            if SKILLS[one].kind != SETTING and (found := re.search(r"\d+", line)):
                gains[line[:found.start()], line[found.end():]].append((at, int(found.group())))
    return sorted(gains.items(), key=lambda gain: -len(gain[1]))


def account(number_of, showing, said_on):
    colors, play, (width, height) = showing.colors, showing.play, within(ROOM, beside=True)
    points = list(play.taken_at)
    pitch = (width - RANGE - 14) / len(points)  # the last may be a pillar, which is wider than its place
    x_of = lambda at: RANGE + (at + 0.5) * pitch
    goals = {aim.goal: aim for aim in play.aims}
    gains = gains_of(play, said_on)
    band, names, sums = 46, 54, height - SHOWN * ROW

    # Which of the points are paid, and which are looked at; the row is struck again only when that is another.
    standing = computed(lambda: (frozenset(one for one in points if one in showing.now()), frozenset(showing.way()), tuple(showing.play.settled(showing.moment()))))

    def counts(at):
        """Whether a point gives what it is said to: it is paid for, and if it is an attribute it has been chosen which."""
        one, (paid, _, settled) = points[at], standing()
        return one in paid and (SKILLS[one].kind != ATTRIBUTE or one in settled)

    def totals(added, standing_only=False):
        """What each point brings its gain to, and whose: with one set of weapons, what is common and what is of that set alone.
        The two sets are never carried at once, so they are never added to one another."""
        sums, runs = {"common": 0, "first": 0, "second": 0}, []
        for at, gain in added:
            if standing_only and not counts(at):
                continue
            hand = play.hands[points[at]]
            hand = hand if hand in ("first", "second") else "common"
            sums[hand] += gain
            runs.append((at, hand, sums["common"] + (sums[hand] if hand != "common" else 0)))
        return runs if not standing_only else sums

    def row_of_points():
        paid, way, settled = standing()
        bench = Bench(width - RANGE, band)
        looks = defaultdict(list)
        for at, one in enumerate(points):
            skill = SKILLS[one]
            state = "paid" if one in paid else "way" if one in way else "to come"
            bare = state != "paid" and skill.kind in (ATTRIBUTE, SETTING)
            chosen = play.chosen.get(one) if one in settled else None
            looks[skill.kind, state, showing.hands[play.hands[one]], seen_of(skill, state != "to come" and not (bare and skill.kind == SETTING), chosen)].append(
                (x_of(at) - RANGE, band / 2))
        for (kind, state, hand, seen), places in looks.items():
            color = {"paid": hand, "way": colors.way}.get(state)
            for place in places:
                with bench.at(*place, SCALE) as (cold, stands, dress, glow):
                    cold.instances(struck(kind, "flat"), [(0, 0)], tint=[colors.iron])
                    stands.draw(struck(kind, "raised"))
                    if color:
                        dress.instances(struck(kind, "flat"), [(0, 0)], tint=[color])
                        glow.instances(struck(kind, "bare"), [(0, 0)], tint=[with_alpha(color, 0.22)])
                    put(dress if color else cold, seen, kind, [(0, 0)])
        return bench.shown()

    def written(pen):
        paid, way, _ = standing()
        # Now lies between what is paid and what is not.
        now_at = RANGE + len(paid) * pitch
        # What was gone for, at the point that came to it, on two lines so that no two names meet.
        ends = [-99.0, -99.0]
        for at, one in enumerate(points):
            if one not in goals:
                continue
            color = showing.hands[play.hands[one]] if one in paid else colors.way if one in way else "#6f6654"
            name = SKILLS[one].name
            wide = pen.text_layout(name, font_size=NOTE).width
            right = min(x_of(at) + wide / 2, width)
            line = 0 if right - wide > ends[0] + 10 else 1
            ends[line] = right
            pen.stroke(with_alpha(color, 0.6))
            pen.stroke_width(1)
            pen.line(x_of(at), band - 1, x_of(at), names + 14 * line - 1)
            say(pen, name, right, names + 9 + 14 * line, mix(color, colors.cream, 0.35) if one in paid or one in way else color, NOTE, "right")
        for down, (_, added) in enumerate(gains[:SHOWN]):
            foot = sums + (down + 1) * ROW - 3
            pen.stroke("#2a251b")
            pen.stroke_width(1)
            pen.line(0, foot + 2.5, width, foot + 2.5)
            runs = totals(added)
            most = max(total for _, _, total in runs)
            shared = [at for at, hand, _ in runs if hand == "common"]
            for at, hand, total in runs:
                # What is common holds on to the next that adds to it; what is of one set of weapons is told at its own point alone.
                next_at = next((later for later in shared if later > at), len(points)) if hand == "common" else at + 1
                mine, color = counts(at), {"first": colors.first, "second": colors.second}.get(hand, colors.gives)
                left, right, tall = RANGE + at * pitch, RANGE + next_at * pitch, 1.5 + 4 * total / most
                end = min(right, now_at) if mine else left
                pen.no_stroke()
                pen.fill(with_alpha(color, 0.13))
                pen.rect(end, foot + 2 - tall, right - end, tall)
                pen.fill(with_alpha(color, 0.55))
                pen.rect(left, foot + 2 - tall, end - left, tall)
                say(pen, str(total), left + 5, foot - tall, color if mine else "#6f6654", NOTE)
        x = now_at
        pen.no_stroke()
        pen.fill(colors.cream)
        # It leaves the names between them whole.
        pen.rect(x - 0.7, 0, 1.4, band)
        pen.rect(x - 0.7, sums, 1.4, height - sums)
        pen.polygon([(x - 5, -2), (x + 5, -2), (x, 6)])

    def total_of(gain):
        (before, after), added = gain
        so_far = computed(lambda: totals(added, True))
        plain = lambda words: words.replace("[", "").replace("]", "")
        # With each set of weapons it comes to more by what that set alone has, and that stands after it in the colour of the set.
        with_set = lambda hand: text(computed(lambda: f"\u2003{so_far()['common'] + so_far()[hand]}" if so_far()[hand] else ""), color=getattr(colors, hand))
        return row(text(computed(lambda: f"{plain(before)}{so_far()['common']}{plain(after)}"), color=colors.gives), with_set("first"), with_set("second"),
                   font_size=WORDS, height=ROW, line_height=1.35)

    bought = computed(lambda: sum(any(counts(at) for at, _ in added) for _, added in gains))
    return figure(
        number_of, "The build, point by point", "each skill in the order it is paid for, and what the points have come to, in red and green with that set of weapons; then all of it is given back from the right",
        ROOM, colors,
        box(position="absolute", left=RANGE, top=0, width=width - RANGE, height=band, background=computed(row_of_points)),
        canvas(written, position="absolute", inset=0),
        text(computed(lambda: f"{len(standing()[0])} paid, {len(points) - len(standing()[0])} to come"), position="absolute", left=0, top=14, font_size=WORDS, color=colors.cream),
        text("what was gone for", position="absolute", left=0, top=names - 1, font_size=NOTE, color=colors.ash),
        box(*[total_of(gain) for gain in gains[:SHOWN]], position="absolute", left=0, top=sums, width=COLUMN),
        count=computed(lambda: f"{bought()} kinds of gain, the {SHOWN} that most points add to are summed"), beside=True)
