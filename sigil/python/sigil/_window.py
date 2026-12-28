"""The window program, ``sigil-window``: where it is, and whether a person is there to see one.

It is a program apart, built from ``hosts/window``, and the package does
without it. It runs a sketch by the ``watch`` command itself, with the
Python that it is given.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

__all__ = ["VARIABLE", "at_a_terminal", "find", "has_a_display", "how_to_get_one", "open_on"]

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
        return f"to have a window, run `cargo build --release --manifest-path \"{os.path.join(_SOURCE, 'Cargo.toml')}\"`"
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
    leader = os.getpgrp()
    return leader == os.getpid() or (leader == os.getppid() and _is_uv(leader))


def _is_uv(process: int) -> bool:
    # What uv puts in the environment does not tell, since all that runs under a shell started by it has that too.
    try:
        told = subprocess.run(["ps", "-o", "comm=", "-p", str(process)], capture_output=True)
    except OSError:
        return False
    return os.path.basename(told.stdout.strip()) == b"uv"


def has_a_display() -> bool:
    """Whether a window that opens here is in front of who sits at the terminal."""
    if sys.platform in ("darwin", "win32"):
        # The display is this machine's own, and who is logged in from another does not see it.
        return "SSH_CONNECTION" not in os.environ
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def open_on(program: str, sketch: str, options: list[str], *, in_place: bool) -> int:
    """Runs the program on a sketch, with this Python and what else ``watch`` is to be told.

    ``in_place`` of this process, there is one program at the terminal: what
    interrupts or stops the command stops the window, and with it the
    sketch. Otherwise it is waited for, and what it answered is answered.
    """
    command = [program, sketch, "--python", sys.executable, *(["--", *options] if options else [])]
    sys.stdout.flush()
    sys.stderr.flush()
    # On Windows no program takes the place of another, and the shell would not wait for it.
    if not in_place or os.name == "nt":
        return subprocess.call(command)
    try:
        os.execv(program, command)
    except OSError as problem:
        raise OSError(problem.errno, problem.strerror, program) from None
