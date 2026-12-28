# The glyphs of a text: `sigil.glyphs`

```python
from sigil import Graphics, glyphs, text

canvas, time = Graphics(640, 120), 0.4
line = text.layout("Each letter rises", font_size=48, font_weight=600)
for piece in glyphs.split(line):
    piece.draw(canvas, 20, 30, glyphs.enter(piece.index, time))
```

`split(layout, by)` parts a layout into its `"characters"`, `"words"` or
`"lines"`, once however often it is asked, so set the text in `setup` and
split it in `draw`. A letter with its marks is one piece, and so is a
ligature, unless the text is set with `font_feature_settings='"liga" 0'`;
white space is in none and takes no index. A `Piece` has its `glyphs`, the
`bounds` they take in the layout, its `index` and the `count` of all of them,
and of a letter the `word` it is in, counted from the start of the text, and
its `index_in_word`.
`piece.draw(graphics, x, y, move, fill=)` draws it in the pen's fill or
a paint of its own, `(x, y)` being the layout's top left corner. `tint=` is
a colour it is multiplied by, so a gradient or an emoji takes one.
`stroke=(paint, width)`, or a list of them with the first on top, outlines
it with the pen's join and cap; the line is over the fill, or under it with
`paint_order="stroke"`, and moves with the letter. With
`fill="transparent"` the line is all there is.
`piece.placed(move, fill=)` gives the glyphs to the pen's `glyphs` instead,
with no tint and no line. Both
take a `transform_origin=`, the point of the piece the move turns and
scales about: CSS's words, two lengths or percentages, or `"baseline"` for
the height, `"center baseline"`, which squashes a letter onto its line. Both take
`font_variation_settings=` too, where on the axes of a variable face the
piece is drawn, its line with it, in the room it was set in:
`f'"wght" {400 + 300 * swell}'` thickens a letter in a text set once.

A `Move` says how far from rest a piece is, in CSS's words: `translate`,
`rotate`, `scale` and `opacity`, about the piece's own centre unless told
another point, a `skew` of two angles at once, as CSS's `skew()` has it, and
`skew_x` and `skew_y`, one after the other, as its `skewX()` and `skewY()`.
An angle is a number of radians or text, `"12deg"`. Two at once are added,
and a part of one is it times a number.
Three functions of an index and a time answer one:

- `enter(index, time, start)` arrives from `start`, each piece `each`
  after the one before: `Move((0, 24))` rises, `Move((-32, 0))` slides,
  `Move(scale=0.3)` with `easing="back-out"` pops, and a `duration` of 0
  types. `origin=` is the piece the others follow: `"first"`, `"last"`,
  `"center"`, `"edges"`, both ends at once, or an index, and all but
  `"first"` and an index are told how many there are,
  `enter(piece.index, time, count=piece.count, origin="center")`. Hand it
  the time since the entrance began, or the time left to an exit.
- `wave(index, time, reach)` swings to `reach` and back past rest, and
  takes an `origin=` too.
- `jitter(index, time, reach)` trembles within `reach`. Held at one time
  it is a scatter: `enter(index, time, jitter(index, 0, Move((40, 40), rotate=0.4)))`.

In the first two `each` is a length of time of 0 or more, and so is the
`duration` of `enter`, whose `fade` is a share from 0 to 1. To run a wave
the other way, give `origin="last"` with the `count`. `each` may be a list
of when each piece sets out instead, as the words of a song do, and
`total=` with the `count` is the time from the first setting out to the
last, however many there are; one of the two is stated and not both. A
letter that follows the first of its word by the word's own cue is there at
`motion.stagger(piece.index_in_word, "50ms", cues[piece.word])`.

Any other is a move times a function of time, or one whose parts are:
`Move(scale=1.4) * motion.envelope(since)`, and
`Move(scale=squash(time - motion.stagger(piece.index, "30ms")))` where
`squash` is `motion.keyframes` over pairs. A colour that arrives in turn
is the `fill`, a `color.mix` by a `motion.tween`.

`scramble(text, time)` answers text, each letter of it drawn by chance
until it settles, for the pen, an element or a page to set; in a
fixed-width family the line keeps its place. `waiting=" "` leaves a letter
blank until its turn comes, `settle` is the share of its turn, from 0 to 1,
that a letter goes on changing for, or two shares, `settle=(0.35, 0.95)`,
for chance to give each its own between, and `origin=`, `each`, `total` and
`duration` are as for `enter`. `sketches/moving_type.py` shows each, and moves
written for one text: a sung line, and letters that give as bodies do.

## Known limits

- A letter that is a picture, an emoji, comes out as grey stripes where it is filled with a gradient, by
  `Piece.draw(graphics, fill=gradient)`, where filled with a colour it is as the font has it. It was meant to stay so
  under any paint, as in a text whose `color` is a gradient. A test should assert that the two fills make one
  picture of such a letter. Until then give those letters a colour.
- `sigil.glyphs.split` counts a soft hyphen as a letter: that of `"air\u00adship"` is a piece with no width, whether the word is
  broken there or not. So a `move` that goes by the `index` waits for it, and `count` is one more than what is seen. It was meant to
  leave out what is not drawn. A test should assert that the word has seven pieces, with the hyphen and without.
- `sigil.glyphs.Move` keeps what it is given and refuses it only as a letter is drawn, by an error of Python's:
  `Move(("50%", 0))`, `Move(5)`, `scale="120%"` and `opacity="50%"` are all taken. They were meant to be refused where they are written, as an
  angle that is none is. A test should assert that each raises and names the part.
