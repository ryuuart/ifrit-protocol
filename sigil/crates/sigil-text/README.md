# sigil-text

Fonts, and text set into lines of positioned glyphs.

Shaping, bidirectional reordering, font matching and line breaking are
Parley's. This crate is the adapter that makes text one more thing a
picture records, and that keeps what Parley found within an author's
reach: every glyph, the cluster and the word it belongs to, its outline,
and where each line may go. Beside the adapter the crate has a caller's own
rules for the ends of a line, a `Kinsoku`, and what it asks of Unicode
itself: where text standing in a column may break, what is one character
of it, and what a letter's capital is. The places a word may be hyphenated are the `hyphenation` crate's.

- **`Fonts`** is the fonts installed on this machine, searched when it
  is made, and those an author registers. `families` lists them and `has`
  asks about one. A style names a family, and a generic name such as `sans-serif` resolves the way the
  machine resolves it. A family name finds the same face in every process.
  On macOS, where the search lists font files in no settled order, a family
  whose files hold several faces of one width, style and weight is tried in
  this one: the file with the face called Regular, then one with a face
  called Italic, Bold or Bold Italic, then the rest by path, so
  `Hoefler Text` is its text face and not its ornaments.
- **`Fonts::register_file`** takes a font from a TrueType or OpenType file or
  a collection of them, and `Fonts::register` from the bytes of one, under the
  family it states or one its author gives, so a sketch that carries its face
  looks the same on any machine. It is found from then on as any other family
  is, before one of its name that the machine has. Fonts registered under one
  name are one family, told apart by the width, the style and the weight each
  states, and of two that state the same the later is used. The bytes and the
  name given identify a font, so registering it again changes nothing, and it
  stays for as long as the `Fonts` do. What cannot be read is a **`FontError`**
  that names the file, and so is a name given that is blank, and a font that is
  given none and states none.
- A **`Paragraph`** is the comparable description: text, a `Style`, and
  `Span`s that restyle byte ranges with a `Partial`. Feature and
  variation settings are read as CSS writes them, and
  `Partial::unread` names a list Parley cannot read whole, which would
  otherwise be set by only the settings before its first fault. A `Style`
  also says the `lang` its text is in, how strictly lines break
  (`line_break`), whether a face made for several sizes is set in the one
  for the text's (`font_optical_sizing`), how letters are kerned
  (`font_kerning`), which of its face's forms it is set in (`font_variant_caps`
  and the like), whether full-width marks that meet give up the blank
  between them (`text_spacing_trim`), and whether the edges of letters are
  smoothed (`font_smooth`): never smoothed, a pixel is a letter's or it is
  not, while decorations stay smooth.
- A **`Layout`** is the result: `Line`s with their baselines, and how far
  their faces reach above and below them; `Run`s the picture records as
  glyph runs; the `Decoration`s drawn under, over and through them; the
  `Annotation`s set small beside them; `glyphs()`,
  each glyph's position, advance, cluster and word; and `rooms()`, where along
  its line the room of each starts and ends, the spacing and what justifying
  adds after it included. A line's `left`
  and `width` are those of its letters, whichever way it reads: white space
  that hangs off its end is in neither.

`Layout::draw` records the whole layout into a picture under a transform:
the lines under and over the letters, then the letters, the lines through
them, and last what is set beside them.
`Layout::draw_in` records it in a paint of the caller's own, with the letters
filled or stroked.
Each run is in the colour its style gave it, and `Run::colored_by` says
which span stated that colour, or that the paragraph's own style did, so a
caller that paints the text in a paint of its own can leave what a span
coloured as it is. Runs coloured by different spans, or by a span and the
paragraph, are never set as one, whatever their colours, so
`Layout::with_span_colors` gives each span a colour of its own afterwards,
its decorations with it, without setting the text again.

## Shaping once

Setting text is shaping it, then breaking it into lines and reading
them. Shaping is kept: a `Fonts` holds the texts set most recently, so
setting the same text again, at another width, wrapped another way, in
another flow, with another alignment or indent, with other limits or
another ellipsis, shapes nothing. Breaking the lines and reading them is
done on every call to `Paragraph::layout` and `Paragraph::layout_in`.

A **`ShapedParagraph`** is a paragraph that is set at one width after
another. It holds its text shaped for as long as it lives, so only the
first setting asks the `Fonts` for it, and the lines last broken are read as
they are when the same ones are asked for next. `ShapedParagraph::measure`
breaks the lines and reads no glyph: it answers the width and the height
`ShapedParagraph::layout` would, or `None` for text whose size is only known
once it is set, such as justified text, text in columns, text cut short or
text with something set beside it.

- **What is kept** is the text shaped, and for text set with
  `Wrap::Balance` or `Wrap::Pretty` the measures of its pieces, which
  are taken with no alignment and no indent so they serve any.
- **What names it** is exactly what shaping reads: the text, the
  `Style`, the `Span`s, the characters kept from a line's edges, the table of
  the room between kinds of characters, the boxes
  in its lines, its rubies with what each annotation is set in, whether the
  writing mode is vertical, and which way the text reads. Two
  paragraphs equal in all of these, numbers by their bits, share what is
  kept; any other difference does not reach shaping. A text is found by
  a hash of them and then compared with them in full, so another
  text's shaping is never handed back.
- **When it goes.** A text somebody holds stays. Once nobody does it lies
  idle, and weighs its text's bytes and a fixed share besides; when a new
  text is shaped while the idle ones weigh more than a budget, those let go
  of longest ago go until the rest are within it. So however many texts are
  on a page, those it showed the moment before are found again when they
  return, and until something new is shaped what lies idle may weigh more
  than the budget. A text heavier than the whole budget is not kept once it
  is idle. A font installed after a `Fonts` was made is not seen by
  it. One that is registered lets every text go, any of which may name it, so
  a text that is held is shaped again when it is next set, and nothing kept is
  ever set in a face that changed. `Fonts::revision` is another number from
  then on, for whoever keeps a `Layout`.

Limits:

- Text that changes every frame is shaped every frame, and each version
  is kept until newer texts push it out.
- A changed colour is a changed style, and
  shapes again; a caller that changes only the colours spans state can
  recolour a layout with `Layout::with_span_colors` instead.
- Each text the ellipsis is tried with is a text of its own, shaped and
  kept as any other.
- Fonts installed on the machine while a collection is in use are not
  noticed by a text already kept: it keeps the faces it was shaped in.
- Two `Fonts` share nothing: a text set in each is shaped in each.
- Text wrapped with `Wrap::Balance` or `Wrap::Pretty` says it is as wide as
  the width it was set to, where a word in it is wider too, so a box made of
  its size is narrower than that word. It is meant to be as wide as its
  widest line then, as text wrapped with `Wrap::Wrap` is, and a test should
  hold a layout's width to no less than any of its lines'.

## Units

Every glyph carries the number of its **cluster** and of its **word**,
both counted from the start of the text in reading order, so an author
moves a word or a letter by asking for the glyphs that share a number.
The numbers come from the text and not from where glyphs landed: a word
keeps its number however the lines break and whichever way its script
reads. A word is a stretch of text with no white space in it, and white
space counts with the word before it. White space alone is one word.
`Layout::clusters()` and
`Layout::words()` are how many there are. They are numbered the first time
one is asked for, and a layout that is only painted never numbers them.

## Glyphs placed by the caller

