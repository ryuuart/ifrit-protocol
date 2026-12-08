import os
import textwrap
import time

import pytest

from sigil import loader
from sigil.host.file import File
from sigil.live import Live, run
from sigil.prompt import Prompt
from sigil.session import Session

FORMS = {
    "a class": """
        from sigil import sketch
        @sketch(size=(20, 20))
        class Dot:
            def draw(self, pen):
                pen.no_stroke(); pen.fill("#ff0000"); pen.rect(0, 0, 20, 20)
    """,
    "a function": """
        from sigil import sketch
        @sketch(size=(20, 20))
        def dot(pen):
            pen.no_stroke(); pen.fill("#ff0000"); pen.rect(0, 0, 20, 20)
    """,
    "a page": """
        from sigil import page, compose
        @page(size=(20, 20), system_fonts=False)
        def sheet(ctx):
            return compose.div(width=20, height=20, background="#ff0000")
    """,
    "plain functions": """
        from sigil import configure
        configure(size=(20, 20))
        def draw(pen):
            pen.no_stroke(); pen.fill("#ff0000"); pen.rect(0, 0, 20, 20)
    """,
}


def write(path, source, later=0):
    path.write_text(textwrap.dedent(source))
    # Files written within one tick of the clock would look unchanged.
    stamp = time.time() + later
    os.utime(path, (stamp, stamp))
    return path


def test_every_way_of_writing_a_sketch_loads_to_the_same_frame(tmp_path, needs_page_engine):
    drawn = {}
    for name, source in FORMS.items():
        sketch = loader.load(write(tmp_path / "form.py", source))
        assert sketch.settings.size == (20.0, 20.0), name
        drawn[name] = Session(sketch).render().pixel(10, 10)
    assert drawn == dict.fromkeys(FORMS, (255, 0, 0, 255))
    with pytest.raises(LookupError, match="declares no sketch"):
        loader.load(write(tmp_path / "empty.py", "x = 1"))


def test_a_sketch_reads_its_neighbours_afresh(tmp_path):
    write(tmp_path / "palette_of_mine.py", "INK = '#ff0000'")
    path = write(tmp_path / "uses.py", """
        from sigil import sketch
        import palette_of_mine
        @sketch(size=(10, 10))
        def dot(pen):
            pen.no_stroke(); pen.fill(palette_of_mine.INK); pen.rect(0, 0, 10, 10)
    """)
    first = loader.load(path)
    assert Session(first).render().pixel(5, 5) == (255, 0, 0, 255)
    assert str(tmp_path / "palette_of_mine.py") in loader.files(first)
    write(tmp_path / "palette_of_mine.py", "INK = '#0000ff'", later=2)
    assert Session(loader.load(path)).render().pixel(5, 5) == (0, 0, 255, 255)


def test_a_bad_edit_never_replaces_a_version_that_worked(tmp_path):
    path = write(tmp_path / "live.py", FORMS["plain functions"])
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    assert live.step(0.5).pixel(10, 10) == (255, 0, 0, 255)

    write(path, "def draw(pen:", later=2)
    assert live.poll() and live.generation == 1
    assert "SyntaxError" in live.error and len(reports) == 1
    assert live.step(0.5).pixel(10, 10) == (255, 0, 0, 255)

    failing = textwrap.dedent(FORMS["plain functions"]).replace("#ff0000", "#00ff00") + "    1 / 0\n"
    write(path, failing, later=4)
    assert live.poll() and live.generation == 2
    assert live.step(0.5) is None
    assert "ZeroDivisionError" in live.error and "live.py" in live.error
    assert live.image.pixel(10, 10) == (255, 0, 0, 255)

    write(path, FORMS["plain functions"].replace("#ff0000", "#00ff00"), later=6)
    assert live.poll() and live.generation == 3 and live.error is None
    assert live.step(0.5).pixel(10, 10) == (0, 255, 0, 255)
    # The clock ran on through every version.
    assert live.clock.time == pytest.approx(2.0)


def test_a_prompt_runs_between_frames_in_the_sketchs_own_names(tmp_path, capsys):
    path = write(tmp_path / "prompted.py", """
        from sigil import configure
        configure(size=(10, 10))
        INK = "#ff0000"
        def draw(pen):
            pen.no_stroke(); pen.fill(INK); pen.rect(0, 0, 10, 10)
    """)
    live = Live(path, target="cpu")
    lines = iter(['INK = "#0000ff"', "pause(); seek(3)", "ctx.time", "1 / 0",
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
