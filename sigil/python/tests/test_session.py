import gc
import math
import subprocess
import sys
import weakref

import pytest

import sigil
from sigil import Graphics, Session, page, sketch, use_time
from sigil.compositor import layer, previous, shader, solid, stack
from sigil.elements import Shadow, Tree, box, column, linear_gradient, row, rule, text, var
from sigil.signals import computed
from sigil.session import _FewerCollections
from sigil.world import cuboid, scene


def test_the_lifecycle_runs_setup_then_an_update_a_step_and_a_draw_a_frame():
    calls = []

    @sketch(size=(100, 50), time_step=0.25)
    class Ordered:
        def setup(self):
            calls.append(("setup", self.context.size, self.context.clock.time))

        def update(self):
            clock = self.context.clock
            calls.append(("update", clock.time, clock.delta))

        def draw(self):
            clock = self.context.clock
            calls.append(("draw", clock.time, clock.frame_count, round(clock.overstep_fraction, 6)))

        def finish(self):
            calls.append(("finish",))

    session = Session(Ordered)
    session.frame(0.0)
    session.frame(0.6)
    assert calls == [
        ("setup", (100.0, 50.0), 0.0),
        ("draw", 0.0, 0, 0.0),
        ("update", 0.25, 0.25), ("update", 0.5, 0.25), ("draw", 0.6, 1, 0.4),
    ]
    assert session.instance.context.size.width == 100.0
    session.restart()
    assert calls[-2:] == [("finish",), ("setup", (100.0, 50.0), 0.0)]


def test_the_settings_of_a_sketch_and_what_the_decorator_goes_over_are_checked():
    with pytest.raises(TypeError, match="sise is not a sketch setting"):
        sketch(sise=(1, 1))
    with pytest.raises(TypeError, match="background is not a sketch setting"):
        sketch(background="#000")
    with pytest.raises(TypeError, match="sketch\\(\\) goes over a function"):
        sketch(size=(10, 10))("a page")
    with pytest.raises(TypeError, match=r"draw\(\) takes no argument but self"):
        @sketch(size=(10, 10))
        class Argued:
            def draw(self, pen):
                pass

    @sketch(size=(20, 10), fps=50)
    class Plain:
        pass

    settings = Session(Plain).settings
    assert settings.size == (20.0, 10.0) and settings.update_time_step == pytest.approx(0.02)


@pytest.mark.parametrize("hook, instead", [
    ("describe", "page.render"), ("world", "world.render"), ("compose", "return the composition"),
    ("pointer", "self.context.pointer"), ("key", "self.context.keys"),
])
def test_an_old_hook_is_refused_with_what_to_write_instead(hook, instead):
    with pytest.raises(TypeError, match=f"defines {hook}\\(\\).*{instead}"):
        sketch(size=(10, 10))(type("Old", (), {hook: lambda self, *arguments: None}))


def test_draw_returning_nothing_shows_the_canvas_wiped_for_every_frame():
    @sketch(size=(20, 20))
    class Once:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke()
            canvas.fill("#ff0000")
            if self.context.clock.frame_count == 0:
                canvas.translate(10, 0)
                canvas.fill("#00ff00")
                canvas.rect(0, 0, 10, 10)
            canvas.rect(0, 10, 10, 10)

    session = Session(Once)
    first, second = session.frame(0.0), session.frame(0.1)
    assert str(first.composition) == "source canvas"
    assert first.surfaces["canvas"].transcript().splitlines() == [
        "fill rect (0, 0, 10, 10) #00ff00 at (10, 0)",
        "fill rect (0, 10, 10, 20) #00ff00 at (10, 0)",
    ]
    # The next frame starts transparent, unplaced and with fresh paint.
    assert second.surfaces["canvas"].transcript().splitlines() == ["fill rect (0, 10, 10, 20) #ff0000"]
    assert second.render("cpu").pixel(15, 5) == (0, 0, 0, 0)


def test_draw_that_holds_makers_and_shows_an_empty_canvas_is_told_once():
    @sketch(size=(20, 20))
    class Forgot:
        def setup(self):
            self.art = Graphics(20, 20)

        def draw(self):
            self.art.clear("#ff0000")

    session = Session(Forgot)
    with pytest.warns(UserWarning, match="returned nothing.*holds art"):
        session.frame(0.0)
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        session.frame(0.1)


def shows(size=(60, 40), **methods):
    """A session of a sketch with these methods, stepped ten times a second."""
    return Session(sketch(size=size, fps=10)(type("Shows", (), methods)))


