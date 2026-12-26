"""A host that keeps one image file up to date."""

from __future__ import annotations

import os
import warnings

from sigil.session import Drawn

__all__ = ["File"]


class File:
    """Writes each frame over the PNG at ``path``, whole or not at all.

    Windows lets no file be written over that another program has open. The
    picture that is there then stays, and the newest frame takes its place
    once it can.
    """

    def __init__(self, path: str | os.PathLike):
        self.path = os.fspath(path)
        self.closed = False
        self._partial = self.path + ".partial"
        #: Whether a frame is written that is not in its place yet.
        self._waits = False

    def show(self, drawn: Drawn | None, status: dict) -> None:
        if drawn is None:
            return
        # Written beside and renamed over, so a viewer never reads half a file.
        with open(self._partial, "wb") as file:
            file.write(drawn.image().to_png())
        self._waits = True
        self._put_in_place()

    def _put_in_place(self) -> None:
        try:
            os.replace(self._partial, self.path)
        except PermissionError:
            return
        self._waits = False

    def events(self) -> list[dict]:
        # Asked of a sketch that stands still too, whose last frame would otherwise wait for one that never comes.
        if self._waits:
            self._put_in_place()
        return []

    def close(self) -> None:
        self.closed = True
        if self._waits:
            self._put_in_place()
        if self._waits:
            warnings.warn(f"{self.path} shows an earlier frame, since it could not be written over while another program had "
                          f"it open: the last one is in {self._partial}", stacklevel=2)
