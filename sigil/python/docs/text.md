# Text: `sigil.text`

`sigil.text.layout(text, width=..., text_align=..., spans=..., **style)`
sets text and returns a `TextLayout`: its `width`, `height`, `lines`, and
`glyphs`, each with a position, so text can be set once and drawn glyph
by glyph (`sketches/text_on_path.py`). Style keywords are `font_family`,
`font_size`, `font_weight`, `font_style`, `font_stretch`, `line_height`,
`letter_spacing`, `word_spacing`, `font_variation_settings`,
`font_feature_settings`, `color`, `font_smooth`, and those of the lines
drawn with the letters, of faces and forms, of what is set beside a text, of
columns, of the language and of the punctuation, below. `spans`
restyle ranges of characters, each `(start, end, style)`, a later one over
an earlier; one that goes outside the text, below 0 or past its last character, or
ends before it starts is refused, and so is a `ruby`'s. A `color` a span states is the colour its range is drawn in
whatever the fill; the `color` of the whole text is what it is drawn in
where there is no fill to paint it.

`sigil.text.Paragraph(text, text_align=..., spans=..., **style)` is the same
text kept, for one who sets it at one width after another: `layout(width)`
is the `TextLayout` at a width and `measure(width)` that layout's
`(width, height)`, which places no glyph where the lines alone say it. Its
letters are shaped once however many widths are asked, and the sizes and
layouts asked for lately are kept with it. Vertical text takes `height=` in
both, and `layout` takes a `flow=`. A paragraph never changes: other text or
another style is another `Paragraph`.

A layout keeps what setting found, for an author to use:

- **Units.** Every `sigil.text.Glyph` carries its `cluster` and its
  `word`, counted from the start of the text, and `layout.words` and
  `layout.clusters` are the glyphs grouped by them. A word is a stretch
  with no white space in it; white space counts with the word before, and
  alone is one word.
- **Placed glyphs.** A `sigil.text.PlacedGlyph` is a glyph and the transform
  that puts it somewhere. `layout.rest(glyph)` is where the layout has
  it, and `graphics.glyphs(layout, placed)` draws any list of them, so
  letters move without the text being set again. One of a variable face is
  drawn elsewhere on its axes by a `font_variation_settings` of its own,
  `'"wght" 700'`, those it does not name staying where the text has them. It
  changes the letter and not where it or the next one stands, so an axis that
  widens a letter, as a weight does in most faces, crowds it.
- **Along a path.** `layout.on_path(path, start_offset)` is the placement that
  runs the lines along a curve, and `graphics.text_on_path(text, path,
  start_offset)` draws it. Both take SVG's and CSS's words: `text_anchor`,
  `"start"`, `"middle"` or `"end"`, is the part of the text that stands at
  `start_offset`; `side` is `"left"`, `"right"`, which runs the other way
  from the path's end, or `"auto"`, whichever side does not read upside down;
  `baseline_shift` is how far off the path the baseline is; `text_length` is
  the length each line is brought to, by the room between letters or, with
  `length_adjust="spacingAndGlyphs"`, by widening the letters too; and
  `offset_rotate` turns each letter as an element on a path is turned:
  `"auto"`, `"reverse"`, an angle that holds whatever the path does, or
  `"auto"` with an angle. `start_offset` and `text_length` are lengths or
  shares of the path, such as `"50%"` (`sketches/text_on_path.py`). The
  letters start there however the layout is aligned or indented. The path is
  the first subpath of what is given, a closed one is gone round again by
  text longer than it, and text set in columns is refused.
- **Outlines.** `layout.outline()` is every glyph as one `Path`, and
  `layout.outline(glyph)` one glyph about its own origin, elsewhere on the
  axes of its face with `font_variation_settings=`: something to
  stroke on little by little, to clip by, or to flow other text round.