def test_a_description_draw_returns_is_shown_as_a_tree_of_the_sketchs_own_would_show_it(instrument):
    stylesheet = [rule(":root", padding=6, gap=2), rule(".note", font_size=12, color=var("accent"))]
    given = {"nothing": {}, "a fill": dict(background="#102030"),
             "a fill laid against the frame": dict(background=linear_gradient("red", "blue")),
             "colour and type": dict(color="#ff8000", font_family=instrument, font_size=14),
             "a stylesheet": dict(stylesheet=stylesheet),
             "variables": dict(stylesheet=stylesheet, variables=dict(accent="#00ff00")),
             "a border": dict(border="2px solid lime")}

    def held(self):
        return [text("ab", key="first"), row(text("cd", classes="note"), box(width="50%", height=5, background="red"))]

    def own(declared):
        def setup(self):
            self.tree = Tree(*self.context.size, **{"font_family": instrument, **declared})

        def draw(self):
            self.tree.render(held(self))
            return self.tree
        return shows(setup=setup, draw=draw)

    for name, declared in given.items():
        short = shows(draw=lambda self: box(*held(self), **{"font_family": instrument, **declared}))
        frame, expected = short.frame(0.0), own(declared).frame(0.0)
        assert str(frame.composition) == str(expected.composition) == "source tree"
        assert frame.render("cpu") == expected.render("cpu"), name


def test_what_draw_describes_is_one_tree_from_frame_to_frame_which_a_step_asks_and_changes():
    asked = []

    def update(self):
        tree, pointer = self.context.tree, self.context.pointer
        asked.append((tree.bounds("card"), getattr(tree.hit_test(pointer.x, pointer.y), "key", None)))

    def draw(self):
        return box(box(key="card", width=20, height=10, background="#ffffff", transition="opacity 1s linear",
                       opacity=0 if self.context.clock.time else 1), background="#000000")

    session = shows(update=update, draw=draw)
    session.pointer(5, 5)
    session.frame(0.0)
    card = session.context.tree.find("card")
    # The opacity began to change at the frame that described it so, on the sketch's clock.
    seen = [session.frame(time).render("cpu").pixel(5, 5)[0] for time in (0.1, 0.6, 1.1)]
    assert seen == [255, 128, 0] and session.context.tree.find("card") is card
    assert asked[0] == ((0, 0, 20, 10), "card") and len(asked) == 11


def test_what_setup_describes_is_rendered_once_and_shown_by_a_sketch_that_draws_nothing():
    def setup(self):
        return box(box(key="card", width=20, height=10, background="#ffffff", transition="translate_x 1s linear"),
                   background="#000000")

    def update(self):
        if self.context.clock.time > 0.15:
            self.context.tree.find("card").set(translate_x=20)

    session = shows(setup=setup, update=update)
    pictures = [session.frame(time) for time in (0.0, 0.1)]
    assert [str(frame.composition) for frame in pictures] == ["source tree"] * 2
    # Nothing was described again, so the second frame is the first one's picture.
    assert pictures[0].surfaces["tree"] is pictures[1].surfaces["tree"]
    # Set in the step at 0.2, it moves from the frame shown then, in the run a still is taken by too.
    still = shows(setup=setup, update=update).render(0.7)
    for time in (0.2, 0.7):
        frame = session.frame(time)
    assert frame.render("cpu") == still
    assert [still.pixel(x, 5)[0] for x in (5, 15, 25, 35)] == [0, 255, 255, 0]


def test_a_sketch_that_draws_nothing_shows_its_tree_while_it_holds_a_description_and_the_canvas_otherwise():
    def update(self):
        time = self.context.clock.time
        if time > 0.15:
            self.context.tree.render(box(background="#00ff00"))
        if time < 0.35:
            self.context.canvas.clear("#ff0000")

    session = shows(update=update)
    assert [str(session.frame(time).composition) for time in (0.0, 0.1, 0.2, 0.3)] == [
        "source canvas", "source canvas", "source tree", "source tree"]
    # One that never asks for its tree has none made for it.
    session = shows(draw=lambda self: self.context.canvas.clear("#ff0000"))
    assert session.frame(0.0).render("cpu").pixel(5, 5) == (255, 0, 0, 255) and session.context._tree is None