A layout says where every glyph rests. `Layout::rest` gives that as a
**`Placed`**, a glyph and the transform that puts its origin on the
baseline somewhere, and `Layout::draw_placed` records any list of them,
each in its own paint when it names one. Moving letters is changing
those transforms and drawing again; the text is not set again. A `Placed` may
also be drawn elsewhere on the axes of a variable face, by its `variations`,
so that a weight or a grade runs through a line letter by letter. That is ink
alone: no advance follows it, so an axis that widens a letter widens it in the
room it had, and `Layout::glyph_outline` is told the same settings to answer the
outline of the letter so drawn.

`Layout::along` is the placement that runs the layout's lines along a
curve: the first baseline on the curve itself, later lines beside it,
each glyph turned to the curve where its middle lies. An **`Along`** says
how, in the words of SVG's text on a path: where along the curve the text
stands and which part of it stands there (`TextAnchor`), the `Side` of the
curve, how far off it the baseline is, the length each line is brought to
and whether its gaps or its letters give way (`LengthAdjust`), and whether
the glyphs turn with the curve and by what angle besides. The start is that
of the letters, however the layout has its lines aligned or indented. The
curve is the first subpath of the path. A closed one is gone round again by
text longer than it, where SVG stops after one round. The lines are those of
text set across: a column runs down the page and not along a curve, and
`sigil.text` refuses one.

## Text raised and sunk

`Partial::vertical_align` stands a span above or below the text it is in, by
the names of the CSS property: `Sub` and `Super`, a fifth of the size of the
text round it down and a third of it up, `Raised` by a length, and `Percentage`
of the height of the span's own line. The size of its letters is the span's to
state besides. A span within a raised one is raised from there, and so is a box
in one. A line opens for what is raised out of it. The other names place a span
by the face or by the line, and take the place of what raises the text round
it. It is a span's own to say, so a `Style` has none.

A line that a raised span asks for under, over or through its text is raised
with it, and one that the text round it asked for runs on where it was.

In a column up is to the right. Where characters stand in the middle of the
column, what is raised is moved off that middle, and the column opens on both
sides alike for it.

`font_variant_position` sets text in the forms its face has for an index or an
exponent, which are drawn in their place and size and are not raised besides.

## Lines under, over and through a text

A `Style` or a span asks for lines with `text_decoration_line`, any of
`underline`, `overline` and `line_through` together, and
`Layout::decorations` holds what comes of it: one **`Decoration`** for each
unbroken stretch of a line it is asked for over, with the `rect` it runs over
from end to end and the `bars` of it that are painted. They are worked out
once the letters are where they stay, so a style that asks for one, or no
longer does, shapes nothing again. The lines under and over the letters are
painted before them and those through them after. The names here are those of
the CSS properties.

A line belongs to what asked for it. Its height, its thickness and its colour
are those of the paragraph's own style, or of the text the span is in with what
the span itself states, so it runs level and in one colour under a larger word,
a coloured one, or a character from another face. A span that asks for a line
within a text that has one gets another in its own size, drawn over the first,
and none more where the two would be the same line. A span takes off no line of
the text it is in: one that asks for none has the line run on through it.

The height and the thickness are what the face that draws the space there says;
a face that gives a line no thickness has it an eighteenth of the size thick,
that far under the baseline or half the ascent over it. A line over a text
stands on the ascent of that face. What an author states instead:

- **`text_decoration_thickness`**, a length or a percentage of the size. A line
  under or over the letters grows away from them, and one through them to both
  sides. One of no thickness is not drawn.
- **`text_underline_offset`**, a length or a percentage of the size, from the
  baseline to the top of an underline.
- **`text_underline_position`**, `under` the descent of the face, from where an
  offset then counts, and the `side` of a column.
- **`text_decoration_style`**: `Double` is two bars half as far apart as they
  are thick, and never less than one unit; `Dotted` is round dots, one of their
  own widths apart; `Dashed` starts and ends in a dash; `Wavy` is a wave that
  goes on where it was after a letter breaks it.
- **`text_decoration_color`**, which neither a paint given to the text nor
  `Layout::with_span_colors` takes the place of, but a paint that goes over the
  spans, as that of a shadow does.
- **`text_decoration_skip_ink`**: see below.

The words CSS writes for these, and for the forms and the case below, are read
from its text by a `parse` of the type that holds them, which is `None` for what
is no value of the property, a thickness below zero among it. `LineHeight`,
`TabSize` and `VerticalAlign` have one too, in which a number with nothing after it
is a multiple of the size, so many spaces, and a length.

As CSS has it, the colour, the style and the thickness are of the lines the
same style or span asks for, and are not taken from the text a span is in. The
offset, the position and what is skipped are.

A stretch ends where the text is no longer what asked, at a box in the line,
and at the last letter of the line: white space at either end of a line has no
line under it, and that within it has. Letters the face draws as one, as `ffi` may
be, have each an equal share of the glyph where a span ends between them. A line under or over the text is broken
round the ink of the letters that reach into it, with as much room left as the
line is thick. Characters that stand upright in a column, such as Han
characters and kana, do not break one wherever they stand, but with
`TextDecorationSkipInk::All`, and with `None` nothing does. Nothing breaks a
line through.

Down a column a line is by the square of the type that asked for it, centred
in the column, and not by a baseline: an underline runs along the outside of
the square, at its right where the text's `lang` is Japanese or Korean and at
its left for Chinese and every other, unless a `side` is named, a line over the
text along the other side, and a line through it down the middle. Text that
lies on its side from end to end (`TextOrientation::Sideways`) has them where a
line across does, turned with it, or past what its face reaches where a side is
named.

`Partial::background` is a colour behind the words of a span, as CSS paints an
inline box, and is held among the decorations as `DecorationLine::Background`:
one for each stretch of a line the span is on, from the ascent to the descent
of the face its style asks for in its size, raised where the span is. That of an
initial is its box, from the top of its capitals to its baseline or its square,
as in CSS, and is behind no line under it. It ends as a line under the
text does, but for running on behind a box in the line and under a
no-break space, so that such a space at either end widens it. The span of an outer background
is before one within it. `Layout::draw` paints them beneath all the rest, and
`Layout::draw_in` leaves them to `Layout::draw_backgrounds`, because a text that
is painted in several passes, or casts a shadow, lies on one ground.

## Ruby

`Paragraph::ruby` sets short texts small beside parts of the text, as HTML's
`ruby` and `rt` do: how a word is read, or what it means. Each **`Ruby`** is
one pair, the bytes of its base and the text of its annotation, which is no
part of the paragraph's own. A word whose characters are each read is as many
pairs side by side, and one read as a whole is one pair over all of it. Two
pairs over the same bytes are two annotations of one base, and one may hold
others within it. A ruby whose base is empty, starts or ends inside a character
or holds a line break or an initial letter is not set, and all but the first are
reported once.

An annotation is in the style of its base at half the size, with what the
`Ruby`'s own `Partial` states laid over that, so its `size` there is in the
text's units and its colour, its face and its spacing may be its own. It takes no
line under, over or through it from its base, and is one line whatever its
text holds. The rest is said by three properties of a `Style`, a span or a
`Ruby`, named as those of CSS are:

- **`ruby_position`** is the side it is on: `Over` the base, or at the right of
  a column, `Under` it, or at the left of a column, or by turns
  (`Alternate`), so that a second annotation of one base is under it. Of two on one side
  the one over more stands past the other.
- **`ruby_align`** is how the narrower of the two stands in the room of the
  wider. Room opens between two characters where a justified line has it open,
  which is beside those Chinese and Japanese are written in and after a space:
  `SpaceAround` leaves as much at the two ends together as in each gap, and at
  neither end more than the size of its type; `SpaceBetween` leaves none at the ends; `Start` and
  `Center` open no gap, and what has none to open, as a word in Latin letters,
  is centred.
