"""Adapters between the Python ecosystem and the drawing primitives.

Nothing below the Python layer opens a file, decodes a format or fetches a
URL. Loading is done with whatever Python already has for the job
(``open``, ``json``, ``csv``, Pillow, NumPy, pandas, ``urllib``), and the
functions here carry the result across: bytes, arrays and Pillow images
become :class:`~sigil.Image`, and back.

Pillow and NumPy are used only if they are installed and only by the
functions that name them.
"""

from __future__ import annotations

import os

from ._native import Image

__all__ = ["image", "to_array", "to_pil", "save"]

_PNG = b"\x89PNG\r\n\x1a\n"


def image(source) -> Image:
    """An image from a path, encoded bytes, a Pillow image or an array.

    An array is ``height x width`` of grey, or ``height x width x 3`` or
    ``x 4`` of colour with straight alpha; whole numbers are read as 0 to
    255 and fractions as 0 to 1. PNG is decoded here; any other format is
    decoded by Pillow.
    """
    if isinstance(source, Image):
        return source
    if isinstance(source, (str, os.PathLike)):
        with open(source, "rb") as file:
            source = file.read()
    if isinstance(source, (bytes, bytearray, memoryview)):
        data = bytes(source)
        if data.startswith(_PNG):
            return Image.from_png(data)
        import io

        return _from_pil(_pillow().open(io.BytesIO(data)))
    if hasattr(source, "__array_interface__") or hasattr(source, "__array__"):
        return _from_array(source)
    if hasattr(source, "convert") and hasattr(source, "tobytes"):
        return _from_pil(source)
    raise TypeError(f"an image is read from a path, bytes, a Pillow image or an array, not {type(source).__name__}")


def _pillow():
    try:
        from PIL import Image as pillow
    except ImportError:
        raise ImportError("this image is not a PNG, and other formats are decoded by Pillow: "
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


def to_array(source: Image):
    """An image as a ``height x width x 4`` array of bytes, straight alpha."""
    numpy = _numpy()
    return numpy.frombuffer(source.rgba8(), numpy.uint8).reshape(source.height, source.width, 4).copy()


def to_pil(source: Image):
    """An image as a Pillow image in RGBA."""
    return _pillow().frombytes("RGBA", (source.width, source.height), source.rgba8())


def save(source: Image, path: str | os.PathLike) -> None:
    """Writes an image to a file: PNG here, any other format by Pillow, chosen by the file's name."""
    path = os.fspath(path)
    if path.lower().endswith(".png"):
        with open(path, "wb") as file:
            file.write(source.to_png())
        return
    picture = to_pil(source)
    if path.lower().endswith((".jpg", ".jpeg")):
        picture = picture.convert("RGB")
    picture.save(path)