def test_a_draw_that_returns_something_else_shows_that_whatever_the_tree_holds():
    described = lambda self: box(background="#00ff00")
    session = shows(setup=described, draw=lambda self: self.context.canvas.clear("#ff0000"))
    assert str(session.frame(0.0).composition) == "source canvas"
    session = shows(setup=described, draw=lambda self: stack(solid("#000000"), layer(self.context.tree, opacity=0.5)))
    assert session.frame(0.0).render("cpu").pixel(5, 5) == (0, 128, 0, 255)
    session = shows(setup=described, draw=lambda self: None)
    with pytest.warns(UserWarning, match="returned nothing.*holds context.tree"):
        session.frame(0.0)


def test_what_is_no_description_is_refused_naming_the_method_that_returned_it():
    for returned in (Tree(10, 10), [box()], "text", 0, False):
        with pytest.raises(TypeError, match=r"^Shows\.setup\(\) returns nothing, or a description of what the sketch shows, "
                                            r"one element such as box\(\.\.\.\), not "):
            shows(setup=lambda self: returned).start()
    for returned in ([box()], "text", 0):
        with pytest.raises(TypeError, match=r"^draw\(\) returns nothing .* or what it shows: a description, one element "
                                            r"such as box\(\.\.\.\), or a Graphics"):
            shows(draw=lambda self: returned).frame(0.0)


def test_a_description_that_is_refused_leaves_the_sketch_to_be_described_again():
    def draw(self):
        width = "bogus" if self.context.clock.frame_count == wrong else 20
        return box(box(key="card", width=width, height=10, background="#ffffff"), background="#000000")

    wrong = 1
    session = shows(draw=draw)
    session.frame(0.0)
    with pytest.raises(ValueError, match="'width'"):
        session.frame(0.1)
    wrong = None
    assert session.frame(0.2).render("cpu") == shows(draw=draw).frame(0.0).render("cpu")


def test_what_setup_described_is_let_go_once_another_description_is_shown_and_shown_again_until_then():
    class Held:
        """What a description may hold, which nothing else does."""

        def __call__(self, graphics, placed):
            graphics.clear("#ffffff")

    held = []

    def setup(self):
        step = Held()
        held.append(weakref.ref(step))
        return box(paint=step)

    session = shows(setup=setup)
    session.frame(0.0)
    with pytest.raises(ValueError, match="'width'"):
        session.context.tree.render(box(width="bogus"))
    assert session.context.tree.root is None
    assert session.frame(0.1).render("cpu").pixel(5, 5) == (255, 255, 255, 255)
    session.context.tree.render(box(background="#000000"))
    assert session.frame(0.2).render("cpu").pixel(5, 5) == (0, 0, 0, 255)
    gc.collect()
    assert held[0]() is None


def test_the_outermost_element_fills_the_frame_unless_it_says_how_large_it_is():
    def stands(element):
        session = shows(draw=lambda self: element)
        session.frame(0.0)
        return session.context.tree.bounds("all")

    assert stands(box("a", key="all", padding=4)) == (0, 0, 60, 40)
    # What it holds may be larger than the frame, and it is not.
    assert stands(box(box(width=200, height=300), key="all")) == (0, 0, 60, 40)
    assert stands(box(key="all", margin=5)) == (5, 5, 50, 30)
    assert stands(box(key="all", width=20, height="50%")) == (0, 0, 20, 20)
    assert stands(box(key="all", width=20, height=10, margin="auto")) == (20, 15, 20, 10)


def test_the_tree_of_a_sketch_is_as_large_as_the_sketch_becomes():
    draw = lambda self: box(box(key="card", flex_grow=1, background="#ffffff"), background="#000000", padding=5)
    session = shows(draw=draw)
    session.frame(0.0)
    tree = session.context.tree
    session.take_settings(session.sketch.replace(size=(80, 20)))
    assert session.context.tree is tree and tree.bounds("card") == (5, 5, 70, 10)
    assert session.frame(0.1).render("cpu") == shows((80, 20), draw=draw).frame(0.1).render("cpu")
    # A sketch begun again has a tree of its own, with nothing of the one before in it.
    session.restart()
    assert session.context.tree is not tree and session.context.tree.root is None


def test_a_description_is_drawn_live_with_what_stands_still_shown_from_textures(needs_device):
    def draw(self):
        cards = (row((box(background="#203040", width=10, height=10, border="1px solid #ffffff") for _ in range(16)),
                     gap=2)
                 for _ in range(12))
        return box(row(cards, flex_direction="column", gap=2),
                   box(width=20, height=20, background="#ff0000", translate_x=self.context.clock.time * 10),
                   background="#101820")

    session, still = shows((200, 200), draw=draw), shows((200, 200), draw=draw)
    for number in range(20):
        live = session.frame(number / 10).draw("live").image()
    assert session.context.tree.counts.textured > 0
    assert live.pixel(30, 160) == still.run_to(1.9).render("device").pixel(30, 160) == (255, 0, 0, 255)


