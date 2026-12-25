# sigil-host-window

A window that shows a running sketch: the program `sigil-window`. It is
one of the places a sketch's frames can go, beside the browser preview
and a file, and it is a program apart from the Python package. The
package does not need it, does not carry it, and knows nothing of it;
the window knows only the address a running sketch serves on.

```text
sigil-window SKETCH [--python PROGRAM]
sigil-window --connect URL
```

- `sigil-window SKETCH` runs the sketch and shows it. `SKETCH` is a file,
  a folder holding a file of its own name, or the name of a sketch the
  sketchbook keeps. It is run as `PROGRAM -m sigil watch SKETCH`, where
  `PROGRAM` is the `--python` given, or else the program `SIGIL_PYTHON`
  names, or else `python3`: a Python that has the `sigil` package, such
  as a virtual environment's. The sketch is read again whenever its file
  is saved, as `watch` does, and what it prints and what goes wrong in it
  goes to the terminal the window was started from. Closing the window
  stops the sketch, and so does the window's process ending in any other
  way; the sketch's process ending closes the window.
- `sigil-window --connect URL` shows a sketch that is already running
  under `python -m sigil watch` or `repl`, at the address that command
  printed. Closing the window leaves the sketch running. A sketch that
  stops answering is waited for, and its frames resume when it is back.

The frame is fitted inside the window with its proportions kept, and the
window opens at the sketch's own size. The pointer and the keys go to the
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
sketch again from its `setup`, and Ctrl+Space pauses or plays its clock.
When the sketch fails to load, the failure is written over the bottom of
the frame and the last frame that drew stays up behind it.

## Building

```sh
cargo build --release
```

from `sigil/hosts/window`. The program lands at
`target/release/sigil-window`. It is its own workspace root with its own
`Cargo.lock` and `target/`, because the window and its input are features
of Bevy that the workspace's crates are built without, and one shared
resolution would turn them on for the Python extension too.

It needs a graphics device, which a software Vulkan such as llvmpipe is,
and an X11 or Wayland display.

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
`--syphon` when the window can read one; a sketch connected to publishes
if it was run with `--syphon`. The window shows pixels until the
renderer has drawn a frame from the publication, then stops asking for
pixels, and the sketch then reads none back. When the publication goes,
because the sketch stopped or was started again, the texture's last
frame stays up and the window asks for pixels again.

- `GET /frame?after=N&pixels=rgba8` waits for a frame newer than frame
  `N` and answers 200 with straight RGBA8 pixels, row after row from the
  top. `X-Frame` is the frame's number, `X-Width` and `X-Height` the
  pixel counts, and `X-Status` the sketch's status as percent-encoded
  JSON: `name`, `width` and `height` in units, `time`, `playing`,
  `error`, and `syphon` when the frames are published. It answers 204
  when no frame came in time, and an empty body when only the status
  changed. With `pixels=none` in place of `pixels=rgba8` the answer
  never has a body, which is how the window follows the status of a
  sketch whose frames it reads as textures.
- `POST /event` takes one JSON object: a pointer position with `inside`,
  the `button` that went down or came up there and `pressed` for which of
  the two, `null` for a move; a `wheel` with `delta_x` and `delta_y`; a key
  with `pressed`; or a command, `toggle` or `restart`.

## The pieces

- `src/link.rs` is the line to the sketch: one thread asks for frames
  and one posts input, so the window's loop never waits on the sketch.
  Of the frames that arrived since it last looked, the window takes the
  newest. Of a run of moves the last is posted, and every press, release
  and turn of the wheel is, where it was.
- `src/backend.rs` starts the sketch's process and ends it. The sketch
  is started with `--until-eof` and this program holds the other end of
  its input, so the sketch stops when this program is gone however it
  went.
- `src/shared.rs` reads the frame as a shared texture. The window and
  its renderer run apart, so one value both hold says which publication
  to read and which image to draw it into one way, and how large the
  publication's frame is and whether the image holds one the other way.
  A shared frame has its first row at the picture's bottom and its
  colour multiplied by its alpha; the renderer draws it into the image
  turned over and divided through, so the sprite is given exactly what
  the pixels would have given it.
- `src/input.rs` tells the sketch of the pointer, its buttons, the wheel
  and the keys, each as a browser would, from Bevy's one stream of
  `WindowEvent`s. It holds which keys are down, so that each comes up by the
  name it went down by.
- `src/main.rs` is the Bevy app: a sprite that shows the frame, from
  whichever of the two images holds it, and a text node for a failure.

## Known limits

- Off a Mac, and on one without Syphon, every frame crosses as pixels
  through the CPU and is uploaded again.
- A shared frame is drawn once more, into the window's own image, before
  it is shown, so that the sprite and the failure text over it are the
  same on both routes.
- The window shows one sketch and has no controls beyond its two chords:
  it does not list the sketchbook, pick a sketch or edit one.
- The pointer, its buttons, the wheel and the keys cross; touch, a pen's
  pressure and gamepads do not.

## Tests

`cargo test` runs the link against an endpoint of its own in the test,
and the placement of the frame, the names of keys and the command line
as plain functions. Nothing in the tests opens a window, so the reading
of a shared texture, which needs the renderer, is not under test here;
`sigil-syphon` tests the publication and the reading of it on a device.