- **Flows.** `flow=` sets the lines into something other than a column.
  A `sigil.text.Flow` is a part of the page with shapes cut out of it
  (`Flow(width, height).exclude(path, margin)`), and text fills both
  sides of a shape that stands in the middle. For vertical text it is made
  with the text's own `writing_mode`
  (`Flow(400, 300, writing_mode="vertical-rl")`): the columns run down it, stop
  above a shape and go on below it, and a shape is given where it is on the page as
  for any other text. With no `height` lines go on down the page without end, and
  with no `width` columns go on across it; those that stack from the right then
  start at 0, and a shape is given with its x below that. Anything with a `width`
  and a `band(top, height)` is a flow too. `layout.overflow_start` is the
  character the flow ran out of room at. A band may be asked for again with
  another `height`, where what is to stand in it is not as high as it was taken
  to be, so a flow answers by the two numbers alone. For vertical text its
  `width` is how long a column is, a band is a strip of the page from the edge the
  first column stands at, a stretch in it is from the head of the page, and a
  `height` is how far the columns may go, which is where they start when they
  stack from the right.

- **Columns and linked frames.** `sigil.text.Flow.columns(count, width,
  height, gap)` is columns side by side, and
  `sigil.text.Flow.frames([(flow, x, y), ...])` is columns anywhere on
  the page. Text that reaches the foot of one goes on at the head of the
  next, in one layout whose lines are where the page has them. A shape
  excluded from linked columns is given in the page's coordinates. For
  vertical text, with a `writing_mode=` too, they are rows one below another,
  each `width` wide.
- **Vertical text.** `writing_mode="vertical-rl"` sets columns that read
  downward and stack from the right, as Chinese and Japanese are set,
  and `"vertical-lr"` columns that stack from the left. Columns break at
  `height=`. Han characters and kana stand upright, Latin letters and
  digits lie on their side, and brackets and punctuation take the forms
  their face drew for a column. `layout.lines` are the columns, and
  everything else about a layout holds: glyphs, words, outlines, placed
  glyphs (`sketches/japanese_page.py`). `text_orientation="upright"` stands
  every character up, one below another, and `"sideways"` lays every one on
  its side, where `"mixed"` is each as its script has it.
  `text_combine_upright="all"` sets a few characters across the column in
  the room of one, narrowed if they are wider, and `"digits 2"`, `"digits
  3"` or `"digits 4"` every number of so many digits or fewer, as a date's
  are. Either may be a span's, and text set in lines reads neither
  (`sketches/japanese_page.py`).
- **Hyphenation.** A soft hyphen (`"\u00ad"`) in the text is a place a
  word may break; a line that ends at one ends in a hyphen, inside its
  width. `sigil.text.hyphenate(text, lang)` returns the text with the
  soft hyphens the language's rules give, `en-us` unless told otherwise.
  They are characters of the string it returns, so spans and positions
  count them.

  CSS's words say how words are broken there. `hyphenate_character=` is
  what the line ends in: `"auto"`, the hyphen of the face, or any text.
  `hyphenate_limit_chars=` is the fewest characters of a word that is
  broken, and after it the fewest before the hyphen and after it: `6`, or
  `"6 3 2"`, where `"auto"` for any of them limits nothing.
  `hyphenate_limit_lines=` is the most lines on end that break one, a number
  or `"no-limit"`, and `hyphenate_limit_zone=` how much of a line may stay
  empty before a word is broken to fill it, a length or a percentage of the
  line. A word alone on its line is broken whatever the last two say, since no
  line would hold it.