def test_makers_in_a_stack_are_painted_at_the_clocks_time(needs_page_engine):
    @sketch(size=(40, 20))
    class Layers:
        def setup(self):
            self.left = Graphics(40, 20)
            self.page = page.Page(40, 20)

        def draw(self):
            self.left.clear()
            self.left.no_stroke()
            self.left.fill("#ff0000")
            self.left.rect(0, 0, 20, 20)
            self.page.render(page.div(width=20, height=20, margin_left=20, background="#0000ff",
                                      transition="opacity 1s linear", opacity=1 if self.context.clock.time else 0))
            return stack(solid("#000000"), layer(self.left, opacity=0.5), self.page)

    session = Session(Layers)
    session.frame(0.0)
    frame = session.frame(0.5)
    assert str(frame.composition).splitlines() == [
        "stack", "  solid #000000ff", "  layer opacity 0.5", "    source graphics", "  source page",
    ]
    image = frame.render("cpu")
    assert image.pixel(5, 5) == (128, 0, 0, 255)
    # The page's transition began at 0.5 when its tree changed, and is sampled there.
    assert image.pixel(30, 5) == (0, 0, 0, 255)
    assert session.frame(1.0).render("cpu").pixel(30, 5)[2] == 128


def test_a_still_is_reached_by_even_steps_whatever_came_before():
    def make():
        @sketch(size=(64, 64), fps=50, capture_at=0.33)
        class Falling:
            def setup(self):
                self.y, self.speed, self.steps = 0.0, 0.0, []

            def update(self):
                delta = self.context.clock.delta
                self.steps.append(round(delta, 6))
                self.speed += 100 * delta
                self.y += self.speed * delta

            def draw(self):
                canvas = self.context.canvas
                canvas.no_stroke()
                canvas.circle(32, self.y, 5)

        return Session(Falling)

    first, second = make(), make()
    still = first.render()
    assert first.instance.steps == [0.02] * 16
    assert first.time == pytest.approx(0.33)
    second.frame(0.0)
    assert second.render() == still
    with pytest.raises(ValueError, match="only runs forward"):
        first.run_to(0.1)


def test_a_run_of_frames_draws_each_once_from_the_time_it_begins_at():
    drawn = []

    @sketch(size=(20, 10), fps=10)
    class Counted:
        updates = 0

        def update(self):
            self.updates += 1

        def draw(self):
            clock = self.context.clock
            drawn.append((clock.frame_count, round(clock.time, 6), round(clock.delta, 6), self.updates))

    session = Session(Counted)
    assert [round(frame.time, 6) for frame in session.frames(3)] == [0.0, 0.1, 0.2]
    assert drawn == [(0, 0.0, 0.0, 0), (1, 0.1, 0.1, 1), (2, 0.2, 0.1, 2)]
    # One that begins later has the frames on the way to it behind it, as a still has.
    drawn.clear()
    assert [frame.index for frame in Session(Counted).frames(2, 0.2)] == [2, 3]
    assert drawn == [(0, 0.0, 0.0, 0), (1, 0.1, 0.1, 1), (2, 0.2, 0.1, 2), (3, 0.3, 0.1, 3)]


def cut(image, region, ratio):
    """What a whole still has where a region of it is."""
    left, top, right, bottom = edges(region, ratio)
    return [image.pixel(x, y) for y in range(top, bottom) for x in range(left, right)]


def edges(region, ratio):
    """The first column and row that a region covers any of, and those after the last."""
    x, y, width, height = (side * ratio for side in region)
    return *(math.floor(near + 1e-3) for near in (x, y)), *(math.ceil(far - 1e-3) for far in (x + width, y + height))


def every(image):
    return [image.pixel(x, y) for y in range(image.height) for x in range(image.width)]


# Lines, a gradient, a cast shadow and letters, none of which stands on whole pixels.
SHEET = lambda self: column(
    text("PART", classes="title", margin=(6.3, 0, 0, 7.7), box_shadow=Shadow(3, 2, 5, color="#203050"), background="#ffd060"),
    box(classes="ground", width=50.5, height=16, margin=(4.2, 0, 0, 11.1), background=linear_gradient("90deg", "#e03060", "#2060e0"),
        rotate=9, border="1.5px solid #101010"), width=90, height=60)
