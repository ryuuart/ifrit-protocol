# The house's pieces: `sigil.kit`

A sheet of specimens is made of pieces, each a function that answers an
element, and `sigil.kit.STYLESHEET` is the stylesheet that styles them
all. The tree is given the stylesheet, or in a sketch the outermost element is
(`return kit.stage(..., stylesheet=kit.STYLESHEET)`), and with it the look's
ground, colour and type:

```python
from sigil import kit, shapes
from sigil.elements import Tree

def star(**corners):
    def draw(graphics):
        graphics.fill(kit.PALETTE.figure)
        graphics.path(shapes.contain(shapes.star(**corners))(graphics.width, graphics.height))
    return draw

tree = Tree(900, 480, stylesheet=kit.STYLESHEET)
tree.render(kit.stage(
    kit.columns(
        kit.section("One star, two corners", kit.comparison(
            kit.figure(kit.well(star(), height=200), label="Sharp", caption="The star as it is made."),
            kit.figure(kit.well(star(corner_radius=0.12), height=200), label="Rounded", code="corner_radius=0.12"),
        ), note="The same five points.", code="shapes.star()"),
        kit.section("Round the outline", kit.numeral(f"{shapes.star().length():.2f}", caption="units, for a radius of 1")),
        spans=(8, 4),
    ),
    title="Corner shapes",
    subtitle="A corner is turned over by a radius, and says how by its shape.",
))
```

**The look** is ink on warm paper, set in Helvetica on twelve columns.

- *Colour.* `sigil.kit.PALETTE` has them by name: the ground `background`, the
  flat field `cell` a specimen stands on, the ink `foreground` of words and
  `figure` of what is drawn, the grey `ash` of what is said beside, and the
  hairline `rule`, which fills nothing but a track. `warm`, a red, is the one
  accent: it is for what is live, what changed or what is being spoken of, and
  everything else is ink or grey. `rose` is a tint to lay behind something in
  the accent. `cool`, a dark grey, and `sky`, a middle one, are for further
  bars, dots and shapes that a sheet must tell apart. A sheet has one very large
  figure in the accent, and any other large number on it is ink
  (`color=kit.PALETTE.foreground`, or `minor=True`): of two in red neither is the
  one spoken of.
- *Rules.* A heavy one lies over a section and under the title of a sheet that
  opens with none, and a hairline between the rows of a table.
- *Type.* A large tight title, one very large figure where a sheet is about a
  value, a bold heading of 15 units, and small lines of 11 to 13 beside them: a
  note, a label, a caption, and code in a face of one width. All of these are in
  the look's own face, whatever face the sheet is set in. Figures in a table and
  a figure that is live are all of one width.
- *The title* keeps to one line over the first eight columns: it is 64 units
  high, 48 where it is longer than 26 letters and 38 where it is longer than
  34. Those are sizes for a sheet about 1200 wide, and a wider one has room for
  `rule(".title", font_size=72)`, or `.title.long` where the title is that.
- *A dark field* is for what gives off light, which paper cannot show:
  `kit.well(..., dark=True)` is one dark module of a sheet that stays paper, and
  what stands in it is set light on dark, in the colours of `sigil.kit.DARK`.
  Type in a gradient or in colours of its own stands on whichever field keeps
  clear of both ends of it, the palest part and the darkest. A colour that is
  dark enough for paper on the whole may still have an orange in it that small
  type is lost in there.
- *A scene* stands in soft light on a ground of its own, one module of the
  sheet: `sigil.kit.studio`, below.

**What a piece says may be a signal** or a computed, its words and its values
alike, so a sketch whose body runs once makes each piece once and the piece
follows what it was given:

```python
from math import sin

from sigil import kit, sketch, use_time
from sigil.signals import computed

@sketch(size=(480, 320))
def loudness():
    time = use_time()
    level = computed(lambda: 0.5 + 0.4 * sin(time()))
    reading = computed(lambda: f"{level():.0%}")
    return kit.stage(
        kit.numeral(reading, caption="of the loudest"),
        kit.meter(level, "Load", reading),
        kit.timeline([0, 0.25, (0.5, "half"), 0.75, (1, "whole")], at=level),
        title="Loudness", stylesheet=kit.STYLESHEET,
    )
```

