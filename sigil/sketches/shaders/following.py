"""The function as it is written, with what each line of it answers at one pixel, and what eight of the lines answer everywhere."""

import zlib

from sigil import Graphics, Image, Path, kit
from sigil.elements import Element, box, canvas, grid, image, text

from shaders.dial import SCENE, SHARED, dial, taken
from shaders.hero import HIGH, PIXEL, WIDE, clocked
from shaders.trace import everywhere, values

INK, RED, GREY, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "rule", "cell"))
STEPS = 40

# The pictures are of a part of the view, with the dial in the middle of it: how much nearer, and about which pixel of the view.
NEARER, ABOUT = 1.7, (548, 500)
AIM = dict(zoom=2.25 * NEARER, shift=(NEARER * (0.30 + (2 * ABOUT[0] - WIDE) / HIGH), NEARER * (0.36 - (2 * ABOUT[1] - HIGH) / HIGH)))

# A line of the program by its first words, what is asked of it, and how the answer is said.
LOOK = [
    ("let q = (uv - 0.5)", ("q.x", "q.y"), "{:.3f}, {:.3f}"),
    ("let way = normalize(turned", ("way.x", "way.y", "way.z"), "{:.2f} east, {:.2f} up, {:.2f} south"),
    ("let t = march(eye, way)", ("t",), "{:.4f} m from the eye"),
    ("let p = eye + way * t;", ("p.x * 1000.0", "p.y * 1000.0", "p.z * 1000.0"), "{:.0f}, {:.0f}, {:.0f} mm"),
    ("let body = map(p).y;", ("body",), "{:.0f}, which is brass"),
    ("let n = facing(p", ("n.x", "n.y", "n.z"), "{:.2f}, {:.2f}, {:.2f}: up"),
    ("spot = t * 2.0", ("spot * 1000.0",), "{:.2f} mm to a pixel"),
]
METAL = [
    ("cut = engraved(p.xz);", ("cut", "hour_at(vec2(p.x, FOOT - p.z))"), "{:.2f} of it is cut, at {}"),
    ("let age = params.patina", ("age",), "{:.2f} dulled"),
    ("let shine = min(", ("shine",), "{:.3f}"),
    ("let lit = sunlight()", ("lit.x", "shadow(p + smooth_ * 0.0012)"), "{:.2f}, for {:.2f} of the sun is seen"),
    ("let mirrored = mix(close", ("mirrored.x", "mirrored.y", "mirrored.z"), "{:.2f}, {:.2f}, {:.2f}"),
    ("let c = f * (mirrored", ("c.x", "c.y", "c.z"), "{:.3f}, {:.3f}, {:.3f}"),
]


def _source_of(name: str, text_of: str) -> list[str]:
    """The lines of one function of the program."""
    lines = text_of.splitlines()
    start = next(place for place, line in enumerate(lines) if line.startswith(f"fn {name}("))
    return lines[start:next(place for place in range(start, len(lines)) if lines[place] == "}") + 1]


def _answers(asked: list) -> dict[str, str]:
    """What each line answers at the pixel, in words."""
    each = [(line, value) for line, names, _ in asked for value in names]
    numbers = iter(values(each, PIXEL, (WIDE, HIGH)))
    said = {}
    for line, names, words in asked:
        # What rounds to nothing is written without a sign.
        got = [value if abs(value) > 5e-4 else 0.0 for value in (next(numbers) for _ in names)]
        if line.startswith("cut"):
            got[1] = clocked(got[1])
        said[line] = words.format(*got)
    return said


def _listed(lines: list[str], said: dict[str, str]) -> list[Element]:
    """Lines of code, each with its answer at the far side."""
    cells = []
    for line in lines:
        answer = next((words for start, words in said.items() if line.strip().startswith(start)), None)
        cells += [text(line or " ", classes="code", font_size=10.5, white_space="pre", color=INK if answer else GREY),
                  text(answer or " ", classes="code", font_size=10.5, white_space="pre", color=INK, font_weight=700)]
    return cells


def _ray() -> Element:
    """The way the ray went, from the side: a circle for each step, as wide as it was free to go."""
    asked = [("let off = map(eye + way * t).x;", f"select(told[{each}], t, i == {each})") for each in range(STEPS)]
    asked += [("let off = map(eye + way * t).x;", f"select(told[{STEPS + each}], off, i == {each})") for each in range(STEPS)]
    asked += [("let way = normalize(turned", "way.y"), ("let way = normalize(turned", "eye.y"), ("let p = eye + way * t;", "t")]
    got = values(asked, PIXEL, (WIDE, HIGH))
    down, eye, end = got[-3:]
    steps = [(went, off) for went, off in zip(got[:STEPS], got[STEPS:2 * STEPS]) if went > 0]
    level = (1 - down * down) ** 0.5

    def draw(pen: Graphics):
        scale = min((pen.width - 40) / (end * level + 0.12), (pen.height - 34 - 14) / eye)

        def at(went: float) -> tuple[float, float]:
            return 16 + went * level * scale, pen.height - 34 - (eye + went * down) * scale

        pen.no_stroke()
        pen.fill(HAIR)
        pen.rect(0, pen.height - 34, pen.width, 34)
        pen.fill(GREY)
        pen.rect(at(end)[0] - 0.1 * scale, pen.height - 34 - 0.014 * scale, 0.2 * scale, 0.014 * scale)
        pen.no_fill()
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height - 34)):
            pen.stroke(INK)
            pen.stroke_width(0.75)
            for went, off in steps:
                pen.circle(*at(went), off * scale)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.line(*at(0), *at(end))
        pen.no_stroke()
        pen.fill(INK)
        for went, _ in steps:
            pen.circle(*at(went), 1.6)
        pen.fill(RED)
        pen.circle(*at(end), 4)
        pen.text_style(kit.SANS, 11)
        pen.fill(GREY)
        pen.text("the eye", 28, 17)
        pen.fill(INK)
        pen.text("stone", 8, pen.height - 12)
    return kit.figure(canvas(draw, height=236), label=f"let t = march(eye, way) is {len(steps)} questions",
                      caption=f"The ray from the side. At each place the program asks how far off the nearest thing is, and goes nine tenths "
                              f"as far: it can meet nothing within that circle. It stops {end:.3f} m out.")


