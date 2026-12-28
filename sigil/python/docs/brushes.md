# Brushes: `sigil.brush`

A natural-media brush paints a path by putting a tip down many times along
it, each time a little otherwise, as charcoal, a wet brush or a spray can
does. A pen's `stroke` is one even line; this is the other kind.

```python
from dataclasses import replace

from sigil import Graphics, brush, shapes

graphics = Graphics(480, 300)
graphics.stroke("#3a2f2a")
line = shapes.curve([(30, 90), (160, 40), (300, 130), (450, 60)])
brush.paint(graphics, line, brush.charcoal)                              # in the pen's stroke colour
brush.paint(graphics, shapes.circle(radius=60, x=120, y=210), brush.ink, color="crimson", size=18)

soft_lead = replace(brush.pencil, size=5, density=0.8)                   # another, from a stock one
brush.paint(graphics, shapes.curve([(230, 250), (330, 180), (450, 240)]), soft_lead,
            pressure=(0.2, 1, 0.4), seed="b", end=0.7)                   # painted seven tenths of the way
```

`sigil.brush.paint(graphics, path, brush)` is the whole of it. `color=` is
the pen's stroke colour unless given, and is refused where that is none or
a gradient; its alpha fades the stroke as a whole. A pen's stroke is black
until it is told another, in an element's `canvas` too, whose colour is the
pen's fill alone. `size=` is the brush's own unless given. The same call
paints the same stroke, and another `seed` another by the same brush, a
negative one its own. `start` and `end` are the part of the path that is
painted, as shares of each subpath, so a stroke is written while it is
watched by moving `end`, and a part that holds nothing, such as `end=0`,
lays nothing. Each subpath is a stroke of its own: a line that goes nowhere,
or a point that is closed, is one dab, and a `move_to` alone leaves no mark.

The stock brushes are `sigil.brush.pencil`, `ink`, `nib` (a broad pen held
at one angle), `marker`, `charcoal`, `pastel`, `crayon`, `dry_brush`,
`watercolor` and `spray`.

A `sigil.brush.Brush` is a value, and `dataclasses.replace` makes one of
another. `size` is its width in the pen's units and every other length a
share of it, so `size` alone makes it larger:

- **The tip.** `tip` is what is put down: a path, filled; an image or a
  graphics, whose colours the stroke's multiplies, so draw it white to have
  it take the colour; or nothing said, for a disc, solid as far out as its
  `hardness`. `dab` is how large it is, `roundness` how tall it is for its
  width, `rotate` its angle, which turns with the path unless `follow` is
  false
- **Where it lands.** `spacing` is how far one dab is from the next, as a
  share of the dab, which closes up as the brush narrows, or in units,
  `"2px"`, which stays as it is. `jitter` is how far a dab may stand along
  the path from its place, as a share of the spacing, `count` how many land
  at each place, and `bristles` how many stand side by side across the
  brush. `scatter` is how far a dab may stray, spread evenly over the
  `"radius"`, so that dabs gather about the path, or with
  `scatter_over="area"` as thick at the edge as in the middle. `offset`
  stands a dab off its place the way the pen leans, which is the stroke's
  `azimuth`. `density` is how likely it is to land, and `streak` how long a
  bristle goes on landing or missing
- **How it covers.** `flow` is how much one dab covers, and dabs laid over
  one another build up. `opacity` is how much the stroke covers as a whole,
  however its dabs overlap, and `blend_mode` how it meets what is beneath.
  `paper` is a paint that lets the stroke through where it is opaque: the
  tooth of a paper, as an image's `pattern()`. It is laid from the pen's
  origin, so every stroke drawn from one place shares it, and it moves
  where the pen is moved

`sketches/brushes.py` shows what each of these settings changes by itself,
under each thing that a hand tells.

