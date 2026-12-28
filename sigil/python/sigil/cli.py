"""The command line: ``python -m sigil`` or ``sigil``.

``render``
    Writes a still of a sketch, a run of frames, a video, or a clip to share.
``watch``
    Runs a sketch and shows it, reading it again on every save: in a window,
    where a person typed the command at a terminal and ``sigil-window`` is
    found, and otherwise at an address for a browser.
``repl``
    The same at an address for a browser, with a prompt inside the running
    sketch.
``new``
    Keeps a starter sketch in the sketchbook under a name, or under one
    made from today's date.
``save``
    Keeps a copy of a sketch file in the sketchbook.
``open``
    Runs a sketch as ``watch`` does and opens its preview in the browser.
``list``
    Names the sketches the sketchbook keeps, each with when it last changed
    and the first line of its docstring.
``plates``
    Checks sketches against the stills kept beside them.
``info``
    Says what this machine draws with and where its sketchbook is.

Wherever a command takes a sketch it takes a file, a folder holding a
file of its own name, or the name of a sketch the sketchbook keeps.
"""

from __future__ import annotations

import argparse
import os
import sys

from . import _native
from ._reports import names_a_line, told

__all__ = ["main"]


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sigil", description="Run and render Sigil sketches.")
    commands = parser.add_subparsers(dest="command", required=True)

    render = commands.add_parser("render", help="write a still, a run of frames, a video or a clip to share")
    render.add_argument("sketch")
    render.add_argument("-o", "--out", help="the file to write: a video where the name ends in .mp4, .mov or .webm, a clip to "
                                            "share where it ends in .webp or .gif, and a still otherwise; stills of --frames are numbered before the extension")
    render.add_argument("--time", type=float, help="seconds on the sketch's clock; when left out its capture_at for a still, and "
                                                   "0 for the first of several frames")
    render.add_argument("--pixel-ratio", type=float, help="pixels a unit; the sketch's own when left out")
    render.add_argument("--region", metavar="X,Y,WIDTH,HEIGHT", help="write this part of the sketch alone, in the sketch's units; or a "
                                                                     "selector such as .title, for where the box of the first element it finds is")
    render.add_argument("--target", default="auto", choices=("auto", "cpu", "device"))
    render.add_argument("--frames", type=int, help="write this many frames, one a step of the sketch's clock")
    render.add_argument("--duration", type=float, help="how many seconds of the sketch a video or a clip shows; as long as the "
                                                       "sketch says it runs when left out, or 4 of a clip where it does not say")
    render.add_argument("--fps", type=float, help="frames a second; the sketch's own when left out, and of a clip at most 30")
    render.add_argument("--width", type=int, help="how many pixels wide a video or a clip is, in place of --pixel-ratio; "
                                                  "of a clip at most 640 when both are left out; of a --region, how wide that is")
    render.add_argument("--quality", type=float, help="how good a clip is, from 0, the smallest file, to 1; 0.75 when left out")
    render.add_argument("--max-size", metavar="SIZE", help="how large the file of a clip may be, such as 2MB; it is made less good, "
                                                           "then of fewer frames, then narrower until it is no larger")
    render.add_argument("--transcript", action="store_true", help="print the frame as text instead of drawing it")

    for name, summary in (("watch", "show a sketch in a window, or in a browser, and reload it on save"),
                          ("open", "the same in the default browser"),
                          ("repl", "show a sketch in a browser and open a prompt inside it")):
        live = commands.add_parser(name, help=summary)
        live.add_argument("sketch", nargs="?" if name == "repl" else None)
        if name == "watch":
            live.add_argument("--window", action=argparse.BooleanOptionalAction,
                              help="show the sketch in a window, or in none but at an address for a browser; when neither is "
                                   "said, in a window where a person typed this at a terminal and sigil-window is found, "
                                   "unless --open, --port, --no-preview, --duration or --until-eof is given")
        live.add_argument("--port", type=int, help="the port the preview is served on; 8765 when left out")
        live.add_argument("--no-preview", action="store_true", help="serve no browser preview")
        live.add_argument("--open", action="store_true", help="open the preview in the default browser")
        live.add_argument("--out", help="also keep this PNG up to date with the latest frame")
        live.add_argument("--syphon", nargs="?", const="", action="append", metavar="NAME",
                          help="also offer each frame, as a texture, to the programs on this Mac that read "
                               "Syphon, under NAME or else the sketch's name")
        live.add_argument("--target", default="live", choices=("live", "auto", "cpu", "device"))
        live.add_argument("--pixel-ratio", type=float, help="pixels a unit; the sketch's own when left out")
        live.add_argument("--size", help="WIDTHxHEIGHT of a sketch started at an empty prompt")
        live.add_argument("--duration", type=float, help="stop after this many seconds, for scripts")
        if name != "repl":
            live.add_argument("--until-eof", action="store_true",
                              help="stop when standard input ends, for a program that started this one "
                                   "and holds the other end")

    new = commands.add_parser("new", help="keep a starter sketch in the sketchbook")
    new.add_argument("name", nargs="?", help="the name to keep it under; one made from today's date when left out")
    new.add_argument("--size", default="640x420", help="WIDTHxHEIGHT of the sketch")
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
    # Called with arguments, this is a part of the program that called it, and not the command that somebody ran.
    options.is_the_command = arguments is None
    try:
        return {"render": _render, "watch": _watch, "open": _live, "repl": _live, "new": _new, "save": _save,
                "list": _list, "plates": _plates, "info": _info}[options.command](options)
    except KeyboardInterrupt:
        return 130
    except Exception as problem:
        # What a sketch raised is told by its own lines, and anything else but a refusal is this program's own failure.
        if names_a_line(problem):
            print(told(problem), file=sys.stderr)
        elif isinstance(problem, (OSError, LookupError, ValueError, _native.MissingProgramError)):
            print(f"sigil: {problem}", file=sys.stderr)
        else:
            raise
        return 2


