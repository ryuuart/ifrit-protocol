"""Extending elements where they are painted, laid out and shown: the steps, the box layout, and a tree in a frame."""

import gc
import re
import weakref
from dataclasses import dataclass, make_dataclass

import pytest

from conftest import pixels
from sigil import Session, sketch
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import BoxLayout, BoxSettings, Tree, box, linear_gradient, paint, rule, text
from sigil.geometry import Transform
from sigil.session import ComposedFrame

PASSED_ON = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }"


def shown(draw, size=(200, 100)):
    """A session of a sketch whose frame is what ``draw`` answers, given the sketch."""

    @sketch(size=size)
    class Shown:
        def draw(self):
            return draw(self)

    return Session(Shown)


def furthest(one, other) -> int:
    """The most any channel of two images differs by."""
    assert (one.width, one.height) == (other.width, other.height)
    return max(abs(a - b) for a, b in zip(one.rgba8(), other.rgba8()))


# -- a tree in a composition --------------------------------------------


def test_what_a_layer_enlarges_is_as_sharp_on_the_device_as_in_a_still(needs_device, instrument):
    tree = Tree(50, 25, background="white", color="black", font_family=instrument)
    tree.render(text("Rag", font_size=15))
    larger, twice = Transform.scale(4), Transform.scale(2)
    ways = {
        "a layer": lambda: stack(layer(tree, transform=larger)),
        "a faded layer over another": lambda: stack(solid("#8080ff"), layer(tree, transform=larger, opacity=0.5)),
        "a masking layer": lambda: stack(solid("#8080ff"), layer(tree, transform=larger, blend_mode="destination-in")),
        "a stack in a layer": lambda: stack(layer(stack(solid("#ff0000"), layer(tree, transform=twice, opacity=0.5)),
                                                  transform=twice)),
        "one tree at two sizes": lambda: stack(layer(tree, transform=twice), layer(tree, transform=larger, opacity=0.5)),
    }
    apart = {}
    for name, way in ways.items():
        frame = shown(lambda _: way()).frame(0)
        for scale in (1.0, 2.0):
            apart[name, scale] = furthest(frame.render("cpu", scale), frame.render("device", scale))
    assert {name: most for name, most in apart.items() if most > 2} == {}


def test_what_a_layer_enlarges_is_sharp_in_a_composition_a_drawing_shows_and_one_a_shader_reads(needs_device, instrument):
    tree = Tree(50, 25, background="white", color="black", font_family=instrument)
    tree.render(text("Rag", font_size=15))
    enlarged = stack(layer(tree, transform=Transform.scale(4)))
    still = shown(lambda _: enlarged).frame(0).render("cpu")

    def drawing(running):
        running.context.canvas.image(enlarged, 0, 0, 200, 100)

    for draw in (drawing, lambda _: shader(PASSED_ON, enlarged)):
        assert furthest(still, shown(draw).frame(0).render("device")) <= 2


def test_an_enlarged_tree_shown_live_follows_its_description_and_draws_what_a_fresh_one_does(needs_device, instrument):
    def described(step):
        return [box(text("Rag", font_size=9), key=str(index), width=12, height=20,
                    background="#ffd0d0" if index == step else "#ffffff") for index in range(4)]

    def picture(tree, step):
        tree.render(described(step))
        return stack(layer(tree, transform=Transform.scale(4 if step < 4 else 3)))

    def made():
        return Tree(50, 25, color="black", font_family=instrument, flex_direction="row")

    kept, steps = made(), [0, 0, 0, 1, 1, 2, 4, 4]
    current = {}
    running = shown(lambda _: picture(kept, current["step"]))
    for index, step in enumerate(steps):
        current["step"] = step
        live = running.frame(index / 60).render("live")
        fresh = shown(lambda _: picture(made(), step)).frame(0)
        assert furthest(live, fresh.render("cpu")) <= 2, index


@pytest.mark.parametrize("scale", [1, 4])
def test_a_frame_drawn_on_the_device_is_let_go_once_nothing_holds_it(needs_device, scale):
    drawing = stack(layer(solid("#ff0000"), transform=Transform.scale(scale)))
    gc.collect()
    gc.disable()  # so that a frame held by something that refers to itself stays
    try:
        frame = ComposedFrame(20, 10, 0.0, 0, {}, drawing)
        gone = weakref.ref(frame)
        frame.render("device")
        del frame
        assert gone() is None
    finally:
        gc.enable()


