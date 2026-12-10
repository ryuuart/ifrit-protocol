import os
import textwrap
import time

import pytest

from sigil import loader
from sigil.host.file import File
from sigil.live import CATCH_UP, Live, run
from sigil.prompt import Prompt
from sigil.session import Session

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
    path.write_text(textwrap.dedent(source))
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


COUNTER = """
    from sigil import sketch

    class Tally:
        def __init__(self):
            self.count = 0

        def add(self):
            self.count += {step}

    @sketch(size=(10, 10), step=0.1)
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
    image = live.step(0.2)
    # The same instance and the same tally, stepping by the new code; setup did not run again.
    assert live.session.instance is instance and instance.setups == 1
    assert instance.tally.count == 22
    assert image.pixel(5, 5) == (0, 255, 0, 255)
    # The helper's instance is still an instance of the class its file names now.
    assert isinstance(instance.tally, live.namespace["Tally"])
    assert live.clock.time == pytest.approx(0.4)

    # Only a restart finishes the instance and starts another from setup.
    finished = live.namespace["FINISHED"]
    live.restart()
    assert finished == [22] and live.session.instance is not instance
    assert live.session.instance.tally.count == 0 and live.clock.time == 0.0


def test_a_bad_edit_never_replaces_a_version_that_worked(tmp_path):
    path = write(tmp_path / "live.py", COUNTER.format(step=1, ink="#ff0000"))
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.5).pixel(5, 5) == (255, 0, 0, 255)
    instance = live.session.instance

    write(path, "class Counter:\n    def draw(self:", later=2)
    assert live.poll() and live.generation == 1
    assert "SyntaxError" in live.error and len(reports) == 1
    assert live.step(0.5).pixel(5, 5) == (255, 0, 0, 255)

    failing = COUNTER.format(step="1 / 0", ink="#00ff00")
    write(path, failing, later=4)
    assert live.poll() and live.generation == 2
    assert live.step(0.5) is None
    assert "ZeroDivisionError" in live.error and "live.py" in live.error
    assert live.image.pixel(5, 5) == (255, 0, 0, 255)
    # The code that worked runs on: the next frame steps and draws by it,
    # and the failure stays on show until a version that draws is saved.
    assert live.step(0.1).pixel(5, 5) == (255, 0, 0, 255)
    assert live.session.instance is instance
    assert "ZeroDivisionError" in live.error and "ZeroDivisionError" in live.status()["error"]
    assert len(reports) == 2

    write(path, COUNTER.format(step=1, ink="#00ff00"), later=6)
    assert live.poll() and live.generation == 3 and live.error is None
    assert live.step(0.5).pixel(5, 5) == (0, 255, 0, 255)
    # The clock ran on through every version, at most a catch-up a frame.
    assert live.clock.time == pytest.approx(CATCH_UP * 4 + 0.1)


def test_a_live_clock_moves_at_most_a_catch_up_a_frame(tmp_path):
    live = Live(write(tmp_path / "counter.py", COUNTER.format(step=1, ink="#ff0000")), target="cpu")
    live.step(0.0)
    live.step(10.0)
    assert live.clock.time == CATCH_UP
    assert live.session.instance.tally.count == round(CATCH_UP / 0.1)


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
    assert not live.clock.playing and live.clock.time == 3.0


def test_the_preview_serves_a_frame_as_a_png_or_as_pixels_and_takes_input():
    import json
    import urllib.parse
    import urllib.request

    from sigil import Image, io
    from sigil.host.preview import Preview

    image = Image.from_rgba8(4, 2, bytes([255, 0, 0, 255]) * 8)
    preview = Preview(0)
    try:
        preview.show(image, {"name": "dot", "width": 4.0, "height": 2.0})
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
