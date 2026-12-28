# Running one: `sigil.session`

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

## Known limits

- `sigil.render(...)` leaves the sketch as it stands once the still is drawn, so nothing given
  to `on_cleanup` is called: a program that a sketch started goes on, and a lamp that was to
  be put out stays lit. It was meant to end the sketch, as a session that is finished does. A
  test should assert that a still of a sketch that gave a function to `on_cleanup` has called
  it once. Until then make the still by a `Session` and call its `finish()`.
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
