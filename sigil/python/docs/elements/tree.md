# The tree: `sigil.elements.Tree`

`sigil.elements.Tree(width, height, **declared)` is the surface and a
maker. A sketch has one, `self.context.tree`, which the description its
`draw` returns is rendered into. It makes another in `setup` where it shows
two, one inside the other or worn by a surface of a world, or where its
elements are placed by another layout, and hands that one its whole
description with `tree.render(description)` in `draw`. Describing
again changes only what differs: a child with a key is the same child
wherever it moves, one without is the next of its kind in order.
Siblings of one kind given an equal key are matched among themselves in
order, as children without keys are; keys are equal as a dict's are, so
`1`, `1.0` and `True` are one key. An
element equal to the one mounted in its place, in everything it holds
too, under the same type, colour, stylesheets and rem as before, is passed
over with everything in it: the two are compared as they were written, in one
step however much they hold. Where they differ the tree goes on to each
element in them, comparing it so in turn in the first levels and below
those only at the levels that are a power of two, so what lies deep is
compared a few times and not once for every element it is in. One equal
in everything but its children, or written otherwise and read the same,
is not styled, resolved or told to the layout again, and the tree goes
on to what it holds. A plain text described with another string and
nothing else changed is measured and painted anew and not styled or
resolved again, but where the layout has a `stated` of its own, which is
told of every text. So a
description equal to the last states nothing again, and a sketch that
keeps an element it built and hands it over each frame pays not even the
comparison for that part of the tree: for each part it passes over, the
tree keeps the element last given beside the one mounted. The parts of a
tree are passed over from different descriptions on, so it may hold
elements, and the values they declare, of about one earlier description
for each level it is deep; all are let go with it. A value that
cannot be compared, such as an array, differs from every other. What is
asked what it shows whenever it is painted is the one last given, though
it equals the one before: what an image or a canvas shows, a paint step,
and a maker or a function that is a declaration's value or in a list
given as one. Anything else may be kept in place of an equal one given
later: any other value or key, a step, a maker or a function that can be
hashed and so does not change, and a maker that is a `color`, that a
rule states or that a composition holds. A function that cannot be hashed,
such as an instance of a dataclass that is not frozen, may answer otherwise
later, so an element that declares one or takes one from a rule or a
variable, and a text whose `move` is one, is painted anew each time it is
described again, though it is given the same function. One of a frozen
dataclass is told by what its fields then hold. The tree relies on an element
being a value: it is never changed after it is made, nor is what it
declares, and a changed one is a new element. An element stated anew
passes down the same type it did when what it passes down is equal, so
what is in it is not stated on its account.

A part made by a function that remembers its arguments is the very element
of the frame before while they are the same, so it is neither made, read
nor compared again. Python's own `functools.lru_cache` is one, for a
component whose arguments can be hashed:

```python
import functools

from sigil.elements import Tree, box, text

@functools.lru_cache(maxsize=512)
def card(name, level):
    return box(text(name), text(f"{level:.0%}"), key=name, padding=12, background="#203040")

tree = Tree(480, 320, gap=8, color="#e6edf3")
levels = {"Intake": 0.42, "Review": 0.18, "Archive": 0.9}
tree.render([card(name, level) for name, level in levels.items()])
```

Give it a `maxsize`, since what it remembers it holds, and hand it what the
part shows and nothing besides: an argument that differs every frame, such
as the time, has every part made anew.

A render that raises, whatever raised (the description, a declaration
refused, the layout or a kind), leaves nothing mounted, and the next
description starts the tree afresh. A tree is described between its
renders, lay-outs and paints: `tree.render` or `placed.set` called from
inside one (a paint step, a canvas's function, a kind's methods, the
layout) is refused with `RuntimeError` naming the call and where it came
from, and changes nothing.

Painting keeps what did not change too. `tree.paint()` answers the very
picture it answered before while nothing the picture shows has changed
since and the surface is the same size. Otherwise only what changed is
drawn again. A tree keeps what it painted of each element in parts, each a
recording from the element's own top left corner: its box (the background,
border and shadow), its content, its strokes and outline, and the edge what it
holds is cut to. A change draws the parts it reaches and no other: another
background draws the box, other words the text, a border radius everything
that follows the element's outline, and another type, colour, size, padding or
border layout all of the element. How an element stands in what holds it is
in none of them, so one moved (by its offset, by layout, or by
`translate_x`, `rotate` and the rest of its transform), put in another
order, or given another `opacity`, `mix_blend_mode` or `blur` draws nothing
again. Nor does what holds an element that changed, or stands beside it: the
recordings are put together anew along the way from the change up to the
surface, by the engine. A part is let go when its element is, and when a
render that raises leaves nothing mounted.

