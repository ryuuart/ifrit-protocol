"""What the command line takes: its commands, their arguments, and what the help says of each."""

from __future__ import annotations

import argparse
import math

from . import sketchbook

__all__ = ["read"]


def read(arguments: list[str] | None = None) -> argparse.Namespace:
    """The options of a command line, that of this process when none is given. A wrong one ends the program with status 2."""
    parser = argparse.ArgumentParser(
        prog="sigil", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Run and render Sigil sketches. A sketch is a Python file that says what is drawn,\n"
                    "and it is drawn again on every save while it is shown.",
        epilog="""\
where to begin:
  sigil info                        what this machine has, and how to get what it lacks
  sigil new orbit                   keep a sketch to start from, and say which file it is
  sigil watch orbit                 show it, and see each save of its file

`sigil COMMAND --help` says what a command does and what it takes, with examples.
Where there is no `sigil` on the PATH, `python -m sigil` is the same.""")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND", title="commands")
    _add_render(commands)
    lives = {name: _add_live(commands, name) for name in ("watch", "open", "repl")}
    _add_sketchbook(commands)
    _add_plates(commands)
    _command(commands, "info", "say what this machine has for a sketch, and how to get what it lacks", """\
Says what this machine has for a sketch to be drawn, shown and written with, a
line for each thing: the graphics device, the page engine, Syphon, the window
program, Pillow, NumPy, FFmpeg, the fonts of the tests and the sketchbook. Of what is
not there it says what is lost by it and how to get it. It writes nothing.""", "  sigil info")
    options = parser.parse_args(arguments)
    if options.command in lives:
        _place_sketch(lives[options.command], options)
    return options


def _command(commands, name: str, summary: str, description: str, examples: str, *, where: str = "", **more) -> argparse.ArgumentParser:
    """A command, whose description and examples keep the lines they are written in. ``where`` says where the examples are typed."""
    return commands.add_parser(name, help=summary, description=description, epilog=f"examples{where}:\n{examples}",
                               formatter_class=argparse.RawDescriptionHelpFormatter, **more)


_BESIDE_ORBIT = ", in a folder that holds the sketch orbit.py"

#: What each command that takes a sketch says of it.
_SKETCH = {"metavar": "SKETCH", "help": "a sketch's file, a folder that holds a file of its own name, or the name of a sketch in the sketchbook"}


def _the_sketchbook() -> str:
    return ("\n\nThe sketchbook is a folder of sketches that go by a name, which `sigil new` and\n`sigil save` keep there "
            f"and `sigil list` names. It is\n  {sketchbook.directory()}\nand is another where SIGIL_SKETCHBOOK is set to one.")


