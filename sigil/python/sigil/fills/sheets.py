"""Pictures cut from a sheet of them: a rectangle of an image, and one of a sheet of equal ones."""

from __future__ import annotations

import math
from collections import OrderedDict

from sigil._checked import count as read_count
from sigil._checked import numbers
from sigil._native import Image

__all__ = ["frame", "region"]


def region(image: Image, x: int, y: int, width: int, height: int) -> Image:
    """The part of ``image`` with its top left pixel at ``(x, y)``, ``width`` by ``height`` pixels, as an image.

    It is what a canvas's ``drawImage`` takes as its source and CSS as
    ``object-view-box: xywh()``: one picture of a sheet of them. The
    pixels are copied the first time a part is asked for and kept while
    its image is among the last few cut, so it may be asked for in every
    frame; no other part shows at its edges however far it is stretched.
    """
    return _cut(image, (x, y, width, height))


def frame(image: Image, index: float, *, columns: int = 1, rows: int = 1) -> Image:
    """The picture at ``index`` of a sheet of ``columns`` by ``rows`` of them, row by row from the top left.

    An index between two is the first of them, and one past the last goes
    round again, so ``frame(sheet, time * 12, columns=4, rows=2)`` plays
    the sheet at twelve frames a second. Like :func:`region` it is an
    image, and copied once.
    """
    columns, rows = read_count("columns", columns, least=1), read_count("rows", rows, least=1)
    numbers(index=index)
    if image.width % columns or image.height % rows:
        raise ValueError(f"{columns} columns and {rows} rows do not divide an image of {image.width} by "
                         f"{image.height} pixels into whole ones")
    row, column = divmod(math.floor(index) % (columns * rows), columns)
    width, height = image.width // columns, image.height // rows
    return region(image, column * width, row * height, width, height)


#: How many bytes of the images parts were cut from are kept, that of the last image cut aside.
KEPT = 128 << 20
#: How many parts of one image are kept.
PARTS = 1024

#: The images last cut, the latest last, each with the parts of it that were asked for. An image is held here
#: with its parts, so no other has its identity while they are.
_sheets: OrderedDict[int, tuple[Image, OrderedDict[tuple[int, int, int, int], Image]]] = OrderedDict()


def _cut(image: Image, rectangle: tuple[int, int, int, int]) -> Image:
    """The pixels of a part of an image, as an image: the same one for the same part while it is kept."""
    held = _sheets.get(id(image))
    part = None if held is None else held[1].get(rectangle)
    if part is None:
        part = _copied(image, rectangle)
        held = _sheets.setdefault(id(image), (image, OrderedDict()))
        held[1][rectangle] = part
        if len(held[1]) > PARTS:
            held[1].popitem(last=False)
    _sheets.move_to_end(id(image))
    while len(_sheets) > 1 and sum(sheet.width * sheet.height * 4 for sheet, _ in _sheets.values()) > KEPT:
        _sheets.popitem(last=False)
    return part


def _copied(image: Image, rectangle: tuple[int, int, int, int]) -> Image:
    if any(edge != int(edge) for edge in rectangle):
        raise ValueError(f"a region is a rectangle of whole pixels, not {rectangle}")
    x, y, width, height = (int(edge) for edge in rectangle)
    _inside(image, x, y, width, height)
    pixels, row = memoryview(image.rgba8()), image.width * 4
    return Image.from_rgba8(width, height, b"".join(
        pixels[(y + down) * row + x * 4:(y + down) * row + (x + width) * 4] for down in range(height)))


def _inside(image: Image, x: int, y: int, width: int, height: int) -> None:
    """Refuses a rectangle that is not wholly of an image."""
    if not (x >= 0 and y >= 0 and width > 0 and height > 0 and x + width <= image.width and y + height <= image.height):
        raise ValueError(f"the region {(x, y, width, height)} is not inside an image of {image.width} by "
                         f"{image.height} pixels")
