"""One cluster of the build set out in four steps, the figures that all clusters are made from, and how this one was hung."""

from collections import Counter
from math import cos, dist, hypot, sin, sqrt, tau

import numpy as np
from sigil.color import mix, with_alpha
from sigil.elements import box, canvas, row, span, text

from sigil import Path, shapes

from .grow import FIGURES, laid_out
from .grow import along as places_along
from .metal import FRAMES, reach_of, struck
from .page import COLUMN, GUTTER, NOTE, WORDS, Bench, cells, figure, number, say, within
from .pictures import emblem, put, seen_of
from .tree import GROUPS, JOINED, LINES, NAMED, SKILLS, SUBJECTS, TREE

STEPS, FORMS, HANGING = cells(1, 4, 4, 2), cells(1, 6, 2), cells(3, 6)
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


def set_out_from(play, at_home, to_screen):
    """The cluster that is set out: of those the build goes into and that are in view, the one with most to be seen in it,
    less what of the build a line straight down from it would run over."""
    def worth(cluster):
        x, y = to_screen(middle_of(cluster))
        over = sum(abs(px - x) < 14 and py > y + 60 for px, py in (to_screen(SKILLS[one].at) for one in play.taken_at))
        orbits = {(SKILLS[one].group, SKILLS[one].orbit) for one in cluster.skills if SKILLS[one].orbit}
        return len({orbit for _, orbit in orbits}) + 2 * len({line.radius for line in cluster.between}) + bool(cluster.picture) - over \
            - 0.5 * max(len(cluster.groups) - 2, 0)

    clusters = [Cluster(hung) for hung in TREE["hung"] if any(one in play.taken_at for one in hung[2])]
    whole = [cluster for cluster in clusters if all(at_home(SKILLS[one]) for one in cluster.named)]
    return max(whole or clusters, key=worth)


def middle_of(cluster):
    places = [SKILLS[one].at for one in cluster.skills]
    return tuple((min(of) + max(of)) / 2 for of in zip(*places))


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
    return min(width / (right - left), height / (foot - top), 0.52), ((left + right) / 2, (top + foot) / 2)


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


