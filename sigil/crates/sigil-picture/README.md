# sigil-picture

A drawing recorded as a value, and the executors that turn one into
pixels.

A **`Picture`** is a list of operations (`Op`): fills, strokes, glyph
runs, images, and layers pushed and popped. It has no size and no
resolution. It compares with `==`, and `transcript()` prints it as text a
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
  encoder. `gpu::Headless` owns a device for tests and tools.

## Images

An **`Image`** is straight sRGB RGBA8 with a stable `id()`, made from
pixels or PNG bytes. `compare` measures how far two images are apart,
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
