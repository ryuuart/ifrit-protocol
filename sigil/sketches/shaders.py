"""One function asked at every pixel, and all that a picture can be follows from that.

At the head is a sundial on a parapet above the sea, through a day. There is no model of it and no photograph: it is one program of
a few thousand bytes, which is told where it is asked and knows no other place. Its hour lines are cut by one formula, and its
shadow is found by going from the brass toward the sun, and how nearly the two agree is measured and printed.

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

from shaders import changes, day, facts, following, handed, inlay, memory, refused, rulers, tables
from shaders.hero import clocked, hero, hour_of


# A page is 16,384 pixels at the most down a side, so a sheet this long has fewer to a unit.
@sketch(size=(1440, 10220), capture_at=16.2, fps=30, pixel_ratio=1.6)
def shaders() -> Element:
    time = use_time()
    return kit.stage(
        hero(hour_of(time)),
        kit.section("One pixel, followed through it", *following.section(), index=1, code="fn shade(uv: vec2<f32>) -> vec4<f32>",
                    note=f"The function as it is written, and what its lines answer at the pixel ringed in red, at {clocked(facts.HOUR)}."),
        kit.section("Where it is asked", *rulers.section(), index=2, code="uv, resolution, pixel_ratio",
                    note="Three ways to say how wide a line is. Red figures are widths other than four units. The pictures are enlarged to "
                         "show their pixels."),
        kit.section("When it is asked", *day.section(), index=3, code="clock = mix(first, last, uv.x);",
                    note="Time is one more number, so a whole day can lie across one picture."),
        kit.section("What it is told", *changes.section(), index=4, code="params",
                    note="The same program, called with one word changed. That word is in red, and the rest of the call stays as it is."),
        kit.section("What it is", *changes.crossing(), index=5, code="body, facts",
                    note="Three programs that read the same values, down, and three sets of values, across."),
        kit.section("A number looked up in a table of colours", *tables.section(time), index=6, code="lookup(table(name))",
                    note="The chart holds numbers from 0 to 15, and no colours. The table under it says which colour each number is drawn in."),
        kit.section("Brass let into stone by a mask", *inlay.section(), index=7, code="let_in(stone, brass, mask)",
                    note="How light the mask is says how much brass there is. The lit and dark edges are the slope of the same mask, turned "
                         "to the dial’s sun."),
        kit.section("One program’s answer, read by another", *handed.section(), index=8, code="shader(READ, shader(HEIGHT))",
                    note="A brass boss with a ring turned in it, lit from the upper left. Under each picture is how light it is along one "
                         "line across it."),
        kit.section("Where the numbers lie", *memory.section(time), index=9, code="params, byte by byte",
                    note="Five values can be given in 120 orders. The order changes how many bytes they take, and nothing else."),
        kit.section("What the compiler refuses", *refused.section(), index=10, code="ValueError",
                    note="Red is where you have to mend it. The number beside the compiler’s words is where it noticed, which may be "
                         "somewhere else."),
        title="One function, asked at every pixel",
        subtitle="It is told which pixel it is asked about, and answers with a colour. It knows nothing of the pixels beside it.",
        footer="The dial is modelled on one at 50° 21′ north, and shows the time of the sun, not of a clock. Not shown here: light that goes "
               "from one thing to the next, since each pixel asks only for the sun and the sky; and a program that reads its own last "
               "picture.",
        stylesheet=[kit.STYLESHEET, rule(".title", font_size=72), rule(".title.longer", font_size=60), rule(".content", gap=30)],
    )
