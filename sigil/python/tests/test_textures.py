"""The parts of an element tree a frame painted live shows from textures the device keeps."""

import numpy
import pytest

from sigil import Path, sketch
from sigil.compositor import layer, shader, stack
from sigil.elements import Shadow, Tree, box, image, linear, row, rule, text
from sigil.painter import Names, Painter
from sigil.session import Frame, Session

WIDTH, HEIGHT = 240, 160

# Every blend but normal: the CSS mixes, add, and the canvas compositing operations.
BLENDS = ("multiply", "screen", "overlay", "darken", "lighten", "color-dodge", "color-burn", "hard-light",
          "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity", "add",
          "source-in", "source-out", "source-atop", "destination-over", "destination-in", "destination-out",
          "destination-atop", "xor")


def sheet(family):
    return [rule(":root", family=family, size=12, ink="#e6edf3"),
            rule(".card", width=60, height=48, padding=4, fill="#2d4a66", border_width=1,
                 border_color="#8fb0d0", border_radius=6)]


def card(key, *held, **declared):
    """A card of four operations: its fill, its border and two lines of text."""
    return box(text(key), text("steady"), *held, key=key, classes="card", **declared)


def ink(number):
    return f"#{60 + number * 23 % 180:02x}4060"


def cards(first=None, beside=None, second=None, last=None):
    """Two rows of cards: the first declaring ``first``, the second holding ``beside`` and declaring ``second``,
    the last declaring ``last``."""
    return [row(card("a", **(first or {})), card("b", *(beside or ()), **(second or {})), card("c"), gap=4),
            row(card("d"), card("e"), card("f", **(last or {})), gap=4)]


def tree(family, fill="#101820"):
    return Tree(WIDTH, HEIGHT, padding=4, gap=4, fill=fill, sheet=sheet(family))


