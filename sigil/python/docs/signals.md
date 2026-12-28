# Values that change: `sigil.signals`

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
`Feed(source, on_message=lambda message: level.set(message.data))`, as [*Messages from outside*](messages.md) tells, where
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
of what one makes while a condition holds. [*A list and a condition*](elements/over-time.md#a-list-and-a-condition) below
tells of them.

Elements take both where a value goes, as [*An element that follows a signal*](elements/over-time.md#an-element-that-follows-a-signal)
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
`placed.repaint` or `placed.remeasure`, which [*Components*](elements/extending.md) tells of.

## Known limits

- A signal that another thread both makes and reads there, while a computed or a drawing is being worked out
  on the sketch's thread, is taken for one that this follows, so it is worked out again as that changes.
  It was meant to follow what it read itself. A test should assert that a computed which waits while another
  thread makes a signal and reads it has among its sources only those that it read. Until then a thread keeps
  what is its own in plain values.
