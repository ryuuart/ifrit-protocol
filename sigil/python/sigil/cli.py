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
    Says what this machine has for a sketch, and how to get what it lacks.

Wherever a command but ``plates`` takes a sketch it takes a file, a folder
holding a file of its own name, or the name of a sketch the sketchbook keeps.
"""

from __future__ import annotations

import os
import sys

from . import _arguments, _native
from ._reports import names_a_line, told

__all__ = ["main"]


def main(arguments: list[str] | None = None) -> int:
    options = _arguments.read(arguments)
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
        # An import that Python itself refuses names the module, and the refusal of what needs a package that is not installed none.
        elif (isinstance(problem, (OSError, LookupError, ValueError, _native.MissingProgramError))
              or isinstance(problem, ImportError) and problem.name is None):
            print(f"sigil: {problem}", file=sys.stderr)
        else:
            raise
        return 2


def _new(options) -> int:
    from . import sketchbook

    print(sketchbook.new(options.name, options.size, replace=options.replace))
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
    from ._checked import count

    sketch = loader.load(sketchbook.find(options.sketch))
    if options.transcript:
        return _transcribe(sketch, options)
    if options.out and _native.VideoWriter.knows(options.out):
        return _render_video(sketch, options)
    if refused := [f"--{word}" for word in ("duration", "width", "quality", "max-size") if getattr(options, word.replace("-", "_")) is not None]:
        raise ValueError(f"{' and '.join(refused)} can be said of a video or a clip, and '{options.out or sketch.name + '.png'}' is a still")
    if options.frames is not None:
        count("frames", options.frames, least=1)
    session, start = _begun(sketch, options)
    out = options.out or sketch.name + ".png"
    region = None if options.region is None else _region.read(_region.from_text(options.region), session.size)
    if options.frames is None:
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


def _begun(sketch, options):
    """A run of a sketch at the frames a second it is told, and the time that a still of it is of."""
    from .session import Session

    session = Session(sketch if options.fps is None else sketch.replace(fps=options.fps))
    return session, session.settings.capture_at if options.time is None else options.time


def _transcribe(sketch, options) -> int:
    drawn = [("--out", options.out), ("--region", options.region), ("--pixel-ratio", options.pixel_ratio), ("--frames", options.frames),
             ("--duration", options.duration), ("--width", options.width), ("--quality", options.quality), ("--max-size", options.max_size),
             ("--target", None if options.target == "auto" else options.target)]
    if refused := [flag for flag, said in drawn if said is not None]:
        raise ValueError(f"--transcript prints the whole frame as text and draws nothing, and {' and '.join(refused)} can be said only "
                         "of what is drawn: give one of them")
    session, start = _begun(sketch, options)
    sys.stdout.write(session.run_to(start).transcript())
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

    if options.command == "repl" and options.sketch and options.size:
        raise ValueError(f"--size is of a sketch started at an empty prompt, and {options.sketch} has a size of its own: give one of them")
    if options.no_preview and (idle := [flag for flag, said in (("--open", options.open), ("--port", options.port is not None)) if said]):
        raise ValueError(f"--no-preview serves no address for a browser, and {' and '.join(idle)} can be said only of one: give one of them")
    # Ahead of reading the sketch, which may take long.
    ended = _leaving.with_input() if options.until_eof else None
    if options.sketch:
        path = sketchbook.find(options.sketch)
        try:
            live = Live(path, target=options.target, pixel_ratio=options.pixel_ratio)
        except RuntimeError as problem:
            # It says already what the sketch raised.
            print(problem, file=sys.stderr)
            return 2
    else:
        settings = {"size": options.size} if options.size else {}
        live = Live(sketch=loader.empty(**settings), target=options.target, pixel_ratio=options.pixel_ratio)
        live.namespace.update(vocabulary())

    # A program that started this one and named the port knows where its frames are, and tells the person itself.
    told_already = options.until_eof and bool(options.port)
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
        port = 8765 if options.port is None else options.port
        try:
            preview = Preview(port)
        except OSError as problem:
            raise OSError(f"no preview can be served at port {port}: {problem.strerror}; give another with --port, or 0 for any that is free") from None
        hosts.append(preview)
        if not told_already:
            print(f"showing {live.session.sketch.name} at {preview.url}", file=sys.stderr)
        if advice:
            print(advice, file=sys.stderr)
        if options.open:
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
    from . import _machine

    _machine.report()
    return 0
