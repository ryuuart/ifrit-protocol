# An element over time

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

## An element that follows a signal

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

## A condition, and styles that come and go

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

## A child that is a signal or a computed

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

## A list and a condition

`each(items, component)` is a row for every item of a list, and
`when(condition, component)` is there while a condition holds. A *component* is a
function from data to whatever a child may be. Both answer a computed, so they
stand wherever a child does. In the body of a sketch that is a function each row
is a component whose body runs once, as [*A sketch that is a function*](../sketch/function.md) above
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
a value that the layout refuses, as [*A sketch that is a function*](../sketch/function.md) tells. Given to either, a function that is not a computed is refused,
`each(lambda: ..., card)`, and so is an element where the component goes, which is
given without calling it.

**In a `draw`,** which describes everything in every frame, write
`[card(item) for item in items]`. An `each` called there is a new one in each
frame and makes every row anew, which shows the same and costs more.

## Known limits

- A change that jumps as it begins, one with a delay below 0 or an easing such as
  `steps(4, start)`, is asked in the function that stated it as it was before the
  jump, which the picture of that frame shows already. It was meant to be where
  that picture has it. A test should assert that with `transition="left 1s linear
  -500ms"` and `dot.left = 100` the function that assigned it is told of 50. In
  every frame after that one the answer is what is shown.
- A `transition` of `corner_shape` from one word to another, `"round"` to `"scoop"`, is there at once, where one from 1 to -1, the numbers that
  the two stand for, goes through all between. The words were meant to go as their numbers do. A test should assert that half
  way the two are one picture. Until then state the numbers, those of `superellipse()`.
- A function given as a `filter` or a `backdrop_filter` is not run again as a signal that it reads is written: with
  `filter=lambda drawing: filters.blur(drawing, level())` the picture stays as `level` had it at first, no new one is made, and
  nothing is said. It was meant to be followed, as a `canvas` follows what it reads, or to be warned of. A test should assert that after
  `level.set(6)` the next frame has a picture, with the edge of the box blurred. Until then read the signal in a computed that
  answers the function: `filter=computed(lambda: (lambda drawing, by=level(): filters.blur(drawing, by)))`.
- A transition that names `variables`, `transition="variables 1s"`, is taken and moves nothing: what
  wears the variable has the new value at once. It was meant to be refused, as `"--ink 1s"` is, or to move them. A test
  should assert the one or the other. Until then name the declarations that wear it, on each thing that does.
- A `border_radius` under way from a length to a percentage changes at once,
  as every length and percentage neither of which is zero does: from 8 to
  `"50%"` a box is round in one step. It was meant to pass through both added
  up, as CSS mixes the two by `calc()`. A test should assert that half way
  from 8 to `"50%"` a box 100 square has corners of a radius of 29. Until
  then state both ends in units, 50 for that box.