def _size(text: str) -> tuple[float, float]:
    width, _, height = text.lower().partition("x")
    return float(width), float(height)


def _new(options) -> int:
    from . import sketchbook

    print(sketchbook.new(options.name, _size(options.size), replace=options.replace))
    return 0


def _save(options) -> int:
    from . import sketchbook

    print(sketchbook.save(options.sketch, options.name, replace=options.replace))
    return 0


def _list(options) -> int:
    import time

    from . import sketchbook

    kept = sketchbook.entries()
    width = max((len(entry.name) for entry in kept), default=0)
    for entry in kept:
        changed = time.strftime("%Y-%m-%d %H:%M", time.localtime(entry.modified))
        print(f"{entry.name:{width}}  {changed}  {entry.summary}".rstrip())
    print(f"{len(kept)} sketch{'' if len(kept) == 1 else 'es'} kept in {sketchbook.directory()}", file=sys.stderr)
    return 0


def _render(options) -> int:
    from . import _region, io, loader, sketchbook
    from .session import Session

    sketch = loader.load(sketchbook.find(options.sketch))
    if options.out and _native.VideoWriter.knows(options.out) and not options.transcript:
        return _render_video(sketch, options)
    if refused := [f"--{word}" for word in ("duration", "width", "quality", "max-size") if getattr(options, word.replace("-", "_")) is not None]:
        raise ValueError(f"{' and '.join(refused)} can be said of a video or a clip, and '{options.out or sketch.name + '.png'}' is a still")
    if options.fps:
        sketch = sketch.replace(fps=options.fps)
    session = Session(sketch)
    start = session.settings.capture_at if options.time is None else options.time
    if options.transcript:
        if options.region is not None:
            raise ValueError("--region is the part of a sketch to draw, and --transcript prints the whole frame as text: give one of them")
        sys.stdout.write(session.run_to(start).transcript())
        return 0
    out = options.out or sketch.name + ".png"
    region = None if options.region is None else _region.read(_region.from_text(options.region), session.size)
    if not options.frames:
        io.save(session.run_to(start, options.pixel_ratio).render(options.target, options.pixel_ratio, region), out)
        print(out)
        return 0
    stem, extension = os.path.splitext(out)
    for number, frame in enumerate(session.frames(options.frames, options.time, options.pixel_ratio), start=1):
        # An element is looked for in the first, and the others are of the same part.
        region = None if region is None else frame._rectangle(region)
        io.save(frame.render(options.target, options.pixel_ratio, region), f"{stem}_{number:04d}{extension}")
    print(f"{stem}_0001{extension} to {stem}_{options.frames:04d}{extension}")
    return 0


