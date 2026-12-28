# Painting steps, layouts and kinds of your own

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
[*Data in and out*](../data.md). Anything else is refused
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

## Known limits

- A signal in a `span` is followed where a text shows the span, and nowhere
  else: a kind of a sketch's own given `content=[span(level)]`, or
  `labels=[span(level)]` for a name it declares, is handed the span with the
  signal in it, and nothing is said. It was meant to find plain values there
  as everywhere. A test should assert that such a kind reads the present
  value and is painted again when it changes. Until then give it one computed
  of the whole list: `content=computed(lambda: [span(level())])`.
- A border stated with a width, one of no style among them, is refused under
  a layout of a sketch's own whose settings have no `border_width`:
  `box(border="none")` is told that `border_width` is not something a box
  declares there, though it names no width. It was meant to be taken, since
  a side of no style has none. A test should assert that a box of
  `border="none"` and one of `border_top=(2, "none", "red")` mount under
  such a layout and paint no border. Until then write `border_style="none"`,
  which is taken.