def scenes(family):
    """Each scene by name: its description at a frame's number, and whether every frame is drawn from vectors."""
    inner = tree(family)

    def nested(number):
        inner.render(cards(first={"fill": ink(number)}))
        return [row(image(inner, width=120, height=80), card("b"), gap=4), row(card("d"), card("e"), gap=4)]

    def overlapping(number):
        # Four translucent parts over one place, beside one that changes.
        held = [box(text("Wg kept"), text("over it"), key=f"over {index}", width=60, height=48, fill="#c080401a",
                    ink="#f0e0d01a", border_width=1, border_color="#8fb0d01a", translate_x=-56 * index)
                for index in range(4)]
        return [row(box(width=10, height=10, fill=ink(number)), *held)]

    def stacked(number):
        # As many translucent parts over one place as may lie there, each of
        # antialiased text over a fill in a soft shadow, and one more.
        held = [box(text("Wg kept"), text("over it"), key=f"over {index}", width=60, height=48,
                    fill=("#c080401a", "#40c08033", "#8040c080", "#c0c04033")[index],
                    ink=("#f0e0d033", "#f0e0d080", "#20304080", "#f0e0d01a")[index], border_width=1,
                    border_color="#8fb0d033", border_radius=6, translate_x=-56 * index, translate_y=2 * index,
                    box_shadow=Shadow(0, 2, 12, color="#00000080"))
                for index in range(4)]
        return [row(box(width=10, height=10, fill=ink(number)), *held, padding=20)]

    def filtered(blur, moved):
        """A part that holds something blurred, a text and a round that cast soft shadows, moving when ``moved``."""
        def described(number):
            held = [box(width=20, height=10, fill="#e0a030cc", blur=blur),
                    text("glow", text_shadow=Shadow(1, 1, blur, color="#ff8800")),
                    box(width=14, height=10, shape=Path.circle(0, 0, 1), fill="#40c080",
                        box_shadow=Shadow(1, 2, 2 * blur, color="#000000c0"))]
            return [box(width=10, height=10, fill=ink(number)),
                    box(*held, text("ok"), key="blurred", width=70, height=56, padding=4, fill="#2d4a66cc",
                        margin_left=60, margin_top=30, box_shadow=Shadow(0, 2, 2 * blur, color="#00000080"),
                        translate_x=8 * number if moved else 0)]
        return described

    def wide(number):
        # A part far wider than the surface, holding a blur, partly on it.
        blurred = box(text("blurred"), width=40, height=20, fill="#e0a030", blur=2)
        return [*cards(first={"fill": ink(number)}),
                box(blurred, text("wide"), key="wide", width=5000, height=30, fill="#405060", border_width=1,
                    border_color="#8fb0d0")]

    found = {
        "a fill": (lambda number: cards(first={"fill": ink(number)}), False),
        "a fade": (lambda number: cards(first={"opacity": 0.3 + 0.1 * (number % 5)}), False),
        "a move by whole units": (lambda number: cards(first={"translate_x": number}), False),
        "a move by a fraction": (lambda number: [box(*cards(), translate_x=0.37 * number)], True),
        "a turn": (lambda number: [box(*cards(), rotate=f"{7 * number}deg")], True),
        "a scale": (lambda number: [box(*cards(), scale=1 + 0.05 * number)], True),
        "a blur": (lambda number: cards(first={"blur": 0.5 * (number % 3)}), False),
        "a blur inside a part": (lambda number: cards(first={"fill": ink(number)},
                                                      beside=[box(text("x"), width=16, height=16,
                                                                  fill="#e0a030", blur=1.5)]), False),
        "a part wider than the surface holding a blur": (wide, False),
        "a shadow": (lambda number: cards(first={"box_shadow": Shadow(0, number % 4, 2 + number % 3,
                                                                     color="#000000aa")}), False),
        "an overflow clip": (lambda number: [box(*cards(first={"fill": ink(number)}), overflow="hidden",
                                                 height=80)], False),
        "a part partly off the surface": (lambda number: cards(first={"fill": ink(number)},
                                                               last={"translate_x": 60, "translate_y": 40}),
                                          False),
        "a nested tree": (nested, False),
        "translucent parts over one place": (overlapping, False),
        "translucent parts over one place, each in a soft shadow": (stacked, False),
    }
    for blur in (1.5, 3, 6, 12):
        found[f"a blur of {blur} inside a part"] = (filtered(blur, False), False)
        found[f"a blur of {blur} inside a part that moves"] = (filtered(blur, True), False)
    for blend in BLENDS:
        isolated = box(width=12, height=12, fill="#e0a030", blend=blend)
        found[f"{blend} inside a part"] = (
            lambda number, isolated=isolated: cards(first={"fill": ink(number)}, beside=[isolated]), False)
        # Translucent ink, antialiased text and rounded corners over a dark gradient, blended as a group.
        found[f"{blend} around a part"] = (
            lambda number, blend=blend: [*cards(first={"fill": ink(number)}),
                                         box(card("g", fill="#c0804080", ink="#f8f0e0", blend=blend),
                                             padding=4, fill=linear("#000000", "#303030"))], False)
    return found


def premultiplied(image):
    """An image's channels each multiplied by its alpha, in levels of 255."""
    channels = numpy.frombuffer(bytes(image.rgba8()), dtype=numpy.uint8).reshape(-1, 4).astype(float)
    channels[:, :3] *= channels[:, 3:] / 255.0
    return channels


def most(one, other):
    """The largest difference of a premultiplied channel between two images, in levels of 255."""
    return float(numpy.abs(premultiplied(one) - premultiplied(other)).max())


def fresh(family, described, number, scale, fill="#101820"):
    """The frame a tree that kept nothing draws of a description, on the device."""
    shown = tree(family, fill)
    shown.render(described(number))
    painter = Painter(scale=scale)
    return Frame(WIDTH, HEIGHT, 0.0, 0, painter.surfaces, painter.composition(shown), scale).render("device", scale)


