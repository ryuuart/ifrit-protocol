"""The function as it is written, with what its lines answer at one pixel, and what eight of them answer everywhere."""

import zlib

from sigil import Graphics, Image, Path, io, kit
from sigil.elements import Element, box, canvas, grid, image, row, text

from shaders.dial import SCENE, SECTION, SHARED, dial, taken
from shaders.facts import HOUR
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
    ("cut = engraved(p.xz);", ("cut", "hour_at(vec2(p.x, FOOT - p.z))"), "{:.2f} cut away; its hour is {}"),
    ("let age = params.patina", ("age",), "{:.2f} dulled"),
    ("let shine = min(", ("shine",), "{:.3f}"),
    ("let lit = sunlight()", ("lit.x", "shadow(p + smooth_ * 0.0012) * 100.0"), "{:.2f}, with {:.0f}% of the sun in view"),
    ("let mirrored = mix(close", ("mirrored.x", "mirrored.y", "mirrored.z"), "{:.2f}, {:.2f}, {:.2f}"),
    ("let c = f * (mirrored", ("c.x", "c.y", "c.z"), "{:.3f}, {:.3f}, {:.3f}"),
]
FILM = [
    ("let c = c0 * params.exposure", ("c.x", "c.y", "c.z"), "{:.3f}, {:.3f}, {:.3f}"),
    ("let kept = c", ("kept.x", "kept.y", "kept.z"), "{:.3f}, {:.3f}, {:.3f}"),
]


def _source_of(name: str, text_of: str) -> list[str]:
    """The lines of one function of the program."""
    lines = text_of.splitlines()
    start = next(place for place, line in enumerate(lines) if line.startswith(f"fn {name}("))
    return lines[start:next(place for place in range(start, len(lines)) if lines[place] == "}") + 1]


def _answers(asked: list) -> dict[str, list[float]]:
    """What each line answers at the pixel."""
    numbers = iter(values([(line, value) for line, names, _ in asked for value in names], PIXEL, (WIDE, HIGH)))
    # What rounds to nothing is written without a sign.
    return {line: [value if abs(value) > 5e-4 else 0.0 for value in (next(numbers) for _ in names)] for line, names, _ in asked}


def _worded(asked: list, got: dict[str, list[float]]) -> dict[str, str]:
    """The answers as they are printed. The engraver's line says an hour."""
    return {line: words.format(got[line][0], clocked(got[line][1])) if line.startswith("cut") else words.format(*got[line])
            for line, _, words in asked}


def _listed(lines: list[str], said: dict[str, str]) -> list[Element]:
    """Lines of code, each with its answer at the far side."""
    cells = []
    for line in lines:
        answer = next((words for start, words in said.items() if line.strip().startswith(start)), None)
        cells += [text(line or " ", classes="code", font_size=10.5, white_space="pre", color=INK if answer else GREY),
                  text(answer or " ", classes="code", font_size=10.5, white_space="pre", color=INK, font_weight=700)]
    return cells


RAY = 440, 262, 46       # the picture of the ray, and how much of its height is stone


