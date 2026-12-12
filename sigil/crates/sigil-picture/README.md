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
`Filter` (a Gaussian blur or a drop shadow).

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
  share one submission in the order they were encoded. `gpu::Headless`
  owns a device for tests and tools.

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
name them after the picture was recorded.

Only the device executor draws one: `gpu::Rasteriser::draw` takes the
textures by name, premultiplied and sRGB encoded, on its own device, and
refuses a picture that names one it was not handed. `cpu::render` refuses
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
- A surface is an operation, not a paint: it fills its rectangle, and a
  shape or a text is filled with one by clipping to it.
