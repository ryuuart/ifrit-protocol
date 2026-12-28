# sigil-picture

A drawing recorded as a value, and the executors that turn one into
pixels.

A **`Picture`** is a list of operations (`Op`): fills, strokes, glyph
runs, images, surfaces, and layers pushed and popped. It has no size and
no resolution. It compares with `==`, and `transcript()` prints it as text a
person can read and a test can compare. The line of a glyph run says
`coords` and where on each axis its variable face stands, from -1 to 1,
where that is not the face's default, so two weights or two optical sizes
read apart. Everything that draws ends as a picture: a graphics' strokes, a
typeset paragraph, a painted page.

`append` records another picture inside this one, under a transform, by
reference: the operations are shared, so appending costs the same whatever
the other picture holds, and so does letting go of what it was appended to.
Each reading places an operation by the transform of every picture it is
in, one after another, so pictures are held one in another 64 deep and no
deeper: a picture that deep is written out, each operation where it stands,
the first time it is appended, and what it was written out to is shared
like any other. A drawing that is given the one before it in every frame
is so copied once in 64 frames.
What a picture is does not depend on any of this. `ops()`, `len()`, `==`,
`transcript()` and every pixel are those of the picture with everything it
holds written out in place, to any depth; two pictures that hold the same
one in the same place are found equal there without reading it. A picture
drawn into while another shares its operations copies them first, so what
was appended stays as it was, and so do both when a surface in one is
renamed or its paints are laid otherwise. A picture and its copy share
their operations the same way.

What a reader asks of the operations is worked out the first time it is
asked and kept with them, for every picture that holds them, until they
change: where each can leave ink, which surfaces they name, how many glyphs
there are and what their layers do.

Geometry and brushes are `kurbo`'s and `peniko`'s, re-exported, so a
caller spells one vocabulary. A `Layer` groups what is drawn inside it
and composites the group as one: clipped, faded, blended, or under a
`Filter` (a Gaussian blur or a drop shadow). Its clip is filled by its
`clip_rule`, which is non-zero unless it is told, and a layer the picture
leaves open is closed at its end.

The paint of a fill, a stroke or a glyph run is laid in the coordinates its
`paint_transform` states, and `Picture::lay_paints` lays the paints of many
operations in those of one place, whatever transform each is drawn under, so
that one gradient runs through every letter of a text. A glyph run may
`embolden` its glyphs, each filled as far outside its outline as the run
says on every side, corners kept: `GlyphRun::emboldened` is the outline of
one so, the one both executors draw. A glyph run also says
whether it is `antialias`ed. One that is not is made of whole pixels of the
target, each that a letter covers by half or by a little less, so that an
edge which halves its pixels paints them wherever on a target it stands; a
glyph that is a picture is drawn as it is either way.

## Executors

Both replay the same picture through one routine, so they agree on what
an operation means.

- **`cpu::render`** runs anywhere. `Precision::Reference` is scalar float
  arithmetic on one thread: the same pixels on every machine, and the
  route a picture is rendered by when its pixels will be compared.
  `Precision::Fast` uses the machine's vector instructions and cores and
  can differ in the last bit of an antialiased edge.
- **`gpu::Rasteriser`** (feature `gpu`) draws into a texture view on a
  wgpu device the caller owns, encoding into the caller's command
  encoder, so several pictures and whatever else the caller records
  share one submission in the order they were encoded. A device takes only
  so many passes at once, and a layer that blends, as each mark does that
  overlaps another in a call with a blend, takes several: a picture of more
  is drawn in several goes, each over the pixels of the one before, and what
  the encoder holds is submitted as it goes, in its order, with another
  encoder put in its place. A layer cannot be handed over in its middle, so
  one that would take too many by itself shows a texture that what it holds
  was drawn into first, as a picture is, and has the pixels it would have
  had. The encoder is
  submitted after a picture is refused too, since what was recorded into
  it before may be kept for the draws after. What a light picture costs
  to draw, one whose edges are short whatever pixels it covers, does not
  depend on how heavy a picture was drawn before it: light pictures have a
  renderer of their own. `gpu::Headless` owns a device for tests and
  tools.

