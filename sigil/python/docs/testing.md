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

