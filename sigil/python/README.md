# The `sigil` package

Sketches drawn, typeset, laid out, lit and composited from Python.

Everything an author writes with is in this package and is Python: a pen,
elements, scenes, compositions, motion, the sketch contract, the session
that runs one, live reload, the prompt, plates. Under it `sigil._native`
holds the Rust primitives, one thin class each. This file is the canon
for the package; every dotted `sigil.` name it spells is checked against
the package by `tests/test_readme.py`.

## A sketch

A sketch is a size, a few settings and a handful of hooks, every one
optional. Three ways to write one, all the same sketch underneath:

```python
from math import sin

from sigil import sketch

@sketch(size=(640, 360), background="#0e1013")
def hello(pen):                       # a function under @sketch is `draw`
    pen.no_stroke()
    pen.fill("#efb87e")
    pen.circle(320 + 200 * sin(pen.time), 180, 60)
```

```python
from sigil import page
from sigil.compose import column, h1, p

@page(size=(640, 360), background="#0e1013")
def hello(ctx):                       # a function under @page is `describe`
    return column(h1("Hello"), p(f"{ctx.time:.1f} seconds in"), padding=40, color="#ede9e0")
```

```python
from sigil import configure

configure(size=(640, 360), background="#0e1013")

def setup(ctx): ...                   # plain functions named like hooks
def update(ctx): ...
def draw(pen): ...
```

A class under `@sketch` has the hooks as methods and keeps its state on
`self`.

| Hook | What it does | The surface it makes |
| --- | --- | --- |
| `setup(ctx)` | runs once before the first frame, and again after a reload | |
| `update(ctx)` | runs once a frame before anything is drawn; state moves here | |
| `draw(pen)` | draws with a `sigil.draw.Pen` | `canvas` |
| `describe(ctx)` | returns a tree of `sigil.compose.Element`s, reconciled each frame | `page` |
| `world(ctx)` | returns a `sigil.world.Scene` | `world` |
| `compose(ctx)` | returns the `sigil.compositor.Node` that joins surfaces into the frame | |
| `pointer(ctx)` | runs when the pointer is pressed or let go | |
| `key(ctx, name, pressed)` | runs when a key goes down or comes up | |

Without `compose`, the frame is the background, then the world, the
canvas and the page, leaving out any surface the world wears.

`ctx` is a `sigil.session.Context`: `width`, `height`, `time`, `delta`,
`frame`, `pointer`, `keys`, and `ctx.pen()` for a pen on this frame's
clock, `ctx.asset(...)` for a path beside the sketch,
`ctx.surfaces[name] = picture` to add a surface of its own name.

Settings (`sigil.Settings`): `size`, `background`, `capture_at`,
`duration`, `fps`, `scale`, `stylesheet`, `name`, `tags`.

### Time

The clock is the caller's. Nothing reads the time of day, so the same
calls give the same frames on any machine. `Session.run_to(time)` steps
evenly at the sketch's `fps`, running the hooks as a live frame would, so
a still of a sketch whose state builds up does not depend on how fast a
machine is. A live host keeps time across reloads.

## Drawing: `sigil.draw`

A `Pen` records into a `Picture`. Lengths are units with y running down,
angles are radians, and state is a stack:

- paint: `fill`, `no_fill`, `stroke`, `no_stroke`, `stroke_weight`,
  `stroke_cap`, `stroke_join`, `dash`, `fill_rule`; a paint is a CSS
  colour, numbers, a `Gradient` or an `Image`
- transform: `translate`, `rotate`, `scale`, `apply`, `reset_transform`,
  `push`, `pop`, and `with pen.state():`
- shapes: `background`, `rect`, `square`, `circle`, `ellipse`, `line`,
  `point`, `triangle`, `quad`, `polygon`, `arc`, `bezier`, `path`, and
  `begin_shape` / `vertex` / `quadratic_vertex` / `bezier_vertex` /
  `end_shape`
- layers: `with pen.layer(opacity=, blend=, blur=, shadow=, clip=):`
  draws a group apart and composites it as one
- pictures and images: `image`, `draw`
- text: `text_font`, `text_size`, `text_style`, `text_align`, `text`,
  `text_layout`, `glyph` to place one glyph of a layout, `glyphs` to
  place many, and `text_along` to run text along a path. `text` draws a
  string, set there and then, or a layout already set, so text that does
  not change is set once and drawn every frame; `text_layout` sets text
  without drawing it, and the layout it returns says how wide the text
  is. The pen's verbs are the one way to draw text

`sigil.geometry.Transform` is a 2D transform as a value: `translate`,
`scale`, `rotate`, `skew`, `@` to combine, `inverse`, `apply`.

The values every module shares, `sigil.Path`, `sigil.Picture`,
`sigil.Gradient` and `sigil.Image`, are imported from the package
itself, not from the module that uses them.

