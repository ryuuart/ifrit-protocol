"""The window program, ``sigil-window``: where it is, and whether a person is there to see one.

It is a program apart, built from ``hosts/window``, and the package does
without it. It runs a sketch by the ``watch`` command itself, with the
Python that it is given.
"""

from __future__ import annotations

import os
import shutil
import sys

__all__ = ["VARIABLE", "at_a_terminal", "find", "how_to_get_one", "open_on"]

#: The variable of the environment that names the program, or with nothing in it says that there is to be none.
VARIABLE = "SIGIL_WINDOW"

_PROGRAM = "sigil-window"

#: Where this source tree has the program's source, which an installed package does not come with.
_SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "hosts", "window")


def find() -> str | None:
    """The program's file, or ``None`` where there is none.

    What ``SIGIL_WINDOW`` names is the only place looked when it is set, as a
    path or as a name on the ``PATH``. Otherwise the one that this source tree
    built goes before one on the ``PATH``, since that is of the same version
    as the package.
    """
    named = os.environ.get(VARIABLE)
    if named is None:
        return shutil.which(_PROGRAM, path=os.path.join(_SOURCE, "target", "release")) or shutil.which(_PROGRAM)
    if not named:
        return None
    program = shutil.which(os.path.expanduser(named))
    if program is None:
        raise FileNotFoundError(f"{VARIABLE} names '{named}', and no program that can be run is there")
    return program


def how_to_get_one() -> str:
    """What to do for a window where no program was found, in one line."""
    if os.path.isdir(_SOURCE):
        return f"to have a window, run `cargo build --release` in {_SOURCE}"
    return f"to have a window, build hosts/window of sigil's source and put {_PROGRAM} on the PATH, or name it in {VARIABLE}"


def at_a_terminal() -> bool:
    """Whether a person typed this command at a terminal, and not a script or another program that runs there.

    Input, output and errors are all the terminal's, which leaves out what is
    piped, captured or run with no terminal. A script that a person runs
    hands its own terminal on, so the job is looked at too: a shell makes
    each line that is typed a job of its own, whose first process leads it.
    That is this one, or the ``uv run`` that started it.
    """
    try:
        if not all(stream.isatty() for stream in (sys.stdin, sys.stdout, sys.stderr)):
            return False
    except (AttributeError, ValueError):
        # A stream that is not there or is closed is no terminal.
        return False
    if not hasattr(os, "getpgrp"):
        return True
    # `uv run` names itself in the environment of what it starts.
    return os.getpgrp() in ((os.getpid(), os.getppid()) if "UV" in os.environ else (os.getpid(),))


def open_on(program: str, sketch: str, options: list[str]) -> int:
    """Runs the program on a sketch in place of this process, with this Python and what else ``watch`` is to be told.

    In place of, so that there is one program at the terminal: what
    interrupts or stops the command stops the window, and with it the
    sketch.
    """
    command = [program, sketch, "--python", sys.executable, *(["--", *options] if options else [])]
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        # Where a program cannot take the place of another, the shell would not wait for it.
        import subprocess

        return subprocess.call(command)
    os.execv(program, command)