What frames a sheet:

- `sigil.kit.stage(*content, title, subtitle, footer)` is the whole
  surface: a title with its subtitle beside it, from the ninth column on or
  under it where there is no room, over content that takes the
  room left. A heavy rule lies under the title, or the rule of the section the
  content opens with, and a hairline over the footer; `ruled=False` draws
  neither.
- `sigil.kit.columns(*parts, spans=(8, 4))` sets parts side by side on the
  sheet's twelve columns, each as many of them wide as `spans` says, or all
  of one width. What comes to more than twelve goes on in a further row.
- `sigil.kit.section(heading, *content, index, note, code)` is content under a
  rule and a heading, a sentence beside the heading and the words of code that
  made it at the far edge. `index` is a number before the heading, light on ink. `minor=True` is the lesser register, under a thin
  rule, for a part of a section or of a well.
- `sigil.kit.comparison(*figures)` sets figures side by side in columns of
  one width, all in one row, or `columns=3` to a row where there are more.
- `sigil.kit.figure(*content, index, label, code, caption)` is content under its
  name, with the setting that made it, over its caption. The setting stands
  under a well, an image or a canvas, so the wells of a comparison start at one
  height, and over content of any other sort. A specimen has both, the code first
  and then a sentence of what that does. `index` is the number it
  is spoken of by, light on ink. A picture with a name and a remark is a
  `figure` round a `well`.
- `sigil.kit.well(*content)` is the flat field a specimen is shown on. An
  element stands at its centre, or where `place` says (`"start"`,
  `"end stretch"`: down, then across, as CSS `place-items` reads them); a
  function of a graphics is a canvas over all the room inside its padding.
  `dark=True` makes it a dark one.
- `sigil.kit.panel(*content, eyebrow, title, note)` is a flat field with a
  small line, a title and a note at the title's far edge, and
  `sigil.kit.title_card(title, eyebrow, subtitle, notes)` a title between
  its lines with notes ranged at the far edge. Both take `ruled=True`.
- `sigil.kit.instrument(picture, *readings, picture_label, readings_label)`
  is a picture beside a panel of what is read from it, and
  `sigil.kit.thumbnail(*content, size=(320, 180), width=160)` is content
  laid out at one size and shown at another.

What shows a value. A share is a number from 0 to 1, and one beyond
either end is read as that end:

- `sigil.kit.numeral(value, unit, label, caption)` is one figure as large as a
  sheet has them, in the accent: the value the sheet is about. Three digits and
  a sign fit four columns of a sheet 1200 wide, and more than four characters
  are set smaller. Its first stroke starts at the edge of the column, and its
  unit stands as far from a 1 as from an 8. `minor=True` is a smaller one in ink, for one of several. A
  keyword of type (`font_size`, `letter_spacing`) is of the figure, `color` of the
  figure and its unit, which with `"currentcolor"` are in the colour of the
  words round them, and any other keyword is of the box round it all. A figure of
  one digit or two leaves most of its columns empty: `aside=` is what stands in
  that room, a small table of what was counted or a drawing of what was measured,
  and ends level with the figure's foot.
- `sigil.kit.table(rows, heads=, marked=, left=)` is rows under hairlines, the first
  column at the left and the others ranged right, but for those whose places,
  counted from 0, are in `left`: a column of words is ranged left with its head. A
  cell is words, a number, a
  signal or an element, and the row in the place `marked`, counted from 0, is
  set in the accent, its code and its captions too; a place with no row is refused. `rows` may be a signal of
  rows, and then the table has the rows it has now. `min_rows=` is how many
  stand from the start, hairlines over nothing until they are filled, so that a
  table that fills keeps its height; any other part that waits for its first
  value holds the height of its full state by a `height=` of its own. The first
  column takes the room the others leave, unless `grid_template_columns` says
  otherwise.
- `sigil.kit.chart(series)` is a line over an axis, with hairlines across it and
  their numbers at the right. A series is values, pairs, a mapping of one number
  to another or a function of x, and several are a mapping of a name to each,
  whose names stand at the ends of the lines in place of a legend. It is told of
  below.