PAPER = "vec3(0.886, 0.871, 0.824)"
VIEWS = [
    ("t", [("let t = march", "t")], f"mix({PAPER}, vec3(0.08), select(0.0, clamp(1.25 - 0.55 * told[0], 0.0, 1.0), told[0] < 12.0))",
     "How far off. What is near is dark."),
    ("body", [("let body = map(p).y;", "body")], f"select(select({PAPER}, vec3(0.56, 0.54, 0.48), told[0] > 0.5), vec3(0.08), told[0] > 1.5)",
     "Which it is: sea and sky are neither."),
    ("n", [("let n = facing(p", "n.x"), ("let n = facing(p", "n.y"), ("let n = facing(p", "n.z")],
     f"select({PAPER}, vec3(told[0], told[2], told[1]) * 0.5 + 0.5, dot(vec3(told[0], told[1], told[2]), vec3(told[0], told[1], told[2])) < 1.1)",
     "Which way it faces: east is red, south green, up blue."),
    ("hour_at(q)", [("let n = facing(p", "select(-1.0, hour_at(vec2(p.x, FOOT - p.z)), n.y > 0.9 && p.y > 0.012)")],
     f"select(mix({PAPER}, vec3(0.08), 0.12 + 0.6 * abs(fract(told[0] * 0.5) * 2.0 - 1.0)), {PAPER}, told[0] < 0.0)",
     "What o'clock. The hours by turns, all round."),
    ("engraved(p.xz)", [("cut = engraved(p.xz);", "cut")], f"mix({PAPER}, vec3(0.08), max(told[0], 0.0))", "How much of it is cut away."),
    ("shadow(p)", [("let n = facing(p", "shadow(p + n * 0.0015)")], f"mix(vec3(0.08), {PAPER}, abs(told[0]))",
     "How much of the sun is seen from there."),
    ("mirrored", [("let mirrored = mix(close", "mirrored.x"), ("let mirrored = mix(close", "mirrored.y"), ("let mirrored = mix(close", "mirrored.z")],
     f"select(pow(max(vec3(told[0], told[1], told[2]), vec3(0.0)) * 0.5, "
     f"vec3(0.4545)), {PAPER}, told[0] < 0.0)", "What the brass shows of its surroundings."),
]


def _ringed(picture: Image) -> Element:
    """A picture of the view with the pixel ringed in it."""
    left, top = (size / 2 + (pixel - about) * NEARER * 325 / WIDE for size, pixel, about in zip((325, 172), PIXEL, ABOUT))
    return box(image(picture, width=325, height=172),
               box(position="absolute", left=left - 5, top=top - 5, width=10, height=10, border_radius=5,
                   border=(1.5, "solid", RED)), position="relative", width=325, height=172)


def section() -> list[Element]:
    look, metal = _answers(LOOK), _answers(METAL)
    lines = _source_of("look", SCENE)
    inside = [line for line in _source_of("brass", SHARED) if any(line.strip().startswith(start) for start in metal)]
    packed = len(zlib.compress((SHARED + SCENE).encode(), 9))
    long = len((SHARED + SCENE).splitlines())
    pictures = [kit.figure(_ringed(everywhere(asked, shown, 325, 172, **AIM)), code=name, caption=caption)
                for name, asked, shown, caption in VIEWS]
    pictures.append(kit.figure(_ringed(taken(dial(**AIM), 325, 172)), code="shade(uv)", caption="All of it, as film takes it."))
    return [
        kit.columns(
            box(grid(*_listed(lines, look), grid_template_columns="640px 1fr", column_gap=16, row_gap=2),
                text("and there, in brass(), among other lines", classes="caption", margin_top=8),
                grid(*_listed(inside, metal), grid_template_columns="640px 1fr", column_gap=16, row_gap=2),
                gap=4, background=CELL, padding=14),
            box(kit.numeral(f"{packed:,}", "bytes", font_size=96, gap=16,
                            caption=f"is the whole program, packed: {long} lines, with no model, no photograph and no texture. Two drawings go "
                                    "in beside it, a sheet of lettering and sixteen colours."),
                _ray(), gap=18),
            spans=(8, 4)),
        kit.comparison(*pictures, columns=4),
    ]