- **Lines with the letters.** `text_decoration=` is CSS's shorthand: which
  lines are drawn, any of `"underline"`, `"overline"` and `"line-through"`
  or `"none"`, and beside them, in any order, how they are drawn, `"solid"`,
  `"double"`, `"dotted"`, `"dashed"` or `"wavy"`, their colour and their
  thickness: `"underline wavy #ff0000 2px"`. Each is a word of its own too:
  `text_decoration_line`, `text_decoration_style`, `text_decoration_color`,
  the letters' own until it is stated (`"currentcolor"`), and
  `text_decoration_thickness`, a length, a percentage of the size of the
  type, or `"auto"` or `"from-font"`, what the face has for it. What the
  shorthand does not say is as if it had not been stated, and of the
  shorthand and the four the last written decides.

  A line belongs to what asked for it, as CSS has it. It runs at one height,
  in one thickness and one colour under all the text of what asked, a word in
  larger type, another face or another colour among it. A span or an element
  that asks for lines draws them besides those it is in, and one that states
  `"none"` has those run on through it: a word is without a line only where
  nothing round it asks for one. A line ends at the last letter of its line
  of text. An underline and an overline lie under the letters and a line
  through them over them.

  `text_underline_offset=` is how far the top of an underline is from the
  baseline, a length or a percentage of the size, or `"auto"`, where the face
  has it. `text_underline_position="under"` puts it below all that the face
  reaches down to, from where the offset then counts. In a column it is at the right of the
  letters for Japanese and Korean, by `lang`, and at their left for any other
  language, or where `"left"` or `"right"` says, alone or as in `"under
  left"`. `text_decoration_skip_ink=` is whether a line under or over the
  letters is broken where one reaches into it: `"auto"`, for every letter but
  the characters that stand upright in a column, `"all"`, for those too, or `"none"`
  (`sketches/type_specimen.py`).
- **Faces.** `font_style=` is `"normal"`, `"italic"`, or `"oblique"`, the
  upright letters leant over by 14 degrees, or by the angle beside it, up to a quarter turn either way:
  `"oblique 20deg"`. A family with no italic is leant over for one, and one
  with nothing as heavy as the `font_weight` thickened; `font_synthesis=` says
  which of the two may be made up so, `"weight"`, `"style"`, both in one text,
  as it is unasked, or `"none"`. `horizontal_scale=` sets every letter so many
  times as wide, and the advance to the next with it, where `scale_x` narrows
  an element after its lines are broken. CSS has no word for it, and it is
  the one typesetting programs have; it is a number, 0.9 for their 90%.
- **Forms.** A face may hold more forms of its letters than it is set in, and
  CSS's words ask for them: `font_variant_caps=`, `"small-caps"`,
  `"all-small-caps"`, `"petite-caps"`, `"all-petite-caps"`, `"unicase"` or
  `"titling-caps"`; `font_variant_numeric=`, any of `"lining-nums"` or
  `"oldstyle-nums"`, `"proportional-nums"` or `"tabular-nums"`,
  `"diagonal-fractions"` or `"stacked-fractions"`, `"ordinal"` and
  `"slashed-zero"` in one text; `font_variant_ligatures=`, `"none"` or any of
  `"common-ligatures"`, `"discretionary-ligatures"`,
  `"historical-ligatures"` and `"contextual"`, with `no-` before one to be
  without it; `font_variant_east_asian=`, one of `"jis78"`, `"jis83"`,
  `"jis90"`, `"jis04"`, `"simplified"` and `"traditional"`, `"full-width"` or
  `"proportional-width"`, and `"ruby"`; and `font_variant_position=`, `"sub"`
  or `"super"`, the small figures drawn for an index and an exponent. Each is
  `"normal"` until it is stated. A face without a form is set as it is: none
  is made up from the others by scaling. `font_feature_settings` says the same by the face's own tags and
  stands over them. `font_variant_emoji=` is whether a character that is both a sign
  and an emoji is drawn as `"text"`, as an `"emoji"`, or as `"unicode"` has it.
- **Case.** `text_transform=` sets a text in other letters than it is written
  in: `"uppercase"`, `"lowercase"` or `"capitalize"`, by the rules of its
  `lang`, and beside one of them or alone `"full-width"` and
  `"full-size-kana"`. Spans and positions count the text as it is written,
  however many letters one of its letters becomes.
- **Raised and sunk.** A span's `vertical_align=` is where it stands against the
  text it is in: `"super"` and `"sub"`, a third of the size of that text up
  and a fifth down, `"text-top"`, `"text-bottom"`, `"middle"`, `"top"` or
  `"bottom"`, or how far above the baseline, a length, below it when negative,
  or a percentage of the height of its line. Its letters stay as large as they
  were, so an exponent made this way states a `font_size` too, and a span in a raised span is
  raised from there. A whole text and an element refuse it.
