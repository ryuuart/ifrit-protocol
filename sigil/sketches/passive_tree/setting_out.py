"""One cluster of the build set out in four steps, the figures that all clusters are made from, and how this one was hung."""

from collections import Counter
from math import cos, dist, hypot, sin, sqrt, tau

import numpy as np
from sigil.color import mix, with_alpha
from sigil.compositor import shader
from sigil.elements import box, canvas, row, span, text
from sigil.signals import computed

from sigil import Path, shapes

from .grow import FIGURES, laid_out
from .grow import along as places_along
from .metal import FRAMES, reach_of, struck
from .page import COLUMN, GUTTER, NOTE, WORDS, Bench, cells, figure, number, say, within
from .pictures import emblem, put, seen_of
from .screen import beyond_wells
from .striking import HEIGHTS
from .tree import GROUPS, JOINED, MAIN, MAIN_LINES, NAMED, SKILLS, SUBJECTS, TREE

STEPS, FORMS, HANGING = cells(2, 8, 3, 5), cells(1, 13, 2, 3), cells(3, 13, 1, 3)
ORBITS = TREE["orbits"]


class Cluster:
    """A figure as it hangs in the tree: its skills, the lines inside it, and the line it hangs from its road by."""

    def __init__(self, hung):
        self.figure, self.host, self.skills, self.spot, self.tries, self.refused = hung
        mine = set(self.skills)
        self.lines = sorted({line for one in mine for other, line in JOINED[one].items() if other in mine}, key=lambda line: line.ends)
        self.way_in = JOINED[self.skills[0]][self.host]
        self.groups = list(dict.fromkeys(SKILLS[one].group for one in self.skills))
        self.along = [line for line in self.lines if line.middle and line.orbit is None]
        self.between = [line for line in self.lines if line.orbit is not None]
        self.named = [one for one in self.skills if SKILLS[one].kind == NAMED]
        self.picture = next((picture for picture in TREE["pictures"] if mine & set(picture[5])), None)
        self.name = SKILLS[(self.named or self.skills)[0]].name


def set_out_from(play, at_home, view):
    """The cluster that is set out: of those the build goes into and that are in view, or of all where it goes into none, the
    one with most to be seen in it."""
    def worth(cluster):
        orbits = {(SKILLS[one].group, SKILLS[one].orbit) for one in cluster.skills if SKILLS[one].orbit}
        return len({orbit for _, orbit in orbits}) + 2 * len({line.radius for line in cluster.between}) + bool(cluster.picture) \
            - 0.5 * max(len(cluster.groups) - 2, 0)

    built = [Cluster(hung) for hung in TREE["hung"] if any(one in play.taken_at for one in hung[2])]
    near = built or [Cluster(hung) for hung in TREE["hung"] if view.shows(SKILLS[hung[2][0]].at)]
    whole = [cluster for cluster in near if all(at_home(SKILLS[one]) for one in cluster.named)]
    return max(whole or near, key=worth)


def framed(cluster, width, height, orbits=True):
    """Where a cluster is put to fill a room: a scale, and the place of the tree that is in the middle of the room."""
    bounds = [(*SKILLS[one].at, reach_of(SKILLS[one].kind)) for one in cluster.skills]
    if orbits:
        bounds += [(*GROUPS[SKILLS[one].group], ORBITS[SKILLS[one].orbit][0] + 24) for one in cluster.skills]
        bounds += [(*line.middle, 12) for line in cluster.between]
    elif cluster.picture:
        bounds.append((cluster.picture[0], cluster.picture[1], cluster.picture[2] * 0.5))
    left, right = min(x - r for x, _, r in bounds), max(x + r for x, _, r in bounds)
    top, foot = min(y - r for _, y, r in bounds), max(y + r for _, y, r in bounds)
    return min(width / (right - left), height / (foot - top), 0.7), ((left + right) / 2, (top + foot) / 2)