- **`ruby_overhang`** is whether an annotation wider than its base stands over
  what is beside the base, as far as the base stands clear of the annotation's
  ends and no farther than half the size of its type. With `Auto` it does over
  kana, the marks of Chinese and Japanese, and white space, and not over Han
  characters or letters, which it would seem to be read as; browsers do not
  agree on this. `Spaces` is over white space alone and `None` over nothing. It
  never stands over another base, a box, or past an end of its line.

No line breaks within a base, and one may break before it and after it where
it might between the same characters without the ruby. The ellipsis takes a base
whole. A base longer than its line stands past the end.

An annotation stands on the square of the type of its base, as tall as the
size of that, or of what reaches farthest in the base where some of it is raised,
sunk or larger or is a box, and is as tall as its own size, or in the middle of its own
`line_height` where its `Partial` states one. The height of a line does not change for it while the line is
as tall as the text and all that is beside it, even where the annotation then
reaches out of the box of the line, since the lines beside keep the same room.
A line that is lower is opened, on the side that is short, by what it lacks,
and no other line is, the first of a text as any other. In a flow the
room is asked for with the line, so an annotation stands clear of what a flow
cuts out.

`Layout::annotations` holds what comes of it, an **`Annotation`** for each base
that is set, with its line, the bytes of the base, its glyph runs and the room it takes.
They are drawn with the layout and are in `Layout::outline`, each by itself in
`Annotation::outline`, but are not among its `runs` nor its `glyphs()`. One takes the colour the base's span states, and is
painted with it, unless it states a colour itself.

## Emphasis marks

Text is stressed in Chinese and Japanese by a small mark beside each
character. A `Style` or a span asks for them, by the names of the CSS
properties:

- **`text_emphasis_style`** is the mark: `Mark` for one of those CSS names (a dot, a
  circle, a double circle, a triangle, a sesame), filled or `open`, or `Text` for the
  first character of an author's own. One with no mark stated is a circle
  beside a line across and a sesame beside a column.
- **`text_emphasis_color`** is a colour of their own, which nothing the text is
  painted or recoloured in takes the place of. With none they are in the text's.
- **`text_emphasis_position`** is `under` a line across instead of over it, and at
  the `left` of a column instead of at its right.

`TextEmphasisStyle::parse` and `TextEmphasisPosition::parse` read them as CSS
writes them.

A mark is set in half the size of the text, in its face or whichever has the
mark, and stands on the square of its type, with its middle at the middle of the character:
that of the letter as the face has it, whatever spacing comes after. White space,
punctuation and controls have none, but the marks that are read as words do,
such as `&`, `%`, `#` and `@`. Several letters a face draws as one have a mark
each, a letter with its accents has one, and so has what is set across a column
in the room of one character. Marks beside a column stand upright, also those of
letters that lie on their side. A character with a ruby on the same side has
none, where browsers set one past the other.

Marks open a line that is too low for them as a ruby does. They shape nothing
of the text again, and are in `Layout::annotations`, one `Annotation` for each
stretch of a line that is in one style, whose runs say of each mark the byte of its
character.

## What a family has no face or no character for

A style's `font_style` is `Italic`, or `Oblique` by as many degrees as it says,
to the left below nought. A face with an axis for its slant leans as far as it
is asked to, up to where the axis ends, and a family with a face that is what is
asked for is set in that. A family with none is set in its upright face slanted,
the top of every letter that many degrees to the right of its foot, and fourteen
of them for an italic. As in CSS, an italic face is not one for an `Oblique`,
which slants the upright one, unless nothing is to be made up. A character that
stands upright in a column is slanted about its own middle, so it stays in the
middle of the column. A weight more than two hundred above that of the
family's nearest face, in a family with no axis for weight, is that face
emboldened: every letter is filled past its outline on each side, so that its
stems are thicker by a twenty-fourth of the size in type of nine units or
less, by a thirty-second in type of thirty-six or more, and by a share
between the two in type between. The letters advance as they did, so bold
text so made breaks where the regular does. `Layout::outline` gives the
letters as they are drawn, slanted and emboldened. `font_synthesis` has
neither made up, or one of the two: a letter is then the nearest face's own,
which for an `Oblique` is the italic of a family that has one.

A character that the named families lack is drawn in the family the machine
falls back to for its script, and on macOS, where that one lacks it too, in the
one the machine draws that very character in, as it does a heart or a check
mark. The letters beside it stay in the family that is named.

An emoji presentation selector (U+FE0F) after a character asks for the emoji: a
named family draws it only if it has the character in colour or says that it
has the emoji, and otherwise the machine's emoji family does. With U+FE0E,
which asks for text, a family that has the character only in colour is passed
over while another has it plain. With neither, the first family named that has
the character draws it, as in browsers, also a character that is an emoji by
default. A digit, `#` or `*` with U+FE0F and no keycap is text. A style's
`font_variant_emoji` says the same of every such character that has no selector:
`Text`, `Emoji`, or with `Unicode` what each is by default. An emoji written with
several characters, as a flag or a family is, stays as it is.

## The letters a text is set in

A style's `text_transform` has the text set in other letters than it is
written in, by the names of the CSS property: `TextCase::Uppercase`,
`Lowercase` or `Capitalize`, which is the first letter of each word alone and
leaves the rest as written, and beside it `full_width`, which sets every
character that has a form as wide as a Han character in it, a space too, and
`full_size_kana`, which sets a small kana as the whole one. The rules are those
of the text's `lang`: a Turkish `i` keeps its dot as a capital, a Greek capital
loses its accent, a Dutch `ij` is one letter, and a sigma at the end of a word
is the one for there. A word is one of Unicode's, parted besides at a full stop
and a colon, as in browsers.

The text stays as its author wrote it. A span is over the bytes it was given,
a word is transformed as one wherever a span within it ends, and what a layout
says is said of the text as written: where `ß` is set as `SS` both glyphs are of
its one byte and of one cluster. They are two letters to be set, as in browsers,
so spacing goes after each and a line justified between its letters opens between
them. A line may end between them too where one may end between any two letters,
and `Line::text` of either line then holds the one byte. White space collapses
before it, and an ellipsis is set as it is given.

## The forms a face has

Four fields of a style name forms a face has besides its plain ones, by the
CSS properties they are called after, and each value sets the features its
documentation names. `font_variant_caps` is small capitals and their like;
`font_variant_numeric` which figures are set, how wide, and what becomes of a
fraction; `font_variant_ligatures` which letters are joined, where what is left
`None` is as the face has it; `font_variant_east_asian` which form of a Han
character is set and how wide. A field a span states is stated whole, as the
CSS property is. A face without a feature is set as it is, and `features`, which
an author writes tag by tag, is heeded over all of them and over
`font_kerning`. Letters given `letter_spacing` lose their common ligatures
unless `common` is `Some(true)`.

A family with no condensed face is narrowed by `horizontal_scale`, a ratio of
the width its letters have: each is drawn and advances by it, and lines are
broken by what that comes to. No CSS property says it. Letter and word spacing
stay as wide as they are stated, no height changes, and a character that stands
in a column is narrowed across it and advances as far down as it did. Where a
family has condensed faces or an axis for its width, `stretch` finds one that
was drawn for it.

`Kerning::Normal` has characters that stand in a column kerned as well, by the
face's own table for a column, which `Auto` leaves out.

## Outlines

`Layout::glyph_outline` is one glyph as a path about its own origin, and
`Layout::outline` every glyph as one path in the layout's coordinates,
read from the face at the size and variation the run was shaped at. A
path is what a stroke draws on little by little, what a clip cuts by,
and what other text flows round.

