# sketchbook

The window Sigil sketches run in.

```sh
sketchbook sketches/bounce.py     # runs that sketch
sketchbook sketches               # opens the folder: choose one, or start one
sketchbook                        # the same for the working directory
```

A sketch is a Python file. The window shows it running, and takes its new
code every time the file is saved, from whatever editor saved it: the
running sketch keeps its data and its clock. The file is the sketch, so
saving a sketch is saving its file and loading one is opening its file.

The program is a Bevy app that starts a Python interpreter. **Everything
a sketch is stays in Python**: `sigil.sketchbook.Sketchbook` reads the
file, runs it, reads it again when it is saved, and draws its frames, with
the same `sigil` package and the same environment `python -m sigil` uses.
Bevy opens the window, reads the pointer and the keys, shows each frame
and puts the controls beside it. The two meet in `src/book.rs`, which
calls the sketchbook's methods and turns what comes back into plain
values, and nowhere else.

## In the window

Under the frame a bar names the sketch, its clock and the frames shown a
second. Its buttons, and the keys that do the same:

| Button | Key | What it does |
| --- | --- | --- |
| sketches | Ctrl+O | shows or hides the list of the folder's sketches; choosing one runs it |
| new | Ctrl+N | writes a starter sketch into the folder as `sketch.py`, or the first of `sketch_2.py`, `sketch_3.py` and so on that is free, and runs it |
| save | Ctrl+S | writes the frame on screen as a PNG beside the sketch, named after the sketch with the first number that is free |
| restart | Ctrl+R | runs `finish`, makes a new instance and runs `setup` |
| pause, play | Ctrl+P | stops and starts the sketch's clock |

A Python file dropped on the window is opened. The list holds the files
of the folder that declare a sketch and is read again while it is shown,
so a file saved into the folder appears in it. Opening a sketch from
another folder makes that folder the list's.

The window takes the sketch's size when a sketch is opened and again when
its `size` changes; resized, it shows the frame whole, as large as fits.
The frame is drawn with as many pixels as the window shows it with, so
it stays sharp at any size and on a dense display, unless `--scale` fixes
the pixels a unit.

The pointer reaches the sketch in the sketch's own units wherever the
frame sits. A press that begins beside the frame, on a control, is not
the sketch's. Keys reach it under the names `self.context.keys` knows,
those a web page uses: the character a key types, or `Enter`,
`ArrowLeft`, `Shift`. A key pressed with Control held is the program's
and never reaches the sketch.

When the file cannot be read, or its new code raises, the report over the
bar says why, and the last code that worked keeps running until the file
is saved again. What a sketch prints goes to the terminal the program was
started from. Closing the window, or Ctrl+C in that terminal, runs the
sketch's `finish`.

## Which Python

The interpreter is the one the program was built against, and it has that
installation's packages. The `sigil` package and whatever a sketch
imports are found in a virtual environment, whose packages are added to
the interpreter's before anything is imported:

1. the one `--environment FOLDER` names;
2. else the one `VIRTUAL_ENV` names, which an activated environment sets;
3. else the nearest `.venv` at or above the sketch, the working directory
   or the program itself, in that order.

In a checkout that is `sigil/.venv`, where `maturin develop` installs the
package, and the program built here lies under `sigil/`, so it finds that
environment with nothing said, from any working directory and through a
link to it from a folder on `PATH`. The
environment must be made from the same release of Python the program was
built against (3.13 and 3.13, say): the package's extension is compiled
for one release. When the package cannot be imported the program says
which Python it runs, where it looked and what that environment holds
packages for, and exits.

A sketch that starts another Python (`sys.executable`) gets the
environment's interpreter, not this program.

## Building it

```sh
cargo build --release      # in this directory; makes target/release/sketchbook here
```

The program is built apart from the workspace of primitives, with its own
lock file, as the page engine is. Cargo gives a crate one set of features
in a build, and this program's Bevy has a window, input and a UI; built
together with the primitives, the Bevy `sigil-world` renders with, which
must open no window, would have them too. The program links none of the
primitives: it reaches them through the package, in Python.

The build links Python: the interpreter `PYO3_PYTHON` names, else that of
an activated virtual environment, else `python`, then `python3`, as found
on `PATH`. That installation must carry Python's shared library and
headers.

On Linux, install before building, here by their Debian and Ubuntu names:

| Package | For |
| --- | --- |
| `pkg-config`, `libwayland-dev`, `libxkbcommon-dev` | building the Wayland windowing |
| `python3-dev` | Python's headers and shared library, when Python is the distribution's |
| `libxkbcommon-x11-0` | keys under X11, when the program runs |
| a Vulkan driver, such as `mesa-vulkan-drivers` | drawing, when the program runs |

The window opens under X11 and under Wayland, whichever the session is. A
software Vulkan such as llvmpipe is a device: the program runs on a
machine with no graphics card, slowly.

## How it is made

- `main.rs` reads the command line, starts the book and builds the app.
- `arguments.rs` is the command line; `environment.rs` finds the virtual
  environment.
- `book.rs` is the interpreter and the `Sketchbook` object in it. Every
  call is made on the thread that started the interpreter, which is the
  one Bevy runs this program's systems on: the package's graphics device
  belongs to the thread that opened it.
- `stage.rs` turns the sketchbook once for every frame the window shows,
  handing it the input that arrived and the wall time that passed, and
  puts the pixels that come back into the one texture on screen.
  `fit.rs` is where that texture sits in the room the controls leave, and
  how a point of the window reads in the sketch's units.
- `input.rs` is the pointer, the keys and dropped files.
- `controls.rs` is the bar, the list, the report and the window's size
  and title, in Bevy's own UI.

The sketch's time is the session's: the program hands over the wall time
between two of the window's frames and the session steps the sketch's
clock with it, so a sketch runs here as it does under any other host.

## Boundary

The program knows nothing of what a sketch is. It does not parse a
sketch, reload one, keep its state, name its saved frames or write the
starter: each of those is a method of `sigil.sketchbook.Sketchbook`, and
a change to how sketches behave is made there, in Python. The controls
are for the host's own verbs. A sketch's picture never passes through
Bevy's UI, and no part of a sketch is drawn by it.

## Known limits

- A frame crosses from the package to the window as pixels through the
  CPU: the package draws on its own graphics device and the window on
  Bevy's. Sharing one device makes the frame a texture both hold.
- The program is built for one release of Python and runs sketches in an
  environment of that release only.
- The program serves no Python modules of its own: `sigil._native` is the
  extension installed in the environment, built by `maturin`. A world a
  sketch shows is rendered by that extension's Bevy, not this program's.
- It was run under X11. Wayland is built in and was not run; dropping a
  file on the window was not run under either.
- There is no editor in the window, and no control for a sketch's own
  values: a sketch is edited in an editor and its constants in its file.
- One window shows one sketch. A second window is a second `sketchbook`.
- A sketch larger than the screen opens a window larger than the screen
  where the window manager allows it.