- **Behind the words.** A span's `background=` is a colour behind its words, as
  CSS paints an inline box: `text("read ", span("this", background="#ffd84d"), " first")`.
  There is one stretch for each line the words are on, from the first of them
  there to the last and not the spaces at either end of the line, which a browser
  has in where white space is kept, as tall as the span's face reaches above and below its
  baseline however far apart the lines are, and behind an initial from the top
  of the letter to its baseline, so under none of the lines after. The letters of a larger span within it stand out of it, and that
  span's own `background` lies over it. It is beneath the lines, the
  letters and what they cast, a gradient on the text leaves it be, and it stays
  where the words were set when a `move` draws them elsewhere. `graphics.glyphs`
  and `graphics.text_on_path` place letters one by one and draw them alone,
  without it and without the lines: draw it first, with `graphics.rect`. It is a colour and
  no paint, and the rest of a box, `padding` and `border_radius` among it,
  is refused: a no-break space, `"\u00a0"`, at either end of the words widens it.
- **Ruby.** `ruby=` sets a short text small beside a part of the text, as
  HTML's `<ruby>` and `<rt>` do: how a word is read, or what it means. It is a
  list of `(start, end, annotation)`, over a range of characters that is its
  base, or `(start, end, annotation, style)`:

  ```python
  text.layout("東京へ", font_size=40, ruby=[(0, 2, "とうきょう", dict(color="#c74d33"))])
  ```

  The annotation is set as its base is, in half its size, but for what its
  own style states; an em in its `font_size` is times the size of the base. It is no part of
  the text, whose characters count as they did. A line does not break within a
  base, so a word whose characters each have a reading is a ruby for each,
  side by side, between which it may. Two over the same characters are two
  annotations of one base. Three words, of CSS's, stated by the text, by a
  span or by the annotation's own style, say how it stands.
  `ruby_position=` is `"over"` the base, or at the right of a column,
  `"under"` it, or at the left, or `"alternate"`, as it is unasked: over, and a second one
  under. `ruby_align=` is how the narrower of the two stands in the room of
  the wider: `"space-around"`, as it is unasked, opens it between Chinese or
  Japanese characters and at its ends, `"space-between"` between them alone, `"center"` and
  `"start"` not at all, and a word in Latin letters is not opened but
  centred. `ruby_overhang=` is what an annotation wider than its base may
  lean over beside it: `"auto"`, kana, marks and spaces, `"spaces"` those
  alone, or `"none"`, which gives its base all the room it needs.
- **Emphasis marks.** `text_emphasis=` sets a small mark beside each
  character, which is how Chinese and Japanese are stressed: `"dot"`,
  `"circle"`, `"double-circle"`, `"triangle"` or `"sesame"`, with
  `"filled"`, as it is unasked, or `"open"` beside it or alone, or a character
  of your own in quotes, `"'×'"`; and with it, before or after, a colour,
  the text's until it is stated: `"open dot #c74d33"`. CSS's two words for the parts are
  `text_emphasis_style`, `"none"` until it is stated, and
  `text_emphasis_color`, and what the one does not say of them is as if it had not been
  stated. `text_emphasis_position=` is `"over"` or `"under"` a line, and
  beside it the `"right"` or the `"left"` of a column: `"under left"`.
  White space and punctuation have no mark, nor has a character with a
  ruby on that side. A mark takes no room along the line.

  `layout.annotations` says where all of this stands: a
  `sigil.text.Annotation` for each ruby, and for the marks of each stretch
  of a line that is in one style, with its `line`, the `start` and `end` of the characters it
  is beside, and its `x`, `y`, `width` and `height`. A line too low for
  them is opened by what it lacks, and no other is. They are drawn with
  the layout and are in its `outline()`, but are none of its `glyphs`, so
  glyphs placed one by one or along a path have none beside them
  (`sketches/japanese_page.py`).
