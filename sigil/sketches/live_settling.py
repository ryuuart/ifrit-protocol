"""A passage whose measure moves, run four ways: what every frame of the swell cost, and the last frame of each run.

A measure that swells asks for the same words to be broken again at every
frame. A passage that says it is live keeps each setting by its measure, so
a measure already crossed costs no break decision: the frame is counted as
reused. A budget is how many lines the breaker may weigh in one frame, each
a run of words that fits the measure. A passage that would need more is
filled line by line instead: the frame is counted as degraded, and nothing
of it is kept. A passage that is not live decides its breaks at every frame.

The keeping and the counting are done here, in ``sweep``. The swell is run
in full, one unit at a time, before anything is shown, so the figures are
counted rather than stated, and the passage in each field is the last
frame's own. Under them stand the settings the swell crosses, and how many
lines a frame has to weigh beside the budgets, over the measures at which
the setting changes. Nothing moves.

EDIT THESE FIRST
  NARROW, WIDE — the measures the swell runs between.
  BUDGET — how many lines a frame may weigh.
"""

from bisect import bisect_right
from itertools import groupby

from sigil import glyphs, kit, scales, sketch
from sigil.elements import Tree, rule, text
from sigil.plot import dots, label, line, rules
from sigil.text import layout

NARROW, WIDE = 150, 230
BUDGET = 4000

PASSAGE = ("A measure that animates is one input of a run of layouts rather than a question somebody asked once, "
           "and the block that knows so keeps the break decisions it has already made.")
TYPE = {"font_family": "'Iowan Old Style', Georgia, 'Times New Roman', serif", "font_size": 11.5}
SWELL = (*range(NARROW, WIDE + 1), *range(WIDE, NARROW - 1, -1))
INK, RED, GREY, SOFT, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "rule"))
COST = {"weighed": INK, "reused": RED, "degraded": SOFT}

STYLESHEET = [
    kit.STYLESHEET,
    rule(".ways", grid_auto_flow="row", grid_template_columns="repeat(5, minmax(0px, 1fr))", row_gap=16),
]

# Where each word starts and ends when the passage is one long line.
WORDS = [(word[0].x, word[-1].x + word[-1].advance)
         for word in ([glyph for glyph in word if PASSAGE[glyph.character] != " "]
                      for word in layout(PASSAGE, **TYPE).words)]


def weighed(measure):
    """How many lines the passage could be broken into at a measure: every run of its words that fits."""
    ends = [end for _, end in WORDS]
    return sum(bisect_right(ends, start + measure) - index for index, (start, _) in enumerate(WORDS))


def sweep(last, budget=None):
    """The last setting of a swell out and back and then to ``last``, and what each frame cost; live where it has a budget."""
    live, kept, costs = budget is not None, {}, []
    for measure in (*SWELL, last):
        setting = kept.get(measure)
        cost = "reused" if setting else "degraded" if live and weighed(measure) > budget else "weighed"
        if cost != "reused":
            setting = layout(PASSAGE, width=measure, text_wrap="wrap" if cost == "degraded" else "pretty", **TYPE)
        if live and cost == "weighed":
            kept[measure] = setting
        costs.append(cost)
    return setting, costs


def lines_of(setting):
    return [line.glyphs for line in glyphs.split(setting, "lines")]


