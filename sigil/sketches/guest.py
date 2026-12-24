"""Another program's picture, shown whole: whatever is published on this machine, fitted in the frame.

Everything else here draws what it computes. This draws what another
program computed: a publication through Syphon, read as the texture it
is and never as pixels. Run something that publishes, another sketch
or any program with a Syphon output, and this beside it:

    python -m sigil watch sketches/alpha_ground.py --syphon
    python -m sigil watch sketches/guest.py

Nothing arrives in a still, so a still of it is the card it shows while
it waits.

EDIT THESE FIRST
  PUBLICATION — the name waited on; empty is any.
  APPLICATION — the one program it is taken from; empty is any.
  GROUND — what stands behind the picture, and shows where the picture is clear.
"""

from sigil import sketch
from sigil.guest import Guest

PUBLICATION = ""
APPLICATION = ""
GROUND = "#14161c"
INK = "#e8e4d8"
MARGIN = 32
CAPTION = 36


@sketch(size=(960, 600))
class GuestPicture:
    def setup(self):
        self.guest = Guest(PUBLICATION, APPLICATION)

    def draw(self):
        canvas = self.context.canvas
        canvas.clear(GROUND)
        canvas.no_stroke()
        canvas.fill(INK)
        canvas.text_style(font_size=16)
        if not self.guest.publishing:
            wanted = " ".join(part for part in (PUBLICATION, APPLICATION and f"from {APPLICATION}") if part)
            canvas.text(f"waiting for {wanted or 'a publication'}", MARGIN, MARGIN + 16)
            return

        # The whole of the picture, in its own shape, as large as the room allows.
        room_width = canvas.width - 2 * MARGIN
        room_height = canvas.height - 2 * MARGIN - CAPTION
        scale = min(room_width / self.guest.width, room_height / self.guest.height)
        width, height = self.guest.width * scale, self.guest.height * scale
        x = MARGIN + (room_width - width) / 2
        y = MARGIN + (room_height - height) / 2
        canvas.image(self.guest, x, y, width, height)

        offered = self.guest.publication
        named = f"{offered.name} from {offered.application}" if offered.name else offered.application
        canvas.text(f"{named}, {self.guest.width} by {self.guest.height}", x, y + height + 24)
