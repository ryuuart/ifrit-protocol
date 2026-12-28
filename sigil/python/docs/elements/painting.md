# How an element is painted

An element is painted in one order, each step over the one before: the
shadows its box casts outward, its background, the shadows cast into it, its
border, its own content (text, an image, a canvas), what it holds, its
strokes, then its outline.
What it holds is painted in the order described, except that under the
box layout a child with the greater `z_index` is painted over one with
the lesser, and is the one a point hits. `overflow="hidden"` cuts what
an element holds to the room inside its border, rounded as far as the
box's corners reach in, as CSS cuts to the padding edge, or to its
shape; what it holds is hit only inside that room too. `overflow_x` and
`overflow_y` say it for one direction each, and `overflow` for both where
they say nothing: `"clip"` cuts in its own direction alone, and
`"hidden"` or `"scroll"` in either direction cuts in both. An element with
`display="none"`, and everything in it, is neither laid out, painted nor
hit.

`border_radius` is one radius for every corner or, as CSS writes them, up
to four clockwise from the top left: `(8, 0)` rounds the top left and
bottom right. A percentage is of the box's width across the corner and of its
height down it, so `border_radius="50%"` makes a circle of a square box and an
ellipse of any other, whatever size it comes to. Radii too large for the box are scaled down together until
the two on every side fit it, and radii that fit are drawn as given. A
border lies between the box's outline and the edge inside it, whatever
width each side has: inside, a corner gives up the width of the side
beside it in each direction, so a corner between sides of different
widths is a quarter of an ellipse there, and one narrower than the
border is square.

An element draws three lines round itself. A border and an outline are
CSS's, and a stroke is SVG's:

```python
from sigil.elements import Stroke, box

box(border="1px solid #333b47")                           # every side
box(border_bottom=(1, "solid", "#333b47"))                # one of them
box(border_width=(2, 14), border_color=("#efb87e", "#8bd0bd"), border_style="solid dashed")
box(outline=(2, "dashed", "#e58f84"), outline_offset=4)
box(stroke="#8bd0bd", stroke_width=3, stroke_linecap="round", stroke_dasharray=(0, 8))
box(stroke="#8bd0bd", stroke_width=3, stroke_end=0.6)     # part of the way round
box(stroke="#8bd0bd", stroke_corners=12)                  # brackets
box(stroke=[Stroke("white", 1), Stroke("#e58f84", 5, align="outside")])
```

- **A border** has a width, a colour and a style on each side:
  `border_width`, `border_color` and `border_style` say up to four
  clockwise from the top, `border_top_color` and its like one, and
  `border` or `border_top` all three in one value, a width it leaves out
  being 3, CSS's `medium`. A style is `"solid"`, `"dashed"`, `"dotted"`,
  `"double"` or `"none"`, which has no width in layout either. A side is
  drawn where it states a colour or a style; unstated, the colour is the
  element's colour, `"currentcolor"`, and the style is solid, where CSS
  draws nothing. What is stated last wins, as in CSS: `border_color`
  takes the place of a weaker rule's `border_top_color`
- **An outline** is alike all the way round, lies over what the element
  holds and takes no room: `outline_width`, `outline_color`,
  `outline_style` and `outline_offset`, how far outside the element it
  stands, or inside it when negative
- **A stroke** runs along the element's outline, over what it holds, and
  takes no room. `stroke` is a colour, any paint or a fill laid against
  the box, and `stroke_width` (1 unstated), `stroke_linecap`,
  `stroke_linejoin`, `stroke_miterlimit`, `stroke_dasharray` and
  `stroke_dashoffset` are SVG's. `stroke_align` lays it `"inside"`
  the outline, on its `"center"` or `"outside"`

`stroke_start` and `stroke_end` are fractions of the way round, from 0 to
1, so a line that draws itself is `stroke_end` moving. A box's outline
starts at the left end of its top side and runs clockwise, and a shape's
starts where its path does. A part past 1 goes on from the start:
`stroke_start=time, stroke_end=time + 0.25` is a quarter that goes round
for ever. Dashes stay where they stand on the whole line, and
`stroke_dashoffset` moves them. `stroke_corners` draws that far either
side of each corner and nothing between.

