# Plots: `sigil.plot`

`sigil.plot` draws data by two scales, in whatever box layout gives it. It
is an extra, imported by its own name: nothing else in the package needs it
but `sigil.kit.chart`, which is a plot in the house's look. `plot(...)` is one element, made of the layers it is given,
the first beneath:

```python
from sigil import scales
from sigil.elements import Tree
from sigil.plot import area, axis, bars, dots, line, plot, rules

trials = [{"dose": 2, "response": 11}, {"dose": 90, "response": 24}, {"dose": 4000, "response": 61}]

tree = Tree(900, 260, padding=20, gap=20, background="#0e1013", color="#ede9e0", font_size=11)
tree.render([
    plot(axis("x"), axis("y", grid=True), area([3, 5, 4, 7]), line([3, 5, 4, 7]), flex_grow=1),
    plot(axis("x"), axis("y"), bars({"Staghorn": 45, "Holly": 41}, corner_radius=2), flex_grow=1),
    plot(axis("x", label="dose"), axis("y"), rules(y=20), dots(trials, x="dose", y="response", radius=4),
         x=scales.log((1, 10_000)), flex_grow=1),
])
```

- `line`, `area`, `bars` and `dots` draw data; `rules(x=, y=)` draws a
  line across at a value, `label(words, x, y)` sets words at one, and
  `axis("x")` or `axis("y")` is an axis, with `grid=True` for a line
  across at every tick. An axis is drawn only where it is asked for
- Data is pairs, values alone (at 0, 1, 2 and on), a mapping, a NumPy
  array, or records with `x=` and `y=` naming what is read from each: a
  key, an attribute, a place in a sequence, or a function. A `line` and an
  `area` also take a function of x, read once for as long as the x scale is the
  same. `None` and a number that is not finite
  leave a gap, and stretch no scale
- `x=` and `y=` are scales or domains: `(0, 100)`, two dates, or a list of
  names. The range is the plot's box, whatever the scale says. One left out
  is found from the data, rounded outward to a tick, and what `bars` stand
  on is a scale of names. Bars run across where the names are the y
- `fill=` and `radius=` on `bars` and `dots` may be functions of the
  record. `base=` on `area` and `bars` is what they are measured from, so a
  function that answers the sum so far stacks one layer on another
- `shape_rendering="crisp-edges"` on a `line` or `bars` lays what is level or
  upright on whole units, so that every bar is as wide as the next and a flat
  line is as dark as another. What slopes is where the data puts it
- A `width`, a `stroke_width`, a `radius` or a `corner_radius` below 0 and
  `samples` below 1 are refused where the layer is written

`flush=True` on an `axis` keeps the words at its ends within them, so nothing
stands out past the plot there. `background=` on a `label` or an `axis` is laid behind its words and hides
what is drawn before them, and `padding=` the room it has round them.
`offset=` stands an axis that many units off the edge of the plot it is at, and
`text_align="right"` on an axis of y has its words end in one line. An
axis that stands over the data, by `at=`, comes after what it covers.

The axes find room inside the box for their own words, so the field moves
as the words change; `axis("y", margin=40)` holds it still. However much they
ask for, a fifth of the box is left to the data. Nothing states a
colour or a size: a plot is drawn in the `color` and type of where it
stands, behind the data more faintly, and carries the class `plot` for a
rule to style. A colour a layer is given may be `var("name", fallback)`, which
has its value where the plot stands. It shrinks and grows with its box, and is 300 by 150 where
nothing else decides its size. Where data leaves its domain it is drawn outside the axes
unless `clip=True`.

**A drawing to measure** is a plot whose units are its own. `view_box=(left, top,
width, height)` takes the place of `x` and `y`, as SVG's `viewBox` does: y runs down,
one unit is as long across as down, and what it names is as large as there is room
for, in the middle of it. A drawing as large as it is told, or laid over a picture
that has a size already, says instead where 0, 0 stands in its box and how many units
of the page one of its own is: `origin=(164, 34), unit=4.5`. `path(outline)` draws a `sigil.Path` in those units,
`dimension(length, start, end)` marks a length from one place to another, and every
other layer is as it was: `label` sets words at a place, `dots` marks one, `rules`
is a grid and `axis` numbers its edge:

```python
from sigil import Path, kit, shapes
from sigil.plot import axis, dimension, dots, label, path, plot, rules

plate = shapes.xywh(0, 0, 80, 50, corner_radius=14, corner_shape="bevel")

plot(path(plate), view_box=(-10, -10, 100, 70))
kit.well(plot(
    rules(x=range(0, 81, 10), y=range(0, 51, 10), stroke=kit.PALETTE.rule),
    axis("x", ticks=range(0, 81, 40), flush=True),
    path(plate, fill=kit.PALETTE.background, stroke=kit.PALETTE.figure, stroke_width=3),
    path(Path.line(0, 0, 80, 50), stroke=kit.PALETTE.ash, stroke_dasharray=(3, 3)),
    dimension("80", (0, 0), (80, 0), offset=10),
    dimension("14", (0, 0), (0, 14), anchor="left", offset=6, color=kit.PALETTE.warm, font_weight=700),
    dots([(40, 25)], radius=4),
    label("the middle", 40, 25, text_align="left", offset=(8, 0), background=kit.PALETTE.background, padding=(1, 4)),
    view_box=(-12, -12, 104, 74),
), height=260, place="stretch")
```

- The width of a line, its dashes, a radius and the size of type are units of the
  page there too, so a small thing drawn large has no thicker an outline
- `path` is a line, or filled where `fill=` is stated and drawn round only where
  `stroke=` is too. As a drawing it has a `view_box`, or an `origin` and a `unit`:
  `plot(path(outline), view_box=outline.bounds())` is the whole of it. In a plot of
  data its points are values, on linear scales and y upward, and each scale is
  stretched apart from the other. `shape_rendering="crisp-edges"` lays what is level or
  upright in it on whole units, for a ruler, a tick or a guide
- `dimension` has its words over it, and at the right of one that is upright, or on
  the side `anchor=` says, `"top"`, `"bottom"`, `"left"` or `"right"`. `offset=` stands
  it that far off the two places to that side, clear of what it measures. Words along
  a line that slants lie along it, and with `None` there are none. A number is written
  to four places at most, below 0 with a minus sign. `color=` and any of the text style
  are its own. Two that meet share the tick between them, and one between two places
  that are one is that tick. A place may be a date or a name, where the scale is
- `origin` is a length or a share either way, `("50%", 40)`, the corner at the top left
  unless stated, and `unit` is 1 unless stated: `plot(dimension("40", (20, 9), (60, 9)),
  origin=(0, 0), position="absolute", inset=0)` marks a picture in units of the page
- A layer holds values. A length that changes is a layer made again, which the plot
  follows: `computed(lambda: dimension(wide(), (0, 0), (wide(), 0)))`. A signal or a function
  given to `dimension` or `label` itself is refused
- What none of these draws is a function of the graphics and the field, where
  `field.at(x, y)` is a place of the page. Such a function may draw otherwise each
  time, so a plot with one is painted in every frame, and a still sheet says as much as
  it can by the other layers. A plot of its own laid over a picture made
  of elements (`position="absolute", inset=0`) marks that one

Layers hold what they read and not the list they read it from, so a plot
made each frame from the same data equals the last and is painted from
its recording. Any function of a graphics and the field, which has `x`,
`y`, `left`, `top`, `right`, `bottom`, `color` and `at(x, y)`, is a layer
too, and is called at every paint. `field.paint(colour)` there is what a
variable comes to. A layer that is to be equal when it is made again, as those
here are, is a frozen dataclass on `Layer`, which says its values, its `paint`
and the `margins` it asks for outside the field. A line's
`place(field, x)` is where it stands at an x, and the angle it goes on at. The
layers, one or a list, and the scales may be signals, and the plot follows them.
`paint(graphics, *layers, within=)`,
from the same module, draws a plot on a graphics with no tree, in its
fill and its type.

## Known limits

- A signal or a function given to `rules` of `sigil.plot`, or as the `label=` of an
  `axis`, is refused in words that name neither, such as those of a subtraction. It was
  meant to be refused as by `dimension`. A test should assert that `rules(y=signal(1))`
  and `axis("x", label=signal("time"))` say `computed(lambda: rules(…))` and
  `computed(lambda: axis(…))`. Until then give the plot the layer so.
- The `margin` of an `axis` of `sigil.plot` holds the side the axis stands on and not the two at its ends, which
  widen when a number comes near one: an axis of x from 0 to 100 leaves the field 13 units narrower with a tick at 100 than with
  its last at 97. The field was meant to stand still with it. A test should assert that `field.right` is one place for both.
  Until then say `flush=True`, which keeps those numbers within the field.