## Flows

A line is not always the full width of a rectangle. A **`Flow`** is
asked, one band at a time going down, which stretches of that band are
open, and `Paragraph::layout_in` puts a line in each stretch, aligned
within it.

- **`Block`** is a column, endless or of a height.
- **`Exclusions`** is a column with shapes cut out of it. A shape is any
  path, filled by the non-zero rule, so a hole in it stays open to text;
  a margin stands text off by that distance in every direction.
- **`Frames`** is several such columns the text fills one after
  another: `Frames::columns` side by side, or one below another for a text whose
  lines run down the page, or `Frames::push` anywhere on
  the page. Text that reaches the foot of one goes on at the head of the
  next, and the layout's lines are where the page has them. A shape cut
  out of frames is given in the page's coordinates.
- A flow of a caller's own implements the one question, `Flow::band`.

The depth a band is asked for at is how far down the text has come. The
same depth is asked for again where the band is to be of another height, and
otherwise it only grows. A flow whose bands stand elsewhere on the page, as the
second of two columns does, also answers `Flow::page_top`: where the band
it was last asked for stands.

Text in columns is set into a flow too. A flow speaks of the lines of a text:
along them, and from one to the next. A band of one that holds columns is therefore
a strip of the page from its head to its foot, and its stretches are the head above
a shape and the foot below it. `Exclusions::on_page` makes a part of the page of a
width and a height for a `WritingMode`, which a column fills from the right or from
the left, and a shape cut out of it, or out of `Frames` made of such parts, is where
the page has it. `Exclusions::endless` is columns of a length and as many as there
are, whose shapes are written from the edge the first stands at. Columns that stack from the right start at `Flow::height`, how far
the flow goes, from its left; those of a flow that says no height start as far from
there as they come to reach.

A word wider than a stretch waits for a wider one. Text the flow has no
room for is left unset, and `Layout::overflow` is the byte it starts at.

## A baseline grid

`Paragraph::line_height_step` is the step of a grid every line keeps to, by the
name of the CSS `line-height-step` property: a line is as high as the fewest
whole steps that hold it and what stands beside it, what it is short of them half
over it and half under. Text of fifteen in lines of eighteen has its baselines
twenty-one apart on a grid of twenty-one, a line with a larger word on it takes
two steps, and the lines after that are on the grid again. It is so in a flow,
which is asked for bands of whole steps, and across a column. What `line_margin`
and `paragraph_spacing` keep is besides, so they keep to the grid only where they
are whole steps themselves.

## Hyphenation

A soft hyphen (U+00AD, `SOFT_HYPHEN`) in the text is a place a word may
break. Where the word stays whole it shows nothing. Where a line ends at
one, Parley ends the line in a hyphen: the soft hyphen's glyph becomes the
face's U+2010, else its U+002D, shaped with the letter before it, in the
soft hyphen's own paint. Parley counts the hyphen in the line's width
when it asks whether the line fits, so a word breaks one place sooner
when its hyphen would not fit, and alignment and justification take it
as part of the line. The hyphen is a glyph of the layout like any other,
in the cluster of the soft hyphen it stands for, and in the same run as
the letters before it unless their style or face differs. Where the face
the soft hyphen fell to has neither, the line ends in the hyphen of whichever
face the fonts fall back to, shaped here and counted the same way.

The hyphen is at the end the paragraph reads to, where one typed after the
word would be: in a paragraph that reads from the right it is at a line's
left end, also after a Latin word. In a column it lies on its side, as
Unicode has a hyphen do beside letters that lie and characters that stand,
and under `TextOrientation::Upright` it stands in the room of a character.

`hyphenate_character` is what the line ends in instead, by the name of the CSS
property: `HyphenateCharacter::Text` of any text, which has no letter spacing of
its own, and which shows nothing where it is empty, so that only the letters must
fit.

`hyphenate_limit_chars` is how many characters a word must have for a line to
break it, and how many of them must be before the hyphen and after it, by the
name of the CSS property. `None` for any of the three, which is CSS's `auto`,
limits nothing. It holds for every soft hyphen of the text, whoever put it there;
a browser breaks a word its author hyphenated whatever its limits are.

`Paragraph::hyphenate_limit_lines` is the most lines one after another that end
where a word breaks, and `Paragraph::hyphenate_limit_zone` how much of a line may
be left empty rather than break a word to fill it, a length or a percentage of the
line, again by the names in CSS. A line that may not end where a word breaks ends
before that word, however the breaks are chosen and in a flow as well.
`HyphenateLimitZone::parse` reads the zone as CSS writes it. A word that
is all there is on its line breaks still, for no line would hold it.

`hyphenate(text, language)` returns the text with a soft hyphen at every
place the language's rules let a word break. The language is a tag such
as `en-us`, `en-gb`, `de-1996` or `fr`; the rules for each ship inside
the crate. A word that already holds a soft hyphen is left as its author
broke it. The soft hyphens are characters of the text that is returned,
so a span's range is written against that text.

## Wrapping

`Paragraph::wrap` chooses how the breaks of text set to a `width` are
found, by the names of the CSS `text-wrap` property. `Wrap::Wrap` is
Parley's own: each line takes all that fits. The other two measure every
piece of text between two places a line may break and choose over each
paragraph whole. `Wrap::Balance` keeps the number of lines `Wrap::Wrap`
makes and narrows them to the narrowest width that still sets that many,
so a heading's lines come out near one length. `Wrap::Pretty` takes the
breaks whose lines, the last left out, leave the least room unfilled,
counting that room squared; a word broken at a line's end costs as much
as a line left an em short, and a word alone on the last line as much as
a line left empty. Both measure each piece as it is between two others on a
line and as it is at an edge of one, where a face that kerns leaves it what
the letter over the edge had taken, and where a word broken at a soft hyphen
has the hyphen; and both hand the lines they chose to Parley to make, so
alignment and justification are still Parley's.

Where a line may break at all is a style's to say, or a span's, by the names
of the CSS properties:

- **`word_break`**: `BreakAll` lets a line break between any two letters, and
  `KeepAll` within no word, of Han characters, kana and Hangul as well.
- **`overflow_wrap`**: a word that no line has room for stands past the edge,
  and with `BreakWord` or `Anywhere` is broken, on a line of its own first and
  where that is full, or before that at a soft hyphen or a space with no width.
  Each other part of it but the last fills its line, under every
  way of wrapping. The two differ in how narrow the text can be made: only with
  `Anywhere` is that the width of a character.
- **`text_wrap_mode`**: with `Nowrap` a line breaks only where the text says.

- **`white_space_collapse`**: what becomes of the white space, below.

`ShapedParagraph::least_size` is the size of a paragraph made as narrow as it
goes, which is as wide as the widest part of it that is not broken within.

## White space

A text is a string of its author's, so its spaces and its tabs are set and its
breaks end paragraphs. That is `WhiteSpaceCollapse::Preserve`, the default here
where the initial value in CSS is `collapse`. Under `Collapse` any run of white
space is one space, and a break of the source is part of it, for text that is
written over several lines in a source file; under `PreserveBreaks` the breaks
are kept and end paragraphs. White space that collapses leaves nothing at the
start or the end of a line. A break of the source between two characters of
Chinese or Japanese is no space at all, and nor is one beside a zero-width space.
A box counts as a letter does. The space that stays is of the style and of the
byte its run starts at, and everything a layout says is of the text as it was
written, white space that is left out being of the line before it.

White space that is kept hangs past the end of a line that breaks at it, and
past that of a paragraph's last where there is no room for it. None hangs with
`WhiteSpaceCollapse::BreakSpaces`, which has every space take its room and lets
a line break after each, nor where the lines do not wrap.

