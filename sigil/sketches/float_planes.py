"""What a file of light holds: one picture of a church, kept as numbers, and everything those numbers can be asked.

A rose window is a hundred times brighter than a sheet of white paper in the
room it lights, and the vault over it a hundred times darker. A screen shows
neither. A file of light keeps both, since it keeps numbers and not colours,
and it keeps them in planes that have names: three of light, one of cover, one
of how far off a thing is, three of which way it faces. The picture at the head
is developed out of halves as it is looked at, and a meter lies on it.

Under it the picture is taken apart. Nine exposures are what it was made of,
and each holds a part of it. Four stores are asked for more light and for less.
The file is read a row at a time. Its planes are put to use as mist, as focus,
as a lamp and as another glass, and worn by a slab of stone. A sum is done on
the light and on the picture made of the light. Then the picture is handed out
in bytes, and each format says what it keeps and what that costs. Last the file
is laid out as Blender writes one, with what goes wrong when it is taken for a
picture.

The room is lit in parts, each photographed at many exposures and put together
as light, because a world hands back bytes. No lamp shines through a picture,
so what the glass lets by is looked up along the sun's ray, pixel by pixel.

EDIT THESE FIRST
  taken.SUN, taken.SUNLIGHT, taken.CANDLES: where the sun stands, how strong it is, and where the candles are.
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


@sketch(size=(1440, 7640), pixel_ratio=2, capture_at=9, tags=("image", "light", "file"))
def float_planes():
    time = use_time()
    known = planes()
    sharp = given.focused(known, *given.parted(known))
    return kit.stage(
        hero.hero(known, time),
        kit.section("Nine exposures of one place", *exposures.section(known), index=1,
                    note="Each is bytes, and tells the truth of a part of what it saw; the rest is washed over. Together they are the light."),
        kit.section("What the store lets you ask later", *stores.section(known, time), index=2,
                    note="The same piece of the same light, kept in four ways. Only the exposure is changed after."),
        kit.section("A row at a time", *rows.section(known, time), index=3,
                    note="The file has planes and not colours. The red line reads it down, and under each plane is the row it is at."),
        kit.section("A plane means what it is given to", given.in_the_picture(known, sharp, time), given.on_a_slab(known), index=4,
                    note=f"In the picture it came with, and on a slab in a studio. {given.asked_back(known)}"),
        kit.section("In light, or after", *order.section(known), index=5,
                    note=f"The same sum before the picture is made and after, shown {-order.BELOW:g} stops down."),
        kit.section("What a picture costs", *costs.section(sharp), index=6,
                    note="Handed out it is bytes. One picture through five formats and straight back."),
        kit.section("From another program", *program.section(rows.filed(known)), index=7,
                    note="The same church as Blender lays out a frame: a layer, its passes, their channels, and nothing where the window is."),
        title="What a file of light holds",
        subtitle="An image is not always a picture. This one is eight planes of numbers, from a vault a hundred times darker than paper to glass a hundred times brighter.",
        footer="Not shown: planes from the renderer itself, which hands back a picture in bytes; and a frame of tiles, of several parts or of deep pixels, which the reader here does not read.",
        stylesheet=STYLESHEET, ruled=True,
    )
