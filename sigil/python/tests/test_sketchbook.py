import os
import textwrap
import time

import pytest

from sigil import loader
from sigil.cli import main
from sigil.session import Session
from sigil.sketchbook import Sketchbook, class_name, create, declares_sketch, starter

DOT = """
    from sigil import sketch
    INK = "{ink}"
    @sketch(size=(20, 10))
    class Dot:
        def setup(self):
            self.made = getattr(self, "made", 0) + 1
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke(); canvas.fill(INK); canvas.rect(0, 0, 20, 10)
"""


def write(path, source, later=0):
    path.write_text(textwrap.dedent(source))
    # Files written within one tick of the clock would look unchanged.
    stamp = time.time() + later
    os.utime(path, (stamp, stamp))
    return path


def test_a_sketchbook_lists_the_files_of_its_folder_that_declare_a_sketch(tmp_path):
    write(tmp_path / "beta.py", DOT.format(ink="#ff0000"))
    write(tmp_path / "Alpha.py", "import sigil\n@sigil.sketch\nclass A:\n    pass\n")
    write(tmp_path / "helper.py", "INK = '#fff'  # a sketch reads this; @sketch is only mentioned\n")
    write(tmp_path / "_private.py", DOT.format(ink="#ff0000"))
    write(tmp_path / "notes.txt", "@sketch")
    book = Sketchbook(tmp_path)
    assert book.live is None and book.status()["path"] is None
    assert [os.path.basename(file) for file in book.sketches()] == ["Alpha.py", "beta.py"]
    # A file that starts declaring a sketch joins the list when it is saved.
    write(tmp_path / "helper.py", DOT.format(ink="#00ff00"), later=2)
    assert [os.path.basename(file) for file in book.sketches()] == ["Alpha.py", "beta.py", "helper.py"]
    assert declares_sketch("  @sketch(size=(1, 1))\nclass A: pass") and not declares_sketch("x = '@sketch'")


def test_a_sketchbook_runs_the_file_it_is_given_and_opens_another(tmp_path):
    red = write(tmp_path / "red.py", DOT.format(ink="#ff0000"))
    blue = write(tmp_path / "blue.py", DOT.format(ink="#0000ff"))
    book = Sketchbook(red, target="cpu")
    assert book.folder == str(tmp_path) and book.status()["path"] == str(red)
    image = book.turn(0.0)
    assert (image.width, image.height) == (20, 10) and image.pixel(5, 5) == (255, 0, 0, 255)
    first = book.live.session
    book.open(blue)
    assert first.instance is None, "the sketch that was running is finished"
    assert book.turn(0.0).pixel(5, 5) == (0, 0, 255, 255)
    status = book.status()
    assert (status["name"], status["width"], status["height"], status["opened"]) == ("Dot", 20.0, 10.0, 2)
    assert status["error"] is None and status["folder"] == str(tmp_path)


def test_a_saved_file_gives_the_running_sketch_its_code_through_the_sketchbook(tmp_path):
    path = write(tmp_path / "dot.py", DOT.format(ink="#ff0000"))
    book = Sketchbook(path, target="cpu")
    book.turn(0.0)
    instance = book.live.session.instance
    write(path, DOT.format(ink="#00ff00"), later=2)
    assert book.turn(0.1).pixel(5, 5) == (0, 255, 0, 255)
    assert book.live.session.instance is instance and instance.made == 1
    book.turn(0.0, [{"type": "command", "name": "restart"}])
    assert book.live.session.instance.made == 1 and book.live.session.instance is not instance


def test_a_file_that_cannot_run_is_waited_for(tmp_path):
    reports = []
    path = write(tmp_path / "broken.py", "from sigil import sketch\n@sketch\nclass Broken:\n    def draw(self:\n")
    book = Sketchbook(path, target="cpu", report=reports.append)
    assert book.live is None and "SyntaxError" in book.error and len(reports) == 1
    assert book.turn(0.016) is None and len(reports) == 1, "an unchanged file is not read again"
    status = book.status()
    assert status["name"] == "broken" and "SyntaxError" in status["error"] and not status["playing"]
    write(path, DOT.format(ink="#ff0000"), later=2)
    assert book.turn(0.016).pixel(5, 5) == (255, 0, 0, 255)
    assert book.error is None and book.status()["error"] is None


def test_a_file_that_is_not_there_yet_is_waited_for(tmp_path):
    path = tmp_path / "later.py"
    book = Sketchbook(path, target="cpu", report=lambda message: None)
    assert book.live is None and book.turn(0.016) is None
    write(path, DOT.format(ink="#ff0000"))
    assert book.turn(0.016).pixel(5, 5) == (255, 0, 0, 255)


def test_a_new_sketch_is_the_starter_under_a_free_name(tmp_path):
    book = Sketchbook(tmp_path, target="cpu")
    first = book.new()
    assert os.path.basename(first) == "sketch.py" and book.status()["path"] == first
    image = book.turn(0.0)
    assert (image.width, image.height) == (640, 360)
    assert os.path.basename(book.new()) == "sketch_2.py"
    named = book.new("falling leaves")
    assert os.path.basename(named) == "falling leaves.py" and book.live.session.sketch.name == "FallingLeaves"
    with pytest.raises(FileExistsError):
        book.new("sketch")
    assert book.status()["path"] == named, "a refused name leaves the open sketch running"
    assert [os.path.basename(file) for file in book.sketches()] == ["falling leaves.py", "sketch.py", "sketch_2.py"]


def test_the_starter_is_a_sketch_whatever_its_file_is_called(tmp_path):
    for stem, name in (("my-first", "MyFirst"), ("2d", "Sketch2d"), ("___", "Sketch"), ("cafe au lait", "CafeAuLait")):
        assert class_name(stem) == name
        path = create(tmp_path / stem)
        assert path.endswith(stem + ".py") and declares_sketch(starter(stem))
        session = Session(loader.load(path))
        session.pointer(10, 20)
        session.frame(0.0)
        session.frame(1.0)
        assert session.instance.x < 320 and session.instance.y < 180, "the circle follows the pointer"


def test_the_command_line_writes_a_starter_and_never_over_a_file(tmp_path, capsys):
    target = tmp_path / "study"
    assert main(["new", str(target)]) == 0
    assert capsys.readouterr().out.strip() == str(target) + ".py"
    assert main(["new", str(target)]) == 1
    assert "already there" in capsys.readouterr().err


def test_the_frame_on_screen_is_saved_under_the_first_free_number(tmp_path):
    book = Sketchbook(write(tmp_path / "dot.py", DOT.format(ink="#ff0000")), target="cpu")
    with pytest.raises(RuntimeError, match="no frame to save"):
        book.save()
    book.turn(0.0)
    assert os.path.basename(book.save()) == "Dot_0001.png"
    assert os.path.basename(book.save()) == "Dot_0002.png"
    chosen = book.save(tmp_path / "chosen.png")
    assert os.path.getsize(chosen) > 0


def test_the_frames_are_drawn_at_the_pixels_a_unit_the_host_shows_them_at(tmp_path):
    book = Sketchbook(write(tmp_path / "dot.py", DOT.format(ink="#ff0000")), target="cpu")
    assert book.turn(0.0).width == 20
    book.show_at(2.0)
    image = book.turn(0.0)
    assert image is not None and (image.width, image.height) == (40, 20), "a new scale draws without the clock moving"
    book.open(write(tmp_path / "other.py", DOT.format(ink="#0000ff")))
    assert book.turn(0.0).width == 40, "the scale holds for the next sketch opened"
