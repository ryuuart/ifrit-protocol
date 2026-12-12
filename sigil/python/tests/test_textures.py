"""The parts of an element tree a frame painted live shows from textures the device keeps."""

from sigil import sketch
from sigil.elements import Shadow, Tree, box, image, row, rule, text
from sigil.painter import Names, Painter
from sigil.session import Frame, Session

WIDTH, HEIGHT = 120, 80

# Every blend but normal: the CSS mixes, add, and the canvas compositing operations.
BLENDS = ("multiply", "screen", "overlay", "darken", "lighten", "color-dodge", "color-burn", "hard-light",
          "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity", "add",
          "source-in", "source-out", "source-atop", "destination-over", "destination-in", "destination-out",
          "destination-atop", "xor")


def sheet(family):
    return [rule(":root", family=family, size=9, ink="#e6edf3"),
            rule(".card", width=30, height=24, padding=3, fill="#2d4a66", border_width=1,
                 border_color="#8fb0d0", border_radius=4)]


def card(key, *held, **declared):
    return box(text(key), *held, key=key, classes="card", **declared)


def ink(number):
    return f"#{60 + number * 23 % 180:02x}4060"


def cards(first=None, beside=None, second=None, last=None):
    """Two rows of cards: the first declaring ``first``, the second holding ``beside`` and declaring ``second``,
    the last declaring ``last``."""
    return [row(card("a", **(first or {})), card("b", *(beside or ()), **(second or {})), card("c"), gap=4),
            row(card("d"), card("e"), card("f", **(last or {})), gap=4)]


def tree(family):
    return Tree(WIDTH, HEIGHT, padding=4, gap=4, fill="#101820", sheet=sheet(family))


def scenes(family):
    """Each scene by name: its description at a frame's number, and whether every frame is drawn from vectors."""
    inner = tree(family)

    def nested(number):
        inner.render(cards(first={"fill": ink(number)}))
        return [row(image(inner, width=60, height=40), card("b"), gap=4), row(card("d"), card("e"), gap=4)]

    found = {
        "a fill": (lambda number: cards(first={"fill": ink(number)}), False),
        "a fade": (lambda number: cards(first={"opacity": 0.3 + 0.1 * (number % 5)}), False),
        "a move by whole units": (lambda number: cards(first={"translate_x": number}), False),
        "a move by a fraction": (lambda number: [box(*cards(), translate_x=0.37 * number)], True),
        "a turn": (lambda number: [box(*cards(), rotate=f"{7 * number}deg")], True),
        "a scale": (lambda number: [box(*cards(), scale=1 + 0.05 * number)], True),
        "a blur": (lambda number: cards(first={"blur": 0.5 * (number % 3)}), False),
        "a shadow": (lambda number: cards(first={"box_shadow": Shadow(0, number % 4, 2 + number % 3,
                                                                     color="#000000aa")}), False),
        "an overflow clip": (lambda number: [box(*cards(first={"fill": ink(number)}), overflow="hidden",
                                                 height=40)], False),
        "a part partly off the surface": (lambda number: cards(first={"fill": ink(number)},
                                                               last={"translate_x": 30, "translate_y": 20}),
                                          False),
        "a nested tree": (nested, False),
    }
    for blend in BLENDS:
        isolated = box(width=12, height=12, fill="#e0a030", blend=blend)
        found[f"{blend} inside a part"] = (
            lambda number, isolated=isolated: cards(first={"fill": ink(number)}, beside=[isolated]), False)
        found[f"{blend} around a part"] = (
            lambda number, blend=blend: cards(first={"fill": ink(number)}, last={"blend": blend}), False)
    return found


def most(one, other):
    """The largest difference of a channel between two images, in levels of 255."""
    return max(abs(left - right) for left, right in zip(one.rgba8(), other.rgba8()))


def test_every_frame_shown_live_is_within_two_levels_of_one_drawn_by_a_tree_that_kept_nothing(needs_device,
                                                                                              instrument):
    for name, (described, vectors) in scenes(instrument).items():
        for scale in (1.0, 1.5, 2.0):
            @sketch(size=(WIDTH, HEIGHT))
            class Shown:
                def setup(self):
                    self.tree, self.number = tree(instrument), 0

                def draw(self):
                    self.number += 1
                    self.tree.render(described(self.number))
                    return self.tree

            session = Session(Shown)
            for number in range(1, 6):
                live = session.frame(number / 60).draw("live", scale).image()
                fresh_tree = tree(instrument)
                fresh_tree.render(described(number))
                painter = Painter(scale=scale)
                fresh = Frame(WIDTH, HEIGHT, 0.0, 0, painter.surfaces, painter.composition(fresh_tree), scale)
                difference = most(live, fresh.draw("device", scale).image())
                if vectors:
                    assert difference == 0, (name, scale, number)
                else:
                    assert difference <= 2, (name, scale, number, difference)
            textured = session.instance.tree.counts.textured
            assert (textured == 0) if vectors else (textured > 0), (name, scale)


