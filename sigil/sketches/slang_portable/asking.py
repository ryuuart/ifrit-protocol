"""Where the numbers of a program lie, asked of the compiler that compiles it.

The compiler answers no question. It refuses a program, and says why, so each
question here is a program that is wrong in one place, and the answer is read
out of the refusal.
"""

import re
from dataclasses import dataclass
from functools import cache
from struct import unpack

import sigil
from sigil import sketch
from sigil.compositor import shader
from sigil.elements import box

NOTHING = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(); }"


def drawn(program: str, width: int = 1, **uniforms) -> bytes:
    """What a program draws in one row of pixels, a byte for each: how red it is."""
    @sketch(size=(width, 1))
    def pixels():
        return box(width=width, height=1, background=shader(program, **uniforms))
    return sigil.render(pixels, to="device", pixel_ratio=1).rgba8()[::4]


def refusal(program: str, **uniforms) -> str:
    """What the compiler says of a program that it does not take, and nothing of one that it does."""
    try:
        drawn(program, **uniforms)
    except ValueError as problem:
        return str(problem)
    return ""


def type_of(name: str, **uniforms) -> str | None:
    """The type of what a program reads by a name, which the compiler says when it is taken for a `bool`."""
    said = re.search(r"but got `(.+)`", refusal(NOTHING.replace("return", f"let it: bool = {name}; return"), **uniforms))
    return said and said[1]


def end(members, **uniforms) -> tuple[int, str, str]:
    """The byte that some members end at, with the struct that asked it and what the compiler said.

    A struct put there is refused by the byte it would begin at, unless that is
    a multiple of 16. With one number more before it, it is none.
    """
    for more in ((), (("nudge", "f32"),)):
        asked = f"struct Laid {{ {', '.join(f'{name}: {kind}' for name, kind in (*members, *more))}, asked: Asked }}"
        said = re.search(r"The struct member.+ offset (\d+) .+",
                         refusal(f"struct Asked {{ it: f32 }}\n{asked}\nvar<uniform> laid: Laid;\n{NOTHING}", **uniforms))
        if said:
            return int(said[1]) - 4 * len(more), asked, said[0]
    raise ValueError(f"the compiler does not say where {members} end")


def handed(uniforms: dict) -> int:
    """How many bytes a program is handed: where the struct ends that it has these uniforms in."""
    return end([("all", type_of("params", **uniforms))], **uniforms)[0]


@dataclass(frozen=True)
class Member:
    """One name of a program: its type, the byte it begins at, how many it takes, and how that was asked and answered."""

    name: str
    type: str
    at: int
    size: int
    asked: str
    said: str

    @property
    def rows(self) -> int:
        """How many rows a list has room for, and 0 of what is no list."""
        return int(re.search(r", (\d+)>|$", self.type)[1] or 0)


@dataclass(frozen=True)
class Layout:
    """The members of a program's uniforms, given in one order."""

    members: tuple[Member, ...]
    size: int

    @property
    def holes(self) -> int:
        """How many bytes hold nothing."""
        return self.size - sum(member.size for member in self.members)

    @property
    def words(self) -> dict[tuple[str, int], int]:
        """The byte that each number of four bytes lies at, by its name and its place under it."""
        return {(member.name, place): member.at + 4 * place for member in self.members for place in range(member.size // 4)}


class Asked:
    """What was asked about some uniforms: their types once, and where they lie in every order they are given in."""

    def __init__(self, uniforms: dict):
        self.uniforms = uniforms
        # A list has beside it how many rows it holds. What a program does not have has no type.
        self.types = {name: told for given in uniforms for name in (given, f"{given}_count")
                      if (told := type_of(f"params.{name}", **uniforms))}
        # Many orders begin alike.
        self._end = cache(end)

    def layout(self, order) -> Layout:
        """Where everything is when the uniforms are given in an order.

        The names are asked about in a struct that states them again in that
        order, and how long it is must be how long the program's own is.
        """
        typed = tuple((name, self.types[name]) for given in order for name in (given, f"{given}_count") if name in self.types)
        members = []
        for place, (name, kind) in enumerate(typed):
            size = self._end(((name, kind),))[0]
            after, asked, said = self._end(typed[:place + 1])
            members.append(Member(name, kind, after - size, size, asked, said))
        size = handed({name: self.uniforms[name] for name in order})
        if not 0 <= size - after < 16:
            raise ValueError(f"the program has {size} bytes, and what was asked about it ends at {after}")
        return Layout(tuple(members), size)

    def held(self, order) -> bytes:
        """The bits of every number that a program reads by its name, one name after another."""
        words = []
        for name, kind in self.types.items():
            rows, numbers = re.search(r", (\d+)>", kind), re.search(r"vec(\d)", kind)
            axes = [f".{axis}" for axis in "xyzw"[:int(numbers[1])]] if numbers else [""]
            words += [f"bitcast<u32>(params.{name}{row}{axis})"
                      for row in ([f"[{row}]" for row in range(int(rows[1]))] if rows else [""]) for axis in axes]
        return drawn(f"""
            fn shade(uv: vec2<f32>) -> vec4<f32> {{
                var words = array<u32, {len(words)}>({", ".join(words)});
                let byte = u32(uv.x * {4 * len(words)}.0);
                let bits = (words[byte / 4u] >> (8u * (byte % 4u))) & 255u;
                return vec4<f32>(f32(bits) / 255.0, 0.0, 0.0, 1.0);
            }}""", 4 * len(words), **{name: self.uniforms[name] for name in order})

    def numbers(self, order) -> dict[tuple[str, int], tuple[str, str]]:
        """Each number a program reads, as it is written and as its four bytes, by its name and its place under it."""
        bits, read, first = self.held(order), {}, 0
        for name, kind in self.types.items():
            for place in range(self._end(((name, kind),))[0] // 4):
                four = bits[first:first + 4]
                read[name, place] = f"{unpack('<I' if kind == 'u32' else '<f', four)[0]:g}", four.hex(" ")
                first += 4
        return read