def _render_video(sketch, options) -> int:
    from sigil import render_video
    from sigil._region import from_text

    def progress(written: int, total: int) -> None:
        print(f"\rframe {written} of {total}", end="", file=sys.stderr, flush=True)

    def attempt(number: int) -> None:
        doing = "making the clip" if number == 1 else f"making it smaller, attempt {number}"
        print(f"\r\033[K{doing}", end="", file=sys.stderr, flush=True)

    shown = sys.stderr.isatty()
    try:
        written = render_video(sketch, options.out, options.time or 0.0, frames=options.frames, duration=options.duration,
                               fps=options.fps, to=options.target, pixel_ratio=options.pixel_ratio, width=options.width,
                               quality=options.quality, max_size=options.max_size,
                               region=None if options.region is None else from_text(options.region),
                               progress_callback=progress if shown else None, attempt_callback=attempt if shown else None)
    finally:
        if shown:
            # The line is wiped, so that what is said next stands alone.
            print("\r\033[K", end="", file=sys.stderr, flush=True)
    # What it came to is said beside the name, where a program that reads the name does not find it.
    quality = "" if written.quality is None else f"quality {written.quality:.2f}, "
    print(f"{written.width} by {written.height} pixels, {written.duration:.3g} seconds, {written.frames} frames at "
          f"{written.fps:.4g} a second, {quality}{written.bytes} bytes", file=sys.stderr)
    print(options.out)
    return 0


class _Hosts:
    """Several hosts driven as one, each told with the status what the others offer.

    ``whole`` says that one of them wants every frame at the sketch's own
    size, so how large another shows it is not passed on.
    """

    def __init__(self, hosts: list, offers: dict | None = None, *, whole: bool = False):
        self.hosts = hosts
        self.offers = offers or {}
        self.whole = whole

    @property
    def closed(self) -> bool:
        return any(host.closed for host in self.hosts)

    def show(self, drawn, status) -> None:
        status = {**status, **self.offers}
        for host in self.hosts:
            host.show(drawn, status)

    def events(self) -> list[dict]:
        return [event for host in self.hosts for event in host.events() if not (self.whole and event.get("type") == "view")]

    def close(self) -> None:
        for host in self.hosts:
            host.close()


def _watch(options) -> int:
    """Leaves the sketch to the window program where a window is to be opened, and otherwise shows it here."""
    from . import _window, sketchbook

    # What is said of the preview for a browser. The window has the sketch serve one to itself, at a port of its own choosing.
    preview = [flag for flag, said in (("--open", options.open), ("--port", options.port is not None),
                                       ("--no-preview", options.no_preview), ("--until-eof", options.until_eof)) if said]
    if options.window and preview:
        raise ValueError(f"--window shows the sketch in a window, and {' and '.join(preview)} can be said only of the preview "
                         "for a browser: give one of them")
    unsaid = (options.window is None and not preview and options.duration is None and options.is_the_command
              and _window.at_a_terminal() and _window.has_a_display())
    if not (options.window or unsaid):
        return _live(options)
    try:
        program = _window.find()
    except OSError as problem:
        return _without_a_window(options, problem)
    if program is None:
        if options.window:
            raise LookupError(f"no window program was found; {_window.how_to_get_one()}")
        # Who said that there is to be no window is not told how to have one.
        return _live(options, None if _window.VARIABLE in os.environ else
                     f"no window program was found, so open that address in a browser; {_window.how_to_get_one()}")
    # A sketch that is not there is refused before a window opens for it.
    sketchbook.find(options.sketch)
    said = [("--out", options.out), *(("--syphon", name) for name in options.syphon or ()), ("--target", None if options.target == "live" else options.target),
            ("--pixel-ratio", options.pixel_ratio), ("--duration", options.duration)]
    print(f"opening {options.sketch} in a window with {program}; if none comes, --no-window serves it at an address for a browser",
          file=sys.stderr)
    told = [word for flag, value in said if value is not None for word in ([flag, str(value)] if value != "" else [flag])]
    try:
        return _window.open_on(program, options.sketch, told, in_place=options.is_the_command)
    except OSError as problem:
        return _without_a_window(options, problem)


def _without_a_window(options, problem: OSError) -> int:
    """Shows the sketch for a browser after all, unless a window was asked for in so many words."""
    if options.window:
        raise problem
    return _live(options, f"no window could be opened, so open that address in a browser: {problem}")


