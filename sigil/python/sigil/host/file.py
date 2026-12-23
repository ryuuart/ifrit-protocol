"""A host that keeps one image file up to date."""

from __future__ import annotations

import os

from sigil.session import Drawn

__all__ = ["File"]


class File:
    """Writes each frame over the PNG at ``path``, whole or not at all."""

    def __init__(self, path: str | os.PathLike):
        self.path = os.fspath(path)
        self.closed = False

    def show(self, drawn: Drawn | None, status: dict) -> None:
        if drawn is None:
            return
        # Written beside and renamed over, so a viewer never reads half a file.
        partial = self.path + ".partial"
        with open(partial, "wb") as file:
            file.write(drawn.image().to_png())
        os.replace(partial, self.path)

    def events(self) -> list[dict]:
        return []

    def close(self) -> None:
        self.closed = True
