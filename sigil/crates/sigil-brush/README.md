# sigil-brush

The dabs a natural-media brush lays along a path.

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
  as a share of that, the `spacing` from one dab to the next as a share of
  the dab, how many `bristles` stand side by side across it, how far a dab
  may `scatter`, how likely it is to land (`density`) and for how long a
  bristle goes on landing or missing (`streak`), how much a dab covers
  (`flow`), its `roundness`, and how it is turned (`rotate`, and `follow`
  to turn with the path besides). Every kind of mark is a value of this one
  type.
- **`Drive`** has a setting answer an **`Input`**: factors that stand evenly
  over a stretch of the pressure, the speed, the tilt, the azimuth, the
  twist, the distance, the progress, a number each bristle keeps, or one
  drawn for each dab. Several drives of one setting are multiplied, and
  those of the turn are added, in radians.
- **`Stroke`** says how the hand moved: what was observed along the path,
  standing evenly along it or at distances of its own, the seed, and the
  part to paint, from one share of each subpath to another. A part that ends
  where it starts, or before, holds nothing and lays nothing.

## What holds

- **Dabs stand by distance**, not by the path's own parameter, and close up
  as the brush narrows, so a tapered end is as dense as the middle. They
  never close up past an eighth of the spacing at full size.
- **Chance is found by place and not by turn.** A draw is a hash of the
  seed, the step along the path, the bristle and what it is for, so a part
  of a stroke is exactly what the whole has there. That is what lets a
  stroke be painted a little further each frame.
- **A stroke stays within its brush.** The bristles and the dabs in them
  fill the size; scatter reaches past that by at most its share of the
  size, thinning out towards its edge. A drive by chance that grows a dab
  grows it about its own middle.
- **The size drives the whole brush**: its dabs, the lanes of its bristles
  and its scatter narrow together. A drive by `Random` or `Bristle` alone
  changes single dabs, and the brush as a whole stands in the middle of it.

## What it refuses to own

The picture of a tip, colour, the stock brushes, opacity of a stroke as a
whole and the texture of a surface: those are said where drawing is.
Fills, hatching and ribbons are not brushes: a hatch is lines across a
region, each of which a brush may paint, and a ribbon is an outline.

## Limits

- One call lays at most `MOST` dabs, landed or not, and refuses more with
  what to widen.
- The heading at a corner turns at once, so bristles jump across it. A
  smooth curve is the caller's to give.
- Speed is taken as told. Nothing here reads a clock or smooths a noisy
  stylus.