A tab that is kept takes its line on to the next of a row of stops, as far apart
as `tab_size` says, a number of spaces or a length, and eight spaces unless it
is stated. The stops are counted from the edge the line starts at, its indent
and an initial letter it stands beside being before them, and one nearer than half a space is passed over. What fits
on a line is counted with its tabs, so text with one in it is set and measured
as text kerned by its outlines is. A line that is centred or stands at the end
goes to its place with its tabs in it. A tab is blank whatever its face has for
it: where the face has no glyph for one it is drawn with that of its space.

`Paragraph::tab_stops` are places of the author's own, for which CSS has no
word: each a `TabStop` with its `position` from that same edge. A tab goes on to
the first the text has not come to, in the order of their places, and past the
last of them by `tab_size` again. `align` says what of the text after the tab,
up to the next tab or the end of the line, stands at the stop: its start with
`TabAlign::Left`, its end with `Right`, its middle with `Center`, and with
`Decimal('.')` the first full stop in it, or whichever character marks the
decimals, or its end where it has none. `TabAlign::parse` reads one from its
name, `left` or `decimal ,`. Text with no room before its stop starts
where its tab does. In text that reads from the right the stops are from the
right edge and `Left` and `Right` change places; in a column they are from its
head, and `Left` is upward.

The `leader` of a stop, a full stop for a table of contents, is set over and
over in the gap the tab leaves, in the style the tab is in. Its copies are
counted from the stop and are whole, so those of one line stand under those of
another whatever is before them. They are glyphs of the tab, by its byte, and one
cluster with it. A tab that nothing follows on its line goes to no stop and has
no leader where white space may hang, so a rule to write on, which is such a tab,
needs lines that do not wrap or `BreakSpaces`. A justified line of a text with stops of
its own opens past the last of its tabs alone, so what stands at one stays there.

The values of the CSS `white-space` property are each a pair of this and
`text_wrap_mode`: `normal` is `Collapse` and `Wrap`, `nowrap` is `Collapse` and
`Nowrap`, `pre` is `Preserve` and `Nowrap`, `pre-wrap` is `Preserve` and `Wrap`,
`pre-line` is `PreserveBreaks` and `Wrap`, and `break-spaces` is `BreakSpaces`
and `Wrap`.

## Indents and limits

A line break in the text ends a paragraph. `Paragraph::text_indent` starts the
first line of the text in from the edge by its `length`, as the CSS property
does. With `each_line` the first line of every paragraph takes it, and with
`hanging` every line takes it but those that would. `last_line_indent` starts
the last line of every paragraph in besides, for which CSS has no word.
`TextIndent::parse` reads one as CSS writes it, `24px hanging each-line`. An
indent is room the line does not have, under every way of wrapping and in a
flow, so a line that has no room for the last one's is not the last.
`Paragraph::paragraph_spacing` is the room left between one
paragraph and the next, besides what their lines take.

`Paragraph::max_lines` is the most lines that are set. Lines past it are
left out of the layout, whose height is that of the lines that remain,
and `Layout::overflow` is the byte the unset text starts at, as it is
when a flow runs out of room.

`Paragraph::ellipsis` is what stands at the end of the text that is set
when not all of it is, for either reason, and where its last line stands past the
edge for want of a place to break, as a label of one line under `Nowrap` does.
The end of the text gives way a
character at a time, a letter with its marks, a flag or a family of emoji
going whole, and white space before the cut with it, until the ellipsis fits
after what is left and every line stands within the width;
the ellipsis is set as the text it follows is. Text allowed no lines
sets no ellipsis either. Its glyphs report the byte the text was cut at, which is also
what `overflow` holds, so every position in the layout is a position in
the text the caller gave.

`Paragraph::line_margin` is room kept clear before every line and after
every line that another follows, for what an author sets there. It is no
part of a line's box, and is besides what a line is opened by for a ruby or for marks.

## Initial letters

`Partial::initial_letter` makes the span that states it an initial, where the
span starts the text or a paragraph of it: a letter, or a letter with the quote
before it, set several lines tall with the lines beside it made shorter. Its
`InitialLetter` says the `size` in lines and the `sink`, the line it stands on:
`InitialLetterSink::Drop` as many lines down as it is tall, `Raise` the first,
and `Lines(2)` the second. `InitialLetter::parse` reads what CSS writes, such as
`3`, `3 2` or `3 raise`, and `normal`, which is none at all, is `None`. As in
CSS it is a span's own and not handed down. One that starts no paragraph, that
holds a box or is less than a line tall is set as the text round it, which is
reported once.

An initial is from the top of the capitals of one line to the baseline of
another, so one three lines tall is two lines and a capital, by the
`line_height` of the text and what `line_margin` keeps between its lines. The
size of its type comes from that and from its own face, and any `size` its span
states is not read. All else its spans state is: its family, its weight, its
colour. A Han character or a kana goes by its square and not by capitals, which
CSS has `initial-letter-align` say and is told here by the character. The room
after an initial is its face's, and its span's `letter_spacing` adds to it.

The lines beside it start where its room ends, however they are broken, and
those below it at the edge. Where its paragraph ends before that the next one goes
on beside it, unless it has an initial of its own, which stands below the foot of
the first; and a text that ends there is as tall as the initial. One that is
raised over the first line has that line lower by as much. In a flow it stands clear
of what the flow cuts out over all its depth, moved in or down together with the
first line, and a stretch on the other side of a shape is as long as it was. Where a
frame has no room left for all of it, it starts the next, and stands out of the foot
only of one that is too short for it from its head. In a column it hangs from the head and
sinks across the columns, an upright character in the middle of those it is
beside, and a letter that lies on its side with its capitals there. It is on the
side the text reads from, past the indent, which the lines under the first have
none of.

`initial_letter_wrap`, which is handed down, says whether those lines go by the
shape of the letter: `InitialLetterWrap::First` has the first line start as far
off the ink that is as high as its own letters as the room after the initial is,
as is wanted of an A, and `All` each of them.

An initial is taken out of the text before its lines are broken and put back when
they are where they stay, so what a layout says of bytes, clusters and words is
of all of the text. Its glyphs are of the first line beside it, whose `left` and
`width` are of the rest of that line. The lines the text has under it and over it
the initial has by its own baseline.

## Which way a text reads

`Paragraph::direction` is `Direction::Ltr` or `Direction::Rtl`, and where it is
`None`, the default here, the text reads as the first letter of it that has a
direction does, as text on the web does under `unicode-bidi: plaintext`. On the
web `ltr` is the initial value. It says at which side of the text the marks that
have no direction stand, and which edge the lines start at: `Align::Start`, an
indent, the stops of a tab, a hyphen and what hangs past an edge all go by it.
Within a line each script reads its own way whatever it is. A column that reads
from the right starts at its foot.

## Alignment and the height of a line

`Paragraph::align` sets the lines, and `text_align_last` the last of every
paragraph, which in justified text stands at the start unless it is stated.
A justified line opens between its words, which is Parley's. In text that
holds characters Chinese and Japanese are written in, which have no spaces
between words, it opens there and on either side of each such character
alike, which is done here once the lines are broken: a Latin word among them
keeps its letters together. `TextJustify::InterWord` opens between words and
nowhere else, `TextJustify::InterCharacter` between one cluster or box and
the next, and `TextJustify::None` opens none. Nothing opens between two
characters of a script whose letters join, such as Arabic, so a line that is
one word of it stays as wide as it is. A mark stays with its letter, and a
line read from the right reaches both edges as one read from the left does. A line's `width` takes in what justifying it
opened.