A list of strokes lies the first on top. Each is a colour, a paint or a
`sigil.elements.Stroke`, whose parts are the same words without `stroke_`,
and what one leaves unsaid is what the element's own `stroke_width` and the
others say. Inside or outside a shape a stroke is one twice as wide, cut to
that side, so the round cap of a dash there is half of a larger one.

A colour, a `sigil.Gradient` or an image fills a box in the surface's
units from the box's top left corner, whatever size layout gives the box.
`sigil.elements.linear_gradient`, `radial_gradient` and
`conic_gradient` are fills laid against the box itself, worked out
when it is painted, as CSS lays `linear-gradient`, `radial-gradient` and
`conic-gradient`:

```python
box(background=linear_gradient("#ff5a4e", "#5ad1ff"))                    # down the box
box(background=linear_gradient("135deg", ("#ff5a4e", 0.2), "#5ad1ff"))   # toward the bottom right
box(background=linear_gradient("to top right", "#ff5a4e", "#5ad1ff"))    # corner to corner
box(background=radial_gradient("#ffffff", "#101820", at="left top", shape="circle", size="farthest-side"))
box(background=conic_gradient("#ff5a4e", "#5ad1ff", "#ff5a4e", start="90deg"))
```

A stop is a colour, or `(colour, place)` with the place a number, 0
where the colours start and 1 where they end, or a percentage; stops
given no place are spread evenly between the ones beside them. A stop
before 0 or past 1 stands where it is written, as in CSS: the box shows
the part from 0 to 1 of colours that run on beyond it, so
`linear_gradient("to right", ("red", -0.5), ("blue", 1.5))` starts a quarter
of the way to blue. Colours are mixed in sRGB with each multiplied by its
alpha. `linear_gradient` may start with the way its line runs: an angle
clockwise from straight up, in radians or CSS's text, or `"to"` and a
side or a corner; unsaid, the colours run down the box, and the line is
as long as it takes for the first and last colours to reach the corners.
`radial_gradient` spreads from `at`, a point written as `transform_origin` is
but with no em or rem, since a fill has no type, as
an `"ellipse"` of the box's proportions or a `"circle"`, out to the
`closest-side`, `farthest-side`, `closest-corner` or `farthest-corner`, or
as far as `size` says: one length is a circle's, `size="28px"`, and two are
an ellipse's, across then down, each a length or a percentage of the box,
`size=("60%", "40%")`.
`conic_gradient` turns round `at` from `start`. A place may be a length too,
such as `"12px"`, and on a `conic_gradient` an angle. `spread_method` is
what lies before the first stop and past the last: `"pad"`, their colours
carried on, `"repeat"`, the stops again, or `"reflect"`, back and forth.

**The box a fill is laid against is the element's whole box, its border
with it**: percentages, `closest-side`, the ends of a line and the corner a
drawing or a tile starts from are all of that, and the border is painted
over it. That is CSS's `background-origin: border-box`. CSS that says
nothing of it starts a background inside the border and repeats it beneath,
so round a border that is wide the same gradient comes out larger here. For
CSS's, state the border on one element and the background on one inside it,
with `width="100%"` and `height="100%"`.

CSS's own text states the same fills, repeating ones among them:

```python
box(background="repeating-linear-gradient(45deg, #ff5a4e 0 8px, #101820 8px 16px)")
box(background="radial-gradient(60% 40% at 50% 46%, #ff5a4e, #101820)")
box(background=linear_gradient("45deg", "#ff5a4e", ("#101820", "16px"), spread_method="repeat"))
```

A background may be several fills, a list with the first on top, or CSS text
of several gradients. `background_blend_mode` says how each meets those
beneath it, by the names of CSS's `background-blend-mode`: one for all of
them, or a list that is repeated where it is shorter. They are blended with
one another and never with what is beneath the element, which
`mix_blend_mode` is for.

