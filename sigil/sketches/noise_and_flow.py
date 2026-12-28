"""One number at every place: read as a height it is a coast, and read as a heading it is a stream.

At the head is the chart of a sea that does not exist, drawn with the signs that charts have. Its bed, its islands, its soundings,
its rocks, its streams, the way that is told to a ship and the bearings of its lights are all worked out from one noise, and nothing
on it was put there by hand. Its legend says what each sign is found by. Floats let go on it are carried by the clock, a tide in
fourteen seconds, while the water comes and goes on the flats. A press on the water lets one more go.

Under it are the layers it was drawn in, the same sea as four other offices would draw it, the ways a number is read, what parts a
noise from chance, how chance is given an address, four headings drawn five ways, what becomes of a float, and one mark at ten
thousand places. A figure marked Broken shows a rule left out. A count or a share that stands by a picture is taken from that picture.

EDIT THESE FIRST
  ISLANDS, SEED, EDDY and TIDE, in noise_and_flow/field.py — how much of the sea is land, which sea it is, how strong the great
    eddy in the south east is and which way round, and how strong the tide is. Every mark of the chart is found anew.
  RANGE, NEAPS, LATITUDE and VARIATION, there too — how far the tide rises, how much of it is left at neaps, where on the earth the
    sheet lies and where a compass points on it.
  SEED, in noise_and_flow/lettering.py — what everything is called.
  LEVELS and TINTS, in noise_and_flow/plan.py and symbols.py — which depths have a line and which a colour.
  WAYS, in noise_and_flow/headings.py — the four headings of the crossing, each one function.
  OCTAVES and LEVEL, in noise_and_flow/neighbours.py — how rough, and where the land begins.
  MIXERS, in noise_and_flow/address.py — the ways of turning a place into chance.
  DARTS, PINS and the spacing of vanes(), in noise_and_flow/marks.py — how many marks one call draws, on the page and in the world.
"""

from sigil import kit, sketch, use_time
from sigil.elements import rule
from sigil.signals import computed

from noise_and_flow import address, chart, drops, headings, legend, making, marks, neighbours, offices, readings, tables, views
from noise_and_flow.field import HOURS
from noise_and_flow.pen import RED

STYLESHEET = [kit.STYLESHEET, rule(".title", font_size=72), rule(".content", gap=26), rule(".index.warm", background=RED)]


# A page is 16,384 pixels at the most down a side, so a sheet this long has fewer to a unit than its small figures would like.
@sketch(size=(1440, 11392), capture_at=14, fps=30, pixel_ratio=1.4375)
def noise_and_flow():
    time = use_time()
    hour = computed(lambda: time() * HOURS / chart.TURN)
    return kit.stage(
        chart.chart(hour), legend.legend(),
        kit.columns(kit.columns(views.narrows(), tables.rounds(hour), spans=(12, 12)), kit.columns(views.from_seaward(), tables.tide_table(hour), spans=(12, 12)), spans=(5, 7)),
        tables.readings(hour),
        kit.section("How the chart was drawn", making.section(), index=1, code="layer by layer",
                    note="One window of it, about the narrows. Each picture is one layer of the chart, or what the layer is worked out of."),
        kit.section("The same sea as other offices draw it", *offices.section(), index=2, code="one number, four offices",
                    note="A pilot asks how it runs at an hour, a captain what most ships met with, an engineer how much goes by, and a walker how the land lies."),
        kit.section("One field, five readings", *readings.section(hour), index=3, code="number(x, y)",
                    note="A window of the chart, and one place in it marked in red. The heading and the push go by its two longest octaves, and the others by all five."),
        kit.section("Noise against chance", *neighbours.section(time), index=4, code="noise   random",
                    note="Both are drawn from a seed, and neither can be guessed from looking. Near places agree in one of them."),
        kit.section("Chance that has an address", *address.section(), index=5, code="random((column, row), seed=)",
                    note="A number that is worked out from where it is, and not from what was drawn before it."),
        kit.section("A heading made four ways, and drawn five", *headings.section(time), index=6, code="curl(number)",
                    note="One number, one frame. A column is one function, and a row is one way of drawing it."),
        kit.section("What becomes of a float", *drops.section(), index=7, code="followed(water, places, start, end)",
                    note="The water is known everywhere and at all times, and still where a float ends hangs on a hand's breadth."),
        kit.section("One mark, ten thousand times", *marks.section(time, hour), index=8, code="pen.instances(mark, places, rotate=, scale=, fill=)",
                    note="A shape, and an array with a row for each place."),
        title="Noise and flow",
        subtitle="One number at every place. Read as a height a coast, as a heading a stream.",
        footer="The chart is a model of how a chart looks and not of a sea. The stream is made from a number: it goes round the land as that stands at low water and brings out what it brings in, but the water has no weight, does not rub on the bed and is not driven by the tide it bears. "
               "Not shown on the chart: wrecks, cables, limits and the colours of buoys at night, for the number has no history; its lines are not drawn thicker with a pattern in them, for a pen has one width. "
               "Not shown at all: a stream that is solved for, waves, and noise in three dimensions.",
        stylesheet=STYLESHEET)
