# Composition: `sigil.compositor`

A composition is a value that says how what the makers made becomes the
frame. `draw` returns one, built from the makers themselves:

```python
from sigil.compositor import layer, previous, shader, solid, stack

    def draw(self):
        head = self.context.canvas
        head.circle(320, 180, 11)
        return stack(solid("#0b0e14"), layer(previous(), opacity=0.93),
                     layer(head, blur=14, blend_mode="plus-lighter"), head)
```

A graphics, a page or a tree in a composition is drawn from the
composition's top left corner in its own units, and a world and an image
are stretched over the whole of it. `solid(color)` fills all of it, `stack(...)` layers
makers, nodes and images bottom to top,
`layer(drawing, opacity=, blend_mode=, transform=, blur=)` places one,
its `opacity` held to 0 to 1 and its `blur` a finite number of 0 or more,
`node.blurred(std_deviation)` blurs a node, `node.faded(amount, toward)`
moves it that much of the way to a colour, or to nothing, `previous()` is
the last finished frame, and `shader(wgsl, *inputs, **uniforms)` runs a WGSL
`fn shade(uv: vec2<f32>) -> vec4<f32>` over its inputs (`input0`,
`input1`, read with `sample(input0, uv)`) and uniforms (`params.name`).

A uniform is a number, two to four numbers, or a colour as CSS text, which
reaches the program premultiplied. **A list of such rows is an array**,
however many there are:

```python
FIELD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    var pull = 0.0;
    for (var index = 0u; index < params.balls_count; index++) {
        let ball = params.balls[index];
        pull += ball.z * ball.z / max(1.0, dot(at - ball.xy, at - ball.xy));
    }
    return mix(params.inks[0], params.inks[1], smoothstep(0.9, 1.1, pull));
}
"""
field = shader(FIELD, size=(640, 360), balls=[(200, 180, 60), (420, 160, 90)], inks=["#0b0e14", "#7fd1b0"])
```

`params.balls[index]` is a `vec4<f32>` whatever a row holds, with zeros
after the numbers given, and `params.balls_count` is a `u32`. A list may
change its length from frame to frame: the array has room for more than the
rows given, so a program goes by the count. The rows of a
list are alike, a list may be empty, and a NumPy array of rows is one. A
plain run of two to four numbers is one value and no list, so a list of
single numbers is written `[(0.2,), (0.5,)]` and read with `.x`. A list is
no longer than a device's uniform buffer, which holds how many there are and
every other uniform too: where it is the usual 64 KiB, 4095 rows and nothing
else, or 3839 beside others.

A program that the device refuses is told of by its own line: `:2:4` in the
message is the fourth letter of the second line of the text given to `shader`.

**A program calls `chance` and `noise` without writing them**:

```python
PAPER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let tooth = noise(p * 0.8) - 0.5;
    let stain = smoothstep(0.55, 0.75, 0.7 * noise(p / 90.0) + 0.3 * noise(p / 37.0 + 5.0));
    let fleck = step(0.997, chance(floor(p / 2.0)));
    let color = params.paper.rgb * (1.0 + 0.06 * tooth - 0.08 * stain - 0.3 * fleck);
    return vec4<f32>(color, 1.0);
}
"""
paper = shader(PAPER, size=(640, 360), paper="#eae2d0")
```

| Function | What it answers, an `f32` for a place `at`, a `vec2<f32>` | From |
| --- | --- | --- |
| `chance(at)` | a number by chance, the same for the same place and unlike that of any beside it. The `floor` of a place gives one to each square, and `chance(cell + 17.0)` is a second number for the same one | 0 up to but not 1 |
| `noise(at)` | `chance` at whole places and a smooth way between them, so `noise(p / 40.0)` rises and falls over about 40 units. A finer one added at less strength gives it parts, as `stain` has | 0 to 1 |

Both stay about 0.5. The same place has the same `chance` on every device;
`noise` may differ there in its last bits, and so may a place
that a program works out by a sine or a division. A function that a program
writes under one of these names is its own, whatever it takes. `noise` is laid
over the program's own `chance` where it writes one, which then takes a
`vec2<f32>` and answers an `f32`; one that does not is refused with which of the
two to name otherwise. A program that calls neither is compiled
as it is written. A seed is a place far off: `noise(p / 40.0 + params.seed * 97.0)`.