```python
box(background=[linear_gradient("to right", "#ffffff66", "transparent"), "#8a3b2e"], background_blend_mode="overlay")
```

`background="currentcolor"` is the `color` in force where the element
stands, and `color="currentcolor"` that of the element it is in, which takes
a rule's colour back. A span's `color` and the colour of a `Shadow` are
colours, and refuse the word. A stop of a gradient laid against the box
takes it, in a `background`, a `stroke` and a `mask_image`, and follows that
`color` from frame to frame:
`background=linear_gradient("currentcolor", "transparent")`. It is refused
where the `color` is itself a gradient or an image, and where a gradient is
laid over no element, as by `sigil.masks.mask`.

Beneath them is one seam: `background`
takes any function of the box's width and height that returns what a
graphics fills with, `background=lambda width, height: Gradient.linear(0, 0,
width, 0, stops)`. It is a function of those two alone: the tree asks it
when it draws the element's box, and paints its answer again while nothing
about the element or in it changes, so one that changes over time is described
anew, or set, with what it is then.

A `sigil.elements.Shadow` is a shadow in CSS's words: `Shadow(x, y,
blur, spread, color, inset=False)`. `box_shadow` takes one, or a list
whose first lies over the rest. A shadow cast outward lies beneath the
background and shows only outside the box, so a see-through box has none
behind it; one cast `inset` lies over the background, inside the border and
under the content. A shadow's edge fades as a Gaussian of half its `blur`, as
CSS's does, whatever corners the box has. Its `spread` grows the box's
corners with it, a corner rounder than the spread by the spread, a
sharper one by less, as CSS grows them, so a square corner stays square;
a box with no room still casts the rectangle its spread grows it to.
`text_shadow` takes the same values with no spread and no inset,
is cast by each glyph, and reaches every text under the element that
states it.

```python
box(text("Signal", text_shadow=Shadow(0, 1, 2, color="#00000080")),
    padding=16, background="#203040", border_radius=(12, 12, 0, 0),
    box_shadow=[Shadow(0, 8, 24, color="#00000066"), Shadow(0, 1, 0, color="#ffffff22", inset=True)])
```

`corner_shape` is what a corner of a `border_radius` is cut to, by CSS's
words: `"round"`, `"squircle"`, `"bevel"`, `"notch"`, `"scoop"`,
`"square"`, or the number of its `superellipse()`; one for every corner,
or two to four clockwise from the top left. The background, the border, the
shadows, the strokes and what `overflow` cuts all follow it, with a
`spread` and with sides that differ: `box(border_radius=14,
corner_shape="bevel square", border_width=2, border_color="#f1ead9")`.

An element's outline is its box with the corners rounded, until it
declares a `border_shape`. Its background, border and shadows then follow
the shape, an image it shows is cut to it, and so is what it holds where
`overflow` cuts. A shape is a `sigil.Path`, stretched until its own bounds
lie on the box, so a path written at any size and in any place is the shape of
a box of any size. For an outline that is more than a stretch it is a
function of the box's width and height that answers the path, written
from the box's top left corner, and like a fill's function it answers
from those two alone. `placed.outline` is the outline as a path,
whichever way it was said.

```python
image(portrait, width=96, height=96, border_shape=Path.circle(0, 0, 1))    # a circle, stretched over the box
box(text("7"), width=96, height=96, background="#c8743a", border_width=3, border_color="#f1ead9",
    box_shadow=Shadow(0, 4, 12), border_shape=lambda width, height: star(width, height))