- **Initial letters.** A span's `initial_letter=` makes it an initial, set
  several lines tall with the lines beside it made shorter, where it starts
  the text or a paragraph of it: a letter, or a letter with the quote before
  it.

  ```python
  text.layout("Once there was a road.", width=140, font_size=14, spans=[(0, 1, dict(initial_letter=3))])
  ```

  `3` is three lines tall and stands on the third, `"3 2"` on the second and
  `"3 raise"` on the first, rising above it. Half a line is as good: `2.5`. Its size comes from that and
  from its own face, so a `font_size` its span states is not read; its
  face, its weight, its colour and its `letter_spacing`, which is room after it, are the span's.
  `initial_letter_wrap=`, of the text or of any element round it, says
  whether the lines beside it go by the shape of the letter: not at all with `"none"`, the
  first with `"first"`, as is wanted of an A, or `"all"`. A span that starts no
  paragraph is set as the text round it, which is reported once, and a whole
  text or an element that states an `initial_letter` is refused.
- **Wrapping.** `text_wrap=` chooses where text set to a `width` breaks, by
  CSS's names: `"wrap"` fills each line, `"balance"` keeps that many lines
  and evens them, for a heading, and `"pretty"` leaves the least ragged edge
  and no word alone on the last line. Whether lines break to fit at all is
  another word, `text_wrap_mode=`: `"wrap"`, or `"nowrap"` for lines that end
  only where the text does, so that a label keeps to one line. With a
  `text_overflow` such a label ends in it where its room does.
- **White space.** A text is set as its string is written: every space, every
  tab and every line break of it counts. `white_space_collapse="collapse"`
  makes one space of each run of them, for text written over several lines
  of a source, `"preserve-breaks"` the same but for the line breaks, which it
  keeps, and `"break-spaces"` keeps all of it and lets no space hang past the end of a
  line. Unstated it is `"preserve"`, where CSS has `"collapse"`. CSS's
  `white_space=` states this and `text_wrap_mode` in one: `"normal"` is
  collapse and wrap, `"nowrap"` collapse and nowrap, `"pre"` preserve and
  nowrap, `"pre-wrap"` preserve and wrap, `"pre-line"` preserve-breaks and
  wrap, `"break-spaces"` that and wrap, or it takes a word of each,
  `"preserve nowrap"`. Of it and those two the last written decides.
- **Alignment.** `text_align=` is `"start"`, `"end"`, `"left"`, `"right"`,
  `"center"` or `"justify"`. `text_align_last=` takes the same words for the
  last line of every paragraph, which in justified text stands at the start
  until told otherwise. `text_justify=` says where a justified line opens:
  `"auto"` between its words and on either side of every Chinese or Japanese
  character, `"inter-word"` between its words alone, `"inter-character"`
  between one character and the next, so that a line of one word reaches both
  edges too, though not between two letters of a script that joins them, such as
  Arabic, and `"none"` nowhere.

  `justification_limits=` has a justified line fitted as typesetting programs
  fit one, each thing that gives in it going from a least to a most:
  `dict(word_spacing=(0.8, 1.4), letter_spacing=(-0.01, 0.03),
  horizontal_scale=(0.98, 1.02))`. The numbers are ratios, of the width of a
  space, of the size of the type and of the width of the letters. The spaces give
  first, then the room between letters, then the letters, and a line may be drawn
  together to take one word more. What none of them may take goes to the
  spaces all the same, so that both edges are reached. A name left out is
  `(2/3, 3/2)` for the spaces and gives nothing for the others, and until any are
  stated a line is only ever opened. It is for text whose `text_align` is
  `"justify"`.
