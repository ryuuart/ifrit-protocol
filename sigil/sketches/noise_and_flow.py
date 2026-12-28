"""One number at every place: read as a height it is a coast, and read as a heading it is a stream.

At the head is the chart of a sea that does not exist. Its bed, its islands, its soundings and its streams are all one noise,
and floats let go on it are carried by the clock, a tide in fourteen seconds. A press on the water lets one more go. Under it are
the ways a number is read, what parts a noise from chance, how chance is given an address, four headings drawn three ways, what
becomes of a float, and one mark at ten thousand places. A figure marked Broken shows a rule left out. A count or a share that
stands by a picture is taken from that picture.

EDIT THESE FIRST
  ISLANDS, SEED, EDDY and TIDE, in noise_and_flow/field.py — how much of the sea is land, which sea it is, how strong the great
    eddy in the south east is and which way round, and how strong the tide is.
  WAYS, in noise_and_flow/headings.py — the four headings of the crossing, each one function.
  OCTAVES and LEVEL, in noise_and_flow/neighbours.py — how rough, and where the land begins.
  MIXERS, in noise_and_flow/address.py — the ways of turning a place into chance.
  DARTS, PINS and the spacing of vanes(), in noise_and_flow/marks.py — how many marks one call draws, on the page and in the world.
"""

from sigil import kit, sketch, use_time
from sigil.elements import rule
from sigil.signals import computed

from noise_and_flow import address, chart, drops, headings, marks, neighbours, readings
from noise_and_flow.field import HOURS
from noise_and_flow.pen import RED

STYLESHEET = [kit.STYLESHEET, rule(".title", font_size=72), rule(".content", gap=30), rule(".index.warm", background=RED)]


@sketch(size=(1440, 9120), capture_at=14, fps=30, pixel_ratio=1.75)
def noise_and_flow():
    time = use_time()
    hour = computed(lambda: time() * HOURS / chart.TURN)
    return kit.stage(
        chart.chart(hour), chart.key(), chart.readings(hour),
        kit.section("One field, five readings", *readings.section(hour), index=1, code="number(x, y)",
                    note="A window of the chart, and one place in it marked in red. The heading and the push go by its two longest octaves, and the others by all five."),
        kit.section("Noise against chance", *neighbours.section(time), index=2, code="noise   random",
                    note="Both are drawn from a seed, and neither can be guessed from looking. Near places agree in one of them."),
        kit.section("Chance that has an address", *address.section(), index=3, code="random((column, row), seed=)",
                    note="A number that is worked out from where it is, and not from what was drawn before it."),
        kit.section("A heading made four ways, and drawn three", *headings.section(time), index=4, code="curl(number)",
                    note="One number, one frame. A column is one function and a row is one call."),
        kit.section("What becomes of a float", *drops.section(), index=5, code="followed(water, places, start, end)",
                    note="The water is known everywhere and at all times, and still where a float ends hangs on a hand's breadth."),
        kit.section("One mark, ten thousand times", *marks.section(time, hour), index=6, code="pen.instances(mark, places, rotate=, scale=, fill=)",
                    note="A shape, and an array with a row for each place."),
        title="Noise and flow",
        subtitle="One number at every place. Read as a height a coast, as a heading a stream.",
        footer="The chart is a model of how a chart looks and not of a sea. The stream is made from a number: it goes round the land and brings out what it brings in, but the water has no weight, does not rub on the bed and is not driven by the tide it bears. "
               "Not shown: a stream that is solved for, waves, and noise in three dimensions.",
        stylesheet=STYLESHEET)
