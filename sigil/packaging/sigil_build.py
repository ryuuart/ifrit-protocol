"""The build backend of the ``sigil-sketch`` package: maturin, with the page engine.

The page engine is a dynamic library with a workspace and a lock file of
its own under ``engines/blitz``, so maturin, which builds one crate into
one extension, does not build it. This backend builds it first and stands
it beside the extension, which is the first place the package looks for
it, and then hands the build to maturin unchanged. A wheel therefore
carries the engine, and installing the package from this directory or
from its repository is the whole installation.

An editable build compiles the engine and leaves it where Cargo put it:
an extension built in a checkout looks there too, so a later
``cargo build --release`` in ``engines/blitz`` is picked up with no copy
to go stale.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys

import maturin
from maturin import (  # noqa: F401  (hooks a frontend calls by name)
    build_sdist,
    get_requires_for_build_editable,
    get_requires_for_build_sdist,
    get_requires_for_build_wheel,
    prepare_metadata_for_build_editable,
    prepare_metadata_for_build_wheel,
)

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engines" / "blitz"
PACKAGE = ROOT / "python" / "sigil"


def library_name() -> str:
    """The file name this platform gives the engine library."""
    if sys.platform == "darwin":
        return "libsigil_page_blitz.dylib"
    if sys.platform in ("win32", "cygwin"):
        return "sigil_page_blitz.dll"
    return "libsigil_page_blitz.so"


def build_engine() -> pathlib.Path:
    """Compiles the page engine and returns the library's path."""
    if shutil.which("cargo") is None:
        raise SystemExit("building sigil-sketch needs cargo: install Rust from https://rustup.rs")
    # The target directory is named so that the library is where the
    # extension looks for it in a checkout, whatever CARGO_TARGET_DIR says.
    target = ENGINE / "target"
    subprocess.run(
        ["cargo", "build", "--release", "--locked",
         "--manifest-path", str(ENGINE / "Cargo.toml"), "--target-dir", str(target)],
        check=True,
        # Stylo writes its table of properties with Python, and by itself looks
        # only for python3 on the PATH, or on Windows python.exe, which need
        # not be there. The one that runs this build is.
        env={"PYTHON3": sys.executable, **os.environ},
    )
    return target / "release" / library_name()


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    """Builds a wheel that carries the engine beside the extension."""
    built = build_engine()
    beside = PACKAGE / built.name
    shutil.copy2(built, beside)
    try:
        return maturin.build_wheel(wheel_directory, config_settings, metadata_directory)
    finally:
        beside.unlink(missing_ok=True)


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    """Builds the engine in place, then the editable install."""
    build_engine()
    # A copy a wheel build was interrupted over would be found before the
    # one Cargo keeps current.
    (PACKAGE / library_name()).unlink(missing_ok=True)
    return maturin.build_editable(wheel_directory, config_settings, metadata_directory)
