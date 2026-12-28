"""What this machine has for a sketch to be drawn, shown and written with, as ``sigil info`` says it.

What is not there is said with what is lost by it and, where one command
mends that, the command.
"""

from __future__ import annotations

import os
import platform
import re
import sys
from importlib import import_module
from pathlib import Path
from shutil import which

import sigil

from . import _native, _window, guest, sketchbook, text
from ._device import device, has_device
from ._extras import installs

__all__ = ["report"]

#: The source tree this package runs from, whose parts an installed package has none of.
_TREE = Path(__file__).resolve().parents[2]


def report() -> None:
    """Prints it, a line for each thing."""
    print(f"sigil {sigil.__version__} on Python {platform.python_version()} ({platform.system()} {platform.machine()})")
    if has_device():
        print(f"graphics device: {device().adapter}")
    else:
        print("graphics device: none; frames whose composition needs one cannot be drawn here")
    print(f"page engine: {_page_engine()}")
    print(f"Syphon: {_syphon()}")
    print(f"window: {_window_program()}")
    print(f"Pillow: {_package('PIL', 'pillow', 'no picture but a PNG is read or written here')}")
    print(f"NumPy: {_package('numpy', 'numpy', 'arrays, meshes and points need it, and many a sketch imports it')}")
    print(f"FFmpeg: {_ffmpeg()}")
    if fonts := _fonts_of_the_tests():
        print(f"fonts of the tests: {fonts}")
    print(f"sketchbook: {sketchbook.directory()} ({len(sketchbook.entries())} kept)")
    print("reference rasteriser: CPU, the same pixels on every machine")


def _page_engine() -> str:
    named = os.environ.get("SIGIL_PAGE_ENGINE")
    if sigil.has_page_engine():
        library = {"darwin": "libsigil_page_blitz.dylib", "win32": "sigil_page_blitz.dll"}.get(sys.platform, "libsigil_page_blitz.so")
        # Where it is looked for, in the same order. An extension that was built in another tree looks in that one.
        places = [Path(named)] if named else [Path(_native.__file__).parent / library, _TREE / "engines/blitz/target/release" / library]
        return ", ".join(["found", *[str(place) for place in places if place.is_file()][:1]])
    try:
        _native.check_declaration("color", "red")
        reason = "it was not there a moment ago"
    except Exception as problem:
        # It says where the engine was looked for and how to build it.
        reason = str(problem)
    return ("not found; a sketch that makes a sigil.page.Page cannot run here until it is built or SIGIL_PAGE_ENGINE names it: "
            f"{reason}{'; name one that is built, or unset the variable' if named else ''}")


def _syphon() -> str:
    if _native.Syphon.available():
        offered = [f"'{name}' from {application}" if name else f"{application}'s"
                   for name, application in guest.publications(wait=0.5)]
        return "found; published on this machine now: " + (", ".join(offered) or "nothing")
    return ("not found; frames are not shared with other programs as textures here"
            + ("; it is looked for as Syphon.framework in ~/Library/Frameworks and /Library/Frameworks, or where SIGIL_SYPHON names it"
               if sys.platform == "darwin" else ", since Syphon is of macOS alone"))


def _window_program() -> str:
    try:
        if window := _window.find():
            return window
    except FileNotFoundError as problem:
        return f"{problem}; name one that is there, or unset the variable"
    if _window.VARIABLE in os.environ:
        return f"none is opened, since {_window.VARIABLE} is set to nothing"
    return f"no program for one was found; {_window.how_to_get_one()}"


def _package(module: str, package: str, lost: str) -> str:
    try:
        return f"found, {import_module(module).__version__}"
    except ImportError:
        return f"not found; {lost}: `{installs(package)}`"


def _ffmpeg() -> str:
    # On a Mac the system itself writes and reads what it can.
    on_a_mac = sys.platform == "darwin"
    written, but = (".webm and .gif", " but .mp4, .mov and .m4v") if on_a_mac else (".mp4, .mov, .webm and .gif", "")
    if missing := [program for program in ("ffmpeg", "ffprobe") if which(program) is None]:
        mended = {"darwin": "`brew install ffmpeg`", "win32": "`winget install Gyan.FFmpeg`"}.get(
            sys.platform, "install the package ffmpeg of this system")
        return (f"not found, since the PATH has no {' and no '.join(missing)}; {written} are not written here, and no video{but} is read: "
                f"{mended}")
    return f"found, {which('ffmpeg')}; here it writes {written}, and reads every video{but}"


def _fonts_of_the_tests() -> str | None:
    folder = _TREE / "assets" / "fonts"
    # Each file is named for the family it holds, HanSans.ttf for Sigil Instrument Han Sans.
    families = ["Sigil Instrument " + re.sub(r"(?<=[a-z])(?=[A-Z])", " ", face.stem) for face in sorted(folder.glob("*.ttf"))]
    if not families:
        return None
    missing = [family for family in families if not text.installed(family)]
    if not missing:
        return f"found, all {len(families)}"
    mended = f"install the .ttf files in {folder} by hand" if sys.platform == "win32" else f"`{sys.executable} {folder / 'install.py'}`"
    return f"{len(missing)} of {len(families)} not found, {' and '.join(missing)}; nothing but the tests needs them: {mended}"