def _add_render(commands) -> None:
    render = _command(commands, "render", "write a still, a run of frames, a video or a clip to share", """\
Draws a sketch without showing it and writes a file. With nothing more said it is
a still: a PNG in this folder, named for the sketch's function or class. What -o ends
in says what is written, so a name that ends in .webp or .gif makes a moving clip, and
not a still.
It prints the name of what it wrote.""", """\
  sigil new orbit                                     a sketch for the lines below
  sigil render orbit -o orbit.png                     a still
  sigil render orbit -o part.png --region 160,0,320,420 --pixel-ratio 2
  sigil render orbit -o orbit.mp4 --duration 4        a video
  sigil render orbit -o orbit.webp --max-size 2MB     a clip to share""" + _the_sketchbook(),
                      usage="sigil render SKETCH [-o OUT] [option ...]")
    render.add_argument("sketch", **_SKETCH)
    render.add_argument("-o", "--out", help="the file to write: a video where the name ends in .mp4, .mov or .webm, a clip to "
                                            "share where it ends in .webp or .gif, and otherwise a still, a .png or what Pillow "
                                            "writes, such as .jpg; the name of the sketch's function or class and .png when left out")

    drawn = render.add_argument_group("what is drawn")
    drawn.add_argument("--time", type=_from_zero, metavar="SECONDS",
                       help="when on the sketch's clock a still is taken, or the first of several frames, of a video or of a "
                            "clip; when left out the sketch's capture_at for a still, and 0 for the others")
    drawn.add_argument("--fps", type=_above_zero, metavar="FRAMES", help="frames a second that the sketch runs at; its own when left "
                                                                         "out, of which a clip has at most 30")
    drawn.add_argument("--region", metavar="X,Y,WIDTH,HEIGHT", help="write this part of the sketch alone, in the sketch's units; or a "
                                                                    "selector such as .title, for where the box of the first element it finds is")
    drawn.add_argument("--pixel-ratio", type=_above_zero, metavar="PIXELS", help="pixels a unit; the sketch's own when left out")
    drawn.add_argument("--target", default="auto", choices=("auto", "cpu", "device"),
                       help="what draws it. cpu: the reference rasteriser, which gives the same pixels on every machine and cannot draw "
                            "a blur, a shader, feedback or a world. device: the graphics device, which draws everything. auto, when left "
                            "out: cpu for a still or a frame that it can draw, and the device otherwise; for a video or a clip the "
                            "device wherever there is one")

    still = render.add_argument_group("a still")
    still.add_argument("--transcript", action="store_true", help="print the frame as text, each thing that is drawn on a line, and draw "
                                                                 "nothing; only --time and --fps are taken beside it")

    several = render.add_argument_group("several frames")
    several.add_argument("--frames", type=int, metavar="COUNT", help="write this many frames, one a step of the sketch's clock: a still "
                                                                     "of each, numbered before the extension as in orbit_0001.png, or "
                                                                     "one video or clip of so many")

    moving = render.add_argument_group("a video or a clip to share", """\
An .mp4 has no clear pixels and an even number each way, a .mov is large and for
editing, and a .webm and a clip can be seen through. A clip is small and loops:
it takes --quality and --max-size, which a video does not. `sigil info` says
which of them need FFmpeg here.""")
    moving.add_argument("--duration", type=float, metavar="SECONDS", help="how much of the sketch it shows; as long as the sketch says it "
                                                                          "runs when left out, or 4 of a clip where it does not say")
    moving.add_argument("--width", type=int, metavar="PIXELS", help="how wide it is, in place of --pixel-ratio, or with --region how wide "
                                                                    "that part is; of a clip at most 640 when both are left out")
    moving.add_argument("--quality", type=float, metavar="0..1", help="how good a clip is, from 0, the smallest file, to 1; 0.75 when left out")
    moving.add_argument("--max-size", metavar="SIZE", help="how large the file of a clip may be, such as 2MB; it is made less good, "
                                                           "then of fewer frames, then narrower until it is no larger")


#: The summary, the description and the examples of each command that shows a sketch while it runs.
_LIVES = {
    "watch": ("show a sketch in a window, or in a browser, and reload it on save", """\
Runs a sketch and shows it, and reads its file again on every save. It opens a window
where you type it at a terminal and the window program is found, and otherwise
prints an address to open in a browser. It ends with Ctrl-C or when the window
is closed, and writes nothing without --out.""", """\
  sigil new orbit                       a sketch for the lines below
  sigil watch orbit
  sigil watch orbit --no-window         at an address for a browser
  sigil watch orbit --syphon            offered to other programs on a Mac as well"""),
    "open": ("show a sketch in the default browser, and reload it on save", """\
Runs a sketch as `sigil watch --open` does: it shows it in the default browser and
reads its file again on every save. It ends with Ctrl-C, and writes nothing
without --out.""", """\
  sigil new orbit                       a sketch for the lines below
  sigil open orbit
  sigil open orbit --port 9000 --out latest.png"""),
    "repl": ("show a sketch in a browser and open a prompt inside it", """\
Runs a sketch, prints an address that shows it in a browser, and opens a Python
prompt inside it: what is typed there changes the sketch as it runs. With no SKETCH
it starts from an empty one, which `save_sketch("name")` keeps. It ends with Ctrl-D.""", """\
  sigil repl                            an empty sketch
  sigil repl --size 800x600 --open      one of that size, opened in the browser
  sigil new orbit                       a sketch for the line below
  sigil repl orbit"""),
}