def set_in_iron(cold, stands, cluster, colors):
    for paint, width in ((colors.ground, 24), (colors.line, 9)):
        cold.no_fill()
        cold.stroke(paint)
        cold.stroke_width(width)
        for line in cluster.lines:
            cold.path(line.path)
    for one in cluster.skills:
        kind, at = SKILLS[one].kind, [SKILLS[one].at]
        cold.instances(struck(kind, "flat"), at, tint=[colors.iron])
        put(cold, seen_of(SKILLS[one], False), kind, at)
        stands.instances(struck(kind, "flat"), at, tint=["#000000"])
        stands.instances(struck(kind, "raised"), at)


def set_in_light(dress, glow, cluster, colors, color, taken):
    for pen, paint in (dress, [(mix(color, "#ffffff", 0.3), 5), (color, 12)]), (glow, [(with_alpha(color, 0.5), 20)]):
        pen.no_fill()
        pen.stroke(paint)
        for line in cluster.lines:
            if set(line.ends) <= set(taken):
                pen.path(line.path)
    for one in taken:
        kind, at = SKILLS[one].kind, [SKILLS[one].at]
        dress.instances(struck(kind, "flat"), at, tint=[color])
        put(dress, seen_of(SKILLS[one], True), kind, at)
        glow.instances(struck(kind, "bare"), at, tint=[with_alpha(color, 0.4)])


def circles(pen, cluster, colors, scale, color, ticks=False):
    """The orbits the cluster stands on, round the middle of each of its groups."""
    pen.no_fill()
    for group in cluster.groups:
        x, y = GROUPS[group]
        for orbit in {SKILLS[one].orbit for one in cluster.skills if SKILLS[one].group == group and SKILLS[one].orbit}:
            reach, slots = ORBITS[orbit]
            pen.stroke(color)
            pen.stroke_width(1.1 / scale)
            pen.circle(x, y, reach)
            if ticks:
                long = 7 / scale
                pen.path(shapes.ticks(slots, inner_radius=1 - long / reach, radius=reach, x=x, y=y))
                pen.stroke_width(0.8 / scale)


def crossed(pen, at, size, color, weight):
    pen.stroke(color)
    pen.stroke_width(weight)
    pen.line(at[0] - size, at[1], at[0] + size, at[1])
    pen.line(at[0], at[1] - size, at[0], at[1] + size)


