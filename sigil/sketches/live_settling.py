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
lines a frame has to weigh beside the two budgets. Nothing moves.

EDIT THESE FIRST
  NARROW, WIDE — the measures the swell runs between.
  BUDGET — how many lines a frame may weigh.
"""

from bisect import bisect_right
from itertools import groupby
from math import log10

from sigil import glyphs, kit, sketch
from sigil.elements import Tree, canvas, rule, text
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


def said(pen, words, x, y, color=GREY, align="left"):
    pen.no_stroke()
    pen.fill(color)
    pen.text_style(kit.SANS, 11)
    pen.text_align(align)
    pen.text(words, x, y)


def swell(pen):
    """The measure at every frame, red where it was crossed before, with one measure followed and the two a run ends on."""
    frames, top, foot = len(SWELL) + 1, 6, pen.height - 22

    def place(frame, measure):
        return (frame - 0.5) * pen.width / frames, foot - (foot - top) * (measure - NARROW) / (WIDE - NARROW)

    def dot(at, color):
        pen.no_stroke()
        pen.fill(color)
        pen.circle(*at, 4)

    for measure in (NARROW, WIDE):
        pen.stroke(HAIR)
        pen.line(0, place(0, measure)[1], pen.width, place(0, measure)[1])
        said(pen, f"{measure} px", 0, place(0, measure)[1] + 16)
    turn = SWELL.index(WIDE) + 1
    said(pen, f"frame {turn}", place(turn, NARROW)[0], foot + 16, align="center")
    middle = (NARROW + WIDE) // 2
    first, again = (place(frame, middle) for frame, measure in enumerate(SWELL, 1) if measure == middle)
    pen.stroke(GREY)
    pen.line(*first, *again)
    pen.no_fill()
    pen.stroke_width(3)
    for leg, color, start in ((SWELL[:turn], INK, 1), (SWELL[turn - 1:], RED, turn)):
        pen.stroke(color)
        pen.polygon([place(frame, measure) for frame, measure in enumerate(leg, start)], closed=False)
    pen.stroke_width(1)
    dot(first, INK)
    dot(again, RED)
    said(pen, f"{middle} px, first at frame {SWELL.index(middle) + 1}", first[0] - 10, first[1] - 3, INK, "right")
    said(pen, f"and again at frame {len(SWELL) - SWELL.index(middle)}", again[0] + 10, again[1] - 3, RED)
    for measure in (NARROW, WIDE):
        ending = [f"{index}" for index, (_, last, *_) in enumerate(RUNS, 1) if last == measure]
        at = place(frames, measure)
        dot(at, INK)
        said(pen, f"frame {frames} of {'runs' if len(ending) > 1 else 'run'} {', '.join(ending)}", pen.width, at[1] + 16, INK, "right")


def strip(costs):
    """A mark for every frame, in the colour of what it cost."""
    def draw(pen):
        pitch = pen.width / len(costs)
        pen.no_stroke()
        for frame, cost in enumerate(costs):
            pen.fill(COST[cost])
            pen.rect(frame * pitch, 0, pitch - 1, pen.height)

    return canvas(draw, height=26)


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
        said(pen, f"{measure} px", measure - 6, 20, INK, "right")
        pen.translate(0, 32)
        pen.fill(INK)
        pen.text(setting, 0, setting.baseline)
        for line in lines_of(setting):
            end, thick = line[-1].x + line[-1].advance + 3, 1 if line[-1].character in whole else 3
            pen.fill(SOFT if thick == 1 else INK)
            pen.rect(end, line[0].y - thick / 2, max(0, measure - end), thick)

    return kit.well(draw, height=172)


def ways():
    """The measures of the swell in runs that break the passage alike, each run a figure."""
    settings = {measure: layout(PASSAGE, width=measure, text_wrap="pretty", **TYPE) for measure in range(NARROW, WIDE + 1)}
    alike = groupby(settings, key=lambda measure: [line[-1].character for line in lines_of(settings[measure])])
    return [way(settings[measures[0]], measures) for measures in (list(run) for _, run in alike)]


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


def load(pen):
    """How many lines a frame has to weigh at each measure, between the two budgets, on a scale of tens."""
    left, right, top, foot = 40, pen.width, 16, pen.height - 24
    ceiling = log10(max(BUDGET, weighed(WIDE)))

    def place(measure, count):
        return left + (right - left) * (measure - NARROW) / (WIDE - NARROW), foot - (foot - top) * log10(count) / ceiling

    for count in (10, 100, 1000):
        pen.stroke(HAIR)
        pen.line(left, place(NARROW, count)[1], right, place(NARROW, count)[1])
        said(pen, f"{count:,}", left - 8, place(NARROW, count)[1] + 4, align="right")
    for count, words in ((BUDGET, "budget of runs 1 and 2"), (1, "budget of run 4")):
        height = place(NARROW, count)[1]
        pen.stroke(INK)
        pen.line(left, height, right, height)
        said(pen, f"{count:,}", left - 8, height + 4, INK, "right")
        said(pen, words, right, height - 6, INK, "right")
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(2.5)
    pen.polygon([place(measure, weighed(measure)) for measure in range(NARROW, WIDE + 1)], closed=False)
    for measure, align in ((NARROW, "left"), (WIDE, "right")):
        x, height = place(measure, weighed(measure))
        said(pen, f"{weighed(measure)} lines", x, height - 9, INK, align)
        said(pen, f"{measure} px", x, foot + 17, align=align)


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
            strips.append(kit.section(name, strip(costs), index=f"{index}", note=f"{lines:,} lines to weigh", code=called, minor=True))
            counts.append((f"{index}  {name}", costs.count("weighed"),
                           text(f"{costs.count('reused')}", color=RED if "reused" in costs else INK), costs.count("degraded")))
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
                kit.section("One swell, four runs", canvas(swell, height=140), *strips,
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
                kit.section(f"{len(shown)} ways to break in {WIDE - NARROW + 1} measures", kit.comparison(shown, classes="ways"),
                            note="A block is a word, the upright the least of its measures.", code='text_wrap="pretty"'),
                kit.section("What a frame has to weigh", canvas(load, height=268), code="weighed(measure)"),
                spans=(8, 4)),
            title="A measure that moves",
            subtitle=f"One passage, swept from {NARROW} to {WIDE} px and back in each of four runs, "
                     "and what a live one can reuse.",
            footer="All four runs are made in full before the sheet is drawn, and nothing moves",
        ))

    def draw(self):
        return self.tree
