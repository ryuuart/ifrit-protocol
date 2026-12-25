"""The files a sketch reads: where one named by a relative path is, and what was read of one, kept until it is another.

A relative path starts from the sketch's own file, as an address in a
document starts from the document: while the code of a sketch runs, its
folder is known here. Where the folder has no such file, and where no sketch
runs, the path starts from the working folder, as it does everywhere else
in Python.
"""

from __future__ import annotations

import errno
import os
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any, Generic, TypeVar

__all__ = ["Kept", "Within", "find"]

Read = TypeVar("Read")

# The folder of the sketch whose code is running, or ``None`` where none that was read from a file is. Like the
# reading of signals it is of the one thread that runs sketches.
_folder: str | None = None


class Within:
    """While it is open, relative paths start from the folder that the sketch's file ``path`` is in.

    ``None`` is a sketch that has no file.
    """

    __slots__ = ("folder", "_outer")

    def __init__(self, path: str | None) -> None:
        self.folder = None if path is None else os.path.dirname(os.path.abspath(path))

    def __enter__(self) -> None:
        global _folder
        self._outer, _folder = _folder, self.folder

    def __exit__(self, *raised: object) -> None:
        global _folder
        _folder = self._outer


def find(path: str | os.PathLike[str]) -> str:
    """The file a path names: beside the sketch that is running where it has one there, and else as it is written.

    Raises :class:`FileNotFoundError` for a relative path that is neither
    beside the sketch nor in the working folder, and says both places.
    """
    path = os.fspath(path)
    if _folder is None or os.path.isabs(path):
        return path
    beside = os.path.join(_folder, path)
    if os.path.exists(beside):
        return beside
    if not os.path.exists(path):
        raise FileNotFoundError(errno.ENOENT, f"No such file beside the sketch, in {_folder}, nor in the working folder", path)
    return path


class Kept(Generic[Read]):
    """What was read of files, each kept so that asking for it again reads nothing.

    One is known by the file's full path and by ``how`` it was read. It is
    read anew where the file was written at another time or has another size.
    Those asked for last are kept, as many as weigh no more than ``most``
    together by what ``weight`` says of each, and the last one whatever it
    weighs. What is kept is handed out again and again, so only what cannot
    be altered is.
    """

    def __init__(self, most: int, weight: Callable[[Read], int]) -> None:
        self._most, self._weight, self._total = most, weight, 0
        # The one asked for last stands last: what was read, when the file was written and how large it was, and the weight.
        self._read: OrderedDict[tuple[str, Hashable], tuple[Any, tuple[int, int], int]] = OrderedDict()

    def get(self, path: str, read: Callable[[], Read], how: Hashable = None) -> Read:
        """What ``read()`` answers of the file at ``path``, which it is asked for only where that is not kept."""
        name = os.path.abspath(path), how
        status = os.stat(path)
        # Taken before it is read, so that a file written meanwhile is read once more and never taken for the newer.
        stamp = status.st_mtime_ns, status.st_size
        kept = self._read.get(name)
        if kept is not None and kept[1] == stamp:
            self._read.move_to_end(name)
            return kept[0]
        answered = read()
        if kept is not None:
            self._total -= self._read.pop(name)[2]
        weight = self._weight(answered)
        self._read[name] = answered, stamp, weight
        self._total += weight
        while self._total > self._most and len(self._read) > 1:
            self._total -= self._read.popitem(last=False)[1][2]
        return answered
