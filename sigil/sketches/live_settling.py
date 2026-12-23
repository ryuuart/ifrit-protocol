"""A passage whose measure moves, set four times over, with what its last frame cost printed under each.

A measure that swells asks for the same words to be broken again at every
frame. A passage that says it is live keeps each setting by its measure, so
a measure already crossed costs no break decision: the frame is counted as
reused. A budget is how many lines the breaker may weigh in one frame, each
a run of words that fits the measure. A passage that would need more is
filled line by line instead: the frame is counted as degraded, and nothing
of it is kept. A passage that is not live decides its breaks at every frame.

The keeping and the counting are done here, in ``sweep``. The swell is run
in full, one unit at a time, before anything is shown, so the figures are
counted rather than stated, and the passage in each well is the last
frame's own.

EDIT THESE FIRST
  NARROW, WIDE — the measures the swell runs between.
  BUDGET — how many lines a frame may weigh.
"""

from bisect import bisect_right

from sigil import kit, sketch
from sigil.elements import Tree, rule
from sigil.text import layout

NARROW, WIDE = 150, 230
BUDGET = 4000

PASSAGE = ("A measure that animates is one input of a run of layouts rather than a question somebody asked once, "
           "and the block that knows so keeps the break decisions it has already made.")
TYPE = {"family": "'Iowan Old Style', Georgia, 'Times New Roman', serif", "size": 11.5}
INK = "rgb(84% 85% 88%)"

SHEET = [
    kit.PLAIN_SHEET,
    # The interface face in its cut for small sizes, and for the title in its larger one.
    rule(":root", family="system-ui", variations="'opsz' 17"),
    rule(".title", letter_spacing=-0.4, variations="'opsz' 28"),
    rule(".header", gap=8),
    rule(".content", gap=24),
    rule(".heading, .code", family="Menlo, monospace"),
    rule(".hairline", display="none"),
    rule(".comparison", gap=16),
    rule(".well", padding=6),
    rule(".reading", display="grid", grid_template_columns="92px auto", justify_content="start"),
    rule(".output", family="system-ui", letter_spacing=0.5),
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
    """The last frame of a swell out and back and then to ``last``, and its report; live where it has a budget."""
    live, kept = budget is not None, {}
    for measure in (*range(NARROW, WIDE + 1), *range(WIDE, NARROW - 1, -1), last):
        setting = kept.get(measure)
        reused, degraded = setting is not None, live and weighed(measure) > budget
        if not reused:
            setting = layout(PASSAGE, width=measure, wrap="wrap" if degraded else "pretty", **TYPE)
            if live and not degraded:
                kept[measure] = setting
    return setting, {"Live": "yes" if live else "no", "Reused": int(reused), "Degraded": int(degraded)}


def case(title, measure, budget, note):
    """One swell: its last frame in a well under its name, and beside it the report of that frame."""
    setting, report = sweep(measure, budget)

    def draw(graphics):
        graphics.fill(INK)
        graphics.text(setting, 0, setting.baseline)

    declared = "no live()" if budget is None else f"budget {budget}"
    return (kit.figure(kit.well(draw, height=170), label=title, code=f"{measure} px · {declared}", caption=note),
            kit.output(report))


@sketch(size=(1100, 590), capture_at=0.05)
class LiveSettling:
    def setup(self):
        passages, reports = zip(
            case("NARROW / LIVE", NARROW, BUDGET, "Return to a width already crossed."),
            case("WIDE / LIVE", WIDE, BUDGET, "The same text, given more measure."),
            case("WIDE / STATIC", WIDE, None, "The input moves, but live is not declared."),
            case("WIDE / ONE CANDIDATE", WIDE, 1, "A budget too small for optimization."),
        )
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.tree.render(kit.stage(
            kit.comparison(passages),
            kit.section("MEASURED / AFTER THE RETURN SWEEP", kit.comparison(reports)),
            title="What a moving paragraph can reuse",
            subtitle=f"One passage, swept from {NARROW} to {WIDE} px and back · "
                     "identical words and type in all four runs",
            footer="Reused counts cached break decisions; degraded counts blocks sent to the greedy breaker. "
                   "Reports come from the final drawn frame of each sweep.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
