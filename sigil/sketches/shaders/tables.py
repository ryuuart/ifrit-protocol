"""Colour as a number that is looked up: one chart of numbers through several tables, and the same tables given to the dial."""

from math import radians
from pathlib import Path

from sigil import Graphics, Image, kit
from sigil.compositor import Node, shader
from sigil.elements import Element, box, canvas, grid, image, row, text
from sigil.signals import computed

from shaders.dial import dial, table, taken
from shaders.facts import LATITUDE, SHADE, SWAP_EVERY

HEIGHTS, LOOKUP = ((Path(__file__).parent / f"{name}.wgsl").read_text(encoding="utf-8") for name in ("heights", "lookup"))
WIDE, HIGH = 238, 156
NAMES = "GREY", "EVENING", "DAWN"
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash

chart = shader(HEIGHTS, latitude=radians(LATITUDE))


def lookup(colors: Image, shade: int = 0) -> Node:
    """The chart in the colours of a table, its numbers moved on by ``shade`` and held at both ends."""
    return shader(LOOKUP, chart, colors, shade=shade)


def _panel(label: str, code: str, caption: str, colors, picture) -> Element:
    return kit.figure(
        box(box(background=picture, width=WIDE, height=HIGH),
            row(text("0"), text("6"), text("12"), text("18"), text("24 h"), classes="caption", justify_content="space-between", width=WIDE),
            image(colors, width=WIDE, height=16, image_rendering="pixelated"), gap=4),
        label=label, code=code, caption=caption)


READ = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = 5.0 + uv.x * 4.0;
    if (params.mixed > 0.5) { return sample(input0, vec2(place / 16.0, 0.5)); }
    return textureLoad(input0, vec2<i32>(i32(place), 0), 0);
}
"""


def _entry() -> Element:
    """Four entries of a table enlarged, read both ways."""
    def places(pen: Graphics):
        quarter = pen.width / 4
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        for each in range(4):
            pen.fill(INK)
            pen.rect(quarter * (each + 0.5) - 0.5, 0, 1, 8)
            pen.fill(GREY)
            pen.text_align("center")
            pen.text(f"entry {5 + each}", quarter * (each + 0.5), 21)
        pen.fill(RED)
        pen.rect(quarter * 2 - 1, 0, 2, 8)
        pen.text("7 / 16", quarter * 2, 21)

    shown = [box(background=shader(READ, table("EVENING"), mixed=mixed), height=44) for mixed in (1, 0)]
    return box(
        text("sample(input1, vec2(place / 16.0, 0.5))", classes="code"), shown[0], canvas(places, height=24),
        text("textureLoad(input1, vec2<i32>(place, 0), 0)", classes="code"), shown[1],
        text("Sampled, an entry is itself at its middle alone, and at 7 / 16 it is half of its neighbour. Loaded, it is one "
             "or the other. The charts are loaded, since they show steps. The sky is sampled, since it shows none.", classes="caption"),
        gap=6)


def section(time) -> list[Element]:
    turn = computed(lambda: NAMES[int(time() / SWAP_EVERY) % len(NAMES)])
    live = computed(lambda: table(turn()))
    risen = computed(lambda: min(0, int(time() % SWAP_EVERY / SWAP_EVERY * 20) - 16))      # it comes up out of the table's first colour, and stands
    months = grid(*(text(name) for name in "J F M A M J J A S O N D".split()), classes="caption", font_size=9, line_height=1,
                  grid_template_rows=f"repeat(12, {HIGH / 12}px)", align_items="center", width=9, margin_top=40)
    panels = [
        _panel("GREY", 'lookup(table("GREY"))', "How high the sun stands at each hour of each month, sixteen levels of it.",
               table("GREY"), lookup(table("GREY"))),
        _panel("EVENING", 'lookup(table("EVENING"))', "The same numbers. Nothing of the chart was worked out again.",
               table("EVENING"), lookup(table("EVENING"))),
        _panel("DAWN", 'lookup(table("DAWN"))', "And again. The night is entry 0, and it is the colour of the horizon.",
               table("DAWN"), lookup(table("DAWN"))),
        _panel(f"Moved along by {SHADE}", f"lookup(…, shade={SHADE})", "What comes past 15 is held at the last colour, so high noon is flat.",
               table("DAWN"), lookup(table("DAWN"), SHADE)),
        _panel("Swapped as it runs", "computed(lambda: lookup(…))", f"Another table every {SWAP_EVERY:g} seconds, and the sun comes up "
                                                                    f"into each.", live, computed(lambda: lookup(live(), risen()))),
    ]
    skies = [kit.figure(image(taken(dial(sky=name, exposure=0.8), 325, 190), width=325, height=190), code=f'sky=table("{name}")', caption=caption)
             for name, caption in zip(NAMES, ("A dull day. The sun is as it was, and only the colours round it are others.",
                                              "Read by how high one looks: the horizon is entry 0.",
                                              "The sky, its light on the stone, and what brass and water mirror are one table."))]
    return [
        box(months, kit.comparison(*panels, flex_grow=1), flex_direction="row", gap=8),
        kit.section("The same tables, given to the dial", kit.columns(*skies, _entry(), spans=(3, 3, 3, 3)), minor=True,
                    note="One table is the sky, the light it sheds and what is mirrored, so all three change and agree."),
    ]
