# /// script
# requires-python = ">=3.11"
# ///
"""Makes this checkout ready to run sketches, on macOS, Linux and Windows alike.

`uv run set_up.py` runs it on each of them, with a Python that uv finds by the
lines above. It runs before there is a `.venv`, so it takes nothing but the
standard library, and it reads on a Python older than the package needs, so
that one is told what is wrong rather than failing on a word it does not know.

`steps` says what is run, from the machine and the options alone, and `main`
runs it.
"""

from __future__ import annotations

import argparse
import dataclasses
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parent

#: What the build and the tests need in `.venv`. The bound on maturin is written without `<` and `>`, which mean a
#: file to the shell that Windows starts some programs by.
PACKAGES = ["maturin~=1.9", "pytest", "pyright", "numpy", "pillow"]


@dataclasses.dataclass(frozen=True)
class Machine:
    """What is on this machine that the steps turn on."""

    cargo: str
    #: The oldest Rust that builds the tree.
    rust: str
    #: What installs that Rust, where the one here is older.
    rustup: str | None = None
    uv: str | None = None
    #: What to make `.venv` with. With uv it may be left out, and uv takes one that `pyproject.toml` allows.
    python: str | None = None
    has_environment: bool = False
    #: The Python that the build of the page engine is told to run, where one is named already.
    python3: str | None = None


@dataclasses.dataclass(frozen=True)
class Step:
    """One command, the folder it runs in and what it is given in its environment beside what is there."""

    title: str
    command: list[str]
    #: What to do where it fails.
    remedy: str
    folder: Path = ROOT
    environment: dict[str, str] = dataclasses.field(default_factory=dict)


def steps(platform: str, options: argparse.Namespace, machine: Machine) -> list[Step]:
    """What is to be run, in order. ``platform`` is as ``sys.platform`` has it."""
    windows = platform == "win32"
    python = _of_the_environment(platform, "python")
    again = "mend what is said above and run this again"
    built_again = ("mend what is said above, close what runs a sketch, since Windows writes over no file that is in use, "
                   "and run this again") if windows else again
    done = "the build is done, and sketches can be run"
    given = {"VIRTUAL_ENV": str(ROOT / ".venv")}
    found: list[Step] = []

    if machine.rustup:
        found.append(Step(f"Installing Rust {machine.rust} for this build",
                          [machine.rustup, "toolchain", "install", machine.rust, "--profile", "minimal"],
                          f"Rust {machine.rust} could not be installed: {again}"))
        given["RUSTUP_TOOLCHAIN"] = machine.rust

    if not machine.has_environment:
        named = ["--python", machine.python] if machine.python else []
        make = [machine.uv, "venv", "--allow-existing", *named, ".venv"] if machine.uv else [machine.python or sys.executable, "-m", "venv", ".venv"]
        found.append(Step("Making .venv", make, f".venv could not be made: {again}, or name another Python in the variable PYTHON"))
    found.append(Step("Checking the Python of .venv", [python, "-c", "import sys; print(sys.version); sys.exit(sys.version_info < (3, 11))"],
                      "the Python of .venv does not run or is older than 3.11: remove .venv and run this again"))
    if machine.uv:
        install = [machine.uv, "pip", "install", "--quiet", "--python", python]
    else:
        # An environment that uv made has no pip.
        found.append(Step("Seeing to it that .venv has pip", [python, "-m", "ensurepip"],
                          ".venv has no pip and cannot be given one: remove .venv and run this again"))
        install = [python, "-m", "pip", "install", "--quiet"]
    # Python on Windows comes without the time zones that `zoneinfo` reads, and a sketch that tells the time of a place asks for them.
    packages = [*PACKAGES, "tzdata"] if windows else PACKAGES
    found.append(Step("Installing the build's tools into .venv", [*install, *packages], f"the build's tools could not be installed: {again}"))

    found.append(Step("Building the extension into .venv", [_of_the_environment(platform, "maturin"), "develop"],
                      f"the extension was not built: {built_again}, which goes on from what was built", environment=given))
    # The target folder is named because the package looks for what is built in that one, whatever CARGO_TARGET_DIR says.
    build = [machine.cargo, "build", "--release", "--target-dir", "target"]
    found.append(Step("Building the page engine", build,
                      f"the page engine was not built: {built_again}; only sketches that show a sigil.page.Page need it",
                      # Its build runs a Python, which need not be on the PATH.
                      ROOT / "engines" / "blitz", {**given, "PYTHON3": machine.python3 or python}))
    if options.window:
        found.append(Step("Building the window that `sigil watch` opens", build,
                          f"the window was not built: {built_again}, or with --no-window, which leaves it out: "
                          "without it `sigil watch` gives an address for a browser",
                          ROOT / "hosts" / "window", given))

    if options.fonts and not windows:
        found.append(Step("Installing the tests' fonts for this user", [python, str(ROOT / "assets" / "fonts" / "install.py")],
                          "the tests' fonts were not installed: only the tests need them, and --no-fonts leaves them out"))
    if options.test:
        found.append(Step("Running the Python package's tests", [python, "-m", "pytest"], f"some of the package's tests failed: {done}",
                          environment=given))
        found.append(Step("Running the primitives' tests", [machine.cargo, "test", "--workspace"],
                          f"some of the primitives' tests failed: {done}", environment=given))
    found.append(Step("What this machine has for a sketch", [python, "-m", "sigil", "info"],
                      "the package does not run: remove .venv and run this again"))
    return found


