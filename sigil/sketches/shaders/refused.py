"""What the compiler refuses, beside the line it refuses, and four mistakes that nobody reports."""

import re
from textwrap import wrap

from sigil import kit
from sigil.compositor import Node, shader, stack
from sigil.elements import Element, box, image, row, span, text

from shaders.asking import NOTHING, refusal
from shaders.dial import taken

RED, GREY, INK = kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.figure
HEAD = "fn shade(uv: vec2<f32>) -> vec4<f32> {"
METAL = dict(brass="#e2b469", gain=0.8)

# The program, the line of it that the author must mend, counted from 1, what else it is given, and what there is to say. Where the fault
# is in the call and in no line, that is 0, and the call is shown over the program.
REFUSED = [
    ("No shade at all", "fn brass(uv: vec2<f32>) -> vec4<f32> {\n    return params.brass;\n}", 1, {},
     "The library calls shade(), so the compiler notices in the library’s own code, at a line you did not write."),
    ("No program at all", "a dial of brass on stone", 1, {}, "It stops at the first word, where a declaration such as fn should be."),
    ("Another language by habit", f"{HEAD}\n    vec3 c = params.brass.rgb;\n    return vec4(c, "
                                  f"1.0);\n}}", 2, {}, "This is GLSL. In WGSL write: let c = params.brass.rgb;"),
    ("Part of a colour set", f"{HEAD}\n    var c = params.brass;\n    c.rgb = c.rgb * params.gain;\n    return c;\n}}", 3, {},
     "One part of a vector can be assigned, such as c.r, but not three at once."),
    ("A whole number times a real", f"{HEAD}\n    let hour = i32(uv.x * 24.0);\n    return params.brass * (hour * params.gain);\n}}", 3, {},
     "Whole numbers are not converted for you. Write f32(hour)."),
    ("A name misspelt where it "
     "is read", f"{HEAD}\n    return params.brass * params.gian;\n}}", 2, {}, "The compiler names the wrong word but does not list the right ones."),
    ("Numbers four bytes apart", "struct Own { hours: array<f32, 3> }\nvar<uniform> "
                                 "own: Own;\n" + NOTHING.replace("{ return", "{\n    return").replace("; }", ";\n}"), 1, {},
     "The items of a list must lie 16 bytes apart. The library sees to that when you give the numbers as rows of one."),
    ("A name the language keeps", f"{HEAD}\n    return params.brass;\n}}", 0, dict(target=0.5),
     "The word target is reserved in WGSL. The library writes a struct with that name in it, and that is what is refused."),
]

METALS = [(0.88, 0.70, 0.41), (0.88, 0.54, 0.41), (0.86, 0.86, 0.85), (0.45, 0.44, 0.42)]


def _said(program: str, width: int, **given) -> list[str]:
    """A refusal as the compiler wrote it: its sentence, the line it points at, and its last reason."""
    message = refusal(program, **METAL, **given)
    sentence = re.search(r"^Shader .*?error: (.+?)(?: \(`.*)?$", message, re.MULTILINE) or re.search(r"error: (.+)", message)
    place = re.search(r"^ *┌─ .+\n.*\n(\d+ │ .+)\n( *│ *\^+)", message, re.MULTILINE)
    lines = wrap(sentence[1], width) if sentence else wrap(message.splitlines()[0], width)
    if place:
        lines += [place[0].splitlines()[0][:width], place[1][:width], place[2][:width]]
    reasons = re.findall(r"^ *= .+$", message, re.MULTILINE)
    return lines + (wrap(reasons[-1], width, subsequent_indent="    ") if reasons else [])


