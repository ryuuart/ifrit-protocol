# The command line

`python -m sigil --help` says where to begin, and `python -m sigil COMMAND --help` what
a command does, what each of its options means and how it is typed, with examples. In
short:

```
python -m sigil render SKETCH [-o OUT] [--time T] [--pixel-ratio R]      a still, a video or a clip as OUT ends
                              [--region X,Y,WIDTH,HEIGHT|SELECTOR] [--target auto|cpu|device]
                              [--frames N] [--fps F]
                              [--duration S] [--width W] [--quality Q] [--max-size SIZE]      of a video or a clip
python -m sigil render SKETCH --transcript [--time T] [--fps F]          the frame as text
python -m sigil watch  SKETCH [--window | --no-window] [--port P] [--no-preview] [--open] [--out FILE] [--syphon [NAME]]
                              [--target T] [--pixel-ratio R] [--duration N] [--until-eof]
python -m sigil repl  [SKETCH] and what watch takes, but for --window and --until-eof; or with no SKETCH [--size WxH] as well
python -m sigil open   SKETCH and what watch takes, but for --window, --no-preview and --open      the preview, opened in the browser
python -m sigil new   [NAME] [--size WxH] [--replace]
python -m sigil save   SKETCH [NAME] [--replace]
python -m sigil list
python -m sigil plates PATHS... [--dir DIR] [--update]
python -m sigil info
```

`render` writes a still, with `--frames` that many numbered ones, and where
`OUT` ends in `.mp4`, `.mov` or `.webm` a video, or in `.webp` or `.gif` a
clip to share. With `--region` it writes that part of the sketch alone.
`--transcript` prints the whole frame as text and draws nothing, so beside it only
`--time` and `--fps` are taken. Of a video or
a clip it says on standard error what it came to: its pixels, its length, its
frames, its quality and its bytes. `SKETCH` is a file, a folder holding a file
of its own name, or the name of a sketch the sketchbook keeps. `new` with no
name makes one from today's date, and `list` gives each sketch's name, when it
last changed and the first line of its docstring. A mistake in a sketch is printed by
the sketch's own lines, and the command answers 2.

`info` says what the machine has for a sketch, a line for each, and answers 0 whatever
is missing: the graphics device, the page engine and the file it is in, Syphon with what
is published now, the window program, Pillow, NumPy, FFmpeg with what it writes and reads
on this system, the fonts that the tests name where the package runs from its source, and
the sketchbook. What is not there it says with what is lost by it and, where one
command mends that, the command.

## Known limits

- `sigil render` refuses some numbers by the word of Python and not by the option that was typed: `--frames 0` is told that
  "'frames' is at least 1, not 0", `--max-size 0` that "'max_size' is", and `--duration`, `--width` and `--quality` are alike, where
  `--fps 0` is told of "argument --fps". Each was meant to name its option. A test should assert that the message for each of the five
  holds the option with its dashes. Until then read the word as the option of that name.
- The name of a still is looked at only once the sketch has been drawn. So `sigil render orbit.py -o orbit.jpg` where Pillow is
  not installed runs all of the sketch up to its time and is then told to install it, and so is a name that ends in no format,
  `orbit.xyz`, refused. Both were meant to be refused first, as nothing drawn changes them. A test should assert that the body of the sketch
  is not called in either. Until then write a `.png`, or see by `sigil info` whether Pillow is there.