A uniform is a value and refuses a signal. An element's shader that follows one
is a computed that reads it, made again when it is another:
`background=computed(lambda: shader(FIELD, size=(640, 360), balls=balls(), inks=INKS))`.

**An image is an input as a maker is**: `shader(LOOKUP, picture, photograph)`.
It is stretched over the whole that `uv` spans and keeps the pixels it has,
so `sample(input1, uv)` mixes those beside one another, and
`textureLoad(input1, vec2<i32>(column, row), 0)` reads one alone, of the
`textureDimensions(input1)` there are. A table longer than a uniform can be
goes in so, as `sigil.io.image` of an array. The pixels of an image reach the
program premultiplied, as a colour does, so an image that is a table keeps its
alpha at 255: a fourth number kept there scales the other three, and a 0
there loses them. An image laid otherwise, at its
own size or over and over, is `sigil.fills.tile` of it.

The blends `normal`, `plus-lighter`, `multiply` and `screen` are each as the
W3C compositing rules give it: the blend applies where a layer and what is
beneath it are both present, and each shows alone where the other is
not, so a layer over nothing is itself; `plus-lighter` sums
light and alpha alike. The others are a 2D canvas's compositing names,
`source-in`, `source-out`, `source-atop`, `destination-over`,
`destination-in`, `destination-out`, `destination-atop` and `xor`: a layer
that is `destination-out` erases what is beneath it, and one that is
`destination-in` leaves it only where the layer is. A layer meets what its
own stack holds and nothing else, so
`stack(photograph, layer(word, blend_mode="destination-in"))` is the
photograph in the shape of the word, to be laid over something as a layer of
another stack. A stack within a stack is composed apart and then
laid over what is beneath it, so its layers blend only with each other.
A composition draws the same on the device and in a still drawn without
one, whatever its layers enlarge: a graphics, a page or a tree in a layer
whose `transform` makes it larger is drawn at the size it is shown at. One
that a layer shrinks, or turns or moves by part of a pixel without enlarging
it, is a texture laid down so on the device, and its edges are softer there
than in the still.

A trail is the frame before, faded. `previous().faded(0.15, "#0c0e18")` over
`solid("#0c0e18")` arrives at the colour, every channel of it moving by a
level at least, where a layer of an `opacity` or a thin wash stops a few
levels short and leaves a ghost. The amount is of each frame, however long
a frame is.

A layer is a value: `dataclasses.replace(layer, transform=...)` is it with
one thing changed, and a dictionary of layers by name is a stack whose
parts can be reached, `stack(*layers.values())`.

Painted, each maker in a composition is a surface under a name (`canvas`
for the lent canvas, else its kind: `graphics`, `page 2`, `world`), which
is what a frame's transcript shows. **A name belongs to what made the
surface, for the whole run of frames**: a maker keeps the one it was
first given for as long as it lives, whatever else is shown beside it. Stacks of graphics, pages and solids
flatten into one picture and need no device. A blur, a shader, a world or
`previous()` does. A composition that reads `previous()`, returned from
`draw` or shown inside a graphics, a tree or a world, is drawn on the
device at every frame of `Session.run_to`, at the pixel ratio the still is
asked for, so a still has its history.

## A composition in a drawing

A composition returned from `draw` is the frame. Given to a drawing, it
is made at the size the drawing gives it and drawn there like an image,
under the drawing's transform, layers and clips:

```python
from sigil.compositor import shader

    def draw(self):
        canvas = self.context.canvas
        marble = shader(MARBLE, low="#12382f", high="#7fd1b0")
        with canvas.layer(clip=self.star):
            canvas.image(marble, 0, 0, 240, 240)          # shown in a rectangle, under a clip
        canvas.image(shader(BEVEL, self.badge), 250, 0, 240, 240)   # a filter over a drawing
```

**A composition is a paint too.** `fill` and `stroke` take one as they
take a colour or a gradient, and shapes, outlines and text are painted
with it:

