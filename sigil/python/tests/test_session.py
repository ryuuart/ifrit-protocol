import pytest

import sigil
from sigil import Session, sketch, page, compose
from sigil.compositor import layer, previous, solid, source, stack


def test_hooks_run_in_order_and_surfaces_are_named(fonts, needs_page_engine):
    calls = []

    @sketch(size=(100, 50), background="#000000", system_fonts=False)
    class Ordered:
        def setup(self, ctx):
            calls.append(("setup", ctx.time))

        def update(self, ctx):
            calls.append(("update", ctx.time, round(ctx.delta, 4)))

        def draw(self, pen):
            calls.append(("draw", pen.width, pen.height, pen.time))

        def describe(self, ctx):
            calls.append(("describe", ctx.frame))
            return compose.div(width=10, height=10, background="#ffffff")

    session = Session(Ordered)
    frame = session.frame(0.0)
    session.frame(0.5)
    assert calls == [
        ("setup", 0.0), ("update", 0.0, 0.0), ("draw", 100.0, 50.0, 0.0), ("describe", 0),
        ("update", 0.5, 0.5), ("draw", 100.0, 50.0, 0.5), ("describe", 1),
    ]
    assert sorted(frame.surfaces) == ["canvas", "page"]
    assert str(frame.composition).splitlines() == ["stack", "  solid #000000ff", "  source canvas", "  source page"]
    assert frame.render("cpu").pixel(5, 5) == (255, 255, 255, 255)


def test_a_still_is_reached_by_even_steps_whatever_came_before():
    def make():
        @sketch(size=(64, 64), fps=50, capture_at=0.33)
        class Falling:
            def setup(self, ctx):
                self.y, self.speed, self.steps = 0.0, 0.0, []

            def update(self, ctx):
                self.steps.append(round(ctx.delta, 6))
                self.speed += 100 * ctx.delta
                self.y += self.speed * ctx.delta

            def draw(self, pen):
                pen.no_stroke()
                pen.circle(32, self.y, 10)

        return Session(Falling)

    first, second = make(), make()
    still = first.render()
    assert first.hooks.steps == [0.0] + [0.02] * 16 + [0.01]
    assert first.time == pytest.approx(0.33)
    second.frame(0.0)
    assert second.render() == still
    with pytest.raises(ValueError, match="only runs forward"):
        first.run_to(0.1)


def test_a_function_is_a_sketch_and_stays_a_function(needs_page_engine):
    @sketch(size=(20, 20))
    def dot(pen):
        pen.no_stroke()
        pen.fill("#ff0000")
        pen.rect(0, 0, 10, 10)

    @page(size=(20, 20), system_fonts=False)
    def sheet(ctx):
        return compose.div(width=10, height=10, background="#00ff00")

    assert callable(dot) and dot.__name__ == "dot"
    assert sigil.render(dot).pixel(5, 5) == (255, 0, 0, 255)
    assert sigil.render(sheet).pixel(5, 5) == (0, 255, 0, 255)
    assert sigil.render(dot).pixel(15, 15) == (0, 0, 0, 0)
    with pytest.raises(TypeError, match="is not a sketch setting"):
        sketch(sise=(1, 1))(lambda pen: None)


def test_a_composition_that_needs_a_device_says_so_on_the_cpu():
    @sketch(size=(20, 20))
    class Blurred:
        def draw(self, pen):
            pen.rect(5, 5, 10, 10)

        def compose(self, ctx):
            return source("canvas").blurred(2)

    frame = Session(Blurred).frame(0.0)
    assert frame.needs_device
    with pytest.raises(ValueError, match="only a graphics device draws"):
        frame.render("cpu")


def test_each_session_feeds_back_its_own_frames(needs_device):
    def make(color):
        @sketch(size=(40, 10), fps=10, capture_at=0.3)
        class Trail:
            def draw(self, pen):
                pen.no_stroke()
                pen.fill(color)
                pen.rect(pen.time * 100, 0, 10, 10)

            def compose(self, ctx):
                return stack(solid("#000000"), previous(), source("canvas"))

        return Session(Trail)

    red, blue = make("#ff0000"), make("#0000ff")
    # The two are stepped in turn, so each must find its own last frame.
    for moment in (0.0, 0.1, 0.2):
        red_frame, blue_frame = red.frame(moment), blue.frame(moment)
        red_image, blue_image = red_frame.render(), blue_frame.render()
    assert [red_image.pixel(x, 5) for x in (5, 15, 25, 35)] == [(255, 0, 0, 255)] * 3 + [(0, 0, 0, 255)]
    assert [blue_image.pixel(x, 5) for x in (5, 15, 25, 35)] == [(0, 0, 255, 255)] * 3 + [(0, 0, 0, 255)]
    # A still steps through every frame on the way, so it has the trail too.
    assert make("#ff0000").render().pixel(5, 5) == (255, 0, 0, 255)
