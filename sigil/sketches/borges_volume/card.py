"""The slip on which the volume was asked for, typed: its place in the library, and what has been found in it."""

import numpy as np
from borges_library.numbering import BOOKS, grouped

from sigil import Graphics, color, fills
from sigil.world import material, model, texture

from .surface import sheet

WIDE, LONG, PITCH = 12.5, 7.5, 2.54                          # five inches by three, and ten letters to the inch
BLACK, RED = "#231d1a", "#a5301f"


def typed(book, address, page, found, struck):
    """The slip as a drawing. The keys do not strike alike, and none stands quite on its line. What was found is typed only when it has
    been: of that so many letters are ``struck``."""
    room, wall, shelf, volume = address
    word, line, column = found
    back = book.lettering()
    pen = Graphics(WIDE * 10, LONG * 10)
    pen.no_stroke()
    pen.fill("#e9dfc4")
    pen.rect(0, 0, pen.width, pen.height)
    pen.fill(fills.turbulence(("#7a5a2a00", 0.3), ("#7a5a2a3c", 0.8), type="fractalNoise", base_frequency=0.05, num_octaves=5, seed=9))
    pen.rect(0, 0, pen.width, pen.height)
    pen.stroke("#7e93a870")
    pen.stroke_width(0.18)
    pen.lines(np.array([(0, 17 + 6 * row, WIDE * 10, 17 + 6 * row) for row in range(10)]))
    pen.stroke("#b5483a90")
    pen.lines(np.array([(24, 0, 24, LONG * 10), (0, 11, WIDE * 10, 11)]))
    pen.no_stroke()
    rows = [("room", f"{room}", BLACK), ("wall", f"{wall}, shelf {shelf}", BLACK), ("volume", f"{volume} of {BOOKS}", BLACK), ("on its back", f"{back[0]} {back[1]}", BLACK),
            ("number", f"{grouped(book.number)}", BLACK), ("read in it", f"{word}" if word else "nothing", RED), ("", f"page {page}, line {line + 1}", RED), ("", f"letter {column + 1}", RED)]
    chance = np.random.default_rng(book.number)
    for row, (name, told, ink) in enumerate(rows):
        for start, words in ((0, name), (13, told)):
            layout = pen.text_layout(words, font_family="Courier New", font_size=PITCH / 0.6, font_weight=700)
            for glyph in layout.glyphs:
                if ink == RED:
                    struck -= 1
                    if struck < 0:
                        break
                pen.fill(color.with_alpha(ink, float(chance.uniform(0.6, 0.97))))
                with pen.state():
                    pen.translate(4 + (start + glyph.character) * PITCH, 9.0 + row * 7.6 + chance.normal(0, 0.12))
                    pen.rotate(chance.normal(0, 0.012))
                    pen.path(layout.outline(glyph))
    pen.fill("#12181b")
    pen.circle(WIDE * 5, 69, 3.4)                            # for the rod of the drawer it belongs in
    return texture(pen, density=5)


def slip(drawing, left, far, turned):
    """The slip as it lies: stiff paper, that has taken a little of a bend from the drawer."""
    x, z = np.meshgrid(np.linspace(-WIDE / 2, WIDE / 2, 24), np.linspace(-LONG / 2, LONG / 2, 16))
    lift = 0.04 + 0.40 * np.clip((x + z * 0.9) / 10, 0, 1)**2 + 0.14 * np.clip((-x - z) / 10, 0, 1)**2
    return model(sheet(np.dstack([x, lift, z])), position=(left + WIDE / 2, 0, far + LONG / 2), rotation=(0, turned, 0),
                 material=material(roughness=0.9, specular=0.2, double_sided=True, color_texture=drawing))
