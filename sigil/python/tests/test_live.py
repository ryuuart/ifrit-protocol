import inspect
import os
import textwrap
import time

import pytest

from sigil import Image, loader, sketch, use_frame, use_time
from sigil.compositor import previous, shader, solid, stack
from sigil.elements import Shadow, Tree, box, canvas, image, linear_gradient, text
from sigil.host.file import File
from sigil.live import CATCH_UP, Live, run
from sigil.masks import mask
from sigil.prompt import Prompt
from sigil.session import Session
from sigil.signals import signal
from sigil.sketch import as_sketch
from sigil.testing import mount

DOT = """
    from sigil import sketch
    INK = "#ff0000"
    @sketch(size=(20, 20))
    class Dot:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke(); canvas.fill(INK); canvas.rect(0, 0, 20, 20)
"""


def write(path, source, later=0):
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    # Files written within one tick of the clock would look unchanged.
    stamp = time.time() + later
    os.utime(path, (stamp, stamp))
    return path


def test_a_file_declares_its_sketch_as_a_class(tmp_path):
    sketch = loader.load(write(tmp_path / "form.py", DOT))
    assert sketch.settings.size == (20.0, 20.0) and sketch.name == "Dot"
    assert Session(sketch).render().pixel(10, 10) == (255, 0, 0, 255)
    with pytest.raises(LookupError, match="declares no sketch"):
        loader.load(write(tmp_path / "empty.py", "x = 1"))


def test_a_sketch_reads_its_neighbours_afresh(tmp_path):
    write(tmp_path / "palette_of_mine.py", "INK = '#ff0000'")
    path = write(tmp_path / "uses.py", """
        from sigil import sketch
        import palette_of_mine
        @sketch(size=(10, 10))
        class Dot:
            def draw(self):
                canvas = self.context.canvas
                canvas.no_stroke(); canvas.fill(palette_of_mine.INK); canvas.rect(0, 0, 10, 10)
    """)
    first = loader.load(path)
    assert Session(first).render().pixel(5, 5) == (255, 0, 0, 255)
    assert str(tmp_path / "palette_of_mine.py") in loader.files(first)
    write(tmp_path / "palette_of_mine.py", "INK = '#0000ff'", later=2)
    assert Session(loader.load(path)).render().pixel(5, 5) == (0, 0, 255, 255)


USES_A_FILE = """
    from sigil import sketch, use_frame
    from sigil.elements import box
    SEEN = []
    from beside_of_mine import WAY
"""


@pytest.mark.parametrize("declared", ["""
    @sketch(size=(10, 10))
    class Page:
        def draw(self): SEEN.append(WAY)
""", """
    @sketch(size=(10, 10))
    def page():
        use_frame(lambda frame: SEEN.append(WAY))
        return box()
"""], ids=["class", "function"])
@pytest.mark.parametrize("broken", ["WAY = 1 / 0", "WAY = = 3", "import other_of_mine", "import missing_of_mine"])
def test_a_file_beside_the_sketch_is_read_once_it_is_mended(tmp_path, declared, broken):
    beside, other = tmp_path / "beside_of_mine.py", write(tmp_path / "other_of_mine.py", "WAY = nowhere")
    write(beside, "WAY = 1")
    path = write(tmp_path / "page.py", textwrap.dedent(USES_A_FILE) + textwrap.dedent(declared))
    live = Live(path, target="cpu", report=lambda message: None)
    live.step(0.0)
    write(beside, broken, later=2)
    assert live.poll() and live.error is not None
    if "other" in broken:
        # What the file imports in turn is mended first, and is read by the sketch's own next read.
        write(other, "WAY = 2", later=4)
        assert live.poll() and "WAY" in live.error
    write(beside, "WAY = 3", later=6)
    assert live.poll() and live.error is None
    live.step(0.1)
    assert live.namespace["SEEN"][-1] == 3
    # So is it where what failed is the sketch's own file, after what it had imported or before.
    source = path.read_text(encoding="utf-8")
    for index, wrong in enumerate((source.replace("SEEN = []", "nowhere"), source + "\nnowhere\n")):
        write(path, wrong, later=8 + 4 * index)
        assert live.poll() and "nowhere" in live.error
        write(path, source, later=10 + 4 * index)
        assert live.poll() and live.error is None
        assert str(beside) in loader.files(live.session.sketch)
        write(beside, f"WAY = {4 + index}", later=10 + 4 * index)
        assert live.poll()
        live.step(0.1)
        assert live.namespace["SEEN"][-1] == 4 + index


COUNTER = """
    from sigil import sketch

    class Tally:
        def __init__(self):
            self.count = 0

        def add(self):
            self.count += {step}

    @sketch(size=(10, 10), time_step=0.1)
    class Counter:
        def setup(self):
            self.tally = Tally()
            self.setups = getattr(self, "setups", 0) + 1

        def update(self):
            self.tally.add()

        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke(); canvas.fill("{ink}"); canvas.rect(0, 0, 10, 10)

        def finish(self):
            FINISHED.append(self.tally.count)

    FINISHED = []
"""


def test_saving_keeps_the_running_data_and_gives_it_the_new_code(tmp_path):
    path = write(tmp_path / "counter.py", COUNTER.format(step=1, ink="#ff0000"))
    live = Live(path, target="cpu")
    live.step(0.0)
    live.step(0.2)
    instance = live.session.instance
    assert instance.tally.count == 2

    write(path, COUNTER.format(step=10, ink="#00ff00"), later=2)
    assert live.poll() and live.generation == 2
    image = live.step(0.2).image()
    # The same instance and the same tally, stepping by the new code; setup did not run again.
    assert live.session.instance is instance and instance.setups == 1
    assert instance.tally.count == 22
    assert image.pixel(5, 5) == (0, 255, 0, 255)
    # The helper's instance is still an instance of the class its file names now.
    assert isinstance(instance.tally, live.namespace["Tally"])
    assert live.playback.time == pytest.approx(0.4)

    # Only a restart finishes the instance and starts another from setup.
    finished = live.namespace["FINISHED"]
    live.restart()
    assert finished == [22] and live.session.instance is not instance
    assert live.session.instance.tally.count == 0 and live.playback.time == 0.0


