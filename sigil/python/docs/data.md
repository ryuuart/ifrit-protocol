## Data in and out: `sigil.io`

IO is Python's. `sigil.io.image(source)` takes a path, the bytes of a
picture, a Pillow image or an array; `to_array` and `to_pil` go the other
way. An array of one number a pixel is grey, or with
`colors=("black", "gold")` the colours a gradient between them has.
`sigil.io.save(image, path, quality=)` writes the format the path's name
ends in, and `sigil.io.encode(image, "webp", quality=0.24)` answers the
bytes. PNG is written here, and every other format by Pillow, one of the two
packages of the extra `io`; where it is not installed the refusal says how to
install it. `"jpg"` names JPEG as `"jpeg"` does, and a
format may also be named as a web page's canvas names it, `"image/png"`,
`"image/jpeg"` or `"image/webp"`. A quality is from 0, the smallest, to 1;
WebP at 1 keeps every pixel, the colour under a transparent one too, and
JPEG holds no alpha, so what shows through is black.

**A relative path starts from the sketch's own file.** `sigil.io.image("photo/harbour.jpeg")`
is looked for in the folder the sketch's file is in, wherever the sketch was
started from, and where there is none, from the working folder. The same holds
for `sigil.elements.image`, `sigil.solids.read`, `sigil.video.Video` and
`sigil.page.Page.from_html`, at the top of the file and in all that the sketch
runs. Python's own `open` knows nothing of it. A file is read in the call that
asks for it, once however many do, a save of the sketch in between included, and
again by a call made after it has changed on disk. The pictures and the meshes
asked for last are kept so, up to 256 MB of pixels and half a million points.

A drawing is turned into an image by
`sigil.render_cpu(graphics.finish(), width, height, pixel_ratio)`, whose
`pattern()` then repeats it as a paint.

`sigil.io.difference(reference, candidate)` compares two pictures of one
size, each anything `image` reads: how many pixels are `differing`, by how
much at the `widest`, from 0 to 255, and the `x` and `y` of the widest, or
`None` where none differ. `tolerance=` passes over what is closer than that,
and `channels="a"` looks at the alpha alone. Tables, audio, network data and anything else are
loaded with whatever Python library reads them and reach a sketch as
numbers.