def _of_the_environment(platform: str, program: str) -> str:
    folder, ending = ("Scripts", ".exe") if platform == "win32" else ("bin", "")
    return str(ROOT / ".venv" / folder / (program + ending))


def look(platform: str) -> Machine:
    """What is on this machine. What the build cannot do without ends the program with how to get it."""
    uv = shutil.which("uv")
    python = os.environ.get("PYTHON")
    has_environment = os.path.isfile(_of_the_environment(platform, "python"))
    if not uv and not has_environment:
        python = python or sys.executable
        mended = "install uv from https://docs.astral.sh/uv, which finds one, or name another in the variable PYTHON"
        version = _answer(python, "-c", "import sys; print('%d.%d' % sys.version_info[:2])")
        if version is None:
            _stop(f"{python} does not run and Python 3.11 or newer is needed: {mended}")
        if _numbers(version) < (3, 11):
            _stop(f"{python} is Python {version} and 3.11 or newer is needed: {mended}")
        if _answer(python, "-c", "import venv, ensurepip") is None:
            _stop(f"{python} cannot make a virtual environment: on Debian and Ubuntu install python3-venv")

    cargo = shutil.which("cargo")
    if cargo is None:
        _stop("cargo was not found: install Rust from https://rustup.rs and run this again in a new terminal")
    said = _answer("rustc", "--version")
    if said is None:
        _stop("rustc does not run: install Rust from https://rustup.rs and run this again in a new terminal")
    rust, needed = said.split()[1], re.search(r'^rust-version *= *"(.+)"', (ROOT / "Cargo.toml").read_text(encoding="utf-8"), re.M)[1]
    rustup = None
    if _numbers(rust) < _numbers(needed):
        # Without rustup the toolchain is another's to change.
        rustup = shutil.which("rustup") or _stop(f"rustc is {rust} and {needed} or newer is needed: update Rust")
    print(f"found {'uv' if uv else python or 'a .venv'} and Rust {rust}")

    _look_for_a_compiler(platform)
    return Machine(cargo=cargo, rust=needed, rustup=rustup, uv=uv, python=python, has_environment=has_environment,
                   python3=os.environ.get("PYTHON3"))