Four things are drawn more often than that. An element whose background,
shape or stroke is a function or of a class of your own has it asked again
whenever anything in the element changes. An element of a kind of your own is
painted again whenever anything it states is another, its opacity and its
transform too, and whenever anything it holds changes, since it may read
all of these. Where a step or a kind paints what an element holds under
drawing settings other than those it started with (a dash, a stroke's
width), they reach the `paint=` steps and the kinds of your own in it, which
are drawn with them for that painting alone; boxes, texts and lines are
painted as they are kept. And what can paint otherwise with nothing about it
changed is asked every time: an element's own `paint=` steps, a canvas, a kind that
says it is `volatile`, an image of anything but an `Image` (a maker, which
makes anew, or a composition), and any part that shows a composition, as a
background or a colour or otherwise. Where it paints the same as before,
nothing that holds it is put together again.

A tree that never
changes answers its one picture. That picture is the tree's own, so a
sketch that draws onto what `tree.paint()` answers draws onto
`picture.copy()`.

On the graphics device the parts kept stay kept as textures. A frame a
session draws live there, as a window shows it, tells the session so, and
in the frames after, a tree the frame reads as a surface of its own shows
a recording kept of an element from a texture the device keeps of it
instead of painting it again, so a frame in which one thing changed draws
only what changed. A texture holds the part's colours rounded to whole
levels, and a frame that shows parts from textures is within four levels
of 255 of the frame painted as vectors, in each channel multiplied by its
alpha. One arrangement can pass that by a level at a pixel: a part that
clips what it holds, where a blur much wider than eight pixels is cut by
the part's own edge. The limit is of the tree's own surface: a composition that blends,
repeats or sharpens it (a trail through `previous()`, a shader with a hard
step) can carry the difference further. To hold that, a part is painted as
vectors where any of these holds: it is turned, scaled or skewed, or
placed between pixels, by its own transform or by anything above it; it
lies wholly off the tree's surface, or its texture would hold more pixels
than the surface or be longer than 8192 of them; it or anything around it
has a `mix_blend_mode` other than `"normal"`, or a `blur` of more than eight
pixels; something within it blends with what lies beneath the part (an
element in it with a `mix_blend_mode` other than `"normal"` that no element
between them groups apart, by an `opacity`, a `blur` or an `overflow` cut);
something within it has a `blur` (a `text_shadow` that blurs and the
shadow of an element with a `border_shape` among them) and it lies partly
off the surface or something within it mixes colours by its
`mix_blend_mode`; with its texture more than three would lie over one place
of it, one that holds such a blur counting as two; it shows a composition;
or it is so small that drawing it costs less than showing a texture, about
what ten glyphs of text cost. Where a part is not shown whole for what it
holds, for its size, or for a blur cut by the surface's edge, the parts it
holds are shown by the same rules, each from the paint after it was first
found as it was before. That is done once the element has stood on whole
pixels for two frames, and only where what of it lies on the surface costs
more to draw than painting each of the things it holds, so a long list
scrolled by is painted from its one recording. Its own `opacity` and `blur`,
and the cuts of what holds it, stand around the texture as they stand around
the recording. An element with a `filter`, a `mask_image` or a
`backdrop_filter`, and one whose steps paint what it holds, is shown whole
or not at all: nothing it holds is shown from a texture of its own.

Making a texture costs what showing it saves over many frames, so a part
becomes one only after it was painted from its recording where it could
have been shown, and an element that changes again before its texture has
saved what it cost rests twice as long before the next. Parts become
textures in a frame after one in which the tree looked otherwise than
before, in no two frames running, no more of them at once than cost
together, with drawing each into its texture, what drawing the tree's
parts does, though always two, and covering together no more pixels than
its surface; the rest follow in the frames after. The device lets a
texture go a few frames after the last frame that showed it.

A tree painted for another maker to show (an `image` of it, a
world that wears it, a composition at a density of its own) is painted
as vectors, and so is one the frame reads too: then it is vectors for
every reader. A frame painted live is a frame like any other: drawn on
the device at another pixel ratio than the one it was painted for, drawn on
the CPU, or asked for its picture or transcript, it shows each part from
its recording, with the pixels and the text of a frame never painted
live. Every frame of a still is painted as vectors, and so is every
frame after one drawn other than live.

