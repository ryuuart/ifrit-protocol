# A text among elements

A text shows strings and spans, in the order they read:
`text("Signal ", span("lost", font_weight=700, color="#ff5a4e"))`. A
`sigil.elements.span(*parts, **style)` states the type and colour of its
stretch: `color`, a colour, `background`, another behind its words, and any style property of `sigil.text.layout` but
those of the lines of a whole text, such as `text_indent`, `tab_stops` and
`direction`, which are refused there, as the words of alignment, `text_stroke`
and `paint_order` are. What it does not state is
the text element's, or that of the span it is in. A
`sigil.elements.ruby(base, annotation, **style)` is a stretch with a short text
set small beside it: `text(ruby("東京", "とうきょう"), "へ行く")`. Its base is a
string, a span or a list of parts, set as the text round it is; its
annotation is one text, in half the size of the base, and `style` is of the
annotation alone, `ruby_position`, `ruby_align` and `ruby_overhang` among it.
A ruby in a ruby is a base with two annotations. The text is still one
paragraph, broken, aligned and measured as a whole, and its shadows are cast
by every span alike. Where no span states a colour the element's colour
paints, so stating another colour sets nothing again.

`text_stroke` is a line round every letter: a width and a colour,
`"2px #101820"` or `(2, "#101820")`, a width alone in the text's colour, a
`Stroke` for its join, cap and dashes, or `"none"`. It lies half inside the
letter, over its fill, and `paint_order="stroke"` puts it under, so the
letter keeps its weight. Shadows are cast by it too, and it changes over a
`transition`. A `Stroke` that says which part of an outline it runs along or
which side it lies to is refused, and so is a gradient laid against the box.
`text_box_trim`, with the `text_box_edge` it is cut back to, is the text's
own and inherited by nothing, and does nothing where the text is parted by a
`column_count`, runs round something or goes on into another element.

A text whose pieces move is given `move=`, a function of each
`sigil.glyphs.Piece`, by letter or `by="words"` or `by="lines"`:

```python
from sigil.elements import text
from sigil.glyphs import Move, enter

def title(time):
    return text("Each letter rises", font_size=48, text_stroke="2px #101820", paint_order="stroke",
                move=lambda piece: enter(piece.index, time, Move((0, 24)), total="400ms", count=piece.count))
```

It answers a `Move`, `None` for a piece that stays, or a dictionary of what
`Piece.draw` takes, `{"move": ..., "tint": ...}`. The text is set, broken
and measured as it stands still, so what is round it does not move, and its
colour, stroke and shadows go with each piece; a line under it or through it
and the marks of a `text_emphasis` are not drawn, and a text with a `ruby` in
it is refused. A function is known by its identity, so one that reads a time is
written anew with each description, as here. `sketches/moving_type.py` has
many such texts.

How a text is broken is its own: `text_wrap`, `max_lines`, `text_overflow`,
`paragraph_spacing` and `writing_mode` are keyword arguments
of `text(...)` with the meaning `sigil.text.layout` gives them, stated by
that text alone, and refused by `text(...)` where they are written: a
`text_wrap` or `writing_mode` it does not name, a `max_lines` that is not a
whole number from zero, a `paragraph_spacing` below zero and a `text_overflow` that is
not text. A text in a vertical writing mode stands
in columns that break at the height layout gives it and is as wide as its
columns come to, so it is told where to break by a `height`, its own or
that of the box it is in. Columns that stack from the right start at the
right of a room wider than they need.

Text runs round other elements, stands in columns and goes on from one
element to the next by settings of the box layout, in CSS's words.
`float="left"` or `"right"` puts an element at that side of the box it is
in, level with the child after it, and the lines of the text that comes
after run beside it and on beneath it; the box is tall enough to hold it,
and `clear` puts a child below the floats before it:

```python
box(image(portrait, float="left", width=120, margin=(0, 12, 6, 0), shape_outside="circle()"), text(story))
```

A float is one in any box whose children stack downward, `box(...)`
among them, and in a row or a grid is a child like the rest. The text
keeps clear of its margin box, or of what `shape_outside` states: the name
of a box, `"border-box"` following its rounded corners or its
`border_shape`; one of CSS's `circle()`, `ellipse()`, `inset()` and
`polygon()`; or a path or a function of the width and height, as
`border_shape` takes. `shape_margin` is room round that, and neither reaches
past the margins of a float. An element out of the flow is run round where
it states `wrap_flow`, the word of the CSS Exclusions draft: `"both"` sides
of it, only its `"start"` or its `"end"`, or `"clear"` for neither. It
reaches every text in its containing block that it stands over, so moving it
by `left` and `top` parts the lines as it goes; an offset or a transform
moves only where it is painted. On an element in the flow it says nothing.

The columns of a vertical text run round the same things. Beside a float they
start beneath it, or beneath the shape of it, and go the whole height of the text
past its side; round an element that states `wrap_flow` they are above it and
beneath it, `"start"` being above and `"end"` beneath:

```python
box(image(moon, float="right", width=120, shape_outside="circle()"), text(story, writing_mode="vertical-rl", height=300))
```

`column_count` and `column_width` set a text in columns, `column_gap`
apart, with a `column_rule` such as `"1px solid #ccc"` between them. They
are as near one height as the lines divide, in a room of a stated height
too unless `column_fill` is `"auto"`, which fills each before the next.
Text such a room does not hold goes on in columns past its edge, unless it
has a `text_overflow` or a `max_lines` to end by.

