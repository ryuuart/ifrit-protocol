# Another program's picture: `sigil.guest`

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

## Known limits

- A guest receives through Syphon, on a Mac, and nowhere else. Its
  colour is taken to be multiplied by its alpha, which is how Syphon's
  publishers leave it.