The device leaves out what cannot reach its target: an operation whose
ink bounds miss the target is not drawn, nor a layer whose ink bounds
miss it, with everything in it. Nothing left out could have changed a
pixel, so the pixels are those of drawing everything. The CPU executor
draws every operation: it is the reference what the device leaves out is
held to.

A filtered layer is drawn on a texture larger than its target by as far
as its filter reaches. Where that is larger than the device's largest
texture, the target is drawn in pieces, each on a texture of its own, and
the pieces laid beside one another.

Either executor draws a **part** of what a picture is drawn on, a
`sigil_core::Part` (`Options::part`, and an argument of `Rasteriser::draw`),
with the pixels the whole has there and nothing beside it drawn. So a small
part can be drawn at a scale at which the whole would be larger than a
surface can be. A picture with a filter is drawn whole and the part cut from
it, since a layer that a target's edge cuts has another blur along that
edge; only where the whole is too large is it drawn from a little before the
part, and what a filter carries across the part's edges can then differ.

A glyph run draws each glyph from the first of these its font holds of
it, on either executor: layers painted in the font's colours (`COLR`,
version 0 or 1), a picture kept as a PNG (`sbix`, `CBDT`), from the size
nearest the one it is drawn at, and its outline. A picture in any other
form, one that cannot be read and a glyph given as an SVG document are
passed over for the outline. The device draws a picture as an image,
decoded and uploaded once however many runs show it.

## Ink bounds

`Picture::ink_bounds()` answers a rectangle in the picture's units
outside which drawing the picture changes no pixel, at any scale, on
either executor, or `None` when it changes none. It is never smaller than
the ink and may be larger:

- a fill, an image and a surface answer the box of their points under
  their transform, control points included;
- a stroke grows that by half its width, as far as a miter join or a
  square cap carries it;
- a glyph run answers its font's outlines at its size: the box the font
  states around its default instance, or each glyph's outline read at
  the run's position on the font's axes, grown where the run is emboldened
  by as far as a corner may go; a glyph the font keeps pictures
  of reaches as far as the largest of them, and one painted in layers as
  far as the box the font confines them to;
- a blurred rectangle grows by as far as its blur is painted, and is cut
  by the outline that confines it;
- a layer reaches as far as what it holds, grown by its blur or shadow as
  far as the executors carry them and cut by its clip; one that replaces
  what lies beneath it where it holds nothing (copy, clear, source-in
  and the like) reaches its whole clip.

Each operation's rectangle is worked out in the layers it stands in, the
first time anything asks, and kept with the operations until they change.
A picture that is held in another keeps its own in its own units, and
answers in the other with the one around them all: the device passes over
one that misses its target by a single test, and tests what is in one that
does not by the rectangles it keeps, with the target laid in its units,
however many pictures hold it and wherever. A blur or a shadow works along
the target's axes, so in a picture that is held turned or skewed what stands
in a filtered layer is drawn wherever it lies, unless the picture misses the
target whole. `ink_bounds()` answers from every operation, each under the
transform it is drawn by, since the box round a box that was turned is
larger than the one round what turned in it. Each kind of operation, filter
and composition is named where the rectangles are worked out, so one added
without an answer does not compile.

`Picture::alone(scale)` answers what the picture drawn alone into a
texture is, the texture laid where the picture would have been drawn, its
pixels on the frame's pixels: the whole pixels it `covers`, what its
`corner` is a multiple of on the frame, and what drawing the picture
`cost`s the device, so whoever weighs a texture against drawing the
picture can. The two have the same pixels but for the rounding of the
texture's own. A blur or a shadow works on the pixels of its layer in
groups of four counted from its target's corner, so a picture that holds
one starts on a multiple of four pixels, and any other on any; a layer the
frame's edge cuts through has more of itself in the texture than in the
frame, and its blur differs along that edge. The cost is counted in glyphs
of text, which most of what a picture that holds text costs goes to: an
operation costs as part of one, and more the more pixels it covers.

It answers `None` for a picture a texture cannot stand for: one that reads
what lies beneath it otherwise than by being laid over it, which a layer
outside every other that blends or composites otherwise than normally does
(a layer inside another blends only with what that one holds); one that
holds a blur or a shadow and a layer that mixes its colours with those
beneath, which magnifies what the blur differs by; one that shows a
surface; and one whose ink has no bounds.