def test_an_enumeration_that_names_the_same_members_is_the_one_the_running_data_holds(tmp_path):
    source = """
        from enum import Enum
        from sigil import sketch

        class Phase(Enum):
            {phases}

        @sketch(size=(10, 10))
        class Phases:
            def setup(self):
                self.phase = Phase.DAY

            def draw(self):
                self.context.canvas.clear("{ink}" if self.phase is Phase.DAY else "#000000")
    """
    path = write(tmp_path / "phases.py", source.format(phases="DAY = 1", ink="#ff0000"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    live.step(0.1)
    write(path, source.format(phases="DAY = 1", ink="#00ff00"), later=2)
    live.poll()
    assert live.step(0.1).image().pixel(5, 5) == (0, 255, 0, 255)
    write(path, source.format(phases="DAY, NIGHT = 1, 2", ink="#00ff00"), later=4)
    live.poll()
    assert live.step(0.1).image().pixel(5, 5) == (0, 0, 0, 255) and reports == []


def test_a_bad_edit_never_replaces_a_version_that_worked(tmp_path):
    path = write(tmp_path / "live.py", COUNTER.format(step=1, ink="#ff0000"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.5).image().pixel(5, 5) == (255, 0, 0, 255)
    instance = live.session.instance

    write(path, "class Counter:\n    def draw(self:", later=2)
    assert live.poll() and live.generation == 1
    assert "SyntaxError" in live.error and len(reports) == 1
    assert live.step(0.5).image().pixel(5, 5) == (255, 0, 0, 255)

    failing = COUNTER.format(step="1 / 0", ink="#00ff00")
    write(path, failing, later=4)
    assert live.poll() and live.generation == 2
    assert live.step(0.5) is None
    assert "ZeroDivisionError" in live.error and "live.py" in live.error
    assert live.image.pixel(5, 5) == (255, 0, 0, 255)
    # The code that worked runs on: the next frame steps and draws by it,
    # and the failure stays on show until a version that draws is saved.
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)
    assert live.session.instance is instance
    assert "ZeroDivisionError" in live.error and "ZeroDivisionError" in live.status()["error"]
    assert len(reports) == 2

    write(path, COUNTER.format(step=1, ink="#00ff00"), later=6)
    assert live.poll() and live.generation == 3 and live.error is None
    assert live.step(0.5).image().pixel(5, 5) == (0, 255, 0, 255)
    # The clock ran on through every version, at most a catch-up a frame.
    assert live.playback.time == pytest.approx(CATCH_UP * 4 + 0.1)


# -- a picture only where one shows something new ------------------------------------------

STILL_SHADE = "// frame.time is not read\nfn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(params.time); }"
TIMED_SHADE = "fn shade(uv: vec2<f32>) -> vec4<f32> { let now = frame; return vec4<f32>(fract(now.time)); }"


def made(body, frames=5):
    """Whether each of so many frames of a component has a picture."""
    with mount(body, size=(60, 40), fps=10) as page:
        return [True, *(page.advance() == 1 for _ in range(frames - 1))]


def _square(**declared):
    return box(width=10, height=10, background="#ff0000", **declared)


def _nested():
    inside = Tree(20, 20)
    inside.render(text("a"))
    return box(image(inside))


def _masked():
    red = Image.from_rgba8(2, 2, b"\xff\x00\x00\xff" * 4)
    fade = linear_gradient("to right", "black", "transparent")
    return box(image(mask(red, fade)), _square(mask_image=fade, mask_mode="luminance"), width=50)


@pytest.mark.parametrize("body", [
    lambda: box(text("a"), _square(box_shadow=Shadow(1, 1, 2, 0, "#000000")), canvas(lambda pen: pen.circle(5, 5, 3), height=9)),
    lambda: box(image(shader(STILL_SHADE, time=0.5), height=20)),
    lambda: box(_square(backdrop_filter="blur(2px)"), _square(filter="invert(1)"), background="#00ff00"),
    _nested, _masked,
    lambda: text("abc", color=solid("#ff0000")),
    lambda: box(text("abc", text_stroke=(1, shader(STILL_SHADE, time=0.5)))),
], ids=["what stands", "a shader that reads no time", "filters", "a tree in a tree", "masks", "a text coloured by a composition",
        "a text stroked with a shader"])
def test_nothing_is_painted_while_nothing_changes(body):
    assert made(body) == [True, False, False, False, False]


@pytest.mark.parametrize("body", [
    lambda: box(image(shader(TIMED_SHADE), height=20)),
    lambda: box(image(stack(solid("#ff0000"), previous().faded(0.1)), height=20)),
    lambda: box(canvas(lambda pen: pen.image(shader(TIMED_SHADE), 0, 0, 9, 9), height=20)),
    lambda: text("abc", color=shader(TIMED_SHADE)),
    lambda: _square(rotate=use_time()),
    lambda: box(paint=[lambda pen, placed: pen.circle(5, 5, 3)], height=9),
], ids=["a shader that reads the time", "the picture before", "such a shader in a drawing",
        "a text such a shader colours", "the time", "a step of its own"])
def test_what_goes_on_by_itself_is_painted_with_nothing_written(body):
    assert made(body) == [True] * 5


def test_a_text_coloured_by_a_composition_is_painted_as_its_words_or_its_colour_change():
    def page():
        words = text("abc", color=solid("#ff0000"))

        @use_frame
        def change(frame):
            if frame.time > 0.05:
                words.content = "abcd"
            if frame.time > 0.25:
                words.color = solid("#00ff00")
        return box(words)

    assert made(page, frames=6) == [True, True, False, True, False, False]


def test_a_transition_is_painted_until_it_is_over():
    def page():
        square = _square(transition="translate_x 250ms linear")

        @use_frame
        def move(frame):
            if frame.time > 0.05:
                square.translate_x = 30
        return box(square)

    # It sets out in the second frame, and is over by the fifth.
    assert made(page, frames=8) == [True] * 5 + [False] * 3


def test_a_frame_function_is_called_in_every_frame_and_a_picture_made_where_it_wrote_something_else():
    called = []

    def page():
        square, count = _square(), signal(0)

        @use_frame
        def move(frame):
            called.append(frame.time)
            square.translate_x = len(called) // 3
            count.set(len(called) // 3)
            square.border = "1px solid blue"
        return box(square, text(count))

    assert made(page, frames=7) == [True, False, True, False, False, True, False]
    assert len(called) == 7


def test_a_picture_is_made_where_one_is_asked_for_and_none_for_a_pointer_that_nothing_follows():
    live = Live(sketch=as_sketch(sketch(size=(60, 40), fps=10)(lambda: _square())), target="live")
    assert live.step(0.0) is not None and live.step(0.1) is None
    live.touch()
    assert live.step(0.1) is not None
    live.session.pointer(5, 5, True)
    live._dirty = True
    assert live.step(0.0) is None and live.step(0.1) is None


def test_a_sketch_that_is_a_class_is_painted_in_every_frame():
    class Page:
        def setup(self):
            return _square()

    live = Live(sketch=as_sketch(sketch(size=(60, 40), fps=10)(Page)), target="live")
    assert [live.step(0.1) is not None for _ in range(3)] == [True] * 3


DESCRIBED = """
    from sigil import sketch
    from sigil.elements import box

    @sketch(size=({side}, 10))
    class Described:
        def {method}(self):
            return box(box(key="card", width={width}, flex_grow=1,
                       background="{ink}"), background="#000000")
"""


def test_the_line_that_types_the_context_may_be_added_and_taken_out_while_a_sketch_runs(tmp_path):
    typed = DOT.replace("import sketch", "import Context, sketch").replace("class Dot:", "class Dot:\n        context: Context\n")
    assert typed.count("Context") == 2
    path = write(tmp_path / "dot.py", DOT)
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    live.step(0.0)
    instance = live.session.instance
    for later, (source, annotated) in enumerate([(typed, True), (DOT, False), (typed, True)], start=1):
        write(path, source.replace("#ff0000", f"#0000f{later}"), later=2 * later)
        assert live.poll(), reports
        assert live.step(0.1).image().pixel(5, 5) == (0, 0, 0xf0 + later, 255)
        assert live.session.instance is instance and instance.context is live.session.context
        assert ("context" in inspect.get_annotations(type(instance))) is annotated


def test_a_description_is_shown_live_and_follows_the_code_that_gives_it(tmp_path):
    def saved(later, **given):
        return write(tmp_path / "described.py", DESCRIBED.format(**{"side": 10, "width": 10, "ink": "#ff0000", **given}),
                     later=later)

    reports = []
    live = Live(saved(0, method="draw"), report=reports.append)
    assert live.step(0.0).image().pixel(5, 5) == (255, 0, 0, 255)
    tree = live.session.context.tree
    card = tree.find("card")
    saved(2, method="draw", side=20, width=20, ink="#00ff00")
    assert live.poll()
    image = live.step(0.1).image()
    assert (image.width, image.pixel(15, 5)) == (20, (0, 255, 0, 255)) and tree.find("card") is card

    # What setup described stands while the code is edited, and an edit that is refused does not take it away.
    live = Live(saved(4, method="setup"), report=reports.append)
    live.step(0.0)
    assert not reports
    saved(6, method="draw", width="'bogus'")
    assert live.poll() and live.step(0.1) is None and "'width'" in reports[-1]
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)


def test_a_live_clock_moves_at_most_a_catch_up_a_frame(tmp_path):
    live = Live(write(tmp_path / "counter.py", COUNTER.format(step=1, ink="#ff0000")), target="cpu")
    live.step(0.0)
    live.step(10.0)
    assert live.playback.time == CATCH_UP
    assert live.session.instance.tally.count == round(CATCH_UP / 0.1)


@pytest.mark.parametrize("fps, longest", [(1, 1.0), (4, CATCH_UP), (60, CATCH_UP)])
def test_a_sketch_of_few_frames_a_second_keeps_the_pace_of_its_clock(fps, longest):
    live = Live(sketch=as_sketch(sketch(size=(20, 20), fps=fps)(lambda: box())), target="cpu")
    live.step(0.0)
    live.step(1 / fps)
    assert live.playback.time == 1 / fps
    live.step(10.0)
    assert live.playback.time == 1 / fps + longest


def test_a_prompt_runs_between_frames_in_the_sketchs_own_names(tmp_path, capsys):
    path = write(tmp_path / "prompted.py", DOT)
    live = Live(path, target="cpu")
    lines = iter(['INK = "#0000ff"', "pause(); seek(3)", "self.context.clock.time", "1 / 0",
                  f"save({str(tmp_path / 'out.png')!r})"])

    def read(prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    prompt = Prompt(live, read=read)
    prompt.start()
    out = tmp_path / "latest.png"
    run(live, File(out), fps=200, prompt=prompt, until=lambda: prompt.closed)
    printed = capsys.readouterr()
    assert "3.0" in printed.out and "ZeroDivisionError" in printed.err
    from sigil import io

    assert io.image(tmp_path / "out.png").pixel(5, 5) == (0, 0, 255, 255)
    assert io.image(out).pixel(5, 5) == (0, 0, 255, 255)
    assert not live.playback.playing and live.playback.time == 3.0


class OnWindows:
    """What a file host asks of its system, answered as Windows does for the files in ``held``, by a clock that is set by hand."""

    name = "nt"
    fspath = staticmethod(os.fspath)

    def __init__(self, monkeypatch):
        from sigil.host import file

        self.held, self.now = set(), 0.0
        for name, value in (("os", self), ("time", self), ("open", self.open)):
            monkeypatch.setattr(file, name, value, raising=False)

    def monotonic(self):
        return self.now

    def open(self, path, mode):
        assert mode == "wb"
        if os.path.basename(path) in self.held:
            raise PermissionError(13, "Permission denied", path)
        return open(path, "wb")

    def replace(self, source, target):
        if not self.held.isdisjoint(map(os.path.basename, (source, target))):
            raise PermissionError(13, "Access is denied", source, 5, target)
        os.replace(source, target)


def plain(*color):
    from sigil.session import Drawn

    return Drawn(image=Image.from_rgba8(2, 2, bytes([*color, 255]) * 4))


@pytest.mark.parametrize("held", ["latest.png", "latest.png.partial"])
def test_a_picture_stays_while_another_program_has_a_file_of_it_open_until_the_newest_frame_can_take_its_place(tmp_path, monkeypatch, held):
    from sigil import io

    system, out = OnWindows(monkeypatch), tmp_path / "latest.png"
    host = File(out)
    host.show(plain(255, 0, 0), {})
    system.held = {held}
    for shade in (100, 200):
        host.show(plain(0, 0, shade), {})
        assert host.events() == [] and io.image(out).pixel(1, 1) == (255, 0, 0, 255)
    # No frame comes after, and the last one is put in its place all the same.
    system.held = set()
    assert host.events() == [] and io.image(out).pixel(1, 1) == (0, 0, 200, 255)
    assert os.listdir(tmp_path) == ["latest.png"]
    host.close()


def test_a_frame_that_waits_for_a_second_is_told_of_once_and_again_as_the_host_closes(tmp_path, monkeypatch, recwarn):
    from sigil import io

    system, out = OnWindows(monkeypatch), tmp_path / "latest.png"
    host = File(out)
    host.show(plain(0, 0, 200), {})
    system.held = {"latest.png"}
    host.show(plain(0, 100, 0), {})
    system.now = 0.9
    host.show(plain(0, 255, 0), {})
    assert not recwarn
    system.now = 1.0
    with pytest.warns(UserWarning, match=r"latest\.png shows no newer frame.*another program may have it open \(.*Access is denied.*tried again"):
        host.events()
    system.now = 5.0
    host.show(plain(0, 255, 0), {})
    host.events()
    assert not recwarn
    with pytest.warns(UserWarning, match=r"Access is denied.*The last frame is in .*latest\.png\.partial") as told:
        host.close()
    assert len(told) == 1
    assert io.image(out).pixel(1, 1) == (0, 0, 200, 255) and io.image(tmp_path / "latest.png.partial").pixel(1, 1) == (0, 255, 0, 255)

    # What could not even be written beside the picture is in no file, and nobody is sent to look for it in one.
    host = File(out)
    system.held = {"latest.png.partial"}
    host.show(plain(9, 9, 9), {})
    system.now = 9.0
    with pytest.warns(UserWarning, match="Permission denied.*The last frame was not kept") as told:
        host.close()
    assert len(told) == 1


def test_a_picture_that_may_not_be_written_over_is_an_error_where_an_open_file_is_no_reason_for_it(tmp_path, monkeypatch, recwarn):
    for held in ("latest.png", "latest.png.partial"):
        system = OnWindows(monkeypatch)
        system.name, system.held = "posix", {held}
        host = File(tmp_path / "latest.png")
        with pytest.raises(PermissionError):
            host.show(plain(255, 0, 0), {})
        # It was told, and is not told again as the host closes.
        host.close()
    assert not recwarn


@pytest.mark.parametrize("problem, tracebacks", [
    (ConnectionAbortedError, 0), (ConnectionResetError, 0), (BrokenPipeError, 0), (ZeroDivisionError, 3)])
def test_a_viewer_that_goes_before_its_answer_is_no_error_and_a_fault_of_the_preview_is_one(problem, tracebacks, capsys):
    import http.client
    import urllib.request

    from sigil.host.preview import Preview

    def refuse(self, code, *arguments):
        raise problem("the answer could not be sent")

    preview = Preview(0)
    try:
        preview._server.RequestHandlerClass.send_response = refuse
        # So that closing it waits for each request to be let go of.
        preview._server.daemon_threads = False
        for asked in ("", "frame?after=-1&pixels=none", "nowhere"):
            with pytest.raises((http.client.RemoteDisconnected, ConnectionError)):
                urllib.request.urlopen(preview.url + asked)
    finally:
        preview.close()
    assert capsys.readouterr().err.count("Traceback") == tracebacks


def test_a_preview_is_refused_a_port_that_another_listens_on():
    from sigil.host.preview import Preview

    first = Preview(0)
    try:
        with pytest.raises(OSError):
            Preview(first.port)
    finally:
        first.close()
    # A port is free again as soon as its preview has ended.
    Preview(first.port).close()


def test_the_preview_serves_a_frame_as_a_png_or_as_pixels_and_takes_input():
    import json
    import urllib.parse
    import urllib.request

    from sigil import Image, io
    from sigil.host.preview import Preview
    from sigil.session import Drawn

    image = Image.from_rgba8(4, 2, bytes([255, 0, 0, 255]) * 8)
    preview = Preview(0)
    try:
        preview.show(Drawn(image=image), {"name": "dot", "width": 4.0, "height": 2.0})
        with urllib.request.urlopen(preview.url + "frame?after=0&pixels=rgba8") as reply:
            pixels = reply.read()
            assert (reply.headers["X-Frame"], reply.headers["X-Width"], reply.headers["X-Height"]) == ("1", "4", "2")
            assert json.loads(urllib.parse.unquote(reply.headers["X-Status"]))["name"] == "dot"
        assert pixels == bytes([255, 0, 0, 255]) * 8
        with urllib.request.urlopen(preview.url + "frame?after=0") as reply:
            assert io.image(reply.read()).pixel(3, 1) == (255, 0, 0, 255)
        event = {"type": "key", "key": "a", "pressed": True}
        urllib.request.urlopen(urllib.request.Request(preview.url + "event", json.dumps(event).encode())).close()
        assert preview.events() == [event] and preview.events() == []
    finally:
        preview.close()


def test_a_frame_drawn_on_the_device_is_a_texture_until_its_pixels_are_asked_for(needs_device):
    from sigil import Graphics
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    def framed(color):
        canvas = Graphics(8, 8)
        canvas.clear(color)
        painter = Painter()
        composed = painter.composition(canvas)
        return ComposedFrame(8, 8, 0.0, 0, painter.surfaces, composed)

    red = framed("#ff0000").draw("device", 2.0)
    assert red.texture is not None and (red.width, red.height) == (16, 16)
    # A frame that is held is not drawn over by the one after it.
    blue = framed("#0000ff").draw("device", 2.0)
    assert red.image().pixel(8, 8) == (255, 0, 0, 255)
    assert blue.image().pixel(8, 8) == (0, 0, 255, 255)
    # The pixels are read back once.
    assert red.image() is red.image()
    # Drawn without a device a frame is its pixels and has no texture.
    plain = framed("#00ff00").draw("cpu")
    assert plain.texture is None and plain.image().pixel(4, 4) == (0, 255, 0, 255)


def test_the_preview_reads_a_frame_back_only_for_someone_who_asks_for_its_pixels():
    import threading
    import urllib.request

    from sigil import Image
    from sigil.host.preview import Preview

    class OnDevice:
        """A drawn frame that counts how often its pixels are read back."""

        texture = object()
        width, height = 4, 2

        def __init__(self):
            self.reads = 0

        def image(self):
            self.reads += 1
            return Image.from_rgba8(4, 2, bytes([0, 0, 255, 255]) * 8)

    preview = Preview(0)
    try:
        first = OnDevice()
        preview.show(first, {"name": "dot"})
        # A viewer that has the frame some other way is told its number and size, and nothing is read.
        with urllib.request.urlopen(preview.url + "frame?after=0&pixels=none") as reply:
            assert reply.read() == b""
            assert (reply.headers["X-Frame"], reply.headers["X-Width"], reply.headers["X-Height"]) == ("1", "4", "2")
        assert preview.events() == [] and first.reads == 0

        # The first to ask for pixels waits for the sketch's thread to read the frame that stands.
        pixels = []
        asker = threading.Thread(
            target=lambda: pixels.append(urllib.request.urlopen(preview.url + "frame?after=0&pixels=rgba8").read()))
        asker.start()
        while asker.is_alive():
            preview.events()
            asker.join(0.01)
        assert pixels == [bytes([0, 0, 255, 255]) * 8] and first.reads == 1

        # While someone is watching, a frame is read as it is shown.
        second = OnDevice()
        preview.show(second, {"name": "dot"})
        assert second.reads == 1
    finally:
        preview.close()


def test_the_preview_publishes_a_frame_while_another_is_being_encoded():
    import threading
    import urllib.request

    from sigil.host.preview import Preview

    encoding, finish = threading.Event(), threading.Event()

    class Slow:
        """Pixels whose encoding waits until it is let finish."""

        width, height = 1, 1

        def to_png(self):
            encoding.set()
            finish.wait(5.0)
            return b"png"

    class Drawn:
        texture = None
        width, height = 1, 1

        def image(self):
            return Slow()

    preview = Preview(0)
    try:
        preview.show(Drawn(), {"name": "dot"})
        bodies = []
        asker = threading.Thread(target=lambda: bodies.append(urllib.request.urlopen(preview.url + "frame?after=0").read()))
        asker.start()
        assert encoding.wait(5.0)
        shower = threading.Thread(target=preview.show, args=(Drawn(), {"name": "dot"}))
        shower.start()
        shower.join(2.0)
        published = not shower.is_alive()
        finish.set()
        asker.join(5.0)
        assert published and bodies == [b"png"]
    finally:
        finish.set()
        preview.close()


@pytest.mark.parametrize("shown, refused", [
    ("shader(LABOUR)", False),
    # What lies under a layer that the device refuses is drawn all the same.
    ("stack(shader(LABOUR), shader('fn shade(uv: vec2<f32>) -> vec4<f32> { return nonsense; }'))", True),
])
def test_a_sketch_heavier_than_the_device_keeps_up_with_goes_at_the_pace_of_the_device(tmp_path, needs_device, shown, refused):
    from sigil import _native
    from sigil.session import device

    # A frame is a million pixels of two thousand sines each, which is little to describe and long to draw.
    live = Live(write(tmp_path / "heavy.py", f"""
        from sigil import sketch
        from sigil.compositor import shader, stack
        LABOUR = '''
        fn shade(uv: vec2<f32>) -> vec4<f32> {{
            var sum = uv.x + frame.time;
            for (var step = 0.0; step < 2000.0; step += 1.0) {{ sum = sin(sum + uv.y + step); }}
            return vec4(vec3(abs(sum)), 1.0);
        }}'''
        @sketch(size=(1024, 1024), fps=1000)
        class Heavy:
            def draw(self):
                return {shown}
    """), target="device")

    def finish():
        # The pixels of a frame come once all that was handed over before it is done.
        assert device().render(_native.Node.solid("red"), {}, 1, 1).image() is not None

    live.step(0.001)
    assert (live.error is not None) == refused
    finish()
    begun = time.perf_counter()
    for _ in range(40):
        live.step(0.001)
    stepped = time.perf_counter()
    finish()
    # What was left to do is the last two frames and not all forty.
    assert time.perf_counter() - stepped < (stepped - begun) / 4


def test_the_preview_serves_a_frame_drawn_on_the_device_from_another_thread(tmp_path, needs_device):
    import threading
    import urllib.request

    from sigil.host.preview import Preview

    live = Live(write(tmp_path / "dot.py", DOT), target="device")
    preview = Preview(0)
    try:
        preview.show(live.step(0.0), live.status())
        replies = []

        def ask(form):
            with urllib.request.urlopen(preview.url + f"frame?after=0&pixels={form}") as reply:
                replies.append((reply.headers["X-Width"], reply.headers["X-Height"], reply.read()))

        for form in ("none", "rgba8"):
            asker = threading.Thread(target=ask, args=(form,))
            asker.start()
            while asker.is_alive():
                preview.events()
                asker.join(0.01)
        (width, height, nothing), (_, _, pixels) = replies
        assert nothing == b"" and len(pixels) == int(width) * int(height) * 4
        assert pixels[:4] == bytes(live.image.pixel(0, 0))
    finally:
        preview.close()


def test_a_frame_is_offered_through_syphon_as_the_texture_it_is(tmp_path, needs_device):
    from sigil.host.syphon import Syphon

    try:
        host = Syphon("sigil test")
    except RuntimeError as problem:
        pytest.skip(str(problem))
    live = Live(write(tmp_path / "dot.py", DOT), target="device")
    try:
        drawn = live.step(0.0)
        host.show(drawn, live.status())
        assert host.identity and host.events() == []
        # Nothing read the frame back to publish it.
        assert drawn._image is None
        # A frame drawn without the device has no texture to offer.
        plain = Live(write(tmp_path / "plain.py", DOT), target="cpu").step(0.0)
        with pytest.raises(RuntimeError, match="drawn without one"):
            host.show(plain, live.status())
    finally:
        host.close()


def test_a_sketch_is_declared_at_an_empty_prompt_as_a_file_declares_one(tmp_path):
    from sigil.prompt import vocabulary

    live = Live(target="cpu")
    live.namespace.update(vocabulary())
    lines = iter(["@sketch(size=(10, 10))", "class Made:", "    def setup(self):", "        self.ink = '#00ff00'",
                  "    def draw(self):", "        canvas = self.context.canvas",
                  "        canvas.no_stroke(); canvas.fill(self.ink); canvas.rect(0, 0, 10, 10)", "",
                  "self.ink = '#0000ff'"])

    def read(prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    prompt = Prompt(live, read=read)
    prompt.start()
    out = tmp_path / "latest.png"
    run(live, File(out), fps=200, prompt=prompt, until=lambda: prompt.closed)
    from sigil import io

    assert type(live.session.instance).__name__ == "Made" and live.session.settings.size == (10.0, 10.0)
    assert io.image(out).pixel(5, 5) == (0, 0, 255, 255)
    assert prompt.source().startswith("from sigil import sketch\n")


class Panic(BaseException):
    """What a panic in native code reaches Python as: an exception that does not derive from Exception."""


def test_a_failure_of_any_kind_but_a_request_to_stop_leaves_the_last_good_frame(tmp_path):
    path = write(tmp_path / "counter.py", COUNTER.format(step=1, ink="#ff0000"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)

    def panics():
        raise Panic("assertion failed in a native call")

    live.session.instance.draw = panics
    assert live.step(0.1) is None
    assert "Panic: assertion failed" in live.error and len(reports) == 1
    assert live.image.pixel(5, 5) == (255, 0, 0, 255)

    def stops():
        raise KeyboardInterrupt

    live.session.instance.draw = stops
    with pytest.raises(KeyboardInterrupt):
        live.step(0.1)

    # So too where the sketch is read, and where its input is handled.
    path = write(tmp_path / "counter.py", COUNTER.format(step=1, ink="#ff0000"))
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)
    write(path, "class Panic(BaseException):\n    pass\nraise Panic('assertion failed while reading')\n", later=1)
    live.poll()
    assert "Panic: assertion failed while reading" in live.error
    # The code that worked runs on.
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)
    write(path, "raise KeyboardInterrupt\n", later=2)
    with pytest.raises(KeyboardInterrupt):
        live.poll()

    class Host:
        closed = False

        def __init__(self, event):
            self.waiting = [event]

        def events(self):
            events, self.waiting = self.waiting, []
            return events

        def show(self, drawn, status):
            pass

    live = Live(write(tmp_path / "pressed.py", COUNTER.format(step=1, ink="#ff0000")), target="cpu",
                report=reports.append)
    live.session.key = lambda name, pressed=True: panics()
    frames = iter(range(3))
    run(live, Host({"type": "key", "key": "a"}), fps=1000, until=lambda: next(frames, None) is None)
    # The loop ran on past the failure, which was reported, and drew.
    assert reports[-1].startswith("handling input failed") and "Panic: assertion failed" in reports[-1]
    assert live.image.pixel(5, 5) == (255, 0, 0, 255)
    live.session.key = lambda name, pressed=True: stops()
    with pytest.raises(KeyboardInterrupt):
        run(live, Host({"type": "key", "key": "a"}), fps=1000, until=lambda: False)


def test_the_loop_keeps_its_pace_through_frames_that_end_late(tmp_path, monkeypatch):
    import sigil.live

    class Clock:
        """Seconds that pass only as the loop works and sleeps; every sleep overshoots by a millisecond."""

        def __init__(self):
            self.now = 0.0

        def perf_counter(self):
            return self.now

        def sleep(self, seconds):
            self.now += seconds + 0.001

    clock = Clock()
    monkeypatch.setattr(sigil.live, "time", clock)

    class Host:
        closed = False

        def __init__(self):
            self.shown = 0

        def events(self):
            return []

        def show(self, drawn, status):
            self.shown += 1
            clock.now += 0.002   # the frame takes two milliseconds to show

    live = Live(write(tmp_path / "dot.py", DOT), target="cpu")
    host = Host()
    run(live, host, fps=60, until=lambda: clock.now >= 1.0)
    assert host.shown >= 59

    # A frame far later than its period is followed by frames at the
    # pace again, not by frames drawn back to back to make up for it.
    clock.now, host.shown = 0.0, 0
    slow = iter([0.5])

    def show(drawn, status):
        host.shown += 1
        clock.now += next(slow, 0.002)

    host.show = show
    run(live, host, fps=60, until=lambda: clock.now >= 1.5)
    assert 59 <= host.shown <= 62


PAGE = """
    from sigil import on_cleanup, sketch, use_time
    from sigil.elements import box, canvas
    HISTORY = []
    @sketch(size=(20, 20))
    def page():
        time = use_time()
        name = "{name}"
        HISTORY.append(time.peek())
        on_cleanup(lambda: open({log!r}, "a", encoding="utf-8").write("{name} ended\\n"))
        def draw(pen):
            open({log!r}, "a", encoding="utf-8").write("{name} drew\\n")
            pen.no_stroke(); pen.fill("{ink}"); pen.rect(0, 0, 20, {height})
        return box(canvas(draw, height=20), background="#000000")
"""


def test_saving_a_function_runs_its_body_again_with_the_clock_going_on(tmp_path):
    log = tmp_path / "log"

    def page(name, ink, height="20"):
        return PAGE.format(name=name, ink=ink, height=height, log=str(log))

    path = write(tmp_path / "page.py", page("first", "#ff0000"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.0).image().pixel(5, 5) == (255, 0, 0, 255)
    live.step(0.2)
    write(path, page("second", "#00ff00"), later=2)
    assert live.poll() and live.generation == 2
    # The version before goes on until the new one has drawn, and ends then.
    assert log.read_text(encoding="utf-8").splitlines() == ["first drew"]
    assert live.step(0.2).image().pixel(5, 5) == (0, 255, 0, 255)
    assert log.read_text(encoding="utf-8").splitlines() == ["first drew", "second drew", "first ended"]
    # What stood at the top of the file is what it was, and not what the body wrote as it ran again.
    assert live.namespace["HISTORY"] == [0.0] and live.playback.time == pytest.approx(0.4)

    # A version that is replaced before it drew ends then, and the one that last drew once the next has.
    write(path, page("third", "#0000ff"), later=4)
    live.poll()
    write(path, page("fourth", "#ffffff"), later=6)
    live.poll()
    assert log.read_text(encoding="utf-8").splitlines()[3:] == ["third ended"]
    live.step(0.1)
    assert log.read_text(encoding="utf-8").splitlines()[4:] == ["fourth drew", "second ended"]
    live.restart()
    assert log.read_text(encoding="utf-8").splitlines()[6:] == ["fourth ended"]
    assert live.playback.time == 0.0 and live.namespace["HISTORY"] == [0.0]
    assert reports == []


@pytest.mark.parametrize("failing, said", [
    (lambda source: source.replace("def page():", "def page(:"), "SyntaxError"),
    (lambda source: source.replace("return box", "1 / 0; return box"), "ZeroDivisionError"),
    (lambda source: source.replace("return box", "return [box").replace('"#000000")', '"#000000")]'), "put it in one"),
    (lambda source: source.replace("HISTORY = []", "HISTORY = []; BAR = box()"), "at the top of the file"),
    (lambda source: source.replace("pen.no_stroke()", "1 / 0"), "ZeroDivisionError"),
], ids=["reading", "body", "return", "top", "drawing"])
def test_a_function_that_fails_leaves_the_version_before_it_running(tmp_path, failing, said):
    log = tmp_path / "log"
    source = PAGE.format(name="first", ink="#ff0000", height="20 if time() < 0.5 else 0", log=str(log))
    path = write(tmp_path / "page.py", source)
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    live.step(0.0)
    running = live.session
    write(path, failing(source.replace("first", "second")), later=2)
    live.poll()
    live.step(0.1)
    # What the new version asked to have closed is, and what draws goes on, on the same clock.
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255) and live.session is running
    assert "first ended" not in log.read_text(encoding="utf-8")
    assert said in live.error and said in reports[0] and len(reports) == 1
    # Of the lines the failure went through, the author's own are told.
    assert os.sep + os.path.join("sigil", "live.py") not in reports[0] and "signals" not in reports[0]
    assert ("second ended" in log.read_text(encoding="utf-8")) == (said in ("ZeroDivisionError", "put it in one"))
    live.step(0.2)
    live.step(0.2)
    assert live.image.pixel(5, 5) == (0, 0, 0, 255)

    write(path, source.replace("#ff0000", "#00ff00").replace(" if time() < 0.5 else 0", "").replace("#000000", "#000001"), later=4)
    live.poll()
    assert live.step(0.1).image().pixel(5, 5) == (0, 255, 0, 255)
    assert live.error is None and log.read_text(encoding="utf-8").splitlines()[-1] == "first ended"


def test_a_class_saved_as_a_function_and_a_function_as_a_class_take_each_others_place(tmp_path):
    path = write(tmp_path / "page.py", COUNTER.format(step=1, ink="#ff0000"))
    live = Live(path, target="cpu")
    live.step(0.1)
    finished = live.namespace["FINISHED"]
    write(path, PAGE.format(name="page", ink="#00ff00", height=20, log=str(tmp_path / "log")), later=2)
    live.poll()
    assert finished == []
    assert live.step(0.1).image().pixel(5, 5) == (0, 255, 0, 255) and finished == [1]
    write(path, COUNTER.format(step=1, ink="#0000ff"), later=4)
    live.poll()
    assert live.step(0.1).image().pixel(5, 5) == (0, 0, 255, 255)
    assert (tmp_path / "log").read_text(encoding="utf-8").endswith("page ended\n")


def test_a_cleanup_that_raises_at_a_save_is_reported_and_the_new_version_runs(tmp_path):
    source = PAGE.format(name="page", ink="#ff0000", height=20, log=str(tmp_path / "log"))
    path = write(tmp_path / "page.py", source.replace("lambda: open", "lambda: 1 / 0 and open"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    live.step(0.0)
    write(path, source.replace("#ff0000", "#00ff00").replace("#000000", "#111111"), later=2)
    live.poll()
    assert live.step(0.1).image().pixel(5, 5) == (0, 255, 0, 255)
    assert len(reports) == 1 and "ending the version before failed" in reports[0] and "ZeroDivisionError" in reports[0]
    assert live.step(0.1) is None and live.error is None


def test_a_function_declared_at_the_prompt_takes_over_and_one_that_fails_does_not():
    reports = []
    live = Live(target="cpu", report=reports.append)
    declared = """
        from sigil import sketch
        from sigil.elements import box
        @sketch(size=(10, 10))
        def page():
            return {}
    """
    exec(textwrap.dedent(declared.format("box(width=10, height=10, background='#ff0000')")), live.namespace)
    assert live.adopt()
    assert live.step(0.1).image().pixel(5, 5) == (255, 0, 0, 255)
    exec(textwrap.dedent(declared.format("1 / 0")), live.namespace)
    assert not live.adopt()
    live.step(0.1)
    assert live.image.pixel(5, 5) == (255, 0, 0, 255)
    assert "starting page failed" in live.error and len(reports) == 1


# -- drawn at the size it is shown ----------------------------------------------------------

def shown(page, **settings):
    """A function running live as it is watched, and the pixels a unit and the pixels across of each frame drawn of it."""
    live = Live(sketch=as_sketch(sketch(**{"size": (300, 200), "fps": 10, "pixel_ratio": 2, **settings})(page)))
    live.playback.playing = False
    made = []

    def step(delta=0.0):
        drawn = live.step(delta)
        if drawn is not None:
            made.append((live.status()["pixel_ratio"], drawn.width))
        return drawn

    return live, step, made


def test_a_frame_is_drawn_with_the_pixels_it_is_shown_with_and_never_with_more_than_the_sketchs_own():
    live, step, made = shown(lambda: box(_square()), size=(1440, 8190))
    # A sheet this tall is drawn at a small ratio alone here, so the size it has at its own is only reckoned.
    assert live._shown_ratio() == live.finest_pixel_ratio == live.status()["pixel_ratio"] == 2
    live.look(0.25)
    drawn = step()
    assert (made, drawn.height) == ([(0.25, 360)], 2048)
    for told, asked in [(1.5, 1.5), (2.0, 2.0), (7.0, 2.0), (1e-6, 256 / 8190), (None, 2.0)]:
        live.look(told)
        assert live._shown_ratio() == pytest.approx(asked), told
    assert live.status()["finest_pixel_ratio"] == 2


def test_a_view_has_the_frame_drawn_anew_once_and_runs_no_line_of_the_sketch_again():
    ran = []

    def page():
        ran.append("body")
        return box(_square())

    live, step, made = shown(page)
    assert step() is not None and step() is None
    for told, fresh in [(1.0, True), (1.0, False), (1.5, True), (5.0, True), (2.0, False), (9.0, False), (None, False)]:
        live.look(told)
        assert (step() is not None) is fresh and step() is None, told
    assert made == [(2, 600), (1, 300), (1.5, 450), (2, 600)]
    assert ran == ["body"] and live.playback.time == 0.0


def test_a_view_outlives_a_save_and_a_restart_and_holds_for_an_edited_pixel_ratio(tmp_path):
    source = """
        from sigil import sketch
        from sigil.elements import box
        @sketch(size=(300, 200), pixel_ratio={ratio})
        def page():
            return box(background="{ink}")
    """
    path = write(tmp_path / "page.py", source.format(ratio=2, ink="#ff0000"))
    live = Live(path)
    live.look(1.5)
    assert live.step(0.0).width == 450
    write(path, source.format(ratio=2, ink="#00ff00"), later=2)
    assert live.poll() and live.step(0.0).width == 450
    write(path, source.format(ratio=1, ink="#00ff00"), later=4)
    assert live.poll() and live.step(0.0).width == 300
    write(path, source.format(ratio=2, ink="#0000ff"), later=6)
    assert live.poll() and live.step(0.0).width == 450
    live.restart()
    image = live.step(0.0).image()
    assert (image.width, image.pixel(5, 5)) == (450, (0, 0, 255, 255))


def test_a_sheet_too_large_for_the_device_is_drawn_once_it_is_shown_smaller(needs_device):
    # So many pixels a side that no device has a texture of it, and the frame is refused with none made.
    live, step, made = shown(lambda: _square(), size=(300, 1e6), pixel_ratio=1)
    live._report = lambda message: None
    assert step() is None and step() is None and live.error is not None
    live.look(0.001)
    assert step() is not None and live.error is None
    assert made == [(0.001, 1)]


#: A sheet that a device draws only where it is shown small, since at its own size no texture is as tall.
TALL = """
    from sigil import sketch
    from sigil.elements import box, canvas
    from sigil.signals import each, signal
    @sketch(size=(10, 60000), pixel_ratio=2)
    def page():
        def row(name):
            {row}
            return box(width=10, height=60000, background="{ink}")
        def drawing(painter):
            {drawing}
        return box(each(signal(["one"]), row), canvas(drawing, position="absolute", width=1, height=1))
"""


def tall(ink="#ff0000", row="pass", drawing="pass"):
    return TALL.format(ink=ink, row=row, drawing=drawing)


def ink_of(drawn):
    # So narrow a sheet covers only a part of its one pixel across.
    return drawn.image().pixel(0, 5)[:3]


def test_a_refused_view_is_said_until_the_sheet_is_shown_as_before(tmp_path, needs_device):
    reports = []
    live = Live(write(tmp_path / "page.py", tall()), report=reports.append)
    live.playback.playing = False
    live.look(0.01)
    assert live.step(0.0) is not None and live.error is None
    live.look(2.0)
    assert live.step(0.0) is None and "cannot be made" in live.error
    # The same view told again asks for nothing.
    live.look(2.0)
    assert not live._dirty
    live.look(0.01)
    assert live.step(0.0) is not None and live.error is None
    assert len(reports) == 1 and live.step(0.0) is None


def test_a_save_is_seen_though_the_sheet_is_shown_larger_than_it_can_be_drawn(tmp_path, needs_device):
    reports = []
    path = write(tmp_path / "page.py", tall())
    live = Live(path, report=reports.append)
    live.playback.playing = False
    live.look(0.01)
    live.step(0.0)
    live.look(2.0)
    assert live.step(0.0) is None
    write(path, tall("#00ff00"), later=2)
    assert live.poll()
    # It is drawn as large as the last picture was, and that it cannot be drawn larger is still said.
    drawn = live.step(0.0)
    assert ink_of(drawn) == (0, 255, 0)
    assert live.status()["pixel_ratio"] == 0.01 and "cannot be made" in live.error
    assert live.step(0.0) is None and live._outgoing is None
    live.look(0.02)
    assert ink_of(live.step(0.0)) == (0, 255, 0) and live.error is None
    assert not any("began anew" in each for each in reports)


@pytest.mark.parametrize("fails", ["row", "drawing"])
def test_a_version_that_fails_by_itself_is_put_back_whatever_the_view(tmp_path, needs_device, fails):
    path = write(tmp_path / "page.py", tall())
    live = Live(path, report=lambda message: None)
    live.playback.playing = False
    live.look(0.01)
    live.step(0.0)
    live.look(2.0)
    live.step(0.0)
    write(path, tall("#00ff00", **{fails: "raise ValueError('its own fault')"}), later=2)
    assert live.poll() and live.step(0.0) is None
    assert "its own fault" in live.error
    live.look(0.02)
    assert ink_of(live.step(0.0)) == (255, 0, 0)


def test_a_picture_that_cannot_be_drawn_whole_is_not_saved_smaller(tmp_path, needs_device):
    path = write(tmp_path / "page.py", tall())
    live = Live(path, report=lambda message: None)
    live.playback.playing = False
    live.look(0.01)
    live.step(0.0)
    write(path, tall("#00ff00"), later=2)
    assert live.poll() and live.whole() is None and "cannot be made" in live.error
    assert ink_of(live.step(0.0)) == (0, 255, 0) and live.error is None


#: Runs the script of a page with a browser that is no more than what the script asks of one, on whose screen of two
#: pixels to one of the page the sketch is a fifth of a pixel wide.
BROWSER = """
const [url] = process.argv.slice(2), found = {}, ask = fetch;
const element = () => ({style: {}, addEventListener() {}, getContext: () => ({clearRect() {}, drawImage() {}}),
  getBoundingClientRect: () => ({left: 0, top: 0, width: 0.1, height: 600})});
globalThis.document = {title: "", getElementById: name => found[name] ??= element()};
globalThis.devicePixelRatio = 2;
globalThis.addEventListener = () => {};
globalThis.createImageBitmap = async () => { console.log("a picture came"); process.exit(); };
globalThis.fetch = (path, options) => ask(new URL(path, url), options);
ask(url).then(reply => reply.text()).then(page => new Function(page.split("<script>")[1].split("</script>")[0])());
"""


def test_the_previews_page_tells_how_large_it_shows_a_sheet_that_has_no_picture_yet(tmp_path, needs_device):
    import shutil
    import subprocess

    from sigil.host.preview import Preview

    node = shutil.which("node")
    if node is None:
        pytest.skip("no node to run the page's script")
    browser = tmp_path / "browser.js"
    browser.write_text(BROWSER, encoding="utf-8")
    live = Live(write(tmp_path / "page.py", tall()), report=lambda message: None)
    preview = Preview(0)
    page = subprocess.Popen([node, str(browser), preview.url], stdout=subprocess.PIPE)
    try:
        ends = time.monotonic() + 10
        run(live, preview, until=lambda: page.poll() is not None or time.monotonic() > ends)
        page.kill()
        assert page.communicate()[0] == b"a picture came\n"
        assert live.status()["pixel_ratio"] == 0.02 and live.error is None
    finally:
        page.kill()
        preview.close()


def test_a_pixel_ratio_asked_for_by_name_stands_whatever_the_view():
    live = Live(sketch=as_sketch(sketch(size=(300, 200), pixel_ratio=2)(lambda: _square())), pixel_ratio=1.25)
    live.look(0.9)
    assert live.step(0.0).width == 375
    live.look(4.0)
    assert not live._dirty and live.finest_pixel_ratio == 1.25


def test_a_frame_drawn_for_a_view_is_the_one_drawn_afresh_for_it(needs_device):
    def page():
        return box(box(text("sheet", font_size=40), *(_square() for _ in range(6)), key="card", background="#204060"),
                   box(image(shader(STILL_SHADE, time=0.5), height=20)), background="#ffffff")

    live, step, _ = shown(page)
    # Enough frames that what stands is shown from textures of its own.
    for _ in range(6):
        live.touch()
        step()
    live.look(1.0)
    after = step().image()
    fresh, first, _ = shown(page)
    fresh.look(1.0)
    drawn = first().image()
    assert (after.width, after.height) == (drawn.width, drawn.height)
    assert max(abs(one - other) for one, other in zip(after.rgba8(), drawn.rgba8())) <= 1


def _trail():
    square = _square()

    @use_frame
    def move(frame):
        square.translate_x = 200 * frame.time

    return box(image(stack(previous().faded(0.9), canvas_of(square)), width=300, height=200))


def canvas_of(thing):
    tree = Tree(300, 200)
    tree.render(box(thing, width=300, height=200))
    return tree


def test_a_sketch_that_reads_the_frame_before_stays_at_its_own_size_and_keeps_its_trail(needs_device):
    def pictures(looks):
        live, step, made = shown(_trail)
        live.playback.playing = True
        images = []
        for told in looks:
            if told is not None:
                live.look(told)
            images.append(step(0.1).image().rgba8())
        return images, made

    unseen, plain = pictures([None] * 5)
    # It is told before the first frame, and as it runs.
    for looks in ([1.0, None, None, None, None], [None, None, 0.9, 1.0, 5.0]):
        images, made = pictures(looks)
        assert made == plain == [(2, 600)] * 5
        assert images[-1] == unseen[-1]
    assert len({*unseen}) == 5


def test_a_sketch_that_comes_to_read_the_frame_before_goes_to_its_own_size_and_back_as_it_stops(tmp_path, needs_device):
    source = """
        from sigil import sketch
        from sigil.compositor import previous, solid, stack
        from sigil.elements import box, image
        @sketch(size=(300, 200), pixel_ratio=2)
        def page():
            return box(image({shown}, width=300, height=200))
    """
    path = write(tmp_path / "page.py", source.format(shown='solid("#ff0000")'))
    live = Live(path)
    live.look(1.0)
    widths = [live.step(0.0).width]
    for later, now in enumerate(['stack(solid("#ff0000"), previous().faded(0.5))', 'solid("#00ff00")'], start=1):
        write(path, source.format(shown=now), later=2 * later)
        assert live.poll()
        live.step(0.0)
        widths.append(live.step(0.0).width)
    assert widths == [300, 600, 300]


def test_the_view_is_told_as_any_input_is_and_one_that_is_no_size_is_reported():
    reports = []
    live = Live(sketch=as_sketch(sketch(size=(300, 200), pixel_ratio=2)(lambda: _square())), report=reports.append)
    live.step(0.0)

    class Viewer:
        closed = False

        def __init__(self):
            self.waiting = [[{"type": "view", "pixel_ratio": 1.0}], [{"type": "view", "pixel_ratio": 1.0}],
                            [{"type": "view", "pixel_ratio": 0}]]
            self.widths = []

        def events(self):
            if len(self.waiting) == 1:
                self.closed = True
            return self.waiting.pop(0)

        def show(self, drawn, status):
            self.widths += [] if drawn is None else [(drawn.width, status["pixel_ratio"], status["finest_pixel_ratio"])]

    viewer = Viewer()
    live.playback.playing = False
    run(live, viewer, fps=1000)
    assert viewer.widths == [(300, 1.0, 2)]
    assert len(reports) == 1 and "a unit is shown with a number of pixels above 0, not 0" in reports[0]


def test_a_picture_saved_at_the_prompt_has_the_sketchs_own_size_however_small_it_is_shown(tmp_path):
    from sigil import io

    live, step, made = shown(lambda: _square())
    live.look(1.0)
    step()
    saved = Prompt(live).names()["save"](str(tmp_path / "frame.png"))
    assert io.image(saved).width == 600
    assert step().width == 300 and step() is None
