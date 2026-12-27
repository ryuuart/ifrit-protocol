# sigil-path

One path made out of others, and the places where paths cross.

It is a crate because it is understood and tested alone: every operation
takes kurbo's own `BezPath` and answers with one, and nothing in it draws.
It also keeps to itself the library that finds where outlines meet,
`linesweeper`, which appears in no signature.

- **`combine`** answers the path round what an **`Operation`** keeps of
  the areas any number of paths fill: `Unite`, `Intersect`, `Subtract` or
  `Exclude`. Each path is read by the fill rule given beside it. In the
  result no two subpaths cross and a hole runs against what holds it, so
  it fills the same by either rule. Curves stay curves, and lines that go
  on in one direction become one. A subpath that surrounds next to nothing
  for the size of the paths is left out, and two that share a whole edge
  become one. An edge shorter than about a hundred millionth of the farthest
  coordinate, which heads nowhere in particular, is left out too.
- **`offset`** moves the edge of a filled path outward, or inward by a
  distance less than nought, with a stroke's words for the corners it
  opens. The area is united with the band a stroke of twice the distance
  covers, or has the band taken off it. A hole that the area does not grow
  over stays one, however many there are, and beside a sharp corner a bevel
  covers less than the distance on every side. The band of a long outline is made
  a few edges at a time and united with its neighbours, so the time grows
  about as the corners do and not as their square.
- **`displace`** moves the line of a path sideways, to the left of the way
  it goes, by distances spread evenly along it, which lays a wave along an
  outline. The outer side of a corner goes round in an arc, as it does round
  the tip of a curve that turns back on itself, and the inner
  ones are cut off where they meet, or at the point of the mitre where the
  distance changes so fast that they do not. Where the two sides cross again
  far from their corner is no part of it, and corners that between them would
  cut off a whole subpath do not. It answers straight lines.
- **`transformed`** moves the places of a path by a rule, a function of the
  caller's that is handed all of them in one slice. Lines and curves are cut
  first into pieces of a length, no longer than the `step` given or a 64th of
  the larger side of the bounds, and the line that closes a subpath with them.
  So a straight side bends, in short lines, and a curve stays a curve, whose
  control points are moved as its ends are. An affine map needs none of this:
  that is kurbo's `Affine`.
- **`crossings`** finds every place where strands pass one another, a
  strand being one subpath of one of the paths. `widths` is how wide the
  widest line of each path is drawn, one for each or one for all, and any
  other number of them is refused. The crossings come by the first of
  the two strands and then along it. Each **`Crossing`** has its `index` in
  that order, its point and its two of **`Pass`**, that of the strand given
  first before the other: which path, how far along it, and the same as a
  share of the path. A rule, which is a function of a crossing, says of each
  whether the first of the two goes over. The crossing it is shown is
  decided already so that each strand goes over and under in turn, and
  answering that leaves it so.

To draw strands woven, draw each whole and then, at each crossing in the
order of its `turn`, the `patch` of the pass that goes over, clipped to the
`area` of the one that goes under. A patch is a stretch of the strand
itself. An area is what the strand's own line covers where the two meet, a
quarter wider, and both are found by following the two strands until lines of
their two widths are clear of each other. So the whole of the meeting is
covered whatever crosses beside it, the ends of a patch are never seen, and
several strokes laid one over another end together. Where two strands cross again before they part,
the areas of the two crossings change over half way between them. Where
three strands meet, `turn` puts what lies on top last.

Strands cross where one goes from one side of the other to the other side,
and there once: at a corner of either, and somewhere along a stretch they
share if they part on the other side from the one they met on. Strands that
touch and turn back, part on the side they met on, or end on one another do
not cross. So two closed strands cross an even number of times. `crossings`
comes to this by moving each point by a hair, a different way for each, so
that nothing meets at a corner or runs along anything else, and then taking
out each pair of crossings with nothing between. What it answers is where
the lines cross as they were given.

linesweeper loses area beside a cubic that bends one way and then the
other, so each is cut where its bend turns before it is handed over. Such
a curve comes back in two parts. It also panics on a few paths where one
edge ends at the very height two others cross at. Those are turned a little
and tried again, and the panic's message is still written to the standard
error. If that fails too, the call is refused.

What a caller can cause is a `sigil_core::Error` that names it: a
coordinate that is not finite, a width of nought, paths so many of whose
edges meet in one place that they cannot be told apart.

## Boundary

The crate owns what is worked out from the shapes of paths alone. It does
not own what a path is, which is kurbo's; how one is split into subpaths,
measured and sampled, which is `sigil-picture`'s and is used from there;
or how anything is drawn.

## Known limits

- An open subpath is closed by a straight line before it is combined or
  offset, as a fill closes it. Lines alone cover nothing and vanish.