```python
        canvas.fill(marble)
        canvas.circle(120, 130, 85)           # a shape filled with it
        canvas.rect(230, 50, 150, 160, 24)    # another window onto the same marble
        canvas.no_fill()
        canvas.stroke(marble)
        canvas.circle(500, 130, 75)           # an outline drawn with it
        canvas.no_stroke()
        canvas.fill(marble)
        canvas.text("PLAQUE", 40, 320)        # text set in it
```

As a paint it is made once, at the size of the graphics, and laid from
the pen's origin as a gradient is, so that every shape and every text is a
window onto the one composition. A maker given to `fill` paints as the
composition that shows it.

**As an element's `background` or `stroke`, a composition or a maker is made
at the size of the element's box**, its border with it, so the `uv`
of a program is `(0, 0)` in one corner of the box and `(1, 1)` in the
opposite one: `box(background=shader(MARBLE, low="#12382f", high="#7fd1b0"),
border_radius=12)`. `paint.fill` and `paint.stroke` lay one in the same way,
whatever shape they are given. As in any composition a graphics, a page or a
tree keeps its own units, from the corner of the box, and a world, or
an image in a `stack` or a `shader`, is stretched over the box. Past the box, where a `border_shape` reaches out of
it or a stroke lies outside it, a pattern of `sigil.fills` goes on, tiles as
far as they repeat, and so does a `stack` of patterns and solids, each for up
to half the size of the tree. Any other composition, a `grain` over a drawing
among them, carries the colours of the box's edge on there: a program of the
sketch's own that is to go on is given to an element as large as the shape. The other paints of an element, its border, its outline and the `color`
of a text, are laid as a pen's are: at the size of the tree, from the corner
of the box.

**A composition shown in a drawing is the same one from frame to frame
while its steps, its programs and what it reads stay**, whatever numbers
it is given, so one that reads `previous()` finds its own history and
not another's, and one whose uniforms move with the clock is still
itself. Two that are alike in that are told apart by the order they are
shown in; `composition.keyed(key)` gives each a name that stays when the
other is not shown:

```python
trail = shader(TRAIL, previous(), decay=0.93)
canvas.image(trail.keyed("left"), 0, 0, 200, 200)
canvas.image(trail.keyed("right"), 220, 0, 200, 200)
```

A history is of one size: a composition that reads `previous()` and is shown
at another size, in whole pixels, than the frame before begins anew, whatever
its key. A `background` or an `image` whose box changes its size so forgets
its trail, in every frame of a transition of `width`. Give the trail a box of
a stated size and let another cut it, or enlarge it by its `scale`:

```python
box(box(background=trail, width=640, height=120, flex_shrink=0),
    width=reached, height=120, overflow="hidden")
```

`frame.resolution` in the program is the pixels of the size it was given,
so a program written against it looks the same at any size and pixel
ratio; `frame.pixel_ratio` is the pixels a unit there, for a measure the
program means in units, and `frame.time` the frame's time. A program that does
not read `frame.time` does not move with the clock, and is made again
only when what it reads changes. A
maker inside is painted once a frame however many compositions read it,
and `shader(MASK, drawing, cover)` reads two. In an element tree a
`paint=` function or a `canvas` draws one with the same verb, and an
`image` element shows one over its room.

All of this happens on the graphics device: each maker's picture is
rasterised into a texture there, a composition a drawing shows is a
texture that drawing samples, the compositor makes them in the order
they read one another, and the finished frame stays there, a texture,
until its pixels are asked for. A frame with a composition in a drawing therefore
needs a device, and painted it is a surface named `composition`,
`composition 2` and so on, which the frame's transcript shows with its
size. `previous()` in one is that composition the frame before.

## Known limits

- A pattern or a shader that a drawing paints with is made on the graphics device as large
  as the whole drawing, however small the shape it fills, and all of those of one drawing
  are there at once. The boards that the scene of `sketches/borges_well.py` wears are painted
  with some sixty, so the first frame of it at its own `pixel_ratio` takes many gigabytes,
  which may be more than the machine has; eight frames later, when the scene has its copy of the
  boards, they are let go of. Each should be made no larger than what is painted with it.
  A test should assert that the textures made for the first frame of a drawing with
  thirty small squares, each filled with a `turbulence` of a seed of its own, have together no more
  pixels than the drawing and those squares. Until then give such a sketch a lower
  `--pixel-ratio`.