def _ray() -> Element:
    """The way the ray went, from the side: a circle for each step, as wide as it was free to go."""
    asked = [("let off = map(eye + way * t).x;", f"select(told[{each}], t, i == {each})") for each in range(STEPS)]
    asked += [("let off = map(eye + way * t).x;", f"select(told[{STEPS + each}], off, i == {each})") for each in range(STEPS)]
    asked += [("let way = normalize(turned", f"{of}.{axis}") for of in ("eye", "way") for axis in "xyz"]
    got = values([*asked, ("let p = eye + way * t;", "t")], PIXEL, (WIDE, HIGH))
    eye, way, end = got[-7:-4], got[-4:-1], got[-1]
    steps = [(went, off) for went, off in zip(got[:STEPS], got[STEPS:2 * STEPS]) if went > 0]
    level = (1 - way[1] ** 2) ** 0.5
    wide, high, under = RAY
    left = 0.05                                             # of a metre, before the eye
    scale = wide / (left + end * level + 0.44)               # and so much past the pixel, which is the rest of the plate
    behind = dial(SECTION, eye=eye, way=way, corner=(-left, (high - under) / scale), size=(wide / scale, high / scale),
                  paper=kit.PALETTE.background, stone_ink=HAIR, brass_ink=INK, style_ink=kit.PALETTE.sky)

    def at(went: float) -> tuple[float, float]:
        return (left + went * level) * scale, high - under - (eye[1] + went * way[1]) * scale

    def draw(pen: Graphics):
        pen.no_fill()
        with pen.layer(clip=Path.rect(0, 0, wide, high - under)):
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
        pen.circle(*at(end), 3)
        pen.text_style(kit.SANS, 11)
        pen.fill(INK)
        pen.text("the eye", at(0)[0] + 10, at(0)[1] - 2)
        pen.text("stone", 8, high - 12)
        pen.text_align("right")
        pen.text("brass, where the ray’s own plane cuts it", wide - 8, high - 12)
        pen.fill(GREY)
        pen.text("the style, beside that plane", wide - 8, high - under - 0.31 * scale)
    return kit.figure(box(canvas(draw, width=wide, height=high), background=behind, width=wide, height=high),
                      label=f"march(eye, way) asks {len(steps)} times how far off things are",
                      caption=f"A true section along the ray, drawn by the program’s own numbers. At each dot it asks how far off the "
                              f"nearest thing is. Nothing lies within that circle, so it goes nine tenths of the way across it and asks "
                              f"again. It meets the brass {end:.3f} m from the eye.")


PAPER = "vec3(0.886, 0.871, 0.824)"
VIEWS = [
    ("t", [("let t = march", "t")], f"mix({PAPER}, vec3(0.08), select(0.0, clamp(1.25 - 0.55 * told[0], 0.0, 1.0), told[0] < 12.0))",
     "How far the ray went. Near is dark."),
    ("body", [("let body = map(p).y;", "body")], f"select(select({PAPER}, vec3(0.56, 0.54, 0.48), told[0] > 0.5), vec3(0.08), told[0] > 1.5)",
     "What it met: black is brass, grey is stone. The sea is not met."),
    ("n", [("let n = facing(p", "n.x"), ("let n = facing(p", "n.y"), ("let n = facing(p", "n.z")],
     f"select({PAPER}, vec3(told[0], told[2], told[1]) * 0.5 + 0.5, dot(vec3(told[0], told[1], told[2]), vec3(told[0], told[1], told[2])) < 1.1)",
     "Which way the surface faces: red is east, green south, blue up."),
    ("hour_at(q)", [("let n = facing(p", "select(-1.0, hour_at(vec2(p.x, FOOT - p.z)), n.y > 0.9 && p.y > 0.012)")],
     f"select(mix({PAPER}, vec3(0.08), 0.12 + 0.6 * abs(fract(told[0] * 0.5) * 2.0 - 1.0)), {PAPER}, told[0] < 0.0)",
     "Which hour each place belongs to. Even hours are dark, odd ones light."),
    ("engraved(p.xz)", [("cut = engraved(p.xz);", "cut")], f"mix({PAPER}, vec3(0.08), max(told[0], 0.0))", "What the engraver cut: lines, "
                                                                                                           "numerals and screws."),
    ("shadow(p)", [("let n = facing(p", "shadow(p + n * 0.0015)")], f"mix(vec3(0.08), {PAPER}, abs(told[0]))",
     "How much of the sun can be seen from each place. Black is shadow."),
    ("mirrored", [("let mirrored = mix(close", "mirrored.x"), ("let mirrored = mix(close", "mirrored.y"), ("let mirrored = mix(close", "mirrored.z")],
     f"select(pow(max(vec3(told[0], told[1], told[2]), vec3(0.0)) * 0.5, "
     f"vec3(0.4545)), {PAPER}, told[0] < 0.0)", "What the brass reflects: the sky, and the style standing on it."),
]