RIPPLE = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv + vec2<f32>(sin(uv.y * 40.0) * 0.02, 0.0)); }"


@pytest.mark.parametrize("target", ["cpu", "device"])
def test_a_region_of_a_still_has_the_pixels_of_the_whole_there(target, request):
    if target == "device":
        request.getfixturevalue("needs_device")
    drawings = {"elements": SHEET}
    if target == "device":
        drawings["shaded"] = lambda self: shader(RIPPLE, self.shown(SHEET(self)))
        drawings["blurred"] = lambda self: stack(solid("#f4efe6"), layer(self.shown(SHEET(self)), blur=2))
        drawings["fed back"] = lambda self: stack(solid("#000000"), previous(), layer(self.shown(SHEET(self)), opacity=0.2))

    def shown(self, element):
        self.context.tree.render(element)
        return self.context.tree

    for name, draw in drawings.items():
        sheet = sketch(size=(90, 60), fps=10, capture_at=0.3)(type("Sheet", (), {"draw": draw, "shown": shown}))
        for ratio in (1.0, 1.5, 2.0):
            whole = sigil.render(sheet, to=target, pixel_ratio=ratio)
            for region in ((10, 5, 40, 30), (3.3, 8.9, 61.7, 20.2), (0, 0, 90, 60), (70.5, 40.5, 19.5, 19.5)):
                part = sigil.render(sheet, to=target, pixel_ratio=ratio, region=region)
                left, top, right, bottom = edges(region, ratio)
                assert (part.width, part.height) == (right - left, bottom - top)
                off = [abs(one - other) for pair in zip(every(part), cut(whole, region, ratio), strict=True) for one, other in zip(*pair)]
                # A colour between two levels may be rounded to either.
                assert max(off) <= 1, (name, ratio, region)


def test_a_region_has_every_pixel_it_covers_any_of():
    @sketch(size=(60, 60))
    class Sheet:
        def draw(self):
            canvas = self.context.canvas
            canvas.clear("#ffffff")
            canvas.no_stroke()
            canvas.fill("#000000")
            canvas.rect(10.9, 10.9, 30, 30)

    still = sigil.render(Sheet, region=(10.9, 10.9, 30, 30))
    assert (still.width, still.height) == (31, 31)
    # Nine tenths of the last column and row are black, and one tenth of the first.
    assert still.pixel(30, 15)[0] < 40 and still.pixel(15, 30)[0] < 40 < 200 < still.pixel(0, 15)[0]
    framed = sketch(size=(200, 60))(type("Framed", (), {"draw": lambda self: box(
        classes="framed", width=100, height=20, margin=(4, 0, 0, 4), translate_x=self.moved, background="#e0b050", border="1px solid #000000")}))
    for moved, across in ((0.9, 101), (0, 100), (1 - 1e-7, 100), (1 + 1e-7, 100)):
        framed.moved = moved
        still = sigil.render(framed, region=".framed")
        # One that rounding puts a hair beyond a pixel has none more for it.
        assert (still.width, still.height) == (across, 20), moved
        assert still.pixel(across - 1, 10)[0] < 40, moved


def test_a_frame_too_large_to_be_drawn_says_at_which_scale(needs_device):
    @sketch(size=(1000, 500))
    def Room():
        return box(scene(cuboid(1, 1, 1), width=1000, height=500))

    blurred = sketch(size=(500, 1000))(type("Blurred", (), {"draw": lambda self: layer(solid("#ff0000"), blur=2)}))
    plain = sketch(size=(500, 1000))(type("Plain", (), {"draw": lambda self: self.context.canvas.rect(0, 0, 9, 9)}))
    for region in (None, (10, 10, 20, 20)):
        with pytest.raises(ValueError, match="scene of 1000 by 500 units .* a pixel_ratio up to 8.192 .* and 10 does not"):
            sigil.render(Room, pixel_ratio=10, region=region)
    with pytest.raises(ValueError, match="the whole frame, which the part is cut from, at 100 pixels a unit"):
        sigil.render(blurred, pixel_ratio=100, region=(10, 10, 20, 20))
    for region, what in ((None, "a frame"), ((0, 0, 400, 400), "a part of a frame")):
        with pytest.raises(ValueError, match=f"^{what} at 100 pixels a unit: a texture of"):
            sigil.render(plain, pixel_ratio=100, region=region, to="device")


