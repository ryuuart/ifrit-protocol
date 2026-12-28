# sigil-host-window

A window that shows a running sketch: the program `sigil-window`. It is
one of the places a sketch's frames can go, beside the browser preview
and a file, and it is a program apart from the Python package. The
package does not need it and does not carry it. `python -m sigil watch
SKETCH`, typed at a terminal, opens it where it finds it, and it can be
run by itself. The window knows only the command that runs a sketch and the
address that serves one.

```text
sigil-window SKETCH [--python PROGRAM] [-- WATCH OPTIONS]
sigil-window --connect URL
```

- `sigil-window SKETCH` runs the sketch and shows it. `SKETCH` is a file,
  a folder holding a file of its own name, or the name of a sketch the
  sketchbook keeps. It is run as `PYTHON -m sigil watch SKETCH`, with
  whatever follows `--` after that, such as `-- --pixel-ratio 2`. `--port`, `--no-preview`
  and `--window` are refused there: the window is where the sketch is shown, at a port it picks.
  The sketch is read again whenever its file
  is saved, as `watch` does, and what it prints and what goes wrong in it
  goes to the terminal the window was started from. Closing the window
  stops the sketch, and so does the window's process ending in any other
  way, a kill that cannot be caught among them, whatever the sketch is doing:
  it has a second to leave by itself and is ended then. The sketch's process
  ending closes the window and ends this program, which answers 1 where the sketch ended badly.
- `sigil-window --connect URL` shows a sketch that is already running
  under `python -m sigil watch --no-window` or `repl`, at the address that command
  printed. Closing the window leaves the sketch running. A sketch that
  stops answering is waited for, and its frames resume when it is back.

The Python is one that has the `sigil` package, and is the first of these
that there is; an environment is looked for as uv looks for one:

1. the program given with `--python`;
2. the program `SIGIL_PYTHON` names;
3. that of the virtual environment `VIRTUAL_ENV` names, the one that is active;
4. that of a `.venv` in the working folder, or in the nearest folder above it that has one;
5. `python3`.

The Python of an environment is `bin/python` in it, and on Windows
`Scripts\python.exe`. An environment whose folder holds no Python is passed over. Where the
Python that was run turns out to have no `sigil` package, the terminal is told which it was and
what to pass.

The frame is fitted inside the window with its proportions kept, and the
window opens at the sketch's own size. It can be zoomed and moved from there, as
is told below. The pointer and the keys go to the
sketch: the pointer in the sketch's units from its top left corner, with
each button by the number a browser's `MouseEvent.button` gives it (0 the main
one, 2 the second), the wheel in pixels as its `WheelEvent` has them, more
than 0 to the right and down, and each key under the name a browser's
`KeyboardEvent.key` gives it (`"a"`, `"Enter"`, `"ArrowLeft"`, `" "`).
All of it is told in the order it happened, so a press lands where it was made
in the middle of a fast drag.
A button let go beyond the edge of the window is told too, where the pointer
was last known to be, so a drag always ends; and every key that is down is let
go when another program takes the keyboard.
Two chords are the window's own and are not passed on: Ctrl+R starts the
sketch again from its `setup`, and Ctrl+Space pauses or plays its clock. They are
held with Ctrl on a Mac too. What moves the view is the window's own as well.
When the sketch fails to load, the failure is written over the bottom of
the frame and the last frame that drew stays up behind it.

## Zooming and moving

With Ctrl held, or Cmd on a Mac:

| Input | What it does |
| --- | --- |
| the wheel, or two fingers on a trackpad | zooms about the pointer: up is larger, down is smaller |
| a drag with the main button | moves the frame with the pointer |
| 0 | fits the whole frame in the window again |
| 1 | shows one pixel of the screen for each pixel of the picture at the sketch's own size |

A pinch on a Mac's trackpad zooms about the pointer too, with the key held or
without it. The key need not have gone down in the window: the wheel over it zooms
while another program, such as the editor, has the keyboard.