def swell():
    """The measure at every frame, red where it was crossed before, with one measure followed and the two a run ends on."""
    count, turn, middle = len(SWELL) + 1, SWELL.index(WIDE) + 1, (NARROW + WIDE) // 2
    first, again = (frame for frame, measure in enumerate(SWELL, 1) if measure == middle)
    ending = {measure: [f"{index}" for index, (_, at, *_) in enumerate(RUNS, 1) if at == measure] for measure in (NARROW, WIDE)}
    # The dots on the last frame stop at the edge of the sheet.
    last, frames = count - 0.4, [*enumerate(SWELL, 1)]
    return kit.chart(
        frames[:turn], line(frames[turn - 1:], stroke=RED, stroke_width=2), line([(first, middle), (again, middle)], stroke=GREY, stroke_width=1),
        line([(count - 1, NARROW), (last, WIDE)], stroke_width=1),
        dots([(first, middle), (again, middle), (last, NARROW), (last, WIDE)], radius=4, fill=lambda at: RED if at[0] == again else INK),
        label(f"{middle} px, first at frame {first}", first, middle, text_align="right", offset=(-10, -7)),
        label(f"and again at frame {again}", again, middle, text_align="left", offset=(10, -7), color=RED),
        # Those at the foot are in line with the words of the axis.
        ([label(f"{measure} px", 0.5, measure, text_align="left", offset=(0, under), color=GREY),
          label(f"frame {count} of run{'s' * (len(runs) > 1)} {', '.join(runs)}", last, measure, text_align="right", offset=(-8, under))]
         for (measure, runs), under in zip(ending.items(), (19, 12))),
        x=(0.5, count + 0.5), y=(NARROW, WIDE), x_ticks={turn: f"frame {turn}"}, y_ticks={WIDE: ""}, height=142, padding_top=6)


def passage(setting, measure):
    """The last frame's own setting, under a ruler of the swell with the measure it ended on."""
    whole = {line[-1].character for line in lines_of(layout(PASSAGE, width=measure, text_wrap="pretty", **TYPE))}

    def draw(pen):
        pen.translate(16, 16)
        pen.no_stroke()
        for unit in range(0, WIDE + 1, 10):
            pen.fill(INK if unit <= measure else SOFT)
            pen.rect(unit - 0.5, 0, 1, 7 if unit % 50 == 0 else 4)
        pen.fill(INK)
        pen.rect(0, 0, measure, 1.5)
        pen.fill(HAIR)
        pen.rect(measure, 0, 1, pen.height)
        pen.fill(INK)
        with pen.state():
            pen.text_style(kit.SANS, 11)
            pen.text_align("right")
            pen.text(f"{measure} px", measure - 6, 20)
        pen.translate(0, 32)
        pen.text(setting, 0, setting.baseline)
        for line in lines_of(setting):
            end, thick = line[-1].x + line[-1].advance + 3, 1 if line[-1].character in whole else 3
            if thick > 1 or measure - end >= 4:
                pen.fill(SOFT if thick == 1 else INK)
                pen.rect(end, line[0].y - thick / 2, max(0, measure - end), thick)

    return kit.well(draw, height=172)


def ways():
    """The measures of the swell in runs that break the passage alike, each with the setting its narrowest has."""
    settings = {measure: layout(PASSAGE, width=measure, text_wrap="pretty", **TYPE) for measure in range(NARROW, WIDE + 1)}
    alike = groupby(settings, key=lambda measure: [line[-1].character for line in lines_of(settings[measure])])
    return [(settings[measures[0]], measures) for measures in (list(run) for _, run in alike)]


def way(setting, measures):
    """A setting as a block for every word, and the narrowest measure it serves."""
    def draw(pen):
        pen.translate(8, 10)
        pen.scale((pen.width - 16) / WIDE)
        pen.no_stroke()
        pen.fill(SOFT)
        pen.rect(measures[0], -20, 1.5, 200)
        pen.fill(INK)
        for word in setting.words:
            inked = [glyph for glyph in word if PASSAGE[glyph.character] != " "]
            pen.rect(inked[0].x, inked[0].y - 8, inked[-1].x + inked[-1].advance - inked[0].x, 8)

    return kit.figure(kit.well(draw, height=80), label=f"{measures[0]} to {measures[-1]} px",
                      caption=f"{len(lines_of(setting))} lines, {len(measures)} measures")


