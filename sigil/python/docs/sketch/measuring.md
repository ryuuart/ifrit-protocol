# Where a thing is, and what it touches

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
  not in it, and a large first letter has a rectangle one line tall ([*Known limits*](#known-limits)). What is put there by `left` and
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

## Known limits

- `thing.text_rects` answers the rectangle of an `initial_letter` as wide as the letter
  and one line tall, from the top of its first line, though the letter reaches down
  over as many lines as it says. A marker behind the first words so ends in the middle
  of it. It was meant to be the room the letter takes. A test should assert that with
  `span("T", initial_letter=3)` first in a text the pixels of the T lie in
  `text_rects(0, 1)[0]`. Until then make that marker as tall as the lines the letter is
  beside, which `text_rects` of the words on them says.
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
