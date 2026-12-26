"""The build point by point: each skill in the order it is paid for, what was gone for, and what the points have come to."""

import re
from collections import Counter, defaultdict
from math import dist

from sigil.color import mix, with_alpha
from sigil.elements import box, canvas, row, span, text
from sigil.signals import computed

from sigil import Path

from .card import plain
from .metal import reach_of, struck
from .page import COLUMN, GUTTER, NOTE, WORDS, Bench, cells, figure, say, within
from .pictures import put, seen_of
from .tree import ATTRIBUTE, GREATER, NAMED, PILLAR, SETTING, SKILLS, SMALL

ROOM = cells(0, 16, 6, 6)
RANGE = COLUMN + GUTTER  # where the row of points begins, on the second column of the page
SHOWN, BAND, NAMES, STRIP = 5, 66, 46, 52  # how many gains are drawn, and how tall the medals, the names and one of the gains are
LISTED, LINE = 4, 20  # the columns that all gains are listed in, and how far apart their lines are


class Gain:
    """One kind of gain of the build, by its words: what each point adds to it, and whose the point is. One that has no number
    in it is had or not."""

    def __init__(self, before, after, counted):
        self.before, self.after, self.counted, self.added = plain(before), plain(after), counted, []

    def says(self, total):
        return f"{self.before}{total}{self.after}" if self.counted else self.before


def gains_of(play, said_on, reach):
    """Every gain of the build, those first that most points add to. A stone adds at its own point to every small skill that is
    in its reach and paid for by then, and each that is paid for later adds what the stone gives at its own."""
    gains, points, stones, small = {}, list(play.taken_at), [], []

    def add(line, at, whose):
        found = re.search(r"\d+", line)
        words = (line[:found.start()], line[found.end():]) if found else (line, "")
        gain = gains.setdefault((*words, bool(found)), Gain(*words, bool(found)))
        hand = play.hands[whose]
        gain.added.append((at, int(found.group()) if found else 1, hand if hand in ("first", "second") else "common"))

    for at, one in enumerate(points):
        lines = said_on(one, True, play.chosen)[1]
        if SKILLS[one].kind == SETTING:
            gives = next(line for line in lines if re.match(r"\d", line))
            stones.append((SKILLS[one].at, gives))
            for other in small:
                if dist(SKILLS[other].at, SKILLS[one].at) <= reach:
                    add(given_by(gives), at, other)
            continue
        for line in lines:
            add(line, at, one)
        if SKILLS[one].kind == SMALL:
            small.append(one)
            for place, gives in stones:
                if dist(SKILLS[one].at, place) <= reach:
                    add(given_by(gives), at, one)
    return sorted(gains.values(), key=lambda gain: -len(gain.added))


def given_by(line):
    """What a stone gives in the words an attribute has, so that the two are added up as one."""
    many, word = re.search(r"\d+", line).group(), re.search(r"\[\w+\]", line).group()
    return f"{word} grows by {many}"


def spaced(points, width):
    """The left edge and the width of each medal's place, by how wide its frame is, at the one scale that fills the row."""
    apart = min(5, width / max(len(points), 1) / 4)
    whole = sum(2 * reach_of(SKILLS[one].kind) for one in points) or 1
    scale = min((width - apart * len(points)) / whole, BAND / 2 / reach_of(PILLAR))
    left, places = 0.0, []
    for one in points:
        wide = 2 * reach_of(SKILLS[one].kind) * scale + apart
        places.append((left, wide))
        left += wide
    return scale, places