def set_in_light(dress, glow, cluster, colors, color):
    for pen, paint in (dress, [(mix(color, "#ffffff", 0.3), 5), (color, 12)]), (glow, [(with_alpha(color, 0.5), 20)]):
        pen.no_fill()
        pen.stroke(paint)
        for line in cluster.lines:
            pen.path(line.path)
    for one in cluster.skills:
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
    drawn = height - 92
    scale, (mx, my) = framed(cluster, COLUMN - 16, drawn - 34)
    centre = COLUMN / 2, 28 + (drawn - 34) / 2
    hand = showing.hands[showing.play.hands.get((cluster.named or cluster.skills)[0], "common")]

    def on_step(at):
        return centre[0] + (at[0] - mx) * scale, centre[1] + (at[1] - my) * scale

    def placed(pen):
        pen.translate(*centre)
        pen.scale(scale)
        pen.translate(-mx, -my)

    orbits = sorted({SKILLS[one].orbit for one in cluster.skills if SKILLS[one].orbit}, key=lambda orbit: -ORBITS[orbit][0])

    def middles(pen):
        with pen.state():
            placed(pen)
            circles(pen, cluster, colors, scale, colors.struck)
            for group in cluster.groups:
                crossed(pen, GROUPS[group], 9 / scale, colors.cream, 1.2 / scale)
        # Each radius is drawn on a bearing of its own, with its length where it comes to its orbit.
        for at, (group, orbit) in enumerate(dict.fromkeys((SKILLS[one].group, SKILLS[one].orbit) for one in cluster.skills if SKILLS[one].orbit)):
            turn, reach = tau * (0.11 + at / 5), ORBITS[orbit][0]
            start = on_step(GROUPS[group])
            end = on_step((GROUPS[group][0] + reach * sin(turn), GROUPS[group][1] - reach * cos(turn)))
            pen.stroke(colors.struck)
            pen.stroke_width(1)
            pen.stroke_dasharray((5, 4))
            pen.line(*start, *end)
            pen.stroke_dasharray(None)
            pen.no_stroke()
            pen.fill(colors.ground)
            pen.circle(*end, 14)
            pen.no_fill()
            say(pen, str(reach), end[0], end[1] + 4.5, colors.cream, WORDS, "center")

    def slots(pen):
        with pen.state():
            placed(pen)
            circles(pen, cluster, colors, scale, colors.struck, ticks=True)
            for one in cluster.skills:
                skill = SKILLS[one]
                if skill.orbit:
                    pen.stroke(colors.struck)
                    pen.stroke_width(1 / scale)
                    pen.stroke_dasharray((5 / scale, 4 / scale))
                    pen.line(*GROUPS[skill.group], *skill.at)
                    pen.stroke_dasharray(None)
            for one in cluster.skills:
                pen.fill(colors.ground)
                pen.stroke(colors.cream)
                pen.stroke_width(1.3 / scale)
                pen.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + (6 if SKILLS[one].kind != NAMED else 20))
                pen.no_fill()
        for one in cluster.skills:
            x, y = on_step(SKILLS[one].at)
            say(pen, str(SKILLS[one].slot) if SKILLS[one].orbit else "+", x, y + 4.5, colors.cream, WORDS, "center")

    worked = max(cluster.between, key=lambda line: dist(line.start, line.end) * line.radius, default=None)

    def turning(pen):
        with pen.layer(clip=Path.rect(0, 22, COLUMN, drawn - 20)), pen.state():
            placed(pen)
            circles(pen, cluster, colors, scale, "#3a352b")
            for line in cluster.between:
                pen.stroke(with_alpha(colors.way, 0.5))
                pen.stroke_width(0.9 / scale)
                pen.stroke_dasharray((3 / scale, 4 / scale))
                pen.circle(*line.middle, line.radius)
                pen.stroke_dasharray(None)
                pen.stroke(colors.pale)
                for end in (line.start, line.end):
                    pen.line(*line.middle, *end)
            for of, color in (cluster.along, colors.taken), (cluster.between, colors.way), \
                    ([line for line in (*cluster.lines, cluster.way_in) if not line.middle], colors.struck):
                pen.stroke(color)
                pen.stroke_width(3.2 / scale)
                for line in of:
                    pen.path(line.path)
            for one in cluster.skills:
                pen.fill(colors.ground)
                pen.stroke(colors.struck)
                pen.stroke_width(1.2 / scale)
                pen.circle(*SKILLS[one].at, FRAMES[SKILLS[one].kind][0] + (6 if SKILLS[one].kind != NAMED else 20))
                pen.no_fill()
            pen.no_stroke()
            for line in cluster.between:
                pen.fill(colors.pale)
                pen.circle(*line.middle, 3 / scale)
        if worked:
            # The half chord and the height on it, with the right angle between them.
            (x0, y0), (x1, y1), (x, y) = (on_step(at) for at in (worked.start, worked.end, worked.middle))
            hx, hy = (x0 + x1) / 2, (y0 + y1) / 2
            pen.stroke(colors.cream)
            pen.stroke_width(1.2)
            pen.line(x0, y0, x1, y1)
            pen.line(x, y, hx, hy)
            long, half = hypot(hx - x, hy - y), hypot(x1 - x0, y1 - y0) / 2
            ux, uy, vx, vy = (x - hx) / long * 7, (y - hy) / long * 7, (x1 - hx) / half * 7, (y1 - hy) / half * 7
            pen.no_fill()
            pen.path(Path.polygon([(hx + ux, hy + uy), (hx + ux + vx, hy + uy + vy), (hx + vx, hy + vy)], closed=False))
            for name, (px, py), (ox, oy) in (("R", ((x + x0) / 2, (y + y0) / 2), (-vx, -vy)), ("h", ((x + 2 * hx) / 3, (y + 2 * hy) / 3), (-vx, -vy)),
                                             ("D", ((x0 + hx) / 2, (y0 + hy) / 2), (ux * -1.5, uy * -1.5))):
                say(pen, name, px + ox * 1.6, py + oy * 1.6 + 5, colors.cream, 15, "center", font_style="italic")

    lit_width = (COLUMN - 12) / 2
    small, (sx, sy) = framed(cluster, lit_width - 10, drawn - 40, orbits=False)
    bench = Bench(COLUMN, drawn - 10)
    for at in (0, 1):
        with bench.at(lit_width * (at + 0.5) + 12 * at, centre[1] - 24, small) as pens:
            for pen in pens:
                pen.translate(-sx, -sy)
            cold, stands, dress, glow = pens
            if cluster.picture:
                x, y, size, name, subject, _ = cluster.picture
                with cold.state():
                    cold.translate(x, y)
                    emblem(cold, name, size, "#8f9db84d", 0.9, "#8f9db80a")
                if at:
                    hue = mix(SUBJECTS[subject]["hue"], hand, 0.22)
                    with dress.state():
                        dress.translate(x, y)
                        emblem(dress, name, size, with_alpha(hue, 0.7), 1.1, with_alpha(hue, 0.16))
            set_in_iron(cold, stands, cluster, colors)
            if at:
                set_in_light(dress, glow, cluster, colors, hand)

    def step(at, letter, title, drawing, *lines):
        return box(row(span_of(letter, colors), text(title, font_size=15, color=colors.cream), gap=8, align_items="baseline", height=20),
                   drawing, box(*[text(line, font_size=WORDS, line_height=1.34, color=color) for color, line in lines], position="absolute", left=0,
                                top=drawn + 10, width=COLUMN),
                   position="absolute", left=at * (COLUMN + GUTTER), top=0, width=COLUMN, height=height)

    full = {"position": "absolute", "left": 0, "top": 0, "width": COLUMN, "height": drawn + 20}
    whole = Counter("between" if line.orbit is not None else "along" if line.middle else "straight" for line in LINES)
    slots_of = {orbit: [str(SKILLS[one].slot) for one in cluster.skills if SKILLS[one].orbit == orbit] for orbit in orbits}
    straight = len(cluster.lines) + 1 - len(cluster.along) - len(cluster.between) - (cluster.way_in.middle is not None)
    sums = []
    for line in cluster.between:
        chord = dist(line.start, line.end)
        said = (line.radius, round(chord), round(sqrt(max(line.radius ** 2 - chord ** 2 / 4, 0))))
        if said not in sums:
            sums.append(said)
    return figure(
        number_of, "One cluster set out", f"{cluster.name}, straight above, hung in the figure of the {cluster.figure}", STEPS, colors,
        step(0, "a", "A middle, and its orbits", canvas(middles, **full),
             (colors.cream, f"{'Centre' if len(cluster.groups) == 1 else f'{len(cluster.groups)} centres, of'} {', '.join(number(group) for group in cluster.groups[:3])}"
              f"{'' if len(cluster.groups) < 4 else ' and on'} of {number(len(GROUPS))}"),
             (colors.ash, f"at {number(GROUPS[cluster.groups[0]][0])}, {number(GROUPS[cluster.groups[0]][1])}, and round it"),
             (colors.ash, f"orbit{'s' * (len(orbits) != 1)} {', '.join(map(str, orbits))}" if orbits else "no orbit")),
        step(1, "b", "The slots that are filled", canvas(slots, **full),
             (colors.cream, "counted round from the top, from 0" if orbits else "each skill is a centre of its own"),
             *[(colors.ash, f"orbit {orbit}, {ORBITS[orbit][1]} slots of {360 / ORBITS[orbit][1]:g}\u00b0: {', '.join(filled)}") for orbit, filled in list(slots_of.items())[:4]]),
        step(2, "c", "Each line turns about a middle", canvas(turning, **full),
             (colors.taken, f"{len(cluster.along)} along an orbit, {whole['along']:,} in the tree"),
             (colors.pale, f"{len(cluster.between)} between orbits, {whole['between']:,} in the tree"),
             (colors.struck, f"{straight} straight, {whole['straight']:,} in the tree")),
        step(3, "d", "Struck in iron, and lit", box(background=bench.shown(), **{**full, "top": 24, "height": drawn - 10}),
             (colors.ash, "at the left as it hangs before a point is paid"),
             *([(hand, "at the right with all of it taken, and the picture"), (hand, f"that wakes when {cluster.name} does")] if cluster.picture
               else [(hand, "at the right with all of it taken")])),
        box(*[text([span("h", font_style="italic"), " = \u221a(", span("R", font_style="italic"), "\u00b2 \u2212 ", span("D", font_style="italic"), "\u00b2/4)"],
                   font_size=WORDS, color=colors.cream, line_height=1.34) if at == 0 else
              text(f"\u221a({said[0]}\u00b2 \u2212 {said[1]}\u00b2/4) = {said[2]}", font_size=WORDS, color=colors.pale, line_height=1.34)
              for at, said in enumerate([None, *sums[:3]])],
            position="absolute", left=2 * (COLUMN + GUTTER) + 214, top=drawn + 10, width=COLUMN - 214, align_items="flex-end") if sums else None,
        count=f"{scale / showing.scale:.1f} times the size of the screen", beside=True)


