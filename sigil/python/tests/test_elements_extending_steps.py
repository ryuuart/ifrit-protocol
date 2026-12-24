"""Extending elements where they are painted, laid out and shown: the steps, the box layout, and a tree in a frame."""

import pytest

from sigil import Graphics, Session, sketch
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import Tree, box, text
from sigil.geometry import Transform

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
    tree = Tree(50, 25, fill="white", ink="black", family=instrument)
    tree.render(text("Rag", size=15))
    larger, twice = Transform.scale(4), Transform.scale(2)
    ways = {
        "a layer": lambda: stack(layer(tree, transform=larger)),
        "a faded layer over another": lambda: stack(solid("#8080ff"), layer(tree, transform=larger, opacity=0.5)),
        "a masking layer": lambda: stack(solid("#8080ff"), layer(tree, transform=larger, blend="destination-in")),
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
    tree = Tree(50, 25, fill="white", ink="black", family=instrument)
    tree.render(text("Rag", size=15))
    enlarged = stack(layer(tree, transform=Transform.scale(4)))
    still = shown(lambda _: enlarged).frame(0).render("cpu")

    def drawing(running):
        running.context.canvas.image(enlarged, 0, 0, 200, 100)

    for draw in (drawing, lambda _: shader(PASSED_ON, enlarged)):
        assert furthest(still, shown(draw).frame(0).render("device")) <= 2


def test_an_enlarged_tree_shown_live_follows_its_description_and_draws_what_a_fresh_one_does(needs_device, instrument):
    def described(step):
        return [box(text("Rag", size=9), key=str(index), width=12, height=20,
                    fill="#ffd0d0" if index == step else "#ffffff") for index in range(4)]

    def picture(tree, step):
        tree.render(described(step))
        return stack(layer(tree, transform=Transform.scale(4 if step < 4 else 3)))

    def made():
        return Tree(50, 25, ink="black", family=instrument, flex_direction="row")

    kept, steps = made(), [0, 0, 0, 1, 1, 2, 4, 4]
    current = {}
    running = shown(lambda _: picture(kept, current["step"]))
    for index, step in enumerate(steps):
        current["step"] = step
        live = running.frame(index / 60).render("live")
        fresh = shown(lambda _: picture(made(), step)).frame(0)
        assert furthest(live, fresh.render("cpu")) <= 2, index


def test_a_layer_returned_from_draw_is_the_stack_of_it_and_what_draw_refuses_is_told_what_it_takes():
    tree = Tree(20, 20, fill="#ff0000")
    placed = layer(tree, opacity=0.5, transform=Transform.translate(5, 0))
    alone = shown(lambda _: placed, (40, 20)).frame(0)
    stacked = shown(lambda _: stack(placed), (40, 20)).frame(0)
    assert alone.transcript() == stacked.transcript()
    assert [alone.render("cpu").pixel(x, 10) for x in (2, 10)] == [(0, 0, 0, 0), (255, 0, 0, 128)]
    with pytest.raises(TypeError, match=r"a Graphics, a Tree, a Page, a World, a Guest, or .*layer\(\.\.\.\).*not 'red'"):
        shown(lambda _: "red").frame(0)
