"""What the command line takes: its commands, their arguments, and what the help says of each."""

from __future__ import annotations

import argparse
import math

from . import sketchbook

__all__ = ["read"]


def read(arguments: list[str] | None = None) -> argparse.Namespace:
    """The options of a command line, that of this process when none is given. A wrong one ends the program with status 2."""
    parser = argparse.ArgumentParser(prog="sigil", description="Run and render Sigil sketches.")
    commands = parser.add_subparsers(dest="command", required=True)

    render = commands.add_parser("render", help="write a still, a run of frames, a video or a clip to share")
    render.add_argument("sketch")
    render.add_argument("-o", "--out", help="the file to write: a video where the name ends in .mp4, .mov or .webm, a clip to "
                                            "share where it ends in .webp or .gif, and a still otherwise; stills of --frames are numbered before the extension")
    render.add_argument("--time", type=_from_zero, help="seconds on the sketch's clock; when left out its capture_at for a still, and "
                                                   "0 for the first of several frames")
    render.add_argument("--pixel-ratio", type=_above_zero, help="pixels a unit; the sketch's own when left out")
    render.add_argument("--region", metavar="X,Y,WIDTH,HEIGHT", help="write this part of the sketch alone, in the sketch's units; or a "
                                                                     "selector such as .title, for where the box of the first element it finds is")
    render.add_argument("--target", default="auto", choices=("auto", "cpu", "device"))
    render.add_argument("--frames", type=int, help="write this many frames, one a step of the sketch's clock")
    render.add_argument("--duration", type=float, help="how many seconds of the sketch a video or a clip shows; as long as the "
                                                       "sketch says it runs when left out, or 4 of a clip where it does not say")
    render.add_argument("--fps", type=_above_zero, help="frames a second; the sketch's own when left out, and of a clip at most 30")
    render.add_argument("--width", type=int, help="how many pixels wide a video or a clip is, in place of --pixel-ratio; "
                                                  "of a clip at most 640 when both are left out; of a --region, how wide that is")
    render.add_argument("--quality", type=float, help="how good a clip is, from 0, the smallest file, to 1; 0.75 when left out")
    render.add_argument("--max-size", metavar="SIZE", help="how large the file of a clip may be, such as 2MB; it is made less good, "
                                                           "then of fewer frames, then narrower until it is no larger")
    render.add_argument("--transcript", action="store_true", help="print the frame as text instead of drawing it")

    lives = {}
    for name, summary in (("watch", "show a sketch in a window, or in a browser, and reload it on save"),
                          ("open", "the same in the default browser"),
                          ("repl", "show a sketch in a browser and open a prompt inside it")):
        live = lives[name] = commands.add_parser(name, help=summary)
        # Left out it is refused below, where what was taken for the name after --syphon is known.
        live.add_argument("sketch", nargs="?")
        if name == "watch":
            live.add_argument("--window", action=argparse.BooleanOptionalAction,
                              help="show the sketch in a window, or in none but at an address for a browser; when neither is "
                                   "said, in a window where a person typed this at a terminal and sigil-window is found, "
                                   "unless --open, --port, --no-preview, --duration or --until-eof is given")
        live.add_argument("--port", type=_port, help="the port the preview is served on; 8765 when left out")
        if name == "open":
            live.set_defaults(open=True, no_preview=False)
        else:
            live.add_argument("--no-preview", action="store_true", help="serve no browser preview")
            live.add_argument("--open", action="store_true", help="open the preview in the default browser")
        live.add_argument("--out", help="also keep this PNG up to date with the latest frame")
        live.add_argument("--syphon", nargs="?", const="", action="append", metavar="NAME",
                          help="also offer each frame, as a texture, to the programs on this Mac that read "
                               "Syphon, under NAME or else the sketch's name")
        live.add_argument("--target", default="live", choices=("live", "auto", "cpu", "device"))
        live.add_argument("--pixel-ratio", type=_above_zero, help="pixels a unit; the sketch's own when left out")
        live.add_argument("--duration", type=float, help="stop after this many seconds, for scripts")
        if name == "repl":
            live.add_argument("--size", type=_size, help="WIDTHxHEIGHT of a sketch started at an empty prompt")
            live.set_defaults(until_eof=False)
        else:
            live.add_argument("--until-eof", action="store_true",
                              help="stop when standard input ends, for a program that started this one "
                                   "and holds the other end")

    new = commands.add_parser("new", help="keep a starter sketch in the sketchbook")
    new.add_argument("name", nargs="?", help="the name to keep it under; one made from today's date when left out")
    new.add_argument("--size", type=_size, default="640x420", help="WIDTHxHEIGHT of the sketch")
    new.add_argument("--replace", action="store_true", help="write over a sketch already kept under the name")

    save = commands.add_parser("save", help="keep a copy of a sketch file in the sketchbook")
    save.add_argument("sketch")
    save.add_argument("name", nargs="?", help="the name to keep it under; the file's own when left out")
    save.add_argument("--replace", action="store_true", help="write over a sketch already kept under the name")

    commands.add_parser("list", help="name the sketches the sketchbook keeps")

    plates = commands.add_parser("plates", help="check sketches against their plates")
    plates.add_argument("paths", nargs="+", help="sketch files, or folders of them")
    plates.add_argument("--dir", help="where the plates are; a plates folder beside each sketch when left out")
    plates.add_argument("--update", action="store_true",
                        help="record plates that are missing and replace those that differ")

    commands.add_parser("info", help="say what this machine draws with")

    options = parser.parse_args(arguments)
    if options.command in lives:
        _place_sketch(lives[options.command], options)
    return options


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
        parser.error("the following arguments are required: sketch")


def _is_a_sketch(name: str) -> bool:
    try:
        return bool(name and sketchbook.find(name))
    except FileNotFoundError:
        return False