def test_a_layer_returned_from_draw_is_the_stack_of_it_and_what_draw_refuses_is_told_what_it_takes():
    tree = Tree(20, 20, background="#ff0000")
    tree.render(())
    placed = layer(tree, opacity=0.5, transform=Transform.translate(5, 0))
    alone = shown(lambda _: placed, (40, 20)).frame(0)
    stacked = shown(lambda _: stack(placed), (40, 20)).frame(0)
    assert alone.transcript() == stacked.transcript()
    assert [alone.render("cpu").pixel(x, 10) for x in (2, 10)] == [(0, 0, 0, 0), (255, 0, 0, 128)]
    with pytest.raises(TypeError, match=r"a Graphics, a Tree, a Page, a World, a Video, a Guest, or .*layer\(\.\.\.\).*not 'red'"):
        shown(lambda _: "red").frame(0)


# -- a box layout with a setting of its own ------------------------------


class Leaning(BoxLayout):
    """CSS's boxes, each then moved across by its ``lean``."""

    @dataclass(frozen=True)
    class Settings(BoxSettings):
        lean: float | None = None

    def __init__(self):
        super().__init__()
        self.stood, self.asked = {}, 0

    def arrange(self, root, width, height):
        self.asked += 1
        self.stood.update({placed: placed.place for placed in super().arrange(root, width, height)})
        for placed, place in self.stood.items():
            placed.place = place._replace(x=place.x + (placed.settings.lean or 0.0))


def leaning(*held, **declared):
    tree = Tree(100, 100, layout=Leaning(), align_items="start", **declared)
    tree.render(list(held))
    return tree


def test_a_box_layout_extended_with_a_setting_takes_it_as_written_beside_those_of_a_box():
    tree = leaning(box(key="a", width="2em", height=10, padding="1pt", lean=7, font_size=10),
                   box(key="b", width=5, height=5))
    assert (tree.bounds("a"), tree.bounds("b")) == ((7, 0, 20, 10), (0, 10, 5, 5))
    stated = tree.find("a").settings
    assert isinstance(stated, Leaning.Settings) and (stated.lean, stated.width) == (7, "20px")
    # A rule states it as it states any setting, and the element itself over the rule.
    ruled = leaning(box(key="a", width=5, height=5, classes="leans"),
                    box(key="b", width=5, height=5, classes="leans", lean=1), stylesheet=[rule(".leans", lean=9)])
    assert (ruled.bounds("a")[0], ruled.bounds("b")[0]) == (9, 1)
    with pytest.raises(TypeError, match="'slant' is not something a box declares under Leaning. Leaning takes .*lean"):
        tree.render(box(slant=2))
    with pytest.raises(ValueError, match="on a box under Leaning: .*'width'"):
        tree.render(box(width=-2, lean=2))


def test_a_setting_a_box_layout_was_extended_with_is_placed_by_anew_when_it_alone_changes():
    def described(lean, fill="#ff0000"):
        return box(key="a", width=10, height=10, lean=lean, background=fill)

    kept = leaning(described(3))
    for lean in (3, 20, None, 4):
        kept.render([described(lean)])
        fresh = leaning(described(lean))
        assert kept.bounds("a") == fresh.bounds("a") == (lean or 0, 0, 10, 10)
        assert kept.paint().transcript() == fresh.paint().transcript()
    # What changes only its paint asks for no places.
    asked = kept.layout.asked
    kept.render([described(4, "#0000ff")])
    assert kept.bounds("a") == (4, 0, 10, 10) and kept.layout.asked == asked


def test_a_box_layout_extended_by_settings_with_slots_lays_out_the_boxes():
    class Slotted(Leaning):
        @dataclass(frozen=True, slots=True)
        class Settings(BoxSettings):
            lean: float | None = None

    kept = Tree(100, 100, layout=Slotted(), align_items="start")
    for stated in (dict(width=20, height=10), dict(width=30, padding=4, lean=5), dict(margin_left="1em")):
        kept.render([box(key="a", **stated)])
        assert kept.bounds("a") == leaning(box(key="a", **stated)).bounds("a")
    assert kept.bounds("a")[0] == 16


def test_a_box_layout_extended_by_settings_that_give_a_box_a_value_starts_every_box_from_it():
    def tree(size=16, **starting):
        class Starting(BoxLayout):
            Settings = make_dataclass("Settings", [(name, object, value) for name, value in starting.items()],
                                      bases=(BoxSettings,), frozen=True)

        return Tree(100, 100, layout=Starting(), font_size=size, align_items="start")

    def stood(tree, **stated):
        tree.render([box(box(key="a", width=10, height=10), box(key="b", width=10, height=10), key="held", **stated)])
        return tree.bounds("b")

    kept = tree(gap=8.0)
    assert stood(kept) == (0, 18, 10, 10)
    assert kept.find("held").settings.gap == "8px"
    # What the element states is over it, and what it states of every side over what it gives one.
    assert [stood(kept, **stated)[1] for stated in (dict(gap=2), dict(row_gap=3), dict(gap=None))] == [12, 13, 18]
    padded = tree(padding_left=5)
    assert (stood(padded)[0], stood(padded, padding=2)[0]) == (10, 7)
    # A length in ems is times the size of the type each element has now.
    ems = tree(gap="1em")
    for size in (16, 20, 10):
        assert stood(ems, font_size=size) == stood(tree(gap="1em"), font_size=size) == (0, 10 + size, 10, 10)
    # One a box does not take is refused as one an element states, where the tree is made.
    with pytest.raises(ValueError, match="'gap' takes lengths of zero or more, not -1"):
        tree(gap=-1)


