# sigil-picture

A drawing recorded as a value, and the executors that turn one into
pixels.

A **`Picture`** is a list of operations (`Op`): fills, strokes, glyph
runs, images, surfaces, and layers pushed and popped. It has no size and
no resolution. It compares with `==`, and `transcript()` prints it as text a
person can read and a test can compare. Everything that draws ends as a
picture: a graphics' strokes, a typeset paragraph, a painted page.

Geometry and brushes are `kurbo`'s and `peniko`'s, re-exported, so a
caller spells one vocabulary. A `Layer` groups what is drawn inside it
and composites the group as one: clipped, faded, blended, or under a
`Filter` (a Gaussian blur or a drop shadow). Its clip is filled by the
non-zero rule, and a layer the picture leaves open is closed at its end.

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
  share one submission in the order they were encoded. What a small
  target costs to draw does not depend on how large a picture was drawn
  before it: small targets have a renderer of their own. `gpu::Headless`
  owns a device for tests and tools.

The device leaves out what cannot reach its target: an operation whose
ink bounds miss the target is not drawn, nor a layer whose ink bounds
miss it, with everything in it. Nothing left out could have changed a
pixel, so the pixels are those of drawing everything. The CPU executor
draws every operation: it is the reference what the device leaves out is
held to.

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
  the run's position on the font's axes;
- a blurred rectangle grows by as far as its blur is painted, and is cut
  by the outline that confines it;
- a layer reaches as far as what it holds, grown by its blur or shadow as
  far as the executors carry them and cut by its clip; one that replaces
  what lies beneath it where it holds nothing (copy, clear, source-in
  and the like) reaches its whole clip.

Each operation's rectangle is worked out in the layers it stands in, the
first time anything asks, and kept with the picture until it changes, so
asking again costs nothing. A recording appended to a picture, neither
turned nor skewed, brings its rectangles with it when they are known,
and they are worked out for it the second time it is appended: the
device then passes over one that misses its target by a single test, and
tests the operations of one that does not by the rectangles they had,
placed as the recording is, with none worked out again however many
pictures it is appended to. `ink_bounds()` still answers from every
operation. Each kind of operation, filter and
composition is named where the rectangles are worked out, so one added
without an answer does not compile.

`Picture::reads_beneath()` says whether drawing the picture over
something reads what lies beneath it otherwise than by laying the
picture over it: whether a layer outside every other blends or
composites otherwise than normally; a layer inside another blends only
with what that one holds. `Picture::filtered()` says whether a layer of
it is blurred or casts a shadow, which is worked out on the pixels of the
target the layer is drawn on. A picture that does neither can be drawn
alone into a texture covering its ink bounds, and the texture laid where
the picture would have been drawn, its pixels on the frame's pixels, with
the same pixels but for the rounding of the texture's own.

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

## Images

An **`Image`** is straight sRGB RGBA8 with a stable `id()`, made from
pixels or PNG bytes. `downgrade()` gives a `WeakImage`, which holds the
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

- The filters are blur and drop shadow. Other effects belong to the
  compositor, which works on finished textures.
- A glyph run the rasteriser cannot draw is skipped and reported once.
- Ink bounds have infinite sides for a run in a font with colour or
  bitmap glyphs, whose extent is not read from outlines, and for a layer
  that replaces what lies beneath it with no clip. The device draws
  those whatever its target.
