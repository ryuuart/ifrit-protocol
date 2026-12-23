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
  on in one direction become one.
- **`offset`** moves the edge of a filled path outward, or inward by a
  distance less than nought, with a stroke's words for the corners it
  opens. The area is united with the band a stroke of twice the distance
  covers, or has the band taken off it.
- **`crossings`** finds every place where strands pass one another, a
  strand being one subpath of one of the paths. Each **`Crossing`** is a
  point and two of **`Pass`**: which path, how far along it, and the patch,
  the short stretch of the path itself to draw again to put it on top
  there. `over` and `under` are dealt so that each strand goes over and
  under in turn. A caller with another rule draws the other pass's patch.

linesweeper loses area beside a cubic that bends one way and then the
other, so each is cut where its bend turns before it is handed over. Such
a curve comes back in two parts.

What a caller can cause is a `sigil_core::Error` that names it: a
coordinate that is not finite, a width of nought.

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
  hundred thousandth of the size of the area.
- Strands that run along each other for a stretch do not cross there, even
  if they part on the other side from the one they met on.
- Where three strands cross at one point each pair is a crossing of its
  own, and the patches of the three lie over one another.