## Surfaces

`Op::Surface` shows something the picture does not hold: the texture its
executor is handed under a name, laid over a rectangle the operation
states in units, under the transform and the layers it stands in like
any other operation. The picture says where and how large; how many
pixels the texture has is for whoever makes it to say.

`Paint::Surface` is the same texture as a paint: a fill, a stroke or a
run of glyphs painted with it shows the texture laid from the origin of
what is painted over the size the paint states, and carried on past
that by its edge, so a shape is a window onto it.

`surfaces()` lists the names a picture shows or paints with and
`rename_surfaces` changes them, so the one that assembles a frame can
name them after the picture was recorded. `with_surfaces` answers the
picture with each surface it shows that a given picture stands for drawn
from that picture in its place: under the surface's transform and
opacity, whole, so a surface that was a picture drawn into a texture can
be drawn as that picture where no texture can stand for it.

Only the device executor draws one: `gpu::Rasteriser::draw` asks for each
by name and is answered the texture it is in, premultiplied and sRGB
encoded, on its own device, and the rectangle of that texture's pixels
that are the surface, which is all of it or lies beside others. It
refuses a picture that names one it was not handed. Every surface of one
texture that is shown on whole pixels is drawn together, for about what a
filled rectangle costs, where a texture for each is one more change of
what the device samples. `surfaces_on_whole_pixels(scale)` lists those a
picture shows only so, with the same pixels as from a texture of their
own; shown otherwise, one that lies beside others is kept from sampling
them, at the price of a rounding of its own. `cpu::render` refuses
any picture that shows a surface or paints with one.

## Instances

`Op::Instances` is one mark drawn at many places: an `Instances` holds the
operations of the mark once and a transform for each place, and may hold a
colour for each, for what the mark fills, what it strokes or both. It
draws what the mark's operations would under each place's transform in
turn, so its pixels are those of the marks drawn one by one, in one
operation whatever their number. `with_blend` has each mark meet what is
beneath it, those before it among that, as a layer of that blend round it
alone would; marks that share no pixel are laid down together, so a scatter
of them takes a few layers and not one each. A blend that changes what is
beneath where the mark is not is refused. `with_opacities` fades the images a mark
shows, place by place, `with_tints` multiplies all that a mark paints by a colour, and
`with_even_strokes` has a place move a stroke's
outline and leave its width as it is, which is how lines of any length
are one mark. The lists are shared by every copy of the operation. A mark that
holds pictures appended to it has them written out, once. A mark may be filled or stroked with a
surface, which stays where the whole operation is placed, so that each mark
is a window onto the one texture. It holds no layer and shows no surface as
an operation of its own, which `Instances::new` refuses, and a device leaves
out the places its target does not show.

## Outlines

What reads an outline rather than draws it is here too, so whoever holds
one asks the same questions of it: `subpaths` takes it apart, `is_closed`
says whether every subpath is, `points` answers the corners of the
straight lines that stand for its curves within a tolerance, `length` its
length, `sample` the place a distance along it and the heading there,
`contains` whether a point is in the area it fills by either rule, as the
executors fill it beside a curve that loops or turns back too, and
`nearest` the place on it nearest a point and how far along that is.
`segment_length` and `segment_parameter` measure one segment: how long it is,
and the parameter of the place a distance along it, for a curve that goes back
along its own line or stands in one place too.
A segment that goes nowhere has no heading of its own, and the heading is
that of the nearest that does; `heading` answers the same for one segment
where a control point lies on its end. At a corner `sample` answers the
heading of one of the two segments that meet there. `points` says no point of a closed
subpath twice, though rounding part its end from its beginning; `joined`
moves such an end onto the beginning, and `ellipse` is an ellipse closed so.

`sweep` makes a gradient round a point from any angle to any other, either
way round, which the executors do not draw from the two angles as they are:
one that starts before nought, ends past a whole turn or runs backwards is
written as a whole turn that they do.

## Images

