"""What a file of light holds: one picture of a church, kept as numbers, and everything those numbers can be asked.

A rose window is a hundred times brighter than a sheet of white paper in the
room it lights, and the stone in its shade a thousand times darker. A screen
shows neither. A file of light keeps both, since it keeps numbers and not
colours, and it keeps them in planes that have names: three of the light of the
church, one of how much of each pixel is stone, three of the window seen past
it, one of how far off a thing is, three of which way it faces. The whole sheet
is drawn from one such file, written and read back.

The picture at the head is two prints on one sheet: the window is held back, by
a plane of its own, or it would burn out. A meter lies on it. Under it the
light is asked what bytes would hold of it at nine exposures, and how four
stores answer for more light and for less. The file is read a row at a time.
Its planes are put to use as mist, as focus, as a lamp and as another glass,
and worn by a slab of stone. A sum is done on the light and on the picture made
of the light. Then the picture is handed out in bytes, by six ways to write them,
and each says what it keeps and what that costs. Last is what goes wrong with a
file laid out as Blender lays one out, when it is taken for a picture.

A world hands back bytes. So the room is lit by its lamps in four groups, each
is photographed at five to nine exposures of its own, and those are put
together as light. What the floor mirrors is the same room photographed from as
far under it, and the dust in the sun and the glare of the lens are worked out
and added. A depth and a direction are worked out in floats from the triangle
that the renderer says each pixel sees.
No lamp shines through a picture, so what the glass lets by is looked up along
the sun's ray, pixel by pixel.

EDIT THESE FIRST
  taken.SUN, taken.SUNLIGHT, taken.CANDLES: where the sun stands, how strong it is, and where the candles are.
  nave.PIERS, nave.CROWN: where the piers stand and how high the vault goes.
  glass.PETALS, glass.COBALT, glass.RUBY: how the rose is divided, and its colours.
  hero.EXPOSURE, hero.WINDOW: how the picture at the head is developed.
  stores.STORES, stores.ASKED: the ways the light is kept, and the stops it is asked for.
  given.NEAR, given.OPENING: what the lens is set to, and how wide it is open.
  costs.QUALITY: what the lossy formats are asked for.
"""

from sigil import kit, sketch, use_time

from float_planes import costs, exposures, given, hero, order, program, rows, stores
from float_planes.drawing import STYLESHEET
from float_planes.planes import planes


@sketch(size=(1440, 8190), pixel_ratio=2, capture_at=9, tags=("image", "light", "file"))
def float_planes():
    time = use_time()
    known = planes()
    sharp = given.focused(known)
    return kit.stage(
        hero.hero(known, time),
        hero.printed(known),
        kit.section("What bytes would hold of it", *exposures.section(known), index=1,
                    note="Nine exposures taken from the light, each rounded to bytes. What it burns out or cannot tell from black is washed over."),
        kit.section("What the store lets you ask later", *stores.section(known, time), index=2,
                    note="The same light kept in four ways. What is asked of it comes after."),
        kit.section("A row at a time", *rows.section(known, time), index=3,
                    note="The file of this church has eleven planes and no colour. The red line reads it down, and under each plane is the row it is at."),
        kit.section("A plane means what it is given to", given.in_the_picture(known, sharp, time), given.on_a_slab(known), index=4,
                    note=f"In the picture it came with, and on a slab in a studio. {given.asked_back(known)}"),
        kit.section("In light, or after", *order.section(known), index=5,
                    note=f"The same sum before the picture is made and after. Both are made {-order.BELOW:g} stops down, along the curve of sRGB."),
        kit.section("What a picture costs", *costs.section(sharp), index=6, code=f'io.to_pil(image).convert("RGB").quantize({costs.TABLED})',
                    note=f"Handed out it is bytes. One picture through five formats and straight back, and last by a table of {costs.TABLED} colours, which Pillow makes."),
        kit.section("From another program", *program.section(known), index=7,
                    note="The same file, as Blender lays out a frame with its sky left open: a layer, its passes, their channels, and a floor that lies on X and Y."),
        title="What a file of light holds",
        subtitle="An image is not always a picture. This one is eleven planes of numbers, from stone a thousand times darker than paper to glass a hundred times brighter.",
        footer="Not shown: planes straight from the renderer, which hands back bytes, so that these were put together from many pictures; and a frame of tiles, of several parts or of deep pixels, which the reader here does not read.",
        stylesheet=STYLESHEET, ruled=True,
    )
