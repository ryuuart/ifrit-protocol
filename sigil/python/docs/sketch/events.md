# What a thing hears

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

## Known limits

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
- A press that is let go before the next frame is seen by no function under
  `@use_frame`: `frame.pointer.pressed` is how the pointer is as the frame begins.
  It was meant to be seen in one frame, as `pointer.just_pressed` has it in a
  class. A test should assert that after `page.pointer(5, 5, True)`,
  `page.pointer(5, 5, False)` and `page.advance()` one frame function was told of a
  press. Until then a function given by `on_pointer_down` misses none. The keys are alike,
  by `on_key_down`.