`Op::Image` shows an image or the part of it inside a `source`, a
rectangle in its pixels: no pixel from beside the part is mixed into its
edges, and what of the rectangle lies outside the image shows nothing.
`Paint::Image` lays one as a paint that carries its edge on, repeats or
reflects. Either samples it per its `quality`: `ImageQuality::Low` is the
nearest pixel, and anything better a mix of those beside. The device
uploads an image once however many parts of it are shown. One with a side
longer than the device's largest texture it uploads as the part that is
shown, and where that is no smaller the image is left out and the reporter
told.

An **`Image`** is straight sRGB RGBA8 with a stable `id()`, made from
pixels or PNG bytes, a pixel at least on each side. `downgrade()` gives a `WeakImage`, which holds the
image without its pixels and tells whether any copy is left: the device
rasteriser keeps what it uploaded from an image only while one is, and
for a while after the last draw that showed it. `compare` measures how far two images are apart,
separating antialiased edges from interiors, which is what lets a device
frame be checked against a reference within a stated tolerance.

## Boundary

A picture knows nothing of where its operations came from. Text shaping
is `sigil-text`'s, layout is `sigil-page`'s, and what an author's graphics
looks like is Python's. Decoding beyond PNG is the caller's: Python's
image libraries hand pixels in.

## Known limits

- A line whose `dashes` have a length of 0 and round caps, the dots of SVG, leaves some of them out where it bends: round a circle with a
  radius of 80 and a gap of 10, a quarter of them. Each was meant to be a dot. A test should assert that there are as many as with
  dashes a hundredth long. Until then write that.
- A layer that only clips is composited as a group all the same, so a blend
  inside it meets what the layer holds and not what lies beneath it.
- A drop shadow is several levels of 255 off in the last column of its target
  where what casts it reaches that far, on either executor. Under a shadow 3
  across and 2 down with a deviation of 1, a rectangle 120 by 20 on a target
  120 wide casts one that is lighter in the last column than the same on a
  wider target. A target was meant only to cut what is drawn. A test should
  assert that the two are the same to a level.
- The filters are blur and drop shadow. Other effects belong to the
  compositor, which works on finished textures.
- A glyph run the rasteriser cannot draw is skipped and reported once,
  and so is one larger than ten million pixels to the em and one in a
  font that cannot be read or has no `head` table to say its measures.
- A gradient that carries its end colours on, with two stops at one end of
  it, shows the inner of the two beyond that end where it is evidently
  meant to show the outer: with `(0, red)`, `(1, lime)` and `(1, blue)`
  from x = 10 to x = 20, all past 20 is lime and should be blue, and two
  stops at 0 do the like before 10. A test should assert the outer colour a
  little beyond either end, on both executors. Until then stand the inner
  stop a little within the end, as at 0.9999.
- Two stops of a gradient at one place, and the seam where one repeats, are an edge of whole pixels,
  a staircase wherever it is not upright or level, on either executor. The edge was meant to be as
  smooth as that of a shape, each pixel the mean of what lies in it. A test should assert that a gradient at 60 degrees from
  black to white with both stops in the middle shows greys along that line. Until then stand the two stops
  the width of a pixel apart.
- `cpu::render` panics, inside the renderer it stands on, on what is painted
  with an image that repeats under a transform that all but flattens it: a
  rectangle 50 by 60 under `[1, 1, 1, 1 + 1e-9, 30, 0]` asks for a pixel the
  image does not have. It was evidently meant to be drawn as the sliver it
  is, as it is with an image that reflects or carries its edge on. A test
  should assert that it is drawn, at both precisions.
- A picture that holds the same ones so often that it stands for more than
  262,144 operations, and for over four times what it lists, is not written
  out when it is appended, since that could take more memory than there is.
  One appended to the next beyond that is held as deep as it is made, and
  each operation read is placed by every picture it is in.
- How much a picture hands the device, which chooses the renderer for light
  ones, is added up from every operation until it is too much, those of
  pictures it holds and those off the target too.
- A sweep that repeats or reflects is handed to the executors as it is
  given, so one that runs backwards shows its first colour alone.
- A surface is at most 65,408 pixels a side on the CPU, and as large as
  the device's largest texture on the device. A larger one is refused.