def _add_live(commands, name: str) -> argparse.ArgumentParser:
    summary, description, examples = _LIVES[name]
    live = _command(commands, name, summary, description, examples + _the_sketchbook(),
                    usage=f"sigil {name} {'[SKETCH]' if name == 'repl' else 'SKETCH'} [option ...]")
    # Left out it is refused in _place_sketch, where what was taken for the name after --syphon is known.
    live.add_argument("sketch", nargs="?", metavar="SKETCH", help=_SKETCH["help"] + ("; an empty sketch when left out" if name == "repl" else ""))

    shown = live.add_argument_group("where it is shown")
    if name == "watch":
        shown.add_argument("--window", action=argparse.BooleanOptionalAction,
                           help="show the sketch in a window, or in none but at an address for a browser; when neither is "
                                "said, in a window where a person typed this at a terminal and sigil-window is found, "
                                "unless --open, --port, --no-preview, --duration or --until-eof is given")
    shown.add_argument("--port", type=_port, help="the port of the address for a browser, and 0 for any that is free; 8765 when left out")
    if name == "open":
        live.set_defaults(open=True, no_preview=False)
    else:
        shown.add_argument("--open", action="store_true", help="open that address in the default browser")
        shown.add_argument("--no-preview", action="store_true", help="serve no address for a browser, where --out or --syphon is enough")
    shown.add_argument("--out", metavar="FILE", help="also keep this PNG up to date with the latest frame")
    shown.add_argument("--syphon", nargs="?", const="", action="append", metavar="NAME",
                       help="also offer each frame, as a texture, to the programs on this Mac that read "
                            "Syphon, under NAME or else the sketch's name; write it after SKETCH")

    drawn = live.add_argument_group("what is drawn")
    if name == "repl":
        drawn.add_argument("--size", type=_size, metavar="WIDTHxHEIGHT", help="the size of the empty sketch, such as 800x600; one that is "
                                                                              "named has its own")
    drawn.add_argument("--pixel-ratio", type=_above_zero, metavar="PIXELS", help="pixels a unit; the sketch's own when left out")
    drawn.add_argument("--target", default="live", choices=("live", "auto", "cpu", "device"),
                       help="what draws it. live, when left out: the graphics device if there is one, and otherwise the fast route on "
                            "the processor. device: the graphics device. cpu: the reference rasteriser, which gives the same pixels on "
                            "every machine, slowly, and cannot draw a blur, a shader, feedback or a world. auto: cpu for a frame that "
                            "it can draw, and the device otherwise")

    ends = live.add_argument_group("when it ends")
    ends.add_argument("--duration", type=float, metavar="SECONDS", help="stop after this many, for scripts")
    if name == "repl":
        live.set_defaults(until_eof=False)
    else:
        ends.add_argument("--until-eof", action="store_true",
                          help="stop when standard input ends, for a program that started this one "
                               "and holds the other end")
    return live