def span_of(letter, colors):
    return text(letter, font_size=15, font_style="italic", color=colors.struck)


def forms(number_of, showing, cluster):
    """All the figures, each with its way in at the top, by how often one was hung, and of those the ones in this build."""
    colors, (width, height) = showing.colors, within(FORMS, beside=True)
    hung = Counter(entry[0] for entry in TREE["hung"])
    built = {entry[0] for entry in TREE["hung"] if any(one in showing.play.taken_at for one in entry[2])}
    order = sorted(FIGURES, key=lambda name: (-hung[name], name))
    set_down = {name: laid_out(name, (0, 0), 0, 1)[1:] for name in order}
    bounds = {name: (np.min([spot[4] for spot in spots], 0) - 76, np.max([spot[4] for spot in spots], 0) + 76) for name, (spots, _) in set_down.items()}
    across, scale, tall = (len(order) + 1) // 2, 0.058, height / 2
    # Two rows, and in each the same gap from one figure to the next, whatever the figures are wide.
    middles = {}
    for names in (order[:across], order[across:]):
        wide = [max(float((bounds[name][1] - bounds[name][0])[0]) * scale, 16) for name in names]
        gap, left = (width - sum(wide)) / max(len(names) - 1, 1), 0
        for name, one in zip(names, wide):
            middles[name] = left + one / 2
            left += one + gap

    def draw(pen):
        for at, name in enumerate(order):
            (spots, lines), (low, high) = set_down[name], bounds[name]
            places = [spot[4] for spot in spots]
            color = colors.taken if name in built else colors.struck
            with pen.state():
                pen.translate(middles[name], at // across * tall + 34)
                pen.scale(scale)
                pen.translate(*(-(low + high) / 2))
                pen.no_fill()
                pen.stroke(color if name != cluster.figure else colors.cream)
                pen.stroke_width(20)
                pen.line(*places[0], places[0][0], low[1] - 70)
                for one, other, _, turns in lines:
                    pen.path(Path.polygon(places_along(spots[one][4], spots[other][4], turns), closed=False))
                pen.fill(colors.ground)
                for _, _, _, kind, spot in spots:
                    pen.fill(color if kind == NAMED else colors.ground)
                    pen.circle(*spot, 76 if kind == NAMED else 51)
            say(pen, str(hung[name]), middles[name], at // across * tall + 78, colors.cream if name in built else colors.ash, 12, "center")

    return figure(number_of, f"The {len(FIGURES)} figures", "each with how often it was hung, turned and mirrored; gold, where this build goes",
                  FORMS, colors, canvas(draw, position="absolute", inset=0), count=f"{len(TREE['hung'])} clusters", beside=True)


WHY = {"skill": "too near a skill", "line": "a line in the way", "way in": "no way in", "edge": "off the edge"}


def hanging(number_of, showing, cluster):
    """The skill of the road, what stood about it when this cluster was hung, where it was refused, and where it was not."""
    colors, (width, height) = showing.colors, within(HANGING)
    host, before = SKILLS[cluster.host], min(cluster.skills)
    ghosts = [(name, why, laid_out(name, (x, y), turn, mirror)) for name, x, y, turn, mirror, why in cluster.refused if why != "edge"]
    points = [host.at, *(SKILLS[one].at for one in cluster.skills), *(spot[4] for _, _, (_, spots, _) in ghosts for spot in spots)]
    low, high = np.min(points, 0) - 90, np.max(points, 0) + 90
    room = 224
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
            near = [line for line in LINES if max(line.ends) < before and min(dist(line.start, middle), dist(line.end, middle)) < 0.75 * room / scale]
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

    last = [(f"{name}", WHY[why]) for name, *_, why in cluster.refused]
    return figure(
        number_of, "How it was hung", "turned to its road, tried, and refused where it would touch", HANGING, colors,
        canvas(draw, position="absolute", inset=0),
        box(text(f"taken at try {cluster.tries}", color=colors.taken), *[
            box(text(name, color=colors.saying), text(why, color=colors.ash, font_size=NOTE), margin="3px 0 0") for name, why in reversed(last)],
            position="absolute", left=room + 12, top=0, width=width - room - 12, font_size=WORDS, line_height=1.25),
        count=f"{sum(stage['tries'] for stage in TREE['stages']):,} tries in all")