- **The height of a line.** `line_height=` is a multiple of the size, a
  number; a length, such as `"18px"` or `"1.2em"`; or `"normal"`, as tall as
  the face asks, which it is until stated. Text with no unit, `"1.2"`, might
  be either and is refused. What a height leaves over the
  letters is shared above them and below, and for room above alone there is
  `line_margin=(room, 0)`. A `sigil.text.Line` has its `baseline`, `top` and
  `bottom`, and its `ascent` and `descent`, how far its faces reach above
  the baseline and below it whatever the height is. `line_height_step=` makes
  every line as high as the fewest whole steps that hold it, by CSS's name, so
  that columns with headings and notes in them keep their lines level.
- **The box trimmed to the letters.** `text_box_trim=` cuts back the room
  over the first line, `"trim-start"`, under the last, `"trim-end"`, or
  `"trim-both"`, so that type set against an edge stands on it.
  `text_box_edge=` is what it is cut back to: `"text"`, the face's own top
  and bottom, or one word for the top, `"text"`, `"cap"` or `"ex"`, and one
  for the bottom, `"text"` or `"alphabetic"`, so `"cap alphabetic"` is from
  the top of the capitals to the baseline. Text in a flow is not trimmed,
  and says so.

- **Paragraphs.** `text_indent=` starts the first line of the text in from
  the edge, as in CSS. A line break in the text ends a paragraph, and with
  `each-line` beside the length, `"24px each-line"`, the first line of every
  paragraph takes it. `hanging` turns either about, so that the lines that
  would not take it do: `"24px hanging each-line"` is what the bullets of a
  list hang into. `last_line_indent=` starts the last line of every paragraph
  in besides, for which CSS has no word. `paragraph_spacing=` is the room
  between one paragraph and the next. All three, and `letter_spacing`, `word_spacing`
  and `font_size`, are units or text such as `"12pt"` or `"1.5em"`, an em
  being the size of the text.
- **Tabs.** A tab in the text goes on to the next stop from the edge its lines
  start at. `tab_size=` is how far apart they are, a number of spaces, 8 until
  it is stated, or a length as text, `"32px"`; text with no unit is refused,
  since it might be either. `tab_stops=` are stops of your own, by the words
  of typesetting programs, for CSS has none: a list of
  `sigil.text.TabStop(position, align, leader)`, of tuples of the same, or of
  positions alone. `align` is what of the text after the tab stands there: its
  `"left"`, its `"center"`, its `"right"`, or with `"decimal"` the first full stop
  in it, or `"decimal ,"` the first comma. `leader` is set over and over in the
  gap the tab leaves. `text.layout("Prologue\t9", tab_stops=[(300, "right", ".")])`
  is a line of a table of contents. Past the last of them a tab goes by
  `tab_size`. A tab has a stop only where white space is kept.
- **Direction.** A text reads the way of the first letter in it that has one, so
  Hebrew and Arabic start at the right untold. `direction="ltr"` or `"rtl"` says
  it instead, where CSS has `"ltr"` until it is stated: for a line of
  figures among Arabic, or a name in Latin letters that starts an Arabic
  sentence. `"start"`, an indent, the tab stops and the hyphen go by it. It
  turns no row of boxes about.
- **Clamping.** `max_lines=` is the most lines that are set;
  `layout.overflow_start` is then the character the unset text starts at.
  `text_overflow=` is what ends text that is not all set, for want of lines
  or because its flow ran out: nothing with `"clip"`, as it is until told
  otherwise, `…` with `"ellipsis"`, and any other text as it is written,
  such as `" (more)"`. The end of what is set gives way until it fits within
  the width, and so it does where nothing is left unset but the last line, such
  as one long word, stands past the edge. `max_lines=0` sets nothing, the
  ellipsis included.
- **The cut for the size.** A face drawn for several sizes is set in the
  drawing for the size of the type, a span's for the size of the span.
  `font_optical_sizing="none"` leaves it as the face has it by itself, and
  `font_variation_settings` that state the axis `"opsz"` choose the drawing
  instead.
- **The room between letters.** `font_kerning` is `"auto"` or `"normal"`
  for the face's own table of pairs, `"none"` for no kerning, and
  `"optical"` for the letters' outlines, which stands every pair in a word
  as far apart as two of the face's own `n`. A face that tracks its small
  sizes looser and its large ones tighter is set as it asks.
