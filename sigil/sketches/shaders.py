"""One function asked at every pixel, and all that a picture can be follows from that.

At the head is a sundial on a parapet above the sea, through a day. There is no model of it and no photograph: it is one program of
a few thousand bytes, which is told where it is asked and knows no other place. Its hour lines are cut by one formula, and its
shadow is found by going from the brass toward the sun, and how nearly the two agree is read and said.

Under it one pixel is followed through the program, line by line, in true numbers. Then comes what changes a picture, one thing at a
time: where it is asked, by three rulers; when; what it is told; and what it is, which is another body over the same names. Then a
drawing as something to be told: a number looked up in a table of colours, brass laid on stone by a mask, one program's answer read
by another. At the foot are the bytes the numbers lie at, in every order there is, and what the compiler refuses and what it does not.

The dial at the head, the chart whose table is swapped and the map of bytes go on as they are looked at. Every other picture is
taken once, as the sheet is made.

EDIT THESE FIRST, all in shaders/facts.py
  HOUR, LATITUDE, SEASON  when and where the dial stands: the style, its hours, the sun and the lettering follow
  TOWNS                   the noons that are cut into it
  BRASS, STONE, SUN_INK   what it is made of and lit by
  SKIES                   the tables of colour: a sky, its light, and what brass and water mirror
  LOW, HIGH               the part of the wear that brass is laid in over, once it is stretched
  SHADE, SWAP_EVERY       how far a chart is moved along its table, and how long the live one keeps one
and GIVEN, in shaders/memory.py, for the numbers whose bytes are shown.
"""

from sigil import kit, sketch, use_time
from sigil.elements import Element, rule

from shaders import changes, day, following, handed, inlay, memory, refused, rulers, tables
from shaders.hero import hero, hour_of


# A page is 16,384 pixels at the most down a side, so a sheet this long has fewer to a unit.
@sketch(size=(1440, 10032), capture_at=16.2, fps=30, pixel_ratio=1.625)
def shaders() -> Element:
    time = use_time()
    return kit.stage(
        hero(hour_of(time)),
        kit.section("One pixel, followed through it", *following.section(), index=1, code="fn shade(uv: vec2<f32>) -> vec4<f32>",
                    note="The function as it is written. In black, the lines that were asked, and beside each what it answered at the pixel "
                         "ringed in red."),
        kit.section("Where it is asked", *rulers.section(), index=2, code="uv, resolution, pixel_ratio",
                    note="A place comes as a share of the picture, and two more rulers are made of it. Each cell is made at its own density "
                         "or size, and enlarged with its pixels kept."),
        kit.section("When it is asked", *day.section(), index=3, code="clock = mix(first, last, uv.x);",
                    note="Time is a number like another, so a day may lie across a picture."),
        kit.section("What it is told", *changes.section(), index=4, code="params", note="One thing at a time, in red, and all the rest held."),
        kit.section("What it is", *changes.crossing(), index=5, code="body, facts",
                    note="Three programs over the same names, and three sets of facts. A row is one word and a column is another."),
        kit.section("A number looked up in a table of colours", *tables.section(time), index=6, code="lookup(table(name))",
                    note="The chart is a drawing of sixteen numbers and no picture. What it looks like is the table’s."),
        kit.section("Brass let into stone by a mask", *inlay.section(), index=7, code="stack(stone, layer(mask(brass, wear)))",
                    note="How light a drawing is, is a number at every place, and a number may be turned round, stretched, or read for its slope."),
        kit.section("One program’s answer, read by another", *handed.section(), index=8, code="shader(READ, shader(HEIGHT))",
                    note="A boss of brass with a ring turned in it, lit from the upper left. Under each, how light it is along one line across it."),
        kit.section("Where the numbers lie", *memory.section(time), index=9, code="params, byte by byte",
                    note="Five values, and the 120 orders they can be given in. The program reads them by name in every one."),
        kit.section("What the compiler refuses", *refused.section(), index=10, code="ValueError",
                    note="In its own words, each under the program it is of, with the line that is at fault in red."),
        title="One function, asked at every pixel",
        subtitle="It is told where it is asked and knows no other place. All that a picture can be follows from that.",
        footer="The dial is a model of one at 50° 21′ north, in the time of the sun and not of a clock. Not shown: how much of the sun’s "
               "light goes from one thing to the next, for a pixel asks for the sun and the sky and not for its neighbours; a program that "
               "is given its own last picture; and where the page or the screen a picture is shown on begins, for a program has no "
               "word of it.",
        stylesheet=[kit.STYLESHEET, rule(".title", font_size=72), rule(".title.longer", font_size=60), rule(".content", gap=30)],
    )
