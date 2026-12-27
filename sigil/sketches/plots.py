"""A plot is a scale for each measure, a mark that carries it, and what it is read against. Each choice finds something, and each can say what is not so.

All of it is drawn from one table of forty-three worlds, `plots/worlds.csv`, which stands whole at the foot. Titan is red from top to bottom
and no other world is. At the head the days a body takes to go round are set against how far off it is, on even scales and then on
logarithmic ones; under it come every scale, every mark, five ways to tell one row, four sets with one summary, the axes, and the questions.
Point at a dot of the head for what it says, and drag along the lines of "What share is the red of the black?" to be asked yourself.

EDIT THESE FIRST, a word or a number each
  FOLLOWED: the world that is red, in plots.worlds. The table is `plots/worlds.csv`.
  EVEN, LOGARITHMIC, WAY: how far the head goes from one to the other, and when, in plots.law.
  asked: the questions, each with its right scale and its wrong one, in plots.scaling. CUTS: the densities where a world is another sort of thing.
  MARKS, VARIABLES, FALSE, SHORT: what is crossed with what, where it says what is not so, and where too little, in plots.marks.
  CHANNELS, PAIRS: the ways of telling, and the five questions, in plots.told.
  RINGS, ICE, PULLED_ROUND, CLIMB: the limits that are marked, and how the foot of the bars climbs, in plots.axes.
  QUESTIONS: what the table is asked, in SQL and in Python, in plots.asked.
"""

from sigil import kit, sketch, use_time
from sigil.elements import rule

from plots import asked, axes, law, marks, quartet, scaling, told

STYLESHEET = [
    kit.STYLESHEET,
    rule(".content", gap=34),
    # Two scales to a row, each its question, the picture that answers it and one that does not.
    rule(".scales", display="grid", grid_template_columns="1fr 1fr", column_gap=30),
    rule(".scale", display="grid", grid_template_columns="112px minmax(0px, 1fr) 196px", column_gap=16, padding=(10, 0, 14), border_width=(1, 0, 0, 0), border_color=kit.PALETTE.rule),
    rule(".question", font_size=13, font_weight=700, line_height=1.15),
    # The marks down, what they are given across, and the measures down with the ways of telling them across.
    rule(".crossing", display="grid", grid_template_columns="56px repeat(5, minmax(0px, 1fr))", column_gap=20, row_gap=14),
    rule(".ways", display="grid", grid_template_columns="110px repeat(5, minmax(0px, 1fr))", row_gap=10, align_items="start"),
    rule(".code.word", font_size=13, font_weight=700),
    rule(".holds", color=kit.PALETTE.foreground),
    rule(".code.made", font_size=9.5),
    rule(".code.wrong", color=kit.PALETTE.ash),
]


@sketch(size=(1440, 7970), capture_at=10.8, pixel_ratio=2)
def plots():
    time = use_time()
    return kit.stage(
        *(part for section in (law, scaling, marks, told, quartet, axes, asked) for part in section.stage(time)),
        title="Plots", subtitle="Forty-three worlds in one table. What a scale finds, what a mark claims, and what each gets wrong.",
        footer="Orbits, sizes and masses: ssd.jpl.nasa.gov and nssdc.gsfc.nasa.gov. Densities are worked out from them. How well a mark is read: Heer and Bostock, 2010. Not shown, for want of a word: a key made from a scale, "
               "so those of the tones are laid by hand, and a histogram on a logarithmic axis, since a bar has a middle and no two edges.",
        stylesheet=STYLESHEET)