- **Letters of whole pixels.** `font_smooth="never"` paints every pixel as
  the letter's or not, as a screen of few pixels does. A line under or
  through the text, and one round its letters, stays smooth.
- **Language.** `lang` is a tag such as `"ja"`, `"en-GB"` or `"zh-Hant"`: a
  face that draws a character differently for a language draws it so, a
  character the family lacks is looked for in the language's own faces, and
  Chinese and Japanese lines break by their own rules.
- **Where lines may break.** `line_break` is CSS's: `"strict"`, which
  `"auto"` is here, keeps small kana from starting a line, `"normal"` and
  `"loose"` keep fewer rules, and `"anywhere"` breaks between any two
  characters. `word_break="break-all"` lets a line break in any word where
  it is full, and `"keep-all"` in none, one of Chinese or Japanese among them.
  `overflow_wrap="anywhere"` or `"break-word"` breaks only a word that no line
  has room for, which stands past the edge otherwise; with the first of the two
  an element may be made as narrow as a letter, with the second no narrower than the word. `no_line_start` and `no_line_end` are characters, written one
  after another, that no line may start or end with besides, and each takes
  the character beside it along to its line.
- **Punctuation.** `hanging_punctuation` stands marks past the edges of the
  lines, so that the letters are what line up: `"first"` an opening bracket
  or quote, `"last"` a closing one, `"allow-end"` a stop or comma with no
  room for it and `"force-end"` any that ends a line, in a flow as in a width.
  `hanging_marks` is a table of your own, for CSS has no word for one:
  `{"-": (0, 0.5), "\u201c\u201d": 0.4}` hangs half of a hyphen after a line and two
  fifths of a quote at either end of one, whatever `hanging_punctuation` says of
  them; the text names the marks, and a share below 0 stands them in from the edge.
- **Full-width marks.** A Chinese or Japanese bracket or stop is half blank, and
  `text_spacing_trim` says where it gives that half up, in a face that has the
  feature for it. `"normal"`, as it is unless told otherwise, is where two
  meet, and at the end of a line for a closing one the line has no room for whole;
  `"space-all"` is nowhere, `"trim-both"` where two meet and at both edges of every
  line, and `"trim-all"` everywhere. Or say it of each place, any of them together:
  at the start of a line `"space-start"`, `"trim-start"`, or `"space-first"`, which
  keeps it on the first line of a paragraph alone; between two
  `"space-adjacent"` or `"trim-adjacent"`; at the end `"space-end"`,
  `"allow-end"` or `"trim-end"`. One you leave out is `trim-start`,
  `trim-adjacent` or `allow-end`. `font_feature_settings='"palt"'` sets full-width characters to their own
  widths in a face that has the feature.
- **Han characters beside letters.** A Han character or a kana stands an eighth of
  its width off a letter or a digit written beside it, as `text_autospace` has it
  in CSS: `"normal"` until you say `"ideograph-alpha"`, for letters alone,
  `"ideograph-numeric"`, for digits alone, or `"no-autospace"`.
  `text_autospace_size`, for which CSS has no word, is the share of its width,
  `0.125` until it is stated. Where you type a space there is that space alone.
- **A table of rooms.** `mojikumi`, the Japanese name typesetting programs have it
  under, is a house's own table of the room between two characters by the kind of
  each, in ems: `{("closing", "ideographs"): 0.25, ("ideographs", "digits"): 0}`. A
  kind is `"ideographs"`, kana among them, `"letters"`, `"digits"`, the full-width
  marks `"opening"`, `"closing"`, stops and commas among them, and `"middle"`, or
  any other text, for the characters in it: `"、。"`. A word that is none of the six
  is refused, so two Latin letters side by side are no kind, and each of them has a
  pair of its own. Two at the end of a line and the start of
  the next have nothing between them, a room below 0 brings two together, and what
  the table says is said in place of `text_autospace`. A mark still gives up its
  blank half as `text_spacing_trim` has it, so a table that is to have the whole say
  goes with `text_spacing_trim="space-all"`.
