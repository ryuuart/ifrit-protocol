# A sketch

A sketch is a class or a function under `@sketch`. A class is asked for
the whole of what is shown in every frame, by its `draw`; a function runs
once, as [*A sketch that is a function*](function.md) below tells. A class:

```python
from math import sin

from sigil import Context, sketch
from sigil.elements import box, text

@sketch(size=(640, 360))
class Hello:
    context: Context

    def draw(self):
        time = self.context.clock.time
        return box(
            text("Signal", font_size=32),
            text(f"{time:.1f} seconds"),
            box(width=280 + 200 * sin(time), height=12, background="#efb87e"),
            background="#101820", color="#e6edf3", padding=40, gap=16,
        )
```

What it returns here is a description: one element of `sigil.elements`,
holding others, laid out in boxes and set in type. Every frame describes
the whole of what is shown, and only what differs from the frame before is
worked out and painted again.

`context: Context` is for the editor: it says what `self.context` is, so
that `self.context.clock.time` is completed and known to be a number. It
does nothing when the sketch runs, and a sketch without the line runs just
the same, though a type checker then knows no `self.context` there.

A sketch may draw with verbs instead, on the canvas it is lent, and return
nothing:

```python
from math import sin

from sigil import kit, sketch

@sketch(size=(640, 360))
class Swing:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        canvas.no_stroke()
        canvas.fill("#efb87e")
        canvas.circle(320 + 200 * sin(self.context.clock.time), 180, 30)
```

The decorator's keywords are the sketch's settings (`sigil.Settings`),
and a keyword that is not one is refused: `size`, `capture_at`,
`duration`, `fps`, `pixel_ratio`, `time_step`, `name`, `tags`. `pixel_ratio`
is the pixels a unit a still is drawn at.

The class's methods are its lifecycle. Every one is optional and none
takes an argument:

| Method | Runs | What it does |
| --- | --- | --- |
| `setup(self)` | once, before the first frame | makes the sketch's data and the makers it draws with; may return a description |
| `update(self)` | once for every step of the clock | changes the data |
| `draw(self)` | once for every frame shown | views the data, changes none of it, and returns what is shown |
| `finish(self)` | when the sketch is restarted or closed | closes what `setup` opened |

A class that defines `describe`, `world`, `compose`, `pointer` or `key`
is refused where it is declared, with what to write instead.

## What a sketch is given

Before `setup` runs, the instance of a class finds `self.context`, a
`sigil.context.Context`. The context only holds its parts, and each part
is a class that works with no sketch at all:

- `clock`, a `sigil.clock.Clock`: `time` (seconds on the sketch's
  clock), `delta`, `frame_count` (how many frames were shown before this one),
  `time_step`, and `overstep_fraction`, how far the moment shown is past the
  last step as a fraction of one.
- `pointer`, a `sigil.pointer.Pointer`: `x`, `y`, `pressed`, `inside`,
  `just_pressed`, `just_released`.
- `keys`, a `sigil.keys.Keys`: `pressed(name)`, `just_pressed(name)`,
  `just_released(name)`, and `held`.
- `size`, a `sigil.size.Size`: the frame's `(width, height)`, also
  `.width` and `.height`.
- `canvas`: a frame-sized `sigil.Graphics` the session lends. It is wiped
  to transparent, with its transform and paint put back as a new one has
  them, before every `draw`.
- `tree`: a frame-sized `sigil.elements.Tree`, the one a description is
  rendered into. It is made the first time it is asked for, is the same
  tree in every frame, and is there to be asked and changed: `find(key)`,
  `bounds(key)`, `hit_test(x, y)`.

## A description

One element returned from `draw` is rendered into `self.context.tree`
every frame, and that tree is what is shown. The tree is told the clock's
time as the frame is painted, so a `transition` runs on the sketch's clock.

**The outermost element is the ground of the frame.** It fills the frame,
unless it says how large it is, and what is so of everything is stated on
it: `background` is what fills it, `color` and the type (`font_family`,
`font_size` and the rest) are what text is set in unless it says otherwise,
`stylesheet` is the stylesheet, whose `:root` is that element, and
`variables` are the values its declarations take by name.