0 and 1 are the keys that type them, in the row above the letters and on the
number pad. Where that row types other characters without Shift, as a French
keyboard's does, the keys that stand where 0 and 1 are elsewhere do the same. A
number pad that moves about in place of typing numbers is the sketch's.

None of this reaches the sketch. Everything else does: the Ctrl or Cmd key
itself, and the wheel, a drag, 0 and 1 while it is up. A drag is the window's or
the sketch's by whether the key was held when the button went down, and stays so
until the button comes up. The sketch hears nothing of the pointer in a drag of
the window's, and is told where it is, as of a move, when that is over. Such a drag is over too
when another program takes the keyboard in it. The pointer is told in the sketch's units by the view
on show, so a press lands on what is seen under it. A pointer beyond the edge of
the window is over nothing, though the sketch may go on there. Where 0 or 1 puts
another place of the sketch under a pointer that stood still, the sketch is told
of that place as of a move.

The view stays as it is from frame to frame, when the file is saved, when the
sketch fails and when it is started again, so a detail can be kept in sight
while it is edited. A sketch that comes to be another size is fitted again. When
the window is resized, a fitted frame is fitted to the new size, and a zoomed
one keeps its scale and the place at the middle of the window.

The zoom has two ends. At the largest each pixel of the picture at the sketch's own size is 32 pixels of
the screen along each side, or as many as fitting it takes where that is more. At
the smallest the whole frame is fitted in the window, or shown pixel for pixel
where that is smaller. Zooming out always comes to the frame fitted, in the middle
of the window again wherever it was zoomed or dragged to, and where it can go on
from there the next turn does. A frame can be dragged out of the window altogether, and
0 brings it back.

## As fine as it is shown

The window tells the sketch how large it shows it, and the sketch draws the
whole of each frame at that size: a tall sheet fitted in the window is made with the few pixels
it has there and not with the many times more it has at its own size. So it takes less memory on
the graphics device, and a save of the file is seen sooner. What is told is how many of the
screen's pixels a unit of the sketch takes. On a screen with two pixels to one of the
window's both count.

It is told once the view has stood still for a fifth of a second, and in the middle of a zoom or a
resize as soon as the sketch is shown more than twice as large or as small as the picture on show was
made for. Until the new frame comes the window goes on showing the one it has, enlarged or
reduced, so a zoom is smooth and then comes to be sharp. Every frame lies in the same place and is
as large, whatever it was made with.

The sketch never draws finer than its own `pixel_ratio`. Beyond that the picture is
enlarged, with its pixels blended into one another. A sketch that was told `--pixel-ratio`, `--out FILE` or
`--syphon` after `--`, or that reads the frame before, draws at that one size whatever the window tells.

What a sketch means in pixels looks otherwise with fewer of them: a hairline, a
grain or a screen of fine dots is coarser or fainter on a fitted sheet than in its still. Press 1 with Ctrl or Cmd held to see it as
it is in the still.

## While there is no frame

A sketch that the window started may take a while to its first frame. Until
then the window says in grey that it is loading, and that nothing answers yet is
no error: its process is running, and if that ends, the terminal is told. Of a sketch at
an address there is only its answer to go by, so silence there is
written in the window and told to the terminal, once each time it falls and not at every try.

## Building

`uv run set_up.py`, from `sigil/`, builds it with the rest of the tree, on
every system. To build it alone:

```sh
cargo build --release
```

from `sigil/hosts/window`. The program lands at
`target/release/sigil-window`, on Windows `target\release\sigil-window.exe`, where
`watch` finds it. It is its own workspace root with its own
`Cargo.lock` and `target/`, because the window and its input are features
of Bevy that the workspace's crates are built without, and one shared
resolution would turn them on for the Python extension too.

It needs a graphics device, which a software Vulkan such as llvmpipe is,
and on Linux an X11 or Wayland display.

On a Mac the program is built with `sigil-syphon`, the workspace's crate
for a frame shared as a texture, and looks for `Syphon.framework` when
it starts. With the framework it reads the sketch's frames as textures;
without it the program runs as it does everywhere else.