- A blur whose deviation is more than 2,048 pixels of the target is drawn
  as one of 2,048, and reported once. Filtered layers inside one another
  may reach 14,336 pixels past the target between them, or less where the
  surface leaves the executor less: what the outer layers leave is what
  an inner blur is held to. A shadow cast further than that is cast as
  far as is left, off the target either way. A deviation below nought or
  not a number is none, and a filter under a transform that is not made
  of finite numbers is left out.
- A dash pattern that holds a length below nought, or that comes to more
  than a million dashes and gaps along its outline, is refused by
  `check_dashes`; a stroke recorded with one all the same is left out and
  reported once.
- A line that ends where it starts, and so a dash of no length, is left out
  with its caps, on either executor. Of dashes of `[0, 8]` with round caps
  hardly any is drawn along a level or an upright line, and along a slanted
  one or a curve only those are whose two ends rounding has set apart. Each
  was meant to be drawn as its caps alone, a dot where they are round and a
  square where they are square, as SVG has it. A test should assert that a
  level, an upright and a slanted line 240 long with dashes of `[0, 8]` show
  as many dots as with `[0.001, 8]`, on both executors, under either cap.
  Until then state a dash of 0.001 in the place of nought, as
  `sigil.elements` does for the `stroke_dasharray` of an element.
- A curve that runs more than a thousand million pixels from the target
  is drawn as it is within seventy thousand pixels of the target and as
  straight lines beyond, which no pixel of the target shows. A stroke with a
  coordinate, a width or a transform that is not a finite number is left
  out, and so is an outline or a stroke that comes to more than about a
  hundred million straight lines; each is reported once.
- Many soft marks in one operation are refused by the device, whatever the
  size of the target: one stroke of a brush with a soft tip, 580 units long,
  is drawn of 39,000 dabs and not of 65,000, and how many it may have
  varies with where it lies. The error is that a part of the picture needs
  more than the device's largest texture, which names neither the operation nor
  how many marks it has. It was meant to be drawn, in as many goes as it
  takes, since the same dabs in ten strokes are. A test should assert that
  100,000 dabs of one stroke are the picture that they are in ten. Until then
  lay the stroke in several, set its dabs farther apart, or give it a tip with
  a hard edge, which is drawn at any of these numbers.
- Strokes of many small soft marks are refused by the device together where each by itself is drawn: three of
  `sigil.brush.charcoal`, 560 units long and of eleven thousand dabs each, in one frame, with the error told above, where two are drawn. They
  are refused in layers of their own and in pictures laid over one another as well. They were meant to be drawn in as many goes as it takes. A test should
  assert that ten of them are the picture of each laid over the last. Until then make each stroke or two a texture of
  its own, as a step of a composition is.
- The device mixes one coat after another in steps of 255, so a colour laid in many thin ones comes to another: `(51, 128, 230)`
  painted over itself until nothing beneath it shows is `(63, 134, 233)` on the device in coats of 0.07 and
  `(127, 255, 255)` in coats of 0.004, where the CPU comes to within a few levels of the colour. It was meant to come to that
  colour. A test should assert that it does, to two levels, on both executors and at either strength. Until then lay fewer and
  stronger coats, or lay them at full strength in a layer with an `opacity`.
- `ColorDodge` of a source that covers next to nothing turns a channel over on the device: `(255, 178, 102)` at an alpha of 7 of
  255 on white is `(0, 255, 255)`, while at the alphas beside it, and on the CPU, it is white. White was meant to stay so. A test should assert it at
  every alpha, on both executors. Until then cut off what is that faint, or lay it as light that adds.
- `ellipse` begins at the end of its longer radius: `(10, 0)` for one of 10 by 9, and `(0, 10)` for one of 9 by 10. So dashes, a text along it and
  what is drawn little by little set out a quarter further round as it grows taller than it is wide. It was meant to begin at the
  right, as a circle does. A test should assert that the first point of each is at the right. Until then
  scale a circle.
- Ink bounds have infinite sides for a run that shows a glyph painted in
  layers the font states no box for, or in a font that cannot be read,
  and for a layer that replaces what lies beneath it with no clip. The
  device draws those whatever its target.
