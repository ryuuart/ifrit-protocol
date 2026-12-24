# sigil-elements

What the elements of a tree hold between frames: the texts in their
boxes, and what is painted for each.

It is a crate because it joins three that may not know each other.
`sigil-layout` places boxes and asks somebody how large a leaf's content
is; `sigil-text` sets text and has never heard of a box; `sigil-picture`
records a drawing and does not know who drew it. The code that answers the
one from the others stands above them, and with no Python in it is
understood and tested by itself.

## The texts

- **`Text`** is a paragraph with the settings lately made of it. `set`
  answers it broken at one extent (how long a line may be: a width, or a
  height for text in columns), setting it only when that extent is not
  among the last sixteen asked for. `size` answers how large `set` would
  come to at an extent, and `measure` how large a leaf is in the room a
  layout offers, in whole units; `least_size` answers how large the text is made
  as narrow as it goes, which `measure` answers where a layout asks for the
  least. The last sixteen sizes are kept apart from
  the settings: a length layout asks about and nothing is painted at has its
  lines broken and no glyph read. A `Text` holds its paragraph shaped, so no
  further length and no other text shaped meanwhile has it shaped again.
  `set_in` sets it into a flow of the caller's, afresh each time.
- **`Texts`** holds the text of each leaf that shows one, under the
  number the leaf's content has in `Boxes::set_content`. `compute` lays
  the boxes out, measures those leaves from their texts, and calls the
  caller's function only for the leaves it holds nothing for. It answers
  which texts were laid out in lines of another length than before, and
  that length, which is what a caller paints them set at. Fonts set one
  text at a time, and `compute` is refused while those of a text it holds
  are setting another; `busy` says whether they are, so that a caller can
  tell that refusal from any other.

A length layout has decided is answered as it is; any other is rounded
up to a whole unit, so that a box on the surface's grid is never smaller
than the text in it.

Whoever gives a leaf another text marks its box, since the boxes keep
the sizes they were told; `Texts` does not mark for them. A font registered
in the fonts of a text is the exception: what is kept of the text goes, and
the next `compute` measures its leaf again and answers it.

## What is painted

**`Tree`** holds an element for each `NodeId` it handed out: what the
element draws, where and how it is laid down, and what it holds. It draws
nothing itself. Whoever knows how an element looks draws it in up to six
`Part`s, each a picture from the element's own corner, and the tree says
which are to be drawn and puts them together:

```text
cut      the edge what it holds is cut to: a path, handed over by `cut`
box      its box
content  what it shows
steps    an author's own drawing, in place of the box and the content
         ... what it holds, by depth and then in order, unless the steps paint it ...
over     its strokes and its outline
effect   the whole of that, made into something else
```

A paint tells the tree what changed (`mount`, `order`, `release`, `draws`,
`place`, `mark`), draws what `asks` answers, hands each part over with
`drawn` or `cut`, and takes the whole from `picture`. The tree calls nobody
back, so whoever draws may ask it anything meanwhile: `inside`, which an
effect is made of; `children`, for an author's drawing that paints what the
element holds, and `whole_of`, for one that paints an element by itself, of
which `asks` answers the parts to draw when it is asked for the element
`itself`; `part`, one part as it is kept;
`beneath`, for a drawing made of what is behind it, with what the steps it
is in drew so far laid `over` that; and `placement`.

- **A part is drawn again** when it was marked, when `Draws::always` names
  it, or when the last drawing of it was `volatile`, having read a thing the
  tree is not told the changes of. One drawn as it was before changes nothing above it.
- **An element's `Placing`** is its transform, depth, opacity, blend and
  blur, and whether it is hidden. None of that is in the element's
  recording: one that moves or fades is laid down anew where it is held and
  is not drawn again.
- **What is kept** is a picture for each part and one recording for each
  element, and what is laid down is held by reference, or copied where it is
  no more than a few short operations. A change writes the recordings of the
  elements it is in, up to the root. Each of those lays down all that the
  element holds, so the cost of a change is the number of elements beside
  the path to it, and no element off that path is read.
- **What a kept tree draws is what a new one would**, given the same parts:
  the tests hold the two equal over random histories of marks, moves,
  orders, releases and paints that were broken off.
- **`picture_with`** answers the whole with other pictures in place of what
  some elements draw, such as a texture each was drawn into, and keeps
  nothing of it.
- **`redrawn`** reads the tree with some parts drawn otherwise, such as at
  another time, and keeps nothing of it. `every` answers the parts to draw
  for that.
- **`changes`** and `paint` say in which paint what an element draws, and
  where it stands, was last another, for whoever keeps something made of it.
- **`counts`** says what was asked, written and visited.

An element's name is a number with a generation in it. One that was let go
is refused for good and never means a later element.

A tree may be handed to another thread, and holds nothing that is tied to
one.

## Boundary

The crate owns what a leaf's text comes to, and which drawings of a tree of
elements still stand and how they are put together.

It does not own the boxes, which are `sigil-layout`'s and are lent to it for
a layout; how text is shaped and broken, or the fonts, which are
`sigil-text`'s; what an element is, inherits or states, or how any part of
it looks, which is described in Python; what a change of a style makes
stale, which whoever makes the change marks; what an effect does; or what
becomes of a picture on a device, which is `sigil-picture`'s and
`sigil-compositor`'s. A picture kept here says nothing of a size, a scale or
a device.

## Known limits

- A `Text` is one paragraph set by itself in one column. Text that runs
  round other elements, goes on from one element into another, stands in
  several columns or is lined up by its baseline is measured by the
  caller.
- A `compute` refused for its fonts has already laid the boxes out, with the
  texts in those fonts given no size, and the boxes keep that until those
  leaves are marked.
- Between `asks` and `picture` only marks may be made, and moves that change
  no depth. An element mounted or first shown there was never asked for, and
  the paint is refused until it is.
- Steps that paint what an element holds are drawn again whenever anything
  in it changes. What lies beneath an element inside them is told only from
  their element inwards: how much they have painted by then only they know.
- An effect is asked for whenever anything in its element is come to, before
  it is known whether what is in it came out the same.
- An element whose list is written lays down everything it holds again, one
  entry for each. The lists are written one after another on the thread that
  asks for the picture.
- What an element's cut leaves out is still kept, asked for and laid down.
- Nothing here says which element is under a point.

Its tests set text in the instrument fonts, which
`python assets/fonts/install.py` installs.
