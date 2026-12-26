"""A host that keeps one image file up to date."""

from __future__ import annotations

import os
import time
import warnings

from sigil.session import Drawn

__all__ = ["File"]

#: How long a frame waits to be put in its place before that is said, in seconds.
_PATIENCE = 1.0


class File:
    """Writes each frame over the PNG at ``path``, whole or not at all.

    Windows lets no file be written over that another program has open. The
    picture that is there then stays, and the newest frame takes its place
    once it can. One that has waited for a second is warned of. On any other
    system a file that cannot be written over is an error at once.
    """

    def __init__(self, path: str | os.PathLike):
        self.path = os.fspath(path)
        self.closed = False
        self._partial = self.path + ".partial"
        #: The newest frame as a PNG, until it is written beside the picture.
        self._unwritten: bytes | None = None
        #: What the system said when it last refused the newest frame its place, while that frame waits.
        self._refused: str | None = None
        #: When the first of the frames that wait was refused, and whether that was warned of.
        self._since = 0.0
        self._told = False

    def show(self, drawn: Drawn | None, status: dict) -> None:
        if drawn is None:
            return
        self._unwritten = drawn.image().to_png()
        self._put_in_place()

    def _put_in_place(self) -> None:
        refused, self._refused = self._refused, None
        try:
            # Written beside and renamed over, so a viewer never reads half a file. Either file may be open elsewhere.
            if self._unwritten is not None:
                with open(self._partial, "wb") as file:
                    file.write(self._unwritten)
                self._unwritten = None
            os.replace(self._partial, self.path)
        except PermissionError as problem:
            if os.name != "nt":
                raise
            self._refused = str(problem)
            if refused is None:
                self._since, self._told = time.monotonic(), False
            elif not self._told and time.monotonic() - self._since >= _PATIENCE:
                self._told = True
                self._warn("It is tried again until it can be")

    def _warn(self, then: str) -> None:
        warnings.warn(f"{self.path} shows no newer frame, since it could not be written over; another program may have it open "
                      f"({self._refused}). {then}", stacklevel=2)

    def events(self) -> list[dict]:
        # Asked of a sketch that stands still too, whose last frame would otherwise wait for one that never comes.
        if self._refused is not None:
            self._put_in_place()
        return []

    def close(self) -> None:
        self.closed = True
        if self._refused is not None:
            # What is said as it closes takes the place of what would be said of the wait.
            self._told = True
            self._put_in_place()
        if self._refused is not None:
            self._warn(f"The last frame is in {self._partial}" if self._unwritten is None else "The last frame was not kept")