## What crosses

The sketch serves HTTP on this machine only. The window asks and posts;
it holds no state of the sketch's.

A frame crosses one of two ways. Everywhere, it can cross as pixels: the
sketch reads the frame back from its graphics device and sends the
bytes, and the window uploads them to its own. On a Mac with Syphon it
crosses as a texture: the sketch publishes each frame on the graphics
device, the window's renderer reads the publication on its own device,
and no pixel of the frame passes through a CPU in either program. The
picture shown is the same either way.

A sketch that publishes says so in its status, as `syphon`, the
publication's identity. A sketch the window starts is started with
`--syphon` when the window can read one, for the window alone. A `--syphon` after `--` is said beside
that, and then the one publication is for other programs too, which are given the whole picture at the sketch's own
size. A sketch connected to publishes if it was run with `--syphon`. The window shows pixels until the
renderer has drawn a frame from the publication, then stops asking for
pixels, and the sketch then reads none back. When the publication goes,
because the sketch stopped or was started again, the texture's last
frame stays up and the window asks for pixels again.

- `GET /frame?after=N&pixels=rgba8` waits for a frame newer than frame
  `N` and answers 200 with straight RGBA8 pixels, row after row from the
  top. `X-Frame` is the frame's number, `X-Width` and `X-Height` the
  pixel counts, and `X-Status` the sketch's status as percent-encoded
  JSON: `name`, `width` and `height` in units, `time`, `playing`,
  `pixel_ratio` (how many pixels to a unit the frame was drawn with),
  `finest_pixel_ratio` (the most it would be), `error`, and `syphon` when the frames are published. It answers 204
  when no frame came in time, and an empty body when only the status
  changed. With `pixels=none` in place of `pixels=rgba8` the answer
  never has a body, which is how the window follows the status of a
  sketch whose frames it reads as textures.
- `POST /event` takes one JSON object: a pointer position with `inside`,
  the `button` that went down or came up there and `pressed` for which of
  the two, `null` for a move; a `wheel` with `delta_x` and `delta_y`; a key
  with `pressed`; a `view` with `pixel_ratio`, how many of the screen's pixels
  a unit is shown with; or a command, `toggle` or `restart`.

## The pieces

- `src/link.rs` is the line to the sketch: one thread asks for frames
  and one posts input, so the window's loop never waits on the sketch.
  Of the frames that arrived since it last looked, the window takes the
  newest. Of a run of moves the last is posted, and every press, release
  and turn of the wheel is, where it was.
- `src/backend.rs` starts the sketch's process and ends it. The sketch
  is started with `--until-eof` and this program holds the other end of
  its input, so the sketch stops when this program is gone however it
  went. That it stops though it is busy is the `watch` command's doing.
- `src/python.rs` finds the Python to run it with, and tells whether that
  has the package.
- `src/shared.rs` reads the frame as a shared texture. The window and
  its renderer run apart, so one value both hold says which publication
  to read and which image to draw it into one way, and how large the
  publication's frame is and whether the image shows it the other way.
  A publication whose frames come to be of another size goes on being shown.
  A shared frame has its first row at the picture's bottom and its
  colour multiplied by its alpha; the renderer draws it into the image
  turned over and divided through, so the sprite is given exactly what
  the pixels would have given it.
- `src/input.rs` tells the sketch of the pointer, its buttons, the wheel
  and the keys, each as a browser would, from Bevy's one stream of
  `WindowEvent`s. It holds which keys are down, so that each comes up by the
  name it went down by. Whether Ctrl or Cmd is held it takes from winit's own events, which
  Bevy passes on beside those: a window without the keyboard is told of no key, but of what
  is held with each turn of the wheel. What is meant for the view it does to the view, between one
  event and the next, and does not tell.
- `src/view.rs` is which part of the sketch is on show, and how large: fitted, or
  a scale with the point of the sketch at the window's middle. It answers how many of the
  window's pixels a unit takes and where the sketch's corner is. `src/main.rs`
  lays the picture by that answer and `src/input.rs` maps the pointer by it, so
  the two agree. A frame that crosses as pixels and one that crosses as a texture are shown on
  the same sprite, so the view is the same for both.
