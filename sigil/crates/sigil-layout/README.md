# sigil-layout

Boxes laid out by Taffy: styles in as CSS text, rectangles out.

The flex, grid and block algorithms are Taffy's, and so are the style a
box holds and the rectangle it is given. This crate is the door to them
for a caller that describes its boxes one property at a time:

- **`Boxes`** is a tree of boxes kept between layouts. `create` makes a
  box, `set_children` gives a box its children in an order, `remove`
  takes one out. A box is a `taffy::NodeId`.
- **`Boxes::set`** sets one property of a box's style from CSS text, and
  **`Boxes::reset`** puts it back to Taffy's default. `PROPERTIES` lists
  every name: the size and its limits, `padding`, `margin`, `border-width`
  and `inset` with their sides, the alignment properties, `gap`, the flex
  properties and the grid ones. Each value is read by Taffy's own parser,
  so a length is `12px` or `50%` and a track list is CSS's,
  `100px repeat(2, 1fr)`. The shorthands that set several sides or both
  gaps are read here. A name or a value that is not CSS's is refused in a
  sentence that names both.
- **`Boxes::set_content`** says a childless box holds content whose size
  only the caller knows, such as text, under a number of the caller's.
- **`Boxes::compute`** lays out a box and everything under it in the room
  given, calling the caller's function for the size of each such content:
  with the number, the lengths already decided, and the room on offer as
  an `Extent` along each axis. Taffy remembers what it was told, so a
  layout after no change asks nothing, and **`Boxes::mark`** says a
  content's size has changed.
- **`Boxes::layout`** is where the last layout put a box: Taffy's
  `Layout`, the border box relative to the parent's with the padding,
  border and margin the style resolved to.
- **`Boxes::changed`** answers the boxes in a tree whose layout is not
  the one it last answered for them (where each stands in its parent, its
  size, its padding or its border), and those it never answered, a box
  before what it holds. A caller that asks after each compute reads back
  only what that compute moved, and nothing after a compute that changed
  nothing. Taffy keeps no record of what a compute changed, so this is a
  walk of the tree, comparing each box with what was answered; a removed
  box is forgotten. A caller whose compute failed does not ask, and the
  next answer holds what that compute moved as well.

## Boundary

A box here has no meaning. What it shows, how its style was arrived at,
what inherits and how it is painted belong to whoever built the tree; the
Python package's `sigil.elements` is one such builder. The crate measures
nothing itself: text is measured by the caller's function, which is how
it stays apart from `sigil-text`.

## Known limits

- A length is in `px` or a percentage. Taffy's parser reads no other unit
  and no `calc()`.
- Rectangles are rounded to whole units, as Taffy rounds them by default:
  every edge lands on a whole unit of the root's room.
- A box whose `position` is `absolute` stands at its `inset` from the
  outer edge of its parent, whatever the parent's `position`. CSS
  measures from the padding edge of the nearest positioned box.
- `display` is `flex`, `grid`, `block` or `none`. There is no inline
  layout: text is a leaf measured by the caller.
