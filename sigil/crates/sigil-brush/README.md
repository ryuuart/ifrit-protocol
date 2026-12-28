# sigil-brush

The dabs a natural-media brush lays along a path, the band one covers and
the lines that hatch a region.

This is a crate because it is a component a person can understand and test
alone, and because it holds a loop over every dab of a frame, of which one
stroke of a dry medium has thousands. It depends on `kurbo` for the path and
on `sigil-core` for its errors, and it draws nothing: a caller puts its own
tip at the places it answers.

- **`lay(path, brush, stroke)`** answers the **`Dabs`** of a stroke as four
  lists, one entry a dab in the order they are laid: where its middle
  stands, how it is turned, how wide and tall it is, and how much it
  covers. Each subpath is a stroke of its own. One that goes nowhere, or a
  point that is closed, is a single dab, and a point only moved to is none.
  The same arguments answer the same dabs.
- **`Brush`** says how a tip is put down: its `size`, how large a `dab` is
  as a share of that, the `spacing` from one dab to the next, which is a
  share of the dab or a distance (`Spacing`), how far a dab may stand along
  the path from its place (`jitter`), how many land at each (`count`), how
  many `bristles` stand side by side across it, how far a dab may
  `scatter`, spread evenly over the radius or over the area
  (`ScatterOver`), how far it stands off the way the pen leans (`offset`),
  how likely it is to land (`density`) and for how long a
  bristle goes on landing or missing (`streak`), how much a dab covers
  (`flow`), its `roundness`, and how it is turned (`rotate`, and `follow`
  to turn with the path besides). Every kind of mark is a value of this one
  type.
- **`Drive`** has a setting answer an **`Input`**: factors that stand evenly
  over a stretch of the pressure, the speed, the tilt, the azimuth, the
  twist, the distance, the progress, a number each bristle keeps, or one
  drawn for each dab. Several drives of one setting are multiplied, and
  those of the turn are added, in radians. `size_by` drives the whole brush
  and `dab_by` the dab alone.
- **`Stroke`** says how the hand moved: what was observed along the path,
  standing evenly along it or at distances of its own, the seed, and the
  part to paint. Its `time`, the second the hand was at each place, is given
  in the place of a `speed`, which is then worked out from it, from rest
  and smoothed. The part goes from one share of each subpath to another. A part that ends
  where it starts, or before, holds nothing and lays nothing.
- **`ribbon(path, width, width_by, stroke)`** answers the outline of a band
  along a path, as wide as a run of widths says and as the hand drives it.
  It goes round a corner in an arc, and so round the tip of a curve that
  turns back on itself. A closed subpath is a ring, with no hole where the
  band covers all that it surrounds, and the outline is filled by the nonzero
  rule.
- **`hatch(region, Hatch)`** answers lines side by side cut to what a region
  fills, by either rule: at multiples of one spacing from the origin, so
  that two regions hatched alike meet, or by a run of spacings evenly across
  the region. Every end may stray, by chance: by a share of the spacing, or
  of the region where a run of spacings stands across one that is narrower. A
  curve of the region is followed to a share of the region's size, so a small
  one is cut as truly as a large one.

## What holds

- **Dabs stand by distance**, not by the path's own parameter. Those spaced
  by a share of the dab close up as the brush narrows, so a tapered end is as
  dense as the middle, and never past an eighth of the spacing at full size.
  Those spaced by a distance keep it.
- **Chance is found by place and not by turn.** A draw is a hash of the
  seed, the step along the path, the bristle and what it is for, so a part
  of a stroke is exactly what the whole has there. That is what lets a
  stroke be painted a little further each frame.
- **A jittered dab stays on its path.** One that would stand past an end of an
  open path lands as far back from it, and one past the end of a closed path
  goes on round it, so no place gathers them.
- **A stroke stays within its brush.** The bristles and the dabs in them
  fill the size; scatter reaches past that by at most its share of the
  size, thinning out towards its edge where it is spread over the radius,
  and an offset stands the dabs outside it. A drive by chance that grows a dab
  grows it about its own middle.
- **The size drives the whole brush**: its dabs, the lanes of its bristles
  and its scatter narrow together. A drive by `Random` or `Bristle` alone
  changes single dabs, and the brush as a whole stands in the middle of it.

## What it refuses to own

The picture of a tip, colour, the stock brushes, opacity of a stroke as a
whole and the texture of a surface: those are said where drawing is. So is
covering a region with strokes, which is a hatch painted with a brush and
clipped to the region, by `sigil.brush.fill` in Python.

## Limits

- One call lays at most `MOST` dabs, landed or not, and refuses more with
  what to widen.
- The heading at a corner turns at once, so bristles jump across it. A
  smooth curve is the caller's to give.
- Nothing here reads a clock. A `speed` is taken as told, and one worked out
  from `time` is smoothed over a stretch of time that is fixed.
- One call hatches at most `MOST_LINES` lines, and refuses more with what to
  widen. The lines are straight.
- A ribbon's width reads neither a number drawn for each dab nor one each
  bristle keeps, since a band has neither.
- A ribbon whose width changes inside a tight bend may have a pinhole there, a sliver a unit
  long on the inner side of the bend: of the curve through (40, 200), (90, 60), (140, 220) and (190, 80)
  with widths of 0, 26, 6, 26 and 0 there is one near (85, 69) and one near (144, 210), and with one
  width all along there is none. A band that lies over itself was meant to be filled whole. A test should
  assert that no point of such a band that is nearer to the path than half the least width round it is
  outside of its outline by the nonzero rule. Until then stroke the band as well, a unit wide in the paint that fills it.