## Text: `sigil.text`

`sigil.text.layout(text, width=..., align=..., spans=..., **style)` sets
text and returns a `Layout`: its `width`, `height`, `lines`, and
`glyphs`, each with a position, so text can be set once and drawn glyph
by glyph (`sketches/letters.py`). Style keywords are `family`, `size`,
`weight`, `italic`, `stretch`, `line_height`, `letter_spacing`,
`word_spacing`, `variations`, `features`, `color`, `underline`,
`strikethrough`.

A layout keeps what setting found, for an author to use:

- **Units.** Every `sigil.text.Glyph` carries its `cluster` and its
  `word`, counted from the start of the text, and `layout.words` and
  `layout.clusters` are the glyphs grouped by them. A word is a stretch
  with no white space in it; white space counts with the word before.
- **Placed glyphs.** A `sigil.text.Placed` is a glyph and the transform
  that puts it somewhere. `layout.rest(glyph)` is where the layout has
  it, and `pen.glyphs(layout, placed)` draws any list of them, so
  letters move without the text being set again.
- **Along a path.** `layout.along(path, start)` is the placement that
  runs the lines along a curve, and `pen.text_along(content, path)`
  draws it.
- **Outlines.** `layout.outline()` is every glyph as one `Path`, and
  `layout.outline(glyph)` one glyph about its own origin: something to
  stroke on little by little, to clip by, or to flow other text round.
- **Flows.** `flow=` sets the lines into something other than a column.
  A `sigil.text.Flow` is a column with shapes cut out of it
  (`Flow(width, height).exclude(path, margin)`), and text fills both
  sides of a shape that stands in the middle. Anything with a `width`
  and a `band(top, height)` is a flow too. `layout.overflow` is the
  character the flow ran out of room at.

- **Columns and linked frames.** `sigil.text.Flow.columns(count, width,
  height, gap)` is columns side by side, and
  `sigil.text.Flow.frames([(flow, x, y), ...])` is columns anywhere on
  the page. Text that reaches the foot of one goes on at the head of the
  next, in one layout whose lines are where the page has them. A shape
  excluded from linked columns is given in the page's coordinates.
- **Vertical text.** `writing_mode="vertical-rl"` sets columns that read
  downward and stack from the right, as Chinese and Japanese are set,
  and `"vertical-lr"` columns that stack from the left. Columns break at
  `height=`. Han characters and kana stand upright, Latin letters and
  digits lie on their side, and brackets and punctuation take the forms
  their face drew for a column. `layout.lines` are the columns, and
  everything else about a layout holds: glyphs, words, outlines, placed
  glyphs (`sketches/text_vertical.py`).
- **Hyphenation.** A soft hyphen (`"\u00ad"`) in the text is a place a
  word may break; a line that ends at one ends in a hyphen, inside its
  width. `sigil.text.hyphenate(text, language)` returns the text with the
  soft hyphens the language's rules give, `en-us` unless told otherwise.
  They are characters of the string it returns, so spans and positions
  count them.

- **Wrapping.** `wrap=` chooses where text set to a `width` breaks, by
  the names of CSS `text-wrap`: `"wrap"` fills each line, `"balance"`
  keeps that many lines and evens them, for a heading, and `"pretty"`
  leaves the least ragged edge and no word alone on the last line.

- **Paragraphs.** A line break in the text ends a paragraph. `indent=`
  starts the first line of every paragraph in from the edge, and with
  `hanging=True` every other line instead. `paragraph_spacing=` is the
  room between one paragraph and the next.
- **Clamping.** `max_lines=` is the most lines that are set;
  `layout.overflow` is then the character the unset text starts at.
  `ellipsis="…"` ends text that is not all set, for want of lines or
  because its flow ran out, with the end of what is set giving way until
  the ellipsis fits.

`sketches/text_flow.py` uses most of these.

`family` names a font installed on this machine, in a pen, a layout or a
page's CSS alike. `sigil.text.families()` lists the families the machine
has and `sigil.text.installed(name)` asks about one. A sketch never loads
a font file: a machine that must show a sketch's type has its fonts
installed.

## Pages: `sigil.compose`

A page is a tree of elements styled by CSS. An element is a function
call: `div(...)`, `p(...)`, `h1(...)`, `row(...)`, `column(...)` and the
other HTML tags. Children are positional; keyword arguments are CSS
declarations with underscores for hyphens, and a bare number is pixels
where the property takes a length:

```python
column(h2("Title", font_size=26), p("Body"), gap=14, padding=24, border_radius=16,
       background="linear-gradient(135deg, #356c69, #172b36)")
```

