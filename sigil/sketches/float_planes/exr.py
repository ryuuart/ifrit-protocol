"""An OpenEXR file, written and read with nothing but Python: named planes of halves or of floats, plain or packed sixteen rows at a time.

It is for a picture in one part, of rows and not of tiles, which is what most programs write a frame as.
"""

import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from struct import pack, unpack_from

import numpy as np

PACKINGS = {"none": (0, 1), "ZIPS": (2, 1), "ZIP": (3, 16)}          # the byte that names each, and how many rows it packs together
LONG_NAMES = 0x400


def packed(raw: bytes) -> bytes:
    """Bytes as ZIP has them: every first byte of a pair, then every second, each as its step from the one before, and those deflated."""
    whole = np.frombuffer(raw, np.uint8)
    apart = np.concatenate([whole[::2], whole[1::2]]).astype(np.int16)
    apart[1:] = np.diff(apart) + 128
    tight = zlib.compress(apart.astype(np.uint8).tobytes())
    return tight if len(tight) < len(raw) else raw


def unpacked(tight: bytes, length: int) -> bytes:
    if len(tight) == length:                # what does not get smaller is kept as it was
        return tight
    steps = np.frombuffer(zlib.decompress(tight), np.uint8).astype(np.int64)
    steps[1:] -= 128
    apart, half = np.cumsum(steps).astype(np.uint8), (length + 1) // 2
    whole = np.empty(length, np.uint8)
    whole[::2], whole[1::2] = apart[:half], apart[half:]
    return whole.tobytes()


def write(planes: dict[str, np.ndarray], packing: str = "none") -> bytes:
    """The planes as a file: a header, where each block of rows starts, and the blocks. In a row the planes lie by the alphabet."""
    names, (code, together) = sorted(planes), PACKINGS[packing]
    height, width = planes[names[0]].shape
    window = pack("<4i", 0, 0, width - 1, height - 1)
    stated = [
        ("channels", "chlist", b"".join(name.encode() + pack("<x4i", 1 if planes[name].dtype == np.float16 else 2, 0, 1, 1) for name in names) + b"\0"),
        ("compression", "compression", bytes([code])), ("dataWindow", "box2i", window), ("displayWindow", "box2i", window),
        ("lineOrder", "lineOrder", b"\0"), ("pixelAspectRatio", "float", pack("<f", 1)),
        ("screenWindowCenter", "v2f", pack("<2f", 0, 0)), ("screenWindowWidth", "float", pack("<f", 1)),
    ]
    version = 2 | (LONG_NAMES if any(len(name) > 31 for name in names) else 0)
    header = pack("<2i", 20000630, version) + b"".join(f"{name}\0{kind}\0".encode() + pack("<i", len(value)) + value for name, kind, value in stated) + b"\0"

    def block(y: int) -> bytes:
        raw = b"".join(planes[name][row].tobytes() for row in range(y, min(height, y + together)) for name in names)
        held = packed(raw) if code else raw
        return pack("<2i", y, len(held)) + held

    with ThreadPoolExecutor() as pool:      # each block is packed by itself, so they may be packed side by side
        blocks = list(pool.map(block, range(0, height, together)))
    starts = np.cumsum([len(header) + 8 * len(blocks), *(len(block) for block in blocks[:-1])])
    return header + starts.astype("<i8").tobytes() + b"".join(blocks)


@dataclass(frozen=True)
class Header:
    """What a file says of itself before any pixel, and the byte that ends at."""

    stated: dict[str, bytes]
    version: int
    end: int

    @property
    def channels(self) -> dict[str, np.dtype]:
        """The planes by name, and what kind of number each holds."""
        found, rest = {}, self.stated["channels"]
        while rest[0]:
            name, rest = rest.split(b"\0", 1)
            found[name.decode()] = np.dtype("<f2" if rest[0] == 1 else "<f4")
            rest = rest[16:]                # how it is to be thought of, and how many pixels apart its numbers are
        return found

    @property
    def size(self) -> tuple[int, int]:
        left, top, right, bottom = unpack_from("<4i", self.stated["dataWindow"])
        return right - left + 1, bottom - top + 1

    @property
    def packing(self) -> str:
        return next(name for name, (code, _) in PACKINGS.items() if code == self.stated["compression"][0])


def probe(file: bytes) -> Header:
    stated, at = {}, 8
    while file[at]:
        name, kind, _ = file[at:at + 600].split(b"\0", 2)
        at += len(name) + len(kind) + 2
        length, = unpack_from("<i", file, at)
        stated[name.decode()] = file[at + 4:at + 4 + length]
        at += 4 + length
    return Header(stated, unpack_from("<i", file, 4)[0], at + 1)


def read(file: bytes) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """The planes of a file by name, and the byte each of its blocks starts at."""
    header = probe(file)
    (width, height), together = header.size, PACKINGS[header.packing][1]
    row = np.dtype([(name, kind, (width,)) for name, kind in header.channels.items()])
    starts = np.frombuffer(file, "<i8", -(-height // together), header.end)
    planes = {name: np.empty((height, width), kind) for name, kind in header.channels.items()}

    def lay(start: int) -> None:
        y, length = unpack_from("<2i", file, start)
        rows = min(together, height - y)
        lines = np.frombuffer(unpacked(file[start + 8:start + 8 + length], rows * row.itemsize), row)
        for name, plane in planes.items():
            plane[y:y + rows] = lines[name]

    with ThreadPoolExecutor() as pool:
        list(pool.map(lay, starts))
    return planes, starts