def test_every_frame_shown_live_is_within_four_levels_of_one_drawn_by_a_tree_that_kept_nothing(needs_device,
                                                                                               instrument):
    # The tree's own fill is translucent, so every pixel is.
    fill = "#10182099"
    for name, (described, vectors) in scenes(instrument).items():
        # A part is shown or refused for a blend alike at every scale.
        for scale in (1.0, 1.5) if name.startswith(BLENDS) else (1.0, 1.5, 2.0, 3.0):
            @sketch(size=(WIDTH, HEIGHT))
            class Shown:
                def setup(self):
                    self.tree, self.number = tree(instrument, fill), 0

                def draw(self):
                    self.number += 1
                    self.tree.render(described(self.number))
                    return self.tree

            session = Session(Shown)
            for number in range(1, 9):
                live = session.frame(number / 60).draw("live", scale)
                # The first three frames show no part from a texture, and
                # those after make some and show some in turn.
                if number < 4 or number % 2:
                    continue
                live = live.image()
                difference = most(live, fresh(instrument, described, number, scale, fill))
                if vectors:
                    assert difference == 0, (name, scale, number)
                else:
                    assert difference <= 4, (name, scale, number, difference)
            textured = session.instance.tree.counts.textured
            assert (textured == 0) if vectors else (textured > 0), (name, scale)


def painted(described, family, frames=8, scale=1.0, live=True, read="by the frame"):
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

    def over(others):
        """A card changes beside ``others`` cards and one more, all in one place."""
        return lambda number: [card("a", fill=ink(number)),
                               *(card(f"{index}", position="absolute", left=80, top=60) for index in range(others + 1))]

    def small(word="b", **declared):
        """The first card changes; the others are as small as ``declared`` makes them."""
        return lambda number: [row(card("a", fill=ink(number)),
                                   *(box(text(word), text("ok"), key=f"{index}", classes="card", **declared)
                                     for index in range(4)), gap=4, flex_wrap="wrap")]

    # Three parts are kept beside the card that changes: the two cards
    # beside it and the second row. The cases change the card beside it,
    # what holds them, or the rest.
    cases = [
        ("on whole pixels", beside(), {}, 3),
        ("placed between pixels", beside(translate_x=0.5), {}, 2),
        ("turned", beside(rotate="3deg"), {}, 2),
        ("scaled", beside(scale=1.1), {}, 2),
        ("skewed", beside(skew_x="5deg"), {}, 2),
        ("off the surface", beside(translate_x=400), {}, 2),
        ("partly off the surface", beside(translate_x=150), {}, 3),
        ("faded and blurred", beside(opacity=0.5, blur=1), {}, 3),
        ("blended", beside(blend="screen"), {}, 2),
        ("inside a blended group", lambda number: [box(*cards(first={"fill": ink(number)}), blend="screen")], {},
         0),
        ("clipped by what holds it", lambda number: [box(*cards(first={"fill": ink(number)}), overflow="hidden",
                                                         height=80, gap=4)], {}, 3),
        ("holding a blend", beside(holding=[multiply]), {}, 2),
        ("holding a blend inside a group of its own", beside(holding=[box(multiply, opacity=0.9)]), {}, 3),
        ("holding a blend inside a cut of its own", beside(holding=[box(multiply, overflow="hidden")]), {}, 3),
        ("holding a blur", beside(holding=[box(width=8, height=8, fill="#e0a030", blur=1)]), {}, 3),
        ("holding a blur and cut by the surface's edge",
         beside(holding=[box(width=8, height=8, fill="#e0a030", blur=1)], translate_x=150), {}, 2),
        ("whose ink reaches everywhere", beside(holding=[box(box(width=8, height=8, fill="#e0a030",
                                                                 blend="destination-in"), opacity=0.5)]), {}, 2),
        ("under two parts shown before it", over(2), {}, 3),
        ("under three parts shown before it", over(3), {}, 3),
        # A part of little to draw is drawn for less than its texture is shown.
        ("of three glyphs", small(), {}, 0),
        ("of eight glyphs", small(word="signal"), {}, 4),
        ("of six glyphs in a small box", small(word="stay", border_width=0, width=30, height=24), {}, 0),
        ("of three glyphs in a large box", small(width=110, height=70), {}, 4),
        # Each of these two puts the card after it off the surface.
        ("longer than the surface and of no more pixels", beside(width=300, flex_shrink=0), {}, 2),
        ("of more pixels than the surface", beside(width=300, height=150, flex_shrink=0), {}, 1),
        # What may not be shown whole for what it holds or its size shows
        # the parts it holds, kept apart from the paint after it is not.
        ("holding a part, of more pixels than the surface",
         beside(width=300, height=150, flex_shrink=0, holding=[card("g")]), {"frames": 12}, 2),
        ("holding a part and a blend",
         beside(width=140, height=100, holding=[card("g"), multiply]), {"frames": 12}, 3),
        ("moved a unit at one and a half pixels a unit", beside(translate_x=-1), {"scale": 1.5}, 2),
        ("moved two units at one and a half pixels a unit", beside(translate_x=-2), {"scale": 1.5}, 3),
        ("in a frame not painted live", beside(), {"live": False}, 0),
        ("painted for another maker to show", beside(), {"read": "by another maker"}, 0),
        ("shown in a composition made at a density of its own", beside(), {"read": "at a density"}, 0),
    ]
    found = {name: painted(described, instrument, **options) for name, described, options, _ in cases}
    assert found == {name: expected for name, _, _, expected in cases}


