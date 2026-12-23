import gc
import subprocess
import sys

import pytest

import sigil
from sigil import Graphics, Session, page, sketch
from sigil.compositor import layer, previous, shader, solid, stack
from sigil.session import _FewerCollections


def test_the_lifecycle_runs_setup_then_an_update_a_step_and_a_draw_a_frame():
    calls = []

    @sketch(size=(100, 50), step=0.25)
    class Ordered:
        def setup(self):
            calls.append(("setup", self.context.size, self.context.clock.time))

        def update(self):
            clock = self.context.clock
            calls.append(("update", clock.time, clock.delta))

        def draw(self):
            clock = self.context.clock
            calls.append(("draw", clock.time, clock.frame, round(clock.alpha, 6)))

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


def test_a_sketch_is_a_class_whose_settings_are_checked():
    with pytest.raises(TypeError, match="sise is not a sketch setting"):
        sketch(sise=(1, 1))
    with pytest.raises(TypeError, match="background is not a sketch setting"):
        sketch(background="#000")
    with pytest.raises(TypeError, match="sketch\\(\\) goes over a class"):
        sketch(size=(10, 10))(lambda: None)
    with pytest.raises(TypeError, match=r"draw\(\) takes no argument but self"):
        @sketch(size=(10, 10))
        class Argued:
            def draw(self, pen):
                pass

    @sketch(size=(20, 10), fps=50)
    class Plain:
        pass

    settings = Session(Plain).settings
    assert settings.size == (20.0, 10.0) and settings.update_step == pytest.approx(0.02)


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
            if self.context.clock.frame == 0:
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
                canvas.circle(32, self.y, 10)

        return Session(Falling)

    first, second = make(), make()
    still = first.render()
    assert first.instance.steps == [0.02] * 16
    assert first.time == pytest.approx(0.33)
    second.frame(0.0)
    assert second.render() == still
    with pytest.raises(ValueError, match="only runs forward"):
        first.run_to(0.1)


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
        still = make("#ff0000").render(scale=scale)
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
                if self.context.clock.frame == 0:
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

    runners = {"sigil", "sigil.cli", "sigil.live", "sigil.plates", "sigil.sketchbook", "sigil.prompt"}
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