- What is refused is printed whole in the refusal, and a `Shader` is all of its program and every number of its uniforms in one line:
  `span("lost", color=shader(PROGRAM, points=places))` is told that it takes a colour, and then hundreds of characters
  of WGSL. It was meant to be named in short, as its `describe` begins, "shader of 12 lines". A test should assert that the message is no
  longer for a program of a hundred lines than for one of a single line. Until then read the message up to its first "not".
- A program that the device refuses fails the whole picture, though the element that shows it is in an `error_boundary`: the program is
  first read as it is drawn, when the part that made it has long answered. It was meant to be of that part. A test should assert that
  beside a box whose background is a program with a mistake in it, in a boundary, the rest is drawn, with the fallback in its place.
- `shader` refuses a uniform whose name is a word of WGSL, `target=`, `filter=` or `of=`, in the device's words and at a line that the
  library wrote, `wgsl:20:5`, which the text given to it does not have. And one named `frame` is taken without a word, though in the
  program `frame` is what is told of the pass. Both were meant to be refused as the call is made. A test should assert that each raises
  a `ValueError` that names the uniform before anything is drawn. Until then name it otherwise, `lens_target`.
- A composition that reads `previous()` keeps nothing as the `filter` of an element with no `background`: a trail
  through `filter=lambda drawing: stack(layer(previous(), opacity=0.9), drawing)` is the drawing alone. It was meant to be kept, as it
  is with a `background`, `"transparent"` among them. A test should assert that the two draw one picture. Until then state
  `background="transparent"`.
- A layer that is shrunk, or turned or moved by part of a pixel without being
  enlarged, has softer edges on the device than in a still drawn without one,
  which shows most in small letters. The two were meant to draw the same. A
  test should assert that a tree of text in `layer(tree,
  transform=Transform.translate(20.5, 3.5))` is within two levels of itself
  rendered both ways. Until then move such a layer by whole pixels.
- What a `layer` of `sigil.compositor` shows is cut to the size of the composition it
  is in before its `transform` moves or shrinks it. A drawing 320 wide in a composition
  160 wide, `layer(drawing, transform=Transform.scale(0.5))`, is so half of itself in the
  left half and nothing in the right. It was meant to be placed first and cut then, as a
  pen that is scaled and draws it does. A test should assert that the two are the same
  picture. Until then draw it with a pen that was moved: `pen.scale(0.5)`, then
  `pen.draw(drawing, 0, 0)`.
- An `image` of a maker that shows a composition is drawn in a layer of its
  own even where the maker stays within its size and blends with nothing
  beneath it. The pixels are the same, and the layer is work for nothing; it
  was meant to be there only where it changes them. A test should assert that
  the transcript of a tree that holds an `image` of such a graphics has no
  `layer` in it.
- A composition that reads `previous()` loses what it kept when it is shown
  at a new size, so a trail that is the `background` of a box whose `width` is
  under way never grows. It was meant to go on, the frame before stretched
  over the new size as a program reads any input. A test should assert that a
  program which adds a twentieth of red to the pixel it reads of `previous()`
  is as red after six frames in a box a unit wider in each as in one that
  stands still. Until then keep the size and cut or `scale` the box.
- A composition shown in a drawing is made at its size in units times
  the pixels a unit the drawing is rasterised at. A transform that enlarges the drawing enlarges those
  pixels with it.
- A world, an image and what a blur or a shader made have pixels of their
  own, or are made at the frame's, so a layer whose `transform` enlarges one
  enlarges its pixels. A graphics, a page and a tree are drawn at the size
  they are shown at.
- A uniform of a `shader` that is one of NumPy's numbers is refused, `numpy.float32(0.5)` and `numpy.int64(1)`, as is an item of an
  array of either, though `numpy.float64(0.5)` is taken. Any number was meant to be. A test should assert that the three draw what `0.5` and `1`
  do. Until then write `float(value)`.
