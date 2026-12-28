# A sketch that is a function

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
[*Values that change*](../signals.md) tells of. It is the very same live value each time a save has the body run again, but where that
edited the settings in `@sketch(...)` too. `sigil.use_bounds(card)` is asked likewise, for
where a thing is seen: [*What is to follow a thing*](measuring.md), below.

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
  `dot.bounds`, and what else is worked out of it is told of below, under [*Where a
  thing is*](measuring.md). A few are read as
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
   called, as [*What a thing hears*](events.md) tells. Everything is still where the last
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
and its bodies are things that are assigned to as these are: [*A scene in a
sketch that is a function*](../scenes.md), under [*Worlds*](../worlds.md), tells of it.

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
  told under [*A list and a condition*](../elements/over-time.md#a-list-and-a-condition).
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
save: [*Messages from outside*](../messages.md). `sigil.on_cleanup(function)` has a function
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

## Known limits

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
- A thing of the tree that is assigned to on another thread than the sketch's takes the value in
  silence, and a frame that is being made at that moment may show it, half show it or miss it. It was meant
  to refuse, as a signal does. A test should assert that `label.content = "on air"` on another thread raises
  `RuntimeError` naming the thread and `Feed`, and leaves `label.content` as it was.