- `sigil.kit.tag(index, name)` is the number a figure or a section has as its
  `index`, the same light on ink, before a name in the row of a table that
  speaks of it, or by itself over a part of a picture. A length in a picture is
  marked by `dimension` of `sigil.plot`, in a plot laid over it.
- `sigil.kit.output(readings)` lists measured values from a dict, each
  name at the left and its value at the right. A value is shown as it is
  given, so Python's own format says how many digits:
  `f"{seconds:.2f} s"`. Here, in a table and in a numeral the hyphen before a
  digit is drawn as a minus.
- `sigil.kit.meter(share, label, reading)` is a bar over its track and
  `sigil.kit.gauge(share, reading)` an arc round one, whose track runs from
  `start` to `end` round a hole whose `inner_radius` is a share of its own.
  `bar=` fills that one's bar. A meter of several shares is one bar in as many
  parts, laid end to end with the ground between them, in the accent, the ink and a
  grey, and `bar=` is then a fill for each. The track says there is a whole that
  could be filled, and `track=False` leaves it out where a bar is only as long as
  what it stands for.
- `sigil.kit.dial(angle, ticks=)` is a hand in a round of ticks, clockwise from
  the right: which way something points, where a gauge is how much there is.
- `sigil.kit.scrollbar(view=, content=, at=)` is a thumb as long as the
  share the view shows, `at` a share of its way along; `orientation` may
  be `"horizontal"`.
- `sigil.kit.timeline(marks, at=)` is a rail with a tick at each `(share, name)`
  and a lesser one at each bare share, marked across at the share `at` where it
  stands now. A name is centred under its tick, and at either end of the rail
  ranged to that end. A ruler is one too.
- `sigil.kit.strip(marks)` is a mark for each of many items, a colour or
  `(colour, share)` for one that stands as high as a share of the strip. The
  marks lie on whole units with one between, so that hundreds of them are as
  even as three.
- `sigil.kit.legend(entries)` is a list
  of `(colour, name)` or `(colour, name, note)`, and
  `sigil.kit.console(rows, visible=)` the last rows of a list, each text or
  `(text, level)`: the stylesheet sets `warn` and `fail` in the accent, and
  `levels=` colours any other. Either may be given a signal of its list.
  A signal of rows here and in a table is followed as `each` follows its items:
  `None` is no rows, two equal rows are two, and a row that cannot be hashed, as one
  that holds a list, is refused.
- `sigil.kit.ticker(*content, scrolled=, gap=)` is a row that runs past a
  window with no seam. `scrolled` is how many units it has run to the
  left, and the loop is as long as the row is laid out.

```python
level = 0.5 + 0.4 * math.sin(time)
kit.table([("01", 0.42, "12.5 px"), ("02", 1.08, "8.0 px")], heads=("ball", "speed", "radius"), marked=1)
kit.table([(kit.tag(1, "Halo"), "under it", 0.14), (kit.tag(2, "Rim"), "within", 0.09)], heads=("", "where", "share"), left=[1])
kit.numeral(3, aside=kit.table([("Ring, Bar", 552), ("Bar, Pill", 543), ("Pill, Ring", 81)], heads=("in common", "square units")))
kit.meter(level, "Load", f"{level:.0%}", bar=kit.PALETTE.cool)
kit.meter((0.52, 0.21), "Text", "112.3 KiB", bar=(kit.PALETTE.figure, kit.PALETTE.ash))
kit.gauge(level, f"{level:.2f}", start="-180deg", end="0deg", inner_radius=0.6)
kit.timeline([(unit / 4, f"{unit}") for unit in range(5)], at=level)    # a ruler from 0 to 4
kit.strip([kit.PALETTE.warm if place % 7 == 0 else kit.PALETTE.figure for place in range(120)])
kit.console(log, visible=5, levels={"cue": kit.PALETTE.sky})
kit.ticker("DOOR OPEN", "REVISION 12", scrolled=40 * time, gap=18)
```

