# sigil-layout

Boxes laid out by Taffy: styles in as CSS text, rectangles out.

The flex, grid and block algorithms are Taffy's, and so are the style a
box holds and the rectangle it is given. This crate is the door to them
for a caller that describes its boxes one property at a time:

- **`Boxes`** is a tree of boxes kept between layouts. `create` makes a
  box, `set_children` gives a box its children in an order and refuses one
  that holds it, `remove` takes one out. A box is a `taffy::NodeId`.
- **`Boxes::give`** gives boxes their styles, a whole frame's in one call:
  each with the boxes that take it, as pairs of a property and CSS text over
  Taffy's default. The text is read once for all of them. **`Boxes::set`**
  sets one property and leaves the rest. A style given again as it was
  changes nothing, and one that is refused leaves the boxes as they were.
  `PROPERTIES` lists every name: the size and its limits, `padding`,
  `margin`, `border-width` and `inset` with their sides, the alignment
  properties, `gap`, the flex properties and the grid ones. Each value is
  read by Taffy's own parser, so a length is `12px` or `50%` and a track
  list is CSS's, `100px repeat(2, 1fr)`. The shorthands that set several
  sides or both gaps are read here. A name or a value that is not CSS's is
  refused in a sentence that names both.
- **`Boxes::set_content`** says a childless box holds content whose size
  only the caller knows, such as text, under a number of the caller's.
- **`Boxes::compute`** lays out a box and everything under it in the room
  given, calling the caller's function for the size of each such content:
  with the number, the lengths already decided for the content inside
  the box's padding and border, and the room on offer as an `Extent`
  along each axis. A content wider than the room it was offered, or bounded
  by its box's style, is asked its height again in the width it comes to, and
  so are the boxes round it, so a box is as tall as what it holds is at its
  own width, as in CSS and not as in Taffy's own tree. The last it asks of a
  box it lays out gives both lengths as decided, in a block as in a flex box
  or a grid: the room the content is laid out in, before the box's edges are
  rounded. Taffy remembers what it was told, so a layout after no change
  asks nothing, and **`Boxes::mark`** says a content's size has changed, as
  **`Boxes::mark_contents`** does of all those whose numbers a caller picks
  out.
- **`Boxes::layout`** is where the last layout put a box: Taffy's
  `Layout`, the border box relative to the parent's with the padding,
  border and margin the style resolved to. A box whose `position` is
  `absolute` or `fixed` is relative to its containing block's border box
  instead: the nearest box it is in whose `position` is not `static`, or
  the root, and for `fixed` always the root.
- **`Boxes::changed`** answers the boxes in a tree whose layout is not
  the one it last answered for them (where each stands in its parent, its
  size, its padding or its border), those it never answered, and those given
  another parent since, a box before what it holds. A caller that asks after
  each compute reads back only what that compute moved, and nothing after a
  compute that changed nothing. A removed box is forgotten. A caller whose
  compute failed does not ask, and the next answer holds what that compute
  moved as well.

## How it is kept

The tree is the crate's own, and Taffy's flex, grid and block algorithms,
its caches and its rounding run over it by the traits Taffy gives for that.
`TaffyTree`, its ready-made tree, rounds every box at every layout and says
of none whether it moved, so what one changed text cost would grow with the
page round it. Here three marks lead a layout, each from a box up through
those it is in, so that a walk down enters only what leads to work:

- a **change** to a box takes away what Taffy remembers of it and of the
  boxes it is in, and only those are laid out again, with any box whose
  contents Taffy laid out anew as it measured the box, which it does to find
  their baselines;
- a box **laid out otherwise**, or placed against one that was, is rounded
  again, and so is what stands in a box whose own corner moved, since an
  edge is rounded where it falls in the root;
- a box whose **rounded** layout came out another is noted until `changed`
  answers it.

So a layout costs by the boxes it works out and by what each of them holds,
and not by the tree. A tree after any edits stands as one made afresh does.
One that has a part of it laid out by itself, by a `compute` whose root is
in another box, lays that part out again in its place the next time.

## Boundary

A box here has no meaning. What it shows, how its style was arrived at,
what inherits and how it is painted belong to whoever built the tree; the
Python package's `sigil.elements` is one such builder. The crate measures
nothing itself: text is measured by the caller's function, which is how
it stays apart from `sigil-text`. For the trees of `sigil.elements` that
caller is `sigil-elements`, which knows both.

## Known limits

- A length is in `px` or a percentage. Taffy's parser reads no other unit
  and no `calc()`.
- Rectangles are rounded to whole units, as Taffy rounds them by default:
  every edge lands on a whole unit of the root's room. Taffy rounds sums
  in single precision, so where an edge falls on a half unit the room
  inside a box's padding can come out a unit shorter than it was laid
  out.
- A border of part of a unit is rounded with the edges it stands between, so it is not of one width all round: one of 0.5 on a box
  that begins at a whole unit is 1 at the left and at the top and nothing at the right and at the foot, and one of 1.5 is 2 there and
  1 here, however many pixels a unit has. It was meant to be alike on every side, as a browser makes a border a whole number
  of pixels and one at the least. A test should assert that a border of 0.5 comes out as wide at the right as at the
  left. Until then state whole units, or draw the line by a stroke or by a shadow with `inset=True`.
- A flex container whose width comes from its content asks each child
  its height at the width the child takes on its own, and keeps that
  height when the child ends up narrower, from a percentage width that
  only then resolves or from shrinking. CSS gives the child the height
  it has at its final width: a text `50%` wide in a row as wide as the
  text is one line high here, where it wraps.
- Children of a row whose grow factors come to less than 1 have the gaps between them taken off
  the room twice: in a row 400 wide with a gap of 40, two of a basis of 100 that grow by 0.2 and
  0.3 come to 116 and 124. They were meant to share half of the 160 that are left, as CSS has it. A test
  should assert 132 and 148. With no gap they are right. Until then keep the sum at 1 or more.
- A row, and a grid with a track in `fr`, whose width comes from its content is as wide as that would like to
  be, past the room there is, so a text in it stays on one line and runs over the edge; in the middle of
  a box it runs over both. A block stops at the room. They were meant to as well. A test should assert that in
  a root of 300 a row that is not stretched and holds a text 600 wide is 300 wide and the text has
  several lines. Until then state a `max_width` of `100%`.
- A leaf whose size its caller measures is told the room it is offered as if that were its width. So one that is itself an item
  of a grid is as wide as its cell whatever `justify_items` says, and in a box that is as narrow as its
  content can be, `min-content`, it comes out several times as tall as the box, over what is
  under that. It was meant to be asked its own size wherever its parent has not
  decided one. A test should assert that a text in a grid of `justify_items: center` is as wide
  as its words, and that a `min-content` box is as tall as the text in it. Until then put the leaf in
  a box of its own, and state a width.
- A border's width is what is left between two edges that were each rounded, so one of 1.5 is 2 wide
  at the top and at the left and 1 at the others. It was meant to be one width all round, rounded down and
  never under 1, as CSS has it. A test should assert that the four sides of such a border are
  1. Until then state whole widths.
- A content is asked its size and not its baseline, so a leaf aligned by
  its baseline stands on its bottom edge. A flex column has the baseline
  of its first child, which is how a caller says where one is.
- A `Boxes` stays on the thread it was made on: a length in Taffy's style
  may hold an address, so the style is not `Send`.
- `display` is `flex`, `grid`, `block` or `none`. There is no inline
  layout: text is a leaf measured by the caller.
