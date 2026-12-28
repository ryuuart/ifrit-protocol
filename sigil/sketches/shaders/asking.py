"""Where the numbers of a program lie, asked of the compiler that compiles it.

This stands in for a word the library does not have: a program says nothing of
its own layout. The compiler answers no question either. It refuses a program,
and says why, so each question here is a program that is wrong in one place,
and the answer is read out of the refusal.

All of it therefore hangs on how the messages of the device are worded. The
patterns that read them are in this file and nowhere else, and one that finds
nothing raises an error with the message it was read from.
"""

import re
from dataclasses import dataclass
from functools import cache
from struct import unpack
from textwrap import wrap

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


def fault(program: str, width: int, **uniforms) -> list[str]:
    """A refusal in lines of a width: its sentence, the place it points at, and the last reason it gives."""
    message = refusal(program, **uniforms)
    sentence = re.search(r"^Shader .*?error: (.+?)(?: \(`.*)?$", message, re.MULTILINE)
    place = re.search(r"^ *┌─ .+\n.*\n(\d+ │ .+)\n( *│ *\^+)", message, re.MULTILINE)
    if not sentence or not place:
        raise ValueError(f"no fault and its place are found in what the compiler said: {message!r}")
    where = place[0].splitlines()[0]
    reasons = re.findall(r"^ *= .+$", message, re.MULTILINE)
    return [*wrap(sentence[1], width), where, place[1], place[2],
            *(wrap(reasons[-1], width, subsequent_indent="    ") if reasons else ())]


def type_of(name: str, **uniforms) -> str | None:
    """The type of what a program reads by a name, which the compiler says when it is taken for a `bool`.

    None is of a name that the program does not have."""
    message = refusal(NOTHING.replace("return", f"let it: bool = {name}; return"), **uniforms)
    found = re.search(r"but got `(.+)`", message)
    return found and found[1]


def end(members, **uniforms) -> tuple[int, str, str]:
    """The byte that some members end at, with the struct that asked it and what the compiler said.

    A struct put there is refused by the byte it would begin at, unless that is
    a multiple of 16. With one number more before it, it is none.
    """
    for padding in ((), (("nudge", "f32"),)):
        listed = ", ".join(f"{name}: {kind}" for name, kind in (*members, *padding))
        question = f"struct Laid {{ {listed}, asked: Asked }}"
        message = refusal(f"struct Asked {{ it: f32 }}\n{question}\nvar<uniform> laid: Laid;\n{NOTHING}", **uniforms)
        answer = re.search(r"The struct member.+ offset (\d+) .+", message)
        if answer:
            return int(answer[1]) - 4 * len(padding), question, answer[0]
    raise ValueError(f"the compiler does not say where {members} end: {message!r}")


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
    question: str
    answer: str

    @property
    def rows(self) -> int:
        """How many rows a list has room for, and 0 of what is no list."""
        return int(re.search(r", (\d+)>|$", self.type)[1] or 0)

    @property
    def stride(self) -> int:
        """How many bytes lie from one row of a list to the next, and 0 of what is no list."""
        return self.size // self.rows if self.rows else 0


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
    def inside(self) -> int:
        """How many bytes hold nothing before the last member begins."""
        return self.members[-1].at - sum(member.size for member in self.members[:-1])

    def __getitem__(self, name: str) -> Member:
        return next(member for member in self.members if member.name == name)


class Inquiry:
    """All that is asked about some uniforms: their types once, and where they lie in every order they are given in."""

    def __init__(self, uniforms: dict):
        self.uniforms = uniforms
        # The library puts a `u32` after each list, `<name>_count`, which is how many rows of it were given.
        self.types = {name: kind for given in uniforms for name in (given, f"{given}_count")
                      if (kind := type_of(f"params.{name}", **uniforms))}
        # Many orders begin alike.
        self._end = cache(end)

    def layout(self, order) -> Layout:
        """Where everything is when the uniforms are given in an order.

        No refusal tells of the members of the program's own struct one by one,
        so they are asked about in a struct that states them again: in the order
        they were given, the count of a list right after it. Were that not how
        the library lays them, the two structs would be found of two lengths,
        or :meth:`held` would read other numbers than were given.
        """
        typed = tuple((name, self.types[name])
                      for given in order for name in (given, f"{given}_count") if name in self.types)
        members = []
        for place, (name, kind) in enumerate(typed):
            size = self._end(((name, kind),))[0]
            after, question, answer = self._end(typed[:place + 1])
            members.append(Member(name, kind, after - size, size, question, answer))
        size = handed({name: self.uniforms[name] for name in order})
        if not 0 <= size - after < 16:
            raise ValueError(f"the program has {size} bytes, and what was asked about it ends at {after}")
        return Layout(tuple(members), size)

    def held(self, order) -> bytes:
        """The bits of every number that a program reads by its name, one name after another.

        It draws them: a pixel for each byte, as red as the byte is large."""
        words = []
        for name, kind in self.types.items():
            rows, numbers = re.search(r", (\d+)>", kind), re.search(r"vec(\d)", kind)
            axes = [f".{axis}" for axis in "xyzw"[:int(numbers[1])]] if numbers else [""]
            places = [f"[{row}]" for row in range(int(rows[1]))] if rows else [""]
            words += [f"bitcast<u32>(params.{name}{place}{axis})" for place in places for axis in axes]
        return drawn(f"""
            fn shade(uv: vec2<f32>) -> vec4<f32> {{
                var words = array<u32, {len(words)}>({", ".join(words)});
                let byte = u32(uv.x * {4 * len(words)}.0);
                let bits = (words[byte / 4u] >> (8u * (byte % 4u))) & 255u;
                return vec4<f32>(f32(bits) / 255.0, 0.0, 0.0, 1.0);
            }}""", 4 * len(words), **{name: self.uniforms[name] for name in order})

    def numbers(self, order) -> dict[tuple[str, int], tuple[str, str]]:
        """Each number a program reads, as it is written and as its four bytes, by its name and its place under it."""
        bits, read, start = self.held(order), {}, 0
        for name, kind in self.types.items():
            for place in range(self._end(((name, kind),))[0] // 4):
                four = bits[start:start + 4]
                read[name, place] = f"{unpack('<I' if kind == 'u32' else '<f', four)[0]:g}", four.hex(" ")
                start += 4
        return read