**A chart.** The shortest call is a whole one: a line in ink from the first datum
to the last, a tick wherever there is room for its words, and nothing out past the
ends of it. What it is told says what the sheet is about:

```python
from math import exp

from sigil import kit, scales

def falloff(radius):
    return lambda distance: exp(-distance * distance / (2 * radius * radius))

kit.chart([3, 5, 4, 7])
kit.chart([36, 80, 36, 80], curve="step-after", at=3, marked=True, height=140)
kit.chart({"near": falloff(2), "broad": falloff(14)}, x=(0, 40), marked="broad", names_at={"near": 2, "broad": 14})
kit.chart({"thin": 3, "medium": 5, "wide": 9}, kind="bar", marked="wide")
kit.chart(lambda size: 1 + size * size / 16, x=(0, 120), x_ticks={0: "0 px", 60: "60", 120: "120 px"},
          y=scales.log((1, 1000)), y_ticks=(1, 10, 100, 1000), y_tick_format=",")
```

- `kind` is `"line"`, or `"bar"`, a bar for each datum of one series, from a line
  at zero, with its value written at its end. Where the values would run into one
  another, there are numbers beside the bars in their place, as there are where
  `y_ticks` asks for them. Bars run across where the names come second,
  `[(3, "thin"), (5, "wide")]`, the first of them topmost, and that is the way for
  names that are long: under upright bars those there is no room for are left out.
- `curve` is a plot's: `"linear"`, `"monotone-x"`, `"step"`, `"step-before"` or
  `"step-after"`.
- `marked` is what is spoken of, in the accent: the name of a series or of a bar,
  or `True` for the only series. The other series are ink and then greys. A name
  that none of them has is refused, here and in `names_at`.
- `at` is where it stands now: a dot on every line, and an upright through it
  where the lines go on. A series, `at` and `marked` may be signals.
- `names_at` puts a name beside its line at that x, one for all or a mapping of
  a name to its own. Left out, the names stand past the ends, clear of one another
  and broken into lines where they are long, and the numbers at the left.
- `x` and `y` are a plot's scales or domains, so `scales.log` goes by tens.
  `x_ticks` and `y_ticks` are about how many, the values that have one, or a
  mapping of a value to its words, and with `()` there is no axis.
  `x_tick_format` and `y_tick_format` are how a number is written, and `y_margin`
  the room the numbers beside the chart take, in units, for one that stands still
  while they grow or ends where another does.

What none of that says is said with `sigil.plot`, which it is made of. Layers, or
functions of a graphics and the plot's field, come after the series and are drawn
over it, under the names and the dots, and the chart is as wide as they and the
series need; a layer given as a series is drawn as it is:

```python
from sigil import kit
from sigil.plot import area, label, line, rules

kit.chart(area([4, 9, 6, 8], fill=kit.PALETTE.rose), line([4, 9, 6, 8]), at=3)
kit.chart([159, 180, 236], rules(y=300, stroke=kit.PALETTE.foreground),
          label("budget", 0, 300, text_align="left", offset=(0, -6)))
kit.chart({"held": [1, 2, 4], "asked for": line([2, 3, 4], stroke=kit.PALETTE.ash, stroke_dasharray=(3, 2))})
```

It fills the room it is given and is 300 by 150 where nothing decides its size. On
a dark field it is light on dark, as the pieces are; there `place="stretch"` has a
well give it all its room.

What shows code. `sigil.kit.source(call)` is the words a `lambda` is written
in, so a specimen is labelled by the call that made it and the two never part. Of a
function or a method with a name it is the lines, from the margin on, without the
sentence that documents it and without what decorates it. Both are the words that
are running, though the file may have been saved with others since.
`sigil.kit.listing(*lines, marked=)` is lines of code with the words that
do the work in the accent, which is `accent=kit.DARK.warm` where the lines stand
in a dark well:

```python
CALLS = [lambda: blur(badge, 3), lambda: invert(badge)]

kit.comparison(kit.figure(image(call(), width=200, height=120), code=kit.source(call)) for call in CALLS)
kit.section("Ask the scene", kit.listing("met = scene.raycast(x, y)", "met[0].point", marked=("raycast", "point")))
kit.section("The step, as it is written", kit.listing(kit.source(hatch), marked="clip"))
```

