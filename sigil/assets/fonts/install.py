#!/usr/bin/env python3
"""Installs the instrument faces beside this file for the current user.

Text is set in the fonts the machine has, so a test that reads exact
advances names an instrument family and expects the machine to have it.
Run this once on a machine before the tests, and again whenever a face
here is regenerated:

    python assets/fonts/install.py
    python assets/fonts/install.py --remove

Every file is copied under a name beginning ``SigilInstrument-`` into the
user's own font directory, so nothing is written outside the home
directory and removing them is deleting the files with that prefix.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PREFIX = "SigilInstrument-"


def destination() -> pathlib.Path:
    """The directory this user's own fonts are installed in."""
    home = pathlib.Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Fonts"
    if sys.platform.startswith("linux"):
        return pathlib.Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share") / "fonts"
    raise SystemExit(f"installing fonts on {sys.platform} is not written: install the files in {HERE} by hand")


def refresh(directory: pathlib.Path) -> None:
    """Tells the machine's font index that a directory changed, where it keeps one."""
    if not sys.platform.startswith("linux"):
        return
    indexer = shutil.which("fc-cache")
    if indexer is None:
        print("fc-cache was not found: the fonts are copied but fontconfig's index was not rebuilt")
        return
    subprocess.run([indexer, "-f", str(directory)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--remove", action="store_true", help="delete the installed faces")
    arguments = parser.parse_args()

    directory = destination()
    if arguments.remove:
        removed = sorted(directory.glob(f"{PREFIX}*.ttf")) if directory.is_dir() else []
        for face in removed:
            face.unlink()
        print(f"removed {len(removed)} faces from {directory}")
    else:
        directory.mkdir(parents=True, exist_ok=True)
        faces = sorted(HERE.glob("*.ttf"))
        for face in faces:
            shutil.copyfile(face, directory / f"{PREFIX}{face.name}")
        print(f"installed {len(faces)} faces into {directory}")
    refresh(directory)


if __name__ == "__main__":
    main()