```python
from sigil import sketch
from sigil.elements import box, rule, text, var

STYLESHEET = [
    rule(":root", background="#101820", color="#e6edf3", padding=40, gap=12, variables=dict(accent="#61d9cc")),
    rule(".title", font_size=32),
    rule(".card", padding=12, border=(1, "solid", var("accent")), transition="opacity 300ms"),
]

@sketch(size=(640, 360))
class Channels:
    def draw(self):
        pointer = self.context.pointer
        under = self.context.tree.hit_test(pointer.x, pointer.y)
        return box(
            text("Channels", classes="title"),
            (box(text(name), key=name, classes="card", opacity=1 if under and under.key == name else 0.5)
             for name in ("Red", "Green", "Blue")),
            stylesheet=STYLESHEET,
        )
```

What is described once is returned from `setup`: it is rendered once, and a
sketch with no `draw` shows it from then on. `update` changes it where it
is mounted, with `placed.set`, and nothing else is described again:

```python
from sigil import sketch
from sigil.elements import box, text

@sketch(size=(640, 360))
class Counting:
    def setup(self):
        return box(text("Steps", font_size=32), text("0", key="count"), background="#101820", color="#e6edf3", padding=40)

    def update(self):
        clock = self.context.clock
        self.context.tree.find("count").set(content=str(round(clock.time / clock.time_step)))
```

**A sketch described once.** Where a description is given signals
(`sigil.signals`), `update` has only to write them, and finds no element:
the tree states again those that show what changed. A signal or a computed
among the children brings elements and takes them away in the same way. A piece of the sketch is
then a plain function that runs once. It holds what it works out as
computeds of its own, and answers a description:

```python
from sigil import Context, motion, sketch
from sigil.elements import box, row, text
from sigil.signals import Readable, computed, signal

def meter(name: str, level: Readable[float]):
    """A name over a bar as long as a level from 0 to 1, a signal or a computed."""
    reading = computed(lambda: f"{level():.0%}")
    return box(
        row(text(name), text(reading), justify_content="space-between"),
        box(height=8, width=reading, background=computed(lambda: "#ff7b72" if level() > 0.8 else "#58a6ff")),
        gap=6,
    )

@sketch(size=(640, 360))
class Levels:
    context: Context

    def setup(self):
        self.left, self.right = signal(0.0), signal(0.0)
        louder = computed(lambda: max(self.left(), self.right()))
        return box(meter("Left", self.left), meter("Right", self.right), meter("Louder", louder),
                   background="#101820", color="#e6edf3", padding=40, gap=24)

    def update(self):
        time = self.context.clock.time
        self.left.set(motion.sine(time, 0, 1, period="3s"))
        self.right.set(motion.sine(time, 0, 1, period="2s"))
```