A text that states `flow_into="story"` sends what it shows into the flow
of that name, and each `text(flow_from="story")` shows what of it the ones
before had no room for, in the order the tree has them. Stating both, a
text holds the story and is the first to show it; stating `flow_into`
alone it takes no room where it is written. The text keeps the type, colour
and alignment it was written in, and is told by its own `text_overflow` how it
ends when the last has no room. An element with no height of its own is as
tall as all that is left. `placed.text` is the lines that element shows,
and its `overflow` the character the next begins at. An element on its way
out keeps the lines it had and is no part of the flow, so one story takes
the place of another in the render that says so:

```python
row(text(story, flow_into="story", flow_from="story", width=200, height=120), text(flow_from="story", width=160))
```

No line of a paragraph is left alone where it breaks from one column or
one element to the next: `orphans` lines of it stay before the break and
`widows` go on after it, two of each unless the text states otherwise, as
in CSS.

The text is shaped once however many show it, and is set again only when
it, a room it is set in or what stands in that room changes. More than one
arrangement may fit such a text, so each layout of a tree that holds a
float, a `wrap_flow` or a flow starts from none, and a tree kept from the
frame before comes to the one a new tree comes to. Text set round something,
in columns or through a flow takes for each line all that fits, whatever its
`text_wrap`. A vertical text is not divided by `column_count` or `column_width`,
which it passes over, and one that states `flow_into` is refused
(`sketches/page_makeup.py`).

## Known limits

- A line drawn with all the text in an element is as thick as the type of
  each text has it where its `text_decoration_thickness` is a percentage,
  `"auto"` or `"from-font"`: under `box(text("a", font_size=40), font_size=10,
  text_decoration="underline 10%")` it is four units thick. It was meant to be
  one, by the type of the element that asked, as CSS has it. A test should
  assert that. Until then state a length: an em is times the size of the
  element that states it.
- A line whose element is coloured by a paint, a gradient or a shader, and
  not by a colour, is drawn in the colour of an element in it that states
  one, where it was meant to keep the paint. A test should assert that the
  line under `box(text("a", color="red"), color=gradient,
  text_decoration="underline")` is drawn with the gradient. Until then give the
  line a `text_decoration_color`.
- Text keeps clear of the box of an image, or of an outline that is stated, and nothing takes the image's own coverage for that
  outline: `shape_outside=` refuses an `Image` with a `TypeError`. So a photograph that is clear round a leaf is wrapped as
  the rectangle it came in, unless the outline of the leaf is written down beside it. It was meant to be what CSS has, a
  `shape-outside` that is an image, with a `shape-image-threshold` for how much covers. A test should assert that beside an image 60
  square that floats left, clear but for its left 10, with `shape_outside` the same image, the lines begin at 10 and not at 60, and
  that with a threshold above what covers there they begin at 0. Until then state it as a function of the box or as text:
  `shape_outside=lambda width, height: Path.rect(0, 0, 10, height)`.
- Beside an element that states `wrap_flow="start"` or `"end"` a text follows the `shape_outside`, but its
  `shape_margin` reaches no further than the element's own margin, as a float's does, where that of `"both"` goes
  as far as it says. So one box with a `shape_margin` of 30 and no `margin` keeps the text 30 away on both sides or
  touches it on one. All three were meant to go by the one that is stated. A test should assert that a `shape_margin` of 60
  makes the lines beside a box that states `"start"` shorter by 60. Until then state a `margin` as wide beside it.
- A text with a `text_box_trim` raises a `ValueError` as soon as it runs round something, a float beside it or an
  element with a `wrap_flow` that is moved over it, which stops the picture of a sketch in the middle of a movement. The trim was meant to do
  nothing there. A test should assert that beside a float a text with `text_box_trim="trim-both"`
  has the lines and the height that it has without. Until then leave the trim out where anything may come beside the text.
- A text along a path is drawn by the pen, in a `canvas` or a paint step,
  and is no element of its own. A text whose pieces `move` has no line
  under it or through it and no emphasis marks, and may hold no `ruby`: none
  of them belongs to a piece.
- Half of a surrogate pair, which is a `str` to Python and which JSON may write as
  `"\ud83d"`, stops the picture when a text is given it: every frame it stands in raises a
  `UnicodeEncodeError`, inside an `error_boundary` too, which does not show its fallback.
  It was meant to be drawn as U+FFFD, as browsers draw it. A test should assert that
  `text("\ud83d")` is the picture of `text("\ufffd")`. Until then
  `words.encode("utf-8", "replace").decode()` has a question mark in its place.
- The columns of a vertical text go on from one part of a page to the next in a
  layout of `sigil.text`, through `Flow.columns` and `Flow.frames`, and not in
  `sigil.elements`: `column_count` and `column_width` say nothing of one, where in
  CSS they divide its height, and `flow_into` refuses one. A test should assert
  that a vertical text 100 tall with `column_count=2` and no gap has a second row
  of columns 50 down.
- A text of one paragraph of three lines, set in two columns, has its last line alone
  in the second, whatever `widows` and `orphans` say. A column gives up lines it would
  leave alone, or send on alone, only while it keeps one, and three lines cannot be
  parted into two and two, so they are parted as they stood. The columns were meant to
  be as tall as such a paragraph where nothing states their height, as CSS has it. A
  test should assert that with `column_count=2` and no `height` all three lines stand in
  the first column. Until then give the text a `height` that holds them and
  `column_fill="auto"`.
- An `InlineBox` given to `text` as one of its children is written out as words: `text("a ", InlineBox(10, 10), " b")` says
  `a 1010baseline b`, since a tuple is taken for a list of children. It was meant to be refused, by a message that names
  `sigil.text.layout`. A test should assert that. Until then see the next.
- A text of `sigil.elements` keeps no room for an `InlineBox`; a layout of
  `sigil.text` does. A `canvas` or a paint step can draw such a layout.