```

`filter` is CSS's: the element and all it holds, filtered as one picture.
It takes CSS's filter functions as text, a function of a drawing, such as
any of `sigil.filters` with its settings in a `functools.partial`, or a
list of them, the first running first. `backdrop_filter` takes the same
and filters what the tree painted beneath the element, inside its outline;
an element with one shows what is beneath a turned or a rounded box as it
stands. Neither moves anything, and what a filter spreads past the box is
shown.

```python
box(text("Signal"), filter="blur(4px) saturate(1.4)")
box(text("Signal"), filter=functools.partial(filters.glow, radius=12, color="gold"))
box(position="absolute", inset="0 0 auto", height=48, background="#ffffff44", backdrop_filter="blur(12px)")
box(text("Signal"), mask_image=linear_gradient("to right", "black", "transparent"))
```

`mask_image` shows the element only where a gradient, an image or a
drawing is opaque, or with `mask_mode="luminance"` where it is light. As
in CSS it is laid over the box and nothing outside the box shows, it cuts
what the filter made, and an image is as large as it is and repeats until
`mask_size` says `"cover"`, `"contain"` or a width and a height. A drawing
is laid once, from the box's corner, and a composition over the box. `blur()`, `drop-shadow()` and
`opacity()` and a mask by alpha are recorded as any painting is; any other
filter, a backdrop and a mask by luminance are made on the graphics
device, as fine as the element is enlarged to, and are made anew in each
frame for where the element then stands, from what it and what is beneath
it kept.

A shape changes what is painted and where the element is hit, and nothing
else: layout places the box, and a point hits the outline. A shadow of a shape takes no `spread` and a
border round one is one width, colour and style on every side, since only
a box is grown or has four sides.

The transform declarations paint an element away from where layout put
it, moving no sibling and leaving its `place` where it was:

- `translate_x`, `translate_y`: a length, or text such as `"50%"`, that
  much of the element's own width or height;
- `rotate`: clockwise, in radians, or CSS's angle text, `"45deg"` or
  `"0.25turn"`;
- `scale`, and `scale_x` and `scale_y`, each multiplied into `scale`;
- `skew_x`, `skew_y`: a lean of the verticals or the horizontals, written
  as `rotate` is;
- `transform_origin`: the point the turn, the scale and the lean hold
  still, across then down, each a length from the box's corner, a
  percentage of the box, or `left`, `center`, `right`, `top`, `bottom`. Two
  words may stand in either order, and one part alone leaves the other at
  the middle: `"top"` is `"center top"`. Unstated, it is the box's centre.
  The `at` of a gradient, an `object_position` and the `position` of a tile
  are read the same way;
- `offset_path`: a path the element's `transform_origin` stands on, CSS's
  motion path, as a `sigil.Path` or CSS's `'path("M0 0 L90 40")'`. It is
  drawn from the top left corner of the box the element is in, so the
  element leaves the place layout gave it. `offset_distance` is how far
  along, a length or `"50%"` of the path, held at the ends of an open path
  and going round a closed one, and `offset_rotate` how it turns there:
  `"auto"`, with the path, unasked, or `"reverse"`, an angle, or a word and
  an angle, as `sigil.arrange.on_path` takes them.

Each is a lane of its own, and they combine in one order however they are
written: the element is leaned, stood on its path, scaled and turned about
its origin, then slid. That is CSS's order, so `rotate` and `scale` turn
and scale where on the path it stands too, and `offset_rotate` turns it
where it stands. `placed.transform` is what they come to, as a
`sigil.geometry.Transform`.

## Known limits

- `overflow="hidden"` on a `canvas` does not cut what the canvas itself draws, which runs on past its box over what stands beside it.
  It was meant to be cut, as an image is and as what a box holds. A test should assert that a canvas 50 square with
  `overflow="hidden"`, whose function paints 200 square, has painted nothing at 80 across. Until then put it in
  a box that states the `overflow`.
- A `border_shape` has one edge, where a box with a border has its own and one inside the border. What
  the element holds is so cut by `overflow` at the outer one and covers the border, and a shadow with `inset=True` begins
  there too and lies under the border, out of sight. Both were meant to go by the edge inside the border, as those of a
  box do. A test should assert that with a border 8 wide a box of `border_radius=10` and one of
  `border_shape=partial(shapes.inset, corner_radius=10)` are one picture, over a red child larger than
  they are and with an inset shadow. Until then say as `border_radius` and `corner_shape` what can be said so, and put what
  is held in a box of its own that is as much smaller.
- A border round corners of a `corner_shape` other than round is thinner there than along the sides where the box is small: 6 wide with a
  `border_radius` of 20 it is under half of that in the middle of a `"scoop"` and seven tenths of it in that of a `"bevel"`. The same outline
  given as a `border_shape` has 6 all round. It was meant to be of one width, as it is there. A test should assert that
  the two are equally thick in the middle of a corner. Until then give the outline as a `border_shape`.
- A stroke with a `stroke_align` of `"inside"` or `"outside"` has its `stroke_corners` measured in two ways: round a box along the
  line that was moved in or out, and round a `border_shape` along the outline itself. So of 16 wide and 16 far, inside, a corner of a box has an
  L and the same corner of a rectangle given as a shape a square, half as much. They were meant to be measured alike. A test should assert that the
  two are one picture. Until then leave the align at `"center"`, where they are, and have a step draw it on a `shape` that
  stands in by half the width.
- A dotted `outline`, or a dashed one, that stands off a `border_shape` by an `outline_offset` leaves the corners of the shape bare, where round a box
  a dot stands in each. It was meant to turn every corner so. A test should assert that round
  `Path.rect(0, 0, 1, 1)` as a shape there is a dot at each corner, as round the box.
- The outline of a box with a `border_radius` has two beginnings. Its stroke sets out past the top left corner, as told above, and
  `placed.outline` before it, at the foot of that corner's curve, so what is placed along the one by a share of its length stands off the end of the other by as
  much as the corner is long. They were meant to be one outline. A test should assert that the point a quarter of the way along
  `placed.outline` is where a stroke with `stroke_end=0.25` ends. Until then give the box its outline as
  a `border_shape`, which both begin where the path does.
- Each background of a list is cut by the corners of the box for itself, so those beneath show along a round edge: a disc of
  `background=["white", "black"]` on a white page has a grey rim. They were meant to be laid over one another and then cut once, so that what is
  covered is not seen. A test should assert that such a disc is the picture of one with `background="white"`. Until then give
  one fill that has all of them in it.
- A `mask_image` does not cut the `backdrop_filter` of the same element. What the element paints is gone where the mask is clear, and what is
  beneath it is blurred there all the same, up to the edge of the box. It was meant to be cut as well, as CSS has it and as `opacity` takes
  both away. A test should assert that under a box with a `backdrop_filter` of `"invert(1)"` and a mask that is clear in its right half
  the right half is as it is without the box.
- A shader that is given to `paint.border`, or as a `border_color`, is stretched over the page, where one given to `paint.fill`,
  `paint.stroke`, a `background` or a `stroke` is stretched over the element. It was meant to be of the element for all of them. A test should assert that a
  shader of `uv.x` as a border 10 wide is as red at the right end of a box 100 wide on a page of 200 as on one of 100. Until then
  use `paint.stroke(shader, width, align="inside")`.
- An element with `overflow="hidden"` draws what it holds as one group,
  which is then laid on its own background, so a blend inside it does not meet
  that background: what is painted `"plus-lighter"` there adds to nothing. A
  clip was meant only to cut. A test should assert that
  `box(canvas(plain, width=100, height=100), overflow="hidden",
  background="#221166")`, where `plain` draws a black circle in
  `graphics.layer(blend_mode="plus-lighter")`, is `(34, 17, 102)` in the
  middle, as it is without `overflow`; it is `(0, 0, 0)`. Until then state
  the background on what is inside.
- A gradient that repeats over no length at all is its last colour: a
  `repeating-radial-gradient(0px, red, blue)`, or one whose stops all stand at
  one place. It was meant to be the mean of its colours, as CSS has it, which
  is what ever narrower rings come to. A test should assert that the first is
  `(128, 0, 128)` everywhere. Until then keep a size that a signal moves above
  zero.