def _look_for_a_compiler(platform: str) -> None:
    """Ends the program where there is no C compiler, and notes what else of the system may be missed."""
    if platform == "win32":
        # Rust finds the linker of Visual Studio by itself, off the PATH, and a toolchain of another kind needs none of it.
        finder = os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft Visual Studio", "Installer", "vswhere.exe")
        if not _answer(finder, "-products", "*", "-find", r"VC\Tools\MSVC\**\link.exe"):
            print("note: no C++ build tools of Visual Studio were found: where the build says that link.exe is missing, install them with "
                  '"Desktop development with C++" chosen, from https://visualstudio.microsoft.com/visual-cpp-build-tools')
        return
    # A Mac has a cc that only offers to install one.
    if platform == "darwin" and _answer("xcode-select", "-p") is None:
        _stop("no C compiler was found: run xcode-select --install")
    if shutil.which("cc") is None:
        _stop("no C compiler was found: on Debian and Ubuntu install build-essential")
    if platform == "linux":
        if _answer("pkg-config", "--exists", "fontconfig") is None:
            print("note: pkg-config finds no fontconfig, which text is built against: where the build stops at it, install on Debian and "
                  "Ubuntu pkg-config and libfontconfig-dev")
        if shutil.which("fc-cache") is None:
            print("note: fc-cache was not found: pages and text find the machine's fonts through fontconfig (Debian and Ubuntu: fontconfig)")
        if not any(driver for folder in ("/usr/share", "/etc") for driver in Path(folder, "vulkan", "icd.d").glob("*.json")):
            print("note: no Vulkan driver was found: sketches that need a graphics device will not run, and no window opens (Debian and "
                  "Ubuntu: mesa-vulkan-drivers gives a software one)")


def _answer(*command: str) -> str | None:
    """What a program prints, or ``None`` where it is not there or fails."""
    try:
        told = subprocess.run([shutil.which(command[0]) or command[0], *command[1:]], cwd=ROOT, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError:
        return None
    return told.stdout.strip() if told.returncode == 0 else None


def _numbers(version: str) -> tuple[int, ...]:
    """The numbers of a version, of which those of a release that is not out yet come after the first three."""
    return tuple(int(number) for number in re.findall(r"\d+", version)[:3])


def _stop(reason: str) -> NoReturn:
    sys.exit(f"set_up.py: {reason}")


def read(arguments: list[str] | None = None) -> argparse.Namespace:
    """The options of a command line, that of this process when none is given."""
    parser = argparse.ArgumentParser(
        prog="set_up.py", formatter_class=argparse.RawDescriptionHelpFormatter, usage="uv run set_up.py [option ...]",
        description="""\
Makes this checkout ready to run sketches, on macOS, Linux and Windows alike: it
makes .venv, builds into it what the package is made of, builds the page engine
and the window that `sigil watch` opens, installs the tests' fonts and says what
this machine has for a sketch. Every step is safe to repeat, so running it again
after a pull builds only what changed.

It needs Rust and a C compiler, which on Windows is that of Visual Studio's C++
build tools, and says how to get what is missing. It asks for no administrator. A
step that fails ends it, with what to do.

.venv is made and filled by uv where uv is on the PATH, and otherwise by the
Python that runs this, 3.11 or newer. The variable PYTHON names another to make
it with, and PYTHON3 one for the build of the page engine.""",
        epilog="""\
examples:
  uv run set_up.py                      everything
  python3 set_up.py                     the same without uv; on Windows python set_up.py
  uv run set_up.py --no-window          everything but the window
  uv run set_up.py --test               everything, and then the tests""")
    parser.add_argument("--no-window", dest="window", action="store_false",
                        help="do not build the window, without which `sigil watch` gives an address for a browser")
    parser.add_argument("--no-fonts", dest="fonts", action="store_false",
                        help="do not install the tests' fonts, which nothing but the tests needs; on Windows they are never "
                             "installed, and what is said at the end tells how to do it by hand")
    parser.add_argument("--test", action="store_true", help="then run the tests of the Python package and of the Rust crates under it")
    return parser.parse_args(arguments)


def main() -> None:
    options = read()
    planned = steps(sys.platform, options, look(sys.platform))
    for number, step in enumerate(planned, 1):
        print(f"\n== {number} of {len(planned)}: {step.title}", flush=True)
        try:
            failed = subprocess.call(step.command, cwd=step.folder, env={**os.environ, **step.environment})
        except OSError as problem:
            failed = problem
            print(problem, file=sys.stderr)
        if failed:
            _stop(step.remedy)

    python = os.path.relpath(_of_the_environment(sys.platform, "python"), ROOT)
    print(f"\nReady. In {ROOT}, try a sketch:\n\n"
          f"    {python} -m sigil render sketches/hello_function.py -o hello.png\n"
          f"    {python} -m sigil watch sketches/hello_function.py")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        _stop("interrupted; run this again, and it goes on from what was built")