def lettered(stems, width):
    """On which of two lines each name is, and where it begins, so that no two meet and the stem of one on the second line
    passes between those on the first. ``stems`` are where each is and how wide."""
    chosen = []

    def fits(one, other):
        (x0, line0, left0, wide0), (x1, line1, left1, wide1) = one, other
        if line0 == line1:
            return left0 + wide0 + 12 < left1 or left1 + wide1 + 12 < left0
        (_, _, left, wide), x = (one, x1) if line0 == 0 else (other, x0)
        return not left - 5 < x < left + wide + 5

    def go(at):
        if at == len(stems):
            return True
        x, wide = stems[at]
        for line in (0, 1):
            for share in (0.5, 0.04, 0.96, 0.27, 0.73):
                one = x, line, min(max(x - share * wide, 0), width - wide), wide
                if all(fits(one, other) for other in chosen):
                    chosen.append(one)
                    if go(at + 1):
                        return True
                    chosen.pop()
        return False

    # Where there is no such way they are laid on the two lines in turn.
    return [one[1:3] for one in chosen] if go(0) else [(at % 2, min(max(x - wide / 2, 0), width - wide)) for at, (x, wide) in enumerate(stems)]


def account(number_of, showing, said_on, reach, pools):
    colors, play, (width, height) = showing.colors, showing.play, within(ROOM, beside=True)
    points = list(play.taken_at)
    long = width - RANGE
    scale, places = spaced(points, long)
    x_of = lambda at: places[at][0] + places[at][1] / 2
    edge = lambda at: places[at][0] if at < len(points) else sum(places[-1]) if places else 0
    goals = {aim.goal: aim for aim in play.aims}
    gains = gains_of(play, said_on, reach)
    summed = [gain for gain in gains if gain.counted][:SHOWN]
    top = BAND + NAMES + 6
    lists = top + SHOWN * STRIP + 20

    # Which of the points are paid, and which are looked at; the row is struck again only when that is another.
    standing = computed(lambda: (frozenset(one for one in points if one in showing.now()), frozenset(showing.way()), tuple(play.settled(showing.moment()))))

    def counts(at):
        """Whether a point gives what it is said to: it is paid for, and if it is an attribute it has been chosen which."""
        one, (paid, _, settled) = points[at], standing()
        return one in paid and (SKILLS[one].kind != ATTRIBUTE or one in settled)

    def runs_of(gain):
        """What each point brings its gain to, and whose: with one set of weapons, what is common and what is of that set alone.
        The two sets are never carried at once, so they are never added to one another."""
        sums, runs = {"common": 0, "first": 0, "second": 0}, []
        for at, more, hand in gain.added:
            sums[hand] += more
            run = at, hand, sums["common"] + (sums[hand] if hand != "common" else 0)
            # What a stone gives to several skills comes all at once.
            runs[-1:] = [run] if runs and runs[-1][:2] == run[:2] else [*runs[-1:], run]
        return runs

    def so_far(gain):
        sums = Counter()
        for at, more, hand in gain.added:
            if counts(at):
                sums[hand] += more
        return sums

    unit = (STRIP - 19) / max((total for gain in summed for _, _, total in runs_of(gain)), default=1)

    def row_of_points():
        paid, way, settled = standing()
        bench = Bench(long, BAND)
        looks = defaultdict(list)
        for at, one in enumerate(points):
            skill = SKILLS[one]
            state = "paid" if one in paid else "way" if one in way else "to come"
            bare = state != "paid" and skill.kind in (ATTRIBUTE, SETTING)
            chosen = play.chosen.get(one) if one in settled else None
            looks[skill.kind, state, showing.hands[play.hands[one]], seen_of(skill, state != "to come" and not (bare and skill.kind == SETTING), chosen)].append(
                (x_of(at), BAND / 2))
        for (kind, state, hand, seen), spots in looks.items():
            color = {"paid": hand, "way": colors.way}.get(state)
            for spot in spots:
                with bench.at(*spot, scale) as (cold, stands, dress, glow):
                    cold.instances(struck(kind, "flat"), [(0, 0)], tint=[colors.iron])
                    stands.draw(struck(kind, "raised"))
                    if color:
                        dress.instances(struck(kind, "flat"), [(0, 0)], tint=[color])
                        glow.instances(struck(kind, "bare"), [(0, 0)], tint=[with_alpha(color, 0.22)])
                    put(dress if color else cold, seen, kind, [(0, 0)])
        return bench.shown()

    named = [at for at, one in enumerate(points) if one in goals]

    def written(pen):
        paid, way, _ = standing()
        pen.translate(RANGE, 0)
        wide = [pen.text_layout(SKILLS[points[at]].name, font_size=NOTE).width for at in named]
        for at, across, (line, left) in zip(named, wide, lettered([(x_of(at), across) for at, across in zip(named, wide)], long)):
            one = points[at]
            color = showing.hands[play.hands[one]] if one in paid else colors.way if one in way else colors.quiet
            foot = BAND + 5 + 20 * line
            pen.stroke(with_alpha(color, 0.7))
            pen.stroke_width(1)
            pen.line(x_of(at), BAND - 2, x_of(at), foot)
            say(pen, SKILLS[one].name, left, foot + 13, mix(color, colors.cream, 0.4) if one in paid or one in way else color, NOTE)
        # Each gain as a line that steps up under the skill that adds to it, all of them on one scale.
        for down, gain in enumerate(summed):
            foot = top + (down + 1) * STRIP - 1
            pen.stroke("#2f2a1f")
            pen.stroke_width(1)
            pen.line(-RANGE, foot + 0.5, long, foot + 0.5)
            runs = runs_of(gain)
            shared = [(at, total) for at, hand, total in runs if hand == "common"]
            held = [(0, foot)]
            for at, total in shared:
                held += [(x_of(at), held[-1][1]), (x_of(at), foot - total * unit)]
            held.append((long, held[-1][1]))
            now_at = edge(len(paid))
            for start, end, color, ground in ((now_at, long, colors.quiet, 0.05), (0, now_at, colors.gives, 0.2)):
                if end <= start:
                    continue
                with pen.layer(clip=Path.rect(start, foot - STRIP, end - start, STRIP + 2)):
                    pen.no_stroke()
                    pen.fill(with_alpha(color, ground))
                    pen.polygon([*held, (long, foot), (0, foot)])
                    pen.no_fill()
                    pen.stroke(color)
                    pen.stroke_width(1.6)
                    pen.path(Path.polygon(held, closed=False))
            before = -99
            for at, hand, total in runs:
                tone = {"first": colors.first, "second": colors.second}.get(hand, colors.gives) if counts(at) else colors.quiet
                high = foot - total * unit
                if hand != "common":
                    # What is of one set of weapons stands on what is common, at its own point alone.
                    base = foot - max((held_total for held_at, held_total in shared if held_at < at), default=0) * unit
                    pen.no_stroke()
                    pen.fill(with_alpha(tone, 0.75))
                    pen.rect(x_of(at) - 5, high, 10, base - high)
                pen.no_stroke()
                pen.fill(tone)
                pen.circle(x_of(at), high, 2.6)
                if x_of(at) - before > 20:
                    say(pen, str(total), x_of(at), high - 5, tone, NOTE, "center")
                    before = x_of(at)
        # Now lies between what is paid and what is not.
        pen.no_stroke()
        pen.fill(colors.cream)
        x = edge(len(paid))
        pen.polygon([(x - 5, -5), (x + 5, -5), (x, 3)])
        pen.rect(x - 0.7, top - 2, 1.4, SHOWN * STRIP + 2)

    def total_of(gain, **style):
        # With each set of weapons it comes to more by what that set alone has, and that stands after it in the colour of the set.
        sums = computed(lambda: so_far(gain))
        had = computed(lambda: any(sums().values()))
        leads = computed(lambda: next((hand for hand in ("common", "first", "second") if sums()[hand]), "common"))
        with_set = lambda hand: span(computed(lambda: f"\u2002{sums()['common'] + sums()[hand]}" if sums()[hand] and gain.counted and leads() != hand else ""), color=getattr(colors, hand))
        tone = computed(lambda: getattr(colors, leads(), colors.gives) if had() else colors.quiet)
        return text([span(computed(lambda: gain.says(sums()[leads()])), color=tone), with_set("first"), with_set("second")],
                    white_space="nowrap", overflow="hidden", text_overflow="ellipsis", max_lines=1, **style)

    kept = {"common": "either set", "first": "weapons I", "second": "weapons II", "calling": "the calling"}
    paid_by = computed(lambda: Counter(play.hands[one] for one in standing()[0]))

    def pair(name, value, color):
        return row(text(name, color=color, flex=1), text(value, color=colors.cream), height=LINE)

    purses = [pair(f"Points for {words}", computed(lambda hand=hand: f"{paid_by()[hand]} of {pools[hand]}"), getattr(colors, hand, colors.taken)) for hand, words in kept.items()]
    grown = {word: [gain for gain in gains if gain.counted and gain.before.lower().startswith(word)] for word in ("strength", "dexterity", "intelligence")}

    def grown_by(word):
        sums = sum((so_far(gain) for gain in grown[word]), Counter())
        each_set = [sums["common"] + sums[hand] for hand in ("first", "second")]
        return f"{each_set[0]}" if each_set[0] == each_set[1] else f"{each_set[0]} or {each_set[1]}"

    attributes = [pair(word.title(), computed(lambda word=word: grown_by(word)), colors.gives) for word in grown]
    owned = [one for one in points if SKILLS[one].kind in (NAMED, GREATER, PILLAR)]
    names = text([span(f"{SKILLS[one].name}{', ' if at < len(owned) - 1 else ''}", color=computed(lambda one=one: showing.hands[play.hands[one]] if one in standing()[0] else colors.quiet))
                  for at, one in enumerate(owned)], font_size=WORDS, line_height=1.27)
    deep = int((height - lists - 24) // LINE)
    listed = gains[:LISTED * deep]
    had = computed(lambda: sum(any(so_far(gain).values()) for gain in gains))
    wide = (width - 2 * RANGE + GUTTER) / LISTED
    head = lambda words: text(words, color=colors.cream, font_size=WORDS, height=24, line_height=1.2, white_space="nowrap")
    return figure(
        number_of, "The build, point by point", "each skill in the order it is paid for, and under it what it adds; then all of it is given back from the right", ROOM, colors,
        box(position="absolute", left=RANGE, top=0, width=long, height=BAND, background=computed(row_of_points)),
        canvas(written, position="absolute", inset=0),
        text(computed(lambda: f"{len(standing()[0])} paid, {len(points) - len(standing()[0])} to come"), position="absolute", left=0, top=BAND / 2 - 12, font_size=WORDS, color=colors.cream),
        text("what was gone for", position="absolute", left=0, top=BAND + 4, font_size=NOTE, color=colors.ash),
        box(*[total_of(gain, height=STRIP, padding=f"{STRIP - 25}px 0 0") for gain in summed], position="absolute", left=0, top=top, width=COLUMN, font_size=WORDS),
        box(head("What is spent, and what it made you"), *purses, *attributes, position="absolute", left=0, top=lists, width=COLUMN, font_size=WORDS),
        box(head(computed(lambda: f"{sum(one in standing()[0] for one in owned)} of {len(owned)} named skills and pillars")), names, position="absolute", left=RANGE, top=lists, width=COLUMN),
        text(computed(lambda: f"{had()} of {len(gains)} gains" + (f", the {len(listed)} that most points add to" if len(listed) < len(gains) else ", those first that most points add to")),
             color=colors.cream, font_size=WORDS, position="absolute", left=2 * RANGE, top=lists),
        *[box(*[total_of(gain, height=LINE) for gain in listed[at * deep:(at + 1) * deep]], position="absolute", left=2 * RANGE + at * wide, top=lists + 24, width=wide - 16, font_size=NOTE)
          for at in range(LISTED)],
        count=f"the {len(summed)} largest of {len(gains)} gains are drawn", beside=True)