- **Room about the lines.** `line_margin=(before, after)`, or one length
  for both, is kept clear before every line and after every line that
  another follows, for notes or marks a sketch draws there itself; a
  `ruby` and a `text_emphasis` ask for the room they need.
- **Boxes in a line.** `inline_boxes=[InlineBox(width, height), ...]` keeps
  room in the lines for what a sketch draws itself, one box for each
  `"\ufffc"` in the text. A box stands on the baseline unless its
  `vertical_align` says otherwise, by the words of a span's, a distance up or
  a percentage of the height of the line, or in a
  column on its middle, a distance then being how far right of it, and
  `layout.inline_boxes` are the `sigil.text.PlacedBox`es: each one's
  `index`, the `line` it is on and its `x`, `y`, `width` and `height`. A
  tall box opens the line it stands in and no other
  (`sketches/marked_text.py`).

What is of the lines of a text is stated by the whole of it, and a span that
states one is refused: `no_line_start`, `no_line_end`, `hanging_punctuation`,
`hanging_marks`, `mojikumi`,
`line_margin`, `line_height_step`, `text_indent`, `last_line_indent`,
`tab_stops`, `direction`, `justification_limits`, `hyphenate_limit_lines`,
`hyphenate_limit_zone`, `text_align_last`, `text_justify`, `text_box_trim`
and `text_box_edge`.
`sketches/japanese_page.py` and `sketches/type_specimen.py` show the rules of
the language, the room between Japanese characters, columns round a shape and the kerning, and
`sketches/paragraph_setting.py` where lines break, what is left of the white space,
the indents, the tabs, the limits and the rest of what is of the lines.

Some words CSS has for these are not drawn yet, and each is refused by name:
a `font_stretch` as a percentage or a word (it is a number, 1.25 for CSS's
`125%`), a `text_wrap` of `nowrap`, which `text_wrap_mode` and `white_space`
take, a `text_indent` as a percentage, and a `font_synthesis` of `small-caps` or `position`, neither of which is ever made
up; `text_autospace` takes neither `punctuation` nor `replace`. `font_variant`, the shorthand of the six, is no word here.

`sketches/page_makeup.py` uses most of these.

`font_family` names a font installed on this machine, in a graphics, a
layout or a page's CSS alike, or one a sketch registers.
`sigil.text.families()` lists the families there are and
`sigil.text.installed(name)` asks about one. A sketch that carries its type
with it looks the same on a machine that has none of it:

```python
def setup(self):
    text.register_font(Path(__file__).parent / "Signal.ttf", family="Signal")
    self.line = text.layout("Carried along", font_family="Signal", font_size=24)
```

`sigil.text.register_font(source, family=None)` takes a TrueType or OpenType
font, or a collection of them, as the path of its file or as its bytes, and
returns the family names it is found by: the `family` it is given, or the one
each of its faces states for itself. A sketch finds a file of its own by
`Path(__file__).parent`, and registers it in `setup`, in the body of a sketch
that is a function, or where its module is read. From then on the family is a `font_family` like any other, in every
graphics, layout and element of the program, on every thread, for as long as
the program runs, and stands in place of one of its name that the machine has.
Several fonts registered under one family are its weights, its widths and its
italics, as each states of itself; of two that state the same the later is
used. Registering the same font again, as a sketch read again does, changes
nothing. A tree and a `sigil.text.Paragraph` that set text before are set
again in the faces there are now, and a `TextLayout` stays as it was set. A
file that is not there raises `FileNotFoundError`, or whichever `OSError`
opening it raises, and what is no font a `ValueError`; a font packed for the
web, as WOFF, is refused so too. The CSS of a page finds installed fonts alone.

## Known limits

- An `initial_letter` has no ruby and no emphasis mark beside it, and stands at
  the edge of the room also where the lines beside it are centred.