def _add_sketchbook(commands) -> None:
    new = _command(commands, "new", "keep a starter sketch in the sketchbook", """\
Writes a small sketch that runs, to start from, and keeps it in the sketchbook under
NAME. It prints the file it wrote, which is yours to edit. Where another command takes
a SKETCH, the name will do.""", """\
  sigil new orbit
  sigil new poster --size 800x1200
  sigil new                             under a name made from today's date""" + _the_sketchbook())
    new.add_argument("name", nargs="?", metavar="NAME", help="the name to keep it under; one made from today's date when left out")
    new.add_argument("--size", type=_size, default="640x420", metavar="WIDTHxHEIGHT", help="the size of the sketch, in its units; 640x420 when left out")
    new.add_argument("--replace", action="store_true", help="write over a sketch already kept under the name")

    save = _command(commands, "save", "keep a copy of a sketch file in the sketchbook", """\
Copies a sketch, and what it imports from beside itself, into the sketchbook, so that
its name will do from any folder. It prints the file it wrote. The original stays,
and a change to one of the two is none to the other.""", """\
  sigil save orbit.py                   under the name orbit
  sigil save orbit.py rings             under another
  sigil save orbit.py rings --replace   again, over what is kept there""" + _the_sketchbook(), where=_BESIDE_ORBIT)
    save.add_argument("sketch", **_SKETCH)
    save.add_argument("name", nargs="?", metavar="NAME", help="the name to keep it under; the file's own when left out")
    save.add_argument("--replace", action="store_true", help="write over a sketch already kept under the name")

    _command(commands, "list", "name the sketches the sketchbook keeps", """\
Prints a line for each sketch in the sketchbook: its name, when it last changed and
the first line of its docstring. It writes nothing.""", "  sigil list" + _the_sketchbook())


def _add_plates(commands) -> None:
    plates = _command(commands, "plates", "check sketches against their plates", """\
Draws a still of each sketch and compares it with its plate, so that a change that was
not meant is seen. It prints a line for each, and answers 1 where one differs or has
none. It writes plates with --update alone, and otherwise only the still of one that
differs, as NAME.actual.png beside its plate.

A plate is a still of a sketch that was recorded, NAME.png, with what was drawn in
it as text, NAME.txt. It is in a folder named plates beside the sketch, or in the
one that --dir names.""", """\
  sigil plates orbit.py --update        record it as it is now
  sigil plates orbit.py                 compare it with that
  sigil plates . --dir stills --update  record every sketch here, in the folder stills""",
                      where=_BESIDE_ORBIT, usage="sigil plates PATH [PATH ...] [--dir FOLDER] [--update]")
    plates.add_argument("paths", nargs="+", metavar="PATH", help="a sketch's file, or a folder, for every sketch file in it; no name in the sketchbook")
    plates.add_argument("--dir", metavar="FOLDER", help="where the plates are; a folder named plates beside each sketch when left out")
    plates.add_argument("--update", action="store_true",
                        help="record plates that are missing and replace those that differ")


def _above_zero(text: str) -> float:
    number = _number(text)
    if not 0 < number < math.inf:
        raise argparse.ArgumentTypeError(f"it takes a number more than 0, not '{text}'")
    return number


def _from_zero(text: str) -> float:
    number = _number(text)
    if not 0 <= number < math.inf:
        raise argparse.ArgumentTypeError(f"it takes a number that is 0 or more, not '{text}'")
    return number


def _number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        # No comparison holds of it.
        return math.nan


def _port(text: str) -> int:
    if text.isdecimal() and int(text) < 65536:
        return int(text)
    raise argparse.ArgumentTypeError(f"a port is a whole number from 0, for any that is free, to 65535, not '{text}'")


def _size(text: str) -> tuple[float, float]:
    width, _, height = text.lower().partition("x")
    try:
        size = float(width), float(height)
        if all(0 < side < math.inf for side in size):
            return size
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"a size is WIDTHxHEIGHT, two numbers more than 0 with an x between them, as in 640x420, not '{text}'")


def _place_sketch(parser: argparse.ArgumentParser, options: argparse.Namespace) -> None:
    """Refuses a sketch written where the name after ``--syphon`` goes, and none where the command needs one."""
    for name in options.syphon or ():
        # A name may be that of a kept sketch too, as one to publish another sketch under is, but no name ends in .py.
        if name.endswith(".py") or options.sketch is None and _is_a_sketch(name):
            parser.error(f"--syphon takes a name to publish under, and '{name}' is a sketch: "
                         f"write the sketch first, as in `{parser.prog} {name} --syphon`")
    if options.sketch is None and options.command != "repl":
        parser.error("the following arguments are required: SKETCH")


def _is_a_sketch(name: str) -> bool:
    try:
        return bool(name and sketchbook.find(name))
    except FileNotFoundError:
        return False