**A scene.** `sigil.kit.studio(*things, reach=, floor=)` is a `scene` in a
photographer's studio. What a smooth surface looks like is what it mirrors, so
its light comes from panels that are there to be seen. Each `sigil.kit.LightPanel`
is said once, and is both a lamp, which lights and casts, and a bright shape with
an edge in the surroundings, where the lamp stands. Every sketch that stands in it
is lit alike:

```python
from sigil import kit
from sigil.world import camera, material, sphere

kit.studio(sphere(0.8, material=material("#1b1b18", roughness=0.3)), camera((0, 3, 6), fov=0.5),
           reach=1.5, floor=-0.8)
```

- `reach` is how far the subject comes from its middle, which is `target`, the
  middle of the scene unless it is said. The panels are as many times farther off
  and larger, so a subject of any size is lit alike; at 1 their lengths are units of
  the scene.
- `floor` is how high a ground lies for the subject to throw its shadow on, and
  without it there is none. `ground` is its colour, and what a mirror sees below
  with a floor or without, so a scene that brings a floor of its own says the colour
  of that.
- `panels` are the light there is, by name. `sigil.kit.LIGHT_PANELS` is what it has
  otherwise: a key at the left of the camera and above it, a tall strip across from it,
  a strip behind for an edge of light, a bank overhead and a broad dim fill at the right.
  The camera looks in between the key and the fill, so what is flat and faces it mirrors
  the dark there.
- `turn` turns them all about the subject, lamps and surroundings by one angle, and
  may be a signal or a computed.
- What else it is given is what `scene` takes. Its `tonemap` is `neutral` unless it is told.

A panel is `LightPanel(azimuth, elevation, distance, width, height, color=,
illuminance=, shadows=)`: where it stands round the subject and how high, as
`three_point` says it, how far off, how large, and how many lux it brings to the
subject. As many from a larger one make a softer shadow and a dimmer shape in the
mirror. One that is left out is gone from the light, from the shadows and from every
mirror:

```python
from sigil import kit
from sigil.kit import LIGHT_PANELS, LightPanel
from sigil.world import World, camera, material, scene, sphere

steel, view = sphere(0.8, material=material(metallic=1, roughness=0.05)), camera((0, 0.6, 6), fov="24deg")
window = {"Window": LightPanel("-70deg", "20deg", 5, 3.2, 3.4, "#c9dcff", illuminance=4000, shadows=True)}

rooms = [
    kit.studio(steel, view, reach=1, turn="30deg"),
    kit.studio(steel, view, reach=1, panels={name: panel for name, panel in LIGHT_PANELS.items() if name != "Over"}),
    kit.studio(steel, view, reach=1, panels={"Rim": LIGHT_PANELS["Rim"], **window}, ground="#2b2a28"),
    kit.studio(steel, view, reach=1, lamps=None),                             # mirrored, and no lamp is lit
    scene(steel, view, kit.studio_lamps(window, reach=1), ambient_intensity=0),             # the lamps alone
    scene(steel, view, environment=kit.studio_surroundings(window, ceiling="#0b0b0c")),     # what is mirrored alone
]
pictures = []
for room in rooms:
    world = World(240, 240)
    world.render(room)
    pictures.append(world.image())
```

The two halves are `sigil.kit.studio_lamps`, a list of rectangles of light, and
`sigil.kit.studio_surroundings`, an `environment`, for a scene that has the other of
its own. `studio` takes either in its place, `lamps=` and `environment=`, and `None`
for none of it. The surroundings say what is between the panels, `ceiling` and
`wall`, which are dark, since a panel is seen by the dark beside it; `white`, the
candela per square metre that white stands for, which a scene with an `exposure` 1000
times as high says 1000 times lower; and the `diffuse` and `specular` of an
`environment`. `studio_surroundings({})` is the room with no panel in it, for lamps
that go their own ways. Nothing in it is brighter than white, so a panel that is
is shown white, and lights by its lamp. The lamps stand near and the surroundings far off,
so on a mirror that is not in the middle, the shine of a lamp and the panel in the
surroundings lie a little apart.