def test_a_small_region_is_drawn_larger_than_the_whole_could_be(needs_device):
    sheet = sketch(size=(1000, 1000))(type("Sheet", (), {"draw": lambda self: self.context.canvas.no_stroke() or self.context.canvas.rect(500, 500, 1, 1)}))
    for target in ("cpu", "device"):
        still = sigil.render(sheet, to=target, pixel_ratio=100, region=(499, 499, 3, 3))
        assert (still.width, still.height) == (300, 300)
        assert still.pixel(150, 150)[3] == 255 and still.pixel(80, 150)[3] == 0, target


def test_a_region_is_where_the_box_of_an_element_is_by_a_selector():
    @sketch(size=(100, 60), fps=10)
    def Sheet():
        time = use_time()
        return box(box(classes="hidden mark", width=9, height=9, display="none"),
                   box(classes="mark", width=20, height=10, margin=(8, 0, 0, 5), background="#ff0000",
                       translate_x=computed(lambda: time() * 10)),
                   box(classes="wide", width=300, height=10, background="#0000ff"),
                   box(box(classes="cut", width=60, height=5), width=20, height=5, overflow="hidden"))

    for selector, size, corner in ((".mark", (20, 10), (255, 0, 0, 255)), (".wide", (100, 10), (0, 0, 255, 255)),
                                   ("text, .wide.wide", (100, 10), (0, 0, 255, 255))):
        still = sigil.render(Sheet, 2.0, region=selector)
        assert (still.width, still.height) == size
        assert still.pixel(0, 0) == still.pixel(size[0] - 1, size[1] - 1) == corner, selector
    # It is the box that is asked for, whatever cuts the element off.
    assert sigil.render(Sheet, 2.0, region=".cut").width == 60
    session = Session(Sheet)
    first = session.run_to(0.0)
    assert first.render(region=".mark").width == 20
    session.run_to(1.0)
    with pytest.raises(ValueError, match="one before it"):
        first.render(region=".mark")


def test_a_region_that_is_no_part_of_the_sketch_is_refused_with_the_size_it_has():
    ran = []
    plain = sketch(size=(100, 60))(type("Plain", (), {"draw": lambda self: ran.append(self)}))
    for region, words in (((90, 0, 20, 10), "outside the sketch; the sketch is 100 by 60 units"),
                          ((-1, 0, 20, 10), "outside the sketch; the sketch is 100 by 60 units"),
                          ((0, 0, 20, 0), "has no size: .* the sketch is 100 by 60 units"),
                          ((0, 0, float("inf"), 5), "'region'"), ("#mark", "an id"),
                          ("0,0,10,10", "'region' takes four numbers"), ("", "'region' takes four numbers")):
        with pytest.raises(ValueError, match=words):
            sigil.render(plain, region=region)
    for region in ((0, 0, 20), 20, (0, 0, "20", 10)):
        with pytest.raises(TypeError, match="'region' takes"):
            sigil.render(plain, region=region)
    assert ran == []
    with pytest.raises(ValueError, match="shows elements and nothing round them"):
        sigil.render(plain, region=".mark")
    sheet = sketch(size=(100, 60))(type("Sheet", (), {"draw": lambda self: box(classes="past", width=5, height=5, margin=(70, 0, 0, 0))}))
    for region, words in ((".mark", "none that it finds is in the sketch, which is 100 by 60 units"),
                          (".past", "none that it finds has a box within the sketch, which is 100 by 60 units")):
        with pytest.raises(ValueError, match=words):
            sigil.render(sheet, region=region)


def test_a_composition_that_needs_a_device_says_so_on_the_cpu():
    @sketch(size=(20, 20))
    class Blurred:
        def draw(self):
            self.context.canvas.rect(5, 5, 10, 10)
            return layer(self.context.canvas, blur=2).node

    frame = Session(Blurred).frame(0.0)
    assert frame.needs_device
    with pytest.raises(ValueError, match="only a graphics device draws"):
        frame.render("cpu")


def test_each_session_feeds_back_its_own_frames(needs_device):
    def make(color):
        @sketch(size=(40, 10), fps=10, capture_at=0.3)
        class Trail:
            def draw(self):
                canvas = self.context.canvas
                canvas.no_stroke()
                canvas.fill(color)
                canvas.rect(self.context.clock.time * 100, 0, 10, 10)
                return stack(solid("#000000"), previous(), canvas)

        return Session(Trail)

    red, blue = make("#ff0000"), make("#0000ff")
    # The two are stepped in turn, so each must find its own last frame.
    for moment in (0.0, 0.1, 0.2):
        red_frame, blue_frame = red.frame(moment), blue.frame(moment)
        red_image, blue_image = red_frame.render(), blue_frame.render()
    assert [red_image.pixel(x, 5) for x in (5, 15, 25, 35)] == [(255, 0, 0, 255)] * 3 + [(0, 0, 0, 255)]
    assert [blue_image.pixel(x, 5) for x in (5, 15, 25, 35)] == [(0, 0, 255, 255)] * 3 + [(0, 0, 0, 255)]
    # A still draws every frame on the way, so it has the trail too, at any scale.
    for scale in (None, 1.0, 1.5, 2.0):
        still = make("#ff0000").render(pixel_ratio=scale)
        assert [still.pixel(int(x * (scale or 1)), 5) for x in (5, 15, 25, 35)] == [(255, 0, 0, 255)] * 4


