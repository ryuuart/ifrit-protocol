"""Adapters between the Python ecosystem and the drawing primitives.

Nothing below the Python layer opens a file, decodes a format or fetches a
URL. Loading is done with whatever Python already has for the job
(``open``, ``json``, ``csv``, Pillow, NumPy, pandas, ``urllib``), and the
functions here carry the result across: bytes, arrays and Pillow images
become :class:`~sigil.Image`, and back. A picture file is read once for all
that ask for it, and again when it has changed.

Pillow and NumPy are used only if they are installed and only by the
functions that name them.
"""

from __future__ import annotations

import io
import os
from collections.abc import Sequence
from typing import NamedTuple

from . import _files
from . import _stops as stops
from ._checked import count
from ._length import number
from ._native import Image
from .color import Color

__all__ = ["Difference", "difference", "encode", "image", "to_array", "to_pil", "save"]

_PNG = b"\x89PNG\r\n\x1a\n"

#: What a format may be called beside its own name: the end of a file's name, and the media types a canvas encodes to.
_FORMATS = {"jpg": "jpeg", "image/png": "png", "image/jpeg": "jpeg", "image/webp": "webp"}

# The pictures read from files, as many as hold this many bytes of pixels.
_pictures: _files.Kept[Image] = _files.Kept(256 << 20, lambda picture: 4 * picture.width * picture.height)


def image(source, *, colors: Sequence[Color | tuple[Color, float | str]] | None = None) -> Image:
    """An image from a path, encoded bytes, a Pillow image or an array.

    An array is ``height x width`` of grey, or ``height x width x 3`` or
    ``x 4`` of colour with straight alpha; whole numbers are read as 0 to
    255 and fractions as 0 to 1. PNG is decoded here; any other format is
    decoded by Pillow.

    A relative path is looked for beside the sketch's own file first, and
    then from the working folder. The file is read once, however often it is
    asked for, and again when it has changed on disk.

    ``colors`` shows an array of ``height x width`` in them instead of in
    grey: two colours or more, the first for 0 and the last for 1, mixed
    between as a gradient's are, each alone or with its place from 0 to
    1. ``image(values, colors=("black", "gold"))`` is gold as bright as
    the values are.
    """
    if colors is not None:
        return _from_array(_colored(source, colors))
    if isinstance(source, Image):
        return source
    if isinstance(source, (str, os.PathLike)):
        path = _files.find(source)
        return _pictures.get(path, lambda: _decoded(_bytes(path)))
    if isinstance(source, (bytes, bytearray, memoryview)):
        return _decoded(bytes(source))
    if hasattr(source, "__array_interface__") or hasattr(source, "__array__"):
        return _from_array(source)
    if hasattr(source, "convert") and hasattr(source, "tobytes"):
        return _from_pil(source)
    raise TypeError(f"an image is read from a path, bytes, a Pillow image or an array, not {type(source).__name__}")


def _bytes(path: str) -> bytes:
    with open(path, "rb") as file:
        return file.read()


def _decoded(data: bytes) -> Image:
    return Image.from_png(data) if data.startswith(_PNG) else _from_pil(_pillow().open(io.BytesIO(data)))


def _pillow():
    try:
        from PIL import Image as pillow
    except ImportError:
        raise ImportError("formats other than PNG are read and written by Pillow: "
                          "install it with `pip install pillow`") from None
    return pillow


def _numpy():
    try:
        import numpy
    except ImportError:
        raise ImportError("arrays need NumPy: install it with `pip install numpy`") from None
    return numpy


def _from_pil(picture) -> Image:
    picture = picture.convert("RGBA")
    return Image.from_rgba8(picture.width, picture.height, picture.tobytes())


def _from_array(array) -> Image:
    numpy = _numpy()
    array = numpy.asarray(array)
    if array.ndim == 2:
        array = array[:, :, None]
    if array.ndim != 3 or array.shape[2] not in (1, 3, 4):
        raise ValueError(f"an image array is height x width, or height x width x 3 or 4, not {array.shape}")
    if array.dtype.kind == "f":
        array = numpy.clip(array, 0.0, 1.0) * 255.0 + 0.5
    array = array.astype(numpy.uint8)
    height, width, channels = array.shape
    if channels == 1:
        array = numpy.repeat(array, 3, axis=2)
    if array.shape[2] == 3:
        array = numpy.concatenate([array, numpy.full((height, width, 1), 255, numpy.uint8)], axis=2)
    return Image.from_rgba8(width, height, numpy.ascontiguousarray(array).tobytes())


def _colored(values, colors):
    """An array of values as one of colours, each mixed from the two whose places it lies between."""
    numpy = _numpy()
    if isinstance(values, (Image, str, os.PathLike, bytes, bytearray, memoryview)):
        raise TypeError(f"'colors' are what an array of values is shown in, not {type(values).__name__}")
    values = numpy.asarray(values)
    if values.ndim != 2:
        raise ValueError(f"'colors' are what an array of height x width is shown in, not one of {values.shape}")
    values = values / 255.0 if values.dtype.kind in "iu" else values.astype(float)
    read = stops._along(stops._stops(colors), 1.0)
    places = [place for _, place in read]
    channels = zip(*(stops._premultiplied(color) for color, _ in read))
    mixed = numpy.stack([numpy.interp(values, places, channel) for channel in channels], axis=2)
    alpha = mixed[:, :, 3:]
    mixed[:, :, :3] /= numpy.where(alpha > 0.0, alpha, 1.0)
    return mixed