A list whose rows come and go is written with `each`, and what is there only
while a condition holds with `when`, as [*A list and a condition*](../elements/over-time.md#a-list-and-a-condition) below tells. A
sketch may as well describe everything again, from `draw` or with
`self.context.tree.render`.

A sketch with no `draw` shows `self.context.tree` whenever a description
stands in it, by whichever way it came there, and the canvas otherwise.
`setup` returns a description or nothing, and anything else is refused.
Saving the file while the sketch runs does not run `setup` again, so an
edited description of `setup`'s is shown after a restart.

`self.context.tree.render(description)` renders by hand, for a frame that
shows the tree among other things: `return stack(self.camera,
self.context.tree)`. It is given one element, as `draw` returns one.
Two things are the tree's own and not the outermost element's: a rem is
times 16 there, whatever `font_size` the element states, and `tree.measure`
measures in the type and the stylesheets the tree was made with, which are
none. A sketch that needs either otherwise holds a tree of its own.

## What else `draw` shows

When `draw` returns nothing, the frame is the canvas. It may also return
a maker, or a composition of makers; a `layer(...)` by itself is
the stack of that one layer. A maker is an object the sketch holds, made in
`setup`:

- `sigil.Graphics(width, height)`, a surface drawn on with verbs;
- `sigil.page.Page(width, height, stylesheet=...)`, a document, handed
  its tree with `page.render(tree)` in every `draw`;
- `sigil.elements.Tree(width, height)`, a second tree of elements beside
  the sketch's, for one worn by a surface or shown inside another, handed
  its description with `tree.render(description)`;
- `sigil.world.World(width, height, scale=...)`, a lit scene, handed its
  scene with `world.render(scene)` in every `draw`;
- `sigil.video.Video(path)`, a video file, which is handed nothing: it is
  the frame of the sketch's time;
- `sigil.guest.Guest(name, application)`, another program's picture,
  which is handed nothing: it is whatever that program last drew.

One maker shows another by being passed to it: a page shows a world or a
graphics with `sigil.page.image(maker)`, a world wears a page or a
graphics with `sigil.world.texture(maker)`. A composition is shown the
same way and has no size of its own: it is made at the size of whatever
shows it, the frame when `draw` returns it, the rectangle a drawing gives
it otherwise. A maker that would show itself, directly or through
others, is refused when the frame is painted, and so is a tree that draws
its own `tree.paint()`.

```python
from sigil import Graphics, sketch
from sigil.page import Page, image, row, text
from sigil.compositor import layer, solid, stack
from sigil.world import World, camera, directional_light, material, plane, scene, texture

@sketch(size=(1100, 660))
class Pipeline:
    def setup(self):
        self.dial = Graphics(512, 512)
        self.view = World(500, 400, scale=2.0)
        self.page = Page(1100, 660)

    def draw(self):
        self.dial.clear("#f1ead9")
        self.dial.circle(256, 256, 200)
        self.view.render(scene(plane(2, 2, material=material(color_texture=texture(self.dial, density=2))),
                               directional_light((-0.5, -0.8, -0.6)), camera((0, 0.5, 4.1))))
        self.page.render(row(image(self.view), text("The page shows the world.")))
        backdrop = self.context.canvas
        backdrop.circle(680, 330, 450)
        return stack(solid("#0d1117"), layer(backdrop, opacity=0.16), self.page)
```

Whoever paints what `draw` returned gives every maker in it the clock's
time, so a page's CSS transitions run on the sketch's clock. When `draw`
returns nothing, leaves the canvas empty and the instance holds makers of
its own, or a description stands in the sketch's tree, the sketch is told
once that `draw` probably meant to return them.

## Time

The clock is the caller's. Nothing reads the time of day, so the same
calls give the same frames on any machine. The session owns a fixed step,
`time_step` seconds long, one frame at `fps` unless set. Moving the clock to a
time runs `update` once for every whole step that passed, each with
`clock.delta` the step and `clock.time` at that step; then `draw` runs
once at the moment shown, with `clock.overstep_fraction` set. When the time
passed falls short of a whole step by no more than `sigil.clock.TOLERANCE` of
one, that step is taken, so frames shown at the step's own pace run one
step each and never none then two. No step is taken before the first
frame.

`Session.run_to(time)` moves the clock a frame at a time at the sketch's
`fps`, drawing every frame on the way as a live host would, so a still of
a sketch whose state builds up does not depend on how fast a machine is.
`Session.frames(count, time)` is that many frames from a time on, one a
step of `fps`, each drawn by the sketch once.
A frame drawn at another pixel ratio than the sketch's own is asked for with
it, `Session.run_to(time, pixel_ratio)`, so that what in it is made of
pixels lands on whole ones; `Session.render` and the command line do so.
A live host keeps time across reloads, and moves the clock at most
`sigil.live.CATCH_UP` seconds for one shown frame, or one whole frame of a
sketch whose frames are longer than that, so a stall is not followed by
every step it missed.

## Input

A host tells the session where the pointer is with `Session.pointer(x, y,
pressed)`, which keys go down and up with `Session.key(name,
pressed)`, and that the wheel was turned with `Session.wheel(delta_x, delta_y)`.
Another button than the main one is `Session.pointer(x, y, pressed, button=2)`.
The wheel and the other buttons reach the handlers of a sketch that is a function.
A sketch reads the rest in `update`. A press or a release belongs
to the first step after it: `just_pressed` is true in exactly that
`update`, however many frames or steps come between, and still true if
the pointer was let go before the step came. `draw` sees no edges.