def test_a_still_has_the_history_of_a_composition_shown_inside_a_maker(needs_device):
    from sigil.elements import Tree, image

    def make(show):
        @sketch(size=(40, 40), fps=10, capture_at=0.3)
        class Within:
            def setup(self):
                self.dot = Graphics(40, 40)

            def draw(self):
                self.dot.clear()
                self.dot.no_stroke()
                self.dot.fill("#ff0000")
                self.dot.rect(self.context.clock.time * 100, 0, 10, 40)
                return show(self, stack(solid("#000000"), previous(), self.dot))

        return Session(Within)

    def on_the_canvas(sketch, trail):
        sketch.context.canvas.image(trail, 0, 0, 40, 40)

    def in_a_tree(sketch, trail):
        sketch.tree = getattr(sketch, "tree", None) or Tree(40, 40)
        sketch.tree.render(image(trail, width=40, height=40))
        return sketch.tree

    for show in (on_the_canvas, in_a_tree):
        session = make(show)
        assert session.frame(0.0).feeds_back
        still = make(show).render()
        assert [still.pixel(x, 20) for x in (5, 15, 25, 35)] == [(255, 0, 0, 255)] * 4
    assert not make(lambda sketch, trail: sketch.dot).frame(0.0).feeds_back


def test_a_frame_faded_into_the_next_arrives_at_the_colour_it_fades_toward(needs_device):
    def make(ground, ink, *toward, amount=0.05):
        @sketch(size=(20, 10), fps=10)
        class Fading:
            def draw(self):
                canvas = self.context.canvas
                if self.context.clock.frame_count == 0:
                    canvas.no_stroke()
                    canvas.fill(ink)
                    canvas.rect(0, 0, 10, 10)
                return stack(ground and solid(ground), previous().faded(amount, *toward), canvas)

        return Session(Fading)

    # From light to dark, from dark to light, and away to nothing.
    dark = make("#0c0e18", "#ffffff", "#0c0e18")
    assert dark.render(0.1).pixel(5, 5) == (243, 243, 243, 255)
    assert dark.render(12.0).pixel(5, 5) == (12, 14, 24, 255)
    assert make("#f4efe6", "#000000", "#f4efe6").render(12.0).pixel(5, 5) == (244, 239, 230, 255)
    clear = make(None, "#ffffff")
    assert clear.render(0.1).pixel(5, 5) == (255, 255, 255, 242)
    assert clear.render(12.0).pixel(5, 5) == (0, 0, 0, 0)
    # Nothing of the way is where it was, and all of it is there at once.
    assert make("#000000", "#ffffff", "#000000", amount=0).render(2.0).pixel(5, 5) == (255, 255, 255, 255)
    assert make("#000000", "#ffffff", "#123456", amount=1).render(0.1).pixel(5, 5) == (18, 52, 86, 255)
    with pytest.raises(ValueError, match="'amount'"):
        previous().faded(40)


def test_a_composition_shown_on_the_canvas_is_made_on_the_device_every_frame(needs_device):
    glow = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(frame.time, 0.0, 0.0, 1.0); }")

    @sketch(size=(40, 20), fps=4)
    class Lit:
        def draw(self):
            canvas = self.context.canvas
            canvas.clear("#000000")
            canvas.image(glow, 20, 0, 20, 20)

    session = Session(Lit)
    frame = session.run_to(0.5)
    assert frame.needs_device and sorted(frame.surfaces) == ["canvas", "composition"]
    image = frame.render()
    # The canvas is wiped every frame and names the composition the same way every frame.
    assert image.pixel(30, 10) == (128, 0, 0, 255) and image.pixel(10, 10) == (0, 0, 0, 255)
    assert session.frame(1.0).render().pixel(30, 10) == (255, 0, 0, 255)
    with pytest.raises(ValueError, match="only a graphics device draws"):
        frame.render("cpu")