`Paragraph::justification_limits` has a justified line spend its room as a
typesetter does, within `JustificationLimits`: on its spaces first, each from
`word_spacing.0` of its width to `word_spacing.1`, then between its letters, from
`letter_spacing.0` of the size of the type to `letter_spacing.1`, and then on the
width of its letters, from `horizontal_scale.0` of it to `horizontal_scale.1`.
CSS has no words for these, and `JustificationLimits::checked` says what is wrong
with limits no line can keep. No letter spacing is put beside a space, whose limit
is therefore the most there is between two words, nor in a script whose letters
join. A line may then be too long as well as too short, so one takes the word that
all but fits where that leaves it nearer its own width than going without, and
`Wrap::Pretty` counts what a line is over as it does what it is short.

What of the room none of the three may take goes where `text_justify` says, so the
line reaches both edges though its spaces are wider than the limit. A line that has
no such place, as one of a single word has none between its words, keeps the
width it has, its letters as they were. Text with no limits is opened where
`text_justify` says alone and is never drawn together.

A style's `letter_spacing` is put after every letter, the last of a line
too, and is part of the line's width, as in browsers: spaced letters set in
the middle stand to the left of it by half of one spacing, and set at the
end stop one spacing short of it.

A `LineHeight` is a multiple of the size, a length or `Normal`, what the
face asks for. What it leaves over the letters is half above them and half
below.

`Paragraph::text_box_trim` cuts back the room over the first line, under the
last or both, to what `TextBoxEdge` names: the top the face gives its
letters, its capitals or its `x`, and the bottom it gives them or the
baseline. How tall the capitals and the `x` are is read from the outline of
one where the face does not say. The names are those of the CSS properties
of the same names. Text set into a flow stands where the flow opens, and is
not trimmed.

## The edges of a line

`Paragraph::kinsoku` holds characters no line may start with and characters
none may end with, besides those the rules of line breaking keep: each takes
the one beside it along to its line. `Paragraph::hanging_punctuation` stands
marks past the edges of the lines, so that the letters are what line up: a
bracket or quote that opens the first line, one that closes the last, and a
stop or comma at the end of any, where it has no room or always. The names
are those of the CSS `hanging-punctuation` property. In a flow they stand past
the edges of each stretch, and count in no width the layout says it has. Text
with no width to be set to has no edge for them to hang past.

`Paragraph::hanging_marks` is a table of an author's own: for each mark in a
`HangingMarks`, the share of its width that stands before any line it starts and
the share that stands after any it ends, so half of a hyphen or a little of a
quote is past an edge that then looks straight. A share below nothing stands a
letter in from the edge. A line that breaks a word ends in a `-` to the table,
whatever is drawn there, and a mark `hanging_punctuation` hangs whole does not
hang by its share too. CSS has no word for it.

## Room between characters

`Kerning::Optical` measures instead of asking the face's table: each pair of
letters in a word is brought to the narrowest distance that two of the
face's own `n` leave between them, read from their outlines at the same
heights. The room is given once the text is shaped and its lines are broken,
so letters that join or take a form from what stands beside them still do, and
a pair that a line breaks between is given none. What fits on a line is
counted with it.

`text_spacing_trim` says where a full-width bracket or stop gives up the blank
half of its width, by the face's own feature for it, as the CSS property of that
name has it. A `SpacingTrim` says it of each place such a mark may stand in, and
`SpacingTrim::parse` reads it as CSS writes it.

- **Where two meet** on a line (`adjacent`), one of them gives its half up. Two
  that a line's end parts do not meet.
- **At the start of a line** (`start`), an opening one does on every line, on none,
  or on every one but the first of a paragraph.
- **At the end of a line** (`end`), a closing one does on every line, on none, or
  where the line has no room for it whole, before the line would break sooner. One
  that hangs past the edge has all the room there is.
- **`everywhere`**, all of them do wherever they stand, a dot in the middle of its
  width too.

`SpacingTrim::NORMAL`, the default, is CSS's `normal`: where two meet, and at the
end of a line for want of room. `SPACE_ALL` leaves every mark a whole character
wide, `TRIM_BOTH` trims where two meet and at both edges, and `TRIM_ALL` is
everywhere. Which marks are at an edge is known once the breaks are, so they are
given and lose their halves then, and what fits is counted with it.

A Han character or a kana that stands beside a letter or a digit, with no space
or mark between them, is given an eighth of its own width there, as Chinese and
Japanese are set. `text_autospace` says beside which of the two, by the names of
the CSS property, and `text_autospace_size` how much, as a ratio of the width of
a Han character. `TextAutospace::NORMAL`, beside both, is the initial value in
CSS and the default here; Chrome starts with none. What is between two
characters is as the text that holds both says, so a span that ends there has no
say. It is given to the two that stand side by side once the line is in its
order, after Hebrew has been turned round, and a line that ends between them has
none. A letter as wide as a Han character, a Korean one, and one that stands
upright in a column or is set across it are set as Han characters are, and have
none beside them.

`Paragraph::mojikumi` is a house's own table of such room, which CSS has no words
for: a `Mojikumi` of pairs, the `CharacterClass` of a character and that of the one
right after it, with the room between them as a ratio of the size of the first,
less than zero to bring them together. A class is the Han characters and kana, the
letters, the digits, the full-width marks by the half their ink stands on, `Opening`,
`Closing` and `Middle`, or the characters of a text, so the brackets of a house are
one it lists. `CharacterClass::parse` reads one from the word for it, and is `None`
for a word that is none of them and not the characters it is spelt with. What the table says of a pair is said in place of `text_autospace`, zero
among it, and a pair it does not say anything of is as it is without one. It says
nothing of the edges of a line. A bracket or stop loses its blank half by
`text_spacing_trim` besides, which a table that is to have the whole say goes with
as `SpacingTrim::SPACE_ALL`.

## Boxes in a line

`Paragraph::inline_boxes` keeps room in the lines for what an author draws,
an `InlineBox` for each `OBJECT` (U+FFFC) of the text in order. A line may
break on either side of one, as CSS has it of a box in a line, also before a
closing mark or a stop that would keep to a letter, and beside a no-break
space. Only a character that holds what is on both sides of it together keeps
one: a word joiner (U+2060), a joiner (U+200D), a narrow no-break space
(U+202F), a no-break hyphen (U+2011) and their like. A box's `VerticalAlign`,
by the names of the CSS `vertical-align` property, says where against the line
it stands. A `Layout` answers where each came to. A tall one opens the line it
is in and no other.

## Vertical text

`Paragraph::writing_mode` is `WritingMode::HorizontalTb`, or
`VerticalRl` for columns that read downward and stack from the right, as
Chinese and Japanese are set, or `VerticalLr` for columns that stack
from the left. The names are those of the CSS `writing-mode` property.

Parley sets lines along one axis, so a vertical layout is such a layout
stood on end: `width` is how long a column may be, every line becomes a
column, and wrapping, hyphens, indents, limits and the ellipsis are what
they are across. Each glyph then either stands upright in its column or
is turned a quarter with its line and lies on its side on the line's
baseline. Which it does is Unicode's vertical orientation for its
character, unless a style says otherwise: `TextOrientation::Upright` stands
every character up and `Sideways` lays every one on its side, and
`TextCombineUpright` sets all of a span, or each number of up to so many
digits, across the column in the room of one character, narrowed where it is
wider. What is set so is one cluster. The names are those of the CSS
`text-orientation` and `text-combine-upright` properties, and lines that lie
across read neither.

