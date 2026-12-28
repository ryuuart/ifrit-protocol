# A video file: `sigil.video`

`sigil.video.Video(path)` is a video file, made in `setup` and kept, or in
the body of a sketch that is a function, whose picture is the frame of the sketch's present time. `sigil.video.save`
writes frames as such a file, so this program needs none to begin with:

```python
from sigil import Graphics, render_cpu, sketch
from sigil.elements import box, canvas, image
from sigil.video import Video, save

def frame(index):
    drawing = Graphics(160, 90)
    drawing.clear("#14213d")
    drawing.no_stroke()
    drawing.fill("#fca311")
    drawing.circle(20 + 4 * index, 45, 16)
    return render_cpu(drawing.finish(), 160, 90)

save((frame(index) for index in range(30)), "ball.mp4", fps=30)

@sketch(size=(640, 360))
class Plays:
    def setup(self):
        self.ball = Video("ball.mp4", loop=True, playback_rate=0.8)
        return box(
            image(self.ball, object_fit="cover", width=320, height=360),
            canvas(self.trail, width=320, height=360),
            flex_direction="row",
        )

    def trail(self, graphics):
        now = self.ball.current_time
        for index in range(4):
            graphics.image(self.ball.frame(now - 0.1 * index), 0, 90 * index, 160, 90)
```

Whatever shows a maker shows a video: a drawing with `image`, at the
video's own size or stretched to one given, or as a paint; an element or a
page with their `image`, where `object_fit` is CSS's; a composition; a
shader, as an input; a world as a material's `color_texture`. One video may
be shown in all of them at once.

**How it plays is said in the words of a web page's `<video>`.** Unasked it
starts at the sketch's time zero, runs once and holds its last frame.
`loop=True` brings it round. `playback_rate` is how many of its seconds
pass in one of the sketch's, and below 0 it runs backward. `current_time`
is where in it, in seconds, it stands at the sketch's time zero, and
`paused=True` keeps it there. All but `paused` may be given another value
later (`video.current_time = 2.5`), and `video.play()` and `video.pause()`
be called; a change takes hold in the next frame that shows the video,
which goes on from where it stands. `video.width` and `video.height` are
its pixels, `video.duration` its length in seconds, `video.fps` its frames
a second, and `video.ended` whether it has run to its end.

**`video.frame(time)` is the frame of a time you state**, in seconds of the
video, whatever the video itself is at. A time past an end is the first or
the last frame, or comes round where the video loops. Several may be shown
at once; each time shown together is read by a decoder of its own, up to
eight, so that all of them play smoothly.

**A still shows exactly the frame of its time**, every run: `render`, a
plate, `run_to` and `Session.frame` wait until it has been decoded, as every frame
of a sketch under `sigil.testing.mount` does, and
only the frames that are drawn are. **Live, nothing waits**: `watch`,
`open` and `repl` wait for the first frame a session shows, and after it
show the newest one decoded, whatever `--target` they draw with, which is the
frame of the present time unless the decoder is behind. While the clock is paused the frame of its time is
shown as soon as it has been decoded.

The frames stay on the graphics device from the decoder to the frame they
are shown in, so a video needs one, and a frame that shows one is not
drawn by `render("cpu")`. The file is opened when the video is made, stays
open as long as something holds the video, through an edit of a live
sketch that keeps its state too, and is closed after: that of a function whose
body runs again once the new run has drawn.

Which files can be read: `.mp4`, `.mov` and `.m4v` on a Mac by the system
itself, and every other, `.webm` and `.gif` among them, by the program
`ffmpeg`, as all are on another system. There is nothing to install for
Python. A file only `ffmpeg` reads is refused where that is missing, with
how to install it; a file that is not there is a `FileNotFoundError`, and
one that is no video a `ValueError`.

`sigil.video.save(frames, path, fps=60)` writes images, or the frames
of a sketch, one after another as one file, and what the path's name ends
in says which kind: `.mp4`, `.mov` with alpha, `.webm` with alpha, or a clip
to share, `.webp` with alpha or `.gif`.
Every frame is the size of the first; `size=(width, height)` says it ahead,
so that what cannot be written is refused before the first frame is made.
Unlike `render_video` it makes nothing smaller unasked.
`width=` makes the frames that many pixels wide in the file, and `quality=`
and `max_size=` say how good and how large a clip is, as they do to
`render_video`. The answer is a `sigil.video.Written`: `width`, `height`,
`fps`, `frames`, `duration`, `bytes` and, of a clip, `quality`.
A sketch as it is becomes a video with `sigil.render_video`, and `save`
takes its frames where something is to be done with them on the way:

```python
session = Session(Plays)
save((frame.draw("device") for frame in session.frames(90) if frame.index % 2 == 0), "plays.mp4", fps=30)
```

Limits: sound is neither read nor written. Of more than eight times of one
video shown in one frame, a still shows each exactly, by a seek for each
past the eighth, and a live frame shows some of them as the nearest time
that is read. A video that runs backward seeks for every frame, so live it
may show fewer of them. A live
sketch started again, or a function whose body runs again, opens its files again. A file
that `save` or anything else replaces while it is open goes on as it was
until it is opened again, though a live frame then shows no more times of it
at once than it did before; one that a program writes over in place is
refused by name once the video comes round or is sent elsewhere. Of a
`.mp4`, a `.mov` and a `.webm` `save` takes how finely to code from the size
and the rate of the frames, and has no word for it.

## Known limits

- `fills.region` and `fills.frame` of a `Video` or of its `frame(time)`, and `io.to_array` of the same, raise an `AttributeError` about
  `rgba8`. Each was meant to say that it takes an `Image`. A test should assert that the message names the argument and `Image`.
- `Video(path, loop="alternate")` loops as `loop=True` does, since any word is taken for true. It was meant to be refused: there is no
  such loop. A test should assert that a `ValueError` names `loop`. Until then give `current_time` a place that goes there and back.