def _refused(label: str, program: str, wrong: int, given: dict, caption: str) -> Element:
    said = "\n".join(_said(program, 49, **given))
    if given:
        call = ", ".join(f"{name}={value}" for name, value in given.items())
        program, wrong = f"shader(PROGRAM, {call})\n\n{program}", 1
    lines = [span(line + "\n", color=RED if place == wrong else INK, font_weight=700 if place == wrong else 400)
             for place, line in enumerate(program.splitlines(), 1)]
    return kit.figure(
        kit.well(text(*lines, classes="code", white_space="pre", color=INK, font_size=10, line_height="14px", height=72),
                 text(said, classes="code", white_space="pre", color=GREY, font_size=10, line_height="13px"),
                 place="start", padding=12, gap=8, height=176),
        label=label, caption=caption)


CHECKS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cell = floor(uv * vec2(26.0, 6.0));
    return vec4(mix(vec3(0.62, 0.60, 0.55), vec3(0.42, 0.40, 0.36), (cell.x + cell.y) % 2.0), 1.0);
}
"""


def _silent() -> list[tuple[str, str | tuple[str, ...], str, Node | tuple[Node, ...]]]:
    """Mistakes that are drawn. The first is two pictures, side by side."""
    return [
        ("A name misspelt where it is given", ("gain=0.5, gian=1", "gain=1"),
         "At the left gian is a slip for gain. The right name still has its old value, so nothing is said and nothing is brighter. At the "
         "right it is spelt as meant.",
         tuple(shader(f"{HEAD}\n    return vec4(params.brass.rgb * params.gain * mix(0.6, 1.0, uv.x), 1.0);\n}}", brass="#e2b469", **given)
               for given in (dict(gain=0.5, gian=1), dict(gain=1)))),
        ("A row past the last", "params.three[row], params.four[row]",
         "Seven rows are read. Above, three were given: there is room for no more, and this device repeats the last. Below, four were "
         "given: there is room for seven, and the empty ones are black.",
         shader(f"""{HEAD}
             let row = u32(uv.x * 7.0); let line = step(0.03, fract(uv.x * 7.0));
             if (uv.y < 0.48) {{ return vec4(params.three[row].rgb * line, 1.0); }}
             if (uv.y < 0.52) {{ return vec4(0.957, 0.949, 0.929, 1.0); }}
             return vec4(params.four[row].rgb * line, 1.0);
         }}""", three=METALS[:3], four=METALS)),
        ("The root of less than nothing", "sqrt(1.0 - dot(p, p))",
         "Outside the ball the root has no answer. This device draws that black. Another may draw something else.",
         shader(f"{HEAD}\n    let p = (uv - 0.5) * vec2(5.4, 2.0) * 1.1;\n    return vec4(params.brass.rgb * sqrt(1.0 - dot(p, p)), "
                f"1.0);\n}}", brass="#e2b469")),
        ("A colour not multiplied by its alpha", "vec4(brass, near)",
         "At the left the colour is added even where its alpha is 0. At the right it is multiplied first: vec4(brass * near, near).",
         stack(shader(CHECKS), shader(f"""{HEAD}
             let right = step(0.5, uv.x);
             let near = smoothstep(1.0, 0.0, length((uv - vec2(0.25 + 0.5 * right, 0.5)) * vec2(5.4, 2.0)));
             return vec4(params.brass.rgb * mix(1.0, near, right), near);
         }}""", brass="#e2b469"))),
    ]


def _drawn(label: str, code, caption: str, made) -> Element:
    if isinstance(made, tuple):
        width = (325 - 9) / 2
        return kit.figure(row(*(box(image(taken(each, int(width), 120), width=width, height=120), text(words, classes="code"), gap=6)
                                for words, each in zip(code, made)), gap=9), label=label, caption=caption)
    return kit.figure(image(taken(made, 325, 120), width=325, height=120), label=label, code=code, caption=caption)


def section() -> list[Element]:
    return [
        kit.comparison(*(_refused(*each) for each in REFUSED), columns=4),
        kit.section("What nobody refuses", kit.comparison(*(_drawn(*each) for each in _silent())), minor=True,
                    note="Each of these is a valid program with a mistake in it, and it draws a wrong picture without a word."),
    ]