`tree.counts` is the work the tree did since it was made, as a
`sigil.elements.Counts`: how many children were `paired` with those mounted
before (of each list gone through, as many as the longer of the two has),
how many times an element was `stated` (styled
by the rules that match it, brought to units and told to the layout),
the layout `arranged`, an element that had anything of its own drawn was
`recorded` (once in a painting, however many of its parts were), and one
that stands beside or in what changed was painted as it was `kept` (the
whole picture answered again among them), and a part was
shown from a texture the device keeps (`textured`). Each count only
goes up, so a test or a bench reads them before and after and subtracts
one from the other. `python/benches/elements.py`,
run from `sigil/`, reports them for each kind of frame beside what each
stage of the frame costs, the slowest of most frames, the first frame
after a tree that stood still, and, where there is a device, what drawing the frame
there costs, live, from the recordings alone, and at its dearest while
parts become textures, and what the whole of a frame does either way.
`--case "remembered parts"` runs one kind of frame alone.

Style, layout and paint are three steps with plain values between them,
so a sketch can stand between any two:

- `tree.find(key)` is the `sigil.elements.Placed` element:
  its `place` in what holds it, `x`, `y`, `width` and `height` with its
  `padding` and `border`; its `origin`, `(x, y)`, the corner of its box on the
  surface, and its `content` rectangle there, all of them where the layout put
  them, before any transform; its `children`,
  and for text its `text`, the `sigil.text.TextLayout` with every glyph. Its
  `element` is the description as it was written; its `own` paint, the
  type it `inherited`, what it `shows` and its layout `settings` are what
  the tree made of them and of the `rules` that match it, every length
  in units. Each of its `own` is a declaration that reads as itself: a
  translate or a `transform_origin` is held as `(amount, share)`, units
  when `share` is false and that fraction of the element's own extent
  when it is true, and is taken back as it is held. These are read,
  never written: where no rule matches and no em or rem is stated, each
  is the very value the element holds, so a write would change the
  description itself; `placed.set` is how one is changed. An element a
  later description left out, or a render that raised let go, refuses
  its `place`, `origin`, `padding`, `border`, `inner`, `content`, `outline`,
  `transform`, `text`, a new `offset` and `set` with `ValueError`.
  `tree.bounds(key)` is where one is seen, the upright `Rectangle` of the surface
  round its box with every transform in it, and
  `tree.hit_test(x, y)` the topmost element with a key at a point: an element
  is hit where its offset and its transform paint it, by its outline, so not in
  the notch of a `border_shape`, outside a rounded corner or where a box, or the
  edge of the surface, cuts it off. One whose `pointer_events` is `"none"` is passed over, and what is beneath
  it is found.
- `tree.measure(element, width=None)` answers the `(width, height)` an
  element would have on the tree's surface before it is described there,
  in the type, colour and stylesheets the tree was made with: in a box `width`
  wide, or as wide as it wants. It touches nothing mounted, and is for a
  tree laid out in boxes.
- `placed.offset = (dx, dy)` paints an element and what is in it away
  from where layout put it, moving no sibling, until the tree is
  described again.
- `placed.set(**declared)` states declarations anew on what is mounted,
  with no new description: a tree described once in `setup` is changed
  this way afterwards. `None` takes a declaration back, so the element is
  what it would be described without it and what a rule or the element it
  is in states shows again; `padding=None` takes back each side's too.
  `content=` replaces a text's string, and is refused of an element that
  shows nothing of its own, such as a box, whose children are described.
  `classes=` and `stylesheet=` replace the
  element's. What only a description gives (`key`, `paint`, `options`,
  `layout`, the children, and the arguments of `text(...)` that say how
  it is broken) is refused, saying what it is. What the element holds is stated again only where what it
  passes down changed (its type and colour, its stylesheets, or, for the
  surface, the size a rem is times), and nothing else in the tree is
  visited. The next description brings the element back to what it
  says.
- `paint=` on an element states how it is painted, what it holds apart:
  a function `(graphics, placed)` that draws with the box's top left
  corner at the origin, or a list of them, each painted over the one
  before. `placed.paint_own(graphics)` is the usual painting, for a
  function that adds to it. The pen starts with the element's colour as its
  fill and the element's type as its own, as a `canvas` does, and its
  stroke is black.

## Known limits

- `placed.set` states an element under what the elements around it last passed
  down, though a signal one of them follows was written since. With
  `variables={"size": size}` on a page where `size` held `"red"`, `size.set(20)`
  and then `card.set(height=var("size"))` in one frame is refused, since "red"
  is no height. It was meant to be taken, as both writes are right together. A
  test should assert that after the two `tree.bounds("card")[3]` is 20. Until
  then ask `tree.lay_out()` between the two.
- What Python counts equal is one value to a tree, so `True` given where
  `1` stood, or `1.0`, is passed over, and a kind of a sketch's own that
  shows the two otherwise goes on showing the first, where a new tree shows
  the second. A kept tree was meant to draw what a new one does. A test
  should assert that a kind that writes `repr(placed.own["level"])` paints
  the same in both after `level=1` is described as `level=True`. Until then
  give such a kind values that differ.
