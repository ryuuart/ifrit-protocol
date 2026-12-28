"""What the compiler refuses, beside the line it refuses, and four mistakes that nobody tells of."""

import re
from textwrap import wrap

from sigil import kit
from sigil.compositor import Node, shader, stack
from sigil.elements import Element, image, span, text

from shaders.asking import NOTHING, refusal
from shaders.dial import taken

RED, GREY, INK = kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.figure
HEAD = "fn shade(uv: vec2<f32>) -> vec4<f32> {"
METAL = dict(brass="#e2b469", gain=0.8)

# The program, the line of it that is wrong, counted from 1, what else it is given, and what there is to say.
REFUSED = [
    ("No shade at all", "fn brass(uv: vec2<f32>) -> vec4<f32> {\n    return params.brass;\n}", 1, {},
     "It is missed where the library calls it, in a line the author never wrote."),
    ("No program at all", "a dial of brass on stone", 1, {}, "The first word that cannot be read."),
    ("Another language by habit", f"{HEAD}\n    vec3 c = params.brass.rgb;\n    return vec4(c, "
                                  f"1.0);\n}}", 2, {}, "GLSL. Here a name comes before its type, after let or var."),
    ("Part of a colour set", f"{HEAD}\n    var c = params.brass;\n    c.rgb = c.rgb * params.gain;\n    return c;\n}}", 3, {},
     "One number of a vector may be set, and three of them may not."),
    ("A whole number times a real", f"{HEAD}\n    let hour = i32(uv.x * 24.0);\n    return params.brass * (hour * params.gain);\n}}", 3, {},
     "Nothing is turned into a real by itself: f32(hour)."),
    ("A name misspelt where it is read", f"{HEAD}\n    return params.brass * params.gian;\n}}", 2, {}, "It is told, and not which names there are."),
    ("Numbers four bytes apart", "struct Own { hours: array<f32, 3> }\nvar<uniform> "
                                 "own: Own;\n" + NOTHING.replace("{ return", "{\n    return").replace("; }", ";\n}"), 1, {},
     "So a list of single numbers is given as rows, one number in each."),
    ("A name the language keeps", f"{HEAD}\n    return params.brass;\n}}", 0, dict(target=0.5),
     "shader(…, target=0.5), and no line of the program is wrong. The line that is refused is the library’s."),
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
    lines = [span(line + "\n", color=RED if place == wrong else INK, font_weight=700 if place == wrong else 400)
             for place, line in enumerate(program.splitlines(), 1)]
    return kit.figure(
        kit.well(text(*lines, classes="code", white_space="pre", color=INK, font_size=10, line_height="14px", height=72),
                 text("\n".join(_said(program, 49, **given)), classes="code", white_space="pre", color=RED, font_size=10, line_height="13px"),
                 place="start", padding=12, gap=8, height=176),
        label=label, caption=caption)


CHECKS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cell = floor(uv * vec2(26.0, 6.0));
    return vec4(mix(vec3(0.62, 0.60, 0.55), vec3(0.42, 0.40, 0.36), (cell.x + cell.y) % 2.0), 1.0);
}
"""


def _silent() -> list[tuple[str, str, str, Node]]:
    """Mistakes that are drawn."""
    return [
        ("A name misspelt where it is given", "shader(BRASS, gian=1.6)", "The program does not read it, so nothing is said, and nothing is brighter.",
         shader(f"{HEAD}\n    return vec4(params.brass.rgb * mix(0.55, 1.0, uv.x), 1.0);\n}}", brass="#e2b469", gian=1.6)),
        ("A row past the last", "params.metals[5]",
         "Above, of three: that is all the room there is, and this device goes on with the last. "
         "Below, of four: there is room for seven, and what was not given is black.",
         shader(f"""{HEAD}
             let row = u32(uv.x * 7.0); let line = step(0.03, fract(uv.x * 7.0));
             if (uv.y < 0.48) {{ return vec4(params.three[row].rgb * line, 1.0); }}
             if (uv.y < 0.52) {{ return vec4(0.957, 0.949, 0.929, 1.0); }}
             return vec4(params.four[row].rgb * line, 1.0);
         }}""", three=METALS[:3], four=METALS)),
        ("The root of less than nothing", "sqrt(1.0 - dot(p, p))",
         "Past the rim it is no number, and black on this device. Another may draw it otherwise.",
         shader(f"{HEAD}\n    let p = (uv - 0.5) * vec2(5.4, 2.0) * 1.1;\n    return vec4(params.brass.rgb * sqrt(1.0 - dot(p, p)), "
                f"1.0);\n}}", brass="#e2b469")),
        ("A colour not multiplied by its alpha", "vec4(brass, near)",
         "At the left it is added to the ground, and where there should be none of it too. At the right it is brass * near.",
         stack(shader(CHECKS), shader(f"""{HEAD}
             let right = step(0.5, uv.x);
             let near = smoothstep(1.0, 0.0, length((uv - vec2(0.25 + 0.5 * right, 0.5)) * vec2(5.4, 2.0)));
             return vec4(params.brass.rgb * mix(1.0, near, right), near);
         }}""", brass="#e2b469"))),
    ]


def section() -> list[Element]:
    return [
        kit.comparison(*(_refused(*each) for each in REFUSED), columns=4),
        kit.section("And what nobody refuses", kit.comparison(*(
            kit.figure(image(taken(made, 325, 120), width=325, height=120), label=label, code=code, caption=caption)
            for label, code, caption, made in _silent())), minor=True, note="These are programs, and a picture comes of each."),
    ]