def painted(described, family, frames=3, scale=1.0, live=True, read="by the frame"):
    """How many parts the last of ``frames`` paints of a tree showed from textures, the tree ``read`` as named."""
    from sigil.compositor import Shown

    shown, names = tree(family), Names()
    for number in range(1, frames + 1):
        shown.render(described(number))
        before = shown.counts
        painter = Painter(scale=scale, names=names, live=live)
        if read == "by the frame":
            painter.composition(shown)
        elif read == "by another maker":
            painter.paint(shown)
        else:
            painter.show(Shown(shown), WIDTH, HEIGHT, 2.0)
    return (shown.counts - before).textured


def test_a_part_is_shown_from_a_texture_exactly_when_it_may_be(instrument):
    multiply = box(width=12, height=12, fill="#e0a030", blend="multiply")

    def beside(**declared):
        """The first card changes; the card beside it, a part of its own, declares ``declared``."""
        held = declared.pop("holding", ())
        return lambda number: cards(first={"fill": ink(number)}, beside=held, second=declared)

    # Four parts are kept beside the card that changes: the text in it, the
    # two cards beside it and the second row; the cases move the first card beside it.
    cases = [
        ("on whole pixels", beside(), {}, 4),
        ("placed between pixels", beside(translate_x=0.5), {}, 3),
        ("turned", beside(rotate="3deg"), {}, 3),
        ("scaled", beside(scale=1.1), {}, 3),
        ("skewed", beside(skew_x="5deg"), {}, 3),
        ("off the surface", beside(translate_x=200), {}, 3),
        ("partly off the surface", beside(translate_x=70), {}, 4),
        ("faded, blended and blurred", beside(opacity=0.5, blend="screen", blur=1), {}, 4),
        ("clipped by what holds it", lambda number: [box(*cards(first={"fill": ink(number)}), overflow="hidden",
                                                         height=40)], {}, 4),
        ("holding a blend", beside(holding=[multiply]), {}, 3),
        ("holding a blend inside a group of its own", beside(holding=[box(multiply, opacity=0.9)]), {}, 4),
        ("holding a blend inside a cut of its own", beside(holding=[box(multiply, overflow="hidden")]), {}, 4),
        ("moved a whole unit at one and a half pixels a unit", beside(translate_x=1), {"scale": 1.5}, 3),
        ("moved two units at one and a half pixels a unit", beside(translate_x=2), {"scale": 1.5}, 4),
        ("in a frame not painted live", beside(), {"live": False}, 0),
        ("painted for another maker to show", beside(), {"read": "by another maker"}, 0),
        ("shown in a composition made at a density of its own", beside(), {"read": "at a density"}, 0),
    ]
    found = {name: painted(described, instrument, **options) for name, described, options, _ in cases}
    assert found == {name: expected for name, _, _, expected in cases}


def test_a_paint_makes_no_more_than_eight_new_textures_and_the_rest_in_the_paints_after(instrument):
    def described(number):
        return [row(card("a", fill=ink(number)),
                    *(box(key=f"{index}", width=4, height=4, fill="#5a6b7d") for index in range(19)),
                    gap=1, flex_wrap="wrap")]

    shown, names = tree(instrument), Names()
    made = []
    for number in range(1, 8):
        shown.render(described(number))
        before = shown.counts
        Painter(names=names, live=True).composition(shown)
        made.append((shown.counts - before).textured)
    # The card changes in every paint, and what stands beside it is kept
    # from the second; from the third, the text in the card and the
    # nineteen boxes become textures eight at a time.
    assert made == [0, 0, 8, 16, 20, 20, 20]


def test_the_textures_of_parts_no_longer_shown_are_let_go(needs_device, instrument):
    from sigil import device

    @sketch(size=(WIDTH, HEIGHT))
    class Turning:
        def setup(self):
            self.tree, self.number = tree(instrument), 0

        def draw(self):
            self.number += 1
            turned = f"{self.number}deg" if self.number > 6 else "0deg"
            self.tree.render([box(*cards(first={"fill": ink(min(self.number, 6))}), rotate=turned)])
            return self.tree

    session = Session(Turning)
    kept = []
    for number in range(1, 20):
        session.frame(number / 60).draw("live")
        kept.append(device()._kept()["surfaces"])
    # Turned from the seventh frame on, nothing is shown from a texture,
    # and eight renders after the last that read them they are let go.
    assert kept[5] > kept[-1]
    assert kept[14:] == [kept[-1]] * 5


def test_a_still_of_a_session_shown_live_is_the_still_of_one_that_never_was(needs_device, instrument):
    @sketch(size=(WIDTH, HEIGHT))
    class Changing:
        def setup(self):
            self.tree = tree(instrument)

        def draw(self):
            self.tree.render(cards(first={"fill": ink(int(self.context.clock.time * 60))}))
            return self.tree

    shown = Session(Changing)
    for number in range(1, 6):
        shown.frame(number / 60).draw("live")
    assert shown.instance.tree.counts.textured > 0
    still = shown.render(1.0)
    assert bytes(still.rgba8()) == bytes(Session(Changing).render(1.0).rgba8())