- `src/ratio.rs` tells the sketch how large the view shows it, and holds when
  there is something to tell: a size that has stood a moment, or one that is far
  from the picture's. A sketch that stopped answering is told again once it does.
- `src/main.rs` is the Bevy app: a sprite that shows the frame, from
  whichever of the two images holds it, and a text node for what is wrong
  or waited for. Whenever the app is to exit, by its window being closed, by Ctrl-C or by
  the sketch's end, it ends the sketch's process and then its own at once,
  without the app's shutdown: the renderer may let go of the window last, which on a
  Mac waits for the main thread, and that waits for the renderer.

## Known limits

- Off a Mac, and on one without Syphon, every frame crosses as pixels
  through the CPU and is uploaded again.
- A shared frame is drawn once more, into the window's own image, before
  it is shown, so that the sprite and the failure text over it are the
  same on both routes.
- The sketch is told how large it is shown and not which part of it, and draws
  the whole of every frame. A tall sheet zoomed in on is so made whole at the size it has there, up to
  its own `pixel_ratio`, and takes the memory and the time of that though little of it
  is in the window. A test should assert that a sketch
  zoomed in on is asked for no more pixels than the window has. Until then `-- --pixel-ratio 1` keeps a
  sheet that is too large for the device from being made so.
- The first frame comes before the window knows how large the sketch is and can tell how large it is
  shown, so it is made at the sketch's own `pixel_ratio`. A test should assert that the
  first frame of a sketch that a window starts is no larger than the screen. Until then a sheet that
  cannot be drawn so once needs `-- --pixel-ratio`.
- A sketch has one size for all who show it. Two windows on one address, or a window and a
  browser, each have the size that the last of them to change told.
- A pinch is known as one on a Mac only. On another system it is whatever that
  makes of it for a program that asks for none: a turn of the wheel, or nothing.
- On Linux what is held is known only while the window has the keyboard, so
  the wheel turned over it from another program is the sketch's, with Ctrl held
  or not.
- A drag of the frame whose release the window is never told of, though it kept the
  keyboard, goes on with the pointer until the main button is clicked again, and
  the sketch hears of no move until then. It was meant to end with the button. A
  test should assert that a move made with the button up moves no frame.
- A trackpad's scroll goes on for a while after the fingers have left it, and
  each turn of it is the window's or the sketch's by whether the key is held just
  then: a zoom ended by letting go of the key can end as a scroll of the sketch.
  It was meant to be one or the other throughout. A test should assert that of a
  scroll begun with the key held no turn reaches the sketch, though the key comes
  up in it.
- A window that is resized, and a sketch that comes to be another size, put
  another place of the sketch under a pointer that stands still, and the sketch
  hears of it only when the pointer next moves, so a turn of the wheel before then
  is taken where the pointer was. A test should assert that a move is told with
  the new place when the window is resized under a still pointer.
- The window shows one sketch and has no controls beyond its chords and its view:
  it does not list the sketchbook, pick a sketch or edit one.
- The pointer, its buttons, the wheel and the keys cross; touch, a pen's
  pressure and gamepads do not.

## Tests

`cargo test` runs the link against an endpoint of its own in the test,
the sketch's process with a program that stands in for it, one of them under a
copy of the test that is killed, and the view, what the sketch is told of input and what
it is not, the names of keys, the command line,
the choice of a Python and what the window says
as plain functions. Where the picture lies from one frame to the next, and when the sketch is told how large it is
shown, is tested in an app with no renderer, with a window that is only its numbers. That this program ends when its app exits is tested with an app that has no
window and whose shutdown never returns, in a copy of the test. That a sketch which is busy ends too is tested with the
`watch` command, in `python/tests/test_cli.py`. Nothing in the tests opens a window, so the reading
of a shared texture, which needs the renderer, is not under test here;
`sigil-syphon` tests the publication and the reading of it on a device.