**The hand.** `pressure=`, `speed=`, `tilt=`, `azimuth=` and `twist=` are
what the hand did: one number for the whole path, or a run of them spread
evenly along it, or standing at the distances given as `at=`. `time=`,
when the hand was at each of them, stands in the place of `speed=`, which is
then worked out from it in units a second, starting from rest and smoothed;
giving both is refused. Where no
pressure is said the brush presses as its own `pressure` has it, which is
what gives a stock stroke its ends. A setting answers the hand through a
`sigil.brush.Drive`, in the setting of its name that ends in `_by`:
`size_by=Drive("pressure", (0.3, 1))` is three tenths of the size at no
pressure and all of it at full. `size_by` drives the whole brush and
`dab_by` the dab alone, its lanes, scatter and spacing staying; `spacing`,
`offset`, `scatter`, `density`, `flow`, `roundness` and `rotate` have each
one of their own. A drive reads `"pressure"`, `"speed"`,
`"tilt"`, `"azimuth"`, `"twist"`, the `"distance"` or `"progress"` along
the path, `"bristle"`, a number each bristle keeps, or `"random"`, one drawn
for each dab, over the stretch `over=(0, 1)`. A setting may have several.

`sigil.brush.dabs(path, brush)` answers where the dabs stand as arrays,
`position`, `rotate`, `scale` and `opacity`, for a sketch that puts
something of its own there; they are the sketch's to write into. A stroke is
one operation of the picture however many dabs it has. It needs NumPy
(`sketches/brushes.py`).

**Bands, hatching and washes.** Two makers of paths and one more verb:

```python
from sigil import Graphics, brush, shapes

graphics = Graphics(480, 300)
graphics.no_stroke()
graphics.fill("#3a2f2a")
line = shapes.curve([(30, 90), (160, 40), (300, 130), (450, 60)])
graphics.path(brush.ribbon(line, (0, 24, 0)))                            # a stroke that swells, as a path to fill

leaf = shapes.circle(radius=60, x=120, y=210)
brush.fill(graphics, leaf, brush.watercolor, color="#7fa08a", size=30, edge=0.4)
brush.paint(graphics, brush.hatch(leaf, 9, angle="60deg", jitter=0.2), brush.pencil, color="#2c4236", size=2)
```

- `sigil.brush.ribbon(path, width)` is the outline of a band along a path,
  to fill with any paint, stroke or clip by. `width` is one number or a run
  of them that stand along the path as a pressure does, and `width_by`
  drives it by what the hand did, which is said as `paint` takes it. It goes
  round a corner in an arc, a closed path is a ring, with no hole where the
  band is wider than what it runs round, and where it lies over itself it is
  filled once
- `sigil.brush.hatch(region, spacing)` is lines side by side cut to what a
  region fills, by its `fill_rule`, each a stroke for `paint`. One spacing
  stands the lines at multiples of it from the origin, so that regions
  hatched alike meet; several stand evenly across the region, for lines
  that crowd to one side. `angle` is the way they run and `jitter` how far
  each end strays, by the chance of `seed`
- `sigil.brush.fill(graphics, region, brush)` covers a region with strokes
  that overlap, cut off at its outline. `edge`, from 0 to 1, is how much the
  colour gathers along the inside of the outline, as a wash dries. The
  strokes stand as close as the breadth of the tip across them needs, so a
  flat tip held along its own edge is laid more often, and `fill_rule` says
  what is inside a region that crosses itself, as it does for `hatch`

Limits: a stroke is of one colour. Bristles jump where a path turns a
sharp corner. The speed is what the sketch says it is or what its `time`
comes to, since a path has no time in it. The strokes of a `fill` stop at the
outline: none runs past it, as a wash that bleeds does. The lines of a
`hatch` are straight. The dabs are worked out at every call, so a stroke that does
not change is drawn once, on a graphics of its own that is then shown. A
`watercolor` stroke has no pigment gathered along its edge, as an area
covered by `sigil.brush.fill` has with `edge=`.

## Known limits

- `brush.fill` leaves small notches bare along the outline with a broad flat
  tip, whose strokes end square to the tip and not to the outline:
  `brush.fill(graphics, Path.rect(20, 20, 360, 360), brush.nib, size=30)`
  leaves its top left corner bare. It was meant to cover the region. A test
  should assert that every pixel of a region more than one unit inside its
  outline is painted, by `nib` at each `angle` and several sizes.
- `brush.fill` stands its strokes apart by the `size` it is given and not by what is left of it where a drive makes the brush
  narrower, so with `size_by=Drive("pressure", (1, 0.4))` a third of a square comes out bare in stripes. It was meant to cover the
  region. A test should assert that every pixel well inside a square is painted by a brush of 30 with that drive. Until then
  fill with a brush whose size no drive changes, or twice, the second time at another `angle`.
