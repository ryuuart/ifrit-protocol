"""The files a sketch reads: where one named by a relative path is, and what was read of one, kept until it is another.

A relative path starts from the sketch's own file, as an address in a
document starts from the document: while the code of a sketch runs, its
folder is known here. Where the folder has no such file, and where no sketch
runs, the path starts from the working folder, as it does everywhere else
in Python.

What was made of a file is stale once that is another, which :func:`revision` tells.
"""

from __future__ import annotations

import errno
import os
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any, Generic, TypeVar

__all__ = ["Kept", "Within", "find", "revision"]

Read = TypeVar("Read")

# The folder of the sketch whose code is running, or ``None`` where none that was read from a file is. Like the
# reading of signals it is of the one thread that runs sketches.
_folder: str | None = None
# When each file that was looked for was written and how large it was, or ``None`` where there was none; and how many
# times one of them was found to be another since. A file stays known for as long as the program runs.
_stamps: dict[str, tuple[int, int] | None] = {}
_changes = 0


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


def revision(look: bool = True) -> int:
    """A number that is another once a file that :func:`find` was asked for is another, or is there or not where it was not or was.

    With ``look`` each of them is looked at. Without, it is the number that was found last.
    """
    if look:
        for path in _stamps:
            _is_there(path)
    return _changes


def _is_there(path: str) -> bool:
    """Whether a file is there, and has it noted whether that is the one it was."""
    global _changes
    path = os.path.abspath(path)
    try:
        status = os.stat(path)
        stamp = status.st_mtime_ns, status.st_size
    except (OSError, ValueError):
        stamp = None
    if _stamps.setdefault(path, stamp) != stamp:
        _stamps[path] = stamp
        _changes += 1
    return stamp is not None


def find(path: str | os.PathLike[str]) -> str:
    """The file a path names: beside the sketch that is running where it has one there, and else as it is written.

    Raises :class:`FileNotFoundError` for a relative path that is neither
    beside the sketch nor in the working folder, and says both places.
    """
    path = os.fspath(path)
    if _folder is None or os.path.isabs(path):
        # Whoever reads it says so where it is not there.
        _is_there(path)
        return path
    beside = os.path.join(_folder, path)
    if _is_there(beside):
        return beside
    if not _is_there(path):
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
