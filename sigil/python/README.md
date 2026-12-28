# The `sigil` package

Sketches drawn, typeset, laid out, lit and composited from Python.

Everything an author writes with is in this package and is Python: a graphics,
elements, scenes, compositions, motion, the sketch contract, the session
that runs one, live reload, the prompt, plates. Under it `sigil._native`
holds the Rust primitives, one thin class each. This file is the canon
for the package; every dotted `sigil.` name it spells is checked against
the package by `tests/test_readme.py`.

## A sketch

A sketch is a class or a function under `@sketch`. A class is asked for
the whole of what is shown in every frame, by its `draw`; a function runs
once, as *A sketch that is a function* below tells. A class:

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

### A sketch that is a function

A function under `@sketch` takes no argument and returns the one element that
fills the frame. Its body runs once. It makes the elements and the functions
that belong to them, and from then on only what follows something that changed
runs again:

```python
from math import sin

from sigil import Graphics, sketch, use_time
from sigil.elements import box, canvas, text

@sketch(size=(640, 360))
def hello():
    time = use_time()

    def swing(pen: Graphics):
        pen.no_stroke()
        pen.fill("#efb87e")
        pen.circle(pen.width / 2 + 140 * sin(time()), 60, 30)

    return box(
        text("Hello", font_size=32),
        canvas(swing, height=120),
        background="#101820", color="#e6edf3", padding=40, gap=16,
    )
```

A function that makes elements is a *component*. One that is called in the body
is part of the body, and may use whatever the body may.

`sigil.use_time()` is asked once, in the body, and answers the time on the
sketch's clock as a live value: `time()` is another in every frame. It goes
wherever a signal goes, `box(rotate=time)`, and is read in the function of a
canvas and in a computed, `computed(lambda: f"{time():.1f} seconds")`, which
*Values that change* tells of. It is the very same live value each time a save has the body run again, but where that
edited the settings in `@sketch(...)` too. `sigil.use_bounds(card)` is asked likewise, for
where a thing is seen: *What is to follow a thing*, below.

| What | Runs |
| --- | --- |
| the top of the file | once, when it is opened, and once at each save |
| the top of a file beside it that it imports | once, when the sketch is opened, and once more at a save that edited it or a file it imports |
| the body | once, before the first frame, and once more at a save that edited what it ran |
| the component given to `each` | once for each item, when that first appears in the list, and once more when the body it is in runs again; not where the list is put in another order |
| the `fallback=` given to `each` | once each time the list comes to be empty, and at the start where it is |
| what reads the place a row's component is given | as a computed, where another order of the list has moved that row |
| the component given to `when`, and its `fallback=` | once each time the condition turns true, and the fallback once each time it turns false |
| the component given to `error_boundary` | once, as the body it is in runs, and once more each time that is tried again |
| the fallback given to `error_boundary` | once each time that what it stands for has failed, in the frame in which it did |
| the function given to a `Feed` as `on_message` | once for every message, at the start of a frame, before those under `@use_frame` |
| a function given to `feed.listen` | the same, for as long as the component that gave it goes on |
| a function under `@use_frame` | before the first picture its component is in, and once in every frame |
| a function under `@use_frame(time_step=)` | once for every whole step the clock has passed |
| the function of a computed | when its value is asked for, if something it read has changed |
| the function of a `canvas`, and a text's `move` | before the first picture, then when something it read has changed, or its size has, or the colour or type it starts in; if it shows a maker or a composition, in every picture |
| a step of `paint=` | in every picture, as in a class |
| a function given to `on_mount` | once, before the first picture its component is in, when all that is to be in it is laid out |
| a function given to `effect` | before the first picture its component is in, then once in every frame in which its source is another, before the drawings |
| a function given to `on_cleanup` | once, when its component ends: the body when the sketch does, a row when it is gone |
| the function that one given to `effect` or `on_mount` answered | once: before that one is called again, and when its component ends |

So a drawing that reads nothing is run once and costs nothing while it
stands, and one that reads `time()` is run in every frame. A drawing follows
signals, computeds and the time, by calling them, and nothing else: a plain
list or a name of the file that is altered is not seen, until the canvas's
`repaint()` says so. A drawing always
starts on a clean sheet, and only reads: a signal written in one is refused,
and so is an assignment to a thing. That holds for a step of `paint=` and for a
function given for a background too.

**A call answers the thing itself.** In a body `box(...)` makes something that
exists from then on, and what is assigned to it is what it shows. What moves is
written in a function under `@use_frame`, which is called in every frame:

```python
from math import cos, sin

from sigil import Frame, sketch, use_frame
from sigil.elements import box, text

@sketch(size=(640, 360))
def orbit():
    dot = box(position="absolute", left=300, top=160, width=40, height=40, border_radius=20, background="#efb87e")
    reading = text("0 seconds")

    @use_frame
    def turn(frame: Frame):
        dot.translate_x, dot.translate_y = 200 * cos(frame.time), 100 * sin(frame.time)
        reading.content = f"{int(frame.time)} seconds"

    return box(reading, dot, background="#101820", color="#e6edf3", padding=40)
```

- **Every declaration is an attribute**, those of the type among them
  (`reading.text_transform = "uppercase"`), and so are `content`, `classes` and
  `stylesheet`. What a span alone states, `vertical_align` and `initial_letter`,
  is said by a span in the content:
  `reading.content = ["x", span("2", vertical_align="super")]`. A name the thing does not declare, and a value it cannot take,
  are refused at the line that wrote them. `None` takes a declaration back. Two
  things are known only once the thing is mounted, and refused then: what a
  variable comes to, and what the layout reads, such as `display` and `float`,
  of a thing that stands nowhere yet. What is refused so late is let go of alone;
  what else was assigned shows.
- **Reading one gives what was written**, or CSS's initial value where nothing
  was: `dot.opacity` is 1. Of a word of the type that Sigil has otherwise than CSS
  where nobody stated it, it is what Sigil has: `reading.white_space` is
  `"pre-wrap"`. It is never what a rule states, what is handed
  down or what a transition is on its way through: that is `dot.computed_style`.
  Where the thing is seen is
  `dot.bounds`, and what else is worked out of it is told of below, under *Where a
  thing is*. A few are read as
  what their text says and not as the text: `classes` as a frozenset of names, `stylesheet` as a `Stylesheet`,
  `border`, `outline` and one side's border as `(width, style, colour)`,
  `transition` with every part spelled out, and `text_decoration`, `text_emphasis`
  and `white_space` with the parts that say anything, `"underline red"`. While one
  part of these three follows a signal each is read by its parts alone. So ask `"wide" in card.classes`, not
  `card.classes == "wide"`. Written back, each is no change.
- **An assignment is noted, and shown in the next picture** with every other.
  One made in a function under `@use_frame` is in that very picture. A value
  equal to the one there is no change. A number array may have been altered
  where it is, so assigning one always is.
- **A signal or a computed assigned is followed** from then on. A plain value
  assigned over one ends that, with one warning.
- **A thing stands in one place at a time.** Giving it to a second element is refused
  while the first has it: call its component again for another. Once the component
  whose body gave it to an element has ended, or is on its way out, it may be given to
  the next, as a wrapper that opens and shuts does, below. One that a signal or a row gives a second
  place is refused there, and goes on in its first; it stands in the other once
  it has left that. Measuring it, `tree.measure(dot)`, gives it none. A thing a condition or a list has taken
  away may still be assigned to; that shows nothing, and is no error.
- **`dot.repaint()`** has it drawn again in the next picture. It is for plain
  data, which cannot be followed: a list that a drawing reads and the sketch
  alters.

**An editor knows the words.** After `dot.` it offers every declaration and
what a thing can do, after `box(` every keyword, and between the quotes of
`align_items=""` or `dot.display = ""` the words that go there. It marks
`box(colour="red")` and `dot.widht = 3`, which are the names of nothing, an
assignment to what is only given where an element is made, `dot.key = "one"`, and an
attribute given a value of a kind it does not take, `dot.opacity = "half"`. A text it
marks only where a closed list of words is all there is, `dot.position = "absolut"`.
Where a text may say more than one of those words, as a length, a colour or
`"safe center"` does, a wrong one, `dot.width = "wide"` or
`dot.align_items = "centre"`, is not marked, and neither is `del dot.width`, a name in
a dictionary such as `starting_style`, or a keyword given what it does not take,
`box(opacity="half")`. Each of these is refused when the line runs, or as the element is
mounted where it is the layout that reads it. In a
class, whose elements are not changed, the keywords are completed and marked
alike. A function of your own that hands its keywords on says so, and is
completed as `box` is:

```python
from typing import Unpack

from sigil.elements import Element, box, text
from sigil.elements.keywords import PieceKeywords

def card(title: str, **declared: Unpack[PieceKeywords]) -> Element:
    return box(text(title, font_weight=600), **{"padding": 16, "border_radius": 8, **declared})
```

An editor does not know what only your own code declares: a setting of a layout
of your own, a declaration of a kind of your own. It marks those, though the
sketch runs. Write such a layout's settings as one object,
`layout=Ring.Settings(span=60)`, which is completed, and let the function that
makes an element of such a kind answer `Any` where its declarations are
assigned.

**What runs in every frame** is given the frame, a `sigil.Frame`: `frame.time`,
the seconds on the sketch's clock; `frame.delta`, those since the frame before, 0
in the first a function is called in; `frame.size`; `frame.pointer`, with `x`, `y`, `inside` and
`pressed`; and `frame.keys`, with `held` and `pressed(name)`. It changes what the
body made and makes nothing: a `box(...)` in it is refused with where to write
it.

A simulation is stepped apart from the pictures, so that it comes to the same at
any frame rate. `@use_frame(time_step=1 / 240)` calls its function once for
every whole step the clock has passed since the body ran, with that for
`frame.delta` and the step's own time for `frame.time`. A frame goes so:

1. The handlers of what the pointer and the keys did since the last frame are
   called, as *What a thing hears* tells. Everything is still where the last
   picture had it.
2. The time is told. What a transition is moving is brought to where this frame shows it, and what
   has gone by then ends. A thing no picture has shown yet is left as it was
   stated, since nothing it is given before its first picture takes time.
3. The messages that came from outside since the last frame are heard, feed by feed in
   the order the bodies opened them and message by message in the order they came. It is
   before the functions of the frame, so that those act on what arrived, and once the time
   is told, so that a function that hears a message and asks where a thing is or what time it is
   is answered as they are.
4. The steps that are due, of whatever lengths, in the order of their times;
   two at one time in the order they were written. None is due at the start. One
   is due up to 1/240 of a second before its time, and by no more than a quarter
   of the shortest length in use, so that at a step of a display's own pace each
   frame has one, though its frames come a little unevenly.
5. The other functions under `@use_frame`, in the order they were written.
6. Lists and conditions: rows whose item is gone rest, new ones are made, those that
   moved are told their place, and the functions under `@use_frame` of the new ones
   are called, again until no more appear. Rows that nothing shows any more end after
   the picture. Solid 2 has the new made before the old end too, where Solid 1 ends
   the old first.
7. What else was assigned and written since the last picture is brought up:
   live values, the transitions that begin in this frame, the layout.
8. What `use_bounds` answered is told where its thing is now, what follows that is
   brought up, rows of lists and conditions with it, and the page is laid out
   again, until nothing is told of another.
9. The functions given to `effect` whose sources are others, in the order they were
   written, and those given to `on_mount` of what is new. Where that wrote or assigned
   anything, 6 to 9 are gone through again for it, before anything is drawn.
10. The drawings that read something which is another now.
11. The picture, where anything it shows is another.

**Where nothing changed no picture is made**, though the functions ran: a live
host goes on showing the last. One is made all the same while something in it goes
on by itself: a transition or an animation, a video that plays, a shader that
reads `frame.time` or the picture before, a guest that sends one.

**A scene in space is an element too**, `scene(cuboid(1, 1, 1), point_light())`,
and its bodies are things that are assigned to as these are: *A scene in a
sketch that is a function*, under *Worlds*, tells of it.

**Where a thing is, and what it touches, is asked of the thing,** in a function
under `@use_frame`. A sketch keeps no copy of a size or a place that the layout
and the stylesheet settle:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, rule
from sigil.signals import computed, signal

SHEET = [rule(".piece", position="absolute", background="#111111"), rule(".touching", background="#e4002b")]

@sketch(size=(640, 360))
def meeting():
    touching, over = signal(False), signal(False)
    bar = box(classes=["piece", {"touching": touching}], left=80, top=160, width=220, height=24)
    disc = box(classes=["piece", {"touching": touching}], left=420, top=120, width=90, height=90, border_radius=45,
               opacity=computed(lambda: 0.6 if over() else 1))
    page = box(bar, disc, stylesheet=SHEET, background="#f5f5f2")

    @use_frame
    def move(frame: Frame):
        bar.rotate += 0.8 * frame.delta
        disc.translate_x -= 60 * frame.delta
        touching.set(bar.intersects(disc))
        front = page.elements_from_point(frame.pointer.x, frame.pointer.y)[:1]
        over.set(frame.pointer.inside and disc in front)

    return page
```

- **`thing.bounds`** is where it is seen on the page: the upright rectangle round
  its box, border included, with every transform of it and of what it is in. It is
  a `sigil.arrange.Rectangle`, with `x`, `y`, `width`, `height` and `center`, and
  whatever takes one takes it, such as `route.wire(one.bounds, other.bounds)`. Of
  a thing that is turned it is larger than the thing.
- **`thing.shape`** is its outline as it is seen on the page, a `sigil.Path`:
  the box with its corners rounded, or its `border_shape`, moved by its
  transforms and by those of everything it is in. What a path answers it
  answers: `shape.nearest(x, y)` is the place on it nearest a point, and
  `paths.intersect(one.shape, other.shape)` what two have in common.
- **`thing.intersects(other)`** says whether the shapes of two things overlap.
  Two that only share a side do not, and an overlap too narrow to tell from that,
  a few hundredths of a unit at the far side of a page 1,000 wide, is taken for
  it.
- **`thing.contains_point(x, y)`** says whether a point of the page is in the
  shape, whatever lies over it or cuts it off.
- **`thing.elements_from_point(x, y)`** is the things in this one that are seen
  at a point, the front one first and itself the last, as `z_index` and the order
  of the children have them. What is cut off there by an `overflow` is not among
  them, nor is one on its way out, though that is still seen, and off the frame
  there is nothing. No `key` is needed. A bare string is no thing
  and is answered as the one it is in. The first of the list is what the pointer
  is over.
- **`thing.place`** is where the layout put it in what holds it, with no
  transform: `x`, `y`, `width`, `height`, `padding`, `border`, and `inner`, the
  room inside those two, a `Rectangle` counted from the corner of its box.
- **`thing.to_local(x, y)`** is a point of the page counted from the corner of the
  thing's box, back through every transform, and **`thing.to_global(x, y)`** is
  the way there. So a thing dragged in a turned holder is put at
  `holder.to_local(frame.pointer.x, frame.pointer.y)`, less the holder's border.
- **`thing.parent`** is the thing that holds it, `None` for the outermost.

**An answer is true of what was written before that line,** by assignment or to a
signal, in the same function too. The functions of a frame run in the order given
above, so what one asks holds what those before it moved, and not what those after
it will. A thing in the middle of a transition is where this frame shows it, half
way at half its time; one that is given another value there begins from where it
is, so it is asked as it was until the next frame. What shows another maker is as
large as that is now.

**It is asked in a function under `@use_frame`,** in one given to `on_mount` or `effect`,
which are called once all of this frame stands, or in a step of `paint=`, which
runs in every picture. A handler asks too, and is told where the last picture had the
thing, with what was written since. A computed and the drawing of a `canvas` are run again as a
signal they read is another, and a thing that moves is none, so one that asks there
says nothing of where the thing goes next: that is warned of, once for each line,
and `use_bounds` is what to write. Where the answer of that moment is meant, `untrack`
says so, as it does of a signal. A drawing is asked of the thing itself:
`canvas(lambda pen: pen.circle(count(), 20, untrack(lambda: card.bounds.height)))`. A
computed that is shown is worked out once before anything stands, where `bounds` is
refused, so in one it is asked of `at = use_bounds(card)`, which is a rectangle of zeros
until then and after that what the last picture showed:
`text(computed(lambda: f"{count()} at {untrack(at).width:.0f}"))`.

**What is to follow a thing asks for it once,** in the body. `at = use_bounds(card)`
is a live value, the thing's `bounds` whenever `at()` is read, and it goes wherever
a signal goes:

```python
from sigil import Graphics, route, sketch, use_bounds, use_time
from sigil.elements import box, canvas, text
from sigil.signals import computed, when

@sketch(size=(640, 360))
def joined():
    time = use_time()
    card = box(position="absolute", left=60, top=60, width=120, height=60, background="#30363d", rotate=time)
    other = box(position="absolute", left=420, top=220, width=90, height=40, background="#30363d")
    at, to = use_bounds(card), use_bounds(other)

    def wire(pen: Graphics):
        if at().width and to().width:       # both are there
            pen.no_fill()
            pen.stroke("#efb87e")
            pen.path(route.wire(at(), to(), gap=4))

    size = text(computed(lambda: f"{at().width:.0f} wide"))
    return box(card, when(computed(lambda: time() % 4 < 3), lambda: other), size, canvas(wire, position="absolute", inset=0),
               background="#101820", color="#e6edf3", padding=20)
```

- **It is told once a frame is laid out, and before its picture,** so what follows
  it is right in the picture that moved the thing, the first among them, however
  long the chain is: a drawing, a text, a width that the layout reads, the rows of
  an `each` or a `when`. A drawing that reads it runs again only where the thing has
  moved, and only what is asked for costs anything.
- **In a function under `@use_frame` `at()` is what the last picture showed,** and
  what follows it stands there as that picture had it. That is one of the two exceptions
  to *an answer is true of what was written before that line*, the other being the rows
  of lists and conditions, told of below. After `card.width = 120` the `bounds` of the
  card are 120 wide, and those of a bar whose width is
  `computed(lambda: at().width / 2)` are still the last picture's until this frame is
  laid out. Work from the card itself there, `card.bounds.width / 2`.
- Functions under `@use_frame` run in the order they were written, so one that asks
  a thing before the function that moves it is a picture behind. What only follows
  needs no function, and `use_bounds` has no such order.
- **While the thing is not there it is a rectangle of zeros:** after it has gone,
  while a condition leaves it out, and before the first layout. So what follows even
  a thing that is always there is worked out once with zeros, and again before the
  first picture. A drawing asks `if at().width:` first, for a wire to a rectangle of
  zeros runs to the corner of the page, and what divides says what it is until then,
  `computed(lambda: 100 / (at().width or 100))`, for a division by zero stops the
  sketch as it starts. While a thing is on its way out it is where that is seen.
- **It is a place on the page,** so what is put by it covers the page, as the canvas
  above does with `position="absolute", inset=0`, or stands in a box that begins at
  its corner. In a holder that stands elsewhere take that off, asked for in the same
  way: with `hold = use_bounds(holder)` a mark is at
  `left=computed(lambda: at().x - hold().x)`, less the holder's border. In one that is
  turned or scaled that is not enough: a function under `@use_frame` puts it at
  `holder.to_local(card.bounds.x, card.bounds.y)`.
- **A thing in a `Tree` that the body made** and shows by `image(tree)` is told of as
  well, as its `bounds` are: counted from the corner of that tree, and not of the page.
- **The component of a row may hand on what it asked,** to a drawing outside the
  list that joins them all, by `joined.append(use_bounds(card))` to a list that the
  body made. It goes on while the row is on its way out, and is zeros for good once
  that has ended. `on_cleanup(lambda: joined.remove(at))` takes it out of the list
  then, where many come and go.
- **Two that move each other** as they follow one another are laid out until they
  come to rest. Those that have not after 100 rounds, or one more than there are of
  these values where that is more, are shown as they are by then and go on from there
  in the next frame. They are warned of once, each by its name and the line that asked
  for it.

A class asks `self.context.tree.bounds(key)` in each frame in its place. In its
`draw` a thing in the middle of a transition is where the last picture showed it,
since the tree is told the time as it is painted:
`self.context.tree.update(self.context.clock.time)` before asking has it be where this
one will. The name is
React's way of saying it, `use_` and what is given. What it does is what
`createElementBounds` does for Solid, and not what `useBounds` of drei does, which
fits a camera to what it holds. `sketches/wires_function.py` holds the cords of
a patched synthesiser by it: each jack is two small marks on its panel, each asked
by itself, so a cord goes with the panel as that is turned, leaned or made smaller,
where the rectangle of the panel would leave its end in the air.

**How its words are set, and what it looks like by now, is asked of it too,** in a
function under `@use_frame`, and answered of all that was written before that line:

```python
from operator import eq

from sigil import Frame, Graphics, sketch, use_frame
from sigil.elements import box, canvas, rule, text
from sigil.signals import signal

PASSAGE = "Every thing you made can be asked where it is, and the phrase in it as well."
SHEET = [rule(".card", background="#16324f", transition="background 1s", width=320, overflow="hidden"),
         rule(".card.warm", background="#efb87e")]

@sketch(size=(640, 360))
def marked():
    spots = signal([], equals=eq)       # a list that is equal is no change
    words, note = text(PASSAGE, font_size=20), text(PASSAGE, font_size=14)
    card, ring = box(note, classes="card"), box(width=60, height=60, border="8px solid")
    start = PASSAGE.index("where it is")

    @use_frame
    def follow(frame: Frame):
        words.width = 300 + 40 * frame.time
        spots.set(words.text_rects(start, start + len("where it is")))      # one for each line it is on

        card.classes = "card warm" if frame.time > 1 else "card"
        look = card.computed_style
        red, green, blue, _ = look.background
        note.color = "#000000" if red + green + blue > 1.5 else "#ffffff"
        ring.border_color = look.background

        _, height = note.measure(320)       # how tall the note is in a room 320 wide
        card.height = height * min(1, frame.time)

    def markers(pen: Graphics):
        pen.no_stroke()
        pen.fill("#ffe08a")
        for spot in spots():
            pen.rect(*spot)

    return box(canvas(markers, position="absolute", inset=0), words, card, ring,
               background="#ffffff", gap=20, stylesheet=SHEET)
```

- **`thing.text_rects(start, end)`** is where the characters from `start` up to `end`
  are seen on the page, counted as Python counts them: one `Rectangle` for each
  line they are on, as tall as the line, so a phrase that is broken has two, and one
  for each part where words of the other direction stand between. In
  columns that read downward it is one for each of those. Every transform is in
  them. White space a line was broken at takes no room, a range of nothing has no
  rectangle, and a range past the text is refused. Letters that the type draws as
  one shape, as most do with `fi`, have an equal share of it each, so any letter that
  is seen has a rectangle; an accent, or a part of an emoji, has the whole of what it
  is seen in. It is where the words are set, so what a `move=` does to each letter is
  not in it, and a large first letter has a rectangle one line tall (*Known limits*). What is put there by `left` and
  `top` in something else than the page is put at `holder.to_local(spot.x, spot.y)`.
- **`thing.text`** is the `TextLayout` it is set as: its `lines`, each with its
  `start`, `end`, `baseline` and `width`, its `glyphs`, and `text`, all the
  characters it shows. They are counted from the corner of `thing.place.inner`, so
  the first baseline is at `thing.to_global(inner.x + line.left, inner.y +
  line.baseline)`, and `text_rects(line.start, line.end)` is a line on the page.
- **`thing.measure(width=None)`** is the `(width, height)` it would have by itself in
  a room `width` wide, or as wide as it wants: in the type, the colour and the
  stylesheets it stands in, once what changes in it has come to its end. Nothing
  that stands is touched. What it states of its own size is in that, so of a box
  that opens and closes by its `height`, ask what is in it. By itself it shows no flow,
  so a text with `flow_from=` has no height but what it states: measure the words that
  are sent there.
- **`thing.computed_style`** is what each declaration has come to, by the same names,
  to be read: what rules, what holds it and transitions make of it, half way at
  half the time. A colour is four numbers from 0 to 1, `currentcolor` with them, and
  in a gradient or a stroke that has the thing's colour too. A
  length is a number, and an angle is one of radians. `width`, `height`, `padding`,
  the border's widths and those of each side are what the layout came to. Any other
  percentage is text, `"10%"`, as is a `line_height` that is a length, `"24px"`,
  since a number there is times the type. What nobody stated is what CSS has it be,
  `"auto"` for a size or a place. What each answers is taken by the same name of
  another thing. It is as it was when it was asked for, so ask again in each frame.
  `border`, `outline` and the others that state several are asked by what they state.

They are the DOM's `Range.getClientRects` and `getComputedStyle`, asked of the thing,
the second in numbers and not in text; `measure` is beyond CSS, and is what Pixi's
`CanvasTextMetrics.measureText` and Skia's paragraphs answer. Before anything
stands, in the body, `sigil.text.Paragraph(PASSAGE, font_size=20).measure(120)`
measures text. Asked in a computed or a drawing they are warned of as `bounds` is:
hand the answer on by a signal. What `text_rects`, `lines` and `elements_from_point`
answer is another list each time, which a signal takes for a change though it is
equal, and what reads it would be drawn again in every frame. The `equals=eq` above has it drawn again only
where a rectangle is another. `sketches/marked_text.py` puts marks
round phrases as a fern uncoils through the words, gives a ring the colour a card
has come to, and opens a box to the height of what is in it.

A row alone comes and goes later, in step 5, or before the next handler is called
where a handler wrote the signal. In the function that wrote the
signal, one that a list or a condition brings is not there yet, and one that they
take away is there still: it contains points, and `elements_from_point` finds it.
A thing that a signal holds itself, as in `box(shows)` with `shows.set(None)`, is
brought and taken at once.

Asking after a write has the page laid out, if the write was of something the
layout reads; a transform is none. So in a loop over many things write to all of
them first, and then ask. In a frame in which nothing is asked nothing is worked
out.

**A thing that is not to be seen says no.** One that stands nowhere, as every one
in the body does and one that a condition left out, one that is not displayed
and one that a scale of 0 flattens contain no point and intersect nothing, so a
loop asks them like any other; `parent` is `None` where a thing stands nowhere.
Its `bounds`, `shape`, `place`, `to_local` and `to_global` are refused there, with
where to ask. The `shape` of one that is not displayed is a path with nothing in
it and its `bounds` have no size, and the `shape` of a flattened one covers
nothing; `to_local` of a flattened one is refused,
since no one point of it is there.

**A thing on its way out is still seen, and answers until it has gone.** While its
`ending_style` goes on, `bounds`, `shape`, `place`, `to_local`, `to_global`, `parent`,
`contains_point` and `intersects` are of what the picture shows of it, and so they
are of all it holds. Only `elements_from_point` passes it over, asked of it or of
what holds it, so nothing that fades is what the pointer is over. What is assigned
to it meanwhile shows nothing and is in no answer. Once it has gone it stands
nowhere, so a function that reads the `shape` of pieces that may go asks first
whether `piece.parent` is there.

`elements_from_point` is named after the DOM's `elementsFromPoint`, `parent` after
its `parentElement`, and `bounds` answers what its `getBoundingClientRect` and
Pixi's `getBounds` do. The rest goes beyond CSS and the DOM, which know a turned
element only by that upright box: a
shape on the page is what a sketch that moves things needs. Its words are of the
family of three.js's, which React Three Fiber's sketches use: `contains_point` of
`containsPoint`, `intersects` of `intersectsBox` and `intersectsSphere`, and
`to_local` and `to_global` of `worldToLocal` and `localToWorld`, where the page is
the world. So the point given to `contains_point` is one of the page, as the
pointer's is, and not one counted from the thing, which the DOM's `isPointInFill`
and Pixi's `containsPoint` take.

`sketches/collisions_function.py` is pieces of many shapes that drift, turn, and
are asked in every frame what they touch.

**A thing is made in the body.** One made at the top of the file, in a
computed, in a drawing, or in a cleanup would belong to nothing or be made
again and again, and is refused with where to write it. What is there only
while a condition holds is given by `when(condition, component)`, and what is
there for every item of a list by `each(items, component)`.

**A wrapper takes things and shows them.** It is a function that is given them, and
what it shows only at times it puts in a `when`:

```python
from sigil import sketch
from sigil.elements import Element, box, text
from sigil.signals import Readable, each, signal, when

def fold(is_open: Readable[bool], *children: Element | Readable):
    return box(when(is_open, lambda: box(*children)))

@sketch(size=(320, 200))
def notes():
    is_open, names = signal(True), signal(["First", "Second"])
    return fold(is_open, text("Notes"), each(names, lambda name: text(name)))
```

A `Readable` is what `each`, `when` and `computed` answer, and what a signal is. To an
editor a wrapper that takes `*children: Element` alone is given no list.

The things in it are made once, by whoever calls it, and belong to that body. While
it is shut they stand nowhere, what they follow is not worked out, and the functions
that body gave to `use_frame` are called as ever; what is assigned to them meanwhile is
seen as it opens. Each opening runs the component of the `when` and puts the very
same things in a new box, or turns the old one back where that is still leaving. In
Solid children are made as they are read, so anew at each opening, but where
`children(...)` keeps them, which is what this is like.

A list or a condition among them belongs to the caller's body too, so while the wrapper
is shut, and before it first opens, its rows come and go and their functions under
`@use_frame` are called: as it opens the list is up to date, and what runs in its rows
has gone on. For rows that are only there while it is open write the `each` inside the
component of the `when`, `when(is_open, lambda: box(each(names, star)))`, which makes them
anew each time it opens. In Solid it is so of a list that is written between the tags too,
since nothing there is made before the condition holds.

Two that are open at one time cannot hold the same thing: the later one is left out,
and is named as a row whose component raises is, below. It is made in the frame in which
the other shuts, so a card may be in the list of one column before it is out of that of
another. One that is on its way out has let go of what it held. Where it turns back
while another has that, it is the one that is left out and named, until the other lets
go; and where a row of a list turns back in the very change that brings another, it has
its things still and the new one is left out.

**A row is a component of its own.** What is given to `each` or `when` has a body
that runs once, as the sketch's has, and may do whatever that may: make things,
ask for the time, write signals, call `use_frame` and `on_cleanup`, and hold
further lists. `each` hands it the item:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, row, rule, text
from sigil.signals import each, signal

FADES = rule(".fades", transition="opacity 400ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0))

@sketch(size=(640, 360))
def watches():
    names = signal(["Vega", "Altair"])

    @use_frame
    def relieve(frame: Frame):
        names.set([["Vega", "Altair"], ["Altair", "Mira", "Vega"], []][int(frame.time) % 3])

    def star(name: str):
        mark = box(width=18, height=18, background="#efb87e")

        @use_frame
        def turn(frame: Frame):
            mark.rotate += 180 * frame.delta

        return row(mark, text(name), gap=16, classes="fades")

    return box(each(names, star, fallback=lambda: text("Nobody", classes="fades")),
               stylesheet=[FADES], background="#101820", color="#e6edf3", padding=40, gap=12)
```

- **It is there from the picture its item is listed in.** Its functions under
  `@use_frame` have been called by then, with a `frame.delta` of 0, so it shows
  where they put it. What they state before that picture takes no
  `transition`; what is to be seen arriving says from where in its
  `starting_style`.
- **Another order runs nothing.** The row is the same, and what moves in it goes on.
- **A row that is gone rests, and then ends.** As soon as its item is not in the
  list its functions under `@use_frame` are called no more, its live values and
  its drawings stand as they were, and only what `ending_style` states goes
  on. An item that is back before that is over has the row it had, and nothing is
  run: its functions and its live values go on, and steps that passed meanwhile
  are not made up for. Once all of it has gone, what it gave to `on_cleanup` is
  called, that of the lists within it first.
- **An empty list shows its `fallback=`,** a component that is given nothing. It is
  a row like any other: its body runs once as the list comes to be empty, it leaves
  as the first row comes, with its `ending_style` beside that, and what it gave to
  `on_cleanup` is called once it has gone. A list that is emptied before then has
  the same one back. `None` is an empty list, so a signal may hold it until a feed
  has answered.
- **A row knows its place** where its component has to be given two arguments: the
  second is the place of the item in the list, from 0, a live value to be read as any
  other. With `def star(name, place)` a row follows the order by
  `translate_y=computed(lambda: 40 * place())`. As the list is put in another order no
  body runs, and only the rows that moved are told, once the new rows are there and
  before the live values are worked out; a function under `@use_frame` that ran
  earlier in that frame had the place of before. A row on its way out keeps the place it
  had. An argument with a default is not counted: `def star(name, size=24)` is given
  the name alone. Neither is `*args`, so a decorator that calls the component as
  `function(*args)` is written with `functools.wraps(function)`, which says what that
  takes.
- **What a row reads is there.** `flights()[number]` in a row of `each(flights,
  flight)` is never worked out for a number that is not in `flights` any more, and
  so it is with a list inside a row, one that comes back while it leaves too.
- **A row may bring others about,** by writing the list itself or by holding one.
  They are made in the same frame, and where that has not come to an end after a
  hundred rounds it is an error that names the component.
- **Two equal items are two rows.** `each([*"hello"], letter)` shows five, and a
  list that loses one `l` ends one row. Which row an item has as the list changes is
  told under *A list and a condition*.
- **A row whose component raises, or answers what is no child, keeps no other out.** A
  list that becomes `a, bad, c` shows `a` and `c`, each at its place, and what the body
  of `bad` had made has ended. A host names the row and what was raised, by the lines of
  the component and of the `each`, for as long as the row is listed, reports it once and
  goes on; a still is drawn without it and warned of, at the line that raised; in a test
  `advance` raises it once, and the next one goes on. Several that fail in one frame are
  one report. The component is run for that item again whenever the list changes, by a
  save, and where another held what it was to hold as that lets go of it. A list of the
  same items written anew is no change, so one that is written in every frame has it run
  once; a dictionary with another value is, and so is another value of a condition. With a row that fails from the start the sketch does not start, and a save by which
  another row fails is not taken. In Solid the error goes up to the boundary round
  the list, which shows its own fallback in the place of all of it; here one bad item costs
  the others nothing, and a boundary is written in the component of the row, as
  *What fails by itself* tells.
- **So does a new row whose live value raises,** or that has a value which only the layout
  refuses, as `text(name, width="wide")`. The body of
  `flight` has run by the time `text(computed(lambda: flights()[number]))` is first
  worked out, or a width is laid out. The row is left out then, however deep in it that was, every
  other new one is shown, and it is told as one whose component raises is, by the line of the
  value or of the thing that has it. What its body gave to be called later, under
  `@use_frame` and to `effect` and `on_mount`, is not called while it is left out. It is not made anew:
  it comes in the frame in which the value can be worked out, in its place. A row that
  is there already goes on showing the last value it had, and that is reported once. What may be
  missing is asked for so that it does not raise, `flights().get(number, "")`. In a scene a
  thing that is refused is left out by itself, whatever row it is in, and is reported once.
- **A list that is refused,** as one that holds a dictionary is, leaves the rows
  there were of the items that are in the list still, and makes none. Those of
  items that are gone rest and leave as ever. It is told as a row that failed is, and
  the list is read again once it has changed.

`sketches/lists.py` is a race whose rows come, go and pass one another, each with a
clock of its own, and under it what a row is known by, two equal items, a row that fails,
lists that fold open and shut and one that is empty.

**A signal read in a body is read once,** in that of a row too. `text(f"{count()} pressed")`
there shows what `count` was when the body ran, and never another, so it is
warned of with its line, once the body has run. The warning names the signal, the function that read it and
the way there from the body, "in dial, called by panel, called in the body of
page", and says what to write in its place:

- a value that is shown: the signal, `text(count, " pressed")`, or a computed,
  `text(computed(lambda: f"{count()} pressed"))`;
- one that decides, as in `if is_open():`, `when(is_open, component)`;
- one that is looped over, as in `for name in names():`, `each(names, component)`.

Where one reading is meant, `count.peek()` says so, and `untrack(function)` for all
that a function reads. The warning is a `sigil.signals.ReadOnceWarning`, so a test has
it be an error with `warnings.simplefilter("error", ReadOnceWarning)` and leaves
all others as they are. As an error it keeps out every row that does so. A reading in order to write,
`names.set([*names(), "Hat"])`, is not warned of: that is any that comes before
the same function writes the signal, so one that is shown and then written over
goes unsaid. What is read after the last writing is warned of.

**What the body opened, it closes,** but for a feed, which is closed by itself, and goes on over a
save: *Messages from outside*. `sigil.on_cleanup(function)` has a function
of no arguments called once when its component ends. The body of the sketch ends
when that is closed or started again, when a save has had it run again and that
new run has drawn, and also when it raises after that line. A row ends when it is
gone, and before the body it is in does. The last one given is called first, and
one that raises stops none of the others. By then the things that ended stand nowhere, those of a
row that is gone and those of a run whose place a new one has taken, so `card.bounds` is
refused in such a function, though not in one that is called as the sketch is closed. Ask in the body for
`at = use_bounds(card)` and read `at().width` there: over a save that is where the card was seen last, and in a row that is
gone it is zeros.

```python
from sigil import on_cleanup, sketch
from sigil.elements import box, text

@sketch
def notes():
    file = open("notes.txt", "a+", encoding="utf-8")
    on_cleanup(file.close)
    file.seek(0)
    return box(text(file.read() or "Nothing written"), padding=40)
```

**A mistake is told by the lines of the sketch.** Where the line itself is wrong
it is raised there, as `box(widht=3)` is. What comes to light only later, as the
page is mounted, laid out or drawn, names the line that made the thing, below
that of the component's caller, and none of the package's:

```
ValueError: on a box under BoxLayout: 'wide' is not a value of 'width'
made here:
  File "page.py", line 9, in page
    return box(card("Drums"), background="#101820", color="#e6edf3")
               ~~~~^^^^^^^^^
  File "page.py", line 5, in card
    return box(text(title), width="wide", padding=16)
```

- A word that was assigned names the line of the assignment, where nothing could
  tell there: of a thing that stands nowhere yet, and of a signal that comes to a
  wrong value in some later frame. That is so of every word, `align_items`, `margin_top`
  and the values in a `starting_style` among them, and of no other word that the error
  only quotes. In a scene two words may be at odds, as the `inner_cone_angle` of a light
  that is wider than its `outer_cone_angle`: that names the line of the one that was
  assigned last, or that changed.
- A word that `replace` or `placed.set` gave an element names the line of that call.
- What a rule states names the line of the rule, and a place that a layout of your own gives
  wrongly that of its `arrange`. A size that a kind of your own measures wrongly names that
  of its `measure`.
- A computed that raises names its own line, and then that of the thing that follows it,
  in a scene as on a page.
- What a row's component raises, or a thing in it is refused, names the `each` or the
  `when` too, and so does what is wrong with the list itself: an item that cannot be
  hashed, or a computed of the list or the condition that raises. A component that answers
  what is no child names the line it begins on.
- What a handler raises names its own line, and then where it was assigned or, given with
  the call, where its thing was made.
- A word of a rule that is like one that something declares, as `widht`, is warned of once,
  with the line of the rule, as its stylesheet comes into force, though no element matches it
  yet. An element that is matched and does not take it is what raises.
- One mistake that many things show, as a signal of a wrong value that each of a
  hundred boxes follows, or a misspelt word in the component of a hundred rows, is told
  once, with how many others it is of and the first few of these rows by their items.
  Of many that say different things, as of a hundred rows that fail each by its name, the first five are
  told and the others counted.
- A sketch that returns no element, as where its `return` was forgotten, names the line
  its function begins on, and a thing made at the top of the file that of its call.
- After a save that moves the lines and changes nothing that ran, what goes on being told,
  as of a row that is left out, names them where they are now.
- While a save that does not run is on disk, what runs goes on being told by its own
  lines, as they were read when it was run, and those of the file may be others.
- In a class, an element named so is the one that `draw` or `setup` wrote, by its own
  line alone.

`python -m sigil watch` shows this under the picture and prints it, `render` and
`plates` print it, and `sigil.testing.mount` raises the error with those lines
among its `__notes__`, where pytest shows them. A thing notes its line as it is
made, four calls at the most, and holds nothing of what those calls held.

**What is to be done once a value is another** is given to `sigil.effect`, by the
signal or the computed that it goes by. A line is opened by its address, and closed
where the address is another; a sound is played as a level is crossed:

```python
from sigil import effect, sketch
from sigil.elements import box, column, text
from sigil.signals import computed, signal

@sketch(size=(640, 360))
def line():
    address, level, notes = signal("studio"), signal(0.2), signal([])

    @effect(address)
    def listen(now):
        notes.set([*notes(), f"{now} opened"])
        return lambda: print(f"{now} closed")     # called before the next is opened, and at the end

    is_loud = computed(lambda: level() > 0.8)

    @effect(is_loud, defer=True)                  # not for what it is at the start
    def tell(now, before):
        print("loud" if now else "calm")

    return column(text(computed(lambda: ", ".join(notes()))), box("hall", on_click=lambda: address.set("hall")),
                  background="#101820", color="#e6edf3", padding=40)
```

- **It is called once in a frame, with the new value and the one before,** whatever
  number of writes there were between. The first time, before the first picture, the
  one before is `None`; with `defer=True` that first call is left out, and the value
  the source has then is the one before of the next. A function that takes one
  value is given the new one, and one that takes none is given nothing.
- **A parameter with a default is not given,** so that `lambda now, name=name: tell(name, now)`,
  written in a loop, keeps its name. To hear of the value before write `def listen(now, before)`:
  in `def listen(now, before=None)` it is `None` each time.
- **An equal value is no change,** as anywhere: a signal that is written and
  written back within a frame calls nothing. A list that is another counts, though it is
  equal; a computed that comes to an equal one is no other. So the condition goes into a
  computed, as `is_loud` above, which is another only where the level is crossed.
- **Only the source is followed.** What the function reads beside it is read as it
  is, and calls nothing when it changes. For two sources take one of both,
  `effect(computed(lambda: (address(), port())), listen)`.
- **It answers what ends what it began:** a function of no arguments, as
  `return file.close`. That is called before the function is called again, and at the end
  of the component, among what `on_cleanup` was given there, the last first.
  Anything else it answers is let go of, but for a coroutine, which would never run,
  and a thing with a `close` that was not called for: those are refused.
- **Everything stands when it is called:** rows have come and gone, the page is laid
  out as this picture has it, and nothing is drawn. So `card.bounds` in it is where this
  picture shows the card, and `use_bounds(card)` is a source too. What it writes and
  assigns is in this picture: rows, live values and the layout are brought up for
  it, and the functions whose sources are others by that are called too. In the first
  picture nothing that it assigns takes a transition.
- **Two that write each other's source** are called until neither is another. Those that
  still are after 100 rounds are left as they are by then, go on in the next frame, and
  are warned of once, with the line of each, and those of many rows that are written on one line
  with that line once. A value that comes from another is a computed,
  which can have no such round.
- **It is of the component whose body it is in.** One of a row rests while the row is on
  its way out, and acts for what changed meanwhile if that is back; it ends as the row does.
- What it raises is told with its line and with that of the `effect`, all others of that
  frame are called all the same, and the next frame goes on. It makes nothing, as a
  function under `@use_frame` makes nothing. A save that alters it alone goes on
  with the new one from the next change; one that runs the body again calls it afresh.

**What is to be done once, as it is mounted,** is given to `sigil.on_mount`: to
measure a thing and settle something by it, to say that the page is there. The body
runs before anything stands, so a thing has no place there and `card.bounds` in it is
refused. In a function given to `on_mount` everything has one:

```python
from sigil import on_mount, sketch
from sigil.elements import box, column, text

@sketch(size=(640, 360))
def titles():
    names = [text(name, font_size=32) for name in ("Drift", "Interlude", "Ember")]
    bar = box(height=4, background="#e4002b")

    @on_mount
    def fit():
        bar.width = max(name.bounds.width for name in names)

    return column(*names, bar, align_items="flex-start", background="#f5f5f2", padding=40)
```

It is called once, before the first picture, and what it assigns is in that picture,
without a transition. That of a row is called before the first picture the row is in, and
not again where the row comes back while it is on its way out. It takes nothing, may
answer what ends what it began, as a function given to `effect` may, and is called with
those in the order they were written. What is to go on following a thing is
`use_bounds(thing)`: a text that is another later has another width, and this is not
called for it. The name is that of Solid 1's `onMount`; that it may answer a cleanup is
Solid 2's `onSettled`.

**What fails by itself** is given to `error_boundary`, with what stands there
instead. With none a part that raises holds the whole picture, which stays the last that
was right, and the error is reported. With one everything beside the part goes on:

```python
from collections.abc import Callable

from sigil import sketch
from sigil.elements import Element, box, column, row, text
from sigil.signals import computed, error_boundary, signal

@sketch(size=(640, 360))
def meters() -> Element:
    levels = {"bass": signal(0.4), "treble": signal(0.7)}

    def meter(name: str) -> Element:
        return row(text(name), box(width=computed(lambda: 300 * levels[name]()), height=8, background="#e4002b"),
                   gap=16, align_items="center")

    def broken(error: Exception, try_again: Callable[[], None]) -> Element:
        return row(text(f"No meter: {error}"), box("Try again", on_click=try_again), gap=16)

    return column(error_boundary(lambda: meter("bass"), broken), error_boundary(lambda: meter("treble"), broken),
                  background="#101820", color="#e6edf3", padding=40, gap=16)
```

- **It takes a component and a fallback,** as `when` does, and is written where the part is to
  stand, on a page or in a scene. Both run once, as any component does. The fallback
  is given the error and a function that tries again, or the error alone, or
  nothing, by how many arguments it has. One with a default is not given, as in `effect`: write
  `def broken(error, try_again)`, since with `try_again=None` it has nothing to call.
- **It covers what is of the part:** the body, a computed or another value shown in it, a
  drawing and a step of `paint=`, a function under `@use_frame`, one given to `effect` or
  `on_mount`, and a handler of a thing in it. So it is for the components called in its
  body, and for the rows of a list there once they stand. The things
  have to be made in the component: one that is made outside and only shown in it is laid out and drawn in the
  part, but the functions of its own body are of that.
- **The part ends, and then its fallback is made,** in the frame in which it failed,
  so the picture of that frame has the fallback and never half a part. Its cleanups are called and its
  things are gone at once, with no `ending_style`, and what it raises as it ends is
  told with the error. What failed as it was drawn has the page laid out and drawn
  again for that very picture. A drawing in which nothing is another is not run again. A part
  in a row that is on its way out ends as well, and the row goes on leaving without it; if that is
  back, the fallback is there.
- **Trying again runs the component once more,** from its beginning, in the frame in which
  it is asked for, so a click that asks has the part back in the very picture that follows it. Signals made in it
  begin anew; what is to last is made outside. Where it fails again its fallback is
  made anew too. `try_again` is called by a handler, a function of a frame or an effect; in the body of
  the fallback it is refused, and once that fallback is gone it does nothing.
- **The fallback stays until `try_again` is called,** also where the value that failed is right again. React and
  Solid 1 have it so; in Solid 2 the part comes back by itself, as here a row does that was left out
  for a value it shows. To have a part tried whenever something is another, give that to an effect in the
  fallback, `effect(address, try_again, defer=True)`: `defer=True`, since what it is now is what failed.
- **A part is tried once in a frame at the most.** One that is asked for in the very frame in which it
  failed is tried in the next, and the fallback stands in the picture between. So a
  fallback that waits for something may ask in every frame, `use_frame(lambda frame: try_again())`, or
  by `on_mount(try_again)`: the part is run once a frame for as long as it fails,
  and is there in the first in which it can be. What costs more than that is
  tried as a clock says, `if frame.time > failed_at + 1: try_again()`, with `failed_at = time.peek()` in the body of the fallback.
- **What the fallback raises goes to the next boundary out.** One boundary inside
  another takes what is of its own part, so the smallest part gives way. With none further out it is
  reported as anywhere else.
- **A row that fails as it is made stays a row that is left out.** The boundary round its list does
  not hear of it. For a fallback in the row's own place have its component answer
  one, `each(names, lambda name: error_boundary(lambda: meter(name), broken))`. What is wrong with
  the list itself, an item that cannot be hashed or a computed that raises, is of
  the part the list is in. A sketch does not start with a row that fails, in a boundary
  too; with a part that fails it starts, with the fallback.
- **It is warned of once for each line that raised,** with that and what was raised, since a
  fallback is easily taken for the picture that was meant. A host does not report it as a failure, for
  the sketch goes on. A save that mends the part runs the body again and so the part.

It is React's error boundary and Solid's `ErrorBoundary`, whose `fallback` is given the
error and a `reset`, which is `try_again` here. Two things go beyond both. A function of a frame is
covered, since here a part is as much what moves as what it is made of. So is a
handler: theirs is not, as a click that fails leaves a page as it was. Here
a handler writes what the pictures are made from, and may have stopped between two
writes that belong together. Where a click may fail and the part is to go on, write `try` in the handler.

`sketches/live_values.py` has an effect that opens and closes, one that tells of a crossing
and a thing measured as it is mounted, and a part that fails, in each of the places it can, and is tried again.

**Which to write.** What is shown and follows from a value is a signal or a computed,
where it is shown, and is no function of a frame at all. What moves by the clock is
under `@use_frame`; what adds up over time, as a simulation does, is under
`@use_frame(time_step=)`. Both run in every frame before anything is laid out, and decide
what this frame shows. An `effect` runs only in a frame in which its value is another, after
the layout: it is for what is outside the picture, a file, a line, a sound, a
program, and for what has to be measured to be placed. What a click does is in its
handler, which knows of the click.

It is Solid 2's `createEffect`, which takes the source and the function apart as this
does, with `defer` from Solid's `on`. There what the source is made of runs the function
again though it comes to something equal; here an equal value does not.
It differs from React's `useEffect` in that no list of what it reads is kept, and that it is
called before the picture and not after.

The decorator takes the same settings as over a class but `time_step`, since a
function has no `update` and gives each of its steps a length of its own. `sketches/hello_function.py` is a small one to
start from.

### What a thing hears

What is to be done when something happens to a thing is a function, given to it
by the word for what happens:

```python
from sigil import sketch
from sigil.elements import Element, box, rule, text
from sigil.signals import signal

SHEET = [rule(".button", padding=12, border_radius=6, background="#e4002b", color="white")]

def counter() -> Element:
    count = signal(0)
    return box(text(count, " clicks"), classes="button",
               on_click=lambda: count.set(count() + 1))

@sketch(size=(640, 360))
def page() -> Element:
    return box(counter(), counter(), stylesheet=SHEET, padding=40, gap=16, align_items="start")
```

Every element is given one so, and in a scene every body, `group(...)` and
`instances(...)`, and an element of a kind of your own without its declaring it.

| Word | When it is called |
| --- | --- |
| `on_click` | the main button was pressed and let go over it |
| `on_double_click` | that happened twice within half a second, at about one place |
| `on_pointer_down`, `on_pointer_up` | any button went down, or came up, over it |
| `on_pointer_move` | the pointer moved over it |
| `on_pointer_enter`, `on_pointer_leave` | the pointer came over it, or left it |
| `on_wheel` | the wheel was turned over it |
| `on_key_down`, `on_key_up` | a key went down, or came up, wherever the pointer is |

- **It is called with what happened, or with nothing,** as it asks:
  `on_click=lambda: count.set(0)`, and `on_click=lambda event: print(event.x)`.
  A function whose parameters all have defaults asks for nothing, so
  `lambda row=row: choose(row)`, written in a loop, is called with its row.
- **It is assigned later like anything else**, `button.on_click = undo`, and
  `None` takes it away. That states and draws nothing: the next click calls the
  new one. What was given is read back by the same word.
- **It is a function and no value**: `on_click=count` for a signal, and
  `on_click=grow()` for a function that was called already, are refused with what
  to write. So is an `async def`, and a function with a `yield` in it, which nothing
  would wait for: what goes on over time is done by a function under `@use_frame`.
  `onClick` and `on_clicked` are refused with `on_click`, and a word that has none here with
  the way: `on_context_menu` is `on_pointer_down` with `event.button == 2`, and React Three
  Fiber's `onPointerMissed` is the `on_click` of the scene or the page, whose
  `event.target` is then that itself. A rule states
  none and refuses each of these words, and a light and a camera, which nothing points at, take none.

**Everything under the pointer hears, the nearest first.** An event goes to the
thing that is seen at that point, as `elements_from_point` has it, then to what
holds that, and so on out to the page; then to the next nearest thing behind it,
and what holds that. So what holds two things that are both under the pointer
hears twice. A thing that has no handler hides nothing: what is behind it hears.
One handler ends it for all that would come after it, whatever holds the thing and whatever
is further back, with `event.stop_propagation()`:

```python
from sigil import sketch
from sigil.elements import Element, box, text
from sigil.events import PointerEvent
from sigil.signals import signal, when

@sketch(size=(640, 360))
def page() -> Element:
    is_open, said = signal(False), signal("nothing yet")

    def close(event: PointerEvent) -> None:
        event.stop_propagation()
        is_open.set(False)

    def note() -> Element:
        return box(text("Click to close"), position="absolute", left=200, top=120, padding=40, background="white",
                   color="black", on_click=close)

    return box(text(said), when(is_open, note), background="#101820", color="white", padding=40,
               on_click=lambda event: (said.set(f"opened at {event.x:.0f}, {event.y:.0f}"), is_open.set(True)))
```

- **The event**, a `sigil.events.PointerEvent`, has `x` and `y` on the page,
  which is what `thing.to_local` and every other question of a place take;
  `current_target`, the thing whose handler this is, and `target`, the nearest one, that the
  event set out from; `button`, 0 for the main one, 1 for the middle one and 2 for
  the second; `pressed`, whether one is held; `movement_x` and `movement_y`, how
  far a move went; and `shift_key`, `ctrl_key`, `alt_key` and `meta_key`. A
  `WheelEvent` has `delta_x` and `delta_y` too, in pixels, more than 0 to the right
  and down. A `KeyboardEvent` has `key`, as `frame.keys` names it.
- **A click is of what was under both the press and the release.** Pressed on one
  button and let go on the next, neither is clicked, and the row that holds them is.
- **Coming and leaving are told to each thing by itself**, once: `on_pointer_enter`
  when the pointer comes over it or over anything in it, `on_pointer_leave` when it is over
  neither. What the pointer leaves is told first, then what it comes over, then
  the move, so `on_pointer_leave=lambda: chosen.set(None)` beside
  `on_pointer_enter=lambda: chosen.set(row)` never leaves the next row unchosen. Each time the
  nearest is told first.
- **A thing that goes is told nothing**, as in React Three Fiber: where the row under the
  pointer is taken away, `chosen` still has it. Clear it where the row is taken from its list,
  or in the row's own component: `on_cleanup(lambda: chosen.peek() == row and chosen.set(None))`.
- **To have the nearest alone be lit**, end its coming: `event.stop_propagation()` in the
  handler of `on_pointer_enter` keeps the pointer from whatever would come after the thing,
  what holds it and what lies further back, for as long as it is over the thing. Those
  hear no coming and no move, and one that was come over is told in that very
  call that it is left, so end the event first and write the signal after.
- **No thing has the keyboard to itself**, so each that has `on_key_down` hears
  every key, once when it goes down however long it is held.

**A body of a scene is a thing among the others.** Where a scene is under the
pointer the bodies there hear, the nearest to the camera first, each followed by the groups it is
in, the scene, and what holds that on the page. A box laid over the scene hears before
all of them, and one behind the scene after them. A component of a body is written
as one of a box is:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import Element
from sigil.signals import computed, signal
from sigil.world import Body, camera, cuboid, directional_light, material, scene

def cube(x: float) -> Body:
    hovered, active = signal(False), signal(False)
    body = cuboid(1, 1, 1, position=(x, 0, 0),
                  scale=computed(lambda: 1.5 if active() else 1),
                  material=material(computed(lambda: "hotpink" if hovered() else "orange")),
                  on_click=lambda: active.set(not active()),
                  on_pointer_enter=lambda: hovered.set(True), on_pointer_leave=lambda: hovered.set(False))

    @use_frame
    def turn(frame: Frame) -> None:
        body.rotation.x += frame.delta

    return body

@sketch(size=(640, 360))
def cubes() -> Element:
    return scene(cube(-1.2), cube(1.2), directional_light(direction=(-1, -2, -2)), camera((0, 0, 5)))
```

It is React Three Fiber's first example, and `sketches/point_and_press.py` puts eight
things under five touches and writes down what heard each of them, and in what order.

- **The event says where the body was met**, as `scene.raycast(x, y)` does, to the
  body and to all that holds it: `event.point` and `event.normal` in the scene, and
  `event.distance` from the camera. They are `None` of what lies on the page, and once
  a thing is left.
- **Many of one body**, `instances(...)`, have one handler, and `event.instance` is which
  of the places it was. Each place is come over, left and clicked by itself: pressed on one and
  let go over another, neither is clicked, and the group that holds them is. The body given to
  `instances` takes no handler.
- **A light and a camera hear nothing**, and a page that a body wears is not
  reached through the body: the body is what hears.

**A drag keeps the pointer.** A pointer that is moved fast leaves the thing it drags, and that
would hear no more of it. `event.set_pointer_capture()`, asked for while a button is held, has the
thing whose handler that is hear every move, every other button and the release, wherever they are. What
holds the thing hears them after it, outward until `event.stop_propagation()`, as it hears everything else,
and nothing that does not hold it hears them:

```python
from sigil import sketch
from sigil.elements import Element, box
from sigil.events import PointerEvent

def piece(left: float) -> Element:
    def drag(event: PointerEvent) -> None:
        if event.has_pointer_capture():
            it.translate_x += event.movement_x
            it.translate_y += event.movement_y

    it = box(position="absolute", left=left, top=120, width=80, height=80, background="#e4002b",
             on_pointer_down=lambda event: event.set_pointer_capture(), on_pointer_move=drag)
    return it

@sketch(size=(640, 360))
def page() -> Element:
    return box(piece(120), piece(320), background="#f4f2ed")
```

`sketches/collisions_function.py` has its pieces taken hold of so. The pointer
is let go as the last button that is held comes up, by `event.release_pointer_capture()`, and when
the thing or what holds it leaves. What was pressed and kept and is let go over the same
thing is clicked, and then what holds it. `event.target` is the thing that keeps it. While it is kept nothing is come over or left, and `:hover` stays
where it was. Of a body `event.point` is where it is met while the pointer is over it, and
`None` elsewhere. The DOM and React Three Fiber have the three on the element; here
they are asked of the event, which says for which thing.

**A look that follows the pointer needs no handler.** In a stylesheet `:hover` holds
for what the pointer is over and `:active` for what the main button is held down on,
and a `transition` goes from one look to the other:

```python
from sigil import sketch
from sigil.elements import Element, box, rule, text

SHEET = [
    rule(".button", padding=12, background="#e4002b", color="white", transition="background 0.2s"),
    rule(".button:hover", background="#ff5a4e"),
    rule(".button:active", background="#141410"),
]

@sketch(size=(640, 360))
def page() -> Element:
    return box(text("Press", classes="button"), stylesheet=SHEET, padding=40, align_items="start")
```

They hold for exactly the things that would hear the coming of the pointer and the
press, so what is lit and what answers are never two things. That is wider than the web's
`:hover` where things lie over each other: there the front one alone has it with what
holds it, and here what is behind has it too. Where a handler ends the coming, or the press,
what would have come after it has no `:hover`, or no `:active`, so a dialog that is to hide what is under
it ends both.

**`pointer_events="none"` has the pointer pass over a thing** and all in it, as if it
were not there, so what is behind it is met: a grain laid over a page, a label over a
scene. One inside that says `pointer_events="auto"` is met all the same, and what
holds it hears that. It is CSS's word, taken by an element, a rule, a body and a group,
and may follow a signal. What is asked is no event: `elements_from_point` and
`scene.raycast` go on answering such a thing. A sketch that is a class hears no
events and asks its tree what the pointer is over, so `tree.hit_test` passes over it.

| When | What runs |
| --- | --- |
| something happens | nothing yet: it waits for the next frame |
| a frame begins, before the time is told and before any function under `@use_frame` | the handlers of all that happened since the last one, in the order it happened, each press, release, click and key by itself; only moves that follow one another are one |
| before each of those | what the one before it wrote is there: a dialog it opened is what a second click meets, and a thing it took away hears no more |
| before a press | the coming and the leaving that brought the pointer there |
| after a picture, at the start of the next frame | the coming and the leaving of what moved under a pointer that rests |
| a frame in which nothing happened | no handler; what is under the pointer is asked where the last picture was a new one and something hears of a coming or a `:hover` is stated, and otherwise nothing |

What a handler writes is in the picture of that frame. It changes what is there
and makes nothing, as what runs in every frame does; what comes and goes is shown by a
condition or a list. One that raises keeps none of the others from being called, and the frame
goes on: the functions under `@use_frame` are called and the picture comes, with what the handler
wrote until then. An error boundary round the thing takes what it raised. With none it is
reported after that, once while it goes on, by its own lines
and then those of the thing: which word it was given by, and where that was assigned or else where
the thing was made. That is so too where a function of the frame raises the same words on a line of its own.
Several that raise in one frame are one report. What was pressed, clicked or typed before a save and
was not handed on yet reaches nothing of the new version. Where the pointer is does: as
the body is about to run again what the pointer is over is told that it is left, and in the new version
that it is come over, where it still is. Should the new version fail, the one that goes on is handed all that
happened since, as if nothing had been saved, so a button that came up meanwhile is up there too.

This is React Three Fiber's way for a scene, and here it is a page's too, where it goes beyond
the web's: a browser tells the front element and what holds it, and nothing that lies
behind. The words are the DOM's, spelt for Python. `frame.pointer` and `frame.keys` are
there as before, for what asks in every frame.

### What a sketch is given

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

### A description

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
while a condition holds with `when`, as *A list and a condition* below tells. A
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

### What else `draw` shows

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

### Time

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

### Input

A host tells the session where the pointer is with `Session.pointer(x, y,
pressed)`, which keys go down and up with `Session.key(name,
pressed)`, and that the wheel was turned with `Session.wheel(delta_x, delta_y)`.
Another button than the main one is `Session.pointer(x, y, pressed, button=2)`.
The wheel and the other buttons reach the handlers of a sketch that is a function.
A sketch reads the rest in `update`. A press or a release belongs
to the first step after it: `just_pressed` is true in exactly that
`update`, however many frames or steps come between, and still true if
the pointer was let go before the step came. `draw` sees no edges.

## Drawing: `sigil.draw`

A `Graphics` is a surface and the verbs that draw on it, recorded into a
`Picture`. Lengths are units with y running down, angles are radians, and
state is a stack:

- the surface: `clear()` wipes it to transparent and `clear(color)` to a
  colour, and either puts the transform back

- paint: `fill`, `no_fill`, `stroke`, `no_stroke`, `stroke_width`,
  `stroke_linecap`, `stroke_linejoin`, `stroke_dasharray`, `fill_rule`; a
  paint is a CSS colour, numbers, a `Gradient`, an `Image`, a pattern of
  one, or a composition, and anything else is refused where it is given.
  `stroke([(paint, width), ...])` draws every outline once with each, the
  first on top, so `stroke([("gold", 5), ("black", 8)])` is a cased line;
  the pen's cap, join and dash are those of them all
- transform: `translate`, `rotate`, `scale`, `apply`, `reset_transform`,
  `push`, `pop`, and `with graphics.state():`
- shapes: `rect`, `square`, `circle`, `ellipse`, `line`, `lines`,
  `point`, `triangle`, `quad`, `polygon`, `arc`, `bezier`, `path`, and
  `begin_shape` / `vertex` / `quadratic_vertex` / `bezier_vertex` /
  `end_shape`. A circle is given by its middle and its radius, and an
  ellipse and an arc by a radius across and one down. The corners of a
  `polygon` are pairs, or an array of a row `(x, y)` each
- one mark many times: `instances(mark, position, rotate=, scale=, fill=,
  stroke=, opacity=, tint=, blend_mode=, stroke_scaling=)` draws a path, an
  image, a picture or another graphics at every row of an array, below
- layers: `with graphics.layer(opacity=, blend_mode=, blur=, shadow=, clip=,
  fill_rule=):` draws a group apart and composites it as one. `blur=` is the
  standard deviation of a Gaussian, and `shadow=` is `(x, y, blur, colour)`
  as CSS writes a shadow, whose blur is twice that deviation. `fill_rule=`
  says what of a `clip=` that crosses itself is inside it, `"nonzero"` or
  `"evenodd"`, whatever the pen's own `fill_rule` is. `blend_mode=` names
  how the group meets what is beneath it: a CSS `mix-blend-mode` name mixes
  their colours, `"plus-lighter"` sums them, and a 2D canvas's compositing
  name says which of the two shows. `"destination-out"` cuts the group's
  shape out of what is beneath and `"destination-in"` keeps what is
  beneath only inside it, which is a mask; `"source-in"`,
  `"source-out"`, `"source-atop"`, `"destination-over"`,
  `"destination-atop"` and `"xor"` are the rest. What is beneath is
  everything drawn so far in the enclosing layer, so a cut meant for one
  drawing is made inside a layer that holds that drawing alone. An
  `opacity=` beyond 0 to 1 is read as the nearer end, and a `blur=` that is
  below 0 or not finite is refused
- pictures and images: `image`, `draw`. `image` draws an `Image` at a
  place, stretched to a size if one is given. `source_rect=(x, y, width,
  height)` draws that part of its pixels, with nothing from beside the
  part at its edges, and `image_rendering="pixelated"` shows each pixel
  as a square where `"auto"` mixes neighbours. It draws a composition of
  `sigil.compositor` at the size it is given, which is the size the
  composition is made at. A maker is drawn as the composition that shows
  it, at the maker's own size when none is given. `draw` draws a
  `Picture`, or another graphics with whatever compositions it shows
- text: `text_style`, `text_align`, `text`, `text_layout`, `glyph` to
  place one glyph of a layout, `glyphs` to place many, and
  `text_on_path` to run text along a path. `text_style(font_family,
  font_size)` sets what text is drawn in, with `font_weight=`,
  `letter_spacing=` and the rest by name. `text` draws a string,
  set there and then, or a layout already set, so text that does
  not change is set once and drawn every frame; `text_align(text_align,
  text_baseline)` is which point of a string is put at the place given,
  `"left"`, `"center"` or `"right"` across and `"alphabetic"`, `"top"`,
  `"middle"` or `"bottom"` down; `text_layout` sets text
  without drawing it, and the layout it returns says how wide the text
  is. The fill paints the text, but for a span of a layout that states a
  colour, which keeps it. With `no_fill` a `text` is drawn in outline, with
  every stroke of the pen, its cap, join and dash. `glyphs` and
  `text_on_path` are always filled, in the layout's own colour where the pen
  has no fill. These verbs are the one way to draw text

`sigil.geometry.Transform` is a 2D transform as a value: `translate`,
`scale`, `rotate`, `skew`, `@` to combine, `inverse`, `apply`.

**Thousands of marks are one call.** `instances` takes a mark and arrays,
and draws the mark as if the pen moved to each place, turned, scaled and
drew it, in one operation with no loop in Python:

```python
import numpy as np

from sigil import Graphics, Path

graphics = Graphics(400, 300)
graphics.no_stroke()
chance = np.random.default_rng(1)
places = chance.uniform((0, 0), (400, 300), (5000, 2))
graphics.instances(Path.rect(-3, -0.5, 6, 1), places, rotate=places[:, 0] / 60, fill=chance.uniform(0, 1, (5000, 3)))
```

`position=` is a row `(x, y)` a place. `rotate=` and `scale=` are one number
for all or one for each, and `scale=` may be `(across, down)` for each. A
stroke is scaled with its mark, and with `stroke_scaling=False` it is as
wide on every mark as the pen draws it, and a gradient or an image it is
painted with stays where the pen is. Where the pen has several strokes each
is laid round every mark before the one over it, so marks that meet share
one casing, and a colour for each mark is that of the stroke on top, the
first. A path is drawn about its own origin in
the pen's paint, an image with its middle on the place and faded by
`opacity=`, and another
graphics or a picture as it was recorded, about its origin. `tint=` gives
each place a colour that all the mark paints is multiplied by, so a white
glow, a gradient or a sprite, takes any colour and keeps its fade. `fill=` and
`stroke=` give each place a colour of its own: an array of three or four
numbers from 0 to 1 a row, or a list of colours. `palette[index]` over an
array of colours is one from a palette.

`blend_mode=` is how each mark meets what is beneath it, the marks before it
among that, by the names `layer` takes: `blend_mode="plus-lighter"`
brightens where marks overlap. A name that changes what is beneath where the
mark is not, such as `"destination-in"`, is refused, and goes on a layer
round the whole call. A mark holds no layer of its own.

A path painted with a composition is a window onto it: the composition
stays where the pen is and each mark shows the part it lies over. A
graphics or a picture used as a mark may neither show a composition nor be
painted with one.

`graphics.lines(ends, stroke=, blend_mode=)` is the same for lines, each as
wide as the pen's stroke: a row `(x0, y0, x1, y1)` a line, or two points, so
the links of a cloth are `graphics.lines(cloth.positions[cloth.links])`.
`Path.lines(ends)` is the same lines as one path, and
`Path.polygons(corners)` many polygons as one: an array of shape `(n,
corners, 2)`, or a run of polygons that need not have as many corners as one
another. Many arcs of one sweep are an arc as the mark, each turned to where
it begins: `graphics.instances(shapes.sector(end=sweep, inner_radius=1,
radius=40), at, rotate=starts)`.

A gradient and an image go on past their edge as they are told to:

```python
from sigil import Gradient, Graphics, Image

graphics = Graphics(400, 300)
graphics.fill(Gradient.linear(0, 0, 20, 20, [("navy", 0), ("gold", 1)], spread_method="repeat"))
graphics.rect(0, 0, 400, 150)
checks = Image.from_rgba8(2, 1, bytes([255, 255, 255, 255, 0, 0, 0, 255]))
graphics.fill(checks.pattern("repeat", image_rendering="pixelated"))
graphics.rect(0, 150, 400, 150)
```

`spread_method=` is SVG's word on a gradient's three makers: `"pad"`, the
default, carries the end colours on, `"repeat"` begins them again and
`"reflect"` runs them back and forth. `image.pattern()` is the image as a
paint that repeats, and takes the same three words. An image's pixel is a
unit, laid from the pen's origin. A tile of any size, drawn rather than
given in pixels, is `sigil.fills.tile`.

`Gradient.linear` runs between two points, `Gradient.radial(x, y, radius,
stops)` outward from one, with `focus=(x, y)` the point its first colour
stands at when that is not the middle, and `Gradient.conic(x, y, start, end,
stops)` round one, clockwise from one angle to another in radians. An end
a whole turn, `math.tau`, past the start goes all the way round, and one
before it runs the colours the other way. Each stop is `(colour, offset)`,
the offset a number from 0 to 1, and a pair with the number first is
refused.

A `sigil.Path` is built by its makers (`rect`, `circle`, `ellipse`,
`polygon` and the rest, or `Path.from_svg`) or a verb at a time, and
every one refuses a number that is not finite by the name of its argument.
It answers what it is made of: `path.length()` and
`path.point_at_length(distance)`, the place that far along it and its
heading, `path.bounds()`, the `(x, y, width, height)` of the box round it,
`path.subpaths()`, each a path of its own, `path.is_closed()`,
`path.segments()`, SVG's letters with their numbers, and
`path.points(tolerance)`, the corners of the straight lines that stand for
its curves. `path.contains(x, y)` says whether a point is in the area it
fills, by `fill_rule="nonzero"` or `"evenodd"`, and `path.nearest(x, y)`
answers `(x, y, distance, gap)`: the place on it nearest a point, how far
along the path that is and how far from the point.

`path.transformed(transform)` is the path moved, by a `sigil.Transform`, by the
six numbers of one, or by a rule of your own: a function that says where each
place of the page goes, so that an outline is blown out, puckered, twirled or
bent. It is handed all the x and all the y of the path's places as two arrays
of NumPy's and answers two:

```python
import numpy
from sigil import Graphics, shapes

def twirled(x, y):
    turn = 1.2 * (1 - numpy.hypot(x, y) / 90)         # all of it in the middle, none at the points
    return x * numpy.cos(turn) - y * numpy.sin(turn), x * numpy.sin(turn) + y * numpy.cos(turn)

graphics = Graphics(200, 200)
graphics.translate(100, 100)
graphics.path(shapes.star(7, radius=90).transformed(twirled))
```

Sides and curves are cut first into pieces no longer than `step=`, a 64th of
the larger side of the path's bounds until given, so a straight side bends. Give
a shorter one to a rule that swings within less than that. A curve stays a curve,
a corner stays where the rule puts it, and a closed path stays closed. To move
a line by a distance along it and not across the page, see
`sigil.paths.displace`.

The values every module shares, `sigil.Path`, `sigil.Picture`,
`sigil.Gradient` and `sigil.Image`, are imported from the package
itself, not from the module that uses them.

## Text: `sigil.text`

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

## The glyphs of a text: `sigil.glyphs`

```python
from sigil import Graphics, glyphs, text

canvas, time = Graphics(640, 120), 0.4
line = text.layout("Each letter rises", font_size=48, font_weight=600)
for piece in glyphs.split(line):
    piece.draw(canvas, 20, 30, glyphs.enter(piece.index, time))
```

`split(layout, by)` parts a layout into its `"characters"`, `"words"` or
`"lines"`, once however often it is asked, so set the text in `setup` and
split it in `draw`. A letter with its marks is one piece, and so is a
ligature, unless the text is set with `font_feature_settings='"liga" 0'`;
white space is in none and takes no index. A `Piece` has its `glyphs`, the
`bounds` they take in the layout, its `index` and the `count` of all of them,
and of a letter the `word` it is in, counted from the start of the text, and
its `index_in_word`.
`piece.draw(graphics, x, y, move, fill=)` draws it in the pen's fill or
a paint of its own, `(x, y)` being the layout's top left corner. `tint=` is
a colour it is multiplied by, so a gradient or an emoji takes one.
`stroke=(paint, width)`, or a list of them with the first on top, outlines
it with the pen's join and cap; the line is over the fill, or under it with
`paint_order="stroke"`, and moves with the letter. With
`fill="transparent"` the line is all there is.
`piece.placed(move, fill=)` gives the glyphs to the pen's `glyphs` instead,
with no tint and no line. Both
take a `transform_origin=`, the point of the piece the move turns and
scales about: CSS's words, two lengths or percentages, or `"baseline"` for
the height, `"center baseline"`, which squashes a letter onto its line. Both take
`font_variation_settings=` too, where on the axes of a variable face the
piece is drawn, its line with it, in the room it was set in:
`f'"wght" {400 + 300 * swell}'` thickens a letter in a text set once.

A `Move` says how far from rest a piece is, in CSS's words: `translate`,
`rotate`, `scale` and `opacity`, about the piece's own centre unless told
another point, a `skew` of two angles at once, as CSS's `skew()` has it, and
`skew_x` and `skew_y`, one after the other, as its `skewX()` and `skewY()`.
An angle is a number of radians or text, `"12deg"`. Two at once are added,
and a part of one is it times a number.
Three functions of an index and a time answer one:

- `enter(index, time, start)` arrives from `start`, each piece `each`
  after the one before: `Move((0, 24))` rises, `Move((-32, 0))` slides,
  `Move(scale=0.3)` with `easing="back-out"` pops, and a `duration` of 0
  types. `origin=` is the piece the others follow: `"first"`, `"last"`,
  `"center"`, `"edges"`, both ends at once, or an index, and all but
  `"first"` and an index are told how many there are,
  `enter(piece.index, time, count=piece.count, origin="center")`. Hand it
  the time since the entrance began, or the time left to an exit.
- `wave(index, time, reach)` swings to `reach` and back past rest, and
  takes an `origin=` too.
- `jitter(index, time, reach)` trembles within `reach`. Held at one time
  it is a scatter: `enter(index, time, jitter(index, 0, Move((40, 40), rotate=0.4)))`.

In the first two `each` is a length of time of 0 or more, and so is the
`duration` of `enter`, whose `fade` is a share from 0 to 1. To run a wave
the other way, give `origin="last"` with the `count`. `each` may be a list
of when each piece sets out instead, as the words of a song do, and
`total=` with the `count` is the time from the first setting out to the
last, however many there are; one of the two is stated and not both. A
letter that follows the first of its word by the word's own cue is there at
`motion.stagger(piece.index_in_word, "50ms", cues[piece.word])`.

Any other is a move times a function of time, or one whose parts are:
`Move(scale=1.4) * motion.envelope(since)`, and
`Move(scale=squash(time - motion.stagger(piece.index, "30ms")))` where
`squash` is `motion.keyframes` over pairs. A colour that arrives in turn
is the `fill`, a `color.mix` by a `motion.tween`.

`scramble(text, time)` answers text, each letter of it drawn by chance
until it settles, for the pen, an element or a page to set; in a
fixed-width family the line keeps its place. `waiting=" "` leaves a letter
blank until its turn comes, `settle` is the share of its turn, from 0 to 1,
that a letter goes on changing for, or two shares, `settle=(0.35, 0.95)`,
for chance to give each its own between, and `origin=`, `each`, `total` and
`duration` are as for `enter`. `sketches/moving_type.py` shows each, and moves
written for one text: a sung line, and letters that give as bodies do.

## Pages: `sigil.page`

A page is a tree of elements styled by CSS. An element is a function
call: `div(...)`, `p(...)`, `h1(...)`, `row(...)`, `column(...)` and the
other HTML tags. Children are positional: lists and generators among
them are opened in order, a string or a number is text, `None`, `True`
and `False` are nothing, and a dict, a set and bytes are refused, as
`sigil.elements` takes children. Keyword arguments are CSS declarations
with underscores for hyphens, and a bare number is pixels where the
property takes a length:

```python
column(h2("Title", font_size=26), p("Body"), gap=14, padding=24, border_radius=16,
       background="linear-gradient(135deg, #356c69, #172b36)")
```

A value CSS does not accept is refused where it was written, naming the
element, the value and the property. `classes`, `id`, `key`, `attrs`,
`style` and `ref` are the element's own. A `key` is any value a dict
can hold as a key, and another is refused where it is written. A
`sigil.page.Ref` passed as `ref` answers `bounds`, which is
`(x, y, width, height)`, and `style(property)` after layout. `element.replace(width=60, padding=None)`
is a copy of an element with some of its declarations stated anew and those
given as `None` taken back, and leaves the element as it was.

`sigil.page.Page` is the document and a maker. A sketch makes one in
`setup`, `Page(width, height, stylesheet=...)`, hands it the whole tree
with `page.render(tree)` in every `draw`, and shows it by returning it or
stacking it. A sketch that is a function makes one in its body and returns an
element that shows it, `box(image(page))`, by the `image` of `sigil.elements`. The page changes only where the tree does. Children keep
their identity by `key`, then by position, so CSS transitions run across
frames on the sketch's clock, from the frame the tree changed in.

- `sigil.page.canvas(draw, **style)` is an element drawn by
  `draw(graphics)` on a `sigil.Graphics` the size layout gave it.
- `sigil.page.image(source, **style)` shows an `Image`, or a maker (a
  graphics, another page, a world) painted at the page's time.
- `sigil.page.html(markup)` takes a fragment of HTML as written.
- A page answers questions about the tree it was last handed:
  `bounds(selector)`, `style(selector, property)` and `count(selector)`.
  `Page.picture(tree, seconds)` paints one on its own, and
  `Page.from_html` reads markup.

A page is a whole number of units each way, from 0 to 2³² − 1: a
fraction of one is left out, and a width or height that is not a number
in that range is refused naming it. On a described page a box's width
includes its padding and border. A page made from HTML keeps CSS's own
rule.

A page is laid out by the page engine, a library built apart from the
extension and carried beside it in the package's wheel.
`sigil.has_page_engine()` says whether it can be loaded. Without it, making a `sigil.page.Page`
raises `RuntimeError` with where
the engine was looked for and how to build it. It is looked for at the
file `SIGIL_PAGE_ENGINE` names, then beside the package's extension, then
where `cargo build --release` in `sigil/engines/blitz` puts it in a
checkout.

## Values that change: `sigil.signals`

A signal holds a value that is written. A computed is a value worked out
from others by a function of no arguments, kept until something the
function read has changed. Both are read by calling them, and reading one
inside a computed's function is all it takes to depend on it:

```python
from sigil.signals import computed, signal

level = signal(2)

@computed                             # or computed(lambda: ...)
def label():
    return f"level {level()}"

assert label() == "level 2"           # runs the function
level.set(5)                          # runs nothing
level.set(6)
assert label() == "level 6"           # runs it once more, and not again until level changes
```

- **A write works nothing out.** `level.set(5)` marks what depends on the
  signal as out of date. A computed out of date runs when it is next read,
  so of several writes in a row the last is what it sees.
- **Writing what a signal holds already is no change**, and nothing that
  depends on it runs. An equal number, text, `None` or tuple of those is held
  already, and so is an equal one of whatever else cannot be altered, as a colour.
  Of what can be, a list, a dictionary, an array or an object of yours, only the
  very same one is: another is taken, and whoever read it runs again, though the
  two are equal. Python tells them apart by `hash()`, which refuses a list.
- **A list is replaced, never altered.** One altered in place is the same list,
  so nothing that read it is told: write another,
  `names.set([*names(), "Hat"])`. That is what to write too where a thing that the
  list holds was altered: `one.x = 10; balls.set([*balls()])`. `set` refuses the
  very list, dictionary, set,
  deque or bytearray it holds when that has another length than as it was written,
  since it was altered then; an alteration that keeps the length is not found.
- **A computed that comes to something equal disturbs nobody.** It runs, and what
  read it does not, whatever it answers: a list equal to the one before is no
  change there. So one that answers a list of things that were altered says
  nothing of it.
- **`equals=` has either compare otherwise.** `signal(samples, equals=False)` takes
  every write for a change, as for an array that is altered in place and written
  again, and `computed(function, equals=False)` every run. A function there is
  given the value before and the new one, at each write or run after the first, and
  answers whether they are the same:
  `signal(0.0, equals=lambda before, new: abs(before - new) < 0.01)`. Where they
  are, the value before is kept. What it reads is not followed. One that raises, or
  writes a signal, counts as a change, and is warned of once with its line. Over a
  function it is written `@computed(equals=False)`.
- **What a computed depends on is what it read the last time it ran**, so a
  branch not taken is not depended on. `level.peek()` reads one without
  depending on it, and `untrack(function)` runs a function at once and answers
  what it does, with nothing that is read in it depended on, however deep:
  `computed(lambda: count() * untrack(price))` runs again for `count` alone, with
  what `price()` comes to then. A signal may be written in it where it may be
  round it.
- **`set` takes the value, and never a function that works it out.** A read is of
  the value there is now, also straight after a write, so `count.set(count() + 1)`
  is all there is to say, and `names.set([*names(), "Hat"])` for a list. Where the signal
  holds a number, a text or a collection, a function that takes one value or none is
  refused at that line. One that takes more is a value like any other: a signal that holds
  the text of a colour takes a paint, `fill.set(lambda width, height: …)`. A function of one
  value that is meant itself, such as an easing, is handed over as
  `functools.partial(function)`. A signal that holds `None` or a function takes any.
- **A computed only reads.** In a sketch that is a function an element made
  inside it is refused too. Writing a signal inside its function is
  refused, and so is one that reads itself. What its function raises, each
  read raises, until something it read changes.
- **Nothing holds those that read it.** A computed is let go when its
  author lets go of it.

`Readable[float]` is a signal or a computed that answers a number: the class
both extend, for the annotation of a function that takes either, and for
`isinstance`. One of whole numbers serves there too. A plain function does
not, though it is called alike, since nothing tells when its answer changes.

**An argument that may be a plain value or a live one** is annotated with both,
`str | Readable[str]`, and read with `access`, which answers what a signal or a
computed holds and any other value as it is:

```python
from sigil import sketch
from sigil.elements import box, text
from sigil.signals import Readable, access, computed, signal

def loud(words: str | Readable[str]):
    return text(computed(lambda: access(words).upper()))

@sketch(size=(320, 160))
def words():
    live = signal("live")
    return box(loud("plain"), loud(live), background="#101820", color="#e6edf3", padding=40)
```

Whether it follows is up to who calls it: `loud("plain")` and `loud(live())` are
given a text and never change, and `loud(live)` follows the signal. So hand over
the signal itself. `access` is called where the value is made, in a
computed, a drawing or a function of a frame, and runs with that. Called in the
body it reads once, as `live()` there does, and is warned of the same. An
argument that is only passed on needs none of it: `text(words)` takes either.

A signal and a computed are neither true nor false themselves. `if level:`
and `level and box(...)` raise `TypeError`, and an editor marks the `if` as it
is typed: write `level()`. Nor is either a number: `level += 1`, and `dot.x += 1`
where x follows one, raise `TypeError` too, and `level.set(level.peek() + 1)` is
what they are to say. `==` asks whether two are the same one, so they
serve as keys of a dictionary.

Nor does either go into a text by an f-string or `format()`: `f"{count} pressed"`
raises `TypeError` at its line, since the text would have the signal's own name in
it and never change. `text(count, " pressed")` follows it, `f"{count()} pressed"`
has the value of that moment, and for looking at one `f"{count!r}"`, `str(count)`
and `print(count)` say what it is and holds. Those are for reading a program by, and
Python has no way to refuse them where a picture is meant: `"%s" % count`,
`str(count) + " pressed"`, `f"{count!s}"` and a `string.Template` give the page the text
`Signal(3)`, which never changes. Write `count()` there too, inside a computed.

None of the three is to be extended, and a class that does is refused where
it is written. A class with more to it holds a signal or a computed, and
gives that one: `box(width=dial.level)`.

**Signals belong to the thread that runs the sketch.** Read or written on another, a signal and a
computed raise `RuntimeError` at that line and stay as they were, since a frame may be in the middle of
reading them. They are known by the thread that made them, so one is made in the body or at the top of a file, and one that
another thread made is refused where the sketch reads it. What another thread has to say is brought over by a feed:
`Feed(source, on_message=lambda message: level.set(message.data))`, as *Messages from outside* tells, where
`source` starts the thread. So `computed` takes no `async def`, which it refuses where it is given: what
that answers is only to be waited for. The things of the tree, `label.content = "on air"`, are of the sketch's
thread too, but nothing refuses it where another assigns to them: what a frame that is being drawn then
shows is not said.

Signals, computeds, `untrack` and `equals=` are Solid's, and `access` is the word of
its companion library solid-primitives. What differs here from there, and why:

- `set` takes no function of the value before, where a setter of Solid's does: Python
  has no way to tell such a function from one that is the value itself, and with
  `count.peek()` there is nothing it would say that a plain value does not.
- An equal value that a computed answers is no change, a list among them, and neither is
  an equal tuple written to a signal, where Solid asks by `===` whether the two are the very
  same one: a function that answers a list or a tuple makes another at every run, and what
  reads it would run again for nothing. `equals=False` has every one be a change.
- A signal is not written in a computed, in an `untrack` there no more than outside
  it, where Solid allows it: a computed runs when it is read, so when the write would
  happen, and whether, would be up to who reads.
- An argument of a component is the plain value it is called with, where a property in
  Solid is read anew each time it is asked for: a call in Python works its arguments out
  first, and nothing stands between that and the function. So a live one is handed over
  as the signal itself, and `access` reads either.

`each(items, component)` and `when(condition, component)` of the same module
answer computeds too: of what a component makes for every item of a list, and
of what one makes while a condition holds. *A list and a condition* below
tells of them.

Elements take both where a value goes, as *An element that follows a signal*
tells. A function alone is not followed, and `width=lambda: count() * 2` is refused
where it is written: wrap it, `width=computed(lambda: count() * 2)`. Whatever else keeps something worked out from a value (a meter that
prints, a plot, a plug-in's drawing) follows the value the way the element
tree does, by a `sigil.signals.Watcher`:

```python
from sigil.signals import Watcher, signal

class Printed:
    """What a value reads as, worked out again only after it changed."""

    def __init__(self, source):
        self.stale = True
        self.watcher = Watcher(source, self.mark)

    def mark(self):                   # told, inside the write
        self.stale = True

    def line(self):                   # asked, whenever the line is needed
        if self.stale:
            self.stale = False
            self.kept = f"{self.watcher.read():.1f}"
        return self.kept

level = signal(1)
printed = Printed(level)
assert printed.line() == "1.0"
level.set(2)
assert printed.line() == "2.0"
printed.watcher.close()
```

`Watcher(source, notify)` listens from the first `read()` on. At the next
write that may have changed the value it calls `notify()`, once, and not again
until it has been read again. `notify` is called inside the write, so it only
marks something of its own and runs nothing an author wrote; a read or a
write of a signal in it is refused, and so is asking a tree that follows it
where something is. `close()` ends it, and one that is let go
of is closed. A layout and a kind of elements follow a value so as well, and
have the tree marked by what `notify` is given: `layout.rearrange`,
`placed.repaint` or `placed.remeasure`, which *Components* tells of.

## Components: `sigil.elements`

Sigil's own components are a tree of elements laid out in boxes and
painted by the drawing verbs. An element is a function call and a plain
value, not changed after it is made: setting anything on one is refused,
and another is described instead, or a mounted one restated with
`placed.set`. Only in the body of a sketch that is a function is it a thing that
is changed by assigning to it, as *A sketch that is a function* tells, and equal
to nothing but itself. `box(...)` stacks its children
downward, `row(...)` runs them across, `grid(...)` fills tracks,
`text(...)` is text. Children are
positional, lists and generators among them are opened in order, a
string or a number is text, and `None`, `True` and `False` are nothing,
so `condition and child` is a child or nothing; `0` and `""` are text. A
signal or a computed is whatever its value is, as *A child that is a
signal or a computed* below says. A
dict, a set and bytes are refused: the first two hold no children in an
order, and bytes are not text. Two elements are equal when they hold
equal children and state the same, each declaration as it is read:
`box(font_size=12) == box(font_size="9pt")`, and
`box(background=None) == box()`, since `None` for a declaration says
nothing, so a component hands on what it was given or was not. A component
is any function from data to an element:

```python
from sigil.elements import Tree, box, row, text

def channel(label):
    return row(text(label), key=label, padding=12, background="#203040")

tree = Tree(480, 180, padding=24, gap=12, background="#101820", color="#e6edf3")
tree.render([text("Signal", font_size=24), box((channel(label) for label in ("Red", "Green")), gap=8)])
```

Keyword arguments are declarations, of three groups:

- **Layout settings** belong to the layout that places the element, not
  to the element: it keeps them as written, a list as a tuple, and the
  tree's layout reads them. Under the layout a tree has when given none,
  `sigil.elements.BoxLayout`, they are CSS's box model with underscores
  for hyphens (`sigil.elements.LAYOUT`): `width`, `min_height`,
  `padding`, `margin`, `border_width`, `gap`, `align_items`,
  `justify_content`, `grid_template_columns`, `position`, `inset`,
  `overflow` and the rest, and `flex`, which an element takes for the three
  of them that it states and which is no name of its own there. A number is a length in the surface's units,
  text is CSS as written (`"50%"`, `"1fr 2fr"`, `"0 0 1px"`, a zero
  needing no unit), a tuple or a list is its parts in
  order, each a number or text. Of what one element states, a setting for
  one side stands over the one for every side, in whatever order they are
  written: `padding_left` over `padding`, `bottom` over `inset`,
  `column_gap` over `gap`. Of a border's widths, colours and styles, the one
  written last decides, and so it does of `flex` and the three it states.
  `flex` is how an element shares the room of the row or the column it is in,
  as CSS writes it: how much it grows, how much it shrinks and the size it
  does so from. `flex=1` has every element that says so take an equal part of
  the whole room, `flex="2 1 200px"` states all three, `flex="1 auto"` shares
  only what the contents leave, `"auto"` is `"1 1 auto"`, `"none"`,
  `"0 0 auto"`, keeps an element at its own size, and `"initial"` is
  `"0 1 auto"`, which is how one that says nothing is laid out. The size is a
  length, a percentage or a word such as `"auto"`, `"content"` or `"min-content"`,
  and not a `calc()`; what is none of them is refused where it is written. A number that is
  left out is 1. A size that is left out is `"0%"`: nothing of a row or a
  column that has a size, and in one as large as what it holds, where a
  percentage is of nothing, the size of the element's contents. So a card as
  tall as its text keeps a body of `flex=1, overflow="hidden"`, which
  `flex="1 1 0px"` would leave no height. The three are `flex_grow`,
  `flex_shrink` and `flex_basis`, each a word of its own. The surface is the tree's width by height at its
  corner, whatever its own declarations or a rule state of its size or where
  it stands; what it states inside it, such as `padding` or `gap`, it keeps.
  The box layout puts every edge it places on the whole unit of the surface
  nearest it, as Taffy rounds, so how wide a box comes out depends on where
  it starts: a box 10.4 wide is 10 wide where it starts at 0, and 11 where
  it starts at 0.4 and so ends at 10.8. A text's box is a whole number of
  units each way, so that rounded it is never smaller than what is set in
  it, and the text keeps the lines it was laid out with in the room it had
  before its edges were rounded, aligned in the room it is painted in. An
  element whose `position` is `"absolute"` leaves the flow, and its insets,
  percentages and size are measured against its containing block: the room
  inside the border of the nearest element it is in whose `position` is not
  `static`, or the surface when there is none. So a box that something
  stands freely in says `position="relative"`. `"fixed"` is measured against
  the surface whatever it is in. In a direction with no inset it stands
  where the box it is in would put it: at the start of a row or a column as
  its only child, or after what is before it in a `"block"`. It is painted
  with the box it is in, so that box's transform moves it and its `overflow`
  cuts it, and a transform makes no containing block, which are CSS's rules
  only where the box is positioned. A grid that holds nothing is as tall as
  the tracks it states. `align_items="baseline"`, and `align_self` on one
  element, stand texts on one line, by the first line of each or of what a
  box holds first; an element with no text in it stands on its bottom edge.
  Each box is on a whole unit still, so two lines agree to within one.
- **Paint** (`sigil.elements.PAINT`) is how the element is painted, and
  layout hears none of it. Its own box: `background`, anything a graphics
  fills with (a colour, a `Gradient`, an `Image` or its `pattern()`, a
  composition, or a surface a device is handed, as its name with its width
  and height), a fill laid against the box, or a list of any of these, with
  `background_blend_mode`, below; `border_color`, any of those but a fill
  laid against the box, and `border_style`, with `border_width`; `outline`
  and `stroke` with what goes with each, below; `border_radius`, and
  `corner_shape`, below; `box_shadow`; and `border_shape`, the outline all
  of those follow in place of the box. The group it makes with what is in it:
  `opacity` fades them as one, from 0 to 1, a number beyond either read as
  that end, as CSS reads it; `mix_blend_mode` names how they meet what is
  beneath, by the names `Graphics.layer` takes, `blur` blurs them by a
  Gaussian of that standard deviation, and `filter`, `backdrop_filter` and
  `mask_image`, below, are CSS's. Where they are painted: the transform
  declarations below.
- **Type** (`sigil.elements.INHERITED`) is what text is set in: `color`,
  `text_stroke`, `paint_order` and `text_shadow`, how its letters are
  painted; `text_align`, `text_align_last`, `text_justify` and
  `text_box_edge`, how its lines stand; and the style properties of
  `sigil.text.layout` (`font_family`, `font_size`, `font_weight`,
  `line_height`, `lang`, `font_kerning`, `font_smooth`, `text_orientation`,
  `text_combine_upright`, `text_autospace`, `text_autospace_size`,
  `hanging_punctuation`, `hanging_marks`, `mojikumi`, `line_margin`, `text_indent`,
  `white_space_collapse`, `text_emphasis`, `ruby_position` and the others), any of which may stand on a box for the texts in it. An element
  that states none has the value of the element it is in. The lines of a
  `text_decoration` are drawn with all the text in the element that states
  them instead, in its colour, whatever an element in it states, as for a span. So is
  `image_rendering`, how the pixels of images are shown, `pointer_events`, whether
  the pointer passes over it, and `variables`, below.

What an element declares stays as it was given. A list is held as a
tuple, and a dictionary, any other mapping and a `sigil.Path` as a copy,
however deep one is in another, so a sketch that edits its own afterwards
changes no element; an image, a maker and a function are held as they are,
and so is what the element shows. An element refuses to have anything set on
it, and its `settings`, `own`, `inherited`, `declared` and `options` refuse
to be written into.

A length is a number of the surface's units, which are CSS's px, or text
that names its unit: `"12px"`; `"12pt"`, a point being 96/72 of a unit;
`"1.5em"`, times the size of the element's own type; `"0.75rem"`, times
the size of the tree's root, the surface, which is 16 unless
`Tree(font_size=...)` or a rule that matches the surface says otherwise. In
`font_size` itself an em is times the size of the element it is in, and in
the root's own `font_size` an em and a rem are times 16. Every declaration
that takes a length takes these: the box layout's settings, several in one
text or a tuple (`padding="0.5rem 1.5rem"`, `padding=("0.5rem", 24)`) and
inside grid tracks (`"repeat(2, 10em)"`, `"minmax(4rem, 1fr)"`), and the
settings a kind starts its elements from; `font_size`, `letter_spacing` and
`word_spacing`, `text_decoration_thickness` and `text_underline_offset`, on
an element or a span, and a span's `vertical_align`; `line_margin`; `border_radius`; an
outline's, a stroke's and a `text_stroke`'s lengths;
`blur`; `translate_x`, `translate_y` and `transform_origin`; and the lengths
of a `Shadow`. A layout of a sketch's own is given its settings as written.
A percentage is taken in CSS's box properties, in `border_radius`, in `translate_x`,
`translate_y` and `transform_origin`, in a gradient's `at`, stops and `size`, in
`text_decoration_thickness`, `text_underline_offset` and `vertical_align`,
and nowhere else. `line_height` is a multiple of the size, a number, a
length as text, such as `"22px"` or `"1.5em"`, or `"normal"`, as tall as the
face asks and what text has unasked. A `letter_spacing`, `word_spacing`,
`line_margin` or `text_shadow` in ems is times the size of the element that
states it, and what is in that element inherits it in units. A span's
`font_size` in ems is times the size of the text or span it is in. When the
size an em or a rem is times changes, by a new description or by
`placed.set`, every length worked out from it changes too.

A number is anything Python counts as one (a `numbers.Number`), numpy's
and a `Fraction` among them, but not a truth value, `True`, `False` or
numpy's, in every declaration that takes one. Every number has a range:
it is finite and no further from zero than 2^24, however large an integer is written,
past which single precision no longer holds every whole number; and as
CSS has them, sizes, `padding`,
border widths, gaps, flex factors, grid tracks, `font_size`, `blur`, radii,
`line_height`, `font_stretch`, `horizontal_scale` and
`text_decoration_thickness` are zero or more, `aspect_ratio` is above
zero, and `font_weight` is from 1 to 1000. `letter_spacing`, `word_spacing`,
`margin` and the transform's numbers take either sign. A number out of
its range is refused with the declaration's name, where it is written,
or for a layout setting when the tree is rendered. A size a kind
measures its content as that is not two finite numbers is refused when
the tree is laid out, naming the kind, and a length it measures below
zero is none.

A keyword that nothing declares is refused where it is written, with the name
it is nearest to: `box(widht=3)` is told "'widht' is not something a box declares:
did you mean 'width'?". Of `vertical_align` and `initial_letter` it says that a span
states them. A name that some layout takes is refused when a tree mounts the
element under another, because that is when its layout is known, and so is any
name of an element made at the top of a file, where the layout may be written
further down. A paint or type
declaration, a span or a `Shadow` given a length that is not one is
refused where it is written, naming the declaration: `text("a",
font_size="big")` is refused by `text`. So is a `background`, `border_color` or
`color` that is not a colour or a paint (`background="#ff000"`), a fill laid
against the box given as a `border_color` or a `color`, which are not
laid against a box, a `mix_blend_mode` no layer has
(`mix_blend_mode="overly"`), a `font_family`, `font_variation_settings` or
`font_feature_settings` that is not text, `font_variation_settings` or
`font_feature_settings` that are not a list of settings as CSS writes them,
read whole (`font_feature_settings="liga"`), a word of a `font_style`, a
`text_decoration`, a `font_variant_caps` or another of the type that CSS or the
engine does not have, a `text_align` that is not `start`, `center`, `end`, `left`, `right` or
`justify`, and an image's `object_fit` that is not one of its four. A layout
setting is the layout's to read, so one it cannot take is refused when the
tree is rendered. `key` names an element among its siblings, and is any
value a dict can hold as a key; another is refused where it is written.

A layout says what it takes. `BoxLayout.settings()` lists the names, and
`BoxLayout.Settings` is a class with a field for each, so the same
settings can be written as one object that an editor or a prompt
completes: `box(layout=BoxLayout.Settings(width=120, gap=8))` is
`box(width=120, gap=8)`. A field of the object equal to the value it has
when unstated is not stated, whether or not it was written, so a rule or
the element's kind may still state it. To state that very value over a
rule, write it as a keyword, beside the object or without one. A setting
the element states, by its keywords or a rule, beats the same setting its
kind starts from, under any layout. CSS text the box layout has read once is
not read again while it is kept, and it keeps a bounded number, so a length that changes every frame
is read once a frame and does not grow what it keeps. The keywords that say
something of one another, those of the border, the outline and the
transition, are read once in the same way for each way they are written
in text and numbers, whatever else the element states beside them.

Declarations shared by many elements are written once, in rules. Every
element takes `classes=`: names in one text separated by spaces, or a
list of names, each a name a selector spells after a dot. A dictionary, by
itself or in the list, has a condition for each name, which the element
carries where that is true: `classes=["card", {"lit": level > 0.5}]`. They are part
of the element, so two that differ only in classes are not equal.
`sigil.elements.rule(selector, **declared)` makes a
`sigil.elements.Rule`, CSS selector text and the same declarations an
element takes, as the same keywords; a rule is a value and does not
change. A `sigil.elements.Stylesheet` is rules in order.
`Tree(..., stylesheet=...)` and any element's `stylesheet=` take a
stylesheet, or rules and stylesheets in a list, flattened in order with
`None` passed over, and a stylesheet applies to the element it is given to and everything in it:

```python
from sigil.elements import Tree, box, row, rule, text

tree = Tree(480, 180, background="#101820", stylesheet=[
    rule(":root", font_family="Inter", font_size="16pt", color="#e6edf3"),
    rule(".title", font_size=32),
    rule("text.title", color="#ff5a4e"),
    rule(".lit", background="#203040"),
])
tree.render(box(text("Signal", classes="title"),
                row(text("A"), text("B", font_size=10), classes="lit", padding=8,
                    stylesheet=[rule("text", color="#58a6ff")])))
```

A selector is a comma list of compounds, and a compound is a kind's name
(`text`, `box`, `row`, `grid`, `image`, `canvas`, or a sketch's own kind
by its `name`) or `*`, any number of `.name`, and `:root`, `:hover` and
`:active`. `:root` is
the element the stylesheet was given to; for a tree's stylesheet that is the
surface, whose own declarations are the tree's keywords. `:hover` and `:active`
hold for a thing of a sketch that is a function while the pointer is over it
or pressed on it, as *What a thing hears* tells. Any other form
(a combinator such as a space or `>`, another pseudo-class, an id, an
attribute) is not matched, and is refused when the rule is written,
saying which form it is.

A matching rule is as if its declarations were written on the element,
beneath the element's own keywords: they are sorted by the element's
kind and read as its own are. The element's keywords beat every rule, a
rule beats what the element's kind starts from. `None` on an element is as
if the name were not written, so what a rule says of it shows, and an
element that is to have none of what a rule gives states that:
`background="transparent"`, `padding=0`. `None` in a rule takes the name
back from the rules weaker than that one. As in CSS, what a stronger level
states of every side takes the place of what a weaker one says of one of
them: with `padding=10` on an element a rule's `padding_left` says nothing,
and `padding=None` in a stronger rule takes that back too. So do `margin`, `inset`, `gap`,
`overflow`, `border_width` and the others that state several at once, and
so does what `placed.set` states over what stood. Among matching rules the
more specific wins (its classes, `:root`, `:hover` and `:active` counted first, then its
kind; `*` weighs nothing; a comma list weighs the alternative that
matched), then the rule of the stylesheet given nearer the element, then the
later rule. Type a rule states is inherited as type written on the
element is, an em or a rem in a rule is resolved as if written on the
element, and a `font_size` any rule of the tree's stylesheet states for the
surface (a `:root`, a `box` or a `*` rule alike) is what a rem is times.

What an element reads when it is written, a rule reads when it is
written: a `font_size`, a spacing, an `opacity`, a colour, a
`mix_blend_mode`, a shadow, a transform, a `border_shape` or any type that
is wrong is refused by `rule`, naming the selector. A layout setting is the
layout's to read, so one a rule states is refused when the tree is rendered,
by the layout, naming the selector. What an
element is given beside its declarations (`key`, `paint`, `content`,
`options`, `layout`, `classes`, `stylesheet` and its children) is refused by
`rule`, saying what it is. The arguments of `text(...)` that say how it is
broken, such as `max_lines`, are refused of a text alone: by `rule` where
the selector names `text`, by `text(...)` in a `starting_style` or an
`ending_style`, and when the tree is rendered where a selector such as
`.note` matches one. A kind of a sketch's own may declare those names, and
rules state them for it as they do any other.

`placed.rules` are the rules that matched a placed element, weakest
first, so a sketch can show where a value came from; its `own`,
`settings` and `inherited` hold what they and the element came to, and
its `element` is what was written. Classes or a stylesheet stated anew, by
`placed.set` or a new description, restyle what they reach, and nothing of a
rule that no longer matches remains.

Matching costs a lookup, not a scan. A rule is read once, when it is
written, and a selector's text parsed once however many rules are
written with it, as a text of class names is checked once however many
elements carry it; each is kept up to a bound. A stylesheet is indexed
once, by the classes, kinds and `:root` its selectors name. What an
element's kind, classes and rootness match is kept while the same
stylesheets are in force, up to a bound, so classes made from data each
frame do not grow it without end. Past a bound, what has not been asked
for longest is let go: whatever a frame asks for again is kept as long
as it is less than half the bound, which is 16384 texts of each sort
and 1024 sets of classes. The same holds of the text and the whole
numbers an element or a span states its paint and its type by, each read
where it is written and kept under the name of its declaration, and of
the CSS text the box layout tries before it gives it to a box. What is
refused is not kept, and is refused again wherever it is written. A
stylesheet built anew each frame but equal to the last is not indexed again.
What a mounted element matched is kept with it too, while the stylesheets in
force, its kind, its classes and whether it holds a stylesheet are the same,
so stating it again looks nothing up however many sets of classes the tree
holds. An element where no stylesheet is in force is styled by its own
keywords alone. Selectors that name where an element stands among others are
not matched.

`variables` are CSS's custom properties: values an element or a rule names
for whatever is in it, taken by `sigil.elements.var(name, fallback)`
wherever a declaration takes a value, a part of a list or a value of a
dictionary:

```python
from sigil.elements import Tree, box, row, rule, text, var

tree = Tree(480, 180, variables=dict(accent="#61d9cc", gutter=12), stylesheet=[
    rule(".warm", variables=dict(accent="#efb87e")),       # what is in it takes the nearer one
    rule(".card", background="#203040", padding=(var("gutter"), 24), border=(1, "solid", var("accent"))),
])
tree.render(row(box(text("Signal", color=var("accent")), classes="card"),
                box(text("Noise", color=var("accent")), classes="card warm"), gap=var("gutter", 8)))
```

A variable is inherited, one stated nearer stands over the same name stated
further out, and the other names stay in force. Its value is read where it
is taken, so a length in ems is times the size of the type there, and may
take other variables; one that comes round to itself has no value. A name
with no value gives the fallback, and with no fallback the declaration is
as if it had been taken back, so a misspelt name says nothing of itself.
Paint, type and layout settings take one, those of a `starting_style` and
an `ending_style` too. One given to `text_decoration`, `text_emphasis` or
`white_space` holds all that the word states, `"underline wavy #ff0000 2px"`. One is not taken inside a `Shadow`, a `Stroke` or a
stop of a gradient, by a span, by the arguments that say how a text is
broken, by the shorthand `transition`, or within CSS text. A paint step
reads the ones in force as `placed.inherited["variables"]`. A variable
itself changes at once, whatever a `transition` names; a declaration that
takes one moves to its new value as to any other.

An element is painted in one order, each step over the one before: the
shadows its box casts outward, its background, the shadows cast into it, its
border, its own content (text, an image, a canvas), what it holds, its
strokes, then its outline.
What it holds is painted in the order described, except that under the
box layout a child with the greater `z_index` is painted over one with
the lesser, and is the one a point hits. `overflow="hidden"` cuts what
an element holds to the room inside its border, rounded as far as the
box's corners reach in, as CSS cuts to the padding edge, or to its
shape; what it holds is hit only inside that room too. `overflow_x` and
`overflow_y` say it for one direction each, and `overflow` for both where
they say nothing: `"clip"` cuts in its own direction alone, and
`"hidden"` or `"scroll"` in either direction cuts in both. An element with
`display="none"`, and everything in it, is neither laid out, painted nor
hit.

`border_radius` is one radius for every corner or, as CSS writes them, up
to four clockwise from the top left: `(8, 0)` rounds the top left and
bottom right. A percentage is of the box's width across the corner and of its
height down it, so `border_radius="50%"` makes a circle of a square box and an
ellipse of any other, whatever size it comes to. Radii too large for the box are scaled down together until
the two on every side fit it, and radii that fit are drawn as given. A
border lies between the box's outline and the edge inside it, whatever
width each side has: inside, a corner gives up the width of the side
beside it in each direction, so a corner between sides of different
widths is a quarter of an ellipse there, and one narrower than the
border is square.

An element draws three lines round itself. A border and an outline are
CSS's, and a stroke is SVG's:

```python
from sigil.elements import Stroke, box

box(border="1px solid #333b47")                           # every side
box(border_bottom=(1, "solid", "#333b47"))                # one of them
box(border_width=(2, 14), border_color=("#efb87e", "#8bd0bd"), border_style="solid dashed")
box(outline=(2, "dashed", "#e58f84"), outline_offset=4)
box(stroke="#8bd0bd", stroke_width=3, stroke_linecap="round", stroke_dasharray=(0, 8))
box(stroke="#8bd0bd", stroke_width=3, stroke_end=0.6)     # part of the way round
box(stroke="#8bd0bd", stroke_corners=12)                  # brackets
box(stroke=[Stroke("white", 1), Stroke("#e58f84", 5, align="outside")])
```

- **A border** has a width, a colour and a style on each side:
  `border_width`, `border_color` and `border_style` say up to four
  clockwise from the top, `border_top_color` and its like one, and
  `border` or `border_top` all three in one value, a width it leaves out
  being 3, CSS's `medium`. A style is `"solid"`, `"dashed"`, `"dotted"`,
  `"double"` or `"none"`, which has no width in layout either. A side is
  drawn where it states a colour or a style; unstated, the colour is the
  element's colour, `"currentcolor"`, and the style is solid, where CSS
  draws nothing. What is stated last wins, as in CSS: `border_color`
  takes the place of a weaker rule's `border_top_color`
- **An outline** is alike all the way round, lies over what the element
  holds and takes no room: `outline_width`, `outline_color`,
  `outline_style` and `outline_offset`, how far outside the element it
  stands, or inside it when negative
- **A stroke** runs along the element's outline, over what it holds, and
  takes no room. `stroke` is a colour, any paint or a fill laid against
  the box, and `stroke_width` (1 unstated), `stroke_linecap`,
  `stroke_linejoin`, `stroke_miterlimit`, `stroke_dasharray` and
  `stroke_dashoffset` are SVG's. `stroke_align` lays it `"inside"`
  the outline, on its `"center"` or `"outside"`

`stroke_start` and `stroke_end` are fractions of the way round, from 0 to
1, so a line that draws itself is `stroke_end` moving. A box's outline
starts at the left end of its top side and runs clockwise, and a shape's
starts where its path does. A part past 1 goes on from the start:
`stroke_start=time, stroke_end=time + 0.25` is a quarter that goes round
for ever. Dashes stay where they stand on the whole line, and
`stroke_dashoffset` moves them. `stroke_corners` draws that far either
side of each corner and nothing between.

A list of strokes lies the first on top. Each is a colour, a paint or a
`sigil.elements.Stroke`, whose parts are the same words without `stroke_`,
and what one leaves unsaid is what the element's own `stroke_width` and the
others say. Inside or outside a shape a stroke is one twice as wide, cut to
that side, so the round cap of a dash there is half of a larger one.

A colour, a `sigil.Gradient` or an image fills a box in the surface's
units from the box's top left corner, whatever size layout gives the box.
`sigil.elements.linear_gradient`, `radial_gradient` and
`conic_gradient` are fills laid against the box itself, worked out
when it is painted, as CSS lays `linear-gradient`, `radial-gradient` and
`conic-gradient`:

```python
box(background=linear_gradient("#ff5a4e", "#5ad1ff"))                    # down the box
box(background=linear_gradient("135deg", ("#ff5a4e", 0.2), "#5ad1ff"))   # toward the bottom right
box(background=linear_gradient("to top right", "#ff5a4e", "#5ad1ff"))    # corner to corner
box(background=radial_gradient("#ffffff", "#101820", at="left top", shape="circle", size="farthest-side"))
box(background=conic_gradient("#ff5a4e", "#5ad1ff", "#ff5a4e", start="90deg"))
```

A stop is a colour, or `(colour, place)` with the place a number, 0
where the colours start and 1 where they end, or a percentage; stops
given no place are spread evenly between the ones beside them. A stop
before 0 or past 1 stands where it is written, as in CSS: the box shows
the part from 0 to 1 of colours that run on beyond it, so
`linear_gradient("to right", ("red", -0.5), ("blue", 1.5))` starts a quarter
of the way to blue. Colours are mixed in sRGB with each multiplied by its
alpha. `linear_gradient` may start with the way its line runs: an angle
clockwise from straight up, in radians or CSS's text, or `"to"` and a
side or a corner; unsaid, the colours run down the box, and the line is
as long as it takes for the first and last colours to reach the corners.
`radial_gradient` spreads from `at`, a point written as `transform_origin` is
but with no em or rem, since a fill has no type, as
an `"ellipse"` of the box's proportions or a `"circle"`, out to the
`closest-side`, `farthest-side`, `closest-corner` or `farthest-corner`, or
as far as `size` says: one length is a circle's, `size="28px"`, and two are
an ellipse's, across then down, each a length or a percentage of the box,
`size=("60%", "40%")`.
`conic_gradient` turns round `at` from `start`. A place may be a length too,
such as `"12px"`, and on a `conic_gradient` an angle. `spread_method` is
what lies before the first stop and past the last: `"pad"`, their colours
carried on, `"repeat"`, the stops again, or `"reflect"`, back and forth.

**The box a fill is laid against is the element's whole box, its border
with it**: percentages, `closest-side`, the ends of a line and the corner a
drawing or a tile starts from are all of that, and the border is painted
over it. That is CSS's `background-origin: border-box`. CSS that says
nothing of it starts a background inside the border and repeats it beneath,
so round a border that is wide the same gradient comes out larger here. For
CSS's, state the border on one element and the background on one inside it,
with `width="100%"` and `height="100%"`.

CSS's own text states the same fills, repeating ones among them:

```python
box(background="repeating-linear-gradient(45deg, #ff5a4e 0 8px, #101820 8px 16px)")
box(background="radial-gradient(60% 40% at 50% 46%, #ff5a4e, #101820)")
box(background=linear_gradient("45deg", "#ff5a4e", ("#101820", "16px"), spread_method="repeat"))
```

A background may be several fills, a list with the first on top, or CSS text
of several gradients. `background_blend_mode` says how each meets those
beneath it, by the names of CSS's `background-blend-mode`: one for all of
them, or a list that is repeated where it is shorter. They are blended with
one another and never with what is beneath the element, which
`mix_blend_mode` is for.

```python
box(background=[linear_gradient("to right", "#ffffff66", "transparent"), "#8a3b2e"], background_blend_mode="overlay")
```

`background="currentcolor"` is the `color` in force where the element
stands, and `color="currentcolor"` that of the element it is in, which takes
a rule's colour back. A span's `color` and the colour of a `Shadow` are
colours, and refuse the word. A stop of a gradient laid against the box
takes it, in a `background`, a `stroke` and a `mask_image`, and follows that
`color` from frame to frame:
`background=linear_gradient("currentcolor", "transparent")`. It is refused
where the `color` is itself a gradient or an image, and where a gradient is
laid over no element, as by `sigil.masks.mask`.

Beneath them is one seam: `background`
takes any function of the box's width and height that returns what a
graphics fills with, `background=lambda width, height: Gradient.linear(0, 0,
width, 0, stops)`. It is a function of those two alone: the tree asks it
when it draws the element's box, and paints its answer again while nothing
about the element or in it changes, so one that changes over time is described
anew, or set, with what it is then.

A `sigil.elements.Shadow` is a shadow in CSS's words: `Shadow(x, y,
blur, spread, color, inset=False)`. `box_shadow` takes one, or a list
whose first lies over the rest. A shadow cast outward lies beneath the
background and shows only outside the box, so a see-through box has none
behind it; one cast `inset` lies over the background, inside the border and
under the content. A shadow's edge fades as a Gaussian of half its `blur`, as
CSS's does, whatever corners the box has. Its `spread` grows the box's
corners with it, a corner rounder than the spread by the spread, a
sharper one by less, as CSS grows them, so a square corner stays square;
a box with no room still casts the rectangle its spread grows it to.
`text_shadow` takes the same values with no spread and no inset,
is cast by each glyph, and reaches every text under the element that
states it.

```python
box(text("Signal", text_shadow=Shadow(0, 1, 2, color="#00000080")),
    padding=16, background="#203040", border_radius=(12, 12, 0, 0),
    box_shadow=[Shadow(0, 8, 24, color="#00000066"), Shadow(0, 1, 0, color="#ffffff22", inset=True)])
```

`corner_shape` is what a corner of a `border_radius` is cut to, by CSS's
words: `"round"`, `"squircle"`, `"bevel"`, `"notch"`, `"scoop"`,
`"square"`, or the number of its `superellipse()`; one for every corner,
or two to four clockwise from the top left. The background, the border, the
shadows, the strokes and what `overflow` cuts all follow it, with a
`spread` and with sides that differ: `box(border_radius=14,
corner_shape="bevel square", border_width=2, border_color="#f1ead9")`.

An element's outline is its box with the corners rounded, until it
declares a `border_shape`. Its background, border and shadows then follow
the shape, an image it shows is cut to it, and so is what it holds where
`overflow` cuts. A shape is a `sigil.Path`, stretched until its own bounds
lie on the box, so a path written at any size and in any place is the shape of
a box of any size. For an outline that is more than a stretch it is a
function of the box's width and height that answers the path, written
from the box's top left corner, and like a fill's function it answers
from those two alone. `placed.outline` is the outline as a path,
whichever way it was said.

```python
image(portrait, width=96, height=96, border_shape=Path.circle(0, 0, 1))    # a circle, stretched over the box
box(text("7"), width=96, height=96, background="#c8743a", border_width=3, border_color="#f1ead9",
    box_shadow=Shadow(0, 4, 12), border_shape=lambda width, height: star(width, height))
```

`filter` is CSS's: the element and all it holds, filtered as one picture.
It takes CSS's filter functions as text, a function of a drawing, such as
any of `sigil.filters` with its settings in a `functools.partial`, or a
list of them, the first running first. `backdrop_filter` takes the same
and filters what the tree painted beneath the element, inside its outline;
an element with one shows what is beneath a turned or a rounded box as it
stands. Neither moves anything, and what a filter spreads past the box is
shown.

```python
box(text("Signal"), filter="blur(4px) saturate(1.4)")
box(text("Signal"), filter=functools.partial(filters.glow, radius=12, color="gold"))
box(position="absolute", inset="0 0 auto", height=48, background="#ffffff44", backdrop_filter="blur(12px)")
box(text("Signal"), mask_image=linear_gradient("to right", "black", "transparent"))
```

`mask_image` shows the element only where a gradient, an image or a
drawing is opaque, or with `mask_mode="luminance"` where it is light. As
in CSS it is laid over the box and nothing outside the box shows, it cuts
what the filter made, and an image is as large as it is and repeats until
`mask_size` says `"cover"`, `"contain"` or a width and a height. A drawing
is laid once, from the box's corner, and a composition over the box. `blur()`, `drop-shadow()` and
`opacity()` and a mask by alpha are recorded as any painting is; any other
filter, a backdrop and a mask by luminance are made on the graphics
device, as fine as the element is enlarged to, and are made anew in each
frame for where the element then stands, from what it and what is beneath
it kept.

A shape changes what is painted and where the element is hit, and nothing
else: layout places the box, and a point hits the outline. A shadow of a shape takes no `spread` and a
border round one is one width, colour and style on every side, since only
a box is grown or has four sides.

The transform declarations paint an element away from where layout put
it, moving no sibling and leaving its `place` where it was:

- `translate_x`, `translate_y`: a length, or text such as `"50%"`, that
  much of the element's own width or height;
- `rotate`: clockwise, in radians, or CSS's angle text, `"45deg"` or
  `"0.25turn"`;
- `scale`, and `scale_x` and `scale_y`, each multiplied into `scale`;
- `skew_x`, `skew_y`: a lean of the verticals or the horizontals, written
  as `rotate` is;
- `transform_origin`: the point the turn, the scale and the lean hold
  still, across then down, each a length from the box's corner, a
  percentage of the box, or `left`, `center`, `right`, `top`, `bottom`. Two
  words may stand in either order, and one part alone leaves the other at
  the middle: `"top"` is `"center top"`. Unstated, it is the box's centre.
  The `at` of a gradient, an `object_position` and the `position` of a tile
  are read the same way;
- `offset_path`: a path the element's `transform_origin` stands on, CSS's
  motion path, as a `sigil.Path` or CSS's `'path("M0 0 L90 40")'`. It is
  drawn from the top left corner of the box the element is in, so the
  element leaves the place layout gave it. `offset_distance` is how far
  along, a length or `"50%"` of the path, held at the ends of an open path
  and going round a closed one, and `offset_rotate` how it turns there:
  `"auto"`, with the path, unasked, or `"reverse"`, an angle, or a word and
  an angle, as `sigil.arrange.on_path` takes them.

Each is a lane of its own, and they combine in one order however they are
written: the element is leaned, stood on its path, scaled and turned about
its origin, then slid. That is CSS's order, so `rotate` and `scale` turn
and scale where on the path it stands too, and `offset_rotate` turns it
where it stands. `placed.transform` is what they come to, as a
`sigil.geometry.Transform`.

A text shows strings and spans, in the order they read:
`text("Signal ", span("lost", font_weight=700, color="#ff5a4e"))`. A
`sigil.elements.span(*parts, **style)` states the type and colour of its
stretch: `color`, a colour, `background`, another behind its words, and any style property of `sigil.text.layout` but
those of the lines of a whole text, such as `text_indent`, `tab_stops` and
`direction`, which are refused there, as the words of alignment, `text_stroke`
and `paint_order` are. What it does not state is
the text element's, or that of the span it is in. A
`sigil.elements.ruby(base, annotation, **style)` is a stretch with a short text
set small beside it: `text(ruby("東京", "とうきょう"), "へ行く")`. Its base is a
string, a span or a list of parts, set as the text round it is; its
annotation is one text, in half the size of the base, and `style` is of the
annotation alone, `ruby_position`, `ruby_align` and `ruby_overhang` among it.
A ruby in a ruby is a base with two annotations. The text is still one
paragraph, broken, aligned and measured as a whole, and its shadows are cast
by every span alike. Where no span states a colour the element's colour
paints, so stating another colour sets nothing again.

`text_stroke` is a line round every letter: a width and a colour,
`"2px #101820"` or `(2, "#101820")`, a width alone in the text's colour, a
`Stroke` for its join, cap and dashes, or `"none"`. It lies half inside the
letter, over its fill, and `paint_order="stroke"` puts it under, so the
letter keeps its weight. Shadows are cast by it too, and it changes over a
`transition`. A `Stroke` that says which part of an outline it runs along or
which side it lies to is refused, and so is a gradient laid against the box.
`text_box_trim`, with the `text_box_edge` it is cut back to, is the text's
own and inherited by nothing, and does nothing where the text is parted by a
`column_count`, runs round something or goes on into another element.

A text whose pieces move is given `move=`, a function of each
`sigil.glyphs.Piece`, by letter or `by="words"` or `by="lines"`:

```python
from sigil.elements import text
from sigil.glyphs import Move, enter

def title(time):
    return text("Each letter rises", font_size=48, text_stroke="2px #101820", paint_order="stroke",
                move=lambda piece: enter(piece.index, time, Move((0, 24)), total="400ms", count=piece.count))
```

It answers a `Move`, `None` for a piece that stays, or a dictionary of what
`Piece.draw` takes, `{"move": ..., "tint": ...}`. The text is set, broken
and measured as it stands still, so what is round it does not move, and its
colour, stroke and shadows go with each piece; a line under it or through it
and the marks of a `text_emphasis` are not drawn, and a text with a `ruby` in
it is refused. A function is known by its identity, so one that reads a time is
written anew with each description, as here. `sketches/moving_type.py` has
many such texts.

How a text is broken is its own: `text_wrap`, `max_lines`, `text_overflow`,
`paragraph_spacing` and `writing_mode` are keyword arguments
of `text(...)` with the meaning `sigil.text.layout` gives them, stated by
that text alone, and refused by `text(...)` where they are written: a
`text_wrap` or `writing_mode` it does not name, a `max_lines` that is not a
whole number from zero, a `paragraph_spacing` below zero and a `text_overflow` that is
not text. A text in a vertical writing mode stands
in columns that break at the height layout gives it and is as wide as its
columns come to, so it is told where to break by a `height`, its own or
that of the box it is in. Columns that stack from the right start at the
right of a room wider than they need.

Text runs round other elements, stands in columns and goes on from one
element to the next by settings of the box layout, in CSS's words.
`float="left"` or `"right"` puts an element at that side of the box it is
in, level with the child after it, and the lines of the text that comes
after run beside it and on beneath it; the box is tall enough to hold it,
and `clear` puts a child below the floats before it:

```python
box(image(portrait, float="left", width=120, margin=(0, 12, 6, 0), shape_outside="circle()"), text(story))
```

A float is one in any box whose children stack downward, `box(...)`
among them, and in a row or a grid is a child like the rest. The text
keeps clear of its margin box, or of what `shape_outside` states: the name
of a box, `"border-box"` following its rounded corners or its
`border_shape`; one of CSS's `circle()`, `ellipse()`, `inset()` and
`polygon()`; or a path or a function of the width and height, as
`border_shape` takes. `shape_margin` is room round that, and neither reaches
past the margins of a float. An element out of the flow is run round where
it states `wrap_flow`, the word of the CSS Exclusions draft: `"both"` sides
of it, only its `"start"` or its `"end"`, or `"clear"` for neither. It
reaches every text in its containing block that it stands over, so moving it
by `left` and `top` parts the lines as it goes; an offset or a transform
moves only where it is painted. On an element in the flow it says nothing.

The columns of a vertical text run round the same things. Beside a float they
start beneath it, or beneath the shape of it, and go the whole height of the text
past its side; round an element that states `wrap_flow` they are above it and
beneath it, `"start"` being above and `"end"` beneath:

```python
box(image(moon, float="right", width=120, shape_outside="circle()"), text(story, writing_mode="vertical-rl", height=300))
```

`column_count` and `column_width` set a text in columns, `column_gap`
apart, with a `column_rule` such as `"1px solid #ccc"` between them. They
are as near one height as the lines divide, in a room of a stated height
too unless `column_fill` is `"auto"`, which fills each before the next.
Text such a room does not hold goes on in columns past its edge, unless it
has a `text_overflow` or a `max_lines` to end by.

A text that states `flow_into="story"` sends what it shows into the flow
of that name, and each `text(flow_from="story")` shows what of it the ones
before had no room for, in the order the tree has them. Stating both, a
text holds the story and is the first to show it; stating `flow_into`
alone it takes no room where it is written. The text keeps the type, colour
and alignment it was written in, and is told by its own `text_overflow` how it
ends when the last has no room. An element with no height of its own is as
tall as all that is left. `placed.text` is the lines that element shows,
and its `overflow` the character the next begins at. An element on its way
out keeps the lines it had and is no part of the flow, so one story takes
the place of another in the render that says so:

```python
row(text(story, flow_into="story", flow_from="story", width=200, height=120), text(flow_from="story", width=160))
```

No line of a paragraph is left alone where it breaks from one column or
one element to the next: `orphans` lines of it stay before the break and
`widows` go on after it, two of each unless the text states otherwise, as
in CSS.

The text is shaped once however many show it, and is set again only when
it, a room it is set in or what stands in that room changes. More than one
arrangement may fit such a text, so each layout of a tree that holds a
float, a `wrap_flow` or a flow starts from none, and a tree kept from the
frame before comes to the one a new tree comes to. Text set round something,
in columns or through a flow takes for each line all that fits, whatever its
`text_wrap`. A vertical text is not divided by `column_count` or `column_width`,
which it passes over, and one that states `flow_into` is refused
(`sketches/page_makeup.py`).

`sigil.elements.Tree(width, height, **declared)` is the surface and a
maker. A sketch has one, `self.context.tree`, which the description its
`draw` returns is rendered into. It makes another in `setup` where it shows
two, one inside the other or worn by a surface of a world, or where its
elements are placed by another layout, and hands that one its whole
description with `tree.render(description)` in `draw`. Describing
again changes only what differs: a child with a key is the same child
wherever it moves, one without is the next of its kind in order.
Siblings of one kind given an equal key are matched among themselves in
order, as children without keys are; keys are equal as a dict's are, so
`1`, `1.0` and `True` are one key. An
element equal to the one mounted in its place, in everything it holds
too, under the same type, colour, stylesheets and rem as before, is passed
over with everything in it: the two are compared as they were written, in one
step however much they hold. Where they differ the tree goes on to each
element in them, comparing it so in turn in the first levels and below
those only at the levels that are a power of two, so what lies deep is
compared a few times and not once for every element it is in. One equal
in everything but its children, or written otherwise and read the same,
is not styled, resolved or told to the layout again, and the tree goes
on to what it holds. A plain text described with another string and
nothing else changed is measured and painted anew and not styled or
resolved again, but where the layout has a `stated` of its own, which is
told of every text. So a
description equal to the last states nothing again, and a sketch that
keeps an element it built and hands it over each frame pays not even the
comparison for that part of the tree: for each part it passes over, the
tree keeps the element last given beside the one mounted. The parts of a
tree are passed over from different descriptions on, so it may hold
elements, and the values they declare, of about one earlier description
for each level it is deep; all are let go with it. A value that
cannot be compared, such as an array, differs from every other. What is
asked what it shows whenever it is painted is the one last given, though
it equals the one before: what an image or a canvas shows, a paint step,
and a maker or a function that is a declaration's value or in a list
given as one. Anything else may be kept in place of an equal one given
later: any other value or key, a step, a maker or a function that can be
hashed and so does not change, and a maker that is a `color`, that a
rule states or that a composition holds. A function that cannot be hashed,
such as an instance of a dataclass that is not frozen, may answer otherwise
later, so an element that declares one or takes one from a rule or a
variable, and a text whose `move` is one, is painted anew each time it is
described again, though it is given the same function. One of a frozen
dataclass is told by what its fields then hold. The tree relies on an element
being a value: it is never changed after it is made, nor is what it
declares, and a changed one is a new element. An element stated anew
passes down the same type it did when what it passes down is equal, so
what is in it is not stated on its account.

A part made by a function that remembers its arguments is the very element
of the frame before while they are the same, so it is neither made, read
nor compared again. Python's own `functools.lru_cache` is one, for a
component whose arguments can be hashed:

```python
import functools

from sigil.elements import Tree, box, text

@functools.lru_cache(maxsize=512)
def card(name, level):
    return box(text(name), text(f"{level:.0%}"), key=name, padding=12, background="#203040")

tree = Tree(480, 320, gap=8, color="#e6edf3")
levels = {"Intake": 0.42, "Review": 0.18, "Archive": 0.9}
tree.render([card(name, level) for name, level in levels.items()])
```

Give it a `maxsize`, since what it remembers it holds, and hand it what the
part shows and nothing besides: an argument that differs every frame, such
as the time, has every part made anew.

A render that raises, whatever raised (the description, a declaration
refused, the layout or a kind), leaves nothing mounted, and the next
description starts the tree afresh. A tree is described between its
renders, lay-outs and paints: `tree.render` or `placed.set` called from
inside one (a paint step, a canvas's function, a kind's methods, the
layout) is refused with `RuntimeError` naming the call and where it came
from, and changes nothing.

Painting keeps what did not change too. `tree.paint()` answers the very
picture it answered before while nothing the picture shows has changed
since and the surface is the same size. Otherwise only what changed is
drawn again. A tree keeps what it painted of each element in parts, each a
recording from the element's own top left corner: its box (the background,
border and shadow), its content, its strokes and outline, and the edge what it
holds is cut to. A change draws the parts it reaches and no other: another
background draws the box, other words the text, a border radius everything
that follows the element's outline, and another type, colour, size, padding or
border layout all of the element. How an element stands in what holds it is
in none of them, so one moved (by its offset, by layout, or by
`translate_x`, `rotate` and the rest of its transform), put in another
order, or given another `opacity`, `mix_blend_mode` or `blur` draws nothing
again. Nor does what holds an element that changed, or stands beside it: the
recordings are put together anew along the way from the change up to the
surface, by the engine. A part is let go when its element is, and when a
render that raises leaves nothing mounted.

Four things are drawn more often than that. An element whose background,
shape or stroke is a function or of a class of your own has it asked again
whenever anything in the element changes. An element of a kind of your own is
painted again whenever anything it states is another, its opacity and its
transform too, and whenever anything it holds changes, since it may read
all of these. Where a step or a kind paints what an element holds under
drawing settings other than those it started with (a dash, a stroke's
width), they reach the `paint=` steps and the kinds of your own in it, which
are drawn with them for that painting alone; boxes, texts and lines are
painted as they are kept. And what can paint otherwise with nothing about it
changed is asked every time: an element's own `paint=` steps, a canvas, a kind that
says it is `volatile`, an image of anything but an `Image` (a maker, which
makes anew, or a composition), and any part that shows a composition, as a
background or a colour or otherwise. Where it paints the same as before,
nothing that holds it is put together again.

A tree that never
changes answers its one picture. That picture is the tree's own, so a
sketch that draws onto what `tree.paint()` answers draws onto
`picture.copy()`.

On the graphics device the parts kept stay kept as textures. A frame a
session draws live there, as a window shows it, tells the session so, and
in the frames after, a tree the frame reads as a surface of its own shows
a recording kept of an element from a texture the device keeps of it
instead of painting it again, so a frame in which one thing changed draws
only what changed. A texture holds the part's colours rounded to whole
levels, and a frame that shows parts from textures is within four levels
of 255 of the frame painted as vectors, in each channel multiplied by its
alpha. One arrangement can pass that by a level at a pixel: a part that
clips what it holds, where a blur much wider than eight pixels is cut by
the part's own edge. The limit is of the tree's own surface: a composition that blends,
repeats or sharpens it (a trail through `previous()`, a shader with a hard
step) can carry the difference further. To hold that, a part is painted as
vectors where any of these holds: it is turned, scaled or skewed, or
placed between pixels, by its own transform or by anything above it; it
lies wholly off the tree's surface, or its texture would hold more pixels
than the surface or be longer than 8192 of them; it or anything around it
has a `mix_blend_mode` other than `"normal"`, or a `blur` of more than eight
pixels; something within it blends with what lies beneath the part (an
element in it with a `mix_blend_mode` other than `"normal"` that no element
between them groups apart, by an `opacity`, a `blur` or an `overflow` cut);
something within it has a `blur` (a `text_shadow` that blurs and the
shadow of an element with a `border_shape` among them) and it lies partly
off the surface or something within it mixes colours by its
`mix_blend_mode`; with its texture more than three would lie over one place
of it, one that holds such a blur counting as two; it shows a composition;
or it is so small that drawing it costs less than showing a texture, about
what ten glyphs of text cost. Where a part is not shown whole for what it
holds, for its size, or for a blur cut by the surface's edge, the parts it
holds are shown by the same rules, each from the paint after it was first
found as it was before. That is done once the element has stood on whole
pixels for two frames, and only where what of it lies on the surface costs
more to draw than painting each of the things it holds, so a long list
scrolled by is painted from its one recording. Its own `opacity` and `blur`,
and the cuts of what holds it, stand around the texture as they stand around
the recording. An element with a `filter`, a `mask_image` or a
`backdrop_filter`, and one whose steps paint what it holds, is shown whole
or not at all: nothing it holds is shown from a texture of its own.

Making a texture costs what showing it saves over many frames, so a part
becomes one only after it was painted from its recording where it could
have been shown, and an element that changes again before its texture has
saved what it cost rests twice as long before the next. Parts become
textures in a frame after one in which the tree looked otherwise than
before, in no two frames running, no more of them at once than cost
together, with drawing each into its texture, what drawing the tree's
parts does, though always two, and covering together no more pixels than
its surface; the rest follow in the frames after. The device lets a
texture go a few frames after the last frame that showed it.

A tree painted for another maker to show (an `image` of it, a
world that wears it, a composition at a density of its own) is painted
as vectors, and so is one the frame reads too: then it is vectors for
every reader. A frame painted live is a frame like any other: drawn on
the device at another pixel ratio than the one it was painted for, drawn on
the CPU, or asked for its picture or transcript, it shows each part from
its recording, with the pixels and the text of a frame never painted
live. Every frame of a still is painted as vectors, and so is every
frame after one drawn other than live.

`tree.counts` is the work the tree did since it was made, as a
`sigil.elements.Counts`: how many children were `paired` with those mounted
before (of each list gone through, as many as the longer of the two has),
how many times an element was `stated` (styled
by the rules that match it, brought to units and told to the layout),
the layout `arranged`, an element that had anything of its own drawn was
`recorded` (once in a painting, however many of its parts were), and one
that stands beside or in what changed was painted as it was `kept` (the
whole picture answered again among them), and a part was
shown from a texture the device keeps (`textured`). Each count only
goes up, so a test or a bench reads them before and after and subtracts
one from the other. `python/benches/elements.py`,
run from `sigil/`, reports them for each kind of frame beside what each
stage of the frame costs, the slowest of most frames, the first frame
after a tree that stood still, and, where there is a device, what drawing the frame
there costs, live, from the recordings alone, and at its dearest while
parts become textures, and what the whole of a frame does either way.
`--case "remembered parts"` runs one kind of frame alone.

Style, layout and paint are three steps with plain values between them,
so a sketch can stand between any two:

- `tree.find(key)` is the `sigil.elements.Placed` element:
  its `place` in what holds it, `x`, `y`, `width` and `height` with its
  `padding` and `border`; its `origin`, `(x, y)`, the corner of its box on the
  surface, and its `content` rectangle there, all of them where the layout put
  them, before any transform; its `children`,
  and for text its `text`, the `sigil.text.TextLayout` with every glyph. Its
  `element` is the description as it was written; its `own` paint, the
  type it `inherited`, what it `shows` and its layout `settings` are what
  the tree made of them and of the `rules` that match it, every length
  in units. Each of its `own` is a declaration that reads as itself: a
  translate or a `transform_origin` is held as `(amount, share)`, units
  when `share` is false and that fraction of the element's own extent
  when it is true, and is taken back as it is held. These are read,
  never written: where no rule matches and no em or rem is stated, each
  is the very value the element holds, so a write would change the
  description itself; `placed.set` is how one is changed. An element a
  later description left out, or a render that raised let go, refuses
  its `place`, `origin`, `padding`, `border`, `inner`, `content`, `outline`,
  `transform`, `text`, a new `offset` and `set` with `ValueError`.
  `tree.bounds(key)` is where one is seen, the upright `Rectangle` of the surface
  round its box with every transform in it, and
  `tree.hit_test(x, y)` the topmost element with a key at a point: an element
  is hit where its offset and its transform paint it, by its outline, so not in
  the notch of a `border_shape`, outside a rounded corner or where a box, or the
  edge of the surface, cuts it off. One whose `pointer_events` is `"none"` is passed over, and what is beneath
  it is found.
- `tree.measure(element, width=None)` answers the `(width, height)` an
  element would have on the tree's surface before it is described there,
  in the type, colour and stylesheets the tree was made with: in a box `width`
  wide, or as wide as it wants. It touches nothing mounted, and is for a
  tree laid out in boxes.
- `placed.offset = (dx, dy)` paints an element and what is in it away
  from where layout put it, moving no sibling, until the tree is
  described again.
- `placed.set(**declared)` states declarations anew on what is mounted,
  with no new description: a tree described once in `setup` is changed
  this way afterwards. `None` takes a declaration back, so the element is
  what it would be described without it and what a rule or the element it
  is in states shows again; `padding=None` takes back each side's too.
  `content=` replaces a text's string, and is refused of an element that
  shows nothing of its own, such as a box, whose children are described.
  `classes=` and `stylesheet=` replace the
  element's. What only a description gives (`key`, `paint`, `options`,
  `layout`, the children, and the arguments of `text(...)` that say how
  it is broken) is refused, saying what it is. What the element holds is stated again only where what it
  passes down changed (its type and colour, its stylesheets, or, for the
  surface, the size a rem is times), and nothing else in the tree is
  visited. The next description brings the element back to what it
  says.
- `paint=` on an element states how it is painted, what it holds apart:
  a function `(graphics, placed)` that draws with the box's top left
  corner at the origin, or a list of them, each painted over the one
  before. `placed.paint_own(graphics)` is the usual painting, for a
  function that adds to it. The pen starts with the element's colour as its
  fill and the element's type as its own, as a `canvas` does, and its
  stroke is black.

The usual painting is two steps of `sigil.elements.paint`: `paint.box`,
the element's shadows, background and border as it declares them, then
`paint.content`, what its kind shows. The parts of `paint.box` are steps
too, each given what it paints: `paint.shadow(*shadows)`,
`paint.fill(paint)` and
`paint.border(color, width=None, *, shape=None, style="solid")`, and
`paint.stroke(paint, width)` with a `Stroke`'s other parts is a line along
the outline. Every one follows the element's outline unless it is handed a
`shape` of its own. A step reads what it is given as the declaration of
that name does and refuses the rest where it is written, but its lengths
are units, px or pt: an em or a rem is times the type of an element that
declares it, and a step declares nothing.
`paint.bevel(depth=, size=, azimuth=)` lights the outline's edge from one
side, as if it were raised, with a `highlight` toward the light and a
`shadow` away from it.
`paint.layer(*steps, opacity=, blend_mode=, blur=, clip=)` paints steps
apart and lays them down as one, as a layer of a graphics does, its
`opacity` held to 0 to 1, and `clip=True` cuts them to the outline. So a
`paint` list says exactly what an element is painted by and in what order,
with a step of the sketch's own anywhere in it. `paint.Step` is the type of
a step and `paint.Shape` that of a `shape`, so a step annotated
`def hatch(graphics: Graphics, placed: Placed)` is completed as it is written:

```python
from sigil import Path
from sigil.elements import box, paint, text

def hatch(graphics, placed):                       # a step is any function of these two
    width, height = placed.place[2:4]
    with graphics.layer(clip=placed.outline):      # the element's outline, whatever it is
        graphics.stroke("#c8743a")
        for along in range(-int(height), int(width), 13):
            graphics.line(along, 0, along + height, height)

box(text("7"), background="#2a2f3a", paint=[paint.box, hatch, paint.content])    # between the box and what it shows
box(text("7"), paint=[paint.fill("#2a2f3a"), paint.fill("#c8743a", Path.circle(0, 0, 1)),
                      paint.border("#f1ead9", 3), paint.content])          # a square box with a round fill
box(text("7"), background="#2a2f3a", border_radius=12,
    paint=[paint.box, paint.layer(paint.fill("#ffffff", Path.circle(0, 0, 1)), opacity=0.2, blur=8, clip=True),
           paint.bevel(depth=1, size=3), paint.content])                   # a soft light within it, and a raised edge
```

A list replaces the usual painting, so what the element declares for its
box is painted only where `paint.box` is in the list. What the element
holds is painted over all of its steps, unless the list says where with
`paint.children`: a step after that lies over the children, as in
`paint=[paint.box, paint.content, paint.children, gloss]`. A step of the
sketch's own may call `paint.children(graphics, placed)` itself, to paint
what the element holds twice, say, or moved; one that does has an
attribute `paints_children = True`, and the children are not painted
again after it. The strokes and the outline an element declares are
painted after everything in its list, unless the list names
`paint.strokes` or `paint.outline`. A border step with
no `width` is as wide on each side as layout made the border; given one
it is that wide on every side and takes no room.

A `box` has no declaration for a number that only a step of the sketch's own
reads. One that is to enter, change and leave over a `transition`, as
`opacity` does, is carried by an element of a kind that declares it:

```python
from sigil.elements import PAINT, Element, Kind, paint

class Dial(Kind):
    name = "dial"
    declares = PAINT | {"level"}

DIAL = Dial()

def needle(graphics, placed):
    x, y, width, height = placed.inner
    graphics.rect(x, y, width * placed.own["level"], height)    # part of the way there, while it moves

def dial(level):
    return Element(DIAL, level=level, height=8, paint=[paint.box, needle],
                   transition="level 300ms", starting_style=dict(level=0))
```

Where elements stand is not the tree's to decide. The tree is a
reconciler: it mounts descriptions, keeps what did not change, and paints
what is placed. Placing is the work of a `sigil.elements.Layout`, given
when the tree is made, `Tree(width, height, layout=...)`, and the
set is open. With none it is `sigil.elements.BoxLayout`, CSS's boxes over
Taffy. A layout is told what is mounted, restated, reordered and let go
(`mounted`, `stated`, `ordered`, `remeasure`, `released`), and
`arrange(root, width, height)` gives every placed element its `place`, a
`sigil.elements.Place`: a rectangle from the corner of the box it is in,
with its padding and border, and a depth `z_index`. Of two elements in the
same box the one with the greater `z_index` is painted over the other and is
the one `hit_test` finds; a layout that places in the plane leaves it zero. A
`Place` is a named tuple, so two compare field by field and
`place._replace(z_index=1)` is another with one field changed.

`arrange` may answer the placed elements it gave a different place, in
any order: every one whose place changed must be among them, and one
whose place is the same may be. The tree then works out where elements
stand on the surface, and what must be painted again, only for those and
what is in them. An element mounted since the last arrange had no place,
so it need not be answered: the tree works out where it stands whatever
the answer. Answering `None`, as a layout that answers nothing does,
is always right and costs a comparison of every element's place. The box
layout answers exactly the elements whose box Taffy laid out otherwise,
and those whose `z_index` alone changed, so a change to one box's width
reads back that box and what it pushed along, not the whole tree.

The tree asks for an arrange only when something a layout reads changed
since the last: an element mounted or let go, children reordered,
content to be measured anew, the surface resized, or an element stated
anew whose layout's `stated(placed, before)` did not answer `False`.
When `stated` is called the placed element holds all it was stated with:
its `settings`, `inherited`, `own` and `shows` are those now in force.
`False` says the statement moves nothing; anything else, `None` as the
base class answers, says any place may have changed. The box layout
answers `False` when the element's settings are the ones it already
holds, so a new description or a `set` that changes only paint, a background
or a colour, leaves every place as it was and arranges nothing. An arrange
that raises is asked again by the next question that needs places. So is
one that gives an element what is not a `Place` of finite numbers, or
answers what is not a placed element, which is refused naming the layout
and what it gave. Every element is worked out on the surface after that,
so the next answer need not repeat what the failed one had placed.

A layout that places by something no element states, such as a gap it is
made with, says when that is another with its own `rearrange()`: every tree
it was given to asks it for an arrange before anything's place is next
asked. It only marks, and runs nothing, so it is what the watcher of a
signal tells:

```python
from sigil.elements import Layout, Place, Tree, box
from sigil.signals import Watcher, signal

class Lanes(Layout):
    """Each element across from the one before it by a gap, a signal or a computed."""

    def __init__(self, gap):
        self.gap = Watcher(gap, self.rearrange)

    def arrange(self, root, width, height):
        root.place = Place(0, 0, width, height)
        gap = self.gap.read()
        for index, child in enumerate(root.children):
            child.place = Place(index * gap, 0, 20, 20)

gap = signal(30)
tree = Tree(480, 180, layout=Lanes(gap))
tree.render([box(background="#58a6ff"), box(key="second", background="#58a6ff")])
assert tree.bounds("second") == (30, 0, 20, 20)
gap.set(50)
assert tree.bounds("second") == (50, 0, 20, 20)
```

A layout that places by another rule (a ring, a packing, a solver of
constraints, positions read from data) is a class with an `arrange` of
its own, and its vocabulary is its own too. Its `Settings` is a dataclass
of what an element may state for it, with the value each has when
unstated; the tree has the layout `read(element, em, rem)` every
element's settings into one, as `placed.settings`, and refuses a name
that is not a field. `em` and `rem` are the sizes an em and a rem are
times there; a layout that takes lengths written as text overrides `read`
to bring them to units, as the box layout does, and one that does not
is given its settings as written. A field with `init=False` is worked out
by the class and is no setting. A setting cannot have a name every
element takes for itself: a declaration of its paint, its type or how
they change (`rotate`, `font_size`, `transition`), one that states several,
such as `border`, or what it is given beside them (`key`, `content`,
`classes`). A tree refuses a layout that has one when it is made. A name
only one kind declares, such as an image's `object_fit`, or that `text(...)`
takes as an argument, such as `max_lines`, is that kind's when written as a
keyword, and the layout's in its settings object.

The box layout's words are refused under such a layout unless it has
fields by those names, and what most of them mean is then its own to say.
A few the tree obeys itself, under any layout that has the field:
`display="none"` leaves an element and what it holds out of the picture
and out of `hit_test`; `overflow`, `overflow_x` and `overflow_y` cut what it
holds to the room inside its border, in both; and `position`, as
`"absolute"` or `"fixed"` in an `ending_style`, has an element on its way
out told where it stood, in those of `left`, `top`, `width`, `height`,
`box_sizing` and the four margins the layout has. A leaving element is
still among its parent's `children`, and `placed.leaving` is how a layout
that places by count or by order passes over it. How wide a border is
reaches painting only as `Place.border`, whatever a setting says. A kind's
starting `layout` is taken where the layout has the name and passed over
where it has not, so the stock kinds mount under any layout:

```python
import math
from dataclasses import dataclass
from sigil.elements import Tree, Layout, Place, box, text

class Ring(Layout):
    @dataclass(frozen=True)
    class Settings:
        span: float = 40.0
        lift: float = 0.0

    def arrange(self, root, width, height):
        root.place = Place(0, 0, width, height)
        for index, child in enumerate(root.children):
            angle = math.tau * index / len(root.children)
            span = child.settings.span
            child.place = Place(width / 2 + 100 * math.cos(angle) - span / 2,
                                height / 2 + 100 * math.sin(angle) - span / 2,
                                span, span, z_index=child.settings.lift)
            self.cover(child)

    def cover(self, placed):
        """Gives whatever a box on the ring holds the whole of it."""
        for inner in placed.children:
            inner.place = Place(0, 0, placed.place.width, placed.place.height)
            self.cover(inner)

tree = Tree(480, 480, layout=Ring())
tree.render([box(text("I"), span=60, lift=1, background="#e6edf3"), box(background="#58a6ff"), box(background="#58a6ff")])
```

`box(padding=8)` on that tree is refused as it is mounted: "'padding' is not
something a box declares under Ring: Ring takes lift, span". A name that no layout
there is takes is refused where the element is written.

The box layout is extended the same way. A subclass of `BoxLayout` whose
`Settings` extends `BoxSettings` takes the settings it adds beside those of
a box, from an element or a rule. Each is on `placed.settings` as it was
written, the boxes know nothing of it, and one that changes asks for an
arrange. A setting of a box that it gives a value of its own has that value
on every element that states no other. The box layout's own `arrange`
answers only the elements it placed anew, so a subclass that moves what it
placed keeps where each stood:

```python
from dataclasses import dataclass
from sigil.elements import BoxLayout, BoxSettings, Tree, box

class Leaning(BoxLayout):
    @dataclass(frozen=True)
    class Settings(BoxSettings):
        lean: float = 0.0

    def __init__(self):
        super().__init__()
        self.stood = {}                             # where the boxes put each element

    def arrange(self, root, width, height):
        self.stood.update({placed: placed.place for placed in super().arrange(root, width, height)})
        for placed, place in self.stood.items():
            placed.place = place._replace(x=place.x + placed.settings.lean)

    def released(self, placed):
        super().released(placed)
        self.stood.pop(placed, None)

tree = Tree(480, 480, layout=Leaning(), gap=8)
tree.render([box(width=60, height=20, lean=12, background="#58a6ff"), box(width=60, height=20, background="#58a6ff")])
```

What an element is belongs to its `sigil.elements.Kind`, and the set is
open. A kind states the `layout` its elements start from, the names its
elements may declare beside layout and type (`declares`), and three
methods the tree calls: `depends(placed)`, what the size of its
content depends on, asked when the element is stated and so worked out
from the element, what reaches it and what it shows; `measure(placed,
known_width, known_height, width, height)`, that size, for a kind that
is `measured`, where a known length is one layout decided for the
content inside the padding and border, and both known are the room the
content is laid out in, which the box layout tells it last, in a block as in
a row or a grid (the box layout measures a plain text itself, and asks the
text's `measure` only for one that runs round something, stands in columns
or a flow, or is lined up by its baseline); and `paint(graphics, placed)`,
which draws what the element shows. Its box is painted before that, the same
way for every kind. A fourth, `volatile(placed)`, says whether the element
may paint, or measure, otherwise with nothing about it changed, and is false
unless a kind says otherwise. A tree keeps what an element painted, from its
box's own corner, and paints it again wherever the element is moved to (by
layout, its offset or its transform) while nothing the element states or
holds, and nothing of its size, changes. So a kind whose `paint` reads
anything else (where the element stands on the surface, the elements around
it, or what the sketch keeps) answers true and is painted every time, and a
measured kind that answers true is asked `depends` at every render and paint
too. The canvas does, since its function is called each time it is painted,
and so does an image of anything but an `Image`, whose maker may make
another picture, of another size. A measured kind whose content stands on a
line answers `has_baseline(placed)` true and `baseline(placed, width)` with
how far down that is, which is what lines it up by baseline. A box's edges
are rounded to whole units after its content is measured, so the room
`paint` finds in `placed.inner` may be a fraction of a unit less than
`measure` answered. Content that comes out otherwise in less room than it
asked for, as text breaks into another line, has two ways round that:
`measure` answers whole units, each rounded up with `math.ceil`, or it keeps
in `placed.state` what it worked out for the room it was told last, and
`paint` draws that. `check_content(content)` refuses, by raising, what an
element of the kind cannot show: it is asked where `content` is written, and
of each value of a signal given for it, so that a wrong one is refused once,
naming the element and the signal, and the element keeps what it showed. What a kind
raises in one of its methods is what the sketch reads. Fonts set one text at
a time, so laying a tree out from inside the setting of another text, as
from the `band` of a flow, raises `RuntimeError`. The box, text, canvas and
image are kinds written this way, and a sketch writes another the same way
and builds its elements with `sigil.elements.Element(kind, children,
**declared)`. A method written over one of `Kind`'s or `Layout`'s takes its
types, so an editor completes `graphics`, `placed` and `root` with no
annotation; what `placed.settings` holds is the layout's own class, which
an editor is not told:

```python
from sigil.elements import PAINT, Element, Kind

class Meter(Kind):
    name = "meter"
    layout = {"height": "8px"}
    declares = PAINT | {"level"}

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner         # the room inside the border and padding
        graphics.no_stroke()
        graphics.fill(placed.color)
        graphics.rect(x, y, width * placed.own["level"], height)

METER = Meter()

def meter(level, **declared):
    return Element(METER, level=level, **declared)
```

A kind that shows text keeps a `sigil.text.Paragraph` in `placed.state`, which
is emptied when `depends` answers otherwise, and measures and paints by it. Its
text is then shaped once a change, however many rooms layout asks about:

```python
import math

from sigil.elements import PAINT, Element, Kind
from sigil.text import Paragraph

SET_BY = ("font_family", "font_size", "font_weight", "line_height")

class Label(Kind):
    name = "label"
    measured = True
    declares = PAINT | {"words"}

    def depends(self, placed):
        return placed.own["words"], {name: value for name, value in placed.inherited.items() if name in SET_BY}

    def paragraph(self, placed):
        if "paragraph" not in placed.state:
            words, style = placed.depends
            placed.state["paragraph"] = Paragraph(words, **style)
        return placed.state["paragraph"]

    def measure(self, placed, known_width, known_height, width, height):
        room = known_width if known_width is not None else None if math.isinf(width) else width
        placed.state["room"] = room                # what it is told last is the room it is laid out in
        across, down = self.paragraph(placed).measure(room)
        return math.ceil(across), math.ceil(down)

    def paint(self, graphics, placed):
        x, y, _, _ = placed.inner
        lines = self.paragraph(placed).layout(placed.state["room"])
        graphics.text(lines, x, y + lines.baseline)

LABEL = Label()

def label(words, **declared):
    return Element(LABEL, words=words, **declared)
```

A kind that is told when what it reads changed need not be volatile, and is
painted only then: `placed.repaint()` has the element painted again at the
tree's next painting, and `placed.remeasure()` has its content measured again
as well, with `placed.state` emptied first. Both only mark, and run nothing.
So a kind follows a value that no element states through a watcher for each
element, kept in `placed.state` and made in `paint`, or in `measure` for one
that is `measured`:

```python
from sigil.elements import Element, Kind, Tree
from sigil.signals import Watcher, signal

loudness = signal(0.2)

class Loudness(Kind):
    """A bar as long as how loud it is now, whatever element it is."""

    name = "loudness"

    def paint(self, graphics, placed):
        if "loudness" not in placed.state:
            placed.state["loudness"] = Watcher(loudness, placed.repaint)
        x, y, width, height = placed.inner
        graphics.no_stroke()
        graphics.rect(x, y, width * placed.state["loudness"].read(), height)

tree = Tree(480, 180)
tree.render(Element(Loudness(), height=8))
still = tree.paint()
assert tree.paint() is still
loudness.set(0.9)
assert tree.paint() is not still
```

Where the element can be given the value, a signal given for a name the kind
declares does the same with nothing to follow.

A kind may show another tree or a page laid out in whatever room the element
comes to, where an `image` stretches it from the size it has. A frame paints
each maker once, so a page shown at a size of the element's own is laid out
by the kind itself: it resizes the guest, tells it the time and draws its
picture, which stays vectors at any scale. The kind is not told the time, so
the element declares it, and it is volatile, since the guest may look
otherwise with nothing about the element changed:

```python
from sigil import Path
from sigil.elements import PAINT, Element, Kind

class Pane(Kind):
    name = "pane"
    declares = PAINT | {"time"}

    def volatile(self, placed):
        return True

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner
        guest = placed.element.content             # a Page or a Tree
        guest.resize(width, height)
        guest.update(placed.own["time"])
        with graphics.layer(clip=Path.rect(x, y, width, height)):
            graphics.draw(guest.paint(), x, y)

PANE = Pane()

def pane(guest, time, **declared):                 # pane(self.page, self.context.clock.time, width=180, height=100)
    return Element(PANE, content=guest, time=time, **declared)
```

`sigil.elements.canvas(draw, **declared)` is an element drawn by
`draw(graphics)`, on a graphics that starts in the element's own colour and
type: its fill is that colour, it sets text as a text there would be set, and
the rest is as a new graphics has it. `sigil.elements.image(source, **declared)` shows an
`Image` or a maker, as large as its source unless a size is declared or the
box it is in stretches it. A box stretches what it holds across itself, as
CSS has it, so an image of 40 by 20 alone in a `box` 120 wide is 120 by 60,
and in a `row` 100 tall is 200 by 100. `align_self="flex-start"` on the
image, or `align_items="flex-start"` on the box, leaves it 40 by 20. It
shows a composition too, which has no size and so takes the room the
element declares, and is made at that room's size. A picture file is given by
its path, `image("harbour.jpeg")`, which starts from the sketch's own file; see
*Data in and out*. Anything else is refused
where it is written: an array is read with `sigil.io.image`, as is a file that a
signal is to hold, and a `Picture`, which has no size of its own, is shown by giving the graphics,
the tree or the page that drew it, or drawn in a `canvas`.
Where the room an image has is not its source's shape, `object_fit` says what
becomes of it, by CSS's names: `"fill"` stretches it
over the room, which is what an image does unasked; `"contain"` shows all
of it as large as fits; `"cover"` fills the room and is cut where it runs
over; `"none"` keeps its own size. The last three centre it, unless
`object_position` says where in the room it stands, `"left"`, `"50% 0%"`
or two lengths, and the source is cut to the room and to the box's rounded
corners. A maker shown so is a surface of its own, which ends at its `width`
and its `height`: what it draws past them does not show, and what it blends
meets only what it drew itself. `image_rendering="pixelated"`
shows an image's pixels as squares where it is drawn larger. As in CSS it is
inherited, so a box states it for every image in it. An image element that shows anything else and states it
itself is refused.

This is not a page: its stylesheets are Python values whose selectors name
the element alone, there is no HTML, and the page engine is not needed.
Text is a leaf: a span in it holds text and spans, never an element. An
image a box is filled with is laid at its own size from the box's top
left corner, and only an image element is fitted to its room. No
declaration strokes an element with a brush or in a width that varies: a
step in its `paint` list draws `placed.outline` with `sigil.brush`.

`sigil.kit` is a house look to reach for, not a requirement: a palette,
type scale and stylesheet (`sigil.kit.PALETTE`, `sigil.kit.PAGE_STYLESHEET`),
`sigil.kit.page` for a title, content and footer frame,
`sigil.kit.studio` for a scene among light panels on a ground,
`sigil.kit.three_point` for three bare lights, whose `azimuth` and `elevation`
say where the key stands, and `sigil.kit.orbit_camera(time, radius, height)`
for a camera that goes round a `target` once every `period` seconds, a number,
the other way where that is negative.

### An element over time

An element may say how it changes, what it starts from and what it ends
as. The sketch describes what is there now, and the tree moves it there on
the clock of the frames it is painted in.

```python
from sigil.elements import Tree, box, rule, text

AWAY = dict(opacity=0, translate_y=12)
tree = Tree(480, 200, stylesheet=[
    rule(".card", transition="300ms ease-out", starting_style=AWAY, ending_style=AWAY),
])
tree.render([box(text(name), key=name, classes="card") for name in ("intake", "review")])
tree.update(0.0)                      # a frame does this with its own time
tree.render([box(text(name), key=name, classes="card") for name in ("intake",)])
tree.update(1.0)                      # "review" begins to leave
```

`transition` is CSS's, and so are the five properties it states:
`transition_property` (names of declarations, `"all"` or `"none"`),
`transition_duration`, `transition_timing_function` (anything
`sigil.motion.ease` reads, a function among them), `transition_delay` and
`transition_behavior`. Several changes are parted by commas
(`"opacity 300ms, width 1s ease-in-out 200ms"`), or a list; a number is
seconds, so `transition=0.3` moves everything. A name covers what CSS has
it cover: `padding` its four sides, `border_color` the four edges',
`translate`, `scale`, `skew` and `transform` the transform declarations. A
name no such element declares is refused when it is rendered. A side that is
no longer stated changes to what the declaration for every side gives it.

- **What moves.** Every declaration with something between its two values:
  numbers, lengths, angles, colours, shadows and strokes paired in order,
  filters where both lists run the same ones, `offset_distance` along a path,
  the type and colour, and layout settings, whose neighbours move with them.
  A count, such as `column_count`, passes through whole numbers.
  Colours are mixed with each channel multiplied by its alpha, in sRGB, or
  in Oklab where either is written in `oklch()`, `lab()` or another of the
  wider functions. A value that is not stated is mixed as what it then is,
  so `opacity=0` moves to and from nothing stated, and a `font_style` of
  `"normal"` as an oblique of `0deg`. A gradient and a colour,
  a `mix_blend_mode`, a `font_family`, an italic and an oblique, a length and
  `"auto"`, or a percentage and a length neither of which is zero, have nothing between
  them and change at once, or half way with
  `transition="1s allow-discrete"`. A name a kind of the sketch's own
  declares moves too, as the kind's even where a layout setting is called
  so, by what its two values are: numbers, CSS text that differs only in its
  numbers, lists of as many parts, a `NamedTuple` staying one, and two
  colours where at least one is written as text. Two lists of four numbers
  are mixed as numbers, not as colours.
- **A change of mind** starts from where the value is. One turned back to
  where it came from takes as long to return as it had taken.
- **What is inherited** moves in what holds it: an element that states an
  `color` or a `font_size` passes down the values between, and what is in it
  follows, whatever transition of its own it states.
- **Entering.** `starting_style` is a dictionary of declarations, CSS's
  `@starting-style`: what the element changes from on the frame it is
  first mounted. Those of every rule that matches are laid over one
  another, and the element's own over them. `None` in it, as in an
  `ending_style`, takes the declaration back at that moment.
- **Leaving.** `ending_style`, named to match it, is what an element
  changes to when a description leaves it out. Until it has, it stays
  mounted among its siblings, in the flow, as an element whose
  `display: none` waits for a transition does in CSS, so
  `dict(opacity=0, height=0)` closes the gap it leaves and
  `dict(background=None)` fades its background away. With
  `position="absolute"` in it, the element stands where it stood, out of the
  flow, and the others take its place at once. That is so under the box
  layout; a layout of a sketch's own that has a `position` is told it, and
  places what leaves as it sees fit. What it holds stays as it was described,
  and follows a `color` or whatever else is inherited from it. A
  `transition`, or a `transition_delay` alone, in it is how the element
  changes as it leaves, in place of the one it states, so the last of a list
  may be the first to go. `placed.leaving` says that one is; `tree.find`,
  `tree.bounds` and `tree.hit_test` pass it over. Described again before it
  has gone, an element with a `key` is the same one and turns back; one
  without is another. Nothing stated, or nothing that takes time, and an
  element is let go in the render that leaves it out: its `parent` is
  `None`, as a node's taken out of a document is.

A change begins at the first time the tree is told after the description
that made it, so between `tree.render` and the frame's painting a tree
answers where things were. `tree.update(seconds)` tells it the time, for a
sketch that asks before then or paints a tree itself; `tree.paint()` with
no frame at work shows the time last told, and a tree never told one shows
what is stated. The makers its images and masks show are painted at that
time too. In a tree never told one, a tree or a page among them is as it was
when it was last told a time itself, or shows what is stated, and any other
maker is painted at 0. A still at a moment is the moment a run comes to, and in a
frame where nothing changes the tree does no work for any of this.

### An element that follows a signal

A signal or a computed of `sigil.signals` stands where a value goes in a
description. The element shows the value it has now, and when it changes
the tree states that one element again, and nothing else is described or
looked at:

```python
from sigil.elements import Tree, box, text
from sigil.signals import computed, signal

level = signal(0.2)

tree = Tree(480, 180, padding=24, gap=12, background="#101820", color="#e6edf3")
tree.render([
    text("Level ", computed(lambda: f"{level():.0%}"), key="reading"),
    box(key="bar", height=12, width=computed(lambda: 400 * level()),
        background=computed(lambda: "#ff7b72" if level() > 0.8 else "#58a6ff")),
])
level.set(0.9)
bar, reading = tree.find("bar"), tree.find("reading")
assert bar and bar.place.width == 360
assert reading and reading.shows == "Level 90%"
```

**Where one may go:**

- for any declaration: a layout setting (`width`, `padding`), the paint
  (`background`, `opacity`, `rotate`), the type and colour (`font_size`,
  `color`), and a name that a kind of the sketch's own declares;
- inside a list, a tuple or a dictionary of one: `border=(1, "solid",
  colour)`, `padding=(gap, 0)`, `variables={"accent": colour}`;
- for `classes`, or among the names in a list of them, where one that is
  `None` is no class, or as the condition of a name in a dictionary;
- for `stylesheet`, or among the rules and stylesheets in a list of them;
- for what an element shows: `text(label)`, a part of a text or of a `span`,
  what a span states, the picture of an `image`, the function of a `canvas`,
  and the `content` of a kind of the sketch's own, or a part of a list, a tuple
  or a dictionary given as that, where the kind then finds a tuple or a
  read-only dictionary of plain values;
- in `placed.set(background=colour)`, for an element already mounted.

A rule takes one through a variable,
`rule(".card", background=var("accent"))`, whose value the outermost element
gives as `variables={"accent": colour}`.

**What happens when it changes.** The write only marks the element, and runs
no function of the sketch's. Before the tree next lays out or paints, or is
told the time, each marked element is stated again once with its present
values, however many of them were written and however often. It is stated as
`placed.set` states it, so what a rule says of its new classes holds, its
`transition` plays, a layout is told the setting changed, and where the tree
is shown (as the sketch's own, by `image(tree)`, or worn by a world) the
change shows. A computed that comes to the value it had states nothing.

**Code that reads an element meets plain values.** `placed.own["level"]`,
`placed.settings.width` and `placed.shows` answer what the signal held when
the element was last stated, so a kind, a layout or a paint step of a
sketch's own is written as if no signal existed.

**Described again,** an element given the same signal in the same place is
unchanged, and goes on following it. Any other value given there, live or
plain, by a description or by `placed.set`, takes its place. An element that
leaves follows nothing from then on, and shows what it showed while its
`ending_style` plays.

**A value it cannot take** is refused when the element is stated, with the
element, the declaration and the signal named, and so is a computed whose
function raises. The error comes out of what asked: the paint, `tree.bounds`,
`tree.update`. The element keeps the value it had, and everything else that
changed shows. What a kind of the sketch's own cannot show it refuses in
`check_content`; without that a wrong value is met where the kind paints it.

What was refused is tried again with whatever changes next in the tree, and
shows once nothing is in its way, so it does not matter what mends it: that
signal, another beside it, `placed.set` or a new description. While it is
refused for the same reason nothing more is raised, unless the signal is
written again or the tree is described again: a kept tree never takes what it
had for what the signal holds, so `tree.render` raises as a new tree would, or
the next paint where that part was described as it had been and passed over.
Several refused at once are raised as one error, which has the others in its
notes.

**What is not live:**

- *A function given for a value.* `background=lambda width, height: ...` is
  a paint worked out from the box's size, as a `border_shape` may be, and a
  text's `move` is asked how each piece is drawn. None is run again because
  something it read has changed. Wrap what is to be followed:
  `background=computed(lambda: ...)`. Two are not given for a value: a step of
  `paint=` and the function of a `canvas` are run at every painting of the
  tree, so one that calls a signal itself shows what it holds then. In a sketch
  that is a function, a `canvas` and a `move` are run again only once what they
  read is another.
- *What is said once*: a `key`, a rule's own declarations, a `Stylesheet`,
  which steps `paint=` lists, the options of a text (`text_wrap`, `move`), the
  fields of a `layout=` object, the stops of a gradient and the parts of a
  `Stroke` or a `Shadow`, and what a `Tree` is made with. A computed that
  answers the whole gradient or shadow is followed:
  `background=computed(lambda: linear_gradient(low(), "#000000"))`.

### A condition, and styles that come and go

**A condition is a class.** A dictionary among the classes has a condition for
each name, a signal, a computed or a plain value, and the element carries the
name while that is true. A rule says what it looks like:

```python
from sigil.elements import Tree, box, rule, text
from sigil.signals import computed, signal

level, muted = signal(0.4), signal(False)

tree = Tree(480, 180, stylesheet=[
    rule(".meter", height=40, background="#203040", transition="background 200ms"),
    rule(".loud", background="#7a4a1e"),
    rule(".muted", opacity=0.4),
])
tree.render(box(text("Drums"), key="drums",
                classes=["meter", {"loud": computed(lambda: level() > 0.8), "muted": muted}]))
level.set(0.9)
tree.lay_out()
drums = tree.find("drums")
assert drums and drums.element.classes == {"meter", "loud"}
```

Only whether the condition holds is asked, so a count that goes from 4 to 5
states nothing. A function that is not a computed is refused, since it would
always be true. Where one name of several is carried, a computed answers it:
`classes=["disc", computed(lambda: "hot" if hits() > 8 else "cold")]`.

A condition of the whole page is a class of its outermost element,
`classes={"night": is_night}` beside `rule(":root.night", ...)`.

**A stylesheet that follows a signal** is for a whole set of rules, one that
comes from elsewhere or is chosen among several. `stylesheet=` takes a signal or a
computed that answers what a stylesheet is given: rules, a stylesheet, a list of
these, or `None` for none. In a list it stands where it is written, so its rules
win over equal ones before it and lose to those after it:

```python
from sigil.elements import Tree, box, rule, text
from sigil.signals import computed, signal

DAY = [rule(":root", background="#f3e7d3", color="#2b2a33", transition="background 900ms"),
       rule(".card", padding=20, background="#fffaf0")]
NIGHT = [rule(":root", background="#0d1424", color="#dfe6f5"), rule(".card", background="#18233b")]

is_night = signal(False)
tree = Tree(480, 180)
tree.render(box(box(text("Last ferry"), classes="card"), key="page", height="100%",
                stylesheet=[DAY, computed(lambda: NIGHT if is_night() else None)]))
is_night.set(True)
tree.lay_out()
page = tree.find("page")
assert page and page.color == "#dfe6f5"
```

When it changes, the element it is given to and everything in it are stated again
once, before the tree next lays out or paints, and nothing of a rule that went
remains. Each plays the `transition` it states, with the rules now in force. Rules
equal to those in force are no change. `sketches/cascade.py` turns a harbour from day to night so.

What it costs is what it reaches, so given to a card it is cheap, and given to
the outermost element it states every element, once. How long its changes take
counts too: an inherited declaration that changes over time, such as `color`,
states everything in the element in every frame of the change. So the background
above changes over time, and the colour at once.

A rule that is refused, by the layout or by an element deep inside, leaves the
stylesheet before it in force and everything as it was, a transition half way
among it. The error names the element, the signal and the rule. A `Stylesheet` is a
value and a rule's declarations are plain, so neither holds a signal: a rule takes
one through `var()`, as above. A tree's own `stylesheet=` stays as it was made.

### A child that is a signal or a computed

A signal or a computed stands among the children of an element too, or is
the whole of what `tree.render` is given. Its value is whatever a child may
be: an element, text, a number, `None` for nothing, or a list of these. When
it changes, the tree brings the children it stands for up to it, and looks
at nothing beside them:

```python
from sigil.elements import Tree, box, text
from sigil.signals import computed, signal

names = signal(["Kick", "Snare"])
clipping = signal(False)

tree = Tree(480, 180, padding=24, gap=12, background="#101820", color="#e6edf3")
tree.render(box(
    text("Channels"),
    computed(lambda: [text(name, key=name) for name in names()]),
    computed(lambda: box(text("Too loud"), key="alarm", background="#5a1420",
                         transition="opacity 300ms", starting_style={"opacity": 0}, ending_style={"opacity": 0})
             if clipping() else None),
    text("Master"),
    key="page",
))
page, kick = tree.find("page"), tree.find("Kick")
names.set(["Hat", "Kick", "Snare"])
clipping.set(True)
assert tree.find("alarm") and tree.find("Kick") is kick
assert page and [child.key for child in page.children] == [None, "Hat", "Kick", "Snare", "alarm", None]
```

**What happens when it changes.** The write only marks the child, and runs
no function of the sketch's. Before the tree next lays out or paints, is
told the time or is asked where something is or for a key, each marked child
is read once, those nearest the root first, and one in an element that goes
with that is not read. What it answers is described as `tree.render`
describes the whole, under what the elements it is in pass down at that moment: an element that is another is stated, what has come is
mounted and plays its `starting_style`, and what has gone plays its
`ending_style` first. A value that is the very same object is not looked into, nor is an item of a
list that is the very one it held in the same place, counted from its start or
its end, nor a signal or a computed in it that only moved. An empty one keeps its place, so what comes stands between the same
siblings.

An element and what it holds are brought up together where they need it: a
signal may turn a variable of the page from a number into a colour, or a rule,
along with the child that takes it. What is on its way out and cannot take
that goes at once.

**Which element is which.** Within one live child, elements are matched as in
any list: by `key`, or in order by kind. One with a `key` that comes back while
it is leaving is the same element and turns back, and one without is another. No element is ever matched
with one of another live child, whatever its key, so to move an element between
two lists have one computed answer both. A live child is itself the same one
wherever the very same signal or computed is given again; those written inline,
which are new in every description, are matched in order. So a sketch that
describes its whole tree in every frame may use live children in it, and what
they hold stays.

**What was set** on an element with `placed.set` outlasts a change of a live
child beside it. It lasts, for an element that a live child holds, until that
one is read again.

**A stylesheet** stated on what comes is in force there and in what it holds,
and is gone with it.

**Several may be nested.** The list a computed answers may hold further signals
and computeds, each of which is read alone when it changes. `each` below makes
one for every row of a list.

**A value it cannot take**, a function that raises, and anything in what comes
that is refused, however deep, change nothing: the tree goes on showing the
children it had, each still the same mounted element. It is tried again as a
refused value of an element is, and a signal that only what was refused
follows brings that about too. The error comes out of what asked and names the element and
the signal. A generator is refused, since it would run after the computed has
finished and what it reads would not be followed: answer a list. A function
that is not a computed is refused too: `box(lambda: ...)` is
`box(computed(lambda: ...))`.

### A list and a condition

`each(items, component)` is a row for every item of a list, and
`when(condition, component)` is there while a condition holds. A *component* is a
function from data to whatever a child may be. Both answer a computed, so they
stand wherever a child does. In the body of a sketch that is a function each row
is a component whose body runs once, as *A sketch that is a function* above
tells. What is said here is so there too, where it does not say otherwise:

```python
from sigil.elements import Tree, box, row, rule, text
from sigil.signals import each, signal, when

AWAY = dict(opacity=0, height=0)
STYLESHEET = [rule(".track", height=40, transition="300ms ease-out", starting_style=AWAY, ending_style=AWAY)]

tracks, is_recording = signal(["Drums", "Bass"]), signal(False)
tree = Tree(480, 180, color="#e6edf3")
tree.render(box(
    each(tracks, lambda name: text(name, classes="track"), fallback=lambda: text("No tracks")),
    when(is_recording, lambda: text("Recording")),
    stylesheet=STYLESHEET,
))
drums = tree.find("Drums")
tracks.set(["Bass", "Keys", "Drums"])
assert tree.find("Drums") is drums and tree.find("Keys")
```

**The items.** `items` is a signal or a computed that holds a list, a tuple or a
range, whose changes are followed, or such a collection itself. A dictionary gives
its keys, and the signal that holds one is written another,
`state.set({**state(), "Hat": 0.4})`. A signal that holds a view of one shows
its dictionary as that is now, so of an alteration that keeps the length nothing is
known. The component is handed the item as it is, and with a second argument that has
no default its place in the list as a live value too, `def track(name, place)`. While there is no item, the
`fallback=` is there, and `None` is a list with none. An iterator is refused, since
it can be read only once, and so is a set, which has no order, and a text, which is
one item: `[*word]` is a list of its letters.

**An item is what its row is known by,** so one that cannot be hashed is refused, as a
dictionary cannot. Two are equal as two keys of a dictionary are: `==` is asked only of
those with one hash, so items of several kinds may stand in one list. Two equal ones are
two rows, and which is which is told so:

- What the list begins with and ends with as it did before keeps its rows, each by its
  place. Of what is between, a list that has only lost some has the rest in the order
  they were: where the first of two equal items is taken out, the first of their rows
  goes. In any other list equal items are paired in the order they occur, the first
  with the first. Solid 2 has the same rule.
- An item that finds none that way takes the row of an equal one that is on its way
  out, the first that left. Solid has nothing that leaves in time, and makes a new one.
- `tree.find("l")` is the first of them.

What becomes of the rows:

- An item that is new runs the component once. Another order moves the elements
  and runs nothing, and neither does an item equal to the one before. The row of an
  item that is gone goes.
- A row that comes back while it is leaving turns back, and is the row it was: its
  component is not run, so a signal that made is as it stands. So is one that was
  on screen all along while a list without it was refused. Once a row has gone, its
  item brings another.
- An element that is alone in its row and states no `key` is known by the item:
  `tree.find("Drums")` above, and its `placed.key`. Where a component answers
  several, each has only the key it states.
- In a sketch that is a class, and in a tree of your own, a change of a signal that
  the component itself read runs it again. The row is the same one: its
  element stays mounted and its `transition` plays.

**What a row shows may be replaced while the row stays.** List what names each, and
have the row look up the rest in a computed:

```python
from sigil.elements import Tree, box, text
from sigil.signals import computed, each, signal

flights = signal({"BA 12": "Rome", "LH 7": "Oslo"})

def flight(number):
    return text(number, " to ", computed(lambda: flights()[number]))

tree = Tree(480, 240)
tree.render(box(each(flights, flight)))
oslo = tree.find("LH 7")
flights.set({"LH 7": "Bergen", "BA 12": "Rome"})
tree.paint()
assert oslo and tree.find("LH 7") is oslo and oslo.shows == "LH 7 to Bergen"
```

A write of the list has all its items gone through once, to compare each with the one
before; described are only the rows that are others, wherever in the list they are. A
value that changes often is best a signal of its own, which looks at no list: an
item may be an object that holds signals, which the component gives to what shows
them. An object altered in place, without one, is the very item its row was made
for, and the row goes on showing what it did.

**Values that change where they stand** are listed by position, each read in a
computed, so that none leaves as they move. Listed themselves, a level that goes from
0.2 to 0.5 would be one item gone and another come:

```python
from sigil.elements import Tree, box, row
from sigil.signals import computed, each, signal

levels = signal([0.2, 0.9, 0.9])

def bar(index):
    return box(width=20, height=computed(lambda: 200 * levels()[index]), background="#58a6ff")

tree = Tree(480, 240)
tree.render(row(each(range(3), bar), gap=4, align_items="flex-end"))
levels.set([0.5, 0.5, 0.1])
second = tree.find(1)
assert second and second.place.height == 100
```

Things that move are objects that hold signals, and are the items themselves:
`each(discs, lambda disc: box(translate_x=disc.x))`.

**A condition** is a signal or a computed, of which only the truth is asked. A
level that goes from 4 to 5 runs nothing. What the component answers comes and goes
with its stylesheet, and turns back when it comes back while it is leaving. The
component runs each time the condition comes to hold; what it is to remember from
one time to the next is a signal made outside it. In a class that is so while it is
still leaving too, where in a body the panel that turns back is the one it was.

`when(is_day, day, fallback=night)` shows `night()` while it does not hold. For one
of many, list the one: `each(computed(lambda: [page()]), show)` runs `show` with the
page there is, and once more as another comes.

**What is refused**, an item that cannot be hashed or a component that raises or answers
what is no child, changes nothing of the list where no body holds it, and the error
names the list and the item. In a body a row whose component raises or answers what is
no child keeps no other out, and neither does a new row with a live value that raises, or with
a value that the layout refuses, as *A sketch that is a function* tells. Given to either, a function that is not a computed is refused,
`each(lambda: ..., card)`, and so is an element where the component goes, which is
given without calling it.

**In a `draw`,** which describes everything in every frame, write
`[card(item) for item in items]`. An `each` called there is a new one in each
frame and makes every row anew, which shows the same and costs more.

### The house's pieces: `sigil.kit`

A sheet of specimens is made of pieces, each a function that answers an
element, and `sigil.kit.STYLESHEET` is the stylesheet that styles them
all. The tree is given the stylesheet, or in a sketch the outermost element is
(`return kit.stage(..., stylesheet=kit.STYLESHEET)`), and with it the look's
ground, colour and type:

```python
from sigil import kit, shapes
from sigil.elements import Tree

def star(**corners):
    def draw(graphics):
        graphics.fill(kit.PALETTE.figure)
        graphics.path(shapes.contain(shapes.star(**corners))(graphics.width, graphics.height))
    return draw

tree = Tree(900, 480, stylesheet=kit.STYLESHEET)
tree.render(kit.stage(
    kit.columns(
        kit.section("One star, two corners", kit.comparison(
            kit.figure(kit.well(star(), height=200), label="Sharp", caption="The star as it is made."),
            kit.figure(kit.well(star(corner_radius=0.12), height=200), label="Rounded", code="corner_radius=0.12"),
        ), note="The same five points.", code="shapes.star()"),
        kit.section("Round the outline", kit.numeral(f"{shapes.star().length():.2f}", caption="units, for a radius of 1")),
        spans=(8, 4),
    ),
    title="Corner shapes",
    subtitle="A corner is turned over by a radius, and says how by its shape.",
))
```

**The look** is ink on warm paper, set in Helvetica on twelve columns.

- *Colour.* `sigil.kit.PALETTE` has them by name: the ground `background`, the
  flat field `cell` a specimen stands on, the ink `foreground` of words and
  `figure` of what is drawn, the grey `ash` of what is said beside, and the
  hairline `rule`, which fills nothing but a track. `warm`, a red, is the one
  accent: it is for what is live, what changed or what is being spoken of, and
  everything else is ink or grey. `rose` is a tint to lay behind something in
  the accent. `cool`, a dark grey, and `sky`, a middle one, are for further
  bars, dots and shapes that a sheet must tell apart. A sheet has one very large
  figure in the accent, and any other large number on it is ink
  (`color=kit.PALETTE.foreground`, or `minor=True`): of two in red neither is the
  one spoken of.
- *Rules.* A heavy one lies over a section and under the title of a sheet that
  opens with none, and a hairline between the rows of a table.
- *Type.* A large tight title, one very large figure where a sheet is about a
  value, a bold heading of 15 units, and small lines of 11 to 13 beside them: a
  note, a label, a caption, and code in a face of one width. All of these are in
  the look's own face, whatever face the sheet is set in. Figures in a table and
  a figure that is live are all of one width.
- *The title* keeps to one line over the first eight columns: it is 64 units
  high, 48 where it is longer than 26 letters and 38 where it is longer than
  34. Those are sizes for a sheet about 1200 wide, and a wider one has room for
  `rule(".title", font_size=72)`, or `.title.long` where the title is that.
- *A dark field* is for what gives off light, which paper cannot show:
  `kit.well(..., dark=True)` is one dark module of a sheet that stays paper, and
  what stands in it is set light on dark, in the colours of `sigil.kit.DARK`.
  Type in a gradient or in colours of its own stands on whichever field keeps
  clear of both ends of it, the palest part and the darkest. A colour that is
  dark enough for paper on the whole may still have an orange in it that small
  type is lost in there.
- *A scene* stands in soft light on a ground of its own, one module of the
  sheet: `sigil.kit.studio`, below.

**What a piece says may be a signal** or a computed, its words and its values
alike, so a sketch whose body runs once makes each piece once and the piece
follows what it was given:

```python
from math import sin

from sigil import kit, sketch, use_time
from sigil.signals import computed

@sketch(size=(480, 320))
def loudness():
    time = use_time()
    level = computed(lambda: 0.5 + 0.4 * sin(time()))
    reading = computed(lambda: f"{level():.0%}")
    return kit.stage(
        kit.numeral(reading, caption="of the loudest"),
        kit.meter(level, "Load", reading),
        kit.timeline([0, 0.25, (0.5, "half"), 0.75, (1, "whole")], at=level),
        title="Loudness", stylesheet=kit.STYLESHEET,
    )
```

What frames a sheet:

- `sigil.kit.stage(*content, title, subtitle, footer)` is the whole
  surface: a title with its subtitle beside it, from the ninth column on or
  under it where there is no room, over content that takes the
  room left. A heavy rule lies under the title, or the rule of the section the
  content opens with, and a hairline over the footer; `ruled=False` draws
  neither.
- `sigil.kit.columns(*parts, spans=(8, 4))` sets parts side by side on the
  sheet's twelve columns, each as many of them wide as `spans` says, or all
  of one width. What comes to more than twelve goes on in a further row.
- `sigil.kit.section(heading, *content, index, note, code)` is content under a
  rule and a heading, a sentence beside the heading and the words of code that
  made it at the far edge. `index` is a number before the heading, light on ink. `minor=True` is the lesser register, under a thin
  rule, for a part of a section or of a well.
- `sigil.kit.comparison(*figures)` sets figures side by side in columns of
  one width, all in one row, or `columns=3` to a row where there are more.
- `sigil.kit.figure(*content, index, label, code, caption)` is content under its
  name, with the setting that made it, over its caption. The setting stands
  under a well, an image or a canvas, so the wells of a comparison start at one
  height, and over content of any other sort. A specimen has both, the code first
  and then a sentence of what that does. `index` is the number it
  is spoken of by, light on ink. A picture with a name and a remark is a
  `figure` round a `well`.
- `sigil.kit.well(*content)` is the flat field a specimen is shown on. An
  element stands at its centre, or where `place` says (`"start"`,
  `"end stretch"`: down, then across, as CSS `place-items` reads them); a
  function of a graphics is a canvas over all the room inside its padding.
  `dark=True` makes it a dark one.
- `sigil.kit.panel(*content, eyebrow, title, note)` is a flat field with a
  small line, a title and a note at the title's far edge, and
  `sigil.kit.title_card(title, eyebrow, subtitle, notes)` a title between
  its lines with notes ranged at the far edge. Both take `ruled=True`.
- `sigil.kit.instrument(picture, *readings, picture_label, readings_label)`
  is a picture beside a panel of what is read from it, and
  `sigil.kit.thumbnail(*content, size=(320, 180), width=160)` is content
  laid out at one size and shown at another.

What shows a value. A share is a number from 0 to 1, and one beyond
either end is read as that end:

- `sigil.kit.numeral(value, unit, label, caption)` is one figure as large as a
  sheet has them, in the accent: the value the sheet is about. Three digits and
  a sign fit four columns of a sheet 1200 wide, and more than four characters
  are set smaller. Its first stroke starts at the edge of the column, and its
  unit stands as far from a 1 as from an 8. `minor=True` is a smaller one in ink, for one of several. A
  keyword of type (`font_size`, `letter_spacing`) is of the figure, `color` of the
  figure and its unit, which with `"currentcolor"` are in the colour of the
  words round them, and any other keyword is of the box round it all. A figure of
  one digit or two leaves most of its columns empty: `aside=` is what stands in
  that room, a small table of what was counted or a drawing of what was measured,
  and ends level with the figure's foot.
- `sigil.kit.table(rows, heads=, marked=, left=)` is rows under hairlines, the first
  column at the left and the others ranged right, but for those whose places,
  counted from 0, are in `left`: a column of words is ranged left with its head. A
  cell is words, a number, a
  signal or an element, and the row in the place `marked`, counted from 0, is
  set in the accent, its code and its captions too; a place with no row is refused. `rows` may be a signal of
  rows, and then the table has the rows it has now. `min_rows=` is how many
  stand from the start, hairlines over nothing until they are filled, so that a
  table that fills keeps its height; any other part that waits for its first
  value holds the height of its full state by a `height=` of its own. The first
  column takes the room the others leave, unless `grid_template_columns` says
  otherwise.
- `sigil.kit.chart(series)` is a line over an axis, with hairlines across it and
  their numbers at the right. A series is values, pairs, a mapping of one number
  to another or a function of x, and several are a mapping of a name to each,
  whose names stand at the ends of the lines in place of a legend. It is told of
  below.
- `sigil.kit.tag(index, name)` is the number a figure or a section has as its
  `index`, the same light on ink, before a name in the row of a table that
  speaks of it, or by itself over a part of a picture. A length in a picture is
  marked by `dimension` of `sigil.plot`, in a plot laid over it.
- `sigil.kit.output(readings)` lists measured values from a dict, each
  name at the left and its value at the right. A value is shown as it is
  given, so Python's own format says how many digits:
  `f"{seconds:.2f} s"`. Here, in a table and in a numeral the hyphen before a
  digit is drawn as a minus.
- `sigil.kit.meter(share, label, reading)` is a bar over its track and
  `sigil.kit.gauge(share, reading)` an arc round one, whose track runs from
  `start` to `end` round a hole whose `inner_radius` is a share of its own.
  `bar=` fills that one's bar. A meter of several shares is one bar in as many
  parts, laid end to end with the ground between them, in the accent, the ink and a
  grey, and `bar=` is then a fill for each. The track says there is a whole that
  could be filled, and `track=False` leaves it out where a bar is only as long as
  what it stands for.
- `sigil.kit.dial(angle, ticks=)` is a hand in a round of ticks, clockwise from
  the right: which way something points, where a gauge is how much there is.
- `sigil.kit.scrollbar(view=, content=, at=)` is a thumb as long as the
  share the view shows, `at` a share of its way along; `orientation` may
  be `"horizontal"`.
- `sigil.kit.timeline(marks, at=)` is a rail with a tick at each `(share, name)`
  and a lesser one at each bare share, marked across at the share `at` where it
  stands now. A name is centred under its tick, and at either end of the rail
  ranged to that end. A ruler is one too.
- `sigil.kit.strip(marks)` is a mark for each of many items, a colour or
  `(colour, share)` for one that stands as high as a share of the strip. The
  marks lie on whole units with one between, so that hundreds of them are as
  even as three.
- `sigil.kit.legend(entries)` is a list
  of `(colour, name)` or `(colour, name, note)`, and
  `sigil.kit.console(rows, visible=)` the last rows of a list, each text or
  `(text, level)`: the stylesheet sets `warn` and `fail` in the accent, and
  `levels=` colours any other. Either may be given a signal of its list.
  A signal of rows here and in a table is followed as `each` follows its items:
  `None` is no rows, two equal rows are two, and a row that cannot be hashed, as one
  that holds a list, is refused.
- `sigil.kit.ticker(*content, scrolled=, gap=)` is a row that runs past a
  window with no seam. `scrolled` is how many units it has run to the
  left, and the loop is as long as the row is laid out.

```python
level = 0.5 + 0.4 * math.sin(time)
kit.table([("01", 0.42, "12.5 px"), ("02", 1.08, "8.0 px")], heads=("ball", "speed", "radius"), marked=1)
kit.table([(kit.tag(1, "Halo"), "under it", 0.14), (kit.tag(2, "Rim"), "within", 0.09)], heads=("", "where", "share"), left=[1])
kit.numeral(3, aside=kit.table([("Ring, Bar", 552), ("Bar, Pill", 543), ("Pill, Ring", 81)], heads=("in common", "square units")))
kit.meter(level, "Load", f"{level:.0%}", bar=kit.PALETTE.cool)
kit.meter((0.52, 0.21), "Text", "112.3 KiB", bar=(kit.PALETTE.figure, kit.PALETTE.ash))
kit.gauge(level, f"{level:.2f}", start="-180deg", end="0deg", inner_radius=0.6)
kit.timeline([(unit / 4, f"{unit}") for unit in range(5)], at=level)    # a ruler from 0 to 4
kit.strip([kit.PALETTE.warm if place % 7 == 0 else kit.PALETTE.figure for place in range(120)])
kit.console(log, visible=5, levels={"cue": kit.PALETTE.sky})
kit.ticker("DOOR OPEN", "REVISION 12", scrolled=40 * time, gap=18)
```

**A chart.** The shortest call is a whole one: a line in ink from the first datum
to the last, a tick wherever there is room for its words, and nothing out past the
ends of it. What it is told says what the sheet is about:

```python
from math import exp

from sigil import kit, scales

def falloff(radius):
    return lambda distance: exp(-distance * distance / (2 * radius * radius))

kit.chart([3, 5, 4, 7])
kit.chart([36, 80, 36, 80], curve="step-after", at=3, marked=True, height=140)
kit.chart({"near": falloff(2), "broad": falloff(14)}, x=(0, 40), marked="broad", names_at={"near": 2, "broad": 14})
kit.chart({"thin": 3, "medium": 5, "wide": 9}, kind="bar", marked="wide")
kit.chart(lambda size: 1 + size * size / 16, x=(0, 120), x_ticks={0: "0 px", 60: "60", 120: "120 px"},
          y=scales.log((1, 1000)), y_ticks=(1, 10, 100, 1000), y_tick_format=",")
```

- `kind` is `"line"`, or `"bar"`, a bar for each datum of one series, from a line
  at zero, with its value written at its end. Where the values would run into one
  another, there are numbers beside the bars in their place, as there are where
  `y_ticks` asks for them. Bars run across where the names come second,
  `[(3, "thin"), (5, "wide")]`, the first of them topmost, and that is the way for
  names that are long: under upright bars those there is no room for are left out.
- `curve` is a plot's: `"linear"`, `"monotone-x"`, `"step"`, `"step-before"` or
  `"step-after"`.
- `marked` is what is spoken of, in the accent: the name of a series or of a bar,
  or `True` for the only series. The other series are ink and then greys. A name
  that none of them has is refused, here and in `names_at`.
- `at` is where it stands now: a dot on every line, and an upright through it
  where the lines go on. A series, `at` and `marked` may be signals.
- `names_at` puts a name beside its line at that x, one for all or a mapping of
  a name to its own. Left out, the names stand past the ends, clear of one another
  and broken into lines where they are long, and the numbers at the left.
- `x` and `y` are a plot's scales or domains, so `scales.log` goes by tens.
  `x_ticks` and `y_ticks` are about how many, the values that have one, or a
  mapping of a value to its words, and with `()` there is no axis.
  `x_tick_format` and `y_tick_format` are how a number is written, and `y_margin`
  the room the numbers beside the chart take, in units, for one that stands still
  while they grow or ends where another does.

What none of that says is said with `sigil.plot`, which it is made of. Layers, or
functions of a graphics and the plot's field, come after the series and are drawn
over it, under the names and the dots, and the chart is as wide as they and the
series need; a layer given as a series is drawn as it is:

```python
from sigil import kit
from sigil.plot import area, label, line, rules

kit.chart(area([4, 9, 6, 8], fill=kit.PALETTE.rose), line([4, 9, 6, 8]), at=3)
kit.chart([159, 180, 236], rules(y=300, stroke=kit.PALETTE.foreground),
          label("budget", 0, 300, text_align="left", offset=(0, -6)))
kit.chart({"held": [1, 2, 4], "asked for": line([2, 3, 4], stroke=kit.PALETTE.ash, stroke_dasharray=(3, 2))})
```

It fills the room it is given and is 300 by 150 where nothing decides its size. On
a dark field it is light on dark, as the pieces are; there `place="stretch"` has a
well give it all its room.

What shows code. `sigil.kit.source(call)` is the words a `lambda` is written
in, so a specimen is labelled by the call that made it and the two never part. Of a
function or a method with a name it is the lines, from the margin on, without the
sentence that documents it and without what decorates it. Both are the words that
are running, though the file may have been saved with others since.
`sigil.kit.listing(*lines, marked=)` is lines of code with the words that
do the work in the accent, which is `accent=kit.DARK.warm` where the lines stand
in a dark well:

```python
CALLS = [lambda: blur(badge, 3), lambda: invert(badge)]

kit.comparison(kit.figure(image(call(), width=200, height=120), code=kit.source(call)) for call in CALLS)
kit.section("Ask the scene", kit.listing("met = scene.raycast(x, y)", "met[0].point", marked=("raycast", "point")))
kit.section("The step, as it is written", kit.listing(kit.source(hatch), marked="clip"))
```

**A scene.** `sigil.kit.studio(*things, reach=, floor=)` is a `scene` in a
photographer's studio. What a smooth surface looks like is what it mirrors, so
its light comes from panels that are there to be seen. Each `sigil.kit.LightPanel`
is said once, and is both a lamp, which lights and casts, and a bright shape with
an edge in the surroundings, where the lamp stands. Every sketch that stands in it
is lit alike:

```python
from sigil import kit
from sigil.world import camera, material, sphere

kit.studio(sphere(0.8, material=material("#1b1b18", roughness=0.3)), camera((0, 3, 6), fov=0.5),
           reach=1.5, floor=-0.8)
```

- `reach` is how far the subject comes from its middle, which is `target`, the
  middle of the scene unless it is said. The panels are as many times farther off
  and larger, so a subject of any size is lit alike; at 1 their lengths are units of
  the scene.
- `floor` is how high a ground lies for the subject to throw its shadow on, and
  without it there is none. `ground` is its colour, and what a mirror sees below
  with a floor or without, so a scene that brings a floor of its own says the colour
  of that.
- `panels` are the light there is, by name. `sigil.kit.LIGHT_PANELS` is what it has
  otherwise: a key at the left of the camera and above it, a tall strip across from it,
  a strip behind for an edge of light, a bank overhead and a broad dim fill at the right.
  The camera looks in between the key and the fill, so what is flat and faces it mirrors
  the dark there.
- `turn` turns them all about the subject, lamps and surroundings by one angle, and
  may be a signal or a computed.
- What else it is given is what `scene` takes. Its `tonemap` is `neutral` unless it is told.

A panel is `LightPanel(azimuth, elevation, distance, width, height, color=,
illuminance=, shadows=)`: where it stands round the subject and how high, as
`three_point` says it, how far off, how large, and how many lux it brings to the
subject. As many from a larger one make a softer shadow and a dimmer shape in the
mirror. One that is left out is gone from the light, from the shadows and from every
mirror:

```python
from sigil import kit
from sigil.kit import LIGHT_PANELS, LightPanel
from sigil.world import World, camera, material, scene, sphere

steel, view = sphere(0.8, material=material(metallic=1, roughness=0.05)), camera((0, 0.6, 6), fov="24deg")
window = {"Window": LightPanel("-70deg", "20deg", 5, 3.2, 3.4, "#c9dcff", illuminance=4000, shadows=True)}

rooms = [
    kit.studio(steel, view, reach=1, turn="30deg"),
    kit.studio(steel, view, reach=1, panels={name: panel for name, panel in LIGHT_PANELS.items() if name != "Over"}),
    kit.studio(steel, view, reach=1, panels={"Rim": LIGHT_PANELS["Rim"], **window}, ground="#2b2a28"),
    kit.studio(steel, view, reach=1, lamps=None),                             # mirrored, and no lamp is lit
    scene(steel, view, kit.studio_lamps(window, reach=1), ambient_intensity=0),             # the lamps alone
    scene(steel, view, environment=kit.studio_surroundings(window, ceiling="#0b0b0c")),     # what is mirrored alone
]
pictures = []
for room in rooms:
    world = World(240, 240)
    world.render(room)
    pictures.append(world.image())
```

The two halves are `sigil.kit.studio_lamps`, a list of rectangles of light, and
`sigil.kit.studio_surroundings`, an `environment`, for a scene that has the other of
its own. `studio` takes either in its place, `lamps=` and `environment=`, and `None`
for none of it. The surroundings say what is between the panels, `ceiling` and
`wall`, which are dark, since a panel is seen by the dark beside it; `white`, the
candela per square metre that white stands for, which a scene with an `exposure` 1000
times as high says 1000 times lower; and the `diffuse` and `specular` of an
`environment`. `studio_surroundings({})` is the room with no panel in it, for lamps
that go their own ways. Nothing in it is brighter than white, so a panel that is
is shown white, and lights by its lamp. The lamps stand near and the surroundings far off,
so on a mirror that is not in the middle, the shine of a lamp and the panel in the
surroundings lie a little apart.

`sigil.kit.three_point` is three bare lights from far off, for a scene that has
no ground and no room. A smooth surface mirrors spots of them and is dark between, so
they are for dull bodies. `sigil.kit.orbit_camera` goes round a subject.

**Restyling.** A piece states no colour, size or distance. It carries a class:
its own name (`.stage`, `.well`, `.title_card`, `.meter`), and for a line of text
the name of the keyword that gave it (`.title`, `.subtitle`, `.footer`,
`.heading`, `.note`, `.label`, `.code`, `.caption`, `.eyebrow`, `.index`,
`.unit`). A measured value is `.output`, in a line that is `.reading`, in a list
that is `.readings`. The parts are classes too: `.header`, a stage's title with
its subtitle in a `.title_row`, `.content`, what a stage holds, `.column`, one part of the columns,
and `.head`, the line over a section or a numbered figure; `.titles`, the
lines of a panel or a title card, `.titled`, a panel's title with its note,
and `.notes`; a numeral's `.number` and `.aside`; a table's `.cell`, with `.measured` after
the first column, `.left` beside it in a column of words, `.heads` and `.marked`;
the `.track` and `.bar` of a meter and a
gauge, each an `.arc` in a gauge; the `.parts` of a meter of several shares, each a `.bar` and a `.part`, `.second`, `.third`, and the `.rest` of the whole; a `.strip`; a dial's `.round` and `.hand`; a scrollbar's
`.thumb`; a timeline's `.rail`, `.marks`, `.mark`, `.tick` and `.now`; a legend's
`.entry` and `.swatch`; a ticker's `.run`. `.first`, `.last`, `.minor`, `.long`, `.longer`, `.far`,
`.under`, `.dark`, `.ruled`, `.horizontal` and `.vertical` stand beside another class, as in `.heading.minor`. A
`.chart` is drawn in its `color` and in variables its rule states: `chart-marked` for the accent,
`chart-second` and `chart-third` for further series, `chart-words` for its numbers and `chart-axis`
for its axis; `variables={"chart-marked": ...}` on a call is another for that one. A rule after
the kit's restyles a piece wherever it stands, a keyword on a call restyles that
one, and `classes=` adds a class of the sketch's own beside the piece's:

```python
stylesheet = [kit.STYLESHEET, rule(".well", background="#ffffff"), rule(".content", gap=40)]
kit.well(draw, height=200, padding=24)
kit.comparison(figures, grid_template_columns="2fr 1fr 1fr")    # the first twice as wide
```

`sigil.kit.stylesheet(palette, spacious=False, plain=True)` is the same look in
another `sigil.kit.Palette`, `sigil.kit.DARK` for a whole sheet that is dark; with a
smaller title and closer margins, for a surface that is filled; or with what a
well holds at its top left, which `sigil.kit.PLAIN_STYLESHEET` is by itself.
`sigil.kit.page_stylesheet(palette, spacious=False)` is it as CSS. A page
that `sigil.kit.page` frames carries the same classes, `.stage`, `.header`,
`.title`, `.subtitle`, `.content` and `.footer`, and its CSS styles the
`.section` with its `.head`, `.heading`, `.note` and `.code`, the `.label`,
`.caption`, `.output`, `.index` and `.number`, and the `.well`, that a page
writes itself. A heavy rule lies under its title unless the first thing in it is
a `.section`, and `ruled=False` draws no rule. The palette is there as custom
properties, `var(--warm)`. A name or a caption that wraps in one figure of a
comparison moves what is under it in that figure alone, so what is to be
compared is written to one length of lines.

## Plots: `sigil.plot`

`sigil.plot` draws data by two scales, in whatever box layout gives it. It
is an extra, imported by its own name: nothing else in the package needs it
but `sigil.kit.chart`, which is a plot in the house's look. `plot(...)` is one element, made of the layers it is given,
the first beneath:

```python
from sigil import scales
from sigil.elements import Tree
from sigil.plot import area, axis, bars, dots, line, plot, rules

trials = [{"dose": 2, "response": 11}, {"dose": 90, "response": 24}, {"dose": 4000, "response": 61}]

tree = Tree(900, 260, padding=20, gap=20, background="#0e1013", color="#ede9e0", font_size=11)
tree.render([
    plot(axis("x"), axis("y", grid=True), area([3, 5, 4, 7]), line([3, 5, 4, 7]), flex_grow=1),
    plot(axis("x"), axis("y"), bars({"Staghorn": 45, "Holly": 41}, corner_radius=2), flex_grow=1),
    plot(axis("x", label="dose"), axis("y"), rules(y=20), dots(trials, x="dose", y="response", radius=4),
         x=scales.log((1, 10_000)), flex_grow=1),
])
```

- `line`, `area`, `bars` and `dots` draw data; `rules(x=, y=)` draws a
  line across at a value, `label(words, x, y)` sets words at one, and
  `axis("x")` or `axis("y")` is an axis, with `grid=True` for a line
  across at every tick. An axis is drawn only where it is asked for
- Data is pairs, values alone (at 0, 1, 2 and on), a mapping, a NumPy
  array, or records with `x=` and `y=` naming what is read from each: a
  key, an attribute, a place in a sequence, or a function. A `line` and an
  `area` also take a function of x, read once for as long as the x scale is the
  same. `None` and a number that is not finite
  leave a gap, and stretch no scale
- `x=` and `y=` are scales or domains: `(0, 100)`, two dates, or a list of
  names. The range is the plot's box, whatever the scale says. One left out
  is found from the data, rounded outward to a tick, and what `bars` stand
  on is a scale of names. Bars run across where the names are the y
- `fill=` and `radius=` on `bars` and `dots` may be functions of the
  record. `base=` on `area` and `bars` is what they are measured from, so a
  function that answers the sum so far stacks one layer on another
- `shape_rendering="crisp-edges"` on a `line` or `bars` lays what is level or
  upright on whole units, so that every bar is as wide as the next and a flat
  line is as dark as another. What slopes is where the data puts it
- A `width`, a `stroke_width`, a `radius` or a `corner_radius` below 0 and
  `samples` below 1 are refused where the layer is written

`flush=True` on an `axis` keeps the words at its ends within them, so nothing
stands out past the plot there. `background=` on a `label` or an `axis` is laid behind its words and hides
what is drawn before them, and `padding=` the room it has round them.
`offset=` stands an axis that many units off the edge of the plot it is at, and
`text_align="right"` on an axis of y has its words end in one line. An
axis that stands over the data, by `at=`, comes after what it covers.

The axes find room inside the box for their own words, so the field moves
as the words change; `axis("y", margin=40)` holds it still. However much they
ask for, a fifth of the box is left to the data. Nothing states a
colour or a size: a plot is drawn in the `color` and type of where it
stands, behind the data more faintly, and carries the class `plot` for a
rule to style. A colour a layer is given may be `var("name", fallback)`, which
has its value where the plot stands. It shrinks and grows with its box, and is 300 by 150 where
nothing else decides its size. Where data leaves its domain it is drawn outside the axes
unless `clip=True`.

**A drawing to measure** is a plot whose units are its own. `view_box=(left, top,
width, height)` takes the place of `x` and `y`, as SVG's `viewBox` does: y runs down,
one unit is as long across as down, and what it names is as large as there is room
for, in the middle of it. A drawing as large as it is told, or laid over a picture
that has a size already, says instead where 0, 0 stands in its box and how many units
of the page one of its own is: `origin=(164, 34), unit=4.5`. `path(outline)` draws a `sigil.Path` in those units,
`dimension(length, start, end)` marks a length from one place to another, and every
other layer is as it was: `label` sets words at a place, `dots` marks one, `rules`
is a grid and `axis` numbers its edge:

```python
from sigil import Path, kit, shapes
from sigil.plot import axis, dimension, dots, label, path, plot, rules

plate = shapes.xywh(0, 0, 80, 50, corner_radius=14, corner_shape="bevel")

plot(path(plate), view_box=(-10, -10, 100, 70))
kit.well(plot(
    rules(x=range(0, 81, 10), y=range(0, 51, 10), stroke=kit.PALETTE.rule),
    axis("x", ticks=range(0, 81, 40), flush=True),
    path(plate, fill=kit.PALETTE.background, stroke=kit.PALETTE.figure, stroke_width=3),
    path(Path.line(0, 0, 80, 50), stroke=kit.PALETTE.ash, stroke_dasharray=(3, 3)),
    dimension("80", (0, 0), (80, 0), offset=10),
    dimension("14", (0, 0), (0, 14), anchor="left", offset=6, color=kit.PALETTE.warm, font_weight=700),
    dots([(40, 25)], radius=4),
    label("the middle", 40, 25, text_align="left", offset=(8, 0), background=kit.PALETTE.background, padding=(1, 4)),
    view_box=(-12, -12, 104, 74),
), height=260, place="stretch")
```

- The width of a line, its dashes, a radius and the size of type are units of the
  page there too, so a small thing drawn large has no thicker an outline
- `path` is a line, or filled where `fill=` is stated and drawn round only where
  `stroke=` is too. As a drawing it has a `view_box`, or an `origin` and a `unit`:
  `plot(path(outline), view_box=outline.bounds())` is the whole of it. In a plot of
  data its points are values, on linear scales and y upward, and each scale is
  stretched apart from the other. `shape_rendering="crisp-edges"` lays what is level or
  upright in it on whole units, for a ruler, a tick or a guide
- `dimension` has its words over it, and at the right of one that is upright, or on
  the side `anchor=` says, `"top"`, `"bottom"`, `"left"` or `"right"`. `offset=` stands
  it that far off the two places to that side, clear of what it measures. Words along
  a line that slants lie along it, and with `None` there are none. A number is written
  to four places at most, below 0 with a minus sign. `color=` and any of the text style
  are its own. Two that meet share the tick between them, and one between two places
  that are one is that tick. A place may be a date or a name, where the scale is
- `origin` is a length or a share either way, `("50%", 40)`, the corner at the top left
  unless stated, and `unit` is 1 unless stated: `plot(dimension("40", (20, 9), (60, 9)),
  origin=(0, 0), position="absolute", inset=0)` marks a picture in units of the page
- A layer holds values. A length that changes is a layer made again, which the plot
  follows: `computed(lambda: dimension(wide(), (0, 0), (wide(), 0)))`. A signal or a function
  given to `dimension` or `label` itself is refused
- What none of these draws is a function of the graphics and the field, where
  `field.at(x, y)` is a place of the page. Such a function may draw otherwise each
  time, so a plot with one is painted in every frame, and a still sheet says as much as
  it can by the other layers. A plot of its own laid over a picture made
  of elements (`position="absolute", inset=0`) marks that one

Layers hold what they read and not the list they read it from, so a plot
made each frame from the same data equals the last and is painted from
its recording. Any function of a graphics and the field, which has `x`,
`y`, `left`, `top`, `right`, `bottom`, `color` and `at(x, y)`, is a layer
too, and is called at every paint. `field.paint(colour)` there is what a
variable comes to. A layer that is to be equal when it is made again, as those
here are, is a frozen dataclass on `Layer`, which says its values, its `paint`
and the `margins` it asks for outside the field. A line's
`place(field, x)` is where it stands at an x, and the angle it goes on at. The
layers, one or a list, and the scales may be signals, and the plot follows them.
`paint(graphics, *layers, within=)`,
from the same module, draws a plot on a graphics with no tree, in its
fill and its type.

## Worlds: `sigil.world`

A scene is values: a camera, lights and objects. That is of a sketch that is a
class; in one that is a function they are things that exist, which *A scene in a
sketch that is a function* tells of, with the same words. Units are the scene's
own, x right, y up, z toward the viewer; angles are radians. A
`sigil.world.World` is the maker that shows one: the sketch makes it in
`setup`, hands it a scene with `world.render(scene)` in `draw`, and shows
it like any other maker. It keeps its renderer and what it last
rasterised, so it is held, not made anew each frame.

```python
from sigil.world import World, directional_light, fit_camera, material, plane, scene, sphere

    def setup(self):
        self.page = Page(640, 360)
        self.world = World(640, 360)

    def draw(self):
        self.page.render(...)
        self.world.render(scene(
            plane(6.4, 3.6, rotation=(0, 0.4, 0), material=material(color_texture=self.page, roughness=0.6)),
            sphere(0.5, position=(2.2, -1.2, 1.0), material=material("#dd8844", metallic=0.9, roughness=0.2)),
            directional_light((-0.4, -0.6, -1.0), intensity=6000),
            fit_camera(4.4),
        ))
        return self.world
```

- shapes: `plane`, `cuboid`, `sphere`, `cylinder`, `torus`, `curved_plane` (a
  plane rolled about a vertical axis), `heightfield` (a plane pushed toward
  the viewer by a function), `lathe` (a profile turned about y,
  as `sigil.solids.lathe` turns it, which needs NumPy),
  `parametric` (a surface through a function of two parameters),
  `polyhedron`, `dodecahedron`, and `model` over any `sigil.world.Mesh`;
  a mesh of triangles keeps its points as it was given them and is read
  into the renderer once, so a large one made once and shown every frame
  costs nothing for its size
- rounded edges: `cuboid(1, 1, 1, radius=0.07)` turns its edges and corners over,
  which is what catches the light along them, and is as large as a sharp one. A
  radius is no more than half of the least side, however much is asked for. The
  mesh is made once, and again only where a size or the radius follows a signal
  that changes
- placement, on every shape: `position`, `rotation` (three turns about x,
  y, z or a quaternion from `sigil.world.quaternion`), `scale`, `key`, which is
  any value a dict can hold as a key;
  `replace` answers a copy of an object with any of the four stated anew;
  `sigil.world.group` moves several objects as one body
- its part in the shadows, on every shape, on a group and on `instances`:
  `cast_shadow=False` has it cast none and `receive_shadow=False` has none fall on it.
  What a group says is so for each in it that says nothing
- one body many times: `sigil.world.instances(body, position, rotation=,
  scale=, color=)`, where the arrays are a row a place, as
  `graphics.instances` takes them, `position` and `scale` with a z and
  `rotation` three turns or a quaternion. It is one object, moved whole by
  `replace` and `group`, and the renderer draws its bodies together. A
  `color` for each stands in place of the material's
- what it is made of, on every shape: `material=` takes a material and
  nothing else, and a shape given none is white, half rough and no metal.
  `sigil.world.material` makes one from a colour and whichever of these it
  is told by name: `color_texture`, `emissive`, `emissive_strength`,
  `emissive_texture`, `metallic`, `roughness`, `roughness_texture`, `metallic_texture`,
  `relief`, `relief_depth`, `relief_shoulder`, `normal_texture`, `unlit`,
  `double_sided`, `alpha_mode`, `alpha_cutoff`, and the layers below:
  `clearcoat`, `clearcoat_roughness`, `clearcoat_texture`,
  `clearcoat_roughness_texture`, `clearcoat_normal_texture`, `transmission`,
  `transmission_texture`, `diffuse_transmission`,
  `thickness`, `ior`, `attenuation_distance`, `attenuation_color`,
  `dispersion`, `anisotropy`, `anisotropy_rotation`, `anisotropy_texture`,
  `sheen_color`, `sheen_roughness`, `sheen_color_texture`, `iridescence`,
  `iridescence_ior`, `iridescence_thickness`, `iridescence_texture`,
  `iridescence_thickness_texture`, `specular`, `specular_color`
- lights: `directional_light`, whose `intensity` is in lux and of which a
  scene has ten at most, and `point_light`, `spot_light`,
  `rect_light` and `disk_light`, whose `intensity` is in lumens;
  `shadows=True` casts, as soft as the light is large. The light of a point, a
  spot, a rectangle or a disc falls off with the square of the distance
  and has no end, unless a `range=` brings it to nothing that far off;
  `range=math.inf` is no end too. `sigil.world.lumens(illuminance,
  distance)` is the intensity that delivers so many lux so far away, so
  `point_light((0, 3, 2), intensity=lumens(5000, 3.6))` lights what is there
  as a directional light of 5000 lux does. A spot's light is whole out to its
  `inner_cone_angle` and gone at its `outer_cone_angle`, half the width of
  each cone, in radians or as `"22deg"`: an inner one of 0 is soft from the
  middle on, one as wide as the outer a hard edge, and one not stated four
  fifths of the outer. An amount of light under 0 or that is no number, a
  place that is not three finite numbers and a colour that is none are refused
  where the light is made
- cameras: `camera(position, target, fov="40deg")`, or `orthographic=height`;
  `sigil.world.fit_camera(height)` stands where that many units fill the frame.
  What is nearer than `near` is not seen. With a perspective nothing past
  `far` is cut off, and lights and shadows reach as deep as the scene does; an
  orthographic camera shows nothing past `far`. A `near` and a `far` with no
  depth between them are refused, and so is a `fov` that is not more than 0
  and less than 180deg. It is the angle from the bottom of the frame to its top,
  in radians or as text, as each angle of a scene is: a light's, an
  `anisotropy_rotation`, the `rotation` of an environment, the angle of a
  `curved_plane` and the turns given to `quaternion`. Only the three turns of a
  body's `rotation` are numbers alone, and `rotation=quaternion("90deg", 0, 0)` says
  one in degrees
- the scene: `background` (a colour, the scene's `environment`, or none,
  which leaves the frame see-through for what a composition puts under it),
  `ambient_intensity`, `ambient_color`, `ambient_ground_color`,
  `environment`, `exposure`, `bloom`, `tonemap`, `samples`.
  `exposure` is how many times brighter the light in the scene is seen, 1
  unless said. It sets the unit lights are stated in: at 998 a light that
  delivers 1 shows a white matte surface facing it at 1 part in pi of
  white, so `directional_light(intensity=2)` lights a scene, and
  `ambient_intensity` and `emissive_strength` are stated as many times less. A `background` that
  is a colour and what is `unlit` keep their colours, but with a `bloom`, when
  the whole frame goes through the `tonemap`.
  `tonemap` is the curve that brings light brighter than white into range:
  `"tony"`, `"aces"`, `"agx"`, `"neutral"`, `"reinhard"`,
  `"reinhard-luminance"`, or `"none"`, which cuts it off.
  `samples` is in how many places each pixel is looked at, 1, 4 or 16, which is
  how smooth the edge of a body is. There is no need to say it: it is 16 where
  the scene is drawn at fewer than two pixels a unit and 4 on a denser display,
  and is settled anew in every frame, so a window taken to another display
  changes with it. At 16 each surface is lit four times a pixel, and the frame
  takes four times the graphics memory, so one of more than 4096 by 2048
  pixels, a poster, is drawn at 4 as well: `samples=16` has it smoother where
  there is the memory for it. A scene that is slow to draw takes `samples=4`, and one that is to show its pixels
  `samples=1`; in a component both may be assigned, `stage.samples = 4`, or
  follow a signal

**A material is a value.** Several shapes may be of one, and a variant of
it is made as one of any dataclass is, by `dataclasses.replace`:

```python
from dataclasses import replace

from sigil.world import World, cuboid, directional_light, fit_camera, material, scene, sphere

steel = material("#8d949c", metallic=1, roughness=0.35)
polished = replace(steel, roughness=0.08)

world = World(640, 360)
world.render(scene(
    cuboid(1.2, 1.2, 1.2, position=(-1, 0, 0), rotation=(0.3, 0.6, 0), material=steel),
    sphere(0.7, position=(1, 0, 0), material=polished),
    directional_light(), fit_camera(2.6),
))
```

What the variant is given is read and checked as `material()` does it, and
the rest stays as it was. The type of one is `sigil.world.Material`, for a
function of a sketch's own that answers a material.

**A texture is where the rest of a sketch comes in.** `color_texture=` takes
a maker (a graphics, a page, another world), painted at its own size
whenever the world is, an `Image`, or `sigil.world.texture(source,
density=...)`; a bare picture is `texture(picture, width, height)`.
`density` is pixels a unit on top of the frame's pixel ratio, for a surface
the camera comes close to. `World(width, height, scale=...)` renders at
`scale` pixels a unit on top of the pixel ratio of whatever shows it, for a
world shown as a small figure that should stay sharp.

**Alpha is read as `alpha_mode` says**, in glTF's words: `"opaque"`, which is
what a material is unless told, leaves it unread, `"blend"` shows what is
behind through it, mixed as a see-through mark on a page is, but with a
`bloom` as light, and `"mask"` cuts the surface away where it is less than
`alpha_cutoff`, 0.5 unless given.

**A material's maps are drawings too.** `roughness_texture` and
`metallic_texture` are drawings in which white is fully rough, or fully
metal. `relief` is a drawing of heights: white is raised `relief_depth`
units of the drawing above black, with sharp edges rounded over
`relief_shoulder`, and the surface is lit as raised. The `roughness` or
the `metallic` beside a drawing is what its white stands for. One that is
left out goes by the drawing: it is 1 where there is one, and what it is on
a plain surface where there is none. That holds of a variant,
`replace(made, metallic_texture=drawing)`, and of an assignment to a
material that is kept: `steel.metallic_texture = drawing` has it be metal
where the drawing is white in the next picture, `None` takes that away
again, and a signal of a drawing or `None` does both. A number that was
said stays what it was said to be. Painting one drawing
under several looks, once in its colours and once for each map, makes
lettering that is raised out of painted iron and worn to the metal
(`sketches/borges_well.py`).

**A surface can have layers past its colour, its roughness and its metal.**
They are glTF's material extensions under glTF's names, and each does
nothing until it is given. The amounts and the roughnesses run from 0 to 1,
and one that does not is refused, as the surface's own `roughness` and
`metallic` are.

```python
from math import radians

from sigil.world import World, fit_camera, lathe, lumens, material, plane, rect_light, scene, sphere

lacquer = material("#b0243a", roughness=0.7, clearcoat=1, clearcoat_roughness=0.03)
glass = material(roughness=0, transmission=1, thickness=0.4, ior=1.5,
                 attenuation_color="#7fd0c0", attenuation_distance=0.8)
paper = material("#e8dcc4", roughness=0.9, diffuse_transmission=0.8)
brushed = material("#c9ccd1", metallic=1, roughness=0.35, anisotropy=0.8, anisotropy_rotation="90deg")
velvet = material("#34122c", roughness=0.9, sheen_color="#f2a6d8", sheen_roughness=0.4)
glaze = material("#15171b", roughness=0.25, specular=0.8, specular_color="#ffcf8a", ior=1.9)

world = World(640, 160)
world.render(scene(
    sphere(0.4, position=(-2.5, 0, 0), material=lacquer),
    sphere(0.4, position=(-1.5, 0, 0), material=glass),
    plane(0.8, 0.8, position=(-0.5, 0, 0), material=paper),
    sphere(0.4, position=(0.5, 0, 0), material=brushed).replace(rotation=(radians(-90), 0, 0)),
    lathe([(0.1, -0.4), (0.4, -0.1), (0.25, 0.4)], position=(1.5, 0, 0), material=velvet),
    sphere(0.4, position=(2.5, 0, 0), material=glaze),
    plane(7, 2, position=(0, 0, -1), material=material("#335577", unlit=True)),
    rect_light((0, 2, 3), width=3, height=1, intensity=lumens(5000, 3.6, width=3, height=1)),
    fit_camera(1.6),
))
picture = world.image()
```

- `clearcoat` is how much there is of a clear layer over the surface, with a
  shine of its own as rough as `clearcoat_roughness`: lacquer, a glaze.
- `transmission` lets light through as glass does: what is behind is seen
  through the surface, blurred by its `roughness`. `thickness` is how much of
  the body the light goes through, in the units of the mesh, so it grows with
  the object's `scale`; it bends what is seen by the `ior`. White light has
  become `attenuation_color` after `attenuation_distance` of the body, in the
  scene's units, so a body with no `thickness` colours nothing but by its own
  `color`. Only what is in the frame is seen through glass, and of more than
  four bodies of glass some are not seen through each other. What stands
  before a body of glass is left out of it where the scene has a `background`
  that covers; before one that is see-through, or not given, it may show in
  glass that bends or blurs.
- `dispersion` has a body with a `thickness` bend blue further than red, so
  that an edge seen through it is fringed with colour, as in a prism. It is
  glTF's measure, 20 over the Abbe number of the glass: window glass is 0.3 and
  heavy flint 0.8, and a sketch that is to show it asks for several.
- `diffuse_transmission` lets the light on the back of a surface out at its
  front in the surface's own colour, with nothing seen through it: paper, a
  leaf.
- `anisotropy` draws the shine out along one direction, as brushing does: the
  way the texture runs across the surface, turned anticlockwise by
  `anisotropy_rotation`, in radians or as `"45deg"`. The texture of a
  `sphere` runs round the point that faces the viewer, since its poles lie
  along z, so from the front its shine stays round. Turn the ball until its
  poles stand up, as above, or make it with `lathe`, whose texture runs round
  y.
- `sheen_color` is the soft shine of fibres seen along the surface, as on
  velvet, black being none, and `sheen_roughness` how widely it spreads from
  the edge, 1 unless given, where glTF has 0.
- `iridescence` is how much there is of a film over the surface about as thick
  as a wave of light is long: soap, oil on water, heated steel, a beetle's
  wing. What it mirrors has a colour that turns with how thick it is,
  `iridescence_thickness` in nanometres, 400 unless given, and with the angle
  it is seen at. `iridescence_ior` is the film's own index of refraction, 1.3
  unless given. It shows in what a surface mirrors, so over a dark or a metal
  one with something bright around it.
- `specular`, `specular_color` and `ior` are how strongly and in what colour
  a surface that is not metal mirrors what it faces head on: 1, white and 1.5
  unless given, 1.5 being glass and most plastics and 1.33 water.

`sketches/surface_layers.py` shows each on a thing, beside the same thing without it.

**A layer takes a drawing as a colour or a roughness does.** The words are
glTF's, each beside the number or the colour it goes with, and a drawing is
whatever another map is: a graphics, a page, an image, a composition. White
is the whole of the number beside it, which is 1, or white, where it is left
out, as beside a `metallic_texture`:

- `clearcoat_texture` is where the coat is, and `clearcoat_roughness_texture`
  how rough it is
- `clearcoat_normal_texture` is a normal map of the coat alone: the cracks of
  a glaze over a body that is smooth. Without one a coat lies smooth over a
  surface with a `relief`
- `transmission_texture` is where a surface is seen through
- `anisotropy_texture` says at every point which way the shine is drawn out,
  in red and green, and how far, in blue. `sigil.surface.brushed` makes one
  that follows what is drawn
- `sheen_color_texture` is the sheen's colour, black where there is none
- `iridescence_texture` is where a film is, and
  `iridescence_thickness_texture` how thick it is: a drawing made with
  `sigil.surface.amount(drawing, outside=0.3)` runs from three tenths of
  `iridescence_thickness` to the whole of it. Where it is black, and with an
  `iridescence_thickness` of 0, there is no film

A layer is there once its amount is given, or any one of its drawings:
`material(clearcoat_normal_texture=ripples)` is coated all over, as
`material(iridescence_thickness_texture=film)` has a film all over. An amount
that was given stands, so `clearcoat=0` beside a drawing is no coat. A number
that says how a layer is brings none by itself: `clearcoat_roughness` waits for
a coat, `iridescence_ior` and `iridescence_thickness` for a film,
`sheen_roughness` for a sheen, `anisotropy_rotation` for an `anisotropy`,
`thickness` for a `transmission`, and `dispersion` for both of those last two.

```python
from sigil import Graphics
from sigil.surface import amount, brushed, height, normal
from sigil.world import material

mark = Graphics(320, 320)
mark.no_fill()
mark.stroke("white")
mark.stroke_width(48)
mark.circle(160, 160, 100)

# Lacquer in a ring, its coat rippled, on a board that has none.
varnished = material("#8c1d2f", roughness=0.8, clearcoat_texture=amount(mark), clearcoat_roughness=0.05,
                     clearcoat_normal_texture=normal(height(mark, shoulder=12), depth=3))
# A ring brushed round itself, on metal that is not brushed.
turned = material("#c9ccd1", metallic=1, roughness=0.35, anisotropy=0.9, anisotropy_texture=brushed(mark, shoulder=24))
```

Several finishes over one page are one material: the page painted once in
its colours, and once for each thing that differs from finish to finish. A
drawing covers the whole surface at whatever size it was drawn. In a function
sketch any of them may be a signal or a `computed` of a drawing, and takes
hold in the next picture, as does what is painted anew into one a surface
wears. `sketches/surface_lobes.py` puts a record together a drawing at a time, and
brushes a house number along its own outline.

**A light can have a size, and its shadows are then soft.** `radius=` on a
`point_light` or a `spot_light` is the ball its light comes from: a smooth
surface mirrors it that large, though dimmer than a ball that sends out so much
light is, and a matte one is lit as it would be without. `angular_size=` on a
`directional_light` is how wide what gives it is, seen from the scene, in
radians or as `"0.5deg"`, which is the sun's. `rect_light(position, target, width=, height=)` is a
rectangle that lights from one face, a window or a soft box. Its width lies
level unless it faces straight up or down, and its `range` is counted from its
middle. It wraps round what it lights and is mirrored as a rectangle. It
lights nothing behind it. All of its lumens leave by that
face, so `lumens` is given its size as well, and answers the intensity that
delivers so many lux before its middle:

```python
from sigil.world import World, camera, cuboid, lumens, material, point_light, rect_light, scene, sphere, spot_light

world = World(320, 180)
world.render(scene(
    cuboid(7, 0.1, 7, position=(0, -0.85, 0), material=material("#101216", roughness=0.12)),
    sphere(0.75, material=material("#e9e6df", roughness=0.85)),
    rect_light((0, 1.6, -1.8), width=2.4, height=0.5, intensity=lumens(9000, 2.4, width=2.4, height=0.5)),
    point_light((-1.5, 1.3, 2.2), intensity=lumens(3000, 3), radius=0.3),
    spot_light((2, 3, 2), intensity=lumens(3000, 4), radius=0.2, shadows=True),
    camera((0, 1.2, 4.5)),
))
picture = world.image()
```

With `shadows=True` such a light casts a shadow that is sharp where a body
stands on what it shades and wider the further it falls, as one from a window
is; a light with no size casts one that is sharp all along. There is nothing to
set for a good one. For the rare scene that needs it, `shadow_samples=` is how
many places of the light are asked whether a point sees them, 128 unless it says
otherwise and at most 256; for a lamp, a spot and a sun it is rounded up to a
multiple of eight. More take the grain out of a very wide shadow and cost more.
`shadow_normal_bias=` is how many texels of the shadow map a surface is lifted
off itself, a half unless it says otherwise and 1.8 for a light with no size:
fewer let a shadow begin nearer to its caster, too few have surfaces shade
themselves. A bulb modelled inside a light's own `radius` does not stand in its way, and a shade
round it keeps the light in however close it comes, so long as it stands
outside that `radius`.

What stands in the way is found from what the middle of the light sees, and
what is hidden from there by something else is not known. So where one body
shades what another shades too, a little light comes through that should not: a
body standing in another's shadow loses some of its own, and the ground between
the two, or under a crowd of small ones, is grey with a fine pattern in it where
it should be dark. A smaller `radius=` or a smaller rectangle makes it less, and
`shadow_samples=` does not. Some light from all round, an `ambient_intensity` or
an `environment`, makes it hard to see.

```python
from math import radians

from sigil.world import World, camera, cuboid, lumens, material, plane, rect_light, scene

window = rect_light((-2, 4, 1.5), width=1.5, height=1.5, intensity=lumens(4000, 4.7, width=1.5, height=1.5), shadows=True)
world = World(320, 180)
world.render(scene(
    window,
    cuboid(0.3, 1.8, 0.3, position=(0, 0.9, 0), material=material("#b0303a")),
    plane(9, 9, rotation=(radians(-90), 0, 0), material=material("#e9e6df", roughness=1)),
    camera((0, 2.4, 4.4), (0, 0.6, 0)),
))
picture = world.image()
```

The shadow is found in every frame by the renderer, for each point the light
falls on, from where the bodies are in that frame. Nothing of it is Python: a
component that made a light has run once, and assigning `window.width = 3` in a
frame, or giving it a signal, is all that a softer shadow takes. A scene may
have as many lights that cast shadows as the graphics device has shadow maps
for, hundreds on most, and one with more is refused by that number. A light that
is hidden takes none and is not counted.

That many are for lights with no size. A soft shadow is worked out for every
point its light falls on, from dozens of places of the light, so each such
light costs a good part of a frame, more in a scene that fills the window and on
a denser display. A page that is to keep its pace has one or a few of them, as a
studio has one key light, and gives the others no size or no shadows. Where it is
still slow, `samples=4` on the scene is the first thing to try, for each pixel is
then lit once and not four times, and fewer `shadow_samples=` on the light the
second.

A scene has at most ten directional lights, with shadows or without, for each
of them reaches everything there is and the renderer works through a list of
that length for every point it lights. One with more is refused in the picture
that would show them; hidden ones are not counted, so a scene may hold twenty and
show a few by turns. No soft shadow needs several: `angular_size=` on one gives
it, and light from all round is an `environment`. The other lights reach as far
as their `range`, and there may be any number of them.

**What surrounds a scene lights it too.** `ambient_intensity` is light from
every side, in candela per square metre: 80 of white unless given. With an
`ambient_ground_color` it is of two colours, `ambient_color` from straight
above and the ground's from straight below, and a surface is lit by each as far as it
faces it:

```python
from sigil.world import World, fit_camera, material, scene, sphere

world = World(180, 180)
world.render(scene(sphere(0.8, material=material(roughness=0.9)), fit_camera(2.0),
                   ambient_intensity=900, ambient_color="#88b4ff", ambient_ground_color="#7a4a2a"))
picture = world.image()
```

`environment=` is the surroundings as a drawing: a panorama that lights every
surface and is what a smooth one mirrors. It takes whatever `color_texture=`
does, or `sigil.world.environment(drawing, intensity=, rotation=, diffuse=, specular=)`:

```python
from sigil import Gradient, Graphics
from sigil.world import World, environment, fit_camera, material, scene, sphere

room = Graphics(1024, 512)
room.no_stroke()
room.fill(Gradient.linear(0, 0, 0, 512, [("#1f4f8f", 0), ("#f1d9b0", 0.49), ("#6b4a33", 0.51), ("#3a2a20", 1)]))
room.rect(0, 0, 1024, 512)
room.fill("white")
room.rect(620, 60, 160, 110)

around = environment(room, intensity=1200, rotation="30deg")
world = World(320, 180)
world.render(scene(
    sphere(0.6, position=(-0.8, 0, 0), material=material(metallic=1, roughness=0.05)),
    sphere(0.6, position=(0.8, 0, 0), material=material(roughness=0.9)),
    fit_camera(2.0),
    environment=around, background=around,
))
picture = world.image()
```

The panorama is everything round a point on one sheet twice as wide as it is
high, and any other shape is refused with the size to draw. Its middle is what
is seen looking along -z, as `fit_camera` does, and its top is straight above;
`rotation` turns it about y, anticlockwise seen from above. `intensity` is
what its white stands for, in candela per square metre, 1000 unless given,
which at an `exposure` of 1 is about where a white matte surface under a
white panorama shows as white. Nothing in it is brighter than white: a sun
painted in it lights no more than a white wall and casts no shadows, so give
the scene a light as well.

`diffuse` and `specular` turn what a surface scatters of the panorama and what
it mirrors apart, each as many times what it would be, so 1 unless given:
`environment(room, diffuse=0.15, specular=2)` leaves matte bodies to the scene's
lamps and has metal shine with the room. `intensity` is of both, and a clear
coat and a sheen go by `specular`. A plain white surface mirrors a little of
what is round it too, so it is wholly black with `diffuse=0` only where its
`material` has `specular=0`. Rough metal is the other way round. The light
that goes from one ridge of it to the next before it leaves comes from all
round, and goes by `diffuse`: with `specular=0` a smooth metal is black and a
rough one is not, and a `diffuse` over 1 brightens a rough one. A metal of any
roughness is black with both at 0. The panorama seen as the `background` is as bright
whatever the two are. In a function sketch each of the four numbers may be a
signal or a computed: `environment(room, specular=shine)` takes hold in the
next picture, runs no function again and filters nothing anew, except that
another drawing is another panorama.

An environment takes the place of the ambient light, so one given beside
`ambient_intensity`, `ambient_color` or `ambient_ground_color` is refused.
Given as the `background` too, the same panorama is seen where no object is, through the
`exposure` and the `tonemap` as its reflections are. A panorama given as the
`background` alone is refused, and so is one that is not the scene's
`environment`: two compositions that look alike are two panoramas, so make
one and hand it to both. A camera with no perspective looks one way everywhere, and
sees a panorama as one flat colour.

`disk_light(position, target, radius=)` is the same light from one face of a
disc: a surface mirrors it round, and `lumens(5000, 4, radius=1)` is its
intensity.

`sketches/soft_boxes.py` shows each kind of light over the same things, and
`sketches/environment_maps.py` whole places put round a set.

An object keeps its identity from frame to frame by `key`, or by its
place among the objects.

**A world is drawn on the frame's device, and so is what it wears.** A
drawing a world wears is rasterised there and read by the world as a
texture, so it may show whatever a drawing may: a composition, a shader,
another world. A drawing that is the same as the frame before is not
rasterised again, and the world keeps the texture it has; a world with
the same scene, wearing what has not changed, is not rendered again. The
maps of
relief and of roughness and metal are compositions over the drawings
they are made from, made on the device with the rest. `world.image()` is
the world on its own, read back as an image.

A world needs a graphics device.

### A scene in a sketch that is a function

There a scene is an element of the page, and there is no `World` to make or to
hand it to. What `cuboid(...)`, `group(...)`, `directional_light(...)`,
`camera(...)` and `material(...)` answer is a thing, as what `box(...)` answers
is: it exists from then on, and what is assigned to it is what it shows. The
words are those above.

```python
from math import cos

from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box, row, text
from sigil.signals import Readable, computed
from sigil.world import camera, cuboid, directional_light, material, scene

INK, RED, GROUND = "#111111", "#e4002b", "#f5f5f2"


def cube(x: float, speed: float, color: str, scale: float | Readable[float] = 1.0):
    body = cuboid(1, 1, 1, position=(x, 0, 0), scale=scale, material=material(color, roughness=0.6))

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += 0.5 * speed * frame.delta
        body.rotation.y += speed * frame.delta

    return body


@sketch(size=(960, 540), capture_at=1.0)
def turning():
    time = use_time()
    size = computed(lambda: 1.25 - 0.35 * cos(1.2 * time()))

    return box(
        scene(
            cube(-1.3, 0.9, INK), cube(1.3, 0.6, RED, scale=size),
            directional_light((-1, -1.6, -1.2), intensity=9000),
            camera((0, 0, 7), fov=0.6),
            ambient_intensity=500, tonemap="neutral",
        ),
        row(
            text("Turning", font_weight=700),
            text("by 0.9 a second"),
            text(computed(lambda: f"by 0.6 a second, {size():.2f} across"), color=RED),
            justify_content="space-between", padding=(14, 32), border_top=(1, "solid", INK),
        ),
        background=GROUND, color=INK, font_family="Helvetica Neue", font_size=13,
    )
```

- **What is assigned**: `body.position`, `body.rotation`, `body.scale`,
  `body.quaternion`, `body.material` and `body.mesh`; every field of a light and
  of a camera, `lamp.intensity`, `seen.fov`; every field of a material,
  `body.material.color`; and of the scene all it states, `stage.exposure`,
  `stage.camera`, with every declaration of an element. A name one does not
  take and a value it cannot be are refused at the line that wrote them. What only
  the renderer finds wrong, such as a `quaternion` of four zeros, is refused by
  the name of the thing as the next picture is made: that thing alone stays as it was, and
  everything else assigned in the frame is shown from then on.
- **A place, a rotation and a scale are a `sigil.world.Vector3`**, whose `x`,
  `y` and `z` are read and assigned by themselves: `body.rotation.y += 0.1`. So
  are a light's `position` and what aims it, the `direction` of a directional light
  and the `target` of a spot light and of a rectangle, and a camera's `position`,
  `target` and `up`. The three turns of a `rotation` are in radians, about x, then
  y, then z as those stand in what holds the body: the turn about z is the last,
  and carries round what the two before it came to.
  `x, y, z = body.position` takes one apart, `body.scale = 1.5` is all three,
  `body.position += (1, 0, 0)` and `body.scale *= 1.1` change all three from what
  they are, and `body.quaternion` is the rotation as four numbers, read and assigned.
- **A signal or a computed goes wherever a value does**, `sphere(size)`,
  `lamp.intensity = computed(...)`, and for one part of a place:
  `body.rotation.y = angle` leaves x and z as they are written, and each of them is
  still assigned. The four of `body.quaternion = (0, 0, turned, 1)` are one turn,
  followed together. A plain value assigned over what is followed ends that, with
  one warning. A shape made from what changes is made anew each time that does; to
  make one larger, its `scale` is the cheaper word.
- **A material given to several bodies is shared**, so one assignment is on all of
  them. One read of a body that was given none is that body's own, and so is one
  that was made at the top of the file, which stays a value there.
- **Many of one body** are a body: `many = instances(sphere(0.1), places)` is
  assigned to, `many.scale = 2`, and takes a computed for the places. The body it was
  given is seen nowhere itself, so an assignment to that is refused, but for its
  material, which is theirs: `dot.material.color` and `many.material.color` are one.
- **What comes and goes** is what `each` and `when` answer, in the scene or in a
  group: `scene(each(names, ball), when(lit, lamp))`. A body stands in one place at
  a time, and one a component made ends with that component. One made in the body that
  has left may come back, as `computed(lambda: held if shown() else None)` has a
  group do with all that is in it, and may be held by a new group each time,
  `when(is_open, lambda: group(*bodies))`; while it is gone, nothing it follows is worked
  out. One that a signal takes from one group or scene and gives to another goes in
  one frame, in whatever order they were written. A scene holds its things
  whether or not it is seen itself. A light and a camera may stand in a group too, and are carried by it.
- **What is only not to be seen** is hidden: `visible=False` with the call of a
  body, a group or a light, `lamp.visible = False` later, or a signal, or a computed,
  of whose value the truth is asked. It draws nothing, casts no shadow, lights nothing,
  and the pointer and a ray go on to what is behind it, as if it were not there. A
  hidden group hides all that is in it, whatever that says of itself, but a camera,
  which sees from there all the same. *A lamp that is hidden and one that is not
  there*, below, tells it from what a condition leaves out.
- **The shadows a body has a part in** are said of the body: `cast_shadow=False` has it
  seen and cast none, whatever light has `shadows=True`, and `receive_shadow=False` has
  none fall on it, its own neither. A group says either for all that is in it, however
  deep, and what is in it may say otherwise for itself: the nearest that says `True` or
  `False` has it, and `None`, which is what each says until it is told, leaves it to the
  one around. Of many bodies it is said together, `instances(..., cast_shadow=False)`.
- **The camera** is the only one in the scene, or the one `camera=` names, which
  may stand in it, in another scene or in none: to look through one is not to
  hold it. With several and none named the scene is refused, and
  with none it is seen from `(0, 0, 5)`.
- **It fills what holds it**, as `width="100%"` and `height="100%"` say, and gives
  way beside others as any element does. Between a `left` and a `right` it is given
  `width="auto"`. Its `background` is an element's, a gradient among them, and
  lies behind the scene; `background=` the scene's own `environment` shows that. A
  border, a radius, `opacity`, `filter`, `classes` and a stylesheet are its as
  they are of a box. It has no children of the page: a text goes beside it.

| In a scene | When |
| --- | --- |
| a call of a shape, a light, a camera or a material | once, as the component it is in runs |
| an assignment | noted at once, and drawn with every other in the next picture; one in a function under `@use_frame` is in that very picture |
| the function of a computed that a thing follows | before a picture, if something it read has changed |
| `visible`, assigned or followed | like any other word: the next picture has the thing or has it no more, and `raycast` finds it or passes over it from the line after the assignment on |
| `cast_shadow` and `receive_shadow`, assigned or followed, of a body or of a group it is in | in the next picture, for which nothing is made anew |
| what a condition or a list let go | is out of the scene, and its component ended, in the frame it is gone from, whether or not the scene is seen |
| the picture | where something that was assigned or followed is another, or a material wears a drawing that goes on by itself |

So a scene that stands still is drawn once and kept, and in one of a thousand
bodies where one moves, one place is written. All that was assigned in a frame
reaches the renderer together, and two assignments to one body are one write of
where it is. Bodies of equal shapes share one mesh, and those of nothing stated
one material, so many of a kind cost what they are and not what each was called
with.

**A lamp that is hidden and one that is not there** look the same. What a condition
leaves out has ended: the component it came of is over, its functions of a frame and
its handlers with it, and when the condition holds again the component runs anew, with
new bodies, signals that start where they start, and its shapes and shadows made again
in that frame. What is hidden stands where it stood: its functions of a
frame go on running, what it follows is still followed, a drawing it wears is still
painted, `to_global`, `to_local` and `bounds` answer, `bounds` of the group it is in
goes round it too, and nothing is made when it is shown again. So `visible` is for what
blinks, comes and goes often, or is to be there without a wait; `when` is for what is
over, and for what would cost much while nobody sees it.

```python
from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box
from sigil.signals import computed
from sigil.world import cuboid, group, point_light, scene, sphere

@sketch(size=(640, 360), capture_at=1.2)
def beacon():
    time = use_time()
    lamp = group(sphere(0.12), point_light((0, 0, 0.6), intensity=120_000, shadows=True),
                 position=(0, 1, 0.6), visible=computed(lambda: time() % 1 < 0.5))
    blocks = [cuboid(0.7, 0.7, 0.7, position=(x, 0, 0)) for x in (-1.2, 0, 1.2)]

    @use_frame
    def turn(frame: Frame):
        for block in blocks:
            block.rotation.y += frame.delta

    return box(scene(lamp, *blocks, ambient_intensity=250), background="#101418")
```

A component that runs once is Solid's. That a scene is an element which fills its
parent, that a body is changed by hand in the function of a frame, and the words
`position`, `rotation` and `scale` with their parts are React Three Fiber's and
three.js's; CSS has no word for any of it. What is written there comes to something
else here in these:

- Two or three turns of a `rotation` together. three.js turns about x, y and z in
  the order `"XYZ"`, each about the axes that the ones before it have carried round:
  about axes that stand still that is z, then y, then x. The order here is the one it
  calls `"ZYX"`. One turn alone is the same in both, and so is a `quaternion`.
- A number given for a camera's `fov`, which is radians, as of every angle, and degrees there: write `"40deg"`.
- A light. A directional light is aimed by the `direction` its light goes, where
  there it shines from a `position` toward a `target`, and lights are stated in lux
  and lumens. There is no element for the light from all round, which is the
  scene's `ambient_intensity`.
- `visible` of a body or a group. A ray still meets there what it hides, and here it does
  not.
- `cast_shadow` and `receive_shadow`. Here a body does both until it is told not to, and a
  group says them for what it holds. There a body does neither until it is told to, and
  what a group says of them is of nothing.
- `body.mesh`, which is the shape alone, there the `geometry`. A mesh there is the
  shape with its material and its place, which here is the body.
- A plain value assigned over a signal, which ends the following, where a binding
  there would write over the value at its next change.

### Where the things of a scene are

A body in a group in a group stands where all of them take it. That is asked of the
body when it is needed, in a function under `@use_frame`:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.signals import computed, signal
from sigil.world import cuboid, directional_light, group, scene, sphere

@sketch(size=(640, 360), capture_at=1.0)
def reaching():
    ball = sphere(0.3, position=(1.4, 0, 0))
    arm = group(cuboid(1.4, 0.1, 0.1, position=(0.7, 0, 0)), ball)
    found = signal((0.0, 0.0, 0.0))

    @use_frame
    def turn(frame: Frame):
        arm.rotation.z += frame.delta
        found.set(ball.to_global())

    return box(scene(arm, directional_light((-1, -1, -2), intensity=9000)),
               text(computed(lambda: "{:.2f}, {:.2f}, {:.2f}".format(*found())), position="absolute", left=24, top=20),
               background="#f5f5f2")
```

- **`thing.to_global(point)`** is where a point of the thing's own space is in the
  scene, and with no point given where the thing itself is. A body and a group
  answer it. Of many of one body it is by the space all their places are in.
- **`thing.to_local(point)`** is the way back: a point of the scene as the thing has
  it. So what is to come to a point in a turned group is put at
  `holder.to_local(point)`.
- **`thing.bounds`** is the upright box in the scene round all of it, a `Box3`: `min`
  and `max`, its least corner and its greatest, `center` and `size`. That of a group
  goes round every body in it, however deep, and that of many of one body round all of
  them. A light and a camera take up no room, and a group in which nothing does is a
  point, where it stands. So a ground is laid at `figure.bounds.min[1]`, and
  `figure.bounds.center` is what a camera is turned to. One that is not `visible` is
  where it is all the same and is counted in, where an element with `display="none"` takes up
  nothing. `use_bounds` is of the things of the page and refuses these: a signal hands the
  answer on.

The scene itself is asked where on the page a point of it is seen, so that a label,
a line or a dial of the page sits on what stands in it:

```python
from math import cos, sin

from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.world import cuboid, directional_light, scene, sphere

@sketch(size=(640, 360), capture_at=1.0)
def labelled():
    moon = sphere(0.25)
    space = scene(cuboid(1, 1, 1), moon, directional_light((-1, -1, -2), intensity=9000))
    label = text("Moon", position="absolute", left=0, top=0, font_size=13)

    @use_frame
    def turn(frame: Frame):
        angle = 0.8 * frame.time
        moon.position = (6 * sin(angle), 0.3, -6 * cos(angle))
        x, y, in_front = space.project(moon.to_global())
        label.translate_x, label.translate_y = x + 24, y - 8
        label.opacity = 1 if in_front else 0

    return box(space, label, background="#f5f5f2")
```

The moon goes round behind the camera, which stands five units off, and its label
hides for as long as it is there.

- **`scene.project(point)`** is the point of the page where a point of the scene is
  seen: `x` and `y`, through the camera and then through the place and every transform
  of the scene's element, and `in_front`, whether it is before the camera and no
  nearer than its `near`. Of a point that is not `in_front`, `x` and `y` say nothing.
  One that is seen beside the element has its numbers all the same, and so has one
  that a body stands before.
- **`scene.ray(x, y)`** is the way back, and a point of the page is all that lies
  behind it: an `origin`, where the camera is, and a `direction` one unit long. With a
  camera that has no perspective it starts on the plane the camera is on, or on that
  of its `near` where that is under 0 and so behind it.

What is there, on that ray or on any other, is the third question:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.signals import signal
from sigil.world import cuboid, directional_light, scene, sphere, torus

@sketch(size=(640, 360))
def pointed():
    bodies = [sphere(0.6, position=(-1.6, 0, 0), key="ball"), cuboid(1, 1, 1, key="block"),
              torus(0.5, 0.2, position=(1.6, 0, 0), rotation=(1.2, 0, 0), key="ring")]
    space = scene(*bodies, directional_light((-1, -1, -2), intensity=9000))
    over = signal("Nothing")

    @use_frame
    def point(frame: Frame):
        met = space.raycast(frame.pointer.x, frame.pointer.y) if frame.pointer.inside else []
        for body in bodies:
            body.material.color = "#e4002b" if met and met[0].body is body else "#c9c5ba"
        over.set(f"{met[0].body.key}, {met[0].distance:.2f} off" if met else "Nothing")

    return box(space, text(over, position="absolute", left=24, top=20), background="#f5f5f2")
```

- **`scene.raycast(x, y)`** is the bodies at a point of the page, those behind others
  among them, the nearest first. **`scene.raycast(origin, direction)`** is those that a
  ray from a point of the scene meets, which need not be a ray that is seen: what a
  body is about to run into, or what it stands on. `scene.raycast(*scene.ray(x, y))` is
  the first said as the second. Either is another list each time, as what `text_rects`
  answers is, so a signal that hands it on is made by `signal([], equals=eq)`.
- Each is an `Intersection`: `body`, `point`, where in the scene it is met, `distance`,
  how far along the ray that is in units of the scene, `normal`, which way the side
  that is met faces there, and `instance`, which of its places it is met at where it is
  many of one body, counted from 0, and `None` otherwise. The surface at `point` lies
  square to `normal`, so a ring turned that way lies on it.
- **A body is met where it would be seen** from where the ray starts: on the triangles
  that are drawn of it, on its front, and on its back where its material is
  `double_sided`. It is met once, where it is met first, and many of one body once for
  each of their places. What a material leaves out of the picture by its `alpha_mode`
  or its alpha is met all the same.
- **What is not shown is not met:** a body that is not `visible`, or is in a group that is
  not, one that a condition leaves out, or that a scale
  of 0 leaves no more than a line or a point of, and at a point of the page what is
  nearer than the camera's `near`. A body that a scale of 0 flattens one way, as
  `card.scale = (3, 2, 0)` does, is still drawn, and is met as any other. A
  scene that is not on the page, not displayed or flattened there answers an empty
  list, and so does a point that is beside the scene, off the page, or where a rounded
  corner of the scene or the `overflow` of a box round it cuts it off. An `opacity` of 0
  or a mask hides a scene and is not asked. Nor is what of the page lies over it:
  `page.elements_from_point(x, y)` says whether the scene is in front there.

They answer in units of the page, as `frame.pointer` does and as `left` and `top` of
what the outermost box holds do. In a box that stands elsewhere or is turned,
`holder.to_local(x, y)` has them as that counts.

A light and a camera have no space of their own. Their points are in that of what
holds them, so where a lamp in an arm is comes of `arm.to_global(lamp.position)`.

**An answer is true of what was written before that line,** by assignment or to a
signal, in the same function too, and no picture is waited for or made. That is so of
the camera and of the room the page gives the scene as well: asking after a write that
the layout reads has the page laid out. The
functions of a frame run in the order they were given, so what one asks holds what
those before it moved. The rows of an `each` or a `when` alone come and go when
those of the page do: after all these functions where one of them wrote the signal,
and before the first where a handler did. In a frame in which nothing is asked nothing is
worked out. The renderer counts in numbers of about seven digits, and so do the
answers: `0.1` comes back as `0.10000000149`. Asked in a computed or a drawing, any of
them is warned of with its line, since that is not run again as the thing moves.

What was written may be what cannot be, as where a computed that a `position` follows
raises. A question that depends on it is refused then, in the words the picture would
be, and any other is answered. Nothing stays noted of it: once it is put right, in the
same function or a later one, the next question is answered and the picture has nothing
wrong. Where it is not, the picture says so once and shows the thing as it was before,
and that is where it is from then on until it is written again.

**A thing that stands in no scene refuses,** and says where to ask: every one in the
body, since the scene holds it once that has returned, one that a condition leaves
out, and one whose component has ended. So does the body that was given to
`instances()`, for which what that answered is asked. A scene need not be seen for
its things to answer. One that a scale of 0 flattens is somewhere, but refuses
`to_local`, since no one point of it is there. `project` and `ray` are refused of a
scene that is not on the page, that has no room there, or that has several cameras and
is told of none, and `ray` of one that is flattened on the page. `raycast` is refused in
the body as they are, and in a frame finds nothing at a point of the page where the
scene is not. Along a ray it is refused of a scene whose component has ended.

CSS has no word for any of this. `bounds` is three.js's `Box3`, as
`new Box3().setFromObject(object)` makes one, and `to_global` and `to_local` are what the page's things
have for the same, where the scene is the page: three.js's `localToWorld` and
`worldToLocal`, and `getWorldPosition` where no point is given. `project` is its
`vector.project(camera)` and `ray` its `raycaster.setFromCamera(point, camera)`, which
React Three Fiber's sketches use, but in the page's own units, where there a frame
goes from -1 to 1 with y up. `raycast` is `raycaster.intersectObjects(scene.children)`
and its answer the `intersection` of three.js, with its `distance`, `point` and
`normal`, but that what is `object` there is `body` here, and `instanceId` is
`instance`. three.js answers a body seen from both sides once for each side it is met
on, and here it comes once.

## Solids: `sigil.solids`

A mesh made from a path or from numbers, or read from a file. Each function answers a
`sigil.world.Mesh`, which `sigil.world.model` places in a scene:

```python
from sigil import shapes, solids
from sigil.world import World, directional_light, fit_camera, material, model, scene

star = model(solids.extrude(shapes.star(), 0.4, bevel_size=0.05), rotation=(0.2, 0.5, 0), material=material("gold"))
vase = model(solids.lathe(shapes.curve([(0.4, 0.9), (0.7, 0.2), (0.2, -0.6), (0.4, -0.9)])),
             position=(2, 0, 0))

world = World(640, 360)
world.render(scene(star, vase, directional_light(), fit_camera(3)))
```

- `sigil.solids.extrude(path, depth)` pushes what a path encloses into a
  solid, half of it before z = 0 and half behind. What is inside is what
  the pen fills: letters whose strokes overlap are whole, and an outline
  inside another is a hole where it runs the other way round, as
  `path.reversed()` does, or whichever way it runs with
  `fill_rule="evenodd"`. `bevel_size` turns the edges of
  both faces inside the outline and the depth, taking `bevel_thickness`
  of the depth, round in `bevel_segments` steps or with one a chamfer.
  One too wide for the narrowest part of the outline is made as large as
  fits there, the same all over, so a letter with hairlines has a thin
  bevel, and one long hair of an outline holds the bevel of all of it to
  its own width. Two parts that only touch, as the petals of a rose do in
  the middle, or that are joined by a neck too narrow and too short to
  see, each keep their own
- `sigil.solids.lathe(profile)` turns a path drawn to the right of the
  axis, or pairs of a radius and a height, round y; `start=` and `end=`
  turn it part of the way, and a few `segments` give it flat sides.
  `sigil.world.lathe(profile)` is that mesh as an object already
- `sigil.solids.superellipsoid(radii, exponent)` is a solid between a ball
  and a box, reaching `radii` from its middle along x, y and z: 2 is an
  ellipsoid, a higher exponent a box with its edges rounded over, and 1 has
  eight flat faces. `width_segments` round it and `height_segments` from top
  to bottom are how finely it is drawn
- `sigil.solids.read(file)` reads every mesh of a glTF (`.glb`,
  `.gltf`), `.obj`, `.stl` or `.ply` as one, a glTF's where its scene
  places them, and none of their materials or movement. `size=3` centres
  it and makes it three units long. Compressed and sparse data are
  refused by name. The path starts from the sketch's own file, and the file
  is read once for all that ask for it alike, as a picture's is; a `.gltf`,
  which may name others, is read at every call

A path's y runs down and a scene's up, so a solid stands the way its path
looks, about the same origin: draw it round (0, 0) and it turns about its
middle. Letters are a path too:
`solids.extrude(layout.outline(), 12, bevel_size=0.5)`,
scaled by the object that wears it.

Walls that turn by no more than `crease_angle`, `"30deg"` until said, are
lit as one curve, and past it there is an edge. A mesh that would hold
nothing, or a point at no number, is refused. A texture
covers each face edge to edge and wraps the sides once round. `parts=`
leaves some of an extrusion out, so its front wears one material and the
rest another:

```python
page_side = model(solids.extrude(path, 0.3, parts="front"), material=material(color_texture=self.page))
stone_side = model(solids.extrude(path, 0.3, parts=("sides", "back")), material=material("#d9d0b8"))
```

The same path and settings answer the same mesh, so either call may stand
in `draw`. So may `read`, since a file is read once until it changes on disk, but
not of a `.gltf`, which is read at every call: read that in `setup`. This module
needs NumPy (`sketches/mesh_generators.py`, `sketches/mesh_codecs.py`).

## Curves in space: `sigil.curves`

`sigil.curves.curve(points)` is the smooth curve through points in space,
with the `tension` and `closed` that `sigil.shapes.curve` has in the
plane. Things are set along it, a body is swept along it, and it is drawn
in the picture a camera takes of it:

```python
from sigil import Graphics, curves
from sigil.world import World, cuboid, directional_light, fit_camera, material, model, scene

wire = curves.curve([(-2, 0, 0), (-0.5, 1, 1), (1, -0.6, 0), (2, 0.5, -1)])
eye = fit_camera(4)

world = World(640, 360)
world.render(scene(
    model(curves.tube(wire, 0.05), material=material("#8bd0bd")),
    [cuboid(0.04, 0.3, 0.3, position=place.position, rotation=place.rotation) for place in curves.along(wire, 12)],
    directional_light(), eye,
))

graphics = Graphics(640, 360)                              # the same curve, as a line over the world
graphics.no_fill()
graphics.stroke("#efb87e")
graphics.path(curves.project(wire, eye, 640, 360))
```

- `sigil.curves.along(curve, count)` deals places evenly, or one every
  `spacing=`, over the part from `start=` to `end=`, and
  `sigil.curves.on_curve(curve, offset_distance)` answers one. A distance
  is said as `sigil.arrange` says one, `"25%"` of the way included
- `sigil.curves.tube(curve, radius)` is a round tube with
  `radial_segments` sides, its ends closed until it is `open_ended`
- `sigil.curves.ribbon(curve, width)` is a flat band that stands along the
  curve's up, a drawing it wears running along the curve from left to
  right. `roll="-90deg"` lays it flat, and it is seen from behind when its
  material is `double_sided`
- `sigil.curves.sweep(curve, outline)` sets any outline along the curve, a
  star, a letter with its holes, a moulding's profile: a `Path` whose
  (0, 0) is on the curve and whose top is along the curve's up. It reads as
  it is drawn to one who looks along the curve from its start. An outline
  inside another is a hole where it runs the other way round, as
  `path.reversed()` does; unlike `extrude` it takes no `fill_rule`. A flat
  face closes each end, and a whole closed curve has none
- `sigil.curves.project(curve, camera, width, height)` is the curve as a
  `Path` in a picture of that size, parted where it passes the camera

All three are a `sigil.world.Mesh` for `model`, and take a `start=` and
an `end=` too, so a tube grows along its curve or a banner travels round it:

```python
from math import cos, sin, tau

from sigil import curves, shapes
from sigil.world import material, model

ring = curves.curve([(cos(turn * tau / 8), 0, sin(turn * tau / 8)) for turn in range(8)], closed=True)
rail = model(curves.sweep(ring, shapes.star(radius=0.2), end="75%"), material=material("gold", metallic=1, roughness=0.3))
```

`segments=` is how many rings each has from one point of the curve to the
next. Where the curve bends more tightly than a body is wide, the inside of
the bend folds over itself.

A place is a `Frame`: its `position`, and three ways square to each other,
`forward` along the curve, `up`, and `right` of both. Its `rotation` turns
a body's x axis forward, its y up and its z to the right, so a plane set
there reads along the curve. To turn a body in its frame as well, put it in
a group: `group(cuboid(1, 1, 1, rotation=(roll, 0, 0)),
position=place.position, rotation=place.rotation)`. A camera rides a curve by
`camera(place.position, further.position, up=place.up)`.

Frames start as near to `up=(0, 1, 0)` as they can and turn about the curve
only as it bends, so nothing flips where it bends the other way, and round
a closed curve the last meets the first. Over a long climb they may end up
leaning. `curve(points, upright=True)` keeps them as near to `up` as the
curve lets them all the way, which is what type on a ribbon wants. A bend
tighter than a tube's radius folds the tube into itself.

A curve and what is made of it are values, and the same arguments answer the
same mesh, so any of it may stand in `draw`. It needs NumPy
(`sketches/mesh_generators.py`).

## Composition: `sigil.compositor`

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

### A composition in a drawing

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

## A video file: `sigil.video`

`sigil.video.Video(path)` is a video file, made in `setup` and kept, or in
the body of a sketch that is a function, whose picture is the frame of the sketch's present time. `sigil.video.save`
writes frames as such a file, so this program needs none to begin with:

```python
from sigil import Graphics, render_cpu, sketch
from sigil.elements import box, canvas, image
from sigil.video import Video, save

def frame(index):
    drawing = Graphics(160, 90)
    drawing.clear("#14213d")
    drawing.no_stroke()
    drawing.fill("#fca311")
    drawing.circle(20 + 4 * index, 45, 16)
    return render_cpu(drawing.finish(), 160, 90)

save((frame(index) for index in range(30)), "ball.mp4", fps=30)

@sketch(size=(640, 360))
class Plays:
    def setup(self):
        self.ball = Video("ball.mp4", loop=True, playback_rate=0.8)
        return box(
            image(self.ball, object_fit="cover", width=320, height=360),
            canvas(self.trail, width=320, height=360),
            flex_direction="row",
        )

    def trail(self, graphics):
        now = self.ball.current_time
        for index in range(4):
            graphics.image(self.ball.frame(now - 0.1 * index), 0, 90 * index, 160, 90)
```

Whatever shows a maker shows a video: a drawing with `image`, at the
video's own size or stretched to one given, or as a paint; an element or a
page with their `image`, where `object_fit` is CSS's; a composition; a
shader, as an input; a world as a material's `color_texture`. One video may
be shown in all of them at once.

**How it plays is said in the words of a web page's `<video>`.** Unasked it
starts at the sketch's time zero, runs once and holds its last frame.
`loop=True` brings it round. `playback_rate` is how many of its seconds
pass in one of the sketch's, and below 0 it runs backward. `current_time`
is where in it, in seconds, it stands at the sketch's time zero, and
`paused=True` keeps it there. All but `paused` may be given another value
later (`video.current_time = 2.5`), and `video.play()` and `video.pause()`
be called; a change takes hold in the next frame that shows the video,
which goes on from where it stands. `video.width` and `video.height` are
its pixels, `video.duration` its length in seconds, `video.fps` its frames
a second, and `video.ended` whether it has run to its end.

**`video.frame(time)` is the frame of a time you state**, in seconds of the
video, whatever the video itself is at. A time past an end is the first or
the last frame, or comes round where the video loops. Several may be shown
at once; each time shown together is read by a decoder of its own, up to
eight, so that all of them play smoothly.

**A still shows exactly the frame of its time**, every run: `render`, a
plate, `run_to` and `Session.frame` wait until it has been decoded, as every frame
of a sketch under `sigil.testing.mount` does, and
only the frames that are drawn are. **Live, nothing waits**: `watch`,
`open` and `repl` wait for the first frame a session shows, and after it
show the newest one decoded, whatever `--target` they draw with, which is the
frame of the present time unless the decoder is behind. While the clock is paused the frame of its time is
shown as soon as it has been decoded.

The frames stay on the graphics device from the decoder to the frame they
are shown in, so a video needs one, and a frame that shows one is not
drawn by `render("cpu")`. The file is opened when the video is made, stays
open as long as something holds the video, through an edit of a live
sketch that keeps its state too, and is closed after: that of a function whose
body runs again once the new run has drawn.

Which files can be read: `.mp4`, `.mov` and `.m4v` on a Mac by the system
itself, and every other, `.webm` and `.gif` among them, by the program
`ffmpeg`, as all are on another system. There is nothing to install for
Python. A file only `ffmpeg` reads is refused where that is missing, with
how to install it; a file that is not there is a `FileNotFoundError`, and
one that is no video a `ValueError`.

`sigil.video.save(frames, path, fps=60)` writes images, or the frames
of a sketch, one after another as one file, and what the path's name ends
in says which kind: `.mp4`, `.mov` with alpha, `.webm` with alpha, or a clip
to share, `.webp` with alpha or `.gif`.
Every frame is the size of the first; `size=(width, height)` says it ahead,
so that what cannot be written is refused before the first frame is made.
Unlike `render_video` it makes nothing smaller unasked.
`width=` makes the frames that many pixels wide in the file, and `quality=`
and `max_size=` say how good and how large a clip is, as they do to
`render_video`. The answer is a `sigil.video.Written`: `width`, `height`,
`fps`, `frames`, `duration`, `bytes` and, of a clip, `quality`.
A sketch as it is becomes a video with `sigil.render_video`, and `save`
takes its frames where something is to be done with them on the way:

```python
session = Session(Plays)
save((frame.draw("device") for frame in session.frames(90) if frame.index % 2 == 0), "plays.mp4", fps=30)
```

Limits: sound is neither read nor written. Of more than eight times of one
video shown in one frame, a still shows each exactly, by a seek for each
past the eighth, and a live frame shows some of them as the nearest time
that is read. A video that runs backward seeks for every frame, so live it
may show fewer of them. A live
sketch started again, or a function whose body runs again, opens its files again. A file
that `save` or anything else replaces while it is open goes on as it was
until it is opened again, though a live frame then shows no more times of it
at once than it did before; one that a program writes over in place is
refused by name once the video comes round or is sent elsewhere. Of a
`.mp4`, a `.mov` and a `.webm` `save` takes how finely to code from the size
and the rate of the frames, and has no word for it.

## Another program's picture: `sigil.guest`

A program on the same machine offers its frames under a name: a second
sketch run with `--syphon`, a VJ program, a projection mapper, anything
with a Syphon output. `sigil.guest.Guest(name, application)` is a maker
whose picture is the newest frame offered, made in `setup` and kept:

```python
from sigil import sketch
from sigil.guest import Guest

@sketch(size=(960, 600))
class Monitor:
    def setup(self):
        self.feed = Guest("Composition", application="TouchDesigner")

    def draw(self):
        canvas = self.context.canvas
        canvas.clear("#14161c")
        if not self.feed.publishing:
            canvas.text("waiting", 32, 48)
            return
        canvas.image(self.feed, 0, 0, 960, 600)
```

Either name left empty is any, so `Guest()` is whatever is being
published, and of several that are what was asked for it is the first
that has a frame. Whatever shows a maker shows a guest: a drawing with
`image`, at the guest's own size or stretched to one given, or as a
paint; a composition, which stretches it over whatever the composition
is made at; a shader, as an input; a page or a tree with their `image`;
a world as a material's `color_texture`. `guest.width` and
`guest.height` are the picture's pixels, `guest.publication` its name and
its program's, and `guest.publishing` whether a picture is arriving at all.

The frame stays on the graphics device from the program that drew it to
the frame it is shown in. It is copied there once for each frame that
arrives, the right way up, and never read back; a frame that shows one
is drawn on the device.

**Nothing arrives in a run that is not live.** What another program
happens to be publishing is not a function of the sketch's clock, so a
guest receives only inside `sigil.guest.receiving()`, which the live
loop holds open: `watch`, `open` and `repl` receive, and `render`, a
plate and a session a test makes do not. Outside it, and while nothing
is published, a guest is one clear pixel: whatever shows it shows
nothing, and the sketch says what it draws instead while `publishing`
is false. That is what a still of it shows.

The publication may come and go. A guest finds it when it comes, shows
nothing once it has left, and finds it again when its program is started
again. A program that quits is gone at once; one that was killed is let
go of some seconds after its last frame.

`sigil.guest.publications(wait=0.5)` lists what is published on the
machine now, each a `Publication` with a `name` and an `application`. A
program hears of publications a moment after it first asks, which is
what `wait` allows for. `python -m sigil info` prints the same list.

## Messages from outside: `sigil.feed`

A controller, another program or a server sends messages while a sketch
runs. A `sigil.feed.Feed` is opened on their address in the body of a component,
with a function that hears them:

```python
from sigil import sketch
from sigil.elements import box
from sigil.feed import Feed
from sigil.signals import computed, signal

@sketch(size=(640, 360))
def meter():
    level = signal(0.0)
    Feed("udp://0.0.0.0:9000", on_message=lambda message: level.set(message.data["level"]))
    return box(box(height=360, width=computed(lambda: 640 * level()), background="#efb87e"), background="#14161c")
```

- **Every message is heard once, in the order they came,** on the sketch's own thread, at
  the start of a frame: after the time is told and before the functions under
  `@use_frame`, as *A sketch that is a function* lists. What the function writes is in the
  picture of that frame, and a message that comes in the middle of a frame is heard in the next.
  The function is given the message, or nothing where it takes nothing. It makes no things, as
  a handler makes none: it writes a signal. A frame hears up to `capacity` of them, 1024 unless `Feed(..., capacity=)`
  says more: past it the oldest are let go, and the first time is warned of, at the line of the
  feed, with how many were.
- **The feed belongs to the component that opened it,** and is closed as that ends: with
  the sketch, with the row of an `each` or a `when`, with the part of an `error_boundary` that
  failed. Nothing is heard after that. It needs no name and no `close()`, which closes it earlier.
  It is closed, read and listened to on the sketch's own thread, and refuses another, as a signal does. A
  thread that knows that all is over says so by a message, and the feed is closed where that is heard:
  `on_message=lambda message: feed.close() if message.data is None else level.set(message.data)`.
- **Its state is live.** `feed.open` says whether messages can arrive, `feed.error` why not, or why
  the last message could not be read, and `None` while all is well, and `feed.latest` is the newest
  message, or `None` until one comes. Each is a live value, read by calling it,
  `computed(lambda: feed.error() or "Listening")`, or handed to what is to follow it,
  `when(feed.open, dial)` or `text(feed.error)`. They are told at the start of a frame, before the
  messages are heard, and what follows them is brought up in the frames in which they are another and
  in no other: a thousand messages that came since the last frame bring a follower of `feed.latest` up
  once. What needs every message has `on_message`. So are the three counts, `feed.received`,
  `feed.dropped` and `feed.undecodable`, told below: `text("lost ", feed.dropped)`. Of a source of your own, below, `open` says no more than
  that it was started and is not closed, and `error` only that a message could not be read.
- **Several components hear one feed** by `feed.listen(function)`, each written in its own body, with
  the feed given to it as any other argument is. A function hears for as long as the component that
  gave it goes on, so that of a row whose item is gone hears nothing more, and what `listen` answers,
  a function of no arguments, stops it earlier. Each message is heard by `on_message` and then by those
  that listen, in the order they were given, before the next message is. One that begins to listen in
  the middle of a frame hears from the next frame on. `sketches/feed_doors.py` has three, one
  of which leaves and comes back.
- **A row on its way out hears nothing.** What arrives meanwhile at a feed of its own waits, and is
  heard if the row comes back. What it would have heard by `listen` was heard by the others, and is not
  made up for.
- **A message whose function raises costs that message alone.** The next one is heard, the
  frame goes on, and it is told once, by the line that raised and the one that gave the function.
  Inside an `error_boundary` it goes to that, as what a handler raises does.
- **A message that cannot be read costs that message alone too.** It is passed over, and the
  first of a feed is warned of, at the line of the function given as `decode` that raised.
- **An address that changes** is that of a row: `each(addresses, line)`, or
  `each(computed(lambda: [address()]), line)`, with the feed opened in the body of `line`, which is
  closed and opened anew as the address is another.
- **Two components that take turns at one port** each open it for themselves, as the two of a
  `when` do that both hear `udp://0.0.0.0:9000`. A port is held once, so the one that comes takes the open
  line over from the one that goes, on its way out or gone, with whatever nobody had heard yet, and hears
  from the next frame on; where the first is back before it ended, it takes that over in turn. Two that are to
  hear at the same time are given one feed and hear by `listen`: where the body opens a second
  at the port of a first the first alone hears, the second says so by `error`, and its line is warned of.
- **A save loses no message and hears none twice.** An edit of code that runs later, `on_message` and
  what `listen` was given with it, leaves the feed as it is. Where the body runs again the new version
  opens no second line: once it has drawn, the line of the one before is handed to it, with whatever had
  arrived and nobody had heard, what `read()` has yet to answer, and `latest`. Until then the one before
  has it, so a version that fails costs nothing. Which feed goes on as which is told by the component,
  the row by the item it is of, and by the address, first at the same place in the body and else anywhere in it. One
  whose address was edited, and one the new version opens no more, is closed once that has drawn. A
  restart closes every feed and opens them anew.
- While a host is paused no frame is, so nothing is heard: the messages wait, as many as `capacity`
  says, and a warning says as it goes on that others were let go.

A feed that is opened anywhere else, in a sketch that is a class, a program, a function given to
`effect` or on another thread, belongs to no component. It takes no `on_message`, is closed by whoever opened it, and is
read, and its `open`, `error`, `latest` and counts are the plain values there are at that moment, asked with no
call: `if self.feed.error:`. A function given to `effect` answers what closes it, `return feed.close`.
What is called again and again opens no feed: a function under `@use_frame`, a handler, a drawing, the
function of a computed and one that hears a message refuse it by name, as they refuse a `box(...)`, since it
would belong to nothing there. In a class it is read in `update`:

```python
from sigil import sketch
from sigil.feed import Feed

@sketch(size=(640, 360))
class Meter:
    def setup(self):
        self.feed = Feed("udp://0.0.0.0:9000")
        self.level = 0.0

    def update(self):
        for message in self.feed.read():
            self.level = message.data["level"]

    def draw(self):
        canvas = self.context.canvas
        canvas.clear("#14161c")
        canvas.fill("#efb87e")
        canvas.rect(0, 0, 640 * self.level, 360)
```

`feed.read()` gives every message since the last read, oldest first, of a feed that a body
opened those that came by the start of the frame. `feed.latest` is the newest, read or not, or `None` before the first. A
`sigil.feed.Message` is its `data`, its `time_stamp` in seconds as
`time.time()` counts them, and its `origin`, the address it came from.

A message is known by itself: two that say the same are two. So messages are the items of a
list as they are, whatever their data is, with nothing to tell them apart by:

```python
from sigil import sketch
from sigil.elements import column, text
from sigil.feed import Feed, Message
from sigil.signals import each, signal

@sketch(size=(640, 360))
def log():
    messages = signal([])

    def heard(message: Message):
        messages.set([*messages(), message][-8:])

    def line(message: Message):
        return text(str(message.data))

    Feed("udp://0.0.0.0:9000", on_message=heard)
    return column(each(messages, line), padding=20, gap=8)
```

| Address | What arrives |
| --- | --- |
| `udp://0.0.0.0:9000` | what is sent to a port of this machine, each datagram a message; port 0 is one the system picks, and `feed.url` says which |
| `tcp://host:port` | what a server sends once it is called, each line a message |
| `ws://host/path`, `wss://host/path` | what a WebSocket server sends |
| `file:path` | the lines a file holds, there before the first frame, then each line added to it; a file written anew is read again from its start |

**Any other source** is a function that is written where an address would be: a controller, a library
that calls back, a thread of your own. It is called once, as the feed is opened, with `arrive`, starts
whatever sends, and answers a function of no arguments that stops that:

```python
from threading import Event, Thread

from sigil import sketch
from sigil.elements import text
from sigil.feed import Feed
from sigil.signals import signal

def ticks(arrive):
    ended = Event()

    def run():
        count = 0
        while not ended.wait(0.5):
            count += 1
            arrive(count)

    Thread(target=run, daemon=True).start()
    return ended.set

@sketch(size=(640, 360))
def counting():
    count = signal(0)
    Feed(ticks, on_message=lambda message: count.set(message.data))
    return text(count, " ticks")
```

`arrive(value)` may be called from any thread and answers at once. The value is the `data` of a message,
as it is or as `decode` makes it, and the message's `origin` is what the source is called. The source is stopped once, as the feed is
closed, and what it hands over after that is heard by nobody. The function itself is called that once
alone, so it gives nothing to `use_frame` and makes no things; what it needs of the
sketch it is handed by something made for that, as a `queue.Queue` that a function of the frame puts into.
An `async def` is run on such a thread, by `asyncio.run`.

What goes wrong in a source is for it to say, by a message too. A feed knows nothing of the thread or the
controller behind it: where that ended `feed.open` stays true and `feed.error` is `None`, and an error on the thread is
printed by Python and told to nobody else. So `run` catches what may be raised, `except OSError as error: arrive(error)`,
and the function that hears it writes a signal that the page shows, or closes the feed.

What a source sends depends on when its thread runs, so a sketch that is to draw the same picture
at every run tells it the time: a function of the frame puts `frame.time` into a queue and waits until the thread
answers in another that it has sent what is due, and the next frame hears it. The departures of `sketches/feed_doors.py` do so.

Over a save a source goes on as an address does, where it is given at the same place, nothing of
it was edited nor of what it reads and calls, and what it holds is what the new version has too: a number, a queue, an
object of a class of the sketch's that holds such things. A method is a source as a function is: `Feed(desk.open)` goes on
where `Feed(lambda arrive: desk.open(arrive))` does. A signal and a computed are others in the new version,
and so is an object that holds one, or a file, or that has given another of its methods to be called later.
Whether it goes on is known only once the body has run: in the body that a save runs again the
feed of a source is not open yet and its `latest` is `None`, where the feed of an address has both as they
were; a computed, an effect and a function under `@use_frame` find them so for either. Any other source is
started anew, and the one before stopped once the new version has drawn, so for a frame both run. A queue the two take from is the same one: stop each by an `Event` of its own, as
above, and not by something put into the queue, which the other may take.

A feed of an address listens on a thread of its own, so a frame never waits for a
message, and it keeps trying: a server that is not up yet or went away, a
file that is not there and a port another program holds are tried again
until they answer. `feed.open` says whether messages can arrive and
`feed.error` why not, or why the last message could not be read; such a
message is passed over, `latest` stands, and `error` says so until the next one that can be read.

Data is JSON where the bytes are JSON, else text, else the bytes.
`decode=` takes a function of the bytes instead, and one that yields
gives a message for each value it yields. It runs on the sketch's thread,
when the message is heard or the feed is read. `sigil.feed.osc` is one, for Open Sound Control,
whose messages are an `address` and typed `arguments`:

```python
from sigil.feed import Feed, OscMessage, osc

    def setup(self):
        self.desk = Feed("udp://:9000", decode=osc)

    def update(self):
        for message in self.desk.read():
            match message.data:
                case OscMessage("/wind", (speed,)):
                    self.wind = speed
                case OscMessage("/color", (red, green, blue)):
                    self.color = red, green, blue
```

`sigil.feed.json_lines` is another, for datagrams that hold several lines
of JSON. A stream is cut at each newline unless `delimiter=` says what
ends a message; `delimiter=None` hands `decode` the bytes as they come.
The last line of a file is a message with nothing to end it, once the file
has stood still for half a second.
Up to `capacity` messages, 1024 unless it is said, wait to be heard or read, and past it the
oldest are let go: warned of once where a function was to hear them, and in silence where they were only to be read.

A feed counts what came to it, so that a sketch shows it with no counting in a `decode` of its own:
`feed.received` is how many messages came, whatever became of them, `feed.dropped` how many of those were let go
before any function heard them or `read()` answered them, and `feed.undecodable` how many `decode` raised on. What
is left of the first is what was heard or read, or waits to be. One that `decode` makes several of is as many. A sketch
that asks for `feed.latest` alone reads none, so those of its feed past `capacity` are dropped. The counts go on over
a save as `latest` does:

```python
        canvas.text(f"{self.feed.received} came, {self.feed.dropped} lost, {self.feed.undecodable} not read", 16, 24)
```

Saving keeps a feed open: a sketch that is a class goes on with the one it has, and a function as
told above. In a class a feed is closed by `feed.close()`, which belongs in `finish`, and otherwise once nothing holds it: a sketch
started again on an address its last run still held gets the address.

`on_message` is the web's `onmessage`, written as every handler here is. That a feed ends with
its component is Solid's `onCleanup`, and what `createWS` of its library solid-primitives does. A
message is heard in the next frame and not as it arrives, since a frame is what a turn of the
event loop is there; and every one is heard, in order, as `wsMessageIterable` of that library has
it, where a signal made of a source keeps the latest alone. That one is `feed.latest`, as
`createWSMessage` has it, and `feed.open` and `feed.error` are what `createWSState` tells. `listen` is the word of that
library's event bus, whose answer ends it too. A source is what Solid's `from` takes: a function that
is given what to call and answers what ends it. In Solid 2 that is given a second function too, by which it
says that it failed, and here it is not.

What arrives is not a function of the sketch's clock, so a still shows
what had arrived by then. A still that has to be the same every time
reads a recording, `Feed("file:recording.jsonl")`, whose lines, the last
`capacity` of them, are there at the start.

## Arranging: `sigil.arrange`

Where a run of things goes, and which way each one faces. These functions
answer places and draw nothing:

```python
from sigil import Graphics, Path, arrange

graphics = Graphics(400, 300)
for place in arrange.ring(200, 150, 90, 12):               # twelve round a ring, from twelve o'clock
    graphics.circle(place.x, place.y, 4)

curve = Path.from_svg("M 30 200 C 110 -60, 210 330, 310 60")
for place in arrange.along(curve, 14):                     # fourteen along a curve, facing along it
    with graphics.state():
        graphics.apply(place.transform)
        graphics.triangle(-7, -6, 9, 0, -7, 6)

for cell in arrange.cells(20, 20, 360, 260, columns=4, rows=3, gap=10):
    graphics.rect(*cell)
```

- `sigil.arrange.along(path, count)` deals places evenly by distance, or
  one every `spacing=`. `start=` and `end=` are the part of the path they
  are dealt over
- `sigil.arrange.ring(x, y, radius, count)` deals them at equal angles,
  clockwise. A radius of `(across, down)` is an ellipse, and `start=` and
  `end=` make an arc, with a place at both its ends
- `sigil.arrange.on_path(path, offset_distance)` and
  `sigil.arrange.on_ring(x, y, radius, angle)` answer one place, for a
  thing that travels or a hand on a dial
- `sigil.arrange.cells(x, y, width, height, columns=, rows=, gap=)`
  divides a rectangle, row by row. A `Rectangle` unpacks as `rect` takes it,
  `cell.center` is the place at its middle, and `cell.union(other)` is the
  block the two span. `cell.intersection(other)` is the block that both
  cover, of no size where there is none, and `cell.intersects(other)` whether
  there is one: two that only share a side have none

A `Placement` is `x`, `y` and `angle`, and its `transform` puts a drawing
made round the origin there, so `place.transform.apply(0, -20)` is the
point twenty above it as it stands. A run has a place at both its ends,
but for one that comes back to where it began, a whole ring or a closed
path, whose last place stops a step short of the first.

`sigil.arrange.contain(points, x, y, width, height, padding=)` moves and
scales an array of points alike both ways until it fits a rectangle, in the
middle of it, and `of=` has it fitted by the bounds of others, so a part of
a drawing lands where it lies in the whole.
`sigil.arrange.turtle(word, angle)` reads the word of an L-system a letter
at a time. `F` steps and draws, `f` steps, `+` and `-` turn, `|` turns
about, and `[` and `]` remember a place and return to it. Any other letter
is a place, a leaf or a flower. It answers a `Walk`: the `lines` it drew, the
`places` with the `angles` it faced at them, and which letter of the word
each came from, as `line_letters` and `place_letters`. Both functions need
NumPy, and a word is written out from its rules by Python:

```python
from sigil import Graphics, Path, arrange

word = "F"
for _ in range(3):
    word = word.translate(str.maketrans({"F": "F[+FL]F[-FL]F"}))
walk = arrange.turtle(word, "24deg")

graphics = Graphics(400, 300)
graphics.stroke("#8bd0bd")
graphics.lines(arrange.contain(walk.lines, 0, 0, 400, 300, padding=16))
leaves = arrange.contain(walk.places, 0, 0, 400, 300, padding=16, of=walk.lines)
graphics.no_stroke()
graphics.fill("#efb87e")
graphics.instances(Path.circle(0, 0, 2.5), leaves)
```

The options are CSS's motion path. A distance is a length or a share of
the path, `"25%"`, held at the ends of an open path and going round a
closed one, so `start="25%", end="125%"` is once round from a quarter of
the way. `offset_rotate=` is `"auto"` to face along the path, `"reverse"`
to face back along it, an angle to stand at that angle everywhere (`0` is
upright), or a word and an angle: `"auto -90deg"` points a drawing's x
axis out from a ring. A path that does not change is best arranged once
and its places kept, since they are values.

## Scales: `sigil.scales`

A scale carries a value of the data to the place, or the colour, that
stands for it. It is a value, called with a datum:

```python
from sigil import scales

height = scales.linear((0, 80), (365, 32))       # a domain, and the range it is carried to
y = height(40)                                   # 198.5
under = height.invert(y)                         # 40.0, the value at a place
write = height.tick_format(5)
marks = [(height(tick), write(tick)) for tick in height.ticks(5)]    # 0, 20, 40, 60, 80

species = scales.band(["Staghorn", "Holly fern"], (0, 200))
left, width = species("Holly fern"), species.bandwidth

heat = scales.linear((0, 100), ("#203040", "#efb87e"))    # between two colours
```

- `sigil.scales.linear(domain, range)` spaces values evenly, `log` by
  their ratio, `power` by a power of them, and `symlog` as `log` does on
  both sides of 0 and through it. `power(..., exponent=0.5)` answers the
  radius of a circle whose area stands for the value
- `sigil.scales.time(domain, range)` takes moments, `datetime` or `date`,
  with ticks on round times of a clock and a calendar, or seconds since
  something began, written `1:30`
- `sigil.scales.band(names, range, padding=0.1)` gives each name a band
  of the range, and `point(names, range)` a point. `scale.center(name)` is
  the middle of a band, and on any other scale the place itself

The words are d3-scale's. The range is 0 to 1 unless stated, and so is
the domain of `linear`, `power` and `symlog`; `log`'s is 1 to 10, and a
`time` states its own. A range that runs down is how an axis runs up. `nice=True` rounds
the domain outward to a tick, `clamp=True` holds a value past an end at
that end, and `scale.replace(range=(0, 480))` is the scale with
something stated anew. `ticks(count)` answers about that many round
values and never one outside the domain. A tick is written with the
digits the ticks need, or as `tick_format(count, format)` is told: a
format of Python's (`".0%"`, `"%H:%M"`), text that holds one
(`"{:g} cm"`), or a function. A value a log scale has no place for is
answered `nan`. Every scale but `time`, `band` and `point` takes a NumPy
array and gives one back.

## Motion: `sigil.motion`

Functions of time, with no clock of their own: `tween(time, start, end,
duration, delay, easing)`, `spring(time, start, end, stiffness, damping)`,
`keyframes(frames)`, `stagger(index, each)`, `beat`, `hold`, `step_index`,
`decay`, `loop`, `ping_pong`, `lerp`,
`remap`, `clamp`, `ease(name)`, `cubic_bezier`. Durations take numbers
or CSS times (`"600ms"`). `sigil.motion.EASINGS` names the stock curves.
What a `tween`, a `lerp` and `keyframes` go between is two numbers, two colours as CSS text, or two
arrays, lists or named tuples of numbers, such as two places. A spring goes between two
numbers or two NumPy arrays.

`sigil.color` mixes and converts colours: `mix(start, end, amount)`, in
Oklab unless `space=` is `"srgb-linear"`, as light mixes, or `"srgb"`, each
colour counting by how opaque it is, as in CSS, so that red halfway to
`"transparent"` is red seen half through,
`with_alpha`, `rgba`, `css`, and
`blend(backdrop, source, mode)`, the colour one shows painted over the
other, by the names of CSS's `mix-blend-mode`, the alpha of the source being
how much of it is laid on. A colour is CSS text, or three or four numbers
from 0 to 1; a number past either end is refused by the name of what was
given it, since a colour written from 0 to 255 would be white: write
`"rgb(230 212 173)"`.

### Many things in turn, and springs

```python
from sigil import motion

time, count = 0.7, 9
delays = [motion.stagger(index, "40ms", count=count, origin="center") for index in range(count)]
through = [motion.beat(0.4, index, count, each="40ms", origin="edges") for index in range(count)]

place = motion.Spring(0.0, period="800ms", damping_ratio=0.6)      # in `setup`
place = place.step(400, 1 / 60)                                    # in `update`: the target, and the time passed
```

- `stagger(index, each)` is the delay of one of a run of things, each
  after its neighbour. `origin=` is where the run sets out from: `"first"`,
  `"last"`, `"center"`, `"edges"` or an index, and all but `"first"` and an
  index need the `count`, which is at least 1. The item asked for is one
  from 0 to `count - 1`, or 0 or more where no `count` is given, and so is
  an `origin` given as an index; any other is refused. An `each` below 0 has
  each begin before its neighbour, and a list is when each begins, by its
  index. `total=` in its place, with the `count`, is the time from the first beginning to the last, so that a
  run of any length is through at one time
- `beat(progress, index, count)` is how far one of them is through its own
  move, 0 to 1, when the whole run is fitted to a `progress` from 0 to 1:
  for a run whose length is said and not its delays. Its `each` and its
  `duration` are lengths of time of 0 or more, and it takes a list of cues
  and a `total` as `stagger` does
- `spring(time, start, end)` is where a spring is, let go at time 0, and a
  `Spring` one that keeps its `value` and `velocity` for a target that
  moves: `step(target, delta)` answers the next, a `Spring` too, and one
  long step comes to what many short ones do. Either is said by a
  `stiffness` and a `damping`, or by a `period`, how long one swing takes
  undamped, and a `damping_ratio`, 1 for no overshoot. Damping is 0, a
  swing that never dies, or more
- `hold(time, frequency=)` is the time at which the current step began, so
  what is drawn at it moves so many times a second, and
  `step_index(time, frequency=)` which step that is; either takes a
  `period=` instead
- `decay(time, time_constant)` is 1 at time 0 and falls by the same share
  in every time constant, never quite to nothing

### Easings, signals and chance

```python
from sigil import motion

time, index = 1.25, 3
across = motion.tween(time, 0, 400, 2, easing="cubic-bezier(0.34, 1.56, 0.64, 1)")
breath = motion.sine(time, 0.9, 1.1, period="4s")
caret = motion.square(time, 0, 1, period="1.06s", duty=0.6)
note = motion.envelope(time, 1, attack="30ms", decay=0.2, sustain=0.6, release=0.5)
place = motion.random(index, 0, 1280, seed="x"), motion.random(index, 0, 720, seed="y")
shake = motion.noise(time, -4, 4, frequency=8, seed=index)
```

Wherever an easing is taken it is a name, CSS text or any function of
progress. CSS's own are its keywords and `cubic-bezier()`, `steps()` and
`linear()`, which `cubic_bezier`, `steps` and `linear` also make as
calls; given progress outside 0 to 1 they go on as CSS has them go on.
`sine`, `quad`, `cubic`, `quart`, `quint`, `expo`, `circ`, `back`,
`elastic` and `bounce` each have `-in`, `-out` and `-in-out`, and hold
at their ends. For another overshoot than `back-out`'s, write a
`cubic-bezier()` whose second or fourth number is past 1.

`sine`, `square`, `sawtooth` and `triangle` are Web Audio's oscillators,
swinging between -1 and 1 or the two numbers given. The rate is a
`frequency` in cycles a second or a `period`, and `phase` is in cycles:
a swell that begins and ends at rest is `sine(time, 0, 1, phase=-0.25)`.
`envelope` begins at time 0 and is let go at its duration; hand it the
time since something happened. `smoothstep(low, high, value)` is the
shaders' function of that name, a smooth S from 0 to 1.

`random(index, low, high)`, `random_item(index, items)` and `noise(time)`
keep nothing: the same seed and index give the same value in every
frame and in any order. A `seed` is a number or a word, and two draws at
one index that should differ take a seed each. `random` goes in steps
with `step=`; to hold a value for a while, draw it for the step the time is
in, `random(step_index(time, frequency=3))`. A tuple is a place:
`random((column, row))` is a draw for a cell of a grid, and
`noise((x, y), 0, 1, num_octaves=4)` a field, which `noise((x, y, time))`
moves.
`falloff` is a number of 0 or more. For a sequence drawn once in `setup`,
Python's `random.Random(seed)` serves as well. The waves, `noise`, `random`,
`hold`, `step_index`, `decay` and the value of `smoothstep` take a NumPy array
and give one back, and so may each part of a place be one.

## Points under forces: `sigil.physics`

Particles, a flock, a rope and a cloth are one thing, `Points`: arrays of
positions and velocities that a sketch makes in `setup` and moves on in
`update`. It needs NumPy, and is imported by `from sigil import physics`.

```python
import math

import numpy as np

from sigil import physics

birds = physics.Points()
birds.emit(physics.Emitter(position=((0, 640), (0, 360)), speed=120, lifetime=math.inf), 200)
sparks = physics.Points()
mouth = physics.Emitter(position=(320, 340), rate=300, angle=(-1.8, -1.3), speed=(300, 420),
                        lifetime=(1, 2),
                        values={"size": (2, 5)})
cloth = physics.cloth(100, 40, 240, 160, columns=25, rows=17, pins=(0, 12, 24))

for _ in range(60):                                        # what `update` does, once a step of the sketch's clock
    birds.step(1 / 60, physics.flock(cohesion=1.2), physics.attract(320, 180, radius=200))
    birds.positions %= (640, 360)                          # out at one side and in at the other
    sparks.step(1 / 60, physics.gravity(620), physics.drag(0.3), emitters=[mouth],
                constraints=[lambda positions: np.minimum(positions, (math.inf, 350))])
    cloth.step(1 / 60, physics.gravity(), physics.drag(1), physics.wind(150))

threads = cloth.positions[cloth.links]                     # both ends of every link: links × 2 × (x, y)
```

`step` is given the seconds that passed and takes whole steps of the
points' own `time_step`, a 120th of a second until given; what is left over
waits for the next call. So the motion is the same at any frame rate, and
the same again for the same seeds.

What acts is said in the call, so a force that follows the pointer is
written with the pointer in it. A force is a function of positions and
velocities, arrays of rows `(x, y)`, that answers an acceleration for each
point or one for all, and yours stands beside the stock ones:

- `gravity(y, x=)`, `drag(amount)`
- `attract(x, y, strength, radius=)`, which pushes away when negative
- `wind(strength, frequency=, seed=)`, a field of `motion.noise` that
  swirls without gathering the points. It stands still; read at positions
  that move, it drifts
- `flock(separation=, alignment=, cohesion=)`: each point steers away from
  those within `separation_radius`, along with those within `radius` and
  towards their middle, at `max_speed` and turning by `max_force` at most

`neighbors(positions, radius)` answers every pair nearer than a radius,
for a force of your own between points.

An `Emitter` says how points are born, and each of its numbers may be a
range `(low, high)` that chance draws between: `position`, `angle`, `speed`,
`lifetime` and the named `values` a point carries. Given to `step` it bears
`rate` a second, and `points.emit(emitter, count)` bears a number at once;
`points.add(positions, velocities, lifetime=, **values)` adds points placed by
hand. A point is retired at the end of its lifetime, and `points.keep(which)`
removes by any other rule. `points.progress` is how much of its lifetime each
has lived, `points.values["size"]` what it carries.

`points.connect(first, second, length)` keeps points a length apart, or
within a range of lengths, and `points.disconnect(which)` cuts links. A
point that is `pinned` stays where the sketch puts it:
`points.pinned[0] = True`, then `points.positions[0] = pointer.x,
pointer.y`. `rope(x0, y0, x1, y1, count)` and `cloth` are points linked
so. `iterations=` makes links stiffer. A constraint is a function of positions that answers where
they may be, such as above a floor.

To draw many points give `graphics.instances` their arrays:
`graphics.instances(mark, points.positions, scale=points.values["size"])`.
`graphics.lines` draws the lines between them. `sketches/forces.py` draws
birds, drops and threads so.

## Shapes: `sigil.shapes`

Each function answers a `sigil.Path`, which the pen draws with
`graphics.path`, an element takes as its `border_shape` and a layer takes as
its `clip`. It is imported from the package: `from sigil import shapes`.

```python
graphics.path(shapes.star(5, x=200, y=120, radius=80))                     # the pen says where and how large
box(width=96, height=96, background="#c8743a", border_shape=shapes.star(5))  # an element stretches it over its box
```

CSS's basic shapes come first: `circle`, `ellipse`, `polygon`, and three
ways to say a rectangle: `xywh`, `rect` by its four edges, and `inset`, a
box of a width and a height stood in from its sides. CSS's `path()` of SVG
path data is `Path.from_svg`. A rectangle and a polygon take a `corner_radius` and CSS's
`corner_shape`: `"round"`, `"squircle"`, `"bevel"`, `"notch"`, `"scoop"`,
`"square"`, or the number CSS's `superellipse()` takes. A rectangle takes
two to four of either, clockwise from the top left, the shapes in a list
or in text such as `"bevel square"`, so
`corner_radius=(14, 0)` cuts one diagonal pair. A rectangle's radius may be
CSS's text too: `"45%"` of its side, or `"min(26px, 45%)"`, which leaves
some of every side standing. One below 0 is refused, as in CSS, and a
`min()` may hold another. Radii too large for the sides are scaled down
together, so a large one makes a pill, or with `"squircle"` a superellipse.

Then the ones CSS has no word for. They go round `(x, y)` at a `radius`,
the origin and 1 until given; what lies inside them is a share of the
radius; and angles run clockwise from three o'clock, a number of radians
or CSS's text, `"45deg"`:

- `regular_polygon(sides)`, and `star(points, inner_radius=)`, whose `waist`
  bows its sides in
- `sector(start=, end=, inner_radius=)`: a disc, a slice of one, a ring with
  an `inner_radius`, and with one of 1 the arc alone, open, to stroke or to
  run text along
- `blob(seed)`, the same for the same seed
- `spiral(turns)`, evenly spaced, or opening by its `growth`
- `ticks(count)`, lines to stroke, once round or from `start` to `end`;
  long ones among them are a second call with fewer, stroked over it
- `superellipse(curvature)`, the curve of CSS's `superellipse()`: 1 is a
  circle, 2 a squircle, 0 a diamond. An exponent `n` is `math.log2(n)`
- `rose(frequency)`, `lissajous(frequency_x, frequency_y)` and
  `trochoid(fixed, rolling, pen)`, a spirograph's line, each closed and
  drawn once over, and `harmonograph`, the open line of two pendulums that
  die away
- `arrow(x0, y0, x1, y1, width=)` runs from one point to another instead,
  a shape to fill

`parametric(at)` is the line a function of one number traces, from
`start=0` to `end=math.tau`, straight between its `samples` and closed
where it ends as it began.

`rounded(shape, distance)` bends every corner of any shape, from that far
before it along the outline to as far after it, so a sharp tip keeps its
reach. A path answers a path, its distance in the path's own units; a
function of a box answers another, its distance in the element's. A
distance of 0 leaves the shape as it is, and one below 0 is refused.

A shape whose corners are a fixed size is a function of its box, which
`inset` is, and `parallelogram(lean)`, a box whose sides lean by one angle
whatever its size. Name it once outside `draw`: a function written anew each
frame is a new shape each frame, and what holds it is painted again. What
`parallelogram`, `rounded`, `inscribed` and `contain` answer is equal
whenever it is made of the same values, and may be written in `draw`.

A path given as a `border_shape` is stretched until its own bounds lie on
the box. `inscribed(path)` lays it by the circle it is written about
instead, the one of radius 1 round the origin: the circle touches the box's
nearer sides, so a sector, an arc or a star of five points keeps its place
on it. `distance=` stands it in from the sides, and `object_fit=` is
`"contain"`, `"cover"` or `"fill"`. `contain(path)` holds a path to its
proportions by its own bounds, or by any other `view_box`, as SVG writes one.

```python
PLATE = functools.partial(shapes.inset, corner_radius=14, corner_shape="bevel")

box(text("Armed"), padding=16, background="#203040", border_shape=PLATE)
box(width=120, height=80, background="#8bd0bd",
    border_shape=shapes.inscribed(shapes.sector(start=2.4, end=7, inner_radius=0.8)))
box(width=96, height=96, background="#8bd0bd",
    border_shape=shapes.rounded(shapes.inscribed(shapes.star(5)), 9))
```

## Brushes: `sigil.brush`

A natural-media brush paints a path by putting a tip down many times along
it, each time a little otherwise, as charcoal, a wet brush or a spray can
does. A pen's `stroke` is one even line; this is the other kind.

```python
from dataclasses import replace

from sigil import Graphics, brush, shapes

graphics = Graphics(480, 300)
graphics.stroke("#3a2f2a")
line = shapes.curve([(30, 90), (160, 40), (300, 130), (450, 60)])
brush.paint(graphics, line, brush.charcoal)                              # in the pen's stroke colour
brush.paint(graphics, shapes.circle(radius=60, x=120, y=210), brush.ink, color="crimson", size=18)

soft_lead = replace(brush.pencil, size=5, density=0.8)                   # another, from a stock one
brush.paint(graphics, shapes.curve([(230, 250), (330, 180), (450, 240)]), soft_lead,
            pressure=(0.2, 1, 0.4), seed="b", end=0.7)                   # painted seven tenths of the way
```

`sigil.brush.paint(graphics, path, brush)` is the whole of it. `color=` is
the pen's stroke colour unless given, and is refused where that is none or
a gradient; its alpha fades the stroke as a whole. A pen's stroke is black
until it is told another, in an element's `canvas` too, whose colour is the
pen's fill alone. `size=` is the brush's own unless given. The same call
paints the same stroke, and another `seed` another by the same brush, a
negative one its own. `start` and `end` are the part of the path that is
painted, as shares of each subpath, so a stroke is written while it is
watched by moving `end`, and a part that holds nothing, such as `end=0`,
lays nothing. Each subpath is a stroke of its own: a line that goes nowhere,
or a point that is closed, is one dab, and a `move_to` alone leaves no mark.

The stock brushes are `sigil.brush.pencil`, `ink`, `nib` (a broad pen held
at one angle), `marker`, `charcoal`, `pastel`, `crayon`, `dry_brush`,
`watercolor` and `spray`.

A `sigil.brush.Brush` is a value, and `dataclasses.replace` makes one of
another. `size` is its width in the pen's units and every other length a
share of it, so `size` alone makes it larger:

- **The tip.** `tip` is what is put down: a path, filled; an image or a
  graphics, whose colours the stroke's multiplies, so draw it white to have
  it take the colour; or nothing said, for a disc, solid as far out as its
  `hardness`. `dab` is how large it is, `roundness` how tall it is for its
  width, `rotate` its angle, which turns with the path unless `follow` is
  false
- **Where it lands.** `spacing` is how far one dab is from the next, as a
  share of the dab, which closes up as the brush narrows, or in units,
  `"2px"`, which stays as it is. `jitter` is how far a dab may stand along
  the path from its place, as a share of the spacing, `count` how many land
  at each place, and `bristles` how many stand side by side across the
  brush. `scatter` is how far a dab may stray, spread evenly over the
  `"radius"`, so that dabs gather about the path, or with
  `scatter_over="area"` as thick at the edge as in the middle. `offset`
  stands a dab off its place the way the pen leans, which is the stroke's
  `azimuth`. `density` is how likely it is to land, and `streak` how long a
  bristle goes on landing or missing
- **How it covers.** `flow` is how much one dab covers, and dabs laid over
  one another build up. `opacity` is how much the stroke covers as a whole,
  however its dabs overlap, and `blend_mode` how it meets what is beneath.
  `paper` is a paint that lets the stroke through where it is opaque: the
  tooth of a paper, as an image's `pattern()`. It is laid from the pen's
  origin, so every stroke drawn from one place shares it, and it moves
  where the pen is moved

`sketches/brushes.py` shows what each of these settings changes by itself,
under each thing that a hand tells.

**The hand.** `pressure=`, `speed=`, `tilt=`, `azimuth=` and `twist=` are
what the hand did: one number for the whole path, or a run of them spread
evenly along it, or standing at the distances given as `at=`. `time=`,
when the hand was at each of them, stands in the place of `speed=`, which is
then worked out from it in units a second, starting from rest and smoothed;
giving both is refused. Where no
pressure is said the brush presses as its own `pressure` has it, which is
what gives a stock stroke its ends. A setting answers the hand through a
`sigil.brush.Drive`, in the setting of its name that ends in `_by`:
`size_by=Drive("pressure", (0.3, 1))` is three tenths of the size at no
pressure and all of it at full. `size_by` drives the whole brush and
`dab_by` the dab alone, its lanes, scatter and spacing staying; `spacing`,
`offset`, `scatter`, `density`, `flow`, `roundness` and `rotate` have each
one of their own. A drive reads `"pressure"`, `"speed"`,
`"tilt"`, `"azimuth"`, `"twist"`, the `"distance"` or `"progress"` along
the path, `"bristle"`, a number each bristle keeps, or `"random"`, one drawn
for each dab, over the stretch `over=(0, 1)`. A setting may have several.

`sigil.brush.dabs(path, brush)` answers where the dabs stand as arrays,
`position`, `rotate`, `scale` and `opacity`, for a sketch that puts
something of its own there; they are the sketch's to write into. A stroke is
one operation of the picture however many dabs it has. It needs NumPy
(`sketches/brushes.py`).

**Bands, hatching and washes.** Two makers of paths and one more verb:

```python
from sigil import Graphics, brush, shapes

graphics = Graphics(480, 300)
graphics.no_stroke()
graphics.fill("#3a2f2a")
line = shapes.curve([(30, 90), (160, 40), (300, 130), (450, 60)])
graphics.path(brush.ribbon(line, (0, 24, 0)))                            # a stroke that swells, as a path to fill

leaf = shapes.circle(radius=60, x=120, y=210)
brush.fill(graphics, leaf, brush.watercolor, color="#7fa08a", size=30, edge=0.4)
brush.paint(graphics, brush.hatch(leaf, 9, angle="60deg", jitter=0.2), brush.pencil, color="#2c4236", size=2)
```

- `sigil.brush.ribbon(path, width)` is the outline of a band along a path,
  to fill with any paint, stroke or clip by. `width` is one number or a run
  of them that stand along the path as a pressure does, and `width_by`
  drives it by what the hand did, which is said as `paint` takes it. It goes
  round a corner in an arc, a closed path is a ring, with no hole where the
  band is wider than what it runs round, and where it lies over itself it is
  filled once
- `sigil.brush.hatch(region, spacing)` is lines side by side cut to what a
  region fills, by its `fill_rule`, each a stroke for `paint`. One spacing
  stands the lines at multiples of it from the origin, so that regions
  hatched alike meet; several stand evenly across the region, for lines
  that crowd to one side. `angle` is the way they run and `jitter` how far
  each end strays, by the chance of `seed`
- `sigil.brush.fill(graphics, region, brush)` covers a region with strokes
  that overlap, cut off at its outline. `edge`, from 0 to 1, is how much the
  colour gathers along the inside of the outline, as a wash dries. The
  strokes stand as close as the breadth of the tip across them needs, so a
  flat tip held along its own edge is laid more often, and `fill_rule` says
  what is inside a region that crosses itself, as it does for `hatch`

Limits: a stroke is of one colour. Bristles jump where a path turns a
sharp corner. The speed is what the sketch says it is or what its `time`
comes to, since a path has no time in it. The strokes of a `fill` stop at the
outline: none runs past it, as a wash that bleeds does. The lines of a
`hatch` are straight. The dabs are worked out at every call, so a stroke that does
not change is drawn once, on a graphics of its own that is then shown. A
`watercolor` stroke has no pigment gathered along its edge, as an area
covered by `sigil.brush.fill` has with `edge=`.

## Paths made of paths: `sigil.paths`

Areas united, cut and grown, lines moved sideways, and lines that pass over
and under one another. Each function takes paths and answers a `sigil.Path`:

```python
from sigil import Graphics, paths, shapes

ring = paths.subtract(shapes.circle(radius=60, x=90, y=90), shapes.circle(radius=44, x=90, y=90))
badge = paths.union(ring, shapes.star(5, radius=40, x=90, y=90))
halo = paths.offset(badge, 8, linejoin="round")

graphics = Graphics(400, 200)
graphics.no_stroke()
graphics.fill("#20303a")
graphics.path(halo)
graphics.fill("#efb87e")
graphics.path(badge)
```

- `sigil.paths.union(*paths)` is what any of them covers,
  `intersect` what all of them do, `subtract(path, *others)` what the first
  covers and no other does, and `exclude` what an odd number covers
- `sigil.paths.offset(path, distance)` moves the edge of an area outward,
  or inward when the distance is less than 0. `linejoin=` is `"miter"`,
  `"round"` or `"bevel"`, as for a stroke, with a `miterlimit`. The time it
  takes grows about as the corners do, and an outline of several thousand
  takes longer than a frame, so work that out in `setup`
- what of a path that crosses itself is inside it is said by
  `fill_rule="nonzero"` or `"evenodd"`, or for the first four a list of one
  for each path. A subpath left open is closed by a straight line. What is
  answered fills the same by either rule, slivers far thinner than the size
  of what was combined are left out, and where nothing is left it is a path
  with nothing in it
- `sigil.paths.displace(path, across)` moves the line of a path sideways,
  to the left of the way it goes, which is outside a shape drawn clockwise,
  or to the right below 0. `across` is one distance, a run of them spread
  evenly along the path, or a function of the distance along it, asked every
  `step`, so `displace(ring, lambda along: 6 * math.sin(along / 9))` lays a
  wave along an outline. The outer side of a corner goes round in an arc, as
  it does round the tip of a curve that turns back on itself, and
  the inner one is cut off. What it answers is straight lines, and it
  crosses itself where the path bends more tightly than it is moved. An
  outline whose places go by where on the page they are is
  `path.transformed(function)`

**Corners.** `sigil.paths.corners(path)` answers where a path turns, and
`sigil.paths.around_corners(path, reach)` the stretches of it within `reach` of a
corner, each from one distance along it to another, in order and apart:

```python
from sigil import paths, shapes

star = shapes.star(5, radius=60)
for corner in paths.corners(star):
    print(f"{corner.distance:.0f} units along, at {corner.point}, it turns by {corner.turn:.2f}")

near = paths.around_corners(star, 12)
share = sum(end - start for start, end in near) / star.length()
```

A `Corner` has its `point`, its `distance` along the path, its `turn` in
radians, to the right above 0, and the angle the path heads at `before` it and
`after`. A corner that is rounded is one, a curve between two straight lines: its
`length` is that of the curve and its place the middle of that, and at a point the
`length` is 0. A path has a corner where it turns by more than 30 degrees at a
point, or by more than the `threshold_angle` of the call says, `"10deg"`, so the
sides a circle is flattened to have none. `around_corners` is what an element's
`stroke_corners` draws; a stretch round the start of a closed path is two, at
either end of it.

**Weaving.** `sigil.paths.weave(graphics, strands, stroke)` draws paths
that pass over and under one another where they cross, or where one crosses
itself:

```python
from sigil import Graphics, paths, shapes

graphics = Graphics(480, 240)
band = [("#efb87e", 16), ("#101820", 22)]                      # a band, and a dark edge beneath
knot = shapes.trochoid(3, 1, 2.2, radius=100, x=120, y=120)
paths.weave(graphics, [knot], band)

rings = [shapes.circle(radius=52, x=x, y=y) for x, y in ((330, 90), (390, 90), (360, 142))]
blue = [("#6fa8c9", 9), ("#101820", 14)]
paths.weave(graphics, rings, [band, blue, blue], rule=paths.pairs((0, 1), (1, 2), (2, 0)))
```

`stroke` is a list of `(paint, width)`, the first on top and so the widest
last, for every strand, or a list of such lists, one for each. The strands
are drawn in the order given with the pen's cap and join, and then, wherever
one passes over, it is drawn again inside the line of the one beneath.
Strands may be of different widths. Whatever a weave refuses, a stroke or
what a rule answers, it refuses before it draws anything.

`rule=` says which passes over:

- `sigil.paths.alternate`, unless another is given, is over and under in
  turn along every strand
- `sigil.paths.sequence("over", "over", "under")` gives the crossings those
  orders one after another, and then again
- `sigil.paths.pairs((0, 1), (1, 2))` has strand 0 over strand 1 wherever
  they meet, and 1 over 2; two strands it does not name go by turns
- `sigil.paths.pinned({4: "under"}, rule)` is another rule with some
  crossings settled by their index
- any function of a crossing that answers `"over"` or `"under"` for its
  first strand

`sigil.paths.crossings(*paths, width=, rule=)` answers where they are, for a
sketch that marks them, chooses among them or draws the weave itself. Paths
cross where one goes over to the other side of the other, once, at a corner
or along a stretch they share; paths that touch, end on one another, or part
on the side they met on do not cross, so two closed paths cross an even
number of times. `width` is that of the widest stroke drawn, one number for
all the paths or a list of one for each.

A `Crossing` has its `index`, its `point`, its two passes `first` and
`second`, what the first does, `order`, the same two as `over` and `under`,
and its `turn`, its place in the order to draw the crossings in. A `Pass`
has the `path` it is on, by its place among those given, how far along it
the crossing is, as a `distance` and as a `share`, the `patch`, the stretch
of path to draw again, and the `area` its own line covers where the two
meet. By hand, draw every path, then go through the crossings by their
`turn` and draw each `over.patch` in the same strokes in a layer whose clip
is `under.area`.

Nothing is kept from one call to the next, so what does not move is worked
out once, in `setup` or in the body of a function (`sketches/stroke_atlas.py`,
`sketches/path_booleans.py`).

Limits: a strand is drawn again where it passes over, so a paint that is
see-through is denser there; draw the strands solid and fade the call by a
layer round it. Where three strands meet at one place and each is to pass
over the next, no order has all three on top, and one is cut short. Where
many lines run along one another, two that only touch may be answered as
crossing twice in one place, a line may go over twice running, and a pass may
be given a `distance` a little off the crossing's `point`. Where three
strands close together each pass over the next, a few pixels at the edge of
one may show the wrong strand. See `crates/sigil-path`.

## Curves and wires: `sigil.route`

`sigil.shapes.curve(points)` is the smooth curve through a run of points,
and `sigil.route.wire(source, target)` a line from one box to another.
Both answer a `Path`, so the pen strokes them and `sigil.arrange` sets
marks along them:

```python
from sigil import Graphics, arrange, route, shapes

graphics = Graphics(480, 300)
graphics.no_fill()
graphics.stroke("#efb87e")
graphics.path(shapes.curve([(20, 250), (120, 200), (240, 270), (460, 220)]))

line = route.wire((20, 20, 90, 40), (300, 110, 90, 40), corner_radius=10)
graphics.path(line)
with graphics.state():                                     # an arrowhead, where the wire ends and facing its way
    graphics.apply(arrange.on_path(line, "100%").transform)
    graphics.triangle(-9, -5, 0, 0, -9, 5)
```

A curve's `tension` is 0 until given: at 1 it is straight lines from
point to point, and below 0 it swings wider. `closed=True` brings it back
to its first point.

A wire joins two rectangles, each `(x, y, width, height)`, a `Rectangle` or
a thing by its `bounds`, so
`route.wire(tree.bounds("mic"), tree.bounds("mixer"))` follows the layout. A
rectangle of no size is a point: a port, or a bend in the open. It joins
the sides that face each other until `source_side=` or `target_side=`
says `"top"`, `"right"`, `"bottom"` or `"left"`, and its `kind` is one of

- `"elbow"`, the default: runs across and down, their turns rounded by a
  `corner_radius`. It goes round both boxes where it must, `clearance`
  away from them
- `"curve"`: one curve that leaves and enters square to the sides
- `"straight"`: from middle to middle, shown between the boxes
- `"arc"`: the straight one bowed clockwise by `bend` of its length, or
  the other way when negative

`sigil.route.through(stops)` is one line through a run of stops, each a
point or a rectangle at its middle. `kind="octilinear"` runs it as a
transit map's lines do, across, down and at 45 degrees; `corner_radius=`
rounds its turns; and two stops equally far from a point `around=` are
joined by the circle about it, so a run that keeps to a ring follows it.

`gap=` keeps both ends clear of the boxes. A wire painted under the boxes
it joins is a step in the `paint` list of the element that holds them,
which paints from that element's corner. So it reads each box by its `origin`
and the size of its `place`, and first translates back by the holder's own
`placed.origin`.

`sigil.arrange.nearest(path, x, y)` is the place on any path nearest a
point, such as the pointer's.

## Fills: `sigil.fills`

Fills that are worked out and not drawn: patterns, noise, grain, and
colours laid by how far a shape is. Each function answers what `shader`
answers, a composition, so a fill goes wherever one does: the pen's
`fill` and `stroke`, for shapes, outlines and text, `graphics.image`, an
element's `background`, a text's `color`, a layer of a `stack`:

```python
from sigil import Graphics, fills, shapes

graphics = Graphics(400, 300)
graphics.fill(fills.stripes("gold", "navy", size=6, angle="45deg"))
graphics.rect(20, 20, 160, 100, 12)

graphics.fill(fills.turbulence("#0b1e26", "#8bd0bd", type="fractalNoise", base_frequency=0.01, num_octaves=4))
graphics.circle(300, 70, 50)

star = shapes.star(radius=50, x=200, y=210)
graphics.image(fills.distance(star, ("navy", -3), ("gold", -3), ("gold", 0), ("transparent", 20)), 0, 0, 400, 300)
```

- `sigil.fills.stripes(*runs, size=, angle=)` repeats its runs of colour
  along a line; `sigil.fills.rings` repeats them outward from a point and
  `sigil.fills.rays(*runs, count=)` round one. A run is a colour, or
  `(colour, width)`, so `stripes(("white", 1), ("transparent", 19))` is a
  rule every twenty units, and a `stack` of two such is a grid.
  `softness=` is how wide the blend between runs is
- `sigil.fills.checker(first, second, size=, angle=)` is squares by turns
- `sigil.fills.dots(*colors, spacing=, radius=, jitter=)` is a dot to each
  square of a lattice, over a `background` that is see-through until
  said. `jitter=1` scatters them, and `radius=(1, 4)` gives each a size by
  chance, which is a speckle. `"transparent"` among the colours leaves that
  share of the squares empty
- `sigil.fills.turbulence(*stops, type=, base_frequency=, num_octaves=, angle=, seed=)`
  is noise in the words of SVG's `feTurbulence`, laid along the colours
  it is given; the pattern of a seed is this library's own. A stop is a
  colour or `(colour, place)`, from 0 to 1 or `"60%"`, so two at one place
  cut the noise into patches, and stops drawn close about 0.5 give it
  contrast. A place may lie outside 0 to 1, for less of it. With no colours it is the
  filter's own four channels. `evolution=` changes it where it stands, and
  comes back to where it began at every whole number. A frequency across
  and another down draw it out along a line, and `angle=` turns the line:
  `base_frequency=(0.01, 0.2), angle="30deg"`
- `sigil.fills.grain(drawing, amount=, size=, angle=)` lightens and darkens
  a drawing by chance: a colour, another fill, an image or any other
  drawing. `size=(40, 1.5), angle="10deg"` is the grain of wood
- `sigil.fills.distance(path, *stops, repeat=)` lays colours by how far
  from a path's outline they stand, each `(colour, place)` in units, less
  than 0 inside: a soft edge, a border, a glow, or all of them at once,
  and with `repeat=True` contours. It costs more the more curves the path
  has

Lengths are in units, or text such as `"8px"`, and a fill looks the same
at any scale. `scale=` enlarges `stripes`, `rings`, `dots` and `distance`
whole, every length in them, about where they are laid from. Each is laid
from `x=` and `y=`, which move the fill and leave the shape; as any
composition a pen paints with, it covers the size of the graphics from the
pen's origin, so a fill for a shape left of or above that origin is shown
with `image` under a `layer(clip=)`. An element's `background` or `stroke`
needs none of that: it is laid from the corner of the box and goes on past it
every way.

The numbers are uniforms and only how many colours there are changes the
program, so a fill that moves with the clock is compiled once:
`stripes("gold", "navy", y=time * 20)`. A fill of the sketch's own is a
`shader`. A frame with a fill needs a graphics device.

## A drawing as a surface: `sigil.surface`

A material's maps are drawings, and `sigil.surface` makes them from the
drawing the material wears, so it is painted once and lit as more than a
flat print. `sigil.surface.relief` is the whole of it in one call: a
material whose drawing stands out of the plane that wears it.

```python
from dataclasses import replace

from sigil import Graphics, kit
from sigil.surface import amount, relief
from sigil.world import World, fit_camera, plane, scene

title = Graphics(480, 240)
title.fill("#efb87e")
title.text("Relief", 90, 150, font_size=100, font_weight=800)

# What is drawn is metal, and smoother than what it is drawn on.
plated = replace(relief(title, background="#6f6a5e"), metallic_texture=amount(title),
                 roughness_texture=amount(title, outside=0.9, inside=0.4))

world = World(480, 240)
world.render(scene(
    plane(4.8, 2.4, material=plated),
    kit.three_point(),
    fit_camera(2.4),
))
```

- `sigil.surface.relief(drawing, depth=, shoulder=, mode=, background=)`
  raises what is drawn `depth` units over its `background`, or sinks it
  when `depth` is less than 0. Each edge is rounded by a blur whose
  standard deviation is half the `shoulder`, so most of the slope lies
  within a shoulder of where the edge was. It is a `Material`, whose
  `relief`, `relief_depth` and `relief_shoulder` these are, and
  `dataclasses.replace` makes a variant with any of it changed
- `sigil.surface.amount(drawing, outside=, inside=)` is a map of one amount:
  what a material takes as `metallic_texture` or `roughness_texture`, as
  `clearcoat_texture` or as another amount of a layer
- `sigil.surface.brushed(drawing, shoulder=, mode=)` is a map of metal
  brushed along what is drawn, which a material takes as its
  `anisotropy_texture`: along a stroke, round a ring. An outline is looked
  for up to a `shoulder` away, so half the width of the widest stroke takes
  in the whole of it, and the radius of a disc brushes it round to a small hub
  in its middle, where every way meets and the shine is round. Where nothing is
  drawn the shine is not drawn out
- `sigil.surface.height(drawing, shoulder=)` is a drawing of heights, and
  `sigil.surface.normal(heights, depth=)` the normal map of any drawing of
  heights, a generated fill among them, which a material takes as
  `normal_texture`. That is glTF's normal map, green toward the top, so
  one made elsewhere is worn as it is, as an image. A surface has a
  `relief` or a `normal_texture`, not both

What counts of a drawing is CSS's `mask-mode`: `mode="alpha"`, the
default, is what is drawn, whatever its colour, and `mode="luminance"` is
what is light, for a drawing that covers its whole surface, as a page with
a background does.

A map is a composition. It is as large as the makers in it, so it goes
straight to a material; one of a generated fill alone is given a size,
`texture(normal(fills.turbulence("black", "white")), 480, 240)`, and
`texture(title, density=2)` makes every map of a relief as fine as the
drawing. A map holds 256 levels, so a slope that is long and gentle and
deep shows them as contours under a glancing light.

## A sheet that is finished: `sigil.finishing`

`sigil.finishing` prints on paper: ink, foil stamped by a die, leaf laid by
hand, varnish, and the sheet itself pushed up or down. It is an extra,
imported by its own name. `sheet(...)` is a material, which a plane of a
scene wears, and it is given stamps, each a die and its finish. This drawing,
in gold foil, on cotton paper, is `plane(4.4, 1.1, material=sheet((title, FOIL)))`.

A page of `sigil.elements` is finished by its colours, as a printer's artwork
is, where a foil is a spot colour. Style the page as any other, with a
colour of its own for each finish, and say once for the whole sheet what
each colour is:

```python
from sigil import kit
from sigil.elements import Tree, box, rule, span, text
from sigil.finishing import BLIND_EMBOSS, FOIL, sheet
from sigil.world import World, camera, lumens, plane, rect_light, scene

GILT, PRESSED = "#d9a520", "#c8c2b2"

page = Tree(480, 300, padding=30, gap=14, font_size=17, color="#1c1b18", stylesheet=[
    rule(".title", color=GILT, font_size=44, line_height=1.1),
    rule(".panel", background=PRESSED, border_radius=8, padding=12),
    rule(".framed", border=(2, "solid", GILT), padding=12),
])
page.render([
    text("In the beginning", classes="title"),
    text("A paragraph of ink, and ", span("these words of it in foil", color=GILT), ".", classes="framed"),
    box(text("On a panel that is pushed up."), classes="panel"),
])

lamp = rect_light((2, 1, 5), width=2, height=5, intensity=lumens(900, 5, width=2, height=5))
world = World(480, 300)
world.render(scene(
    plane(4.8, 3, material=sheet((page, {GILT: FOIL, PRESSED: BLIND_EMBOSS}), density=2)),
    kit.three_point(), lamp, camera((0, 0, 8), orthographic=3),
))
```

- What is drawn in a colour that is named is finished so, whatever states it: a
  class, a selector, an element it is inherited from, a `var`, a `span`, a
  border, a background, or a `canvas` that draws in it. So one element may have
  its border in foil and its text in ink. The rest is printed as the page
  shows it, in ink. The page on its own is the proof: it is drawn in the
  same colours on any surface
- A colour is a finish only where it is the same colour, its alpha too, however it is
  written: `"gold"` is `"#ffd700"`, and `"#ffd70080"` is another ink. Two finishes
  of one gold are two golds of the page, a shade apart. A page that has none of the
  colours named, or has one that is a digit away from one of them, is warned of when it
  is first printed. One dictionary may serve every page of a sketch, whichever of its
  colours each has
- A die that is no page is a `Path`, or any drawing, which touches the sheet as
  far as it is opaque, whatever its colours. A path has no sheet round it, so
  `sheet((outline, FOIL), width=900, height=590)` says how large that is.
  Stamps are laid in the order given, and a list of them is laid as if each was
  given: `sheet(stamps, (page, {GILT: FOIL}))`

| Finish | What it is |
| --- | --- |
| `INK` | ink that sank into the sheet |
| `METALLIC_INK` | flakes of bronze in a varnish, which shine and never mirror |
| `FOIL` | metal pressed on by a hot die, which breaks over the valleys of a grain |
| `RAISED_FOIL` | foil over an embossing die |
| `FILMED_FOIL` | silver foil under a clear film that has colours |
| `CLAY` | the raised red ground that leaf is laid on, left bare |
| `MATT_LEAF`, `BURNISHED_LEAF` | leaf laid in squares over that clay, as it is laid and once it was rubbed to a mirror |
| `VARNISH` | a gloss on one place, best over a dark ink |
| `BLIND_EMBOSS`, `DEBOSS` | the sheet pushed up, and down, with nothing printed |

Each is a `sigil.finishing.Finish`, and `dataclasses.replace` makes another:
`replace(FOIL, color="#d98a5f")` is copper, `replace(FOIL, reach=0.2)` is pressed
harder and breaks less, which small type wants, `replace(INK, color="#8a1c1c")` is
red, and `replace(BURNISHED_LEAF, leaf=30, seed=4)` lays smaller leaves that tear
elsewhere, over clay of another colour where `clay="#c79a3a"` is said. `skin=` is what the
face of a film is shaped as, by a name, or by a shader of `sigil.fills` that is half grey
where the face is level. Heights are in units of the drawing and amounts from 0 to 1. What a finish
leaves unsaid leaves the sheet as it was, so foil on an embossed panel lies as high as
the panel, and an emboss over foil is foil still.

`stock=` is the paper: `COTTON` unasked, `SMOOTH`, on which foil hardly breaks,
or `LAID`, with the lines of the wires it was lifted on. Each is a
`sigil.finishing.Stock`: `replace(COTTON, color="#1a1c22")` is a black one,
`tooth=` how many units its peaks stand over its valleys, and `grain=` a drawing
of the heights of a sheet of your own. `density=2` draws the sheet twice as fine, for
one that is seen close to.

A sheet is a material like any other. Each of its drawings is there to be read or
handed to `material()` by hand, `sheet(...).normal_texture`, and
`replace(sheet(...), roughness=0.4, roughness_texture=None)` changes one.
A metal mirrors what is round it, so give the scene an `environment` and a lamp with a
face, and move the lamp or the sheet: foil that is still is a brown. `kit.studio`, given a
`rect_light` of its own before the sheet, is such a scene. Foil that mirrors the lamp is as
light as pale paper and its letters are lost on it, so lines that are to burn are
stamped on a dark stock or over a solid of dark ink. A varnish is seen best where the ink
under it is dull and not quite black: its words are darker than that until the lamp is
mirrored in them, and `replace(sheet(...), clearcoat_roughness=0.1)` makes that lamp larger.

A sheet is drawn once and kept. A page on it that changed is gone through again, once
for each amount its finishes differ in: seven times where all of it is ink, twelve with foil
or an emboss, and one more for leaf, for a varnish and for a film. So a page that moves in
every frame costs that many paintings of it in each. A lamp or a sheet that moves costs none.
Whatever function draws on the page, that of a `canvas`, a step of a `paint` or a `move`, is run
once for each of those amounts too, so it has to draw the same every time it is run: by the time
or by a value of the sketch, and not by a count it adds to as it draws, or its colour is printed in
one place and its metal in another.

Its limits:

- An emboss is lit as raised and stays flat, so it throws no shadow, and no foil is
  a grating, which parts light by ruled lines.
- What a page draws in no plain colour, a gradient, an image, a composition such
  as a pattern of `sigil.fills`, and an element with a `filter`, a `backdrop_filter`, a
  `mask_image`, a `mix_blend_mode` or a `blur` with all it holds, is ink, though a colour of a
  finish is in it. It is printed as the page shows it, so a composition behind an element is as
  large as its box there too. An effect that does nothing, `filter="none"` or a `blur` that
  has come to rest at 0, takes no finish away.
- A shadow is ink whatever casts it, sharp or soft, `box_shadow`, `text_shadow`,
  `paint.shadow`, `paint.bevel` or the `shadow=` of a `pen.layer`. A line of foil beside
  letters is another text in that colour, moved. A `pen.layer(shadow=)` round what a finish of
  no colour presses, as `BLIND_EMBOSS` does, casts nothing.
- On a `canvas` a drawing made before and laid there by `pen.draw` is ink: call the function
  that draws it with the pen of that canvas, and its colours are seen. A colour for each of
  many, given to `pen.lines` or `pen.instances`, is ink as well, where the colour of the pen
  itself is finished, and so is a letter that is given a `tint`.
- The `background` of a `span` is ink too, whatever its colour, and only the `color` of a
  span has a finish. A ground of foil behind words is the `background` of an element.
- A line of a `text_decoration` and the marks of a `text_emphasis` that are given a colour
  of their own, and the spans of a `text.layout` that a `canvas` draws, put that colour
  itself into every drawing of the sheet, as if it were an amount, so a red underline comes
  out part metal and leaning. They are meant to be ink like all else that has no finish:
  a test should assert that under such a line there is no metal and the sheet faces as it
  does under the letters. Leave them in the colour of their text, whose finish they have.
- An element whose `paint` has a step that paints what it holds in its own way, as
  `kit.ticker` does, is refused, since the colours in it are not seen. Such a tree is
  given one finish.
- A face that leans and a film that thickens do so over the box of an element, over all the
  letters of a span and over the whole of a drawing, not letter by letter, and leaf lies the
  same way in every element of one finish. A path has its own, and so has an initial that is
  a span.
- A finish says how far a film reaches down into the grain, and where a die is soft at its edge or something clear lies over it that is
  mixed with nothing, which is taken for a film that holds everywhere. So foil with a `VARNISH` over it is bare in fewer places than
  without, and a hairline of foil on a rough sheet, drawn in few pixels, is whole where a broad one breaks. A test should assert that
  as much of a foil is bare under a varnish as without it. Until then varnish what is not foil, and draw small type at a higher `density`.
- A varnish takes a part of what it lies on away: under `VARNISH` a film is drawn a tenth thinner, which is another colour. It was meant
  to lie over it and change nothing beneath but how dark that is. A test should assert that the
  `iridescence_thickness_texture` is the same with a varnish over it as without.
- A varnish faces as its own edge does and not as the sheet beneath, so over an emboss its shine is that of a flat sheet. It was meant to
  go up and down with it. A test should assert that across the edge of a `BLIND_EMBOSS` under a `VARNISH` the
  `clearcoat_normal_texture` leans as the `normal_texture` does. Until then `replace(made, clearcoat_normal_texture=made.normal_texture)`,
  which has the grain in it too.
- Where a film breaks only its colour, its metal and its roughness are gone: the thickness of a `FILMED_FOIL` is there in the holes as
  well, and foil over a varnish takes the coat from them. What shows in a hole was meant to be what lay there before. A test should
  assert that in the holes of a foil stamped over a `VARNISH` the `clearcoat_texture` is white.
- A finish of no colour that is told a `roughness`, `replace(DEBOSS, roughness=0.1)`, leaves the sheet as rough as it was and says
  nothing. It was meant to polish it, as a warm die does, or to be refused as other words without a colour are. A test should assert the
  one or the other. Until then give it the colour of the paper.
- Whether the laps of leaf stand up is read from whether it has an `anisotropy`, so a `BURNISHED_LEAF` told `anisotropy=0` for an even
  shine has its laps back. The one was meant to have no part in the other. A test should assert that the `normal_texture` of the two
  is the same.
- A `grain=` that is a `Graphics` smaller than the sheet lies once in its corner, and past it the paper counts as all valley, where foil
  does not hold. It was meant to be laid over the whole sheet. A test should assert that foil on a sheet with a white grain of any size
  is metal all over. Until then draw it as large as the sheet, or give a `shader`, which is stretched over it.
- The edge of what is `struck` is seen as a flight of steps at a high `density`, from about 24, since a height has 256 levels and is asked
  at one pixel to either side, where a `raised` one is asked at several. It was meant to be as smooth. A test should assert that across a
  struck edge at 24 the `normal_texture` leans one way and back once. Until then draw the sheet in more units, not in more pixels.
- A `Stock` whose `color` is a drawing raises an error about what can be gone through, with no word of `color`. It was meant to say that a
  paper has one colour. A test should assert that the message names it.
- A height is over the sheet and not over what is there: a panel pushed down inside one
  pushed up goes down past the sheet.

## Filters: `sigil.filters`

A filter is a function that takes a drawing and answers it filtered. A
drawing is a graphics, a tree, a page, a world, an image or another
composition, and the answer is a composition, so filters
nest and go wherever a drawing goes:

```python
from sigil import Graphics, filters

badge = Graphics(200, 120)
badge.fill("gold")
badge.circle(100, 60, 35)

graphics = Graphics(600, 120)
graphics.image(filters.blur(badge, 4), 0, 0, 200, 120)
graphics.image(filters.css(badge, "saturate(1.4) drop-shadow(0 4px 3px #0008)"), 200, 0, 200, 120)
graphics.image(filters.glow(filters.outline(badge, "white", width=2), radius=16), 400, 0, 200, 120)
```

- CSS's own, by its names and with its behaviour: `sigil.filters.blur`,
  `brightness`, `contrast`, `grayscale`, `hue_rotate`, `invert`,
  `opacity`, `saturate`, `sepia` and
  `drop_shadow(drawing, x=, y=, std_deviation=, color=)`.
  `sigil.filters.css(drawing, text)` reads a list of them as a stylesheet
  writes it, the first run first
- `sigil.filters.blur(drawing, (across, down), angle=)` blurs by one
  deviation across and another down, turned by the angle: `(12, 0)` smears
  along a line
- `sigil.filters.color_matrix(drawing, values)` is SVG's `feColorMatrix`,
  twenty numbers. The filters of CSS that change only colour are matrices
  too, and those nested in one another are one pass
- `sigil.filters.morphology(drawing, "dilate", radius=)` fattens what is
  drawn and `"erode"` thins it. `sigil.filters.outline(drawing, color, width=)`
  draws a line round it, with round corners, whole however thin what it
  goes round is
- `sigil.filters.bevel(drawing, size=, depth=, azimuth=, elevation=)`
  raises the drawing and lights its edges, in the words of SVG's lights:
  `highlight` is laid where an edge leans to the light and `shadow` where
  it leans away. `specular_exponent=` makes the edge shine
- `sigil.filters.displacement_map(drawing, by, scale=)` moves each point by
  the colours of another drawing; `turbulence()` of `sigil.fills` ripples it
- `sigil.filters.glow(drawing, radius=, strength=, color=)` lays the
  drawing over its own light, in its own colours or in one
- `sigil.filters.bloom(drawing, radius=, strength=, threshold=, knee=)` lays
  the light of what is bright in the drawing over it and round it, screened.
  A pixel is as bright as the strongest of its three colours: darker than
  `threshold` it gives none, `knee` brighter than that it gives all it has, and black gives none at any
- `sigil.filters.bright_pass(drawing, threshold=, knee=)` is that bright part
  by itself, for light spread otherwise: near and far at once is
  `stack(lamps, layer(light, blur=2, opacity=0.3, blend_mode="screen"),
  layer(light, blur=10, opacity=0.3, blend_mode="screen"))` where `light` is
  `bright_pass(lamps, threshold=0.2, knee=0.1)`

Lengths are in units and a filter looks the same at any scale. **A filter
draws within the size it is shown at**, so leave room round a drawing for
what spreads out of it, or filter
`stack(layer(drawing, transform=Transform.translate(20, 20)))`, which
stands 20 units in, and show that 40 units larger.
The numbers are uniforms, so a filter that moves with the clock is
compiled once. A shadow, a bevel, a glow and a bloom read their drawing twice, and
a filter nested in one is worked out twice. A filter of the sketch's own
is a `shader` over the drawing. A frame with a filter needs a graphics
device. Every one is shown in `sketches/filters.py`.

## Masks and tiles: `sigil.masks`, `sigil.fills`

`sigil.masks.mask(drawing, by)` is the drawing shown only where `by` lets
it, and is itself a drawing, the size of the first: `image` shows it, a
`stack` or an element takes it, and it can be masked again.
`sigil.fills.tile(drawing)` is a paint that repeats a drawing, an image or
a composition, and `sigil.fills.region(image, x, y, width, height)` is a
rectangle of an image as an image:

```python
from sigil import Graphics, fills, masks
from sigil.elements import linear_gradient

graphics, word, leaf = Graphics(400, 300), Graphics(300, 100), Graphics(24, 24)
word.text("MASK", 10, 80, font_size=90)
leaf.circle(12, 12, 8)

leaves = Graphics(300, 100)
leaves.image(fills.tile(leaf, repeat="round"), 0, 0, 300, 100)
graphics.image(masks.mask(leaves, word), 20, 20)
graphics.image(masks.mask(leaves, linear_gradient("to right", "black", "transparent")), 20, 150)
```

- `mode="alpha"`, unsaid, shows the drawing as far as the mask is opaque,
  and `mode="luminance"` as far as it is light, as CSS's `mask-mode` has
  them; `invert=True` shows the rest instead. A gradient is laid over the
  whole drawing: with two stops at one place it is a straight edge, and
  with stops that move a wipe. A feathered edge is a mask that was
  blurred, `stack(word).blurred(4)`
- both start at one corner in their own units. Images, worlds and
  compositions are stretched over the size, which `size=` states when it
  is not the drawing's
- `repeat=` is `"repeat"`, `"repeat-x"`, `"repeat-y"`, `"no-repeat"`,
  `"space"` or `"round"`, as CSS has them, or `"reflect"`, every other tile
  turned over; two of them are across, then down. `size=` is a width, two
  sides, `"contain"` or `"cover"`, and `position=` where the first tile
  lies, `"center"` or a pair of units or percentages; one that moves with
  the clock scrolls. `angle=` turns all the tiles, laid as they are, about
  that place, which is the first one's corner, or its middle at
  `"center"`. `image_rendering="pixelated"` shows each pixel of an
  image as a square where it is laid larger than it is; a drawing is
  sharp at any size and refuses it
- what depends on the room there is (`"space"`, `"round"`, percentages)
  reads the rectangle `image` shows the tile in, the box of an element whose
  `background` it is, such as `background=fills.tile(leaf, repeat="round")`,
  and as a pen's fill the whole graphics, unless `area=(width, height)` says
  another
- a region is one picture of a sheet of them, in whole pixels. It is
  copied once and kept, so it may be asked for in every frame, and nothing
  of its neighbours shows at its edges. For a window that slides over an
  image, fill a shape with the image and move the pen
- `sigil.fills.frame(sheet, index, columns=, rows=)` is the region of one
  picture of a sheet of equal ones, counted row by row and round again, so
  `frame(sheet, time * 12, columns=4, rows=2)` plays it
- `sigil.fills.Spritesheet(image, description)` is a sheet of pictures of
  any size by the JSON TexturePacker or Aseprite writes beside it, as its
  text or as `json.load` read it. `frames["logo.png"]` is a picture by its
  name and `frame("walk", time * 12)` one of a run, going round;
  `animations` are all the runs. A run is a tag of Aseprite's, played the way
  it says, one the file lists under `animations`, or pictures named alike up
  to a number. A picture that was turned or trimmed to fit the sheet is
  upright and whole again. How long Aseprite holds each picture is not read,
  and a description of several sheets is refused, as is one with a part
  missing or unfit, by the name of the picture and the part

A mask by alpha is vectors, so a frame that is one, or a `stack` with one
in it, needs a graphics device only where its drawings do. By luminance it
needs one, as a tile does, and as `image` does for any drawing shown in
another. `sketches/layers_and_mattes.py` shows each.

## Running one: `sigil.session`

```python
import sigil

image = sigil.render("sketches/hello_function.py", time=2.0)       # a still
sigil.io.save(image, "hello.png")
sigil.render_video("sketches/flipbook_fire.py", "fire.mp4", frames=60)   # its first second, as a video
sigil.render_video("sketches/flipbook_fire.py", "fire.webp", width=480, max_size="2MB")   # a clip to share

session = sigil.Session(sigil.load("sketches/hello_function.py"))
frame = session.run_to(1.5)                               # a ComposedFrame: what the makers made
print(frame.transcript())                                 # the frame as text
frame.render("cpu")                                       # pixels
```

A `sigil.session.ComposedFrame` is still a description. `frame.draw(target)` draws it and
gives a `Drawn`, the frame as it was drawn: on the graphics device a
texture there, `drawn.texture`, whose pixels `drawn.image()` reads back
the first time they are asked for; off it, its pixels and no texture.
`frame.render(target)` is `frame.draw(target).image()`. The targets:

| Target | What draws | Use |
| --- | --- | --- |
| `cpu` | the reference rasteriser: the same pixels on every machine | comparing |
| `device` | the graphics device | frames with a blur, a shader, feedback or a world |
| `auto` | `cpu` when the frame allows it, else `device` | the default |
| `live` | the device if there is one, else the fast CPU route | showing frames as they come |

`sigil.has_device()` says whether the machine has a graphics device. A
program has one for as long as it runs. Where that is lost, as when the machine
takes it away, every frame drawn on it from then on is refused with a
`RuntimeError` that says so, and the program is started again: running the
sketch again within it draws on the same one.

**A part of a sketch.** `region=` writes one part alone, and is the same word of
`sigil.render`, `sigil.render_video`, `frame.draw`, `frame.render` and the
command:

```sh
python -m sigil render gilding_and_foil.py --region 40,124,1360,800 -o book.png
python -m sigil render gilding_and_foil.py --region scene -o book.webp --max-size 2MB
```

It is `(x, y, width, height)` in the sketch's own units, or a selector as a
rule of a stylesheet takes one, a kind or a class such as `".title"`, for
where the box of the first element it finds is, as far as that is within the
sketch. The box counts whether or not the element shows there: one that is cut
off by what it is in, or has an `opacity` of 0, has its whole box written, and
one with no box, as with `display="none"`, is passed over. An element that
moves is looked for in the first frame written, and every frame is of that
place. A selector needs a sketch that shows elements and nothing round them. A
video by one runs the sketch up to its first frame once more, before, to find
the place, so one that begins late has twice the wait, and is written sooner
by four numbers.

A still is as large as the part at the same `pixel_ratio`, and has the pixels
the whole one has there, but that a few colours are rounded a level or two
otherwise. It has every pixel that the part covers any of, so where an edge
falls inside a pixel, the row or the column along it shows a little of what is
beside the part too. A video has the same pixels, and in an `.mp4`, which
takes an even number of them each way, one row or column more of what is
beside the part where it has an odd number.

No more than the part is drawn where the frame is one picture with no `filter`
in it, as most are, so a small part can be written at a `pixel_ratio` at which
the whole would be too large, as with `--region 499,499,3,3 --pixel-ratio 100`.
Every other frame, such as one of a shader, a blur, feedback or a world, is
drawn whole and the part taken from it, and the surfaces and scenes that a
picture shows are made whole either way. So how far a part of those can be
enlarged ends where the whole does: at 8192 pixels a side for a scene, and for
the rest at the largest texture of the device, 16384 on most. Past that it is
refused, with what is too large and the `pixel_ratio` that makes it so, which
of a `width` is that width over the part's. A region that reaches outside the
sketch, or has no size, is refused with the sketch's size.

**A sketch as a video.** `sigil.render_video(sketch, path)`, and at the
command line `sigil render SKETCH -o hello.mp4`, writes the sketch's own
`duration` at its own `fps`, each frame the sketch at exactly its time
however long it takes to draw. `duration=` says how many seconds of it
instead, or `frames=` how many frames, and a sketch that does not say how
long it runs needs one of them; `fps=` says how many a second, `time`
where on the sketch's clock the first stands, and `progress_callback=` is a
function called after each with how many are written and of how many. The
command has the same words as flags, on a terminal shows the count
while it writes, and says on standard error what the file came to: its
pixels, its length, its frames and its bytes. What the name ends in says the kind of file:

| Name | Coding | Where the sketch is clear |
| --- | --- | --- |
| `.mp4` | H.264; an even number of pixels each way | black |
| `.mov` | ProRes 4444, large, for editing | kept |
| `.webm` | VP9, written by the program `ffmpeg` | kept |
| `.webp` | an animated WebP, at most 90 frames a second; nothing to install | kept |
| `.gif` | 256 colours for the whole clip, at most 50 frames a second, written by `ffmpeg` | kept as seen or not |

**A clip to share.** A name that ends in `.webp` or `.gif` is a clip: it is
shown where a picture is, starts by itself and loops for ever. Nothing more
has to be said:

```sh
python -m sigil render flipbook_fire.py -o fire.webp
python -m sigil render flipbook_fire.py -o fire.webp --width 480 --max-size 2MB
```

A clip has less than the sketch does, so that it is small. Unless told, it is at
most 640 pixels wide; it has at most 30 frames a second, of a sketch that runs
at 60 every second one, and the sketch still runs through them all; and of a
sketch that does not say how long it runs it has the first 4 seconds.
`width=`, or `pixel_ratio=1` for the sketch's own size, `fps=`, at which the
sketch then runs, and `duration=` say otherwise.

A `.webp` has every colour, soft edges where the sketch is clear, and is
mostly the smaller of the two, by twice and more with flat colour and type.
Where a fine grain or line moves over a still ground the `.gif` can be the
smaller, so try the other where one comes out large. A `.gif` is taken
everywhere. Four words make either smaller, the same as flags of the command:

| Word | What it says |
| --- | --- |
| `width=480` | how many pixels wide it is, with the sketch's own shape. The sketch is drawn at that size, so nothing is blurred. It is said of every kind of video, in place of `pixel_ratio`. A part of a row at the bottom is left out, and in an `.mp4`, which takes an even width, the row that would make its height odd |
| `max_size="2MB"` | how large the file may be, in bytes or with a unit: `KB`, `MB` and `GB` are thousands, `KiB`, `MiB` and `GiB` are of 1024 |
| `region=(40, 124, 1360, 800)` | the part of the sketch to write; `width` is then how wide the part is |
| `quality=0.5` | how good it is, from 0, the smallest file, to 1; 0.75 where nothing is said. At 1 a `.webp` keeps every pixel |

A clip that would be larger than `max_size` gives up quality first, down to
0.3, then frames, down to 10 a second, then pixels, down to a quarter of its
width, also where `width` was said; and once it is small enough it is given
back as much quality as fits. It is as long as before. Each step codes the clip
again, which can take several times as long as drawing it: the command counts
the attempts, and `attempt_callback=` is a function called with each.
`render_video` answers with what was written, a `sigil.video.Written`:

```python
clip = sigil.render_video("sketches/flipbook_fire.py", "fire.webp", max_size="2MB")
clip.width, clip.height, clip.fps, clip.frames, clip.quality, clip.bytes
```

Where all of that is not enough it is a `ValueError` that says how small the
clip came to be, and there is no file. What takes the bytes is what changes: a
ground that stands still costs nothing after the first frame, and a grain or
a light that moves over all of it costs a whole picture each time.
`--frames 1` makes a `.webp` or a `.gif` a still, of a clip's size.

The frames of a `.gif`, and of a `.webp` with a `max_size`, are kept on the disk
beside it until it is made, four bytes a pixel: 24 seconds at 640 by 448 are 0.8
GB, and at 2400 by 1680 they are 11.6 GB. A clip whose frames would take more
than half of what is free is refused before the sketch runs.

A colour other than black is one the sketch draws, as its outermost
element's `background` or with `canvas.clear(color)`. A size, a rate or a path that cannot serve, and a missing
`ffmpeg`, are refused before the sketch runs. Where the machine has a
graphics device every frame is drawn on it unless the target is `cpu`, and
in an `.mp4` or a `.mov` on a Mac goes from there into the file without
being read back.

Describing a frame makes many short-lived objects, and Python's garbage
collector would stop in the middle of one to walk them and find nothing.
So while any session runs, the collector's first threshold, how many
objects are made between its small collections, is raised for the whole
process, and it is put back when the last session finishes, unless
something else has set it since. The collector still runs.
`sigil.Session(sketch, fewer_collections=False)` leaves it alone. A program
that makes sessions of its own calls `session.finish()` on each, or lets go
of it and of its frames, since a `ComposedFrame` holds the session it came from.

## Testing a sketch: `sigil.testing`

`sigil.testing.mount` runs a component for as long as a `with` block lasts, as a
window would run it, and answers a page to look at it by. The test is a plain
function that `pytest` finds:

```python
from sigil import Frame, use_frame
from sigil.elements import Element, box, text
from sigil.signals import signal
from sigil.testing import mount

def counter() -> Element:
    beats = signal(0)

    @use_frame(time_step=0.5)
    def beat(frame: Frame):
        beats.set(beats.peek() + 1)

    return box(text(beats, " beats"), padding=20)

def test_a_counter_beats_twice_a_second():
    with mount(counter) as page:
        reading = page.find("0 beats")
        page.advance(seconds=2)
        assert page.find("4 beats") is reading
        reading.translate_x = 100
        assert reading.contains_point(125, 25)
        assert page.advance() == 1
```

What is mounted is a function that takes nothing and returns an element, under
`@sketch` or not. One that takes something is called in a function written
there, `mount(lambda: dial(level))`, and so is one that answers a body,
`mount(lambda: scene(arm()))`. A sketch is read from its file with
`mount(sigil.load("sketches/clock.py"))`, and a class under `@sketch` is mounted
as it is. `size=`, `fps=` and `pixel_ratio=` stand in place of the sketch's own.

Load a sketch in each `mount`. What stands at the top of a file, such as a signal
beside the component, is made as the file is read and is not the component's to end.
A sketch loaded once, in a variable or a fixture that tests share, goes on in the
second test with what the first left there; one loaded again begins anew.

| When | What runs |
| --- | --- |
| as the block begins | the body, once; the functions under `@use_frame`, with a `delta` of 0, but for those with a `time_step`, since no step has passed; the first picture, at 0 seconds |
| between two calls of the page | nothing: the clock stands, however long the test takes |
| `page.advance()` | one whole frame, `1 / fps` seconds on: the steps, the frame functions, rows that come and go, and a picture where it would show anything new |
| `page.advance(10)`, `page.advance(seconds=2)` | as many whole frames one after another; seconds that come to no whole number of frames end in a shorter one |
| `page.click(thing)`, `page.pointer(x, y)`, `page.wheel(0, 40)`, `page.key("a")` | nothing yet: the next frame has it, and calls the handlers first |
| as the block ends, also where it raised | the cleanups, once; nothing is followed any longer, what the component held, such as an open video, is let go, and the page answers nothing more |

**`page.find("0 beats")` answers the thing itself**, the one the body made. A test
assigns to it and asks where it is as the component does: its `shape`, `place`,
`intersects`, `elements_from_point`. In a sketch that is a class the elements are
values, which `draw` makes anew for every frame, so there is no thing to assign to:
what is found is the `Placed` of the element, which says where it stands, by its
`place` and its `origin`, and an editor offers no more.
To change what is seen there, change what the class reads.

- **By the words it shows**: all that a text shows, a line break and a run of
  spaces counted as one space, or a pattern found somewhere in it,
  `page.find(re.compile("beats"))`. Words are found where they are displayed, as
  they are written and not as a `text_transform` sets them. A bare string is no
  thing, and is answered as the one it is in.
- **By a selector**, as a rule of a stylesheet has it, where the words change or
  there are none: `page.find(selector=".reading")`. The things of a scene go by
  the function that makes them, `page.find(selector="cuboid")`.
- **By its key**, `page.find(key="ball")`, a body's too, as it was given: what has
  `key=1` is found by `1` and not by `"1"`. Given together, all hold.

`find` raises for none, and for more than one, and shows what stands with those
it found marked. `find_all` answers every one, in the order they stand, or an
empty list. `page.children(thing)` is what stands in an element, a scene or a group
now, in order, with the rows of a list in place of the list:
`page.children(page.find(selector="scene"))[0]` is the first body.
`page.words(thing)` is the words one shows now, where it was found by something
else: `page.words(page.find(selector=".reading")) == "4 beats"`; of what holds
several texts, the words of each in turn. `page.outline()` is what stands, as text,
to print or to compare. What is on its way out, by its `transition` to its
`ending_style`, is in none of these: `page.leaving()` is a list of it until it has gone.

What a signal brings to a thing that stands is found as soon as it is written. A
new row of a list comes with the next frame, as it does in a window.

**What came of it.** `page.advance()` answers how many of its frames had a
picture, so `page.advance(10) == 0` says that all stands still. `page.image()` is
the last picture as pixels. `page.counts` is the work done for the elements so
far, of which `arranged` is how many times they were laid out, and
`page.counts - before` is the work since. `page.warnings` lists every warning
raised since the component was mounted, whoever raised it, so the test's own and
those of another component mounted meanwhile are in it too, and each is shown as it
would have been. An error in the component is raised by the call that led to it,
and the next frame goes on, as a window does. `page.time` is the seconds on the sketch's clock.

`page.pointer(x, y, pressed=True)` holds the pointer down at a point until
`pressed=False` lets it go, and `inside=False` has it leave the frame. It goes
the way a window's own goes, and a component reads it as `frame.pointer`:

```python
from sigil import Frame, use_frame
from sigil.elements import Element, box, rule
from sigil.signals import signal
from sigil.testing import mount

def key() -> Element:
    is_down = signal(False)
    cap = box(classes=["cap", {"down": is_down}], width=60, height=60)

    @use_frame
    def press(frame: Frame):
        is_down.set(frame.pointer.pressed and cap.contains_point(frame.pointer.x, frame.pointer.y))

    return box(cap, stylesheet=[rule(".cap", background="#101820"), rule(".down", background="#e4002b")])

def test_a_key_is_down_while_it_is_held():
    with mount(key) as page:
        for x, held, found in ((30, True, 1), (90, True, 0), (30, True, 1), (30, False, 0)):
            page.pointer(x, 30, held)
            page.advance()
            assert len(page.find_all(selector=".cap.down")) == found
```

**A handler is tested by what it does to the page.** `page.click(thing)` presses
and lets go in the middle of a thing, where whatever is seen there hears it, and
`page.click(x, y)` at a point:

```python
from sigil.elements import Element, box, text
from sigil.signals import signal
from sigil.testing import mount

def counter() -> Element:
    count = signal(0)
    return box(text(count, " clicks"), padding=12, on_click=lambda: count.set(count() + 1))

def test_a_click_counts_one_up():
    with mount(counter) as page:
        button = page.find("0 clicks")
        page.click(button)
        page.advance()
        assert page.find("1 clicks") is button
```

A thing that is not met in its middle, since it is cut off or another shape, is
refused with what is there instead: click at a point of it. `page.pointer(x, y)` moves,
`page.wheel(0, 40)` turns the wheel where the pointer is, and `button=2` with
either `pointer` or `click` is the second button. All of them wait for
`page.advance()`.

A picture is drawn as in a window, on the graphics device where the machine has
one. `target="cpu"` has the same pixels on every machine, for a test that
compares them, and refuses what only a device draws. Two things are not as in a
window, so that a test does not depend on the machine or on what else is running:
a `Video` shows the frame of its time in every picture, which waits for that as a
still does, and what another program publishes does not reach a `Guest`.

The module is named as NumPy's is. `find`, by words before anything else, is
Testing Library's order, where a query by a selector is not to be had; its
`find` waits for what is to come, and this one does not, since nothing comes
until the clock is moved. `advance` is `advanceFrames` of React Three Fiber's test
renderer, and here every frame is a whole one.

## Live: `sigil.live`, `sigil.prompt`

`python -m sigil watch SKETCH` shows a sketch and reads
it again when its file, or a file it imports from beside itself, is
saved. Typed at a terminal it opens a window, where the program for one is
found; everywhere else it serves the sketch at an address for a browser, which it
prints. *Where a sketch is shown*, below, has the ways to say which. Saving does not start the sketch again: the running instance
keeps its data and its clock and takes the new code, and `setup` does
not run. Every class the file defines is changed in place, so instances
of the file's helper classes take their new methods too and stay
instances of the class the file names. Only a restart (the preview's
button, `restart()` at the prompt) runs `finish`, makes a new instance
and runs `setup`. A file that fails to load, or a new version that raises
in `update` or `draw`, or in a function's body or a drawing (a panic in
native code among what it raises), leaves the last code that worked running,
with the error under the frame until a version that draws is saved; time carries on across reloads. The files beside
the sketch are watched meanwhile, one that itself could not be read too, so mending that file is enough. Only
an interrupt or an exit stops the loop. Frames are due a period of `fps`
apart, so a frame that ends late shortens the wait for the next rather
than putting every later one back.

**A sketch that is heavier than the graphics device keeps up with is shown at the
pace of the device.** The device is given a frame only once it is done with the one before
the last, so it has two at most, one that it draws and one that it goes on with. Such a sketch
shows fewer frames a second than its `fps`. What waits to be drawn takes no more memory
the longer it runs, and an interrupt waits for those two frames and no more. The clock goes
on by the time that passed, so what moves is where it is due and is seen in fewer places on
its way; only where a frame takes longer than `sigil.live.CATCH_UP` does it move slower.
All of this holds as well while its frames are refused, for what such a frame
shows before the refusal is drawn all the same.
A sketch whose frames are done within their time waits for none of them. A lower
`--pixel-ratio` has fewer pixels to draw, and so more frames a second.

**A watched sketch is drawn at the size it is shown.** A sheet of 1440 by 8190 units at a
`pixel_ratio` of 2 is 2880 by 16380 pixels, and fitted in a window it is some thousand high. So
whoever shows it, the window or the preview's page, tells how many of the screen's pixels a unit takes there,
`Live.look(0.12)`, and the whole sketch is composed and drawn with that many until it is told
another number. The body does not run again for it. The new picture is of a frame like any other, though,
so the functions under `@use_frame` are called in it, with a `frame.delta` of 0 while the clock stands still, as they
are for a move of the pointer: what moves goes by the delta and not by how often it is called. Zooming in, which the window does, has the frame made finer, up to
the sketch's own `pixel_ratio`; past that the picture is enlarged. However small it is shown,
its longer side has 256 pixels at least, or what its own `pixel_ratio` gives where that is fewer.

A sheet that the graphics device refuses at the size it is shown keeps the last picture on show, with
what was refused in `Live.error`, until it is shown smaller. A save meanwhile is drawn as large as that picture
was, so the edit is seen all the same; only a version that cannot be drawn so either is given up.

A frame has the sketch's own `pixel_ratio` all the same where

- it is a still, a clip or a video, whatever is watched meanwhile;
- `--pixel-ratio` is said, which then holds at every size;
- the frames are written with `--out` or published for other programs with `--syphon`, under a name or none,
  which are given the whole picture, and so is `save(path)` at the prompt;
- the sketch reads the frame before with `previous()`, in anything it shows. A history is of one
  size, and at another it would begin anew.

What a drawing means in pixels and not in units looks otherwise when there are fewer of
them: a hairline, a grain and a screen of fine dots are coarser or fainter on a fitted sheet than in the
still. At the sketch's own size, which Ctrl+1 or Cmd+1 shows in the window, they are as in the still.

**In a sketch that is a function a save changes what was edited, and nothing
else; a restart begins everything over.** What becomes of a save goes by what was
edited:

- *Code that runs later*, a function under `@use_frame` or given to `effect`,
  `on_mount` or `on_cleanup`, a drawing, a function given for a declaration such as
  `background`, the function
  of a computed, or something at the top of the file that only those use, is put in the place of the code that runs. The body is not run
  again: every variable, signal and thing goes on as it is, what is drawn is
  drawn anew, a computed is worked out again, and what `functools.cache` kept of a
  function that answers otherwise now is let go of. A function that no longer reads
  a variable of the body is one of these edits. One that now reads a variable of
  the body that it did not is not: the run there was kept nothing for it to read,
  so the body runs again.
- *What the body ran*, a line of its own or of a component, a function it
  called, or a name at the top of the file that it read, such as the stylesheet
  it gave or a table that `@kind` puts functions in, has the body run again, with the clock going on, so that the edit
  shows. Things are made anew then, and what was assigned to them is not, so they
  start as the body has them. A signal
  takes up the value it had, and so does a plain variable that a later function
  holds, by its name, as a default argument or bound with `partial`, and a name at
  the top of the file. The rows of a list are run for the list as it had become,
  and each goes on with what it had. The steps of a `time_step` are counted on.

**Where the body runs again, the page it shows stays the one it is.** What the new run
answered is matched with what is shown, in the order it stands in or by its `key`, as the
rows of a list are, and only what is another is laid out and painted. The time, the pointer and the
keys go on, and so does what the graphics device keeps from frame to frame. What follows from it:

- A thing with a `transition` moves to the value that a save gave it, as it does to
  one it is assigned, and one that was on its way goes on. What is as it was does not come in again:
  a `starting_style` plays for what the save put on the page.
- What was on its way out, by an `ending_style`, is gone at once, and so is what the save took off the
  page: the run that it was of, and whatever moved it, has ended.
- What follows a live value of the body is painted once more, since that is another value by then, and so is
  what shows a function or an object of a class of the sketch's own files.
- A composition that reads the frame before with `previous()` begins as at first, with nothing before it.
- The first frame waits for the videos in it, as the first of all does.

Where the settings in `@sketch(...)` were edited together with the body, the page is made anew, with what the
device keeps of it, and so is the live value that `use_time()` answers. The clock goes on all the same, and so do the
pointer, the keys and the values handed on. A function under another name or declared at a prompt begins with
no value handed on, on the clock there is; and at a restart, and where another file is opened, that begins at zero too.

What was one object before a save is one after it, in the list a frame function goes
through, in a signal, in the rows that show it and wherever else it is held; and a row whose item
is an object goes on as one whose item is a name does. What a component built up
belongs to the call of it: another put before that, or one taken out, changes nothing
for the others. Those that one call in a loop makes are known by their order, and one
whose call was moved into another function begins anew.

`python -m sigil watch sketches/lists/inner_tower.py` is a list to try both on.

**A file beside the sketch that nobody edited is not run again.** A save of one file runs
that file, every file that imports it, directly or through others, and the sketch's
own. Any other goes on as the module it was, with its constants and with what
`functools.cache` keeps in it, so what is slow to work out is kept over a save by standing in a file of its own. The
picture is the one that the sketch would have were it opened then, so a file is run again as well where that could not
be told:

- something at the top of it is no longer what it was as the file had run, such as a table that the body
  puts things in, a counter or a name that was given another value; or the edited file says that it alters
  something there;
- it reads from elsewhere: a file it opens, or names in a text; the clock; the
  modules `os`, `io`, `pathlib`, `time`, `threading`, `subprocess`, `socket`, `urllib` and those like them; or a module it
  finds by a name made at run time, or takes from `sys.modules`;
- it says `global`, has all the names of another file by `import *`, or imports a file only in a branch that was not taken;
- something it holds cannot be looked into, such as an open file, an `itertools.count`, a
  generator of numpy's or the answers of an `lru_cache` that has a size.

All of them are run where any calls a `seed`, asks a class for its `__subclasses__` or calls a `register` of
something; where a font was registered since, or a picture, a solid or a video that `io.image`, `solids.read` or
`Video` read is another in its file; and at an edit of a file that has a setting of another package be otherwise,
such as `decimal.getcontext().prec = 3`, or registers a font.

What a cached function answered stays where nobody can have altered it: a number, a text, a
picture, or a tuple or a frozen dataclass of those. A list, a dictionary, a `Path` or any other
object is worked out anew at each save, and so is what has something in it, or was asked with
something, of a file that is run again. All that a function answered is, where a function of any of the
files alters what that one goes by, `STATE["scale"] = 3`, since it may have been so for a time only. So have a function that is slow answer with a tuple. A
function that never answers anything is called again too.

A restart, and `render`, `plates` and all else that opens a sketch, runs every file. A sketch that is a class has
the files beside it go on likewise.

**A variable begins anew where the statement that begins it was edited.** With
`count = signal(0)` saved as `count = signal(10)` it is 10, and everything else is
as it was. Statements in the body that fill or change it count too, with the loop
they stand in: `dots.append(...)`, `dots[0].x = 5`, `dot.x = 5` in a loop over the
dots, and `scatter(dots, 9)`, a line that is a call of a function which does so, with
what that function says; a line that only reads it does not. A decorator that puts a
function in a table counts as such a call, and what the function says with it. So does
whatever those statements read: with `names = signal(START)` an edited `START` begins
the names anew. So does an edited `__init__` or field what the class made. A parameter begins with what its call gives
for it, and with its default where that gives nothing. A variable that holds a thing the
body made, a maker such as a `Graphics`, or what is open until it is closed, such
as a file, always has what the new run gave it. A `Feed` is made anew too, and takes over the line
of the one before with what had arrived, as *Messages from outside* tells. A lock and a
`queue.Queue` are the ones they were, since a thread may be waiting on them.

The version before goes on until the new one has drawn a frame, and its cleanups
run then, once, after the new body has. A new version that raises, in a row or in
its first frame, with values it was given begins anew without them, which is
reported. Only one that fails then too, or is not read, or fails in its body,
is given up: its cleanups run, and the one before it goes on, showing what it showed. After
one that failed in its body the page was never another. After one that failed in its first frame, which had
the page by then, the page is put back as it was, but for what was under way: a `transition` has
arrived, and what was on its way out is gone. Code that was put in
place and fails in its first frame is put back. Either way what the failed version did to
the variables, signals, things and lists that the one before it holds, and to what the files beside
the sketch have at their tops, is put back
with it, so that goes on as if nothing had been saved. A function under another name is
another sketch and begins from its start, and so does one declared at a prompt.

A restart ends the running one, runs the file again from its top as it was last
taken, and starts the clock at zero.

Such a sketch has its functions under `@use_frame` called in every frame, and a
frame in which nothing it shows is another is not drawn: `Live.step` answers
`None`, and the last picture stands. `Live.touch()` has the next one drawn
whatever it shows. A sketch that is a class may draw anything, so each of its
frames is drawn.

`python -m sigil repl [SKETCH]` does the same with a prompt in the
terminal. Statements run between frames, inside the sketch's own
namespace, so changing a name the sketch reads, or the running instance,
shows in the next frame, and declaring a new sketch runs it in its
place. The prompt also knows `self` (the running instance, as its own
methods name it), `session`,
`seek(t)`, `pause()`, `play()`, `restart()` and `save(path)`, which
writes the frame on show as a PNG at the sketch's own size. With no sketch it starts from an empty
one. `save_sketch(name)` keeps the sketch in the sketchbook and
`open_sketch(name)` runs a kept sketch or a sketch file in its place.

### Where a sketch is shown

The window is a program apart, `sigil-window`, built from `hosts/window`; the
package does without it. `watch` looks for it in this order:

1. what `SIGIL_WINDOW` names, a path or a name on the `PATH`. Nothing else is
   looked for then, and set to nothing it says that there is to be no window;
2. the one this source tree built, at `hosts/window/target/release`;
3. `sigil-window` on the `PATH`.

It opens for a person who typed the command: input, output and errors are all the
terminal's, and the command is a job of its own there, as each line typed at a
shell is, or was started by the `uv run` that is. So a line of a script opens none, though the script is run at a
terminal, and neither does anything piped, captured or started by another program, nor a
program that calls `sigil.cli.main` itself. A script that ends with `exec` on the command puts
the command in its own place, and that counts as typed. Nor does one open by itself where nobody at the terminal
would see it: on Linux with neither `DISPLAY` nor `WAYLAND_DISPLAY` set, and on a Mac or
Windows in a session from another machine, which `SSH_CONNECTION` tells.
A window is also not opened where something is said of the preview or of when to stop: `--open`, `--port`,
`--no-preview`, `--duration` or `--until-eof`. `--window` asks for
one wherever the command is run, and is refused where no program is found;
`--no-window` has the preview and no window. `open` and `repl` never open one.

`watch` then becomes the window program, which runs the sketch with this same
Python, and `--out`, `--syphon`, `--target`, `--pixel-ratio` and `--duration` are handed on to it.
Closing the window or interrupting the command ends both. Where a window would have opened
and no program is found, or the one that is found or named cannot be run, the sketch is served at its address
and one line after that says how to get a window, or what was wrong; with `--window` it is refused instead. A
program that runs and then fails to open a window takes the command with it, and
`--no-window` is the way round it. `python -m sigil info` says which program is found.

A host is anything with `show(drawn, status)`, `events()` and `closed`.
It is shown each frame as a `Drawn` and takes from it what it shows: a
host that shows textures takes `drawn.texture`, a host that shows pixels
asks for `drawn.image()`, and a frame nobody asks the pixels of is never
read back from the device. Among what `events()` answers, `{"type": "view", "pixel_ratio": 0.25}`
says that a unit of the sketch is shown with a quarter of a pixel of the screen, as `Live.look` takes it. The
status says as `pixel_ratio` what the frame was drawn with, and as `finest_pixel_ratio` the most it would be. The
hosts are `sigil.host.preview.Preview` (a
local web page), `sigil.host.file.File` (the latest frame as a PNG,
rewritten in place) and, on a Mac, `sigil.host.syphon.Syphon`, which
offers each frame as the texture it is to every program on the machine
that reads Syphon: `watch SKETCH --syphon [NAME]` adds it, under `NAME`
or else the sketch's name, and the status every other host is shown then
carries `syphon`, the publication's identity, for a viewer that would
sooner read the texture than ask for pixels. The preview reads a frame back only while something
is asking it for pixels, and encodes it apart from the sketch, which goes on drawing meanwhile. Its server answers any program that asks as its
page does: a frame as a PNG or as raw pixels, or its number and size
alone, and input posted back. `sigil-window`,
the program built from `hosts/window`, is such a program, and shows a
sketch in a window of its own, reading its frames as textures where the
sketch publishes them and the window can read them. `watch --until-eof` stops when its
standard input ends, which is how a program that started it takes it
along when it goes, however it goes. With a `--port` that such a program chose, `watch` does not say
the address, which the program knows. The sketch leaves by itself where it can.
One that is still being read, or is in a frame that takes long, is ended after a
second by a small process that is started beside it to keep watch and that
goes when it does.

## The sketchbook: `sigil.sketchbook`

The sketchbook is a folder of sketches kept by name, one folder a sketch:
`NAME/NAME.py`, the modules it imports from beside itself, and
`NAME/NAME.png`, a still of it. It is the folder `SIGIL_SKETCHBOOK` names,
or else `sigil/sketches` under `XDG_DATA_HOME` (`~/.local/share` when
unset). A kept sketch is an ordinary file, edited in place.

```python
sketchbook.new("orbit")                      # a starter sketch; gives its file
sketchbook.new()                             # the same, named for today: sketch_251231a, then b
sketchbook.save("drafts/plaque.py")          # a copy of a file, under its own name
sketchbook.save("drafts/plaque.py", "plaque-2", replace=True)
sketchbook.keep("dot", source)               # text made on the fly, as a sketch
[entry.name for entry in sketchbook.entries()]

sigil.load("orbit")                          # a kept name, wherever a file goes
sigil.render("orbit", time=2.0)
```

- `sigil.sketchbook.save(script, name=None, replace=False)` copies a
  sketch file and the modules it imports from beside itself. Other files
  the sketch reads (images, data) are not found and are copied by hand.
- `sigil.sketchbook.keep(name, source, beside=None, replace=False)` keeps
  text. Both run the sketch once to see that it declares one; neither
  needs the page engine or a device, and a sketch whose still cannot be
  drawn is kept without one.
- A kept name is not written over unless `replace` is true; replacing
  leaves the other files of its folder as they were.
- `sigil.sketchbook.find(target)` is the rule every loader follows: a
  file, then a folder holding a file of its own name, then a kept name.
  `sigil.sketchbook.entries()` lists what is kept without running any of
  it, each entry with the first line of its file's docstring as its
  `summary`, and `sigil.sketchbook.directory()` says where.

At a prompt, `save_sketch(name)` keeps the text of the file the sketch
was read from, if it was read from one, followed by the statements typed
that declared something: imports, functions, classes and assignments to
plain names. Statements that drove the session (`seek(2)`,
`self.count = 0`) are left out. A sketch started at an empty prompt
is kept with the imports of the starting names its statements read. With
no name, `save_sketch()` keeps under the name the sketch was opened by or
last kept under.

## Plates: `sigil.plates`

A plate is a sketch's still kept beside it: a `.txt` transcript of the
frame and a `.png` of its pixels.

```sh
python -m sigil plates sketches --dir plates            # check
python -m sigil plates sketches --dir plates --update   # record
```

A sketch that has no plate is reported `missing`, and the check fails,
until `--update` records one; `--update` also replaces a plate that
differs. A frame the reference rasteriser can draw is compared exactly.
A frame that needs a device is compared within `sigil.plates.TOLERANCE`,
its transcript exactly, and is skipped on a machine with no device. How many
lines the program of a `shader` has stands in the transcript and is not
compared: a comment in one changes no picture, and what does is seen in the pixels.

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

## The command line

`python -m sigil --help` says where to begin, and `python -m sigil COMMAND --help` what
a command does, what each of its options means and how it is typed, with examples. In
short:

```
python -m sigil render SKETCH [-o OUT] [--time T] [--pixel-ratio R]      a still, a video or a clip as OUT ends
                              [--region X,Y,WIDTH,HEIGHT|SELECTOR] [--target auto|cpu|device]
                              [--frames N] [--fps F]
                              [--duration S] [--width W] [--quality Q] [--max-size SIZE]      of a video or a clip
python -m sigil render SKETCH --transcript [--time T] [--fps F]          the frame as text
python -m sigil watch  SKETCH [--window | --no-window] [--port P] [--no-preview] [--open] [--out FILE] [--syphon [NAME]]
                              [--target T] [--pixel-ratio R] [--duration N] [--until-eof]
python -m sigil repl  [SKETCH] and what watch takes, but for --window and --until-eof; or with no SKETCH [--size WxH] as well
python -m sigil open   SKETCH and what watch takes, but for --window, --no-preview and --open      the preview, opened in the browser
python -m sigil new   [NAME] [--size WxH] [--replace]
python -m sigil save   SKETCH [NAME] [--replace]
python -m sigil list
python -m sigil plates PATHS... [--dir DIR] [--update]
python -m sigil info
```

`render` writes a still, with `--frames` that many numbered ones, and where
`OUT` ends in `.mp4`, `.mov` or `.webm` a video, or in `.webp` or `.gif` a
clip to share. With `--region` it writes that part of the sketch alone.
`--transcript` prints the whole frame as text and draws nothing, so beside it only
`--time` and `--fps` are taken. Of a video or
a clip it says on standard error what it came to: its pixels, its length, its
frames, its quality and its bytes. `SKETCH` is a file, a folder holding a file
of its own name, or the name of a sketch the sketchbook keeps. `new` with no
name makes one from today's date, and `list` gives each sketch's name, when it
last changed and the first line of its docstring. A mistake in a sketch is printed by
the sketch's own lines, and the command answers 2.

`info` says what the machine has for a sketch, a line for each, and answers 0 whatever
is missing: the graphics device, the page engine and the file it is in, Syphon with what
is published now, the window program, Pillow, NumPy, FFmpeg with what it writes and reads
on this system, the fonts that the tests name where the package runs from its source, and
the sketchbook. What is not there it says with what is lost by it and, where one
command mends that, the command.

## Known limits

- An element that states nothing but children, a key and classes, and one that is a
  bare text, notes no line where it is a value, in a class or in what a signal
  holds: what is wrong with it is told by the line of the nearest element round it
  that states something, or by none. A test should assert that `Tree.render(box(
  Element(kind)))`, where the kind's `depends` raises, names the line. Until then
  the message names the element.
- An `error_boundary` does not take what the `measure` of a kind of your own raises, nor
  the `arrange` of a layout: the picture stays the last that was right and it is reported, as with no
  boundary. A `measure` was meant to be of the part its element is in; an
  `arrange` is of the whole page. A test should assert that beside a part with an
  element whose `measure` raises everything else goes on moving, with the
  fallback in the part's place. Until then have `measure` answer a size whatever it is given.
- With no `error_boundary` round it, what fails holds the picture for as long as it fails where it is a
  drawing or a function under `@use_frame`, and for one frame alone where it is a computed, an
  effect or a handler: it is told of once, and what moves beside it goes on with
  the part as it last was. The first was meant of all of them. A test should assert that a `text` of
  a computed that raises and a `canvas` whose function raises hold a box that turns beside them for as many
  frames as one another. Until then put what may fail in a boundary, under which all of them are alike.
- An `error_boundary` round `image(tree)`, where the `Tree` was made outside it, does not take what
  fails in that tree in a frame in which nothing else is another: the error is reported once, no
  fallback is shown, and the picture goes on as it was. It was meant to be of the part it is shown in.
  A test should assert that the fallback stands where a computed in such a tree begins
  to raise. Until then make the tree in the component that is given to the boundary.
- `try_again` makes the part anew and leaves a computed that was made outside of it as it is: one that failed
  for a reason that is no signal, a file that was missing or a line that was down, keeps its error, is not
  run again, and the fallback is there at once. It was meant to be tried as well. A test should assert that a
  computed of the body that raised until a plain variable was set is right after one `try_again`. Until
  then make it in the part, or have it read a signal that the button writes.
- A thing that `functools.cache` or a dictionary keeps past the row it was made in is shown again when its row
  is back, and the functions under `@use_frame` that its component gave are no longer called, with no word of
  it: `each(names, cache(lamp))` has a lamp that counts stand still from its second time on. It was meant to be refused, with
  the advice to hold what is dear in a signal or a computed. A test should assert that such a row
  is left out with a message that names the component. Until then keep what a thing is made of, and not the thing.
- In a scene a body in a new row whose `position` follows a computed that raises is left
  out alone, but is reported once and no more, and the functions of that row are called all the
  same. It was meant to be told of for as long as it is left out, as on a page. A test should
  assert that ten frames later the status of the host names the row still.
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
- A rule for `:hover` or `:active` matches nothing in a sketch that is a class,
  whose elements are values and hear nothing, and nothing is said. It was meant to be
  refused there with what to write. A test should assert that the first picture of a
  class whose `draw` returns `box(stylesheet=[rule(".a:hover", opacity=0)])` is refused
  with the advice to write the sketch as a function. Until then ask
  `self.context.tree.hit_test` in `update` and give the element a class.
- What is under the pointer is looked for among all the elements of the page, one
  after another, at each event and, once a sketch has an `on_pointer_enter`, an
  `on_pointer_leave` or a `:hover`, again after every picture while the pointer
  rests, though nothing moved near it. Each element there is costs time in that, and
  with thousands of them a frame may not have it. It was meant to be a walk in Rust that
  passes over what the pointer is nowhere near, and to be left out after a
  picture in which nothing was placed anew. A test should assert that of ten thousand
  boxes in a page where one other box moves, only those near a resting pointer are
  asked. Until then draw what is many in one `canvas`, or put
  it in a box with `overflow="hidden"`, whose content is asked only while the pointer
  is over that; `pointer_events="none"` spares nothing here. The bodies of a scene are
  walked in Rust.
- `pointer_events` that a signal changes under a pointer that rests is not seen until
  the next picture or the next event, since nothing that is painted changed. The thing
  was meant to be left, or come over, in the next frame. A test should assert that
  `passes.set("none")` on a thing under a resting pointer calls its
  `on_pointer_leave` in that frame.
- Two clicks are a double one by the sketch's clock, so while that is paused any
  two at one place are. They were meant to be told by the time of the wall. A
  test should assert that two clicks a second of the wall apart on a paused
  sketch call `on_double_click` of nothing.
- In the live preview a key that changes what it types while it is held stays down. The page sends the name of
  the key as it goes down and as it comes up, so `Shift`, `A`, `Shift` let go and then `a` let go leave
  `"A"` in `frame.keys.held` until the sketch is started again, and `A` is not heard any more. It was meant to
  come up by the name it went down by, as in the window. A test should assert that after those
  four on one key of the board nothing is held. Until then ask for both names, or use the window.
- A save begins anew what a component was given where the component is reached through a module that was taken out of its
  package. With `from parts import tower` and `tower.tower(board)`, another colour in `parts/tower.py` begins the `board` of the
  body again, and where it is `from parts.tower import tower` and `tower(board)` it goes on. It was meant to go on both ways, since
  nothing that begins it was edited. A test should assert that a list that a frame function appends to, given to a component by
  the first way, is no shorter after such a save. Until then import a component by its own name.
- What the body puts in a list, a table or an array at the top of a file goes on as it was after a save that edited what it puts
  there. With `INKS = []` at the top, of the sketch's file or of one beside it, a body that says `INKS[:] = ["red"]` and a
  drawing that goes through `INKS`, `"blue"` in place of `"red"` leaves the picture red. It was meant to
  begin anew, as a variable of the body does where a statement that fills it is edited or reads what is: only the
  statements at the top of a file are looked at for a name there, and those of the body are not. A test should assert that the
  picture is that of a sketch opened then, for a list, a dictionary and an array, in the file itself and in one beside it, and where the
  body puts a name there that was edited in another file. Until then have the body make the list and hand it on, or restart.
- Shown live on the graphics device, a page that was put back after a version failed in its first frame, or that a save was
  made over, may have a pixel that is one step of 255 off in a channel from what it was or what a sketch opened then shows. Its
  transcript is the same, and so are its pixels on the CPU and painted as vectors on the device: what is another is which
  parts are shown from textures. It was meant to be the same to the pixel. A test should assert that of a page with a
  blurred part under an `opacity` and a turned one, shown live for a second before the version that fails.
- An object of the body begins anew after a save of something else where one of its methods answers a computed that is shown: of
  `record = Record()` and `text(record.shown(), color=INK)` another `INK` begins the `record` again, and where the text is
  `text(computed(lambda: record.seen()), color=INK)` it goes on. It was meant to go on, since the line only reads it. A test
  should assert that a signal which `record` holds has the value it had after such a save. Until then make the computed in
  the body.
- The colours CSS spells with `grey`, `grey` itself, `lightgrey`, `slategrey` and the four like them, are
  refused, where those with `gray` are taken. They were meant to be the same colours. A test should
  assert that `color.rgba("grey")` is `color.rgba("gray")`, and so each of the seven.
- `sigil.physics` reads whatever it is given two numbers at a time. Two rows of three,
  `Points([[1, 2, 3], [4, 5, 6]])`, are three points, and `neighbors` of fifty places in space
  answers pairs that name places past the fiftieth. Rows that are not `(x, y)` were meant to
  be refused. A test should assert that both raise and name the width they were given. Until
  then hand over `places[:, :2]`.
- What is tied is slowed by the step, though no `drag` is given: a speed is worked out anew from where a link leaves a point.
  A `rope` of two points let swing keeps two thirds of its swing after twelve seconds in steps of 1/120, and
  a fifth in steps of 1/30, so a rope or a cloth is heavier in the hand at another `time_step`. It was meant to swing on until a
  `drag` slows it. A test should assert that it comes as high after twelve seconds as at first, at either step, within a tenth.
  Until then choose the `time_step` before the `drag`, and keep it.
- A force of your own that goes by the velocity and turns it gives speed to what it turns, since each step takes the velocity it
  began with for all of itself. A point that sets out at 1 under `lambda positions, velocities: numpy.stack([-velocities[:, 1],
  velocities[:, 0]], 1)` goes at 1.3 after ten times round in steps of 1/120, and at 1.7 in steps of 1/60, and its circle opens. It was
  meant to go round at one speed. A test should assert that it goes at 1 within a hundredth after ten rounds. Until then
  take a smaller `time_step`, or set the length of `points.velocities` again after each step.
- `points.values` holds a name that an `Emitter` gives only once a point was born of it, so in the first frame, where no time has passed,
  `points.values["size"]` is a `KeyError`. It was meant to be an empty array then, one number for each of no points. A test should
  assert that after `points.step(0, emitters=[emitter])` it has a length of 0. Until then call `points.emit(emitter, 0)` as the points are
  made, which bears none and makes the name known.
- A range of an `Emitter` whose first end is above its second is taken as the numbers between them, so
  `angle=("350deg", "10deg")` throws every way but the narrow one that was meant, over the right. It was meant to be read as the
  short way round, or refused. A test should assert the one or the other. Until then write `("-10deg", "10deg")`.
- `sigil.world.instances` takes a list where it reads one word for all of its places, and a row
  of numbers for one a place where there are as many places. `visible=[True, False]`, and
  `[False, False]` too, shows every one of them, and `scale=(0.3, 1, 0.3)` of three places
  makes each evenly larger or smaller, where the same of two or of four is refused. The one was meant to
  be refused by name and the other never to go by how many places there are. A test should
  assert that a list for `visible` raises, and that a row of three for a `scale` is taken in one
  way at any count. Until then leave out the places that are not to be seen, and give a `scale`
  as a row a place.
- The `shadows` of a light and the `cast_shadow` and `receive_shadow` of a body take any value for yes or no, so
  `spot_light(shadows=[ball])`, which asks for the shadow of one body, has every body cast one and says nothing. It was meant to be
  refused. A test should assert that a list raises a `TypeError` that names the word and says that it is for all alike. Until then
  give each `True` or `False`.
- `sigil.world.parametric` calls its function a little outside of 0 and 1, by a ten thousandth at each edge, to find the way the
  surface faces there, so `math.sqrt(u)` raises Python's own error for a number below 0, and `u ** 1.4` one about a complex number.
  It was meant to keep to 0 and 1, as it says. A test should assert that no `u` and no `v` that the function is given lies
  outside of them. Until then write `max(0, u)`.
- A sketch that is a function is painted in every frame, though nothing in it
  changed, while it shows something that does not say whether it goes on: a
  step of `paint=`, a kind of a sketch's own that is `volatile`, a world, a page
  with a canvas in it, or a `Graphics` the sketch draws on by itself. What such
  a picture shows is right, and it is work for nothing where all stands still.
  A `scene` in the body does say, and a `World` shown in an `image` does not.
  Each was meant to be asked as a shader and a video are. A test should assert
  that `Live.step` answers `None` for the second frame of a body that returns
  `box(image(world))` of a still scene. Until then draw in a `canvas`, which
  knows what it read.
- The function of a `canvas` in a `Tree` made in the body of a sketch that is a function,
  for a shader to read or an `image` to show, is run in every picture that is painted,
  though nothing it reads is another. The picture is right, and it is work for nothing.
  It was meant to be run again only once what it read is another, as one in the sketch's
  own tree is. A test should assert that with `inner = Tree(60, 60)`, which holds a
  `canvas`, and a background of `computed(lambda: shader(PROGRAM, inner, level=time()))`
  the function has run once after six frames. Until then record it in a computed,
  `drawn = computed(record)`, where `record` draws on a `Graphics` of its own and answers
  its `finish()`, and give `canvas(lambda pen: pen.draw(drawn()))`.
- A scene in a sketch that is a function is drawn as it stands when its frame is
  drawn, and not as it stood when that was painted: of `first =
  session.frame(1)` and `second = session.frame(2)`, both rendered after, both
  show the bodies where the second has them. A live host and `Session.run_to` draw
  each frame before the next is painted, and show each as it is. It was meant to be
  as each was. A test should assert that `first.render()` after `second` was
  painted is the picture it is before. Until then render a frame before asking for
  another.
- A body that a panel shows in a scene of its own stays in that scene while the panel is
  on its way out by its `ending_style`: another panel with a scene that is given the
  same body goes without it until the first has gone, and the refusal of it is told once
  and not for as long as that is so. It was meant to go over at once, as a thing of a
  page and a body in a group do. A test should assert that of `when(first, lambda:
  box(scene(ball), classes="fades"))` and `when(second, ...)` with the same body the
  second scene holds it in the frame in which the two turn. Until then let the first
  panel go at once, or make each scene a body of its own.
- A body, a light or a camera made at the top of the file is a value. Where the package reads the file, as `sigil.render("one.py")` and the
  command line do, it is refused at the line that makes it, with what to write. Where Python runs the file by itself, or a test
  makes it, a scene or a group in a sketch that is a function refuses it by printing all its
  fields, with no word of what to write. It was meant to say so, as the other
  refusals do. A test should assert that `scene(BALL)`, with `BALL = sphere(1)`
  above the function, is refused with the advice to call `sphere` in the body.
  `material(...)` made there is taken, and `instances(BALL, ...)` too. A light given to a
  `group` there is refused as no object, and in a function it is taken.
- The `rotation` of a body that was turned by four numbers of another length than 1 is read wrong: after `body.quaternion = (0, 0, 1, 1)`
  it is drawn a quarter turned about z, and `body.rotation.z` answers 2.03 and not 1.57, so that `body.rotation.x += 0.0001` has it jump.
  Four numbers of any length were meant to be one turn, as they are where it is drawn. A test should assert that the `rotation` read is that of
  the same four divided by their length. Until then write them of length 1, as `sigil.world.quaternion` answers them.
- A place, a scale or a turn of a body that is a finite number too large for the
  renderer, such as `ball.position.x = 1e39`, is refused only as the scene is drawn,
  by the line that made the body. It was meant to be refused where it is written. A
  test should assert that the assignment itself raises.
- A camera takes some of what no camera can be: an `orthographic` of 0, below 0, that is no finite number or that is `True`, an
  `orthographic` and a `fov` together, of which the first is used, and a `target` that is its own `position`, which shows nothing. Each
  was meant to be refused where the camera is made, as a `fov` of 0 is. A test should assert that each raises a `ValueError` or a
  `TypeError` that names the word. Until then give one of the two, a height above 0, and a target away from the camera.
- `curves.project` reads a camera of a function sketch as it stands when it is called and does not follow it, so a line drawn on a
  `canvas` over a scene whose camera moves stays where it was first; with a `fov` that is a computed it raises Python's own
  `TypeError` for a division; and a camera that looks straight down, which the scene shows with x up the page, is refused by it
  for lack of an `up`. It was meant to answer for whatever camera the scene shows, now and after it moved. A test should assert that a
  canvas that draws such a line is painted again as the camera's `position` follows a signal, that a computed `fov` is read, and
  that from straight above the line lies on the picture of a tube along it. Until then read what moves the camera in the drawing too,
  make a plain camera of it there, and state `up=(0, 0, -1)` for a plan.
- `curves.project` parts a closed curve at its own first point as well as where it passes the camera, so a ring of which one piece is
  seen is two paths, and a dash or a cap shows where the ring was begun. It was meant to be parted only where it is hidden. A
  test should assert that a ring with its first point in view, seen from inside it, has one subpath. Until then begin the ring at a
  point behind the camera.
- `scene.raycast(*scene.ray(x, y))` meets what stands nearer to the camera than its `near`, which is not seen and which `scene.raycast(x, y)`
  passes over. The two were meant to be one question. A test should assert that with a `near` of 0.1 and a sheet 0.05 before the
  camera both answer nothing. Until then ask by `x` and `y`, or leave out what is met at less than `near`.
- A change that jumps as it begins, one with a delay below 0 or an easing such as
  `steps(4, start)`, is asked in the function that stated it as it was before the
  jump, which the picture of that frame shows already. It was meant to be where
  that picture has it. A test should assert that with `transition="left 1s linear
  -500ms"` and `dot.left = 100` the function that assigned it is told of 50. In
  every frame after that one the answer is what is shown.
- A signal or a function given to `rules` of `sigil.plot`, or as the `label=` of an
  `axis`, is refused in words that name neither, such as those of a subtraction. It was
  meant to be refused as by `dimension`. A test should assert that `rules(y=signal(1))`
  and `axis("x", label=signal("time"))` say `computed(lambda: rules(…))` and
  `computed(lambda: axis(…))`. Until then give the plot the layer so.
- A span takes a colour and no custom property, so the words `sigil.kit.listing`
  marks are of the accent on paper wherever the lines stand. It was meant to
  follow the palette, as the kit's other pieces do. A test should assert that a
  marked word in `kit.well(kit.listing(...), dark=True)` is drawn in
  `kit.DARK.warm`. Until then give `accent=kit.DARK.warm` there.
- The figures of a `sigil.kit.comparison` share no rows, since a grid has no
  `subgrid`: where one name wraps, its well starts lower than the others. The
  parts of all of them were meant to stand level. A test should assert that the
  wells of two figures, one with a name of two lines, have one top.
- `sigil.kit.figure` round a `scene` puts its `code` above it, where that of a well, an image or
  a canvas goes beneath, since it counts those three alone as a picture. A scene was meant to be
  one. A test should assert that `kit.figure(scene(...), label="A", code="x")` has its code
  after the scene, with the class `under`. Until then put the scene in a `kit.well`.
- `sigil.kit.chart` leaves out numbers along x that would touch, and draws all those up y, and
  `sigil.kit.timeline` all of its names, one over another where they do not fit. They were
  meant to be left out as those along x are. A test should assert that no two of the numbers of
  `kit.chart([0.1, 0.9, 0.4], y=(0, 1), y_ticks=4, height=60)` overlap. Until then state fewer
  `y_ticks`, and names for the ends of the line alone.
- The name that `sigil.kit.chart` puts beside a line at `names_at` is kept clear of the other lines at that one x and not over
  the width of its words, so a line that comes down a little further on runs through it. It was meant to be clear of them all. A
  test should assert that in `kit.chart({"near the ground": [(0, 0), (10, 0)], "far": [(0, 9), (4.6, 9), (5, 1), (10, 1)]}, names_at=4)`
  the second line crosses no letter of the first name. Until then choose the x of a name where it has room.
- `sigil.kit.numeral` with a unit and a `color`, `kit.numeral(7, "m", color="red")`, raises a `TypeError` about `replace()` in the body of
  a sketch that is a function, where an element is a thing. Either alone is right, and so is the call outside a body. The colour was
  meant to be of the figure and its unit. A test should assert that such a sketch draws both in red. Until then state it by
  a rule for what both are, `rule(".number", color="red")`, or put the unit in the caption.
- `sigil.kit.columns` takes `grid_template_columns` and still has each part go across so many of twelve, so `kit.columns(a, b,
  grid_template_columns="808px 1fr")` stands the two one under the other. It was meant to be refused, since `spans` says how wide the
  parts are. A test should assert that a `TypeError` names `spans`. Until then use a `grid`.
- `sigil.kit.chart` with a `y=` that its numbers go past draws them past its box, over what stands above and beneath it. It was
  meant to end at the ends that it was given. A test should assert that `kit.chart([0, 1, 0], y=(0.8, 1), height=100)` paints
  nothing under its box. Until then hold the numbers to those ends, or put it in a box with `overflow="hidden"`.
- The `margin` of an `axis` of `sigil.plot` holds the side the axis stands on and not the two at its ends, which
  widen when a number comes near one: an axis of x from 0 to 100 leaves the field 13 units narrower with a tick at 100 than with
  its last at 97. The field was meant to stand still with it. A test should assert that `field.right` is one place for both.
  Until then say `flush=True`, which keeps those numbers within the field.
- The `constant` of `scales.symlog` is refused above 16,777,216, though the domain may go to numbers far past that, so a
  scale of distances in kilometres cannot be even as far as it is meant to be. That is the bound of a length on the
  page, and the constant is a number of the data. A test should assert that `scales.symlog((0, 1e10), constant=2e7)` is a scale. Until then
  divide the data.
- `kit.chart(values, at=signal)` has room at its right for the dot of `at` only while that holds a value, so
  the chart grows by some units when it is `None` and shrinks again after. It was meant to keep one
  size. A test should assert that the axis ends in one place with `at=None` and with `at=1`. Until then
  let `at` stay at an end, and not at `None`.
- `kit.chart` writes the name of a series only where its line comes to the right edge: `kit.chart({"near": [(0, 0), (14, 0.5)]},
  x=(0, 20))` keeps the room for the name and leaves it bare. The name was meant to stand past the end of the line, wherever that
  is. A test should assert that `near` is written. Until then say where it stands, `names_at=14`.
- `sigil.kit.studio` shows the shine of each panel twice in what is smooth: the lamp is mirrored
  as a rectangle, and so is the panel in the surroundings, one over the other, so a black
  varnish has the two added up. It was meant to be mirrored once. A test should assert that the
  mark of a panel in a smooth black ball is no brighter with the studio's lamps and surroundings
  together than with the brighter of the two alone. Until then give `environment=` the
  surroundings of the panels that are only to be mirrored, `studio_surroundings({...})`, or
  `lamps=None`.
- `position="sticky"` is taken and holds nothing: the element stays where the flow puts it, and its insets are passed over, so
  `box(position="sticky", top=20, left=10)` stands at 0, 0 where `"relative"` has it 20 down and 10 across. It was meant to keep
  that far from the edges of what cuts it, as CSS has it, or to be refused, since nothing here scrolls. A test should assert the one or the
  other. Until then state `"relative"`, or move it by `translate_y`.
- A box that takes the width of the narrowest its words can be, `width="min-content"`, is as tall in a column as if they
  stood on one line, so what is under it stands over its words; in a row it is as tall as they are. It was meant to be that in both. A
  test should assert that `box(text("one two three"), width="min-content")` is as tall in a
  `column` as in a `row`. Until then state the width.
- `overflow="hidden"` on a `canvas` does not cut what the canvas itself draws, which runs on past its box over what stands beside it.
  It was meant to be cut, as an image is and as what a box holds. A test should assert that a canvas 50 square with
  `overflow="hidden"`, whose function paints 200 square, has painted nothing at 80 across. Until then put it in
  a box that states the `overflow`.
- A `border_shape` has one edge, where a box with a border has its own and one inside the border. What
  the element holds is so cut by `overflow` at the outer one and covers the border, and a shadow with `inset=True` begins
  there too and lies under the border, out of sight. Both were meant to go by the edge inside the border, as those of a
  box do. A test should assert that with a border 8 wide a box of `border_radius=10` and one of
  `border_shape=partial(shapes.inset, corner_radius=10)` are one picture, over a red child larger than
  they are and with an inset shadow. Until then say as `border_radius` and `corner_shape` what can be said so, and put what
  is held in a box of its own that is as much smaller.
- A border round corners of a `corner_shape` other than round is thinner there than along the sides where the box is small: 6 wide with a
  `border_radius` of 20 it is under half of that in the middle of a `"scoop"` and seven tenths of it in that of a `"bevel"`. The same outline
  given as a `border_shape` has 6 all round. It was meant to be of one width, as it is there. A test should assert that
  the two are equally thick in the middle of a corner. Until then give the outline as a `border_shape`.
- A `transition` of `corner_shape` from one word to another, `"round"` to `"scoop"`, is there at once, where one from 1 to -1, the numbers that
  the two stand for, goes through all between. The words were meant to go as their numbers do. A test should assert that half
  way the two are one picture. Until then state the numbers, those of `superellipse()`.
- A stroke with a `stroke_align` of `"inside"` or `"outside"` has its `stroke_corners` measured in two ways: round a box along the
  line that was moved in or out, and round a `border_shape` along the outline itself. So of 16 wide and 16 far, inside, a corner of a box has an
  L and the same corner of a rectangle given as a shape a square, half as much. They were meant to be measured alike. A test should assert that the
  two are one picture. Until then leave the align at `"center"`, where they are, and have a step draw it on a `shape` that
  stands in by half the width.
- A dotted `outline`, or a dashed one, that stands off a `border_shape` by an `outline_offset` leaves the corners of the shape bare, where round a box
  a dot stands in each. It was meant to turn every corner so. A test should assert that round
  `Path.rect(0, 0, 1, 1)` as a shape there is a dot at each corner, as round the box.
- The outline of a box with a `border_radius` has two beginnings. Its stroke sets out past the top left corner, as told above, and
  `placed.outline` before it, at the foot of that corner's curve, so what is placed along the one by a share of its length stands off the end of the other by as
  much as the corner is long. They were meant to be one outline. A test should assert that the point a quarter of the way along
  `placed.outline` is where a stroke with `stroke_end=0.25` ends. Until then give the box its outline as
  a `border_shape`, which both begin where the path does.
- Each background of a list is cut by the corners of the box for itself, so those beneath show along a round edge: a disc of
  `background=["white", "black"]` on a white page has a grey rim. They were meant to be laid over one another and then cut once, so that what is
  covered is not seen. A test should assert that such a disc is the picture of one with `background="white"`. Until then give
  one fill that has all of them in it.
- A `mask_image` does not cut the `backdrop_filter` of the same element. What the element paints is gone where the mask is clear, and what is
  beneath it is blurred there all the same, up to the edge of the box. It was meant to be cut as well, as CSS has it and as `opacity` takes
  both away. A test should assert that under a box with a `backdrop_filter` of `"invert(1)"` and a mask that is clear in its right half
  the right half is as it is without the box.
- A shader that is given to `paint.border`, or as a `border_color`, is stretched over the page, where one given to `paint.fill`,
  `paint.stroke`, a `background` or a `stroke` is stretched over the element. It was meant to be of the element for all of them. A test should assert that a
  shader of `uv.x` as a border 10 wide is as red at the right end of a box 100 wide on a page of 200 as on one of 100. Until then
  use `paint.stroke(shader, width, align="inside")`.
- A function given as a `filter` or a `backdrop_filter` is not run again as a signal that it reads is written: with
  `filter=lambda drawing: filters.blur(drawing, level())` the picture stays as `level` had it at first, no new one is made, and
  nothing is said. It was meant to be followed, as a `canvas` follows what it reads, or to be warned of. A test should assert that after
  `level.set(6)` the next frame has a picture, with the edge of the box blurred. Until then read the signal in a computed that
  answers the function: `filter=computed(lambda: (lambda drawing, by=level(): filters.blur(drawing, by)))`.
- What an element shows is held as it is given: a `sigil.elements.Span`
  whose `style` or `parts` a sketch writes to, and a list given as
  `content` to a kind of a sketch's own, change in the element that has
  them. A tree skips the element given again, and one made of the same
  edited list, while a fresh tree shows the change. A test should require
  that a span refuses to be written to, and that a list given as content
  and edited leaves what both trees show unchanged. Until then make
  another span, and give such a kind a new list or a tuple.
- What is refused is printed whole in the refusal, and a `Shader` is all of its program and every number of its uniforms in one line:
  `span("lost", color=shader(PROGRAM, points=places))` is told that it takes a colour, and then hundreds of characters
  of WGSL. It was meant to be named in short, as its `describe` begins, "shader of 12 lines". A test should assert that the message is no
  longer for a program of a hundred lines than for one of a single line. Until then read the message up to its first "not".
- A signal in a `span` is followed where a text shows the span, and nowhere
  else: a kind of a sketch's own given `content=[span(level)]`, or
  `labels=[span(level)]` for a name it declares, is handed the span with the
  signal in it, and nothing is said. It was meant to find plain values there
  as everywhere. A test should assert that such a kind reads the present
  value and is painted again when it changes. Until then give it one computed
  of the whole list: `content=computed(lambda: [span(level())])`.
- A line drawn with all the text in an element is as thick as the type of
  each text has it where its `text_decoration_thickness` is a percentage,
  `"auto"` or `"from-font"`: under `box(text("a", font_size=40), font_size=10,
  text_decoration="underline 10%")` it is four units thick. It was meant to be
  one, by the type of the element that asked, as CSS has it. A test should
  assert that. Until then state a length: an em is times the size of the
  element that states it.
- A line whose element is coloured by a paint, a gradient or a shader, and
  not by a colour, is drawn in the colour of an element in it that states
  one, where it was meant to keep the paint. A test should assert that the
  line under `box(text("a", color="red"), color=gradient,
  text_decoration="underline")` is drawn with the gradient. Until then give the
  line a `text_decoration_color`.
- `placed.set` states an element under what the elements around it last passed
  down, though a signal one of them follows was written since. With
  `variables={"size": size}` on a page where `size` held `"red"`, `size.set(20)`
  and then `card.set(height=var("size"))` in one frame is refused, since "red"
  is no height. It was meant to be taken, as both writes are right together. A
  test should assert that after the two `tree.bounds("card")[3]` is 20. Until
  then ask `tree.lay_out()` between the two.
- The fills of `sigil.fills` are drawn for no element, so they have no
  `color` to take and refuse `"currentcolor"`.
- What Python counts equal is one value to a tree, so `True` given where
  `1` stood, or `1.0`, is passed over, and a kind of a sketch's own that
  shows the two otherwise goes on showing the first, where a new tree shows
  the second. A kept tree was meant to draw what a new one does. A test
  should assert that a kind that writes `repr(placed.own["level"])` paints
  the same in both after `level=1` is described as `level=True`. Until then
  give such a kind values that differ.
- A transition that names `variables`, `transition="variables 1s"`, is taken and moves nothing: what
  wears the variable has the new value at once. It was meant to be refused, as `"--ink 1s"` is, or to move them. A test
  should assert the one or the other. Until then name the declarations that wear it, on each thing that does.
- Text keeps clear of the box of an image, or of an outline that is stated, and nothing takes the image's own coverage for that
  outline: `shape_outside=` refuses an `Image` with a `TypeError`. So a photograph that is clear round a leaf is wrapped as
  the rectangle it came in, unless the outline of the leaf is written down beside it. It was meant to be what CSS has, a
  `shape-outside` that is an image, with a `shape-image-threshold` for how much covers. A test should assert that beside an image 60
  square that floats left, clear but for its left 10, with `shape_outside` the same image, the lines begin at 10 and not at 60, and
  that with a threshold above what covers there they begin at 0. Until then state it as a function of the box or as text:
  `shape_outside=lambda width, height: Path.rect(0, 0, 10, height)`.
- Beside an element that states `wrap_flow="start"` or `"end"` a text follows the `shape_outside`, but its
  `shape_margin` reaches no further than the element's own margin, as a float's does, where that of `"both"` goes
  as far as it says. So one box with a `shape_margin` of 30 and no `margin` keeps the text 30 away on both sides or
  touches it on one. All three were meant to go by the one that is stated. A test should assert that a `shape_margin` of 60
  makes the lines beside a box that states `"start"` shorter by 60. Until then state a `margin` as wide beside it.
- A text with a `text_box_trim` raises a `ValueError` as soon as it runs round something, a float beside it or an
  element with a `wrap_flow` that is moved over it, which stops the picture of a sketch in the middle of a movement. The trim was meant to do
  nothing there. A test should assert that beside a float a text with `text_box_trim="trim-both"`
  has the lines and the height that it has without. Until then leave the trim out where anything may come beside the text.
- A border stated with a width, one of no style among them, is refused under
  a layout of a sketch's own whose settings have no `border_width`:
  `box(border="none")` is told that `border_width` is not something a box
  declares there, though it names no width. It was meant to be taken, since
  a side of no style has none. A test should assert that a box of
  `border="none"` and one of `border_top=(2, "none", "red")` mount under
  such a layout and paint no border. Until then write `border_style="none"`,
  which is taken.
- A `Picture` does not say how large what painted it was. `Tree(120, 144).picture(card)` answers one, and it is refused by
  `Brush(tip=picture)`, as the tree is by `Brush(tip=tree)`, and by `graphics.image(picture, 0, 0, 60, 72)`; `graphics.draw` puts it
  down by its corner, and to stand it by its middle the `120` and the `144` are written again. A drawing was meant to be a drawing
  wherever one is taken, at the size that it was made at. A test should assert that a picture of such a tree has a `width` of 120 and
  a `height` of 144, that a brush takes the tree and its picture as a `tip` and lays each as it does a graphics of that size with
  the picture drawn on it, and that `graphics.image` draws the picture over 60 by 72. Until then draw it on a graphics:
  `held = Graphics(120, 144)`, `held.draw(picture)`, which both take.
- `graphics.glyphs` and `graphics.text_on_path` fill their letters and pass
  over the pen's stroke, so with `no_fill` they are in the layout's own
  colour. They were meant to be drawn in outline then, as `text` is. A test
  should assert that under `no_fill` and a stroke,
  `glyphs(layout, [layout.rest(glyph) for glyph in layout.glyphs])` shows
  what `text(layout, 0, 0)` does. Until then outline a letter with the
  `stroke=` of a `sigil.glyphs.Piece`.
- What moves the pen inside `with graphics.layer():` still holds after it: a `translate(100, 0)` there has all that is drawn
  next stand 100 to the right. A layer was meant to give back the pen as it found it, as `graphics.state()` does. A test should
  assert that a rectangle drawn after a layer that moved the pen stands where it was told. Until then put a
  `with graphics.state():` round the layer.
- A letter that is a picture, an emoji, comes out as grey stripes where it is filled with a gradient, by
  `Piece.draw(graphics, fill=gradient)`, where filled with a colour it is as the font has it. It was meant to stay so
  under any paint, as in a text whose `color` is a gradient. A test should assert that the two fills make one
  picture of such a letter. Until then give those letters a colour.
- `sigil.glyphs.split` counts a soft hyphen as a letter: that of `"air\u00adship"` is a piece with no width, whether the word is
  broken there or not. So a `move` that goes by the `index` waits for it, and `count` is one more than what is seen. It was meant to
  leave out what is not drawn. A test should assert that the word has seven pieces, with the hyphen and without.
- `sigil.glyphs.Move` keeps what it is given and refuses it only as a letter is drawn, by an error of Python's:
  `Move(("50%", 0))`, `Move(5)`, `scale="120%"` and `opacity="50%"` are all taken. They were meant to be refused where they are written, as an
  angle that is none is. A test should assert that each raises and names the part.
- `brush.fill` leaves small notches bare along the outline with a broad flat
  tip, whose strokes end square to the tip and not to the outline:
  `brush.fill(graphics, Path.rect(20, 20, 360, 360), brush.nib, size=30)`
  leaves its top left corner bare. It was meant to cover the region. A test
  should assert that every pixel of a region more than one unit inside its
  outline is painted, by `nib` at each `angle` and several sizes.
- `brush.fill` stands its strokes apart by the `size` it is given and not by what is left of it where a drive makes the brush
  narrower, so with `size_by=Drive("pressure", (1, 0.4))` a third of a square comes out bare in stripes. It was meant to cover the
  region. A test should assert that every pixel well inside a square is painted by a brush of 30 with that drive. Until then
  fill with a brush whose size no drive changes, or twice, the second time at another `angle`.
- The `period` of `sigil.kit.orbit_camera` is a number of seconds alone, and
  `"2s"` is Python's own `TypeError`. It was meant to be a length of time as
  the durations of `sigil.motion` are. A test should assert that
  `orbit_camera(1, period="2s")` is `orbit_camera(1, period=2)`, and `"-2s"`
  goes the other way round.
- `motion.keyframes` with two frames at one time, which is a jump, answers the value before it at that
  very time, where a `tween` and an easing of `linear()` with a jump answer the one after. It was meant to have
  arrived. A test should assert that `keyframes([(0, 0), (1, 0), (1, 5), (2, 5)])(1)` is 5. Until then
  set the jump a hair earlier.
- `motion.noise` sets out for a new value at the same moments whatever its `seed`, and all its octaves do
  too, so two of one `frequency` stand still together at every step, and a place given by a
  seed for x and another for y goes from corner to corner in straight lines. Two seeds were meant to owe each other
  nothing. A test should assert that at `time=1` the speed of `noise(time, frequency=3, seed=seed)` is not 0
  for each of several seeds. Until then give each a time of its own, `noise(time + 0.37 * seed, ...)`.
- Some refusals do not say what to write. `sigil.shapes.parametric` raises
  Python's own error for a function that answers no pair; `Path.transformed`
  raises NumPy's for a function that calls `math.sin`, where the numbers it is
  handed are arrays and `numpy.sin` is what to call; `sigil.curves.tube` calls a
  `Path` an "unhashable type", with no word of `curves.curve`; and a
  `corner_radius` of `"max(26px, 4px)"`
  or `"calc(26px + 4px)"` is called no length with no word that `"min()"`,
  in small letters, is the one function taken. `material(color=drawing)` says what a colour is
  written as, with no word of `color_texture`. `motion.spring` and the waves answer with Python's own error for
  a pair or a colour, which `motion.tween` takes, and an easing with NumPy's for an array; `time() * 2` said as `time * 2`, and
  `time > 1`, with Python's, and no word that a signal is called; `kit.meter(None)`, `kit.table(rows, left=10)`, `fills.dots(drawing)`
  and `fills.turbulence(("red", "3px"), "blue")` with Python's as well. A word that is none, as in `plot.label("a", 0, 0, anchor="left")`,
  is refused only as the plot is drawn, and `fills.distance(path, *stops, repeat="reflect")` is taken for
  `repeat=True`. `shapes.sector(inner_radius="50%")`, a share that is a number, answers with Python's error for a comparison, and
  `graphics.glyphs(layout, layout.glyphs)`, which takes the letters as `layout.rest` answers them, with one about the number of arguments. `brush.paint` and
  `brush.fill` with a gradient as the `color` say that it "is not iterable", with no word that a stroke is of one colour. Each was meant to name its
  argument and what it takes, and a test should assert that the message
  does.
- `sigil.solids.read` takes no notice of a `crease_angle` where the file says how each point faces: `crease_angle=0`, which asks for
  flat faces, answers the mesh that is answered without it. The way a file says was meant to hold only where no angle is asked for. A
  test should assert that of a file with normals `crease_angle=0` has three points for each triangle. Until then work the way of
  each face out from `measures` and give it to `Mesh.triangles`.
- `sigil.solids.read` keeps the way a file says that its points face and never holds it against the way the triangles are wound, so a
  file in which the two are against each other is lit as from behind, with no word of it. It was meant to be told of. A test should
  assert a warning, with the name of the file, where most of the triangles are wound against their normals. Until then turn
  `measures[1]` about, or make the triangles run the other way.
- `sigil.solids.read` passes over the places on a texture that a `.ply` keeps as a list for each face, `texcoord`, and answers (0, 0)
  for every point, as of a file that has none, so all of a body wears one pixel of its drawing. They were meant to be read. A test
  should assert that the three pairs of such a triangle come back as its `uvs`. Until then give a point to each corner in the file,
  with columns `s` and `t`.
- `sigil.solids.read` keeps the places of a file in 32 bits as they are written, before `size=` brings them to the middle, so what lies
  far from the middle of its map is torn: of a sheet a fifth of a unit wide at x = 500,000, points a hundredth apart fall together,
  and two thirds of its triangles have no area. It was meant to be the sheet it is at 0. A test should assert that a `.obj` moved by
  500,000 answers with `size=1` as many points as it does unmoved. Until then take that off the numbers in the file.
- `sigil.solids.read` refuses a file that is not what its name says in the words of the parser beneath: a web page saved as `page.glb` is
  "Expecting value: line 1 column 1 (char 0)", and an `.obj` with a comma for its decimals one that "could not convert string to
  float". Each was meant to say what the file is and where it goes wrong. A test should assert that the first message says that the
  file does not begin as a `.glb`, and that the second names the line.
- A `Mesh` that is printed writes out every number it holds, however many a file had, and so does a message
  that shows what it is about. It was meant to say how many points and triangles it has, as its `describe` does. A test should assert
  that `repr(mesh)` is no longer for a thousand triangles than for one. Until then print `mesh.describe()`.
- `sigil.io.image` of a Pillow image takes its numbers as an array and does not ask its `mode`, so one with a palette, `"P"`, comes
  out in the numbers of its colours as greys, one in `"CMYK"` as if the four were red, green, blue and an alpha, and one in `"LA"` is
  refused as an array of a wrong shape. The same picture given as a file is right. It was meant to be the picture that Pillow shows. A
  test should assert that `io.image(picture.convert(mode))` has the colours of `picture.convert(mode).convert("RGBA")` for each of the
  three. Until then give `picture.convert("RGBA")`.
- `sigil.io.image` of a TIFF with 16 bits a value is white from 255 on, and of one in fractions black, where a PNG of 16 bits is scaled.
  Both were meant to be. A test should assert that a TIFF whose pixels are 40000 is a grey of 156, as the PNG is, and that one of 0.5
  is a grey of 128. Until then read it with Pillow into an array and divide that by 65535.0.
- `fills.region` and `fills.frame` of a `Video` or of its `frame(time)`, and `io.to_array` of the same, raise an `AttributeError` about
  `rgba8`. Each was meant to say that it takes an `Image`. A test should assert that the message names the argument and `Image`.
- `Video(path, loop="alternate")` loops as `loop=True` does, since any word is taken for true. It was meant to be refused: there is no
  such loop. A test should assert that a `ValueError` names `loop`. Until then give `current_time` a place that goes there and back.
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
- `sigil.fills.distance` measures to every line that a path is written with, those that lie inside
  what is filled among them. So where two of its outlines overlap, as the bars of a cross do and
  the strokes of a letter in many variable and Chinese fonts, a border, a glow or a slope runs
  along the lines within. It was meant to go by the edge of what is filled, as `solids.extrude`
  and the pen do. A test should assert that a cross of two rectangles is as deep just inside
  their crossing as `paths.union` of it. Until then give it `paths.union(outline)`. A shadow with `inset=True` in a
  `border_shape` of such outlines is cast from the lines within in the same way, and was meant to go by the same edge.
- `sigil.fills.grain` and `sigil.fills.turbulence` ask one point of each pixel, so where a grain or a
  feature is smaller than a pixel they sparkle at full strength, and shimmer as they are scaled. So does a `tile` of an image with
  `image_rendering="pixelated"` that is laid smaller than it is. All were meant to turn into their
  mean colour, as `stripes`, `dots` and `checker` do. A test should assert that `grain("gray",
  amount=0.6, size=0.2)` at one pixel a unit spreads no wider than the same at eight pixels a unit, averaged by
  eight. Until then keep a grain and a feature as large as a pixel, and leave such a tile at `"auto"`.
- `filters.blur` with one deviation across and one down asks no more than 64 places to a side, so from a
  deviation of some 22 on it steps over whole pixels, and a thin dark line comes out as a comb of finer ones. It was
  meant to be as smooth as the blur by one number. A test should assert that a line 2 wide blurred by `(60, 0)` grows
  darker at every pixel toward its middle. Until then blur by less and more than once, or make the drawing smaller first.
- `filters.outline` lays its line under all of the drawing and not only round it, so it shows through what is not opaque:
  under black at 0.3 a red one has the whole of it red. It was meant to be a line round the edge. A test should assert that the
  middle of a square of `rgba(0, 0, 0, 0.3)` is the same with the filter as without. Until then outline an
  opaque drawing, and lay the clear one over it.
- Light that covers nothing, a colour whose alpha is 0, is added to what lies beneath where a program makes it, and is lost
  as soon as a mask or a filter by colour takes it: a shader that answers `(0.5, 0.25, 0, 0)` lights a grey through `stack` and
  `filters.blur`, and not at all through `masks.mask(light, solid("white"))` or `filters.css(light, "brightness(1)")`. Both
  were meant to give back what they were given. A test should assert that each of the two draws the picture that the light alone
  does. Until then mask what the light is made from, or multiply it in a program of the sketch's own.
- `filters.displacement_map` takes the place outside its map as a map of 0, which reads half the `scale` back. So as the
  `filter` of an element, which is made larger than the box, a map as large as the box and grey all over draws the box again past
  its right and bottom edges, by 8 for a `scale` of 16. A place with no map was meant to stay where it is. A test should assert that
  such a map changes nothing of a black box. Until then make the map larger than the box, or call the filter on a drawing.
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
- `shapes.inset` and `shapes.xywh` raise a `TypeError` about a complex number for some values of `corner_shape` near 0 that are not 0,
  0.016 and 0.068 among them, so a corner that is moved through the bevel stops the sketch now and then. Every
  number was meant to be a corner. A test should assert that each thousandth from -0.5 to 0.5 answers a path.
  Until then give 0 for what is within a tenth of it.
- `shapes.contain`, `shapes.inscribed` and the other functions that take a path take a function of a width and a height too, though
  they cannot lay one, and it is refused as the element is painted, by an `AttributeError` that names neither. It was meant to be laid as well, or to be
  refused where it is written. A test should assert the one or the other of
  `shapes.contain(partial(shapes.inset, corner_radius=4))`.
- `paths.corners` measures each turn of a path against `threshold_angle` with no allowance for rounding, so where a path turns by just
  that much some corners are found and some are not: of the twelve of `shapes.regular_polygon(12)`, which turn by the 30
  degrees it goes by unless told, there are six, and which they are changes with the radius. They were meant to be all or none. A
  test should assert that at every radius a polygon of twelve sides has twelve. Until then state `threshold_angle="29deg"`.
- `arrange.along` turns what it lays at a corner now by the side that comes in and now by the one that goes
  out: of four laid on the corners of a square, two face the one way and two the other. They were meant to be
  turned alike. A test should assert that the four differ by a quarter turn each. Until then turn each by its
  corner, `paths.corners(path)`, from `before` and `turn`.
- `sigil.shapes.rounded` goes by the sides a path is written with and not by those that are
  seen. `Path.transformed` with a function answers short straight lines, and of each no
  more than half is cut, so a square of 100 rounded by 8 loses its
  corners, and the same square after `transformed(lambda x, y: (x, y))` hardly anything. It was
  meant to cut as much from both, since short lines on one straight way have no corner between
  them. A test should assert that the two have one area. Until then round before the outline is
  moved, or join its straight sides again by `paths.union(outline)`.
- `sigil.solids.lathe` of a profile that is level all along, a washer or the end of a drum, faces
  by the end it begins at: `[(0.3, 0), (0.9, 0)]` looks down and the same two the other way
  round look up. The side away from the axis is meant to be the outside whichever end comes
  first, and of a level profile neither is, which nothing says. A test should assert that the
  two orders make one mesh, or that a word says which way it looks. Until then write a level
  profile from its rim in for a face that looks up.
- `sigil.solids.lathe` turns the first outline of a path and leaves out the others without a
  word, so a ring drawn as two circles, one the hole of the other, is a solid ring. It was meant
  to turn every one, or to refuse such a path. A test should assert that two circles side by
  side make twice the points of one. Until then turn each by itself.
- A closed curve with corners that is swept once round from one of them, `start="25%",
  end="125%"`, is crooked at that corner, so a square frame holds an eighth less than the same
  frame begun at 0. It was meant to be the same body. A test should assert that the two hold as
  much. Until then begin a lap in the middle of a side.
- A rail of `sigil.curves.sweep` that turns back on itself more sharply than a mitre reaches, by
  a tip of under some 29 degrees, comes apart there: the two sides end apart and the body is
  open between them. It was meant to be closed, as a stroke past its miter limit is, by a bevel.
  A test should assert that the mesh of a tip of 20 degrees has no edge with one triangle alone.
  Until then round the tip with a point more to each side of it.
- An image or a kind of a sketch's own that keeps its content's shape, in a
  box sized to what it holds, is as large as the room round that box lets it
  be, and not as large as it wants: on a surface 200 wide,
  `tree.measure(image(dial))` of a graphics 40 by 20 is `(200, 100)`, and so
  is a `box(image(dial), position="absolute")`. The box takes the height the
  image has at the width it is stretched to, and then the width it has at
  that height. A box sized to its content was meant to be no larger than the
  content asks for. A test should assert that both are 40 by 20, and that in
  a box stated 120 wide the image is still 120 by 60. Until then state
  `align_items="flex-start"` on the box, or a size on the image.
- A rule whose selector names `text` is refused for `max_lines` and the other
  arguments of `text(...)`, though it may be a kind of the sketch's own that
  is called `text` and declares them, which a rule is meant to reach. A test
  should assert that `rule("text", max_lines=3)` is taken by such a kind and
  refused where it matches a text of `text(...)`. Until then give the kind
  another name, or name one of its classes in the selector.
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
- An element with `overflow="hidden"` draws what it holds as one group,
  which is then laid on its own background, so a blend inside it does not meet
  that background: what is painted `"plus-lighter"` there adds to nothing. A
  clip was meant only to cut. A test should assert that
  `box(canvas(plain, width=100, height=100), overflow="hidden",
  background="#221166")`, where `plain` draws a black circle in
  `graphics.layer(blend_mode="plus-lighter")`, is `(34, 17, 102)` in the
  middle, as it is without `overflow`; it is `(0, 0, 0)`. Until then state
  the background on what is inside.
- A text along a path is drawn by the pen, in a `canvas` or a paint step,
  and is no element of its own. A text whose pieces `move` has no line
  under it or through it and no emphasis marks, and may hold no `ruby`: none
  of them belongs to a piece.
- `graphics.text("words", x, y, text_align="right")` starts at `x` as if `text_align` were
  not there, since the word is of a text that is broken to a `width`. It was meant to end at
  `x`, as after `graphics.text_align("right")`, or to be refused where no `width` is given. A
  test should assert the one or the other. Until then say `graphics.text_align(...)` first.
- `graphics.text_align("right")` and `"center"` place a string and not a layout: `graphics.text(graphics.text_layout("words"),
  x, y)` starts at `x` after either, where the word itself ends or is centred there. Both were meant to stand alike, a
  layout being set once so as to be drawn many times. A test should assert that the two draw one picture. Until then take the
  layout's `width`, or half of it, from `x`.
- Half of a surrogate pair, which is a `str` to Python and which JSON may write as
  `"\ud83d"`, stops the picture when a text is given it: every frame it stands in raises a
  `UnicodeEncodeError`, inside an `error_boundary` too, which does not show its fallback.
  It was meant to be drawn as U+FFFD, as browsers draw it. A test should assert that
  `text("\ud83d")` is the picture of `text("\ufffd")`. Until then
  `words.encode("utf-8", "replace").decode()` has a question mark in its place.
- An `initial_letter` has no ruby and no emphasis mark beside it, and stands at
  the edge of the room also where the lines beside it are centred.
- `thing.text_rects` answers the rectangle of an `initial_letter` as wide as the letter
  and one line tall, from the top of its first line, though the letter reaches down
  over as many lines as it says. A marker behind the first words so ends in the middle
  of it. It was meant to be the room the letter takes. A test should assert that with
  `span("T", initial_letter=3)` first in a text the pixels of the T lie in
  `text_rects(0, 1)[0]`. Until then make that marker as tall as the lines the letter is
  beside, which `text_rects` of the words on them says.
- The columns of a vertical text go on from one part of a page to the next in a
  layout of `sigil.text`, through `Flow.columns` and `Flow.frames`, and not in
  `sigil.elements`: `column_count` and `column_width` say nothing of one, where in
  CSS they divide its height, and `flow_into` refuses one. A test should assert
  that a vertical text 100 tall with `column_count=2` and no gap has a second row
  of columns 50 down.
- A text of one paragraph of three lines, set in two columns, has its last line alone
  in the second, whatever `widows` and `orphans` say. A column gives up lines it would
  leave alone, or send on alone, only while it keeps one, and three lines cannot be
  parted into two and two, so they are parted as they stood. The columns were meant to
  be as tall as such a paragraph where nothing states their height, as CSS has it. A
  test should assert that with `column_count=2` and no `height` all three lines stand in
  the first column. Until then give the text a `height` that holds them and
  `column_fill="auto"`.
- An `InlineBox` given to `text` as one of its children is written out as words: `text("a ", InlineBox(10, 10), " b")` says
  `a 1010baseline b`, since a tuple is taken for a list of children. It was meant to be refused, by a message that names
  `sigil.text.layout`. A test should assert that. Until then see the next.
- A text of `sigil.elements` keeps no room for an `InlineBox`; a layout of
  `sigil.text` does. A `canvas` or a paint step can draw such a layout.
- `sigil.route.through` refuses a stop that is a row of a NumPy array, or an
  array of two numbers: `route.through(numpy.array([[0, 0], [10, 10]]))` is
  told that its `stops` is a rectangle. A stop is a point or a rectangle, and
  any run of two or of four numbers was meant to be one, as the points of
  `graphics.polygon` are. A test should assert that the path is the one of
  `route.through([(0, 0), (10, 10)])`. Until then give `stops.tolist()`.
- `sigil.route.through` raises `ZeroDivisionError` where two stops lie in one direction from `around` and all but as far, as those
  `arrange.on_ring` answers at `"3deg"` on rings of 20 and 20.8 do: it goes round by an angle that is nothing but rounding. It was
  meant to go straight from one to the other, as it does where the distances differ by more. A test should assert that it does
  for those two. Until then leave out one of them.
- `sigil.route.wire` refuses an element as `tree.find("mic")` answers it, though the text of the module says that
  it takes one and reads it where it stands. The two were meant to agree. A test should assert that such a
  wire is the one between their `tree.bounds`. Until then give it `tree.bounds("mic")`, or `thing.bounds` of what a component holds.
- `motion.loop` does not allow for rounding where a period begins, as
  `hold` and `step_index` do: `loop(0.6, 0.2)` is a hair below 1 where
  `step_index(0.6, period=0.2)` is 3 already, so the two disagree for a
  frame. They were meant to turn over together. A test should assert that
  `loop(step * 0.2, 0.2)` is 0, to within a millionth, for every whole `step`
  up to 1000. The waves have it too: `square(0.6, 0, 1, period=0.2)` is 0, still at the end of
  the third swing, where it was meant to be 1. Until then take the way through a period from `hold`.
- `sigil.surface.brushed` answers the way of the brush, and a material draws its shine
  out that way, where a scratch throws light out across itself. So a disc brushed round
  is lit to the left and the right of its middle under a lamp that stands toward the
  top, and is dark on the line toward the lamp, and a stroke brushed along itself
  shines where it runs toward the lamp. It was meant to look as brushed metal does,
  which is lit on that line and where a stroke lies across it. A test should assert that
  a disc in `anisotropy_texture=brushed(disc, shoulder=...)`, seen from straight
  before it under a `directional_light` from in front and above, is brighter halfway up
  from its middle than halfway to the side. Until then turn it by
  `anisotropy_rotation="90deg"` beside the texture.
- A `relief_depth` that is no finite number and a `relief_shoulder` below 0 are taken by
  `material`: the first leaves the whole surface dark and the second is as if it were 0, where
  `surface.relief` refuses each by its name. They were meant to be refused as there. A test should assert that
  `material(relief=drawing, relief_depth=math.nan)` and one with a `relief_shoulder` of -4 are
  a `ValueError` that names the word. Until then see to a depth that is worked out.
- A material with two images, a `color_texture` and a `roughness_texture`, has them joined to one picture at the pixel ratio of the frame, where
  one alone is worn as it is. So nothing is gained at a ratio of 2 for four times the room, and at 8 a wall of 2304 by 602 is refused, as
  a texture of 18432 by 4816. They were meant to be joined at their own size. A test should assert that a world whose plane
  wears two images of that size gives an image at a `pixel_ratio` of 8, as it does with one. Until then wear each as a `texture` with
  a `width`, a `height` and a `density` that keep it small enough.
- In a world a relief is lit, not displaced: it turns the light that falls on
  a surface, moves no edge of the body and casts no shadow. This and finer
  limits of surfaces, glass and lights are told in `crates/sigil-world`.
- A gradient that repeats over no length at all is its last colour: a
  `repeating-radial-gradient(0px, red, blue)`, or one whose stops all stand at
  one place. It was meant to be the mean of its colours, as CSS has it, which
  is what ever narrower rings come to. A test should assert that the first is
  `(128, 0, 128)` everywhere. Until then keep a size that a signal moves above
  zero.
- A `border_radius` under way from a length to a percentage changes at once,
  as every length and percentage neither of which is zero does: from 8 to
  `"50%"` a box is round in one step. It was meant to pass through both added
  up, as CSS mixes the two by `calc()`. A test should assert that half way
  from 8 to `"50%"` a box 100 square has corners of a radius of 29. Until
  then state both ends in units, 50 for that box.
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
- The stock programs of `sigil.fills`, `sigil.filters`, `sigil.masks`,
  `sigil.surface` and `sigil.finishing` are drawn on a graphics device; a mask by alpha
  and a region of an image are the ones that need none.
- `finishing/sheet.py` shakes the way a sheet faces, by a level at most, with a `chance` of
  its own made of a sine of a large number, which each device rounds its own way, and
  `fills/patterns.py` has one of three whole numbers mixed as the library's `chance` is.
  Both were meant to be the one that a program calls without writing it. A test should
  assert that neither writes a `fn chance`. Every picture they draw changes with it, so
  it waits for a change of how they look.
- `page.bounds(...)` of a `sigil.page.Page`, asked after `page.stylesheet(...)` or
  `page.resize(...)`, answers where the element was before, until the page is next drawn or
  updated. It was meant to lay the page out first, as it does after `page.render(...)`. A
  test should assert that the bounds asked straight after each are the new ones. Until then
  call `page.update(0)` between.
- The `bounds` of a `sigil.page.Ref`, asked straight after `page.render(...)`, are those of before, and `(0, 0, 0, 0)` the first time,
  until the page is next laid out, where `page.bounds(...)` lays it out and answers the new ones. The two were meant to agree. A test should
  assert that after each `render` they do, whichever is asked first. Until then call `page.update(0)` between.
- `Page.from_html("pages/one.html", ...)` where no such file is answers a page that shows
  those words, since what is no file is taken for markup. A name that was misspelt was meant
  to be refused, with where it was looked for. A test should assert that text with no `<` in
  it which names no file raises. Until then give a `pathlib.Path`, which is refused.
- `classes={"lit": False}` of an element of `sigil.page` is the class `lit`, since a dict is
  read as the list of its names. It was meant to be none, as for an element of `sigil.elements`. A test should
  assert that `page.div("a", classes={"lit": False})` has no class. Until then write
  `classes=["lit"] if lit else []`.
- A picture that a page names by an address is not drawn, and nothing is said: an `<img>` in `sigil.page.html(...)` or
  `Page.from_html(...)` keeps its room and is empty, and a `background` of `url(...)` shows nothing, be the address a path, one of `file:` or one of
  `data:`. It was meant to be drawn where the picture is on this machine, or to be reported, as a `backdrop-filter` is. A test should
  assert that a page with such an `<img>` shows the picture, or that the report names it. Until then show it by
  `sigil.page.image(io.image("harbour.png"))`, or draw it over the place that `page.bounds("img")` answers.
- In a page, CSS `backdrop-filter`, masks and filters other than blur and
  drop shadow are not drawn; see `crates/sigil-page`. An element of
  `sigil.elements` takes all three.
- Nothing says what is under the pointer in a `sigil.page.Page` or in a scene that a
  `World` renders, and what is met on a body is a point of space, not one of the
  drawing the body wears.
- A press that is let go before the next frame is seen by no function under
  `@use_frame`: `frame.pointer.pressed` is how the pointer is as the frame begins.
  It was meant to be seen in one frame, as `pointer.just_pressed` has it in a
  class. A test should assert that after `page.pointer(5, 5, True)`,
  `page.pointer(5, 5, False)` and `page.advance()` one frame function was told of a
  press. Until then a function given by `on_pointer_down` misses none. The keys are alike,
  by `on_key_down`.
- A function given for a `background` or a `border_shape` that asks another thing
  where it is, `dot.bounds`, is not run again as that moves, and nothing is said.
  It was meant to be warned of, as a `canvas` that asks is. A test should assert
  that such a function warns once with what to write.
- Nor is such a function run again as a signal that it reads is written, so the picture
  stays the first one. `thing.shape` runs it anew, so a box of `border_shape=lambda w, h:
  Path.rect(0, 0, wide(), h)` answers the new outline and shows the old. It was meant to be
  followed, as a `canvas` follows what it reads. A test should assert that after `wide.set(80)`
  the box is painted 80 wide, as wide as its `shape`. Until then read the signal in a computed that answers
  the function: `computed(lambda: (lambda w, h, to=wide(): Path.rect(0, 0, to, h)))`.
- `sigil.render(...)` leaves the sketch as it stands once the still is drawn, so nothing given
  to `on_cleanup` is called: a program that a sketch started goes on, and a lamp that was to
  be put out stays lit. It was meant to end the sketch, as a session that is finished does. A
  test should assert that a still of a sketch that gave a function to `on_cleanup` has called
  it once. Until then make the still by a `Session` and call its `finish()`.
- `sigil render` refuses some numbers by the word of Python and not by the option that was typed: `--frames 0` is told that
  "'frames' is at least 1, not 0", `--max-size 0` that "'max_size' is", and `--duration`, `--width` and `--quality` are alike, where
  `--fps 0` is told of "argument --fps". Each was meant to name its option. A test should assert that the message for each of the five
  holds the option with its dashes. Until then read the word as the option of that name.
- The name of a still is looked at only once the sketch has been drawn. So `sigil render orbit.py -o orbit.jpg` where Pillow is
  not installed runs all of the sketch up to its time and is then told to install it, and so is a name that ends in no format,
  `orbit.xyz`, refused. Both were meant to be refused first, as nothing drawn changes them. A test should assert that the body of the sketch
  is not called in either. Until then write a `.png`, or see by `sigil info` whether Pillow is there.
- `sigil plates` of a folder that holds no Python file says "0 of 0 plates hold" and answers 0, so a check of a folder that was
  moved passes. It was meant to fail, as it does for a folder that is not there. A test should assert that it answers 1 and
  names the folder. Until then have what runs it look for the names that it prints.
- A still too large for the device is refused only once the sketch has run: one of
  `size=(1440, 9000)` at a `pixel_ratio` of 2, on a device whose textures have 16384 pixels
  to a side, runs its body, makes all that is on it and is then told that its frame
  cannot be made. The size is known before. It was meant to be refused there. A test should
  assert that the body of such a sketch is not called. Until then keep the longer side times
  the `pixel_ratio` within what the refusal names.
- A session that a function under `@use_frame` ends, by `session.finish()`, has its
  cleanups run and then raises an `AttributeError` from the package. It was meant
  to end with that frame. A test should assert that `session.frame()` answers or
  says what to write, and that the cleanups ran once. Until then note in the
  function that it is over, and end it after the frame.
- A session that is over keeps the renderer of its scenes, with all that it has on the
  graphics device, until Python's collector comes round, since the things of a sketch
  hold each other in a ring. So a program that makes one session after another for
  its pictures holds several renderers at once. It was meant to let go of them at
  `session.finish()`. A test should assert that with `gc` disabled no `World` of a
  sketch with a scene is left once its session is finished and dropped. Until
  then call `gc.collect()` after each.
- A scene that has left the page of a session that goes on keeps its renderer in the same way,
  until Python's collector comes round. So a page that makes its stills one after another, each in
  a scene that takes the place of the last, holds one renderer for each. It was meant to let go of
  it in the frame that takes the scene away. A test should assert that with `gc` disabled a
  session that has shown five scenes in turn holds one `World`. Until then call `gc.collect()`
  after a scene is taken away.
- A guest receives through Syphon, on a Mac, and nowhere else. Its
  colour is taken to be multiplied by its alpha, which is how Syphon's
  publishers leave it.
- Saving changes the classes of the sketch's own file in place. A module
  beside it is read afresh instead, so an instance of one of its classes
  keeps its old code until a restart; and a file that now declares a
  sketch class under another name starts that class from `setup`. An
  enumeration in the file that names the same members with the same values
  stays the one it was, its methods too; of one that names others, a member
  held from before the save is none.
- A feed that a saved version opens only as a frame of it is made, in a row that a function
  under `@use_frame` brought about, is handed no line, since those are matched as the body has run. On an address that
  the version before still holds it warns that it did not open, and opens within a second
  once that has ended. It was meant to take the line over. A test should assert that
  of messages sent all the while each is heard once where such a row was there before the save too.
- A thing of the tree that is assigned to on another thread than the sketch's takes the value in
  silence, and a frame that is being made at that moment may show it, half show it or miss it. It was meant
  to refuse, as a signal does. A test should assert that `label.content = "on air"` on another thread raises
  `RuntimeError` naming the thread and `Feed`, and leaves `label.content` as it was.
- A signal that another thread both makes and reads there, while a computed or a drawing is being worked out
  on the sketch's thread, is taken for one that this follows, so it is worked out again as that changes.
  It was meant to follow what it read itself. A test should assert that a computed which waits while another
  thread makes a signal and reads it has among its sources only those that it read. Until then a thread keeps
  what is its own in plain values.
- A feed whose address names a group, `udp://239.255.0.77:9000`, holds the port and never
  joins the group, so nothing sent to it is heard, while `feed.open` is true and `feed.error`
  is `None`. It was meant to join, or to refuse the address. A test should assert that a
  datagram sent to the group on this machine is heard. Until then give `Feed` a source of the
  sketch's own whose socket joins.
- A source of an author's own has no way to say that it ended or failed, so `feed.open` is true
  until the feed is closed, over a thread that is no more too. It was meant to say, as it does of an address,
  whether messages can arrive, and `feed.error` why not. A test should assert that a source which says that it
  failed, in the way that is chosen for that, has `feed.open()` be false and `feed.error()` tell why in the
  next frame. Until then a message says so.
- In a sketch that is a function the classes of a module beside it are changed
  in place too, but any edit of such a module has the body run again, though
  only code that runs later was edited. A class written inside a function or
  inside another class is another at each run of the body, so a variable that
  holds one of its objects begins anew.
- What a body ran is told from its text. A function that it handed to
  `computed`, `canvas` or `use_frame` and also called itself is taken for one
  that runs later, and one it asked for by a text, `getattr(self, name)`, is not
  seen. What the body made of either then stands until a restart. So does what the
  body put in a variable by a function that a name only stands for, as with
  `fill = partial(scatter, dots)` and then `fill(9)`: an edit of that line has the
  body run again, and the dots go on as they were. It was meant to begin them anew,
  and a test should assert that there are 9. Until then call `scatter(dots, 9)`.
  A class that its base puts in a table, by `__init_subclass__` or a metaclass, is
  not seen to be in it either, so an edit of one that only the table names is put in
  place and what the body made of it stands; it was meant to have the body run again,
  as one that a decorator registers has.
- A variable that is another at every run, such as `name = random()` in the body or at the top
  of the file, is another while the body runs again, and takes up the value it had only after
  that. So what the body hands it to at once, a process that it starts or a file that it
  writes, has the new one, and a function that runs later reads the old. The two were meant to
  be one. A test should assert that after an edit of a colour in the body, what the body wrote
  down of such a variable is what a function under `@use_frame` reads. Until then make the
  value of something that stays, such as `os.getpid()` or a seed.
- What a version that failed did to an object of another package that is none of
  Python's own containers, an array or a `random.Random`, stays, as does what it drew
  on a `Graphics` or took from a generator, and what it added to a `Path` of a file beside the sketch that it had by way of a
  function or a list and not by its name. It was meant to be as it was before the
  save, and a test should assert that a generator the failed version took one item
  from gives that item next.
- An edited function that only later code calls has the body run again where a
  decorator over it made something else of it than `functools.cache` does or a
  function that calls it and holds nothing more, such as one that keeps what it
  answered in a dictionary, or an object of another package: that may have been made
  of what the function did before.
- Where the body runs again, an object that is none of the sketch's own classes
  and whose method was itself given to be called later, `canvas(chart.draw)`, begins
  anew, since that method is of the new one; one that a function reads by the name
  of its variable, has as a default argument or is bound to with `partial` goes on.
- A file beside the sketch that is imported only as the body or a later function runs is not found, `No module
  named 'ink'`, since the sketch's folder is looked in only while the tops of the files run. Where it is a part of
  a package that a top has imported, `import parts.ink` in the body, it is found, but it is not watched, and neither the next
  save nor a restart runs it again: the text it had when it was first
  imported stays until the program ends. Both were meant to be as any other that the sketch imports. A test
  should assert that a sketch whose body imports such a file opens, and that a save of the file changes the picture. Until
  then import it at the top of the file.
- A file beside the sketch goes on over a save with what it worked out from a setting of another package, where that is made otherwise
  in a way that no edited file says: by a function that was given the package, or in a `with` such as
  `localcontext`. So does what a cached function answered while something it goes by was otherwise for a time, where
  a method of an object or a function of another package did that. Both were meant to be worked out anew. A test should assert
  that a width a cached function worked out inside `with state.scaled(3)`, where `scaled` is a method that sets
  `self.scale` and puts it back, is another once the 3 is a 6. Until then give such a function what it goes by.
- A picture at the top of a file, `PHOTO = io.image("wall.png")`, is the one it was after a save, though another is in
  the file of that name by then: a name at the top goes on with its value while the line that begins it
  is the same. It was meant to be read anew. A test should assert that a save after `wall.png` was
  written again shows what is in it. Until then read it in the body or in a cached function, or restart. A `.gltf` that a
  cached function read stays as well where only a file that it names was written again.
- What a body gave to a member of an enumeration, `Way.UP.used = 1`, is there after every save, though the line
  that gave it is gone, since an enumeration that names what it did goes on as it is. It was meant to begin
  with what its file says. A test should assert that the member has what `__init__` gave it once the line is
  taken out. Until then keep such a thing in a dictionary by the member.
- What an edited file no longer says of a function or a class of another file is still so: a function
  that it gave to a `singledispatch` answers for its class after its `@wide.register` was taken out, and a class that was
  taken out of it, or that stands in the sketch's own file and was edited, is among the `__subclasses__()` of its base as it
  was. They were meant to be as in a sketch opened then. A test should assert that the picture is that of a fresh
  one after each of the three. Until then restart.
- A sketch that is watched is one picture for everyone who shows it, at the size told last. Two
  viewers of one address that show it at two sizes both have the size of whichever changed its view last,
  and one that has gone leaves its own behind until another tells of a view.
- The first frame of a watched sketch is drawn at its own `pixel_ratio`, since nobody can say how
  large it is shown before its size is known. What the device keeps by size it keeps for eight pictures more, so
  a sketch that then stands still holds the textures of that first size for as long as it does. They
  were meant to go with the size. A test should assert that after a change of view and one picture
  the device has no texture of the size before but the one that is still shown. Until then give a sheet too large for the device a
  `--pixel-ratio`.
- The live preview sends each frame to a browser or a window through
  the CPU: it shows a sketch as it is edited, not at the pace of a
  window that shares the sketch's device.
- A process that draws one sketch after another does not come back to the memory
  it began with. Dropping a `Session` frees the session at once, but the elements
  and values it made refer to one another and wait for Python's collector, and
  after a collection the process still holds much of what its largest still
  needed. A tall sheet drawn at a pixel ratio of two needs far more memory than
  its still holds while it is drawn. So the test that draws the still of every
  sketch in one process outgrows a machine of little memory before it ends, while
  the same sketches drawn a few to a process pass. What holds the memory is not
  found. A session that is dropped was meant to give back what it held. A test
  should assert that when a still is drawn, its session dropped and the same
  still drawn again, the process is no larger after the second than after the
  first.