def shown_each_paint(tree, described, paints):
    """How many parts each of some live paints of a tree showed from textures, each a frame after the one before."""
    names, found = Names(), []
    for number in range(1, paints + 1):
        tree.render(described(number))
        before = tree.counts
        Painter(names=names, live=True).composition(tree)
        names.turn()
        found.append((tree.counts - before).textured)
    return found


def test_the_parts_that_become_textures_in_one_paint_are_few_beside_what_the_paint_draws(instrument):
    def made(size, described, paints=13):
        return shown_each_paint(Tree(size, size, gap=8, sheet=sheet(instrument)), described, paints)

    def boxes(number, count, width, height, word="signal"):
        return [card("a", fill=ink(number)),
                *(box(text(word), text("ok"), key=f"{index}", classes="card", width=width, height=height, flex_shrink=0)
                  for index in range(count))]

    # The card changes in every paint. What stands beside it is kept from
    # the second and could be shown from the third, and once it was painted
    # so becomes textures: two in every other paint, where the parts hold little.
    assert made(1000, lambda number: [row(*boxes(number, 9, 60, 60), gap=8, flex_wrap="wrap")]) == \
        [0, 0, 0, 2, 2, 4, 4, 6, 6, 8, 8, 9, 9]
    # Forty parts of some eighty glyphs cost what four textures do to draw.
    assert made(1000, lambda number: [row(*boxes(number, 40, 90, 60, "thirty letters " * 5), gap=8,
                                          flex_wrap="wrap")], paints=6) == [0, 0, 0, 4, 4, 8]
    # Each of three that lie on the surface covers as many pixels as it holds but for a few, so one is made in a paint.
    assert made(400, lambda number: [box(*(box(child, position="absolute", left=0, top=0)
                                           for child in boxes(number, 3, 390, 390)))]) == \
        [0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3, 3]