def setting_out(number_of, showing, cluster):
    colors, height = showing.colors, within(STEPS, beside=True)[1]
    drawn = height - 96
    scale, (mx, my) = framed(cluster, COLUMN - 24, drawn - 44)
    centre = COLUMN / 2, 34 + (drawn - 44) / 2
    hand = showing.hands[showing.play.hands.get((cluster.named or cluster.skills)[0], "common")]

    def on_step(at):
        return centre[0] + (at[0] - mx) * scale, centre[1] + (at[1] - my) * scale

    def placed(pen):
        pen.translate(*centre)
        pen.scale(scale)
        pen.translate(-mx, -my)

    def wells(pen, color, filled=lambda one: colors.ground):
        for one in cluster.skills:
            pen.fill(filled(one))
            pen.stroke(color)
            pen.stroke_width(1.3 / scale)
            pen.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + (6 if SKILLS[one].kind != NAMED else 20))
        pen.no_fill()

    orbits = sorted({SKILLS[one].orbit for one in cluster.skills if SKILLS[one].orbit}, key=lambda orbit: -ORBITS[orbit][0])

    def slots(pen):
        """Where each skill stands: a middle, an orbit round it and a slot of that. A slot lights when its skill is paid for."""
        now = showing.now()
        with pen.state():
            placed(pen)
            circles(pen, cluster, colors, scale, colors.struck, ticks=True)
            pen.stroke(colors.faint)
            pen.stroke_width(1 / scale)
            for one in cluster.skills:
                if SKILLS[one].orbit:
                    pen.line(*GROUPS[SKILLS[one].group], *SKILLS[one].at)
            wells(pen, colors.cream, lambda one: showing.hands[showing.play.hands[one]] if one in now else colors.ground)
            for group in cluster.groups:
                crossed(pen, GROUPS[group], 9 / scale, colors.cream, 1.2 / scale)
        # Each radius is drawn on a bearing that no skill is on, with its length where it comes to its orbit.
        for group, orbit in dict.fromkeys((SKILLS[one].group, SKILLS[one].orbit) for one in cluster.skills if SKILLS[one].orbit):
            (gx, gy), reach = GROUPS[group], ORBITS[orbit][0]
            tip = lambda turn: (gx + reach * sin(turn), gy - reach * cos(turn))
            away = lambda turn: min(dist(tip(turn), SKILLS[one].at) for one in cluster.skills) \
                - 900 * (not (14 < on_step(tip(turn))[0] < COLUMN - 14 and 40 < on_step(tip(turn))[1] < drawn - 8))
            turn = max((tau * at / 24 for at in range(24)), key=away)
            end = on_step(tip(turn))
            pen.stroke(colors.struck)
            pen.stroke_width(1)
            pen.stroke_dasharray((5, 4))
            pen.line(*on_step((gx, gy)), *end)
            pen.stroke_dasharray(None)
            pen.no_stroke()
            pen.fill(colors.ground)
            pen.circle(*end, 15)
            pen.no_fill()
            say(pen, str(reach), end[0], end[1] + 5.5, colors.cream, WORDS, "center")
        for one in cluster.skills:
            x, y = on_step(SKILLS[one].at)
            say(pen, str(SKILLS[one].slot) if SKILLS[one].orbit else "+", x, y + 5.5, "#17120a" if one in now else colors.cream, WORDS, "center")

    worked = max(cluster.between, key=lambda line: dist(line.start, line.end) * line.radius, default=None)

    def turning(pen):
        """What each line turns about. One of those between two orbits is worked through, the rest have their middle and their arc."""
        with pen.state(), pen.layer(clip=Path.rect(0, 30, COLUMN, drawn - 30)):
            placed(pen)
            circles(pen, cluster, colors, scale, "#3a352b")
            for line in cluster.between:
                pen.stroke(with_alpha(colors.pale, 0.9 if line is worked else 0.3))
                pen.stroke_width(1 / scale)
                for end in (line.start, line.end) if line is worked else ():
                    pen.line(*line.middle, *end)
            for of, color in (cluster.along, colors.taken), (cluster.between, colors.way), \
                    ([line for line in (*cluster.lines, cluster.way_in) if not line.middle], colors.struck):
                pen.stroke(color)
                pen.stroke_width(3.2 / scale)
                for line in of:
                    pen.path(line.path)
            wells(pen, colors.struck)
            for line in cluster.between:
                crossed(pen, line.middle, (7 if line is worked else 4) / scale, colors.pale, 1.4 / scale)
        if worked:
            # The half chord and the height on it, with the right angle between them.
            (x0, y0), (x1, y1), (x, y) = (on_step(at) for at in (worked.start, worked.end, worked.middle))
            hx, hy = (x0 + x1) / 2, (y0 + y1) / 2
            long, half = max(hypot(hx - x, hy - y), 1), hypot(x1 - x0, y1 - y0) / 2
            ux, uy, vx, vy = (x - hx) / long, (y - hy) / long, (x1 - hx) / half, (y1 - hy) / half
            pen.no_stroke()
            pen.fill(with_alpha(colors.pale, 0.1))
            pen.polygon([(x0, y0), (hx, hy), (x, y)])
            pen.no_fill()
            pen.stroke(colors.cream)
            pen.stroke_width(1.4)
            pen.line(x0, y0, x1, y1)
            pen.line(x, y, hx, hy)
            pen.path(Path.polygon([(hx + 8 * ux, hy + 8 * uy), (hx + 8 * (ux + vx), hy + 8 * (uy + vy)), (hx + 8 * vx, hy + 8 * vy)], closed=False))
            for name, (px, py), (ox, oy) in (("R", ((x + x0) / 2, (y + y0) / 2), (-vx, -vy)), ("h", ((x + hx) / 2, (y + hy) / 2), (vx, vy)),
                                             ("D", ((x1 + 3 * hx) / 4, (y1 + 3 * hy) / 4), (-ux, -uy))):
                px, py = px + 13 * ox, py + 13 * oy
                pen.no_stroke()
                pen.fill(colors.ground)
                pen.circle(px, py, 9)
                say(pen, name, px, py + 5.5, colors.cream, WORDS, "center", font_style="italic")

    # The cluster four times at one scale: how high it stands, as it hangs, as it is now, and with all of it taken.
    half, tall = COLUMN / 2, (drawn - 30) / 2
    small, (sx, sy) = framed(cluster, half - 12, tall - 34, orbits=False)

    def struck_cluster(taken):
        bench = Bench(half, tall - 20)
        with bench.at(half / 2, (tall - 20) / 2, small) as pens:
            for pen in pens:
                pen.translate(-sx, -sy)
            cold, stands, dress, glow = pens
            if cluster.picture:
                x, y, size, name, subject, of = cluster.picture
                with cold.state():
                    cold.translate(x, y)
                    emblem(cold, name, size, "#8f9db84d", 0.9, "#8f9db80a")
                if set(of) & set(taken):
                    hue = mix(SUBJECTS[subject]["hue"], hand, 0.22)
                    with dress.state(), dress.layer(clip=beyond_wells(TREE["pictures"].index(cluster.picture))):
                        dress.translate(x, y)
                        emblem(dress, name, size, with_alpha(hue, 0.8), 1.1, with_alpha(hue, 0.16))
            set_in_iron(cold, stands, cluster, colors)
            set_in_light(dress, glow, cluster, colors, hand, taken)
        return bench

    raised, iron, all_taken = struck_cluster(()), struck_cluster(()), struck_cluster(cluster.skills)
    taken_now = computed(lambda: tuple(one for one in cluster.skills if one in showing.now()))
    looks = [("its heights", shader(HEIGHTS, raised.stands, size=raised.size), colors.cream), ("as it hangs", iron.shown(), colors.ash),
             (computed(lambda: f"now, {len(taken_now())} of {len(cluster.skills)} taken"), computed(lambda: struck_cluster(taken_now()).shown()), hand), ("all of it taken", all_taken.shown(), hand)]
    struck_four = box(*[box(box(background=shown, width=half, height=tall - 20), text(said, color=color, font_size=NOTE, text_align="center", line_height=1.2),
                            position="absolute", left=at % 2 * half, top=30 + at // 2 * tall, width=half, height=tall) for at, (said, shown, color) in enumerate(looks)],
                      position="absolute", inset=0)

    def step(at, letter, title, drawing, *lines):
        return box(row(text(letter, font_size=WORDS, font_style="italic", color=colors.struck), text(title, font_size=WORDS, color=colors.cream), gap=8, align_items="baseline", height=22),
                   drawing, box(*[text(line, font_size=WORDS, line_height=1.27, color=color, white_space="nowrap") for color, line in lines], position="absolute", left=0,
                                top=drawn + 8, width=COLUMN),
                   position="absolute", left=at * (COLUMN + GUTTER), top=0, width=COLUMN, height=height)

    full = {"position": "absolute", "left": 0, "top": 0, "width": COLUMN, "height": drawn}
    whole = Counter("between" if line.orbit is not None else "along" if line.middle else "straight" for line in MAIN_LINES)
    centres = len({SKILLS[one].group for one in MAIN})
    slots_of = {orbit: [str(SKILLS[one].slot) for one in cluster.skills if SKILLS[one].orbit == orbit] for orbit in orbits}
    straight = len(cluster.lines) + 1 - len(cluster.along) - len(cluster.between) - (cluster.way_in.middle is not None)
    letter = lambda of: span(of, font_style="italic")
    sums = []
    if worked:
        chord = dist(worked.start, worked.end)
        sums = [(colors.cream, [letter("h"), " = \u221a(", letter("R"), "\u00b2 \u2212 ", letter("D"), "\u00b2/4) = "
                                f"\u221a({worked.radius}\u00b2 \u2212 {chord:.0f}\u00b2/4) = {sqrt(max(worked.radius ** 2 - chord ** 2 / 4, 0)):.0f}"])]
    first = cluster.groups[0]
    return figure(
        number_of, "One cluster set out", f"{cluster.name} on the screen, hung in the figure of the {cluster.figure}", STEPS, colors,
        step(0, "a", "A centre, its orbits, and their slots", canvas(slots, **full),
             (colors.cream, f"{'centre' if len(cluster.groups) == 1 else f'{len(cluster.groups)} centres, the first'} {number(first + 1)} of {number(centres)}, at {number(GROUPS[first][0])}, {number(GROUPS[first][1])}"),
             *[(colors.ash, f"orbit {orbit}: {', '.join(filled)} of its {ORBITS[orbit][1]} slots") for orbit, filled in list(slots_of.items())[:2]],
             (colors.ash, "counted from the top, from 0; lit once paid for" if orbits else "each skill is a centre of its own")),
        step(1, "b", "Each line turns about a centre", canvas(turning, **full),
             (colors.taken, f"{len(cluster.along)} along an orbit, of {whole['along']:,} in the tree"),
             (colors.pale, f"{len(cluster.between)} between orbits, of {whole['between']:,}"),
             (colors.struck, f"{straight} straight, of {whole['straight']:,}"), *sums),
        step(2, "c", "Struck in iron, and lit", struck_four,
             (colors.ash, f"{len(cluster.skills)} skills and {len(cluster.lines) + 1} lines, the way in with them"),
             *([(hand, f"the picture wakes when {cluster.name}"), (hand, "is taken, and its light comes from there")] if cluster.picture else [])),
        count=f"{scale / showing.scale:.1f} times the size of the screen", beside=True)


def forms(number_of, showing, cluster):
    """All the figures, each with its way in at the top, by how often one was hung. One is lit once the build has gone there."""
    colors, (width, height) = showing.colors, within(FORMS, beside=True)
    hung = Counter(entry[0] for entry in TREE["hung"])
    order = sorted(FIGURES, key=lambda name: (-hung[name], name))
    set_down = {name: laid_out(name, (0, 0), 0, 1)[1:] for name in order}
    bounds = {name: (np.min([spot[4] for spot in spots], 0) - 76, np.max([spot[4] for spot in spots], 0) + 76) for name, (spots, _) in set_down.items()}
    size = {name: high - low for name, (low, high) in bounds.items()}
    across, tall = (len(order) + 1) // 2, height / 2
    rows = order[:across], order[across:]
    scale = min(min((width - 9 * (len(names) - 1)) / sum(size[name][0] for name in names) for names in rows), (tall - 38) / max(size[name][1] for name in order))
    # In each row the same gap from one figure to the next, whatever the figures are wide.
    middles = {}
    for names in rows:
        gap, left = (width - sum(size[name][0] for name in names) * scale) / max(len(names) - 1, 1), 0
        for name in names:
            middles[name] = left + size[name][0] * scale / 2
            left += size[name][0] * scale + gap
    gone = computed(lambda: frozenset(entry[0] for entry in TREE["hung"] if any(one in showing.now() for one in entry[2])))

    def draw(pen):
        for at, name in enumerate(order):
            (spots, lines), (low, high) = set_down[name], bounds[name]
            places = [spot[4] for spot in spots]
            color = colors.taken if name in gone() else colors.quiet
            top = at // across * tall
            with pen.state():
                pen.translate(middles[name], top + (tall - 24) / 2)
                pen.scale(scale)
                pen.translate(*(-(low + high) / 2))
                pen.no_fill()
                pen.stroke(color)
                pen.stroke_width(20)
                pen.line(*places[0], places[0][0], low[1] - 70)
                for one, other, _, turns in lines:
                    pen.path(Path.polygon(places_along(spots[one][4], spots[other][4], turns), closed=False))
                for _, _, _, kind, spot in spots:
                    pen.fill(color if kind == NAMED else colors.ground)
                    pen.circle(*spot, 76 if kind == NAMED else 51)
            if name == cluster.figure:
                pen.no_stroke()
                pen.fill(colors.cream)
                pen.rect(middles[name] - 9, top + tall - 3, 18, 1.5)
            say(pen, str(hung[name]), middles[name], top + tall - 7, colors.cream if name in gone() else colors.ash, NOTE, "center")

    return figure(number_of, f"The {len(FIGURES)} figures", "how often each was hung; gold once the build has been there",
                  FORMS, colors, canvas(draw, position="absolute", inset=0), count=f"{len(TREE['hung'])} clusters", beside=True)


WHY = {"skill": "too near a skill", "line": "a line in the way", "way in": "no way in", "edge": "off the edge"}


def hanging(number_of, showing, cluster):
    """The skill of the road, what stood about it when this cluster was hung, where it was refused, and where it was not."""
    colors, (width, height) = showing.colors, within(HANGING)
    host, before = SKILLS[cluster.host], min(cluster.skills)
    ghosts = [(name, why, laid_out(name, (x, y), turn, mirror)) for name, x, y, turn, mirror, why in cluster.refused if why != "edge"]
    points = [host.at, *(SKILLS[one].at for one in cluster.skills), *(spot[4] for _, _, (_, spots, _) in ghosts for spot in spots)]
    low, high = np.min(points, 0) - 90, np.max(points, 0) + 90
    room = 218
    scale = min(room / (high - low)[0], height / (high - low)[1], 0.16)
    middle = (low + high) / 2

    def draw(pen):
        with pen.layer(clip=Path.rect(0, 0, room, height)):
            pen.translate(room / 2, height / 2)
            pen.scale(scale)
            pen.translate(*-middle)
            pen.no_fill()
            pen.stroke(colors.faint)
            pen.stroke_width(1.2 / scale)
            near = [line for line in MAIN_LINES if max(line.ends) < before and min(dist(line.start, middle), dist(line.end, middle)) < 0.75 * room / scale]
            for line in near:
                pen.path(line.path)
            pen.fill(colors.ground)
            pen.stroke("#7d7159")
            for one in {end for line in near for end in line.ends}:
                pen.circle(*SKILLS[one].at, reach_of(SKILLS[one].kind))
            pen.no_fill()
            for name, _, (_, spots, lines) in ghosts:
                pen.stroke(with_alpha(colors.saying, 0.85))
                pen.stroke_width(1 / scale)
                pen.stroke_dasharray((4 / scale, 3 / scale))
                for one, other, _, turns in lines:
                    pen.path(Path.polygon(places_along(spots[one][4], spots[other][4], turns), closed=False))
                for spot in spots:
                    pen.circle(*spot[4], 76 if spot[3] == NAMED else 51)
                pen.stroke_dasharray(None)
            pen.stroke(colors.taken)
            pen.stroke_width(1.8 / scale)
            for line in (*cluster.lines, cluster.way_in):
                pen.path(line.path)
            pen.fill(colors.ground)
            for one in cluster.skills:
                pen.circle(*SKILLS[one].at, reach_of(SKILLS[one].kind))
            pen.fill(colors.cream)
            pen.no_stroke()
            pen.circle(*host.at, 60)

    last, refused = [(name, WHY[why]) for name, *_, why in cluster.refused], cluster.tries - 1
    heading = "nothing refused" if not refused else "refused" if refused == len(last) else f"{refused} refused, the last {len(last)}:"
    return figure(
        number_of, "How it was hung", "refused where it would touch", HANGING, colors,
        canvas(draw, position="absolute", inset=0),
        box(text(f"try {cluster.tries}: hung", color=colors.taken), text(heading, color=colors.cream, margin="8px 0 0"), *[
            box(text(name, color=colors.saying), text(why, color=colors.ash, font_size=NOTE), margin="6px 0 0") for name, why in reversed(last)],
            position="absolute", left=room + 12, top=0, width=width - room - 12, font_size=WORDS, line_height=1.2),
        count=f"{sum(stage['tries'] for stage in TREE['stages']):,} tries in all")