def _live(options, advice: str | None = None) -> int:
    """Shows a sketch until it is closed. ``advice`` is a line to say once the preview is up."""
    import time

    from . import _leaving, loader, sketchbook
    from .host.file import File
    from .host.preview import Preview
    from .live import Live, run
    from .prompt import Prompt, vocabulary

    # Ahead of reading the sketch, which may take long.
    ended = _leaving.with_input() if getattr(options, "until_eof", False) else None
    if options.sketch:
        path = sketchbook.find(options.sketch)
        try:
            live = Live(path, target=options.target, pixel_ratio=options.pixel_ratio)
        except RuntimeError as problem:
            # It says already what the sketch raised.
            print(problem, file=sys.stderr)
            return 2
    else:
        settings = {"size": _size(options.size)} if options.size else {}
        live = Live(sketch=loader.empty(**settings), target=options.target, pixel_ratio=options.pixel_ratio)
        live.namespace.update(vocabulary())

    # A program that started this one and named the port knows where its frames are, and tells the person itself.
    told_already = getattr(options, "until_eof", False) and bool(options.port)
    hosts = []
    offers = {}
    # What another program or a reader of the file is given is the whole picture, and what the window has the sketch
    # publish for the window alone may be as small as it is shown there. The window asks for that by one --syphon of its
    # own with no name, beside whatever the sketch's author asks for.
    asked = list(options.syphon or ())
    if told_already and "" in asked:
        asked.remove("")
    published = bool(asked)
    if options.syphon:
        from .host.syphon import Syphon

        if options.target not in ("live", "device"):
            print("--syphon offers a texture on the graphics device: leave --target at live, or give device",
                  file=sys.stderr)
            return 2
        try:
            syphon = Syphon(next((name for name in reversed(asked) if name), live.session.sketch.name))
        except RuntimeError as problem:
            print(f"--syphon: {problem}", file=sys.stderr)
            return 2
        # Ahead of the preview, so that a viewer told of a frame finds it published.
        hosts.append(syphon)
        offers["syphon"] = syphon.identity
        if published:
            print(f"offering {live.session.sketch.name} through Syphon as {syphon.name}", file=sys.stderr)
    if not options.no_preview:
        preview = Preview(8765 if options.port is None else options.port)
        hosts.append(preview)
        if not told_already:
            print(f"showing {live.session.sketch.name} at {preview.url}", file=sys.stderr)
        if advice:
            print(advice, file=sys.stderr)
        if options.open or options.command == "open":
            import webbrowser

            webbrowser.open(preview.url)
    if options.out:
        hosts.append(File(options.out))
    if not hosts:
        print("nothing to show the sketch on: give --out or --syphon, or leave the preview on", file=sys.stderr)
        return 2
    host = _Hosts(hosts, offers, whole=published or bool(options.out))

    prompt = None
    if options.command == "repl":
        prompt = Prompt(live, banner="A prompt inside the sketch. Its names are yours to change and "
                                     "`self` is the running instance; seek(time), pause(), play(), "
                                     "restart() and save(path) drive it; save_sketch(name) keeps "
                                     "it in the sketchbook and open_sketch(name) runs another. "
                                     "Ctrl-D leaves.")
        prompt.start()
    deadline = None if options.duration is None else time.monotonic() + options.duration
    try:
        run(live, host, prompt=prompt,
            until=lambda: (prompt is not None and prompt.closed)
            or (deadline is not None and time.monotonic() >= deadline)
            or (ended is not None and ended.is_set()))
    finally:
        host.close()
    return 0


def _plates(options) -> int:
    from . import plates

    results = plates.check(options.paths, options.dir, options.update)
    for result in results:
        print(f"{result.status:8} {result.name}" + (f"  {result.detail}" if result.detail else ""))
    failed = [result for result in results if not result.ok]
    print(f"{len(results) - len(failed)} of {len(results)} plates hold")
    return 1 if failed else 0


def _info(options) -> int:
    import platform

    import sigil
    from sigil.session import device, has_device

    print(f"sigil {sigil.__version__} on Python {platform.python_version()} ({platform.system()} {platform.machine()})")
    if has_device():
        print(f"graphics device: {device().adapter}")
    else:
        print("graphics device: none; frames whose composition needs one cannot be drawn here")
    if sigil.has_page_engine():
        print("page engine: found")
    else:
        print("page engine: not found; a sketch that makes a sigil.page.Page cannot run here until "
              "it is built or SIGIL_PAGE_ENGINE names it")
    from sigil import _native, _window, guest, sketchbook

    if _native.Syphon.available():
        offered = [f"'{name}' from {application}" if name else f"{application}'s"
                   for name, application in guest.publications(wait=0.5)]
        print("Syphon: found; published on this machine now: " + (", ".join(offered) or "nothing"))
    else:
        print("Syphon: not found; frames are not shared with other programs as textures here")
    try:
        if window := _window.find():
            print(f"window: {window}")
        elif _window.VARIABLE in os.environ:
            print(f"window: none is opened, since {_window.VARIABLE} is set to nothing")
        else:
            print(f"window: no program for one was found; {_window.how_to_get_one()}")
    except FileNotFoundError as problem:
        print(f"window: {problem}")
    print(f"sketchbook: {sketchbook.directory()} ({len(sketchbook.entries())} kept)")
    print("reference rasteriser: CPU, the same pixels on every machine")
    return 0
