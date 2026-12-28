# Components: `sigil.elements`

Sigil's own components are a tree of elements laid out in boxes and
painted by the drawing verbs. An element is a function call and a plain
value, not changed after it is made: setting anything on one is refused,
and another is described instead, or a mounted one restated with
`placed.set`. Only in the body of a sketch that is a function is it a thing that
is changed by assigning to it, as [*A sketch that is a function*](../sketch/function.md) tells, and equal
to nothing but itself. `box(...)` stacks its children
downward, `row(...)` runs them across, `grid(...)` fills tracks,
`text(...)` is text. Children are
positional, lists and generators among them are opened in order, a
string or a number is text, and `None`, `True` and `False` are nothing,
so `condition and child` is a child or nothing; `0` and `""` are text. A
signal or a computed is whatever its value is, as [*A child that is a
signal or a computed*](over-time.md#a-child-that-is-a-signal-or-a-computed) below says. A
dict, a set and bytes are refused: the first two hold no children in an
order, and bytes are not text. Two elements are equal when they hold
equal children and state the same, each declaration as it is read:
`box(font_size=12) == box(font_size="9pt")`, and
`box(background=None) == box()`, since `None` for a declaration says
nothing, so a component hands on what it was given or was not. A component
is any function from data to an element:

```python
from sigil.elements import Tree, box, row, text

def channel(label):
    return row(text(label), key=label, padding=12, background="#203040")

tree = Tree(480, 180, padding=24, gap=12, background="#101820", color="#e6edf3")
tree.render([text("Signal", font_size=24), box((channel(label) for label in ("Red", "Green")), gap=8)])
```

Keyword arguments are declarations, of three groups:

- **Layout settings** belong to the layout that places the element, not
  to the element: it keeps them as written, a list as a tuple, and the
  tree's layout reads them. Under the layout a tree has when given none,
  `sigil.elements.BoxLayout`, they are CSS's box model with underscores
  for hyphens (`sigil.elements.LAYOUT`): `width`, `min_height`,
  `padding`, `margin`, `border_width`, `gap`, `align_items`,
  `justify_content`, `grid_template_columns`, `position`, `inset`,
  `overflow` and the rest, and `flex`, which an element takes for the three
  of them that it states and which is no name of its own there. A number is a length in the surface's units,
  text is CSS as written (`"50%"`, `"1fr 2fr"`, `"0 0 1px"`, a zero
  needing no unit), a tuple or a list is its parts in
  order, each a number or text. Of what one element states, a setting for
  one side stands over the one for every side, in whatever order they are
  written: `padding_left` over `padding`, `bottom` over `inset`,
  `column_gap` over `gap`. Of a border's widths, colours and styles, the one
  written last decides, and so it does of `flex` and the three it states.
  `flex` is how an element shares the room of the row or the column it is in,
  as CSS writes it: how much it grows, how much it shrinks and the size it
  does so from. `flex=1` has every element that says so take an equal part of
  the whole room, `flex="2 1 200px"` states all three, `flex="1 auto"` shares
  only what the contents leave, `"auto"` is `"1 1 auto"`, `"none"`,
  `"0 0 auto"`, keeps an element at its own size, and `"initial"` is
  `"0 1 auto"`, which is how one that says nothing is laid out. The size is a
  length, a percentage or a word such as `"auto"`, `"content"` or `"min-content"`,
  and not a `calc()`; what is none of them is refused where it is written. A number that is
  left out is 1. A size that is left out is `"0%"`: nothing of a row or a
  column that has a size, and in one as large as what it holds, where a
  percentage is of nothing, the size of the element's contents. So a card as
  tall as its text keeps a body of `flex=1, overflow="hidden"`, which
  `flex="1 1 0px"` would leave no height. The three are `flex_grow`,
  `flex_shrink` and `flex_basis`, each a word of its own. The surface is the tree's width by height at its
  corner, whatever its own declarations or a rule state of its size or where
  it stands; what it states inside it, such as `padding` or `gap`, it keeps.
  The box layout puts every edge it places on the whole unit of the surface
  nearest it, as Taffy rounds, so how wide a box comes out depends on where
  it starts: a box 10.4 wide is 10 wide where it starts at 0, and 11 where
  it starts at 0.4 and so ends at 10.8. A text's box is a whole number of
  units each way, so that rounded it is never smaller than what is set in
  it, and the text keeps the lines it was laid out with in the room it had
  before its edges were rounded, aligned in the room it is painted in. An
  element whose `position` is `"absolute"` leaves the flow, and its insets,
  percentages and size are measured against its containing block: the room
  inside the border of the nearest element it is in whose `position` is not
  `static`, or the surface when there is none. So a box that something
  stands freely in says `position="relative"`. `"fixed"` is measured against
  the surface whatever it is in. In a direction with no inset it stands
  where the box it is in would put it: at the start of a row or a column as
  its only child, or after what is before it in a `"block"`. It is painted
  with the box it is in, so that box's transform moves it and its `overflow`
  cuts it, and a transform makes no containing block, which are CSS's rules
  only where the box is positioned. A grid that holds nothing is as tall as
  the tracks it states. `align_items="baseline"`, and `align_self` on one
  element, stand texts on one line, by the first line of each or of what a
  box holds first; an element with no text in it stands on its bottom edge.
  Each box is on a whole unit still, so two lines agree to within one.
- **Paint** (`sigil.elements.PAINT`) is how the element is painted, and
  layout hears none of it. Its own box: `background`, anything a graphics
  fills with (a colour, a `Gradient`, an `Image` or its `pattern()`, a
  composition, or a surface a device is handed, as its name with its width
  and height), a fill laid against the box, or a list of any of these, with
  `background_blend_mode`, below; `border_color`, any of those but a fill
  laid against the box, and `border_style`, with `border_width`; `outline`
  and `stroke` with what goes with each, below; `border_radius`, and
  `corner_shape`, below; `box_shadow`; and `border_shape`, the outline all
  of those follow in place of the box. The group it makes with what is in it:
  `opacity` fades them as one, from 0 to 1, a number beyond either read as
  that end, as CSS reads it; `mix_blend_mode` names how they meet what is
  beneath, by the names `Graphics.layer` takes, `blur` blurs them by a
  Gaussian of that standard deviation, and `filter`, `backdrop_filter` and
  `mask_image`, below, are CSS's. Where they are painted: the transform
  declarations below.
- **Type** (`sigil.elements.INHERITED`) is what text is set in: `color`,
  `text_stroke`, `paint_order` and `text_shadow`, how its letters are
  painted; `text_align`, `text_align_last`, `text_justify` and
  `text_box_edge`, how its lines stand; and the style properties of
  `sigil.text.layout` (`font_family`, `font_size`, `font_weight`,
  `line_height`, `lang`, `font_kerning`, `font_smooth`, `text_orientation`,
  `text_combine_upright`, `text_autospace`, `text_autospace_size`,
  `hanging_punctuation`, `hanging_marks`, `mojikumi`, `line_margin`, `text_indent`,
  `white_space_collapse`, `text_emphasis`, `ruby_position` and the others), any of which may stand on a box for the texts in it. An element
  that states none has the value of the element it is in. The lines of a
  `text_decoration` are drawn with all the text in the element that states
  them instead, in its colour, whatever an element in it states, as for a span. So is
  `image_rendering`, how the pixels of images are shown, `pointer_events`, whether
  the pointer passes over it, and `variables`, below.

What an element declares stays as it was given. A list is held as a
tuple, and a dictionary, any other mapping and a `sigil.Path` as a copy,
however deep one is in another, so a sketch that edits its own afterwards
changes no element; an image, a maker and a function are held as they are,
and so is what the element shows. An element refuses to have anything set on
it, and its `settings`, `own`, `inherited`, `declared` and `options` refuse
to be written into.

A length is a number of the surface's units, which are CSS's px, or text
that names its unit: `"12px"`; `"12pt"`, a point being 96/72 of a unit;
`"1.5em"`, times the size of the element's own type; `"0.75rem"`, times
the size of the tree's root, the surface, which is 16 unless
`Tree(font_size=...)` or a rule that matches the surface says otherwise. In
`font_size` itself an em is times the size of the element it is in, and in
the root's own `font_size` an em and a rem are times 16. Every declaration
that takes a length takes these: the box layout's settings, several in one
text or a tuple (`padding="0.5rem 1.5rem"`, `padding=("0.5rem", 24)`) and
inside grid tracks (`"repeat(2, 10em)"`, `"minmax(4rem, 1fr)"`), and the
settings a kind starts its elements from; `font_size`, `letter_spacing` and
`word_spacing`, `text_decoration_thickness` and `text_underline_offset`, on
an element or a span, and a span's `vertical_align`; `line_margin`; `border_radius`; an
outline's, a stroke's and a `text_stroke`'s lengths;
`blur`; `translate_x`, `translate_y` and `transform_origin`; and the lengths
of a `Shadow`. A layout of a sketch's own is given its settings as written.
A percentage is taken in CSS's box properties, in `border_radius`, in `translate_x`,
`translate_y` and `transform_origin`, in a gradient's `at`, stops and `size`, in
`text_decoration_thickness`, `text_underline_offset` and `vertical_align`,
and nowhere else. `line_height` is a multiple of the size, a number, a
length as text, such as `"22px"` or `"1.5em"`, or `"normal"`, as tall as the
face asks and what text has unasked. A `letter_spacing`, `word_spacing`,
`line_margin` or `text_shadow` in ems is times the size of the element that
states it, and what is in that element inherits it in units. A span's
`font_size` in ems is times the size of the text or span it is in. When the
size an em or a rem is times changes, by a new description or by
`placed.set`, every length worked out from it changes too.

A number is anything Python counts as one (a `numbers.Number`), numpy's
and a `Fraction` among them, but not a truth value, `True`, `False` or
numpy's, in every declaration that takes one. Every number has a range:
it is finite and no further from zero than 2^24, however large an integer is written,
past which single precision no longer holds every whole number; and as
CSS has them, sizes, `padding`,
border widths, gaps, flex factors, grid tracks, `font_size`, `blur`, radii,
`line_height`, `font_stretch`, `horizontal_scale` and
`text_decoration_thickness` are zero or more, `aspect_ratio` is above
zero, and `font_weight` is from 1 to 1000. `letter_spacing`, `word_spacing`,
`margin` and the transform's numbers take either sign. A number out of
its range is refused with the declaration's name, where it is written,
or for a layout setting when the tree is rendered. A size a kind
measures its content as that is not two finite numbers is refused when
the tree is laid out, naming the kind, and a length it measures below
zero is none.

A keyword that nothing declares is refused where it is written, with the name
it is nearest to: `box(widht=3)` is told "'widht' is not something a box declares:
did you mean 'width'?". Of `vertical_align` and `initial_letter` it says that a span
states them. A name that some layout takes is refused when a tree mounts the
element under another, because that is when its layout is known, and so is any
name of an element made at the top of a file, where the layout may be written
further down. A paint or type
declaration, a span or a `Shadow` given a length that is not one is
refused where it is written, naming the declaration: `text("a",
font_size="big")` is refused by `text`. So is a `background`, `border_color` or
`color` that is not a colour or a paint (`background="#ff000"`), a fill laid
against the box given as a `border_color` or a `color`, which are not
laid against a box, a `mix_blend_mode` no layer has
(`mix_blend_mode="overly"`), a `font_family`, `font_variation_settings` or
`font_feature_settings` that is not text, `font_variation_settings` or
`font_feature_settings` that are not a list of settings as CSS writes them,
read whole (`font_feature_settings="liga"`), a word of a `font_style`, a
`text_decoration`, a `font_variant_caps` or another of the type that CSS or the
engine does not have, a `text_align` that is not `start`, `center`, `end`, `left`, `right` or
`justify`, and an image's `object_fit` that is not one of its four. A layout
setting is the layout's to read, so one it cannot take is refused when the
tree is rendered. `key` names an element among its siblings, and is any
value a dict can hold as a key; another is refused where it is written.

A layout says what it takes. `BoxLayout.settings()` lists the names, and
`BoxLayout.Settings` is a class with a field for each, so the same
settings can be written as one object that an editor or a prompt
completes: `box(layout=BoxLayout.Settings(width=120, gap=8))` is
`box(width=120, gap=8)`. A field of the object equal to the value it has
when unstated is not stated, whether or not it was written, so a rule or
the element's kind may still state it. To state that very value over a
rule, write it as a keyword, beside the object or without one. A setting
the element states, by its keywords or a rule, beats the same setting its
kind starts from, under any layout. CSS text the box layout has read once is
not read again while it is kept, and it keeps a bounded number, so a length that changes every frame
is read once a frame and does not grow what it keeps. The keywords that say
something of one another, those of the border, the outline and the
transition, are read once in the same way for each way they are written
in text and numbers, whatever else the element states beside them.

Declarations shared by many elements are written once, in rules. Every
element takes `classes=`: names in one text separated by spaces, or a
list of names, each a name a selector spells after a dot. A dictionary, by
itself or in the list, has a condition for each name, which the element
carries where that is true: `classes=["card", {"lit": level > 0.5}]`. They are part
of the element, so two that differ only in classes are not equal.
`sigil.elements.rule(selector, **declared)` makes a
`sigil.elements.Rule`, CSS selector text and the same declarations an
element takes, as the same keywords; a rule is a value and does not
change. A `sigil.elements.Stylesheet` is rules in order.
`Tree(..., stylesheet=...)` and any element's `stylesheet=` take a
stylesheet, or rules and stylesheets in a list, flattened in order with
`None` passed over, and a stylesheet applies to the element it is given to and everything in it:

```python
from sigil.elements import Tree, box, row, rule, text

tree = Tree(480, 180, background="#101820", stylesheet=[
    rule(":root", font_family="Inter", font_size="16pt", color="#e6edf3"),
    rule(".title", font_size=32),
    rule("text.title", color="#ff5a4e"),
    rule(".lit", background="#203040"),
])
tree.render(box(text("Signal", classes="title"),
                row(text("A"), text("B", font_size=10), classes="lit", padding=8,
                    stylesheet=[rule("text", color="#58a6ff")])))
```

A selector is a comma list of compounds, and a compound is a kind's name
(`text`, `box`, `row`, `grid`, `image`, `canvas`, or a sketch's own kind
by its `name`) or `*`, any number of `.name`, and `:root`, `:hover` and
`:active`. `:root` is
the element the stylesheet was given to; for a tree's stylesheet that is the
surface, whose own declarations are the tree's keywords. `:hover` and `:active`
hold for a thing of a sketch that is a function while the pointer is over it
or pressed on it, as [*What a thing hears*](../sketch/events.md) tells. Any other form
(a combinator such as a space or `>`, another pseudo-class, an id, an
attribute) is not matched, and is refused when the rule is written,
saying which form it is.

A matching rule is as if its declarations were written on the element,
beneath the element's own keywords: they are sorted by the element's
kind and read as its own are. The element's keywords beat every rule, a
rule beats what the element's kind starts from. `None` on an element is as
if the name were not written, so what a rule says of it shows, and an
element that is to have none of what a rule gives states that:
`background="transparent"`, `padding=0`. `None` in a rule takes the name
back from the rules weaker than that one. As in CSS, what a stronger level
states of every side takes the place of what a weaker one says of one of
them: with `padding=10` on an element a rule's `padding_left` says nothing,
and `padding=None` in a stronger rule takes that back too. So do `margin`, `inset`, `gap`,
`overflow`, `border_width` and the others that state several at once, and
so does what `placed.set` states over what stood. Among matching rules the
more specific wins (its classes, `:root`, `:hover` and `:active` counted first, then its
kind; `*` weighs nothing; a comma list weighs the alternative that
matched), then the rule of the stylesheet given nearer the element, then the
later rule. Type a rule states is inherited as type written on the
element is, an em or a rem in a rule is resolved as if written on the
element, and a `font_size` any rule of the tree's stylesheet states for the
surface (a `:root`, a `box` or a `*` rule alike) is what a rem is times.

What an element reads when it is written, a rule reads when it is
written: a `font_size`, a spacing, an `opacity`, a colour, a
`mix_blend_mode`, a shadow, a transform, a `border_shape` or any type that
is wrong is refused by `rule`, naming the selector. A layout setting is the
layout's to read, so one a rule states is refused when the tree is rendered,
by the layout, naming the selector. What an
element is given beside its declarations (`key`, `paint`, `content`,
`options`, `layout`, `classes`, `stylesheet` and its children) is refused by
`rule`, saying what it is. The arguments of `text(...)` that say how it is
broken, such as `max_lines`, are refused of a text alone: by `rule` where
the selector names `text`, by `text(...)` in a `starting_style` or an
`ending_style`, and when the tree is rendered where a selector such as
`.note` matches one. A kind of a sketch's own may declare those names, and
rules state them for it as they do any other.

`placed.rules` are the rules that matched a placed element, weakest
first, so a sketch can show where a value came from; its `own`,
`settings` and `inherited` hold what they and the element came to, and
its `element` is what was written. Classes or a stylesheet stated anew, by
`placed.set` or a new description, restyle what they reach, and nothing of a
rule that no longer matches remains.

Matching costs a lookup, not a scan. A rule is read once, when it is
written, and a selector's text parsed once however many rules are
written with it, as a text of class names is checked once however many
elements carry it; each is kept up to a bound. A stylesheet is indexed
once, by the classes, kinds and `:root` its selectors name. What an
element's kind, classes and rootness match is kept while the same
stylesheets are in force, up to a bound, so classes made from data each
frame do not grow it without end. Past a bound, what has not been asked
for longest is let go: whatever a frame asks for again is kept as long
as it is less than half the bound, which is 16384 texts of each sort
and 1024 sets of classes. The same holds of the text and the whole
numbers an element or a span states its paint and its type by, each read
where it is written and kept under the name of its declaration, and of
the CSS text the box layout tries before it gives it to a box. What is
refused is not kept, and is refused again wherever it is written. A
stylesheet built anew each frame but equal to the last is not indexed again.
What a mounted element matched is kept with it too, while the stylesheets in
force, its kind, its classes and whether it holds a stylesheet are the same,
so stating it again looks nothing up however many sets of classes the tree
holds. An element where no stylesheet is in force is styled by its own
keywords alone. Selectors that name where an element stands among others are
not matched.

`variables` are CSS's custom properties: values an element or a rule names
for whatever is in it, taken by `sigil.elements.var(name, fallback)`
wherever a declaration takes a value, a part of a list or a value of a
dictionary:

```python
from sigil.elements import Tree, box, row, rule, text, var

tree = Tree(480, 180, variables=dict(accent="#61d9cc", gutter=12), stylesheet=[
    rule(".warm", variables=dict(accent="#efb87e")),       # what is in it takes the nearer one
    rule(".card", background="#203040", padding=(var("gutter"), 24), border=(1, "solid", var("accent"))),
])
tree.render(row(box(text("Signal", color=var("accent")), classes="card"),
                box(text("Noise", color=var("accent")), classes="card warm"), gap=var("gutter", 8)))
```

A variable is inherited, one stated nearer stands over the same name stated
further out, and the other names stay in force. Its value is read where it
is taken, so a length in ems is times the size of the type there, and may
take other variables; one that comes round to itself has no value. A name
with no value gives the fallback, and with no fallback the declaration is
as if it had been taken back, so a misspelt name says nothing of itself.
Paint, type and layout settings take one, those of a `starting_style` and
an `ending_style` too. One given to `text_decoration`, `text_emphasis` or
`white_space` holds all that the word states, `"underline wavy #ff0000 2px"`. One is not taken inside a `Shadow`, a `Stroke` or a
stop of a gradient, by a span, by the arguments that say how a text is
broken, by the shorthand `transition`, or within CSS text. A paint step
reads the ones in force as `placed.inherited["variables"]`. A variable
itself changes at once, whatever a `transition` names; a declaration that
takes one moves to its new value as to any other.

## Known limits

- An element that states nothing but children, a key and classes, and one that is a
  bare text, notes no line where it is a value, in a class or in what a signal
  holds: what is wrong with it is told by the line of the nearest element round it
  that states something, or by none. A test should assert that `Tree.render(box(
  Element(kind)))`, where the kind's `depends` raises, names the line. Until then
  the message names the element.
- `position="sticky"` is taken and holds nothing: the element stays where the flow puts it, and its insets are passed over, so
  `box(position="sticky", top=20, left=10)` stands at 0, 0 where `"relative"` has it 20 down and 10 across. It was meant to keep
  that far from the edges of what cuts it, as CSS has it, or to be refused, since nothing here scrolls. A test should assert the one or the
  other. Until then state `"relative"`, or move it by `translate_y`.
- A box that takes the width of the narrowest its words can be, `width="min-content"`, is as tall in a column as if they
  stood on one line, so what is under it stands over its words; in a row it is as tall as they are. It was meant to be that in both. A
  test should assert that `box(text("one two three"), width="min-content")` is as tall in a
  `column` as in a `row`. Until then state the width.
- What an element shows is held as it is given: a `sigil.elements.Span`
  whose `style` or `parts` a sketch writes to, and a list given as
  `content` to a kind of a sketch's own, change in the element that has
  them. A tree skips the element given again, and one made of the same
  edited list, while a fresh tree shows the change. A test should require
  that a span refuses to be written to, and that a list given as content
  and edited leaves what both trees show unchanged. Until then make
  another span, and give such a kind a new list or a tuple.
- An image or a kind of a sketch's own that keeps its content's shape, in a
  box sized to what it holds, is as large as the room round that box lets it
  be, and not as large as it wants: on a surface 200 wide,
  `tree.measure(image(dial))` of a graphics 40 by 20 is `(200, 100)`, and so
  is a `box(image(dial), position="absolute")`. The box takes the height the
  image has at the width it is stretched to, and then the width it has at
  that height. A box sized to its content was meant to be no larger than the
  content asks for. A test should assert that both are 40 by 20, and that in
  a box stated 120 wide the image is still 120 by 60. Until then state
  `align_items="flex-start"` on the box, or a size on the image.
- A rule whose selector names `text` is refused for `max_lines` and the other
  arguments of `text(...)`, though it may be a kind of the sketch's own that
  is called `text` and declares them, which a rule is meant to reach. A test
  should assert that `rule("text", max_lines=3)` is taken by such a kind and
  refused where it matches a text of `text(...)`. Until then give the kind
  another name, or name one of its classes in the selector.