A value CSS does not accept is refused where it was written, naming the
element, the value and the property. `class_`, `id`, `key`, `attrs`,
`style` and `ref` are the element's own: a `sigil.compose.Ref` passed as
`ref` answers `bounds()` and `style(property)` after layout.

`describe` is called every frame and the page changes only where the tree
does. Children keep their identity by `key`, then by position, so CSS
transitions run across frames on the sketch's clock.

- `sigil.compose.canvas(draw, **style)` is an element a pen draws,
  sized by layout.
- `sigil.compose.image(image, **style)` shows an `Image`.
- `sigil.compose.html(markup)` takes a fragment of HTML as written.
- `sigil.compose.Page` is the document itself, for a page of another
  size than the frame: `Page(width, height).picture(tree, seconds)`
  returns its picture, and `bounds(selector)`, `style(selector, property)`
  and `count(selector)` ask it questions. `Page.from_html` reads markup.

On a described page a box's width includes its padding and border. A
page made from HTML keeps CSS's own rule.

A page is laid out by the page engine, a library built apart from the
package and not carried in its wheel. `sigil.has_page_engine()` says
whether it can be loaded. Without it, whatever makes a page (a
`describe` hook, `sigil.compose.Page`) raises `RuntimeError` with where
the engine was looked for and how to build it. It is looked for at the
file `SIGIL_PAGE_ENGINE` names, then beside the package's extension, then
where `cargo build --release` in `sigil/engines/blitz` puts it in a
checkout.

`sigil.kit` is a house look to reach for, not a requirement: a palette,
type scale and style sheet (`sigil.kit.PALETTE`, `sigil.kit.STYLESHEET`),
`sigil.kit.page` for a title, content and footer frame, and
`sigil.kit.three_point` for a light rig.

## Worlds: `sigil.world`

A scene is values: a camera, lights and objects. Units are the scene's
own, x right, y up, z toward the viewer; angles are radians.

```python
from sigil.world import scene, sheet, sphere, sun, facing

def world(ctx):
    return scene(
        sheet(6.4, 3.6, texture="page", rotate=(0, 0.4, 0), roughness=0.6),
        sphere(0.5, at=(2.2, -1.2, 1.0), color="#dd8844", metallic=0.9, roughness=0.2),
        sun((-0.4, -0.6, -1.0), illuminance=6000),
        facing(4.4),
    )
```

- shapes: `sheet`, `box`, `sphere`, `cylinder`, `torus`, `bent` (a
  sheet rolled about a vertical axis), `relief` (a sheet pushed toward
  the viewer by a function), `lathe` (a profile turned about y),
  `parametric` (a surface through a function of two parameters),
  `polyhedron`, `dodecahedron`, and `shape` over any `sigil.world.Mesh`
- placement, on every shape: `at`, `rotate` (three turns about x, y, z or
  a quaternion from `sigil.world.turn`), `scale`, `key`;
  `sigil.world.group` moves several objects as one body
- material, on every shape or as `sigil.world.material`: `color`,
  `texture`, `emissive`, `emissive_strength`, `emissive_texture`,
  `metallic`, `roughness`, `roughness_texture`, `metallic_texture`,
  `relief`, `relief_depth`, `relief_shoulder`, `unlit`, `double_sided`,
  `alpha`
- lights: `sun` (lux), `lamp` and `spot` (lumens); `shadows=True` casts
- cameras: `camera(position, target, fov=...)`, or `orthographic=height`;
  `sigil.world.facing(height)` stands where that many units fill the frame
- the scene: `background` (none leaves the frame see-through for what a
  composition puts under it), `ambient`, `bloom`, `tonemap`

**A texture is where the rest of a sketch comes in.** `texture=` takes
the name of a surface the sketch drew (`"page"`, `"canvas"`, or one put
in `ctx.surfaces`), a pen, an `Image`, or
`sigil.world.texture(picture, width, height, density=...)` for a picture
of its own size. `density` is pixels a unit on top of the frame's scale,
for a surface the camera comes close to.

**A material's maps are drawings too.** `roughness_texture` and
`metallic_texture` are drawings in which white is fully rough, or fully
metal. `relief` is a drawing of heights: white is raised `relief_depth`
units of the drawing above black, with sharp edges rounded over
`relief_shoulder`, and the surface is lit as raised. Painting one page
under several looks, once in its colours and once for each map, makes
lettering that is raised metal on stone (`sketches/plaque.py`).

An object keeps its identity from frame to frame by `key`, or by its
place among the objects. What a world wears is rasterised on the CPU and
drawn again only when its picture changes.

A world needs a graphics device.

## Composition: `sigil.compositor`

A composition is a value that says how surfaces become the frame:

```python
from sigil.compositor import layer, previous, shader, solid, source, stack

def compose(ctx):
    head = source("canvas")
    return stack(solid("#0b0e14"), layer(previous(), opacity=0.93),
                 layer(head.blurred(14), blend="add"), head)
```