def to_array(source: Image):
    """An image as a ``height x width x 4`` array of bytes, straight alpha."""
    numpy = _numpy()
    return numpy.frombuffer(source.rgba8(), numpy.uint8).reshape(source.height, source.width, 4).copy()


def to_pil(source: Image):
    """An image as a Pillow image in RGBA."""
    return _pillow().frombytes("RGBA", (source.width, source.height), source.rgba8())


class Difference(NamedTuple):
    """How far apart two pictures are, as :func:`difference` finds them."""

    #: How many pixels differ.
    differing: int
    #: The widest difference in one channel of one pixel, from 0 to 255.
    widest: int
    #: How far across and how far down the first pixel that differs by so much is, or ``None`` where none differs.
    x: int | None
    y: int | None


def difference(reference, candidate, *, channels: str = "rgba", tolerance: int = 0) -> Difference:
    """How many pixels of two pictures differ, by how much at the widest, and where that is.

    Each is anything :func:`image` reads, such as a file beside what was
    just rendered, and both are one size. ``channels`` are those that are
    compared: ``"a"`` looks at the alpha alone, and ``"rgb"`` leaves it
    out. A pixel counts as different where one of them is further apart
    than ``tolerance``, from 0 to 255. Colours are compared as they are
    stored, before their alpha is counted in, so one that hardly shows
    counts as much as another.
    """
    numpy = _numpy()
    if not isinstance(channels, str) or not channels or not set(channels) <= set("rgba"):
        raise ValueError(f"'channels' takes the letters of those to compare, any of 'rgba', not {channels!r}")
    tolerance = count("tolerance", tolerance, most=255)
    reference, candidate = image(reference), image(candidate)
    if (reference.width, reference.height) != (candidate.width, candidate.height):
        raise ValueError(f"two pictures are compared at one size, and the reference is {reference.width} by "
                         f"{reference.height} pixels and the candidate {candidate.width} by {candidate.height}")
    compared = ["rgba".index(channel) for channel in channels]
    one, other = (to_array(each)[:, :, compared] for each in (reference, candidate))
    apart = (numpy.maximum(one, other) - numpy.minimum(one, other)).max(axis=2)
    y, x = numpy.unravel_index(apart.argmax(), apart.shape)
    widest, place = int(apart[y, x]), (int(x), int(y))
    return Difference(int(numpy.count_nonzero(apart > tolerance)), widest, *(place if widest else (None, None)))


def encode(source: Image, format: str = "png", *, quality: float | None = None) -> bytes:
    """An image as the bytes of a file: ``"png"``, made here, or ``"jpeg"``, ``"webp"`` or another Pillow writes.

    Those three may be written as a web page's canvas names them too, such
    as ``"image/jpeg"``.

    ``quality`` is from 0 to 1, as a web page's canvas takes it, for a
    format that keeps less than it is given: the lower, the smaller. Left
    out, the format's own is used; WebP at 1 keeps every pixel, and PNG
    always does. JPEG holds no alpha, so what shows through is black.
    """
    if quality is not None:
        quality = number("quality", quality, "a number from 0 to 1", least=0.0, most=1.0)
    if not isinstance(format, str):
        raise TypeError(f"'format' takes the name of a format, such as 'png', not {format!r}")
    name = _FORMATS.get(format.lower(), format.lower())
    if name == "png":
        return source.to_png()
    pillow = _pillow()
    pillow.init()
    if name.upper() not in pillow.SAVE:
        raise ValueError(f"{format!r} is not a format an image is encoded in: use png, jpeg, webp, "
                         "or another that Pillow writes")
    picture = to_pil(source)
    if name == "jpeg":
        picture = pillow.alpha_composite(pillow.new("RGBA", picture.size, "black"), picture).convert("RGB")
    settings = {} if quality is None else {"quality": round(quality * 100)}
    if name == "webp" and quality == 1.0:
        # The colour under what is wholly transparent is a pixel's as well.
        settings = {"lossless": True, "exact": True}
    elif name == "jpeg":
        settings["optimize"] = True
    encoded = io.BytesIO()
    picture.save(encoded, name, **settings)
    return encoded.getvalue()


def save(source: Image, path: str | os.PathLike, *, quality: float | None = None) -> None:
    """Writes an image to a file in the format its name ends in, such as ``.jpg``, at :func:`encode`'s ``quality``."""
    path = os.fspath(path)
    ending = os.path.splitext(path)[1].lower()
    format = "png" if ending == ".png" else _pillow().registered_extensions().get(ending)
    if format is None:
        raise ValueError(f"the name of an image's file ends in its format, such as .png or .jpg, and '{path}' does not")
    data = encode(source, format, quality=quality)
    with open(path, "wb") as file:
        file.write(data)