@pytest.fixture
def thresholds(monkeypatch):
    """The collector's thresholds set to known ones, and no session of another test counted among those open."""
    gc.collect()
    before = gc.get_threshold()
    monkeypatch.setattr("sigil.session._fewer_collections", _FewerCollections())
    gc.set_threshold(700, 10, 5)
    # Read back, because a collector that has no use for the third reports its own.
    yield gc.get_threshold()
    gc.set_threshold(*before)


@sketch(size=(10, 10))
class Still:
    pass


def test_the_young_threshold_is_raised_from_start_to_finish(thresholds):
    session = Session(Still)
    assert gc.get_threshold() == thresholds
    session.start()
    assert gc.get_threshold()[0] > 10_000 and gc.get_threshold()[1:] == thresholds[1:]
    assert gc.isenabled()
    session.restart()
    assert gc.get_threshold()[0] > 10_000
    session.finish()
    assert gc.get_threshold() == thresholds
    session.finish()
    # A session finished runs again when a frame is asked of it.
    session.frame(0.0)
    assert gc.get_threshold()[0] > 10_000
    session.finish()
    assert gc.get_threshold() == thresholds


def test_the_young_threshold_is_put_back_when_the_last_of_several_sessions_ends(thresholds):
    first, second = Session(Still, start=True), Session(Still, start=True)
    raised = gc.get_threshold()
    first.finish()
    assert gc.get_threshold() == raised != thresholds
    # Dropped without a finish, it is let go of all the same.
    del second
    gc.collect()
    assert gc.get_threshold() == thresholds


def test_the_young_threshold_is_put_back_after_a_finish_that_fails(thresholds):
    @sketch(size=(10, 10))
    class Failing:
        def finish(self):
            raise RuntimeError("no end")

    session = Session(Failing, start=True)
    with pytest.raises(RuntimeError, match="no end"):
        session.finish()
    assert gc.get_threshold() == thresholds


def test_a_threshold_set_by_someone_else_is_left_as_it_is(thresholds):
    session = Session(Still, start=True)
    gc.set_threshold(1234)
    session.finish()
    assert gc.get_threshold()[0] == 1234
    # Higher than a session would set it, or off.
    for young in (10_000_000, 0):
        gc.set_threshold(young)
        session.start()
        assert gc.get_threshold()[0] == young
        session.finish()
        assert gc.get_threshold()[0] == young


def test_a_session_told_to_leaves_the_collector_alone(thresholds):
    session = Session(Still, start=True, fewer_collections=False)
    session.frame(0.0)
    assert gc.get_threshold() == thresholds
    session.finish()
    assert gc.get_threshold() == thresholds


def test_importing_the_package_leaves_the_collector_alone():
    code = "import gc; before = gc.get_threshold(); import sigil, sigil.session; assert gc.get_threshold() == before"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_only_what_runs_a_sketch_imports_the_session_and_no_module_imports_itself_back():
    import ast
    import pathlib

    package = pathlib.Path(sigil.__file__).parent
    modules = {}
    for file in package.rglob("*.py"):
        parts = file.relative_to(package.parent).with_suffix("").parts
        modules[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = file
    imports = {}
    for name, file in modules.items():
        within = name if file.name == "__init__.py" else name.rpartition(".")[0]
        found = set()
        # Every import counts, the ones inside functions too.
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                base = within.split(".")[: len(within.split(".")) - node.level + 1] if node.level else []
                target = ".".join(base + ([node.module] if node.module else []))
                for alias in node.names:
                    inner = f"{target}.{alias.name}"
                    found.add(inner if node.module is None or inner in modules else target)
            elif isinstance(node, ast.Import):
                found |= {alias.name for alias in node.names}
        # A package a module is in is imported before it, so it is no import of the module's.
        imports[name] = {found_name for found_name in found & modules.keys()
                         if found_name != name and not name.startswith(found_name + ".")}

    runners = {"sigil", "sigil._saving", "sigil.cli", "sigil.live", "sigil.plates", "sigil.sketchbook", "sigil.prompt",
               "sigil.testing"}
    importers = {name for name, found in imports.items() if "sigil.session" in found}
    assert {name for name in importers if not name.startswith("sigil.host.")} <= runners

    cycles = []
    for start in sorted(imports):
        reached, frontier = set(), set(imports[start])
        while frontier:
            module = frontier.pop()
            if module == start:
                cycles.append(start)
                break
            if module not in reached:
                reached.add(module)
                frontier |= imports[module]
    assert cycles == []