def test_a_part_whose_textures_go_before_they_save_what_they_cost_waits_longer_for_the_next(instrument):
    def described(number):
        # The first card changes in every paint, and the one beside it in every eighth.
        return cards(first={"fill": ink(number)}, second={"fill": ink(number // 8)})

    # Two parts beside them never change. The third is shown for fewer paints
    # each time it rests, until it changes again before it is made a texture.
    shown = shown_each_paint(tree(instrument), described, 64)
    assert [sum(shown[start:start + 8]) - 2 * 8 for start in range(7, 56, 8)] == [4, 2, 0, 0, 0, 0, 0]


def test_no_part_becomes_a_texture_while_the_surface_looks_as_it_did(instrument):
    def described(number, still):
        return [box(key=number, width=10, height=10, fill="#406080" if number > still else ink(number)),
                *cards()]

    # A box is mounted anew in each paint, so each is painted, and from the second on it looks the same.
    assert shown_each_paint(tree(instrument), lambda number: described(number, 1), 12) == [0] * 12
    assert shown_each_paint(tree(instrument), lambda number: described(number, 99), 12)[-1] > 0


def test_the_parts_of_a_tree_not_shown_for_a_frame_become_textures_again_a_few_in_a_paint(instrument):
    names, shown = Names(), tree(instrument)
    found = []
    for number in range(1, 16):
        shown.render(cards(first={"fill": ink(number)}))
        before = shown.counts
        if number != 8:
            Painter(names=names, live=True).composition(shown)
        names.turn()
        found.append((shown.counts - before).textured)
    # The device lets go of a texture no frame reads, so what was shown before the frame without the tree is made again.
    assert found == [0, 0, 0, 2, 2, 3, 3, 0, 0, 0, 2, 2, 3, 3, 3]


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


def test_a_part_never_shown_from_a_texture_holds_no_copy_of_its_recording(instrument):
    shown, names = tree(instrument), Names()
    for number in range(1, 4):
        shown.render([box(*cards(first={"fill": ink(number)}), translate_x=0.37)])
        Painter(names=names, live=True).composition(shown)
    parts = [placed._part for placed in shown._mounted.values() if placed._part is not None]
    assert parts and all(part.sized is None for part in parts)


def test_a_still_tree_painted_live_after_it_was_painted_from_vectors_records_nothing(instrument):
    shown, names = tree(instrument), Names()
    shown.render(cards())
    Painter(names=names).composition(shown)
    before = shown.counts
    Painter(names=names, live=True).composition(shown)
    assert (shown.counts - before).recorded == 0


def test_a_tree_that_stops_changing_keeps_showing_its_parts_from_textures(needs_device, instrument):
    @sketch(size=(WIDTH, HEIGHT))
    class Stopping:
        def setup(self):
            self.tree, self.number = tree(instrument), 0

        def draw(self):
            self.number += 1
            self.tree.render(described(self.number))
            return self.tree

    def described(number):
        return cards(first={"fill": ink(min(number, 6))})

    session = Session(Stopping)
    textured = []
    for number in range(1, 11):
        live = session.frame(number / 60).draw("live").image()
        textured.append(session.instance.tree.counts.textured)
        assert most(live, fresh(instrument, described, number, 1.0)) <= 4, number
    # From the seventh frame nothing changes, and the picture answered again shows the same parts.
    shown = [after - earlier for earlier, after in zip(textured, textured[1:])]
    assert shown[5:] == [shown[5]] * 4 and shown[5] > 0


def test_a_frame_painted_live_is_drawn_from_vectors_wherever_it_is_not_drawn_as_painted(needs_device,
                                                                                        instrument):
    """Drawn at another scale, on the CPU, or as a picture, a frame shows its parts from their recordings."""

    @sketch(size=(WIDTH, HEIGHT))
    class Changing:
        def setup(self):
            # An odd number of units in, so what lands on whole pixels at one does not at one and a half.
            self.tree, self.number = Tree(WIDTH, HEIGHT, padding=5, gap=4, sheet=sheet(instrument)), 0

        def draw(self):
            self.number += 1
            self.tree.render(cards(first={"fill": ink(self.number)}))
            return self.tree

    live, never = Session(Changing), Session(Changing)
    for number, (painted_at, drawn_at) in enumerate([(1.0, 1.0)] * 6 + [(1.0, 1.5), (1.5, 1.5), (1.5, 1.0)],
                                                    start=1):
        frame, other = live.frame(number / 60), never.frame(number / 60)
        assert sorted(frame.surfaces) == sorted(other.surfaces) and not frame.needs_device
        assert frame.transcript() == other.transcript()
        assert bytes(frame.render("cpu").rgba8()) == bytes(other.render("cpu").rgba8())
        assert most(frame.draw("live", drawn_at).image(), other.draw("device", drawn_at).image()) <= 4, number
        assert live._live == drawn_at
    assert live.instance.tree.counts.textured > 0
    # Drawn other than live, the frame tells the session to paint the next as vectors.
    frame.draw("device")
    textured = live.instance.tree.counts.textured
    live.frame(10 / 60)
    assert live.instance.tree.counts.textured == textured


def test_a_tree_a_world_wears_at_a_density_of_its_own_is_drawn_from_vectors_there(needs_device, instrument):
    from sigil.world import World, camera, scene, sheet as plane, texture

    @sketch(size=(WIDTH, HEIGHT))
    class Worn:
        def setup(self):
            self.tree, self.world, self.number = tree(instrument), World(WIDTH, HEIGHT), 0

        def draw(self):
            self.number += 1
            self.tree.render(cards(first={"fill": ink(self.number)}))
            self.world.render(scene(plane(WIDTH / HEIGHT * 2, 2, texture=texture(self.tree, density=1.5),
                                          unlit=True), camera(orthographic=2.0), tonemap="none"))
            # The frame reads the tree first, at its own pixels a unit, and shows only the world.
            return stack(layer(self.tree, opacity=0.0), self.world)

    live, never = Session(Worn), Session(Worn)
    for number in range(1, 9):
        shown = live.frame(number / 60).draw("live").image()
        assert most(shown, never.frame(number / 60).draw("device").image()) <= 4, number


def test_a_still_of_a_session_shown_live_is_the_still_of_one_that_never_was(needs_device, instrument):
    @sketch(size=(WIDTH, HEIGHT))
    class Changing:
        def setup(self):
            self.tree = tree(instrument)

        def draw(self):
            self.tree.render(cards(first={"fill": ink(int(self.context.clock.time * 60))}))
            return self.tree

    shown = Session(Changing)
    for number in range(1, 8):
        shown.frame(number / 60).draw("live")
    assert shown.instance.tree.counts.textured > 0
    still = shown.render(1.0)
    assert bytes(still.rgba8()) == bytes(Session(Changing).render(1.0).rgba8())


def test_the_frames_after_one_the_device_refused_are_those_of_a_session_none_was_refused_in(needs_device,
                                                                                           instrument):
    """The first frame of all is refused, and then the one in which parts become textures."""

    def session(refused):
        @sketch(size=(WIDTH, HEIGHT))
        class Refused:
            def setup(self):
                self.tree, self.number = tree(instrument), 0

            def draw(self):
                self.number += 1
                self.tree.render(cards(first={"fill": ink(self.number)}))
                return stack(self.tree, shader("this is no program")) if self.number == refused else self.tree

        return Session(Refused)

    for refused in (1, 4):
        # At a scale nothing was drawn at yet, so the device makes what it keeps for one in the frame refused.
        scale = 1.0 + refused / 16
        frames = [None] * 9
        shown, never = session(refused), session(0)
        for number in range(1, 9):
            frame = shown.frame(number / 60)
            if number == refused:
                with pytest.raises(ValueError, match="refused"):
                    frame.draw("live", scale)
            else:
                frames[number] = frame.draw("live", scale).image()
        for number in range(1, 9):
            whole = never.frame(number / 60).draw("live", scale).image()
            assert number == refused or most(frames[number], whole) <= 4, (refused, number)