The characters that stand are shaped top to bottom, in runs of their
own, by the fork of Parley this workspace pins. They take the forms their
face drew for a column, as a bracket or a full stop has, the face's own
advances down the column, which is what the columns are broken by, and
the face's own place for each glyph across and down from where it
starts; a face with no such tables is given what its horizontal ones
imply. A character Unicode turns unless its face has a form for a column,
and whose face has none, lies on its side in the room it was given.

`Layout::vertical` says the lines are columns. A column's `left` and
`width` are where it stands and how thick it is, its `top` and `bottom`
where its text starts and ends, and its `baseline` the x that glyphs
lying on their side stand on. Glyph positions, outlines and placed
glyphs are in the same coordinates as ever: a glyph that lies on its side
carries the quarter turn itself. An inline box stands with its middle on the
column's.

## Boundary

The crate sets text; it does not decide what a heading is or where a
paragraph sits. Text inside a CSS page is set by the page's engine with
the same machine's fonts, found by that engine's own search, not through
this crate, and by a Parley of the engine's own: a line of a page that
ends at a soft hyphen gets none of the hyphens described here, and a font
registered here is not found by a page. Which face a family name of the
machine's finds is one rule in both, as the engine compiles this
crate's `src/installed.rs`.

## Known limits

- An initial stands at the edge its lines start at also where they are centred or
  stand at the end, and each is aligned in the room beside it. In CSS it goes
  with the first line, and the lines under that are aligned in what is left past
  it, so the room of each is known only once the first is broken. A test should
  assert that in a centred text the first line's words start where the initial's
  room ends.
- A word too wide for the room beside an initial, in text set to a width, stands
  past the edge, as one too wide for a line does. In a flow it waits for a line
  below the initial, but for the word after the initial itself. A test should
  assert that in text set to a width no line but the first stands past the edge
  for a word that a whole line has room for.
- How many lines are beside an initial in text set to a width is counted by the
  text's own line height, so lines opened for taller type or for annotations
  start in from the edge past its foot.
- No ruby and no emphasis mark stands beside an initial, which is left out of the
  text they are set beside, and no initial goes by the height of the letters of
  a script that hangs from its line, as CSS's `initial-letter-align: hanging` has
  it.
- In a flow, a line that a `text_indent` below 0 makes longer than its stretch finds no
  room there where the stretch is narrower than the widest of the flow: it is broken to
  the stretch and its indent together, and then measured against the stretch alone. The
  text goes on to the next stretch that is wide enough and leaves that one empty. The
  line was meant to be measured with its indent. A test should assert that a text with an
  indent of -15 in `Frames` of 60 wide and then of 80 begins in the first, and beside a
  shape cut out of an 80-wide column at its head, in its first band. Until then make
  the frames as wide as one another.
- An ellipsis stands at the end of the text and nowhere else. A line past the
  edge that others come after is left so, where CSS's `text-overflow` ends each
  such line in one.
- Under `TextOrientation::Upright` an ellipsis is laid as in a column of mixed
  orientation: `…`, or an `A` given in its place, lies on its side after letters
  that stand, though the same character typed at the end of the text stands as they
  do. In a face with no form of `…` for a column its dots so run down to the left
  of the letters. It was meant to be set as the text it follows is. A test should
  assert that in a column of upright text cut with `A` the last glyph is as far
  across the column, and advances as far, as an `A` typed after what is left. Until
  then give a character that stands in a column by itself, such as `︙` (U+FE19).
- Under `TextOrientation::Upright` a character is drawn as in a line across and not in the form its face has for
  a column, so `…` lies across the column, its dots side by side, where under `Mixed` they stand
  one below another. It was meant to have the forms for a column, as CSS asks. A test should assert that the ink of the `…` in
  `字…` is taller than it is wide under both. Until then state the feature `"vert"` beside it.
- A line down the side of a column and a reading there know nothing of each other: the reading
  asks for the room it would have with no line, and the line is drawn along the foot of its characters, through what of
  them reaches that far. The reading was meant to stand outside the line. A test should assert that no ink of a
  ruby lies on the underline of its base in a column. Until then place the line by
  `text_underline_position: left`, or move it out by an offset.
- An initial that begins on the last line a frame has room for hangs out of its foot, and the lines after the first go on in the next
  frame with nothing at their side. It was meant to go over with its first line, since the lines beside it are one
  piece. A test should assert that in `Frames` where two lines are left at the foot of the first, a paragraph with
  an initial three lines tall begins in the second.
- `Wrap::Pretty` chooses the breaks of justified text as if the room of a line were left at its end, so it may take a line whose
  words stand far apart where taking all that fits had none. It was meant to weigh how far each line is opened.
  A test should assert that no line of a justified paragraph is opened wider under it than the widest under `Wrap::Wrap`, but for one
  that saves the last line from standing alone. Until then set such a paragraph with `Wrap::Wrap`.
- Text that is opened between its letters, `TextJustify::InterCharacter`, keeps its ligatures, so the `ft` of `fifteenth` stands
  closed in a line whose other letters are apart. It was meant to have none there, as text with a letter spacing has. A
  test should assert that the word has nine glyphs in both. Until then state the feature `"liga" 0`.
- U+2028, the line separator, ends a paragraph: the room of `paragraph_spacing` is put after it, as after a line feed. It was meant to end
  the line alone, which is what it is for. A test should assert that with a spacing of 30 the lines on either side of it
  stand as far apart as with none.
- In text that reads from the right a tab stop of `left` has the text begin at the stop, with its right edge there, and one of
  `right` has it end there, with its left. The two were meant to be the edges of the page they name, or to be called the start and the end. A
  test should assert that three Hebrew letters after a tab to a `left` stop have their left edge on it.
- A space of a width of its own, an em space or a thin one, is as wide as the space between words, or as half of
  that, in a face that has no glyph for it, such as Iowan Old Style, where at 100 an em space is 28 wide. It was meant to be
  as wide as it is called, an em, half of one, a fifth of one. A test should assert that U+2003 at 100 advances by 100 in such a
  face. Until then use an `InlineBox`, or set the space in a face that has it.
- Breaks are chosen over a whole paragraph only for text set to a
  width. Text set into a flow takes all that fits in each stretch.
- A line of a text with stops of its own holds no more for the
  `justification_limits` it has than for its own width, and neither does one of
  text whose `wrap` is `Balance`, though what fills it is spent within them.
- Where a span lays Han characters or kana on their side in a column
  (`TextOrientation::Sideways`), a justified column opens none of the places
  between two of them.
- `text_autospace` takes no typed space out, as CSS's `replace` does, and puts no
  room before the marks of French, as its `punctuation` does. Han characters a
  span lays on their side in a column of others that stand have none, and neither
  they nor characters set across a column have any by a `Mojikumi`.
- A line of a script whose letters join is opened between its words alone:
  none of its joins is drawn longer.
- On macOS a character that only PingFang has, such as the strokes of Han
  characters (U+31C0 to U+31E3), is drawn as the face's box for a missing
  glyph: the search for fonts does not find that family, whose outlines are of
  a kind that cannot be drawn here. A test should assert that no glyph of
  `\u31C0` in `sans-serif` is glyph 0.
- The outline of a glyph stands on a lattice of a sixty-fourth of a unit, whatever size it is set
  at, since the face is read at that size and its reader answers in sixty-fourths. So of an `R`
  set a tenth of a unit high, as for a scene whose unit is a metre, a few points are left and a
  third of its area, and one set at 1 is a little crooked. `Layout::outline` was meant to be one
  drawing at every size. A test should assert that the outline of a letter set at 0.1 has, to
  within a thousandth, a ten-thousandth of the area of the same letter set at 10. Until then set
  the text large, at 100 or more, and make the path smaller.
