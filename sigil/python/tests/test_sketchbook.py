import os
import textwrap

import pytest

import sigil
from sigil import cli, sketchbook
from sigil.host.file import File
from sigil.live import Live, run
from sigil.prompt import Prompt

SQUARE = """
    from sigil import sketch
    import tint_of_mine
    @sketch(size=(20, 20))
    class Square:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke(); canvas.fill(tint_of_mine.INK); canvas.rect(0, 0, 20, 20)
"""


@pytest.fixture
def book(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "book"))
    return tmp_path / "book"


def typing(*lines):
    lines = iter(lines)

    def read(prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    return read


def test_the_sketchbook_is_where_the_environment_says(tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "named"))
    assert sketchbook.directory() == str(tmp_path / "named")
    monkeypatch.delenv("SIGIL_SKETCHBOOK")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert sketchbook.directory() == str(tmp_path / "data" / "sigil" / "sketches")
    assert sketchbook.entries() == []


def test_a_saved_script_is_kept_with_its_neighbours_and_loads_by_name(tmp_path, book):
    (tmp_path / "tint_of_mine.py").write_text("INK = '#ff0000'", encoding="utf-8")
    script = tmp_path / "square.py"
    script.write_text(textwrap.dedent(SQUARE), encoding="utf-8")

    kept = sketchbook.save(script)
    assert kept == str(book / "square" / "square.py") == sketchbook.path("square")
    assert (book / "square" / "tint_of_mine.py").read_text(encoding="utf-8") == "INK = '#ff0000'"
    assert sigil.io.image(book / "square" / "square.png").pixel(10, 10) == (255, 0, 0, 255)
    entry, = sketchbook.entries()
    assert (entry.name, entry.path, entry.still) == ("square", kept, str(book / "square" / "square.png"))

    # The kept copy is its own sketch: it reads the neighbour kept beside it, by name from anywhere.
    (book / "square" / "tint_of_mine.py").write_text("INK = '#0000ff'  # a kept copy edited in place", encoding="utf-8")
    assert sigil.load("square").path == kept
    assert sigil.render("square").pixel(10, 10) == (0, 0, 255, 255)
    assert sketchbook.find(book / "square") == kept and sketchbook.name_of(kept) == "square"
    assert sketchbook.name_of(script) is None

    # A kept name is not written over unasked, and replacing leaves the rest of its folder alone.
    (book / "square" / "notes.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(FileExistsError, match="already kept"):
        sketchbook.save(script)
    sketchbook.save(script, replace=True)
    assert (book / "square" / "notes.txt").read_text(encoding="utf-8") == "mine"
    assert sigil.render("square").pixel(10, 10) == (255, 0, 0, 255)

    # What does not declare a sketch, or names none, is refused and nothing is written.
    (tmp_path / "plain.py").write_text("x = 1", encoding="utf-8")
    with pytest.raises(LookupError, match="declares no sketch"):
        sketchbook.save(tmp_path / "plain.py")
    with pytest.raises(ValueError, match="cannot name a sketch"):
        sketchbook.keep("../out", "x = 1")
    with pytest.raises(FileNotFoundError, match="kept: square"):
        sketchbook.find("absent")
    assert [entry.name for entry in sketchbook.entries()] == ["square"]


def test_a_new_sketch_and_text_kept_on_the_fly_run(book):
    kept = sketchbook.new("first-try", (100, 50))
    sketch = sigil.load("first-try")
    assert sketch.path == kept and sketch.name == "FirstTry" and sketch.settings.size == (100.0, 50.0)
    assert sigil.render("first-try").width == 100

    sketchbook.keep("typed", "import sigil\n@sigil.sketch(size=(8, 8))\nclass Typed:\n    pass\n")
    assert sigil.render("typed").width == 8
    # A sketch read from a file is saved as the value it was read into.
    assert sketchbook.save(sketch, "copy") == sketchbook.path("copy")
    assert [entry.name for entry in sketchbook.entries()] == ["copy", "first-try", "typed"]


def test_a_sketch_given_no_name_is_named_for_today_and_the_next_free_letter(book):
    import datetime

    day = datetime.date.today().strftime("%y%m%d")
    assert [sketchbook.new(), sketchbook.new()] == [
        sketchbook.path(f"sketch_{day}a"), sketchbook.path(f"sketch_{day}b")]
    assert sigil.load(f"sketch_{day}b").name == f"Sketch{day}b"


def test_a_kept_sketch_is_listed_with_the_first_line_of_its_docstring_unrun(book, capsys):
    sketchbook.keep("told", '"""A dot.\n\nAnd more."""\nimport sigil\n@sigil.sketch(size=(8, 8))\nclass Told:\n    pass\n')
    sketchbook.keep("mute", "import sigil\n@sigil.sketch(size=(8, 8))\nclass Mute:\n    pass\n")
    # Edited in place into something that no longer parses, a kept sketch is still listed.
    open(sketchbook.path("mute"), "w", encoding="utf-8").write("def broken(:\n")
    assert [(entry.name, entry.summary) for entry in sketchbook.entries()] == [("mute", ""), ("told", "A dot.")]
    assert cli.main(["list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split()[0] == "mute" and lines[1].startswith("told  ") and lines[1].endswith("  A dot.")


def test_a_sketch_that_cannot_draw_its_still_is_kept_without_one(book):
    kept = sketchbook.keep("broken", "import sigil\n@sigil.sketch(size=(8, 8))\nclass Broken:\n"
                                     "    def draw(self):\n        raise RuntimeError('no engine here')\n")
    assert os.path.isfile(kept) and sketchbook.entries()[0].still is None


def test_the_command_line_takes_kept_names(tmp_path, book, capsys):
    assert cli.main(["new", "one", "--size", "40x30"]) == 0
    assert cli.main(["new", "one"]) == 2
    assert cli.main(["new"]) == 0
    assert cli.main(["save", sketchbook.path("one"), "two"]) == 0
    assert cli.main(["list"]) == 0
    out = tmp_path / "one.png"
    assert cli.main(["render", "one", "-o", str(out)]) == 0
    assert cli.main(["render", "three"]) == 2
    printed = capsys.readouterr()
    assert sketchbook.path("one") in printed.out and sketchbook.path("two") in printed.out
    assert "already kept" in printed.err and "neither a file nor a sketch kept" in printed.err
    assert sigil.io.image(out).width == 40


def test_a_prompt_keeps_what_was_declared_and_opens_another(tmp_path, book):
    live = Live(target="cpu")
    live.namespace.update(__import__("sigil.prompt").prompt.vocabulary())
    prompt = Prompt(live, read=typing(
        "import sigil",
        'INK = color.parse("#00ff00") if False else "#00ff00"',
        "@sigil.sketch(size=(12, 12))",
        "class Made:",
        "    def draw(self):",
        "        canvas = self.context.canvas",
        "        canvas.no_stroke(); canvas.fill(INK); canvas.rect(0, 0, 12, math.ceil(11.5))",
        "",
        "seek(2)",
        "save_sketch('made')",
    ))
    prompt.start()
    run(live, File(tmp_path / "latest.png"), fps=200, prompt=prompt, until=lambda: prompt.closed)

    text = open(sketchbook.path("made"), encoding="utf-8").read()
    assert text.startswith("import math\nfrom sigil import color\n\n\nimport sigil\n")
    assert "class Made:" in text and "seek" not in text and "save_sketch" not in text
    assert sigil.render("made").pixel(6, 6) == (0, 255, 0, 255)

    # Opened by name, changed at the prompt and kept again under the same name with no name given.
    live = Live(sketchbook.find("made"), target="cpu")
    prompt = Prompt(live, read=typing('INK = "#0000ff"', "self.note = 1", "save_sketch()"))
    prompt.start()
    run(live, File(tmp_path / "latest.png"), fps=200, prompt=prompt, until=lambda: prompt.closed)
    assert open(sketchbook.path("made"), encoding="utf-8").read() == text + '\n\nINK = "#0000ff"\n'
    assert sigil.render("made").pixel(6, 6) == (0, 0, 255, 255)

    sketchbook.new("other", (30, 30))
    prompt = Prompt(live, read=typing("open_sketch('other')"))
    prompt.start()
    run(live, File(tmp_path / "latest.png"), fps=200, prompt=prompt, until=lambda: prompt.closed)
    assert live.path == sketchbook.path("other") and live.session.sketch.name == "Other"
    assert sigil.io.image(tmp_path / "latest.png").width == 30


def test_a_watch_started_by_another_program_stops_when_its_input_ends(book):
    import subprocess
    import sys

    sketchbook.new("held")
    watch = subprocess.Popen([sys.executable, "-m", "sigil", "watch", "held", "--port", "0", "--target", "cpu",
                              "--until-eof"], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert b"showing" in watch.stderr.readline()
    assert watch.poll() is None
    watch.stdin.close()
    assert watch.wait(timeout=20) == 0


def test_a_sketch_that_is_a_function_is_kept_from_what_declares_it(book, tmp_path, monkeypatch):
    (tmp_path / "page_of_mine.py").write_text(
        "from sigil import sketch\nfrom sigil.elements import box\n@sketch(size=(8, 8))\ndef page():\n"
        "    return box(background='#ff0000')\n", encoding="utf-8")
    monkeypatch.syspath_prepend(tmp_path)
    import page_of_mine

    assert sketchbook.save(page_of_mine.page) == sketchbook.path("page_of_mine")
    assert sigil.render("page_of_mine").pixel(5, 5) == (255, 0, 0, 255)