`sigil.kit.three_point` is three bare lights from far off, for a scene that has
no ground and no room. A smooth surface mirrors spots of them and is dark between, so
they are for dull bodies. `sigil.kit.orbit_camera` goes round a subject.

**Restyling.** A piece states no colour, size or distance. It carries a class:
its own name (`.stage`, `.well`, `.title_card`, `.meter`), and for a line of text
the name of the keyword that gave it (`.title`, `.subtitle`, `.footer`,
`.heading`, `.note`, `.label`, `.code`, `.caption`, `.eyebrow`, `.index`,
`.unit`). A measured value is `.output`, in a line that is `.reading`, in a list
that is `.readings`. The parts are classes too: `.header`, a stage's title with
its subtitle in a `.title_row`, `.content`, what a stage holds, `.column`, one part of the columns,
and `.head`, the line over a section or a numbered figure; `.titles`, the
lines of a panel or a title card, `.titled`, a panel's title with its note,
and `.notes`; a numeral's `.number` and `.aside`; a table's `.cell`, with `.measured` after
the first column, `.left` beside it in a column of words, `.heads` and `.marked`;
the `.track` and `.bar` of a meter and a
gauge, each an `.arc` in a gauge; the `.parts` of a meter of several shares, each a `.bar` and a `.part`, `.second`, `.third`, and the `.rest` of the whole; a `.strip`; a dial's `.round` and `.hand`; a scrollbar's
`.thumb`; a timeline's `.rail`, `.marks`, `.mark`, `.tick` and `.now`; a legend's
`.entry` and `.swatch`; a ticker's `.run`. `.first`, `.last`, `.minor`, `.long`, `.longer`, `.far`,
`.under`, `.dark`, `.ruled`, `.horizontal` and `.vertical` stand beside another class, as in `.heading.minor`. A
`.chart` is drawn in its `color` and in variables its rule states: `chart-marked` for the accent,
`chart-second` and `chart-third` for further series, `chart-words` for its numbers and `chart-axis`
for its axis; `variables={"chart-marked": ...}` on a call is another for that one. A rule after
the kit's restyles a piece wherever it stands, a keyword on a call restyles that
one, and `classes=` adds a class of the sketch's own beside the piece's:

```python
stylesheet = [kit.STYLESHEET, rule(".well", background="#ffffff"), rule(".content", gap=40)]
kit.well(draw, height=200, padding=24)
kit.comparison(figures, grid_template_columns="2fr 1fr 1fr")    # the first twice as wide
```

`sigil.kit.stylesheet(palette, spacious=False, plain=True)` is the same look in
another `sigil.kit.Palette`, `sigil.kit.DARK` for a whole sheet that is dark; with a
smaller title and closer margins, for a surface that is filled; or with what a
well holds at its top left, which `sigil.kit.PLAIN_STYLESHEET` is by itself.
`sigil.kit.page_stylesheet(palette, spacious=False)` is it as CSS. A page
that `sigil.kit.page` frames carries the same classes, `.stage`, `.header`,
`.title`, `.subtitle`, `.content` and `.footer`, and its CSS styles the
`.section` with its `.head`, `.heading`, `.note` and `.code`, the `.label`,
`.caption`, `.output`, `.index` and `.number`, and the `.well`, that a page
writes itself. A heavy rule lies under its title unless the first thing in it is
a `.section`, and `ruled=False` draws no rule. The palette is there as custom
properties, `var(--warm)`. A name or a caption that wraps in one figure of a
comparison moves what is under it in that figure alone, so what is to be
compared is written to one length of lines.

## Known limits

- A span takes a colour and no custom property, so the words `sigil.kit.listing`
  marks are of the accent on paper wherever the lines stand. It was meant to
  follow the palette, as the kit's other pieces do. A test should assert that a
  marked word in `kit.well(kit.listing(...), dark=True)` is drawn in
  `kit.DARK.warm`. Until then give `accent=kit.DARK.warm` there.
