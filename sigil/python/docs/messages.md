# Messages from outside: `sigil.feed`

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
  `@use_frame`, as [*A sketch that is a function*](sketch/function.md) lists. What the function writes is in the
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

## Known limits

- A feed that a saved version opens only as a frame of it is made, in a row that a function
  under `@use_frame` brought about, is handed no line, since those are matched as the body has run. On an address that
  the version before still holds it warns that it did not open, and opens within a second
  once that has ended. It was meant to take the line over. A test should assert that
  of messages sent all the while each is heard once where such a row was there before the save too.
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