`source(name)` reads a surface, `solid(color)` fills the frame,
`stack(...)` layers bottom to top, `layer(node, opacity=, blend=,
transform=)` places one, `node.blurred(sigma)` blurs, `previous()` is the
frame before, and `shader(wgsl, *inputs, **uniforms)` runs a WGSL
`fn shade(uv: vec2<f32>) -> vec4<f32>` over its inputs (`input0`,
`input1`, read with `sample(input0, uv)`) and uniforms (`params.name`).
Blends are `normal`, `add`, `multiply` and `screen`.

Stacks of sources and solids flatten into one picture and need no
device. A blur, a shader or `previous()` does.

## Motion: `sigil.motion`

Functions of time, with no clock of their own: `tween(t, start, end,
duration, delay, easing)`, `spring(t, start, end, stiffness, damping)`,
`keyframes(frames)`, `stagger(index, each)`, `loop`, `ping_pong`, `lerp`,
`remap`, `clamp`, `ease(name)`, `cubic_bezier`. Durations take numbers
or CSS times (`"600ms"`). `sigil.motion.EASINGS` names the stock curves.

`sigil.color` mixes and converts colours: `mix(start, end, amount)`
(in Oklab unless told otherwise), `with_alpha`, `rgba`, `css`.

## Running one: `sigil.session`

```python
import sigil

image = sigil.render("sketches/plaque.py", at=2.0)       # a still
sigil.io.save(image, "plaque.png")

session = sigil.Session(sigil.load("sketches/bounce.py"))
frame = session.run_to(1.5)                               # a Frame: surfaces and a composition
print(frame.transcript())                                 # the frame as text
frame.render("cpu")                                       # pixels
```

A `Frame` is still a description. `frame.render(target)` rasterises it:

| Target | What draws | Use |
| --- | --- | --- |
| `cpu` | the reference rasteriser: the same pixels on every machine | comparing |
| `device` | the graphics device | frames with a blur, a shader, feedback or a world |
| `auto` | `cpu` when the frame allows it, else `device` | the default |
| `live` | the device if there is one, else the fast CPU route | showing frames as they come |

`sigil.has_device()` says whether the machine has a graphics device.

## Live: `sigil.live`, `sigil.prompt`

`python -m sigil watch SKETCH` shows a sketch in a browser tab and
reloads it when its file, or a file it imports or asked for with
`ctx.asset`, is saved. A file that fails to load or a hook that raises
leaves the last good version on screen with the error under it; time
carries on across reloads.

`python -m sigil repl [SKETCH]` does the same with a prompt in the
terminal. Statements run between frames, inside the sketch's own
namespace, so redefining `draw` changes the next frame. The prompt also
knows `session`, `ctx`, `seek(t)`, `pause()`, `play()`, `restart()` and
`save(path)`. With no sketch it starts from an empty one.

The hosts are `sigil.host.preview.Preview` (a local web page) and
`sigil.host.file.File` (the latest frame as a PNG, rewritten in place).

## Plates: `sigil.plates`

A plate is a sketch's still kept beside it: a `.txt` transcript of the
frame and a `.png` of its pixels.

```sh
python -m sigil plates sketches --dir plates            # check
python -m sigil plates sketches --dir plates --update   # record
```

A frame the reference rasteriser can draw is compared exactly. A frame
that needs a device is compared within `sigil.plates.TOLERANCE`, its
transcript exactly, and is skipped on a machine with no device.

## Data in and out: `sigil.io`

IO is Python's. `sigil.io.image(source)` takes a path, PNG bytes, a
Pillow image or an array; `to_array` and `to_pil` go the other way;
`save` writes a PNG. Tables, audio, network data and anything else are
loaded with whatever Python library reads them and reach a sketch as
numbers.

## The command line

```
python -m sigil render SKETCH [-o OUT] [--at T] [--scale S] [--target auto|cpu|device]
                              [--frames N] [--fps F] [--transcript]
python -m sigil watch  SKETCH [--port P] [--no-preview] [--open] [--out FILE] [--target T] [--scale S]
python -m sigil repl  [SKETCH] [--size WxH]
python -m sigil plates PATHS... [--dir DIR] [--update]
python -m sigil info
```

## Known limits

- A world has no image-based lighting, and a relief is lit, not
  displaced; see `crates/sigil-world`.
- CSS `backdrop-filter`, masks and filters other than blur and drop
  shadow are not drawn; see `crates/sigil-page`.
- Input is the pointer and keys as a host reports them. Nothing
  hit-tests an element of a page or a surface in a world.
- The live preview sends PNG frames to a browser: it shows a sketch
  as it is edited, not at the pace of a native window.
