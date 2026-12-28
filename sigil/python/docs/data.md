# Data in and out: `sigil.io`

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

## Known limits

- `sigil.io.image` of a Pillow image takes its numbers as an array and does not ask its `mode`, so one with a palette, `"P"`, comes
  out in the numbers of its colours as greys, one in `"CMYK"` as if the four were red, green, blue and an alpha, and one in `"LA"` is
  refused as an array of a wrong shape. The same picture given as a file is right. It was meant to be the picture that Pillow shows. A
  test should assert that `io.image(picture.convert(mode))` has the colours of `picture.convert(mode).convert("RGBA")` for each of the
  three. Until then give `picture.convert("RGBA")`.
- `sigil.io.image` of a TIFF with 16 bits a value is white from 255 on, and of one in fractions black, where a PNG of 16 bits is scaled.
  Both were meant to be. A test should assert that a TIFF whose pixels are 40000 is a grey of 156, as the PNG is, and that one of 0.5
  is a grey of 128. Until then read it with Pillow into an array and divide that by 65535.0.
- `sigil.io.image` of an array of whole numbers wider than a byte keeps the low byte of each and
  says nothing, so a `uint16` of 40000 is 64. It was meant to be scaled to the 256 levels, or
  refused. A test should assert that a white of 65535 is white, or that a `TypeError` names what
  to write. Until then divide by 65535.0.
- `sigil.io.image` of an array of yes and no is black all over, since `True` is taken for a level of 1 out of 255. It was meant to be
  white where it is `True`, or refused. A test should assert the one or the other. Until then write `mask * 1.0`.
- `sigil.io.image` leaves a photograph lying as the camera held it: a `.jpg` that is to be shown turned, by its EXIF orientation, comes
  as its pixels are kept, and nothing says so. It was meant to stand as a browser shows it. A test should assert that a picture 8 wide
  and 4 tall with an orientation of 6 is an image 4 wide and 8 tall. Until then give `PIL.ImageOps.exif_transpose(picture)`.
- `sigil.io.save` and `sigil.io.encode` of an array raise an `AttributeError` about `to_png`, though `io.difference` and `io.image` take
  one. They were meant to take what `image` reads, or to say that they take an `Image`. A test should assert the one or the other.
  Until then write `io.save(io.image(array), path)`.
- `sigil.io.difference` makes a picture of each side before it compares them, so two arrays of light, one of 4.0 and one of 2.0, are both
  white and nothing differs, with no word of it. It was meant to be told that they are past what a picture holds. A test should assert
  that fractions above 1 are refused or warned of by name. Until then compare arrays with NumPy.