- A result may stand from the paths it was made of by about a thousand
  millionth of the farthest coordinate, and an offset edge by about a
  hundred thousandth of the size of the area. Two edges that share both ends
  and lie within about a hundred thousandth of the farthest coordinate of
  each other are taken for one.
- `offset` of an outline of several thousand corners takes longer than a
  frame lasts, which is work for a sketch's `setup` and not for each frame.
- `displace` takes no loop out but at a corner: a line that bends more
  tightly than it is moved inward crosses itself there, and so does one whose
  sides are shorter than what the corners at their two ends cut off them. An
  outline moved inward past its middle comes out on the other side of it, where
  `offset` leaves nothing.
- `displace` goes by the way an outline is drawn and `offset` by what it fills, so what is out
  to the one is in to the other where a closed outline is drawn anticlockwise, as after a mirror
  and in the letters of some fonts: a square of 20 that is mirrored grows to 24 under an `offset`
  of 2 and shrinks to 16 under a `displace` of 2. On an outline that is closed, a distance
  above 0 was meant to be out for both. A test should assert that the area of a square displaced
  by 2 is that of its mirror image displaced by 2. Until then give `displace` the `union` of the outline,
  which is drawn clockwise round all that it fills.
- `displace` spreads distances along the whole of a path, so a wave that comes
  round whole on one of several closed subpaths need not on another, and there a
  short straight line joins the end to the beginning.
- `transformed` goes by the length of a piece and not by how far the answer
  stands from the true one, which only asking the rule again would tell. A rule
  that bends the plane within less than a `step` is followed coarsely.
- A curve is followed to a hundred thousandth of its length. Two curves that
  pass and pass back nearer than that only touch.
- Where many strands run along one line, or several double back along a
  stretch that others share, two that only touch may still be answered as
  two crossings in one place, where none was meant. Of the closed polygons
  (2,1) (4,4) (0,3) (0,4) (0,0) (4,1), then (2,2) (0,3) (0,4) (0,3), then
  (0,3) (1,1) (1,1) (3,3), the first and the last only touch, at (0,3), and
  are answered as crossing there twice. A test should assert that the count
  for each pair of polygons with whole-number corners is the one worked out
  in exact fractions.
- Each strand goes over and under in turn with those crossings too, but for
  rare sets of many strands through one corner, where two neighbouring
  passes of a strand may both be over. The five polygons (2,3) (2,1) (0,3)
  (2,0), then (2,0) (0,2) (1,1), then (0,2) (1,3) (2,1), then (1,2) (1,2)
  (2,1) (0,2) (0,2) (1,0), then (2,3) (1,0) (2,0) (3,2) (0,2) (0,0) are one.
  Every strand was meant to alternate, and a test should assert that these
  do.
- Many copies of one long outline take `crossings` long, since every line of
  each meets those of all the others. How much is looked at to take out
  pairs with nothing between is held to a bound, and past it those left are
  answered as crossings. A test should assert that copies of one outline do
  not cross, however many and however long.
- Where strands share a stretch that others cross, a crossing's point and
  how far along a pass of it is may be two places a little apart, though the
  passes of a strand come in the right order. Of the polygons (1,3) (3,1)
  (4,3), then (0,2) (4,3) (2,3), then (2,3) (3,3) (2,1), the crossing at
  index 2 is at (2, 2.5), and its pass on the first polygon at a distance of
  1.26, which is near (1.89, 2.11). The patch and the area are cut at the
  distance. The two were meant to be one place, and a test should assert that
  each path sampled at the distance of each of its passes is within a
  millionth of the crossing's point.
- Along a stretch two strands share, where in it they cross is not chosen
  for its looks.
- Where three strands meet in one place and a rule has each pass over the
  next in a circle, no order of drawing shows it, and one of them is cut
  short there. Three through one point that go over and under in turn can
  come to that.
- An area is wider than its line by an eighth of the width to each side, and
  what is drawn again in it may cover a few pixels there of a third strand
  that was meant to lie on top. It takes three strands that cross close
  together and each pass over the next. With lines 24 wide from (100,280) to
  (160,200), from (20,140) to (280,360) and from (340,200) to (120,240), and a
  rule that has the first of the two over, under and under, the pixel at
  (141,225) is of the third line. Only the first and the third cover it, and
  the first was meant to be on top. A test should assert that wherever two
  strands alone lie over one another, the one that goes over is what shows.
- How far a meeting goes on is measured from the strands and not from the
  joins of their lines: the point of a sharp mitred corner that reaches over
  a strand from further off may be left on top of it.
- A strand that turns in a loop tighter than its own line is wide covers
  itself there, and its patch ends half way round the loop.