- The figures of a `sigil.kit.comparison` share no rows, since a grid has no
  `subgrid`: where one name wraps, its well starts lower than the others. The
  parts of all of them were meant to stand level. A test should assert that the
  wells of two figures, one with a name of two lines, have one top.
- `sigil.kit.figure` round a `scene` puts its `code` above it, where that of a well, an image or
  a canvas goes beneath, since it counts those three alone as a picture. A scene was meant to be
  one. A test should assert that `kit.figure(scene(...), label="A", code="x")` has its code
  after the scene, with the class `under`. Until then put the scene in a `kit.well`.
- `sigil.kit.chart` leaves out numbers along x that would touch, and draws all those up y, and
  `sigil.kit.timeline` all of its names, one over another where they do not fit. They were
  meant to be left out as those along x are. A test should assert that no two of the numbers of
  `kit.chart([0.1, 0.9, 0.4], y=(0, 1), y_ticks=4, height=60)` overlap. Until then state fewer
  `y_ticks`, and names for the ends of the line alone.
- The name that `sigil.kit.chart` puts beside a line at `names_at` is kept clear of the other lines at that one x and not over
  the width of its words, so a line that comes down a little further on runs through it. It was meant to be clear of them all. A
  test should assert that in `kit.chart({"near the ground": [(0, 0), (10, 0)], "far": [(0, 9), (4.6, 9), (5, 1), (10, 1)]}, names_at=4)`
  the second line crosses no letter of the first name. Until then choose the x of a name where it has room.
- `sigil.kit.numeral` with a unit and a `color`, `kit.numeral(7, "m", color="red")`, raises a `TypeError` about `replace()` in the body of
  a sketch that is a function, where an element is a thing. Either alone is right, and so is the call outside a body. The colour was
  meant to be of the figure and its unit. A test should assert that such a sketch draws both in red. Until then state it by
  a rule for what both are, `rule(".number", color="red")`, or put the unit in the caption.
- `sigil.kit.columns` takes `grid_template_columns` and still has each part go across so many of twelve, so `kit.columns(a, b,
  grid_template_columns="808px 1fr")` stands the two one under the other. It was meant to be refused, since `spans` says how wide the
  parts are. A test should assert that a `TypeError` names `spans`. Until then use a `grid`.
- `sigil.kit.chart` with a `y=` that its numbers go past draws them past its box, over what stands above and beneath it. It was
  meant to end at the ends that it was given. A test should assert that `kit.chart([0, 1, 0], y=(0.8, 1), height=100)` paints
  nothing under its box. Until then hold the numbers to those ends, or put it in a box with `overflow="hidden"`.
- `kit.chart(values, at=signal)` has room at its right for the dot of `at` only while that holds a value, so
  the chart grows by some units when it is `None` and shrinks again after. It was meant to keep one
  size. A test should assert that the axis ends in one place with `at=None` and with `at=1`. Until then
  let `at` stay at an end, and not at `None`.
- `kit.chart` writes the name of a series only where its line comes to the right edge: `kit.chart({"near": [(0, 0), (14, 0.5)]},
  x=(0, 20))` keeps the room for the name and leaves it bare. The name was meant to stand past the end of the line, wherever that
  is. A test should assert that `near` is written. Until then say where it stands, `names_at=14`.
- `sigil.kit.studio` shows the shine of each panel twice in what is smooth: the lamp is mirrored
  as a rectangle, and so is the panel in the surroundings, one over the other, so a black
  varnish has the two added up. It was meant to be mirrored once. A test should assert that the
  mark of a panel in a smooth black ball is no brighter with the studio's lamps and surroundings
  together than with the brighter of the two alone. Until then give `environment=` the
  surroundings of the panels that are only to be mirrored, `studio_surroundings({...})`, or
  `lamps=None`.
- The `period` of `sigil.kit.orbit_camera` is a number of seconds alone, and
  `"2s"` is Python's own `TypeError`. It was meant to be a length of time as
  the durations of `sigil.motion` are. A test should assert that
  `orbit_camera(1, period="2s")` is `orbit_camera(1, period=2)`, and `"-2s"`
  goes the other way round.