def test_a_box_layout_whose_settings_are_not_those_of_a_box_is_refused_where_it_is_made():
    class Bare(BoxLayout):
        @dataclass(frozen=True)
        class Settings:
            lean: float = 0.0

    with pytest.raises(TypeError, match="Bare.Settings leaves out settings of a box, .*extend BoxSettings"):
        Bare()


# -- the steps an element is painted by ----------------------------------


def test_a_step_reads_its_lengths_and_its_opacity_as_a_declaration_does():
    def drawn(*steps, **declared):
        tree = Tree(60, 60)
        tree.render(box(width=40, height=40, paint=[paint.fill("#808080"), *steps], **declared))
        return tree.paint().transcript()

    red = paint.fill("#ff0000")
    alike = [
        (lambda width: paint.border("#ff0000", width), [3, "3px", "2.25pt", "medium"]),
        (lambda blur: paint.layer(red, blur=blur), [4, "4px", "3pt"]),
        (lambda depth: paint.bevel(depth=depth), [4, "4px", "3pt"]),
        (lambda depth: paint.bevel(depth=depth), [-4, "-4px", "-3pt"]),
        (lambda size: paint.bevel(size=size), [4, "4px", "3pt"]),
        (lambda opacity: paint.layer(red, opacity=opacity), [1, 1.0, 7]),
    ]
    for step, written in alike:
        assert len({drawn(step(value)) for value in written}) == 1, written
        assert drawn(step(written[0])) != drawn(step(0.5))
    # A border's colour is any its declaration takes, the element's colour among them.
    assert drawn(paint.border("currentcolor", 3), color="#ff0000") == drawn(paint.border("#ff0000", 3))


@pytest.mark.parametrize("step, named", [
    (lambda: paint.border("#ff000", 3), "'border_color' takes a colour or a paint, not '#ff000'"),
    (lambda: paint.border(linear_gradient("red", "blue"), 3),
     "'border_color' takes a colour or a paint, not LinearGradient"),
    (lambda: paint.border("red", "wide"), "'wide' is not a length for 'border_width'"),
    (lambda: paint.border("red", -1), "'border_width' takes a width of zero or more"),
    (lambda: paint.border("red", True), "'border_width' takes a length"),
    (lambda: paint.border("red", "1em"), "'1em' is not a length for 'border_width': an em or a rem"),
    (lambda: paint.layer(paint.box, blur="soft"), "'soft' is not a length for 'blur'"),
    (lambda: paint.layer(paint.box, blur=-1), "'blur' takes a blur of zero or more"),
    (lambda: paint.layer(paint.box, blur="1em"), "'1em' is not a length for 'blur': an em or a rem"),
    (lambda: paint.layer(paint.box, opacity="half"), "'opacity' takes a number, not 'half'"),
    (lambda: paint.bevel(depth="deep"), "'deep' is not a length for 'depth'"),
    (lambda: paint.bevel(size=-1), "'size' takes a length of zero or more"),
    (lambda: paint.bevel(size=(1, 2)), "'size' takes a length"),
    (lambda: paint.bevel(highlight="#ff000"), "'highlight' takes a colour, not '#ff000'"),
    (lambda: paint.bevel(shadow=3), "'shadow' takes a colour, not 3"),
])
def test_what_a_step_cannot_paint_with_is_refused_where_it_is_written_by_the_name_it_was_given_by(step, named):
    with pytest.raises((TypeError, ValueError), match=f"^{re.escape(named)}"):
        step()


def test_a_border_step_takes_its_style_and_its_shape_by_name_alone():
    with pytest.raises(TypeError, match="positional argument"):
        paint.border("red", 3, "dashed")
    stepped, declared = Tree(40, 40), Tree(40, 40)
    stepped.render(box(width=40, height=40, paint=paint.border("#ff0000", 6, style="double")))
    declared.render(box(width=40, height=40, border_width=6, border_color="#ff0000", border_style="double"))
    assert bytes(pixels(stepped).rgba8()) == bytes(pixels(declared).rgba8())
