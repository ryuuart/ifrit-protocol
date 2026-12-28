"""The faces the sheet carries, registered from their files, and what each file says of itself.

``register_font`` answers the name of a family and nothing more, and no layout says what face it came to. So what a
specimen has to state of its face, its axes with their ends, how many characters it draws and which other forms it holds, is
read here from the tables of the file.
"""

import struct
from functools import cached_property
from pathlib import Path
from typing import NamedTuple

from sigil.text import register_font

HERE = Path(__file__).parent


class Axis(NamedTuple):
    """An axis of a variable face: its tag, its least, its default and its most, and the name the face gives it."""

    tag: str
    least: float
    default: float
    most: float
    name: str


class File:
    """A font read as its tables, big-endian numbers at stated places."""

    def __init__(self, name: str) -> None:
        self.path = HERE / name
        self.data = self.path.read_bytes()
        count, = struct.unpack_from(">H", self.data, 4)
        self.at = {tag.decode("ascii"): start for tag, _, start, _ in struct.iter_unpack(">4sIII", self.data[12:12 + 16 * count])}

    def number(self, table: str, offset: int, kind: str = "H") -> int:
        return struct.unpack_from(f">{kind}", self.data, self.at[table] + offset)[0]

    @cached_property
    def names(self) -> dict[int, str]:
        """What the file says in words, by the number each kind of name has."""
        start = self.at["name"]
        records, words = struct.unpack_from(">HH", self.data, start + 2)
        return {what: self.data[start + words + offset:][:length].decode("utf-16-be")
                for platform, _, _, what, length, offset in struct.iter_unpack(">6H", self.data[start + 6:][:12 * records]) if platform == 3}

    @cached_property
    def axes(self) -> list[Axis]:
        if "fvar" not in self.at:
            return []
        start = self.at["fvar"]
        first, _, count, size = struct.unpack_from(">4H", self.data, start + 4)
        found = []
        for place in range(count):
            tag, least, default, most, _, name = struct.unpack_from(">4siiiHH", self.data, start + first + place * size)
            found.append(Axis(tag.decode("ascii"), least / 65536, default / 65536, most / 65536, self.names.get(name, "")))
        return found

    @property
    def glyphs(self) -> int:
        return self.number("maxp", 4)

    @property
    def units(self) -> int:
        return self.number("head", 18)

    @property
    def weight(self) -> int:
        return self.number("OS/2", 4)

    @property
    def slant(self) -> str:
        return "italic" if self.number("OS/2", 62) & 1 else "upright"

    @cached_property
    def characters(self) -> int:
        """How many characters the file has a drawing for: the ranges of its table of characters, in either of the two forms."""
        start = self.at["cmap"]
        tables = [start + offset for _, _, offset in struct.iter_unpack(">HHI", self.data[start + 4:][:8 * self.number("cmap", 2)])]
        most = 0
        for table in tables:
            form, = struct.unpack_from(">H", self.data, table)
            if form == 12:
                groups, = struct.unpack_from(">I", self.data, table + 12)
                most = max(most, sum(last - first + 1 for first, last, _ in struct.iter_unpack(">III", self.data[table + 16:][:12 * groups])))
            elif form == 4:
                count = struct.unpack_from(">H", self.data, table + 6)[0] // 2
                lasts = struct.unpack_from(f">{count}H", self.data, table + 14)
                firsts = struct.unpack_from(f">{count}H", self.data, table + 16 + 2 * count)
                most = max(most, sum(last - first + 1 for first, last in zip(firsts, lasts) if first != 0xFFFF))
        return most

    @cached_property
    def forms(self) -> list[str]:
        """The tags of the other forms the face holds, as ``font_feature_settings`` names them."""
        if "GSUB" not in self.at:
            return []
        table = self.at["GSUB"] + self.number("GSUB", 6)
        count, = struct.unpack_from(">H", self.data, table)
        return sorted({self.data[table + 2 + 6 * place:][:4].decode("ascii") for place in range(count)})


FLEX_FILE, STIX_FILE, STIX_ONE_FILE, MACHINE_FILE = (
    File(name) for name in ("RobotoFlex.ttf", "STIXTwoText.ttf", "STIXTwoText-Regular.ttf", "MachineType.ttf"))

FLEX, = register_font(FLEX_FILE.path)
STIX, = register_font(STIX_FILE.path, family="Specimen Stix")
register_font(HERE / "STIXTwoText-Italic.ttf", family=STIX)
STIX_ONE, = register_font(STIX_ONE_FILE.path, family="Stix of one weight")       # with neither a bold nor an italic beside it
MACHINE, = register_font(MACHINE_FILE.path)


def at(**axes: float) -> dict[str, str]:
    """The style that puts a face on its axes, always in the one order the names are given in."""
    return {"font_variation_settings": ", ".join(f'"{tag}" {value:g}' for tag, value in axes.items())}