- Only on macOS is the machine asked for a face by the character. Elsewhere a
  character that neither the named families nor the one for its script have is
  drawn as a missing glyph, whatever else is installed.
- The paragraphs of one text read one way, which the first letter of the first
  that has a direction says where nothing else does. Under `unicode-bidi:
  plaintext` each says its own. Parley has one base level for a layout, and
  would need one for each stretch between two hard breaks, which reordering,
  alignment, the indent and hanging white space then go by. A test should assert
  that in `abc.` and `\u{5D0}.` on two lines the first stop is at the right of
  its line and the second at the left.
- No span states a direction or how it is set within the text round it, as
  `direction` and `unicode-bidi` do of an element: the characters Unicode has for
  it (U+2066 to U+2069) do.
- A face with no `halt`, or in a column no `vhal`, keeps its full-width marks
  whole.
- Optical kerning measures a distance where a designer judges an area, so a
  face with serifs comes out tight.
- Optical kerning parts letters that are joined by a line and not by their forms: `कमल` in Noto Serif Devanagari comes
  apart, its head line broken between every two letters, and is a fifth longer. Arabic keeps its joins. Such letters were meant to stand as the face
  has them. A test should assert that the word is as wide with `Kerning::Optical` as without. Until then leave
  those languages the face's own table.
- A letter in a span of another size or with other features is shaped apart from what stands beside it, so an Arabic word comes
  apart there: `معلم` in Geeza Pro with one letter a unit larger, or given a feature that the face has not, has
  that letter in the form it has alone. A span of another colour leaves the word whole. It was meant to keep the forms of the whole word, as
  CSS has it. A test should assert that the letters are the same glyphs. Until then give the word one size and
  one set of features, and mark the letter by its colour.
- A character the named family lacks is drawn alike for Simplified and Traditional Chinese: `骨` in Helvetica
  Neue is one outline under `zh-Hans` and `zh-Hant`, and another under `ja`. The region was meant to choose, as the
  language does. A test should assert that the two differ where the machine has faces for both. Until then name a family
  of that region.
- A word is what white space parts, so text written without spaces is
  one word a stretch.
- A flow's stretches lie along x, or along y for text in columns. A line that
  runs in another direction
  is a layout placed with `Layout::along`.
- Decorations are drawn with whole lines only: glyphs placed one by one
  carry no underline and no background.
- A span's background is a colour. It has no padding, which would be room in the line,
  and no rounded corners, and CSS's `box-decoration-break` is `slice` always.
- A span's background starts at the first letter of a line and ends at the last also
  where the white space round them is kept. A browser runs it on under that
  space, and past the edge where the space hangs, under `white-space: pre-wrap`.
  White space is kept here unless a style says otherwise, so that rule alone
  would add a space to the background of every line that breaks: what an author
  asked to keep has to be told from what is kept unasked. A test should assert
  that in lines that hold two letters the background of `aa bb` is as wide as
  `aa ` where the text states `Preserve`, and as `aa` where it states nothing.
- Annotations and marks are drawn with their whole layout only: glyphs placed
  one by one, or along a curve, have none.
- Two pairs side by side are aligned each by itself. The CSS `ruby-merge`,
  which sets the annotations of a word as one where they do not fit one by
  one, is not read, nor is the `inter-character` of `ruby-position`, which
  stands an annotation in a column after each character of a line across.
- A base that holds text of both directions has its annotation from its first
  character to its last, which may not be all of it.
- A line of a flow that holds several faces or sizes is asked for room for
  its annotations as if its baseline were where that of the first base alone
  puts it: `break_next_with_length` in Parley says how tall a line is and not
  where its baseline came to, and would need to return its `LineBreakData`. A
  test should assert that in a line with one word three times as large the
  annotation of a small one ends within the line's box.
- Notes set in two small lines within a line (warichu) are not made here. An
  author keeps the room of one with an `InlineBox` and draws two layouts there,
  and such a note does not run on from one line into the next.
- A span that starts or ends inside a character is not applied, and is
  reported once.
- A face is taken for italic by the style bits of its `OS/2` table alone, and a
  family that says it elsewhere is matched wrongly. Of the twelve faces of
  macOS's Avenir Next Condensed only the Medium Italic has one, so an
  italic of every weight is that face, and the upright of weight 400 is the
  Italic, whose `head` and `post` tables alone say that it slants. Each was
  meant to be the face of its own weight and slant. A test should assert, on
  a machine that has the family, that `font_style="normal"` at 400 has the
  outline of `AvenirNextCondensed-Regular`, and that an italic of 400 is not
  as wide as one of 900. Until then ask for the upright at 500.
- A full-width mark that a feature of its font has made narrow is trimmed as
  if it were whole, so marks beside one another are drawn on top of each
  other: in Hiragino Mincho ProN at a size of 100,
  `text.layout("」、。", font_feature_settings='"palt"')` is 50 wide, all of it
  the last mark's, and so it is in a column with `"vpal"`. Room was meant to
  be taken from a mark once. A test should assert that those three marks are
  150 wide with `"palt"`, which `text_spacing_trim="space-all"` makes them.
  Until then state that beside such a feature.
- A weight two hundred or less above that of the nearest face is set in that
  face as it is, so 600 in a family that ends at 400 is not emboldened, where
  browsers embolden it. The font library decides, in `Synthesis`. A test
  should assert that the ink of an `H` at 600 in such a family is wider than
  at 400.
- A face with no forms for an index or an exponent is not given any made from
  its other glyphs by `font_variant_position`, as browsers do: a span is raised
  and made small instead.
- Small capitals are those of the face, by `font_variant_caps`, and a face with
  none sets the letters as they are: none are made up from its
  capitals, so `FontSynthesis` has no word for them, where the CSS property has
  `small-caps`.
- A span placed against the face or the line (`VerticalAlign::TextTop`,
  `Middle`, `Top` and their like) stands as if it were not in a column whose
  characters stand in its middle. So does an `InlineBox` at `Middle`: in type of 40, a square of
  40 has its middle some 4 units to the left of the middle of the characters. It was meant to stand on that. A test should
  assert that the two are one. Until then leave the box at the baseline, which has it there.
- Where a span at the `Top` or the `Bottom` of its line holds one in type of
  another size, each stands at that edge by itself, where in CSS the inner one is
  on the baseline of the one round it: a layout of Parley's knows of no span
  within another where its styles are given by range. A test should assert that
  the glyphs of both have one baseline.
- The two halves of a row that a shape parts are set as two lines, each with a baseline by what is in it. So an `InlineBox` 40 tall in the left
  half of a row of type of 14 has the baseline there at 40, and the words that go on at the other side of the shape stay at
  10.8. They were meant to be one line that something stands in. A test should assert that both halves have one baseline and one
  top. Until then keep what is tall out of the lines that a shape parts.
- What stands at the `Top` or the `Bottom` of a line that something else makes
  taller has its annotation and its marks where they would be in one it does not,
  since they are given their room before the lines are broken. A test should assert
  that a ruby over a span at the `Top` is clear of the span where a word three times
  as large is on the line.
- A registered font is not let go of before its `Fonts` are, and what it
  states of its weight, its width and its style is what it is found by: nothing
  hands it others, as the descriptors of `@font-face` do.
- On macOS a character no named family has can be drawn in another face
  from one process to the next, where the family the machine falls back to
  for its script has several faces of one width, style and weight in files
  of their own. The braille patterns are such characters: text that must be
  the same twice names the family it wants for them.
- The tests name the family `Sigil Instrument Sans`, which the
  workspace's `assets/fonts/install.py` installs.