def load(changes):
    """How many lines a frame has to weigh at each measure, beside the budgets, over the measures where the breaks change."""
    budgets = {}
    for index, (_, _, budget, _) in enumerate(RUNS, 1):
        if budget is not None:
            budgets.setdefault(budget, []).append(f"{index}")
    # Every change has an upright, and those with room for it a number.
    named = {NARROW: f"{NARROW} px", WIDE: f"{WIDE} px"}
    for change in changes:
        if change - max(set(named) - {WIDE}) >= 13 and WIDE - change >= 13:
            named[change] = f"{change}"
    least, most = weighed(NARROW), weighed(WIDE)

    def said(words, *at, side="right", over=12):
        return label(words, *at, text_align=side, offset=(0, -over), background=kit.PALETTE.background,
                     padding=(0, 6, 0, 0) if side == "left" else (0, 0, 0, 6))

    return kit.chart(
        rules(x=changes, stroke=HAIR), rules(y=budgets, stroke=INK),
        line([(measure, weighed(measure)) for measure in range(NARROW, WIDE + 1)], stroke_width=2),
        said(f"{least} lines", NARROW, least, side="left"),
        said(f"{most} lines", WIDE, most),
        (said(f"budget of run{'s' * (len(runs) > 1)} {' and '.join(runs)}: {budget:,}", WIDE, budget, over=9)
         for budget, runs in budgets.items()),
        x=(NARROW, WIDE), y=scales.log((0.7, max(*budgets, most))), x_ticks=named, y_ticks=(1, 10, 100, 1000),
        y_tick_format=",", height=246, padding_top=12)


RUNS = [
    ("Narrow, live", NARROW, BUDGET, "Return to a width already crossed."),
    ("Wide, live", WIDE, BUDGET, "The same text, given more measure."),
    ("Wide, static", WIDE, None, "The measure moves, but no setting is kept."),
    ("Wide, one candidate", WIDE, 1, "A budget too small for optimization."),
]


@sketch(size=(1200, 1352), capture_at=0.05)
class LiveSettling:
    def setup(self):
        strips, counts, frames = [], [], []
        for index, (name, measure, budget, note) in enumerate(RUNS, 1):
            setting, costs = sweep(measure, budget)
            called = f"sweep({measure})" if budget is None else f"sweep({measure}, {budget})"
            lines = sum(weighed(at) for at, cost in zip((*SWELL, measure), costs) if cost == "weighed")
            strips.append(kit.section(name, kit.strip([COST[cost] for cost in costs]), index=f"{index}", note=f"{lines:,} lines weighed", code=called, minor=True))
            counts.append((f"{index}  {name}", costs.count("weighed"),
                           text(f"{costs.count('reused')}", **(dict(color=RED, font_weight=700) if "reused" in costs else {})), costs.count("degraded")))
            frames.append(kit.figure(
                kit.figure(passage(setting, measure), index=f"{index}", label=name, caption=note),
                kit.table([("Live", "yes" if budget is not None else "no"), ("Reused", int(costs[-1] == "reused")),
                           ("Degraded", int(costs[-1] == "degraded"))], marked=1 if costs[-1] == "reused" else None)))
            if index == 1:
                reused, whole = costs.count("reused"), len(costs)
        shown = ways()
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("One swell, four runs", swell(), *strips,
                            note="The measure goes out and back. In each strip a mark is a frame.",
                            code="for measure in (*SWELL, last)"),
                kit.section("Frames reused", kit.numeral(f"{reused}", caption=f"of the {whole} frames of a live run drew a setting it had kept"),
                            kit.legend([(INK, "weighed", "every line that fits is considered"),
                                        (RED, "reused", "the setting kept for this measure"),
                                        (SOFT, "degraded", "over budget, filled line by line")]),
                            kit.table(counts, heads=("Frames of each run", *COST)), code="kept.get(measure)", gap=22),
                spans=(8, 4)),
            kit.section("The last frame of each run", kit.comparison(frames),
                        note="Grey is the room a line leaves in its measure, black where it ends on another word than when the whole is weighed.",
                        code="setting, costs = sweep(…)"),
            kit.columns(
                kit.section(f"{len(shown)} ways to break in {WIDE - NARROW + 1} measures", kit.comparison([way(*each) for each in shown], classes="ways"),
                            note="A block is a word, the upright the least of its measures.", code='text_wrap="pretty"'),
                kit.section("What a frame has to weigh", load([measures[0] for _, measures in shown[1:]]),
                            note="On a scale by tens, with an upright where the breaks change."),
                spans=(8, 4)),
            title="A measure that moves",
            subtitle=f"One passage, swept from {NARROW} to {WIDE} px and back in each of four runs, "
                     "and what a live one can reuse.",
            footer="All four runs are made in full before the sheet is drawn",
        ))

    def draw(self):
        return self.tree
