import time

import pytest

from sigil import Session, _native, elements, sketch
from sigil.compositor import shader, solid, stack
from sigil.guest import Guest, publications, receiving
from sigil.session import device
from sigil.world import World, camera, material, plane, scene

# Blue and red change places.
SWAPPED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return sample(input0, uv).bgra;
}
"""


@sketch(size=(64, 48))
class Card:
    """Red and green above, blue and nothing below; from one second on the red is yellow."""

    def draw(self):
        canvas = self.context.canvas
        canvas.no_stroke()
        first = "#ffff00" if self.context.clock.time >= 1.0 else "#ff0000"
        for colour, x, y in ((first, 0, 0), ("#00ff00", 32, 0), ("#0000ff", 0, 24)):
            canvas.fill(colour)
            canvas.rect(x, y, 32, 24)


def showing(guest, width, height, shown):
    """The pixels of a frame of ``width`` by ``height`` whose sketch shows what ``shown(sketch)`` returns."""

    @sketch(size=(width, height))
    class Shows:
        def setup(self):
            self.guest = guest

        def draw(self):
            return shown(self)

    return Session(Shows).frame(0.0).render("device")


class Offered:
    """A publication of this program's own, of frames of the card."""

    def __init__(self, name):
        self.name = name
        self._server = _native.Syphon(device(), name)
        self._session = Session(Card)

    def publish(self, time=0.0):
        """Publishes the card as it is at ``time`` and returns its pixels."""
        drawn = self._session.frame(time).draw("device")
        self._server.publish(drawn.texture)
        return drawn.image()

    def close(self):
        self._server = None


@pytest.fixture
def offered(needs_device):
    try:
        offered = Offered("sigil guest test")
    except RuntimeError as problem:
        pytest.skip(str(problem))
    yield offered
    offered.close()


def until(told, what):
    """Waits for ``told()`` to be true, as a live loop would by asking every frame."""
    started = time.monotonic()
    while not told():
        assert time.monotonic() - started < 5.0, f"{what} did not happen"
        time.sleep(0.02)


def test_nothing_arrives_in_a_run_that_is_not_live(offered):
    offered.publish()
    guest = Guest(offered.name)
    assert not guest.publishing and guest.publication is None
    assert (guest.width, guest.height) == (1, 1)

    @sketch(size=(8, 8))
    class Waits:
        def setup(self):
            self.guest = guest

        def draw(self):
            return stack(solid("#102030"), self.guest)

    frame = Session(Waits).frame(0.0)
    # The guest is one clear pixel, so the frame needs no device and is its ground alone.
    assert not frame.needs_device and "image 1 by 1" in frame.transcript()
    assert frame.render("cpu").pixel(4, 4) == (16, 32, 48, 255)
    # The guest never opened onto the publication.
    assert guest._reader is None


def test_a_guest_is_the_newest_frame_another_publishes(offered):
    published = offered.publish()
    guest = Guest(offered.name)
    with receiving():
        until(lambda: guest.publishing, "the publication reaching the guest")
        assert (guest.width, guest.height) == (64, 48)
        assert guest.publication.name == offered.name
        assert guest.publication in publications()

        # Returned from draw it is the frame: the same pixels, the same way up, clear where it was clear.
        frame = Session(sketch(size=(64, 48))(type("Shows", (), {"draw": lambda self: guest}))).frame(0.0)
        assert frame.needs_device and "texture 64 by 48" in frame.transcript()
        shown = frame.render("device")
        assert shown == published
        assert shown.pixel(8, 8) == (255, 0, 0, 255) and shown.pixel(40, 40) == (0, 0, 0, 0)
        with pytest.raises(ValueError, match="a texture on the device or a world in it"):
            frame.render("cpu")

        # It is the same texture until a newer frame is published, and that frame from then on.
        held = guest._paint(None)
        assert guest._paint(None) is held
        assert not guest._wants(0.0)
        newer = offered.publish(1.0)
        until(lambda: guest._wants(0.0), "word of the newer frame")
        until(lambda: guest._paint(None) is not held, "the newer frame reaching the guest")
        assert guest._paint(None).image() == newer and newer.pixel(8, 8) == (255, 255, 0, 255)

        # Its publication gone, it is nothing again.
        offered.close()
        until(lambda: not guest.publishing, "the guest seeing its publication leave")
        assert (guest.width, guest.height) == (1, 1) and guest.publication is None

        # Of two under one name it is the one that has a frame, wherever the other is listed.
        silent, drawing = Offered(offered.name), Offered(offered.name)
        published = drawing.publish()
        until(lambda: guest.publishing, "the guest finding the publication that has a frame")
        assert guest._paint(None).image() == published
        silent.close()
        drawing.close()
        until(lambda: not guest.publishing, "the guest seeing both leave")

    # Outside the live run nothing arrives, whatever is published.
    again = Offered(offered.name)
    again.publish()
    assert not guest.publishing
    again.close()


def test_whatever_shows_a_maker_shows_a_guest(offered):
    offered.publish()
    guest = Guest(offered.name)
    red, green, blue, clear = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (0, 0, 0, 0)

    def drawn(self):
        self.context.canvas.image(self.guest, 16, 8)

    def stretched(self):
        self.context.canvas.image(self.guest, 0, 0, 96, 64)

    def painted(self):
        canvas = self.context.canvas
        canvas.no_stroke()
        canvas.fill(self.guest)
        canvas.circle(48, 32, 30)

    def element(self):
        tree = elements.Tree(96, 64)
        tree.render(elements.row(elements.image(self.guest, width=64, height=48), align_items="start"))
        return tree

    def worn(self):
        world = World(96, 64)
        world.render(scene(plane(2, 2, material=material(color_texture=self.guest, unlit=True)),
                           camera(orthographic=2.0), tonemap="none"))
        return world

    with receiving():
        until(lambda: guest.publishing, "the publication reaching the guest")
        # What shows the guest, and the pixels of a 96 by 64 frame that say it did.
        table = [
            ("a drawing, at the guest's own size", drawn,
             {(20, 12): red, (60, 12): green, (20, 40): blue, (60, 40): clear, (4, 4): clear}),
            ("a drawing, stretched", stretched, {(20, 12): red, (70, 12): green, (20, 50): blue, (70, 50): clear}),
            ("a paint", painted, {(30, 20): red, (60, 20): green, (30, 40): blue, (4, 4): clear}),
            ("a shader's input", lambda self: shader(SWAPPED, self.guest),
             {(20, 12): blue, (70, 12): green, (20, 50): red, (70, 50): clear}),
            ("an element of a tree", element, {(20, 12): red, (50, 12): green, (20, 40): blue, (80, 12): clear}),
            ("a world's plane", worn, {(20, 12): red, (70, 12): green, (20, 50): blue}),
        ]
        wrong = {}
        for what, shown, pixels in table:
            image = showing(guest, 96, 64, shown)
            found = {at: image.pixel(*at) for at in pixels}
            if found != pixels:
                wrong[what] = found
        assert wrong == {}