def _ringed(picture: Image) -> Element:
    """A picture of the view with the pixel ringed in it."""
    left, top = (size / 2 + (pixel - about) * NEARER * 325 / WIDE for size, pixel, about in zip((325, 172), PIXEL, ABOUT))
    return box(image(picture, width=325, height=172),
               box(position="absolute", left=left - 5, top=top - 5, width=10, height=10, border_radius=5,
                   border=(1.5, "solid", RED)), position="relative", width=325, height=172)


def _swatch(color, words: str) -> Element:
    ink = "#" + "".join(f"{round(part):02x}" for part in color)
    return row(box(background=ink, width=54, height=54, flex_shrink=0),
               box(text(words, classes="caption"), text(", ".join(f"{round(part)}" for part in color), font_size=13, font_weight=600)),
               gap=10, align_items="center", flex_grow=1)


def section() -> list[Element]:
    asked = [*LOOK, *METAL, *FILM]
    got = _answers(asked)
    said = _worded(asked, got)
    # Three lines of shade() hand on what the others work out.
    answered = said["let c = f * (mirrored"]
    one = [255 * min(1, max(0, part)) ** (1 / 2.2) for part in got["let kept = c"]]
    four = io.to_array(taken(dial(), WIDE, HIGH, 1))[PIXEL[1], PIXEL[0], :3].astype(int).tolist()
    outer = {"clock = params.hour;": f"{HOUR}, which is {clocked(HOUR)}", "c += min(look(": f"{answered}, from look()",
             "return film(": ", ".join(f"{round(part)}" for part in one) + " of 255"}
    last = {**{line: said[line] for line, _, _ in FILM}, "return vec4(pow(": outer["return film("]}
    metal = {line: said[line] for line, _, _ in METAL}
    inside = [line for line in _source_of("brass", SHARED) if any(line.strip().startswith(start) for start in metal)]
    packed = len(zlib.compress((SHARED + SCENE).encode(), 9))
    long = len((SHARED + SCENE).splitlines())
    pictures = [kit.figure(_ringed(everywhere(asked_, shown, 325, 172, **AIM)), code=name, caption=caption)
                for name, asked_, shown, caption in VIEWS]
    pictures.append(kit.figure(_ringed(taken(dial(**AIM), 325, 172)), code="shade(uv)", caption="The finished colour, from all of these together."))

    def listing(lines: list[str], answers: dict[str, str]) -> Element:
        return grid(*_listed(lines, answers), grid_template_columns="640px 1fr", column_gap=16, row_gap=2)

    return [
        kit.columns(
            box(listing(_source_of("shade", SCENE), outer),
                text("shade() takes four looks at each pixel, a little apart, and mixes them. This is one of "
                     "the four:", classes="caption", margin_top=8),
                listing(_source_of("look", SCENE), {line: said[line] for line, _, _ in LOOK}),
                text("The ray has met brass, so brass() is asked for its colour. Six of its lines:", classes="caption", margin_top=8),
                listing(inside, metal),
                text("Back in shade(), film() turns that light into a colour for the screen:", classes="caption", margin_top=8),
                listing(_source_of("film", SHARED), last),
                gap=4, background=CELL, padding=14),
            box(kit.numeral(f"{packed:,}", "bytes", font_size=96, gap=16,
                            caption=f"is the whole program, compressed: {long} lines, with no model of a dial and no photograph. It reads two "
                                    f"small drawings, a sheet of lettering and a row of sixteen colours."),
                _ray(),
                kit.figure(row(_swatch(one, "From this one look"), _swatch(four, "From all four, mixed"), gap=20),
                           label="The colour that reaches the screen", caption="Red, green and blue, each from 0 to 255."),
                gap=36),
            spans=(8, 4)),
        kit.comparison(*pictures, columns=4),
    ]
