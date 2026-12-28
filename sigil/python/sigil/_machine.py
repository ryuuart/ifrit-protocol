"""What this machine has for a sketch to be drawn and shown with, as ``sigil info`` says it."""

from __future__ import annotations

import os

__all__ = ["report"]


def report() -> None:
    """Prints it, a line for each thing."""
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
