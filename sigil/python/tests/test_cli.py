import textwrap

import pytest

import sigil
from sigil import cli, sketch
from sigil.session import Drawn
from sigil.video import Video

# Each frame is as red as the number of times the sketch was drawn before it, so one drawn twice shows.
COUNTS = """
    from sigil import sketch

    @sketch(size=(16, 12), fps=10)
    class Counts:
        def draw(self):
            clock = self.context.clock
            self.context.canvas.clear((clock.frame_count * 16 / 255, round(clock.time * 10) * 16 / 255, 0))
"""


@pytest.fixture
def written(tmp_path):
    """Writes a sketch file and answers its path."""
    def write(source, name="counts.py"):
        file = tmp_path / name
        file.write_text(textwrap.dedent(source))
        return str(file)

    return write


def test_a_run_of_frames_is_numbered_stills_of_which_none_is_drawn_twice(tmp_path, written, capsys):
    counts = written(COUNTS)
    for time, first in ((None, 0), ("0.2", 2)):
        out = tmp_path / f"from{first}.png"
        assert cli.main(["render", counts, "--frames", "3", "-o", str(out), *(["--time", time] if time else [])]) == 0
        stills = sorted(tmp_path.glob(f"from{first}_*.png"))
        assert [still.name for still in stills] == [f"from{first}_{number:04d}.png" for number in (1, 2, 3)]
        shown = [sigil.io.image(still).pixel(3, 3)[:2] for still in stills]
        assert shown == [(16 * index, 16 * index) for index in range(first, first + 3)]
    assert capsys.readouterr().out.splitlines()[0].endswith("from0_0003.png")


# Three frames, told apart by their red, over a frame that is bare on its right.
FILMED = """
    from sigil import sketch

    @sketch(size=(64, 48), fps=10, duration=0.3)
    class Filmed:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke()
            canvas.fill((self.context.clock.time * 10 * 100 / 255, 200 / 255, 40 / 255))
            canvas.rect(0, 0, 32, 48)
"""


def shown(path, side=5):
    """The pixel ``side`` units in of every frame of a video file, read back with the reading side."""
    film = Video(path)
    count = round(film.duration * film.fps)
    screen = sketch(size=(64, 48))(type("Screen", (), {"draw": lambda self: film.frame(self.at)}))
    pixels = []
    for index in range(count):
        screen.at = (index + 0.5) / film.fps
        pixels.append(sigil.render(screen).pixel(side, 20))
    return film, pixels


def close(pixels, expected):
    return len(pixels) == len(expected) and all(
        abs(one - other) <= 6 for pixel, wanted in zip(pixels, expected) for one, other in zip(pixel, wanted))


def test_a_sketch_is_rendered_to_a_video_frame_for_frame(tmp_path, written, capsys, monkeypatch, needs_device):
    # Its frames go to the file as the textures they are: none is read back.
    monkeypatch.setattr(Drawn, "image", lambda self: pytest.fail("a frame was read back from the device"))
    film, reached = written(FILMED), []
    assert cli.main(["render", film, "-o", str(tmp_path / "all.mp4")]) == 0
    sigil.render_video(film, tmp_path / "part.mp4", 0.1, frames=4, fps=20,
                       progress_callback=lambda *counts: reached.append(counts))
    assert cli.main(["render", film, "-o", str(tmp_path / "LATE.MP4"), "--time", "0.1", "--frames", "2"]) == 0
    monkeypatch.undo()
    # A file on a pipe is told of by its name, and nothing is said of the way there.
    told = capsys.readouterr()
    assert (told.out.splitlines(), told.err) == ([str(tmp_path / "all.mp4"), str(tmp_path / "LATE.MP4")], "")
    assert reached == [(1, 4), (2, 4), (3, 4), (4, 4)]
    opened, pixels = shown(tmp_path / "all.mp4")
    assert (opened.width, opened.height, opened.fps, len(pixels)) == (64, 48, 10, 3)
    assert close(pixels, [(0, 200, 40, 255), (100, 200, 40, 255), (200, 200, 40, 255)])
    opened, pixels = shown(tmp_path / "part.mp4")
    assert opened.fps == 20 and close(pixels, [(red, 200, 40, 255) for red in (100, 150, 200, 250)])
    assert close(shown(tmp_path / "LATE.MP4")[1], [(100, 200, 40, 255), (200, 200, 40, 255)])


def test_what_a_sketch_leaves_bare_is_clear_in_a_mov_and_black_in_an_mp4(tmp_path, written, needs_device):
    for name, bare in (("bare.mov", (0, 0, 0, 0)), ("bare.mp4", (0, 0, 0, 255))):
        sigil.render_video(written(FILMED), tmp_path / name)
        assert close(shown(tmp_path / name, 50)[1], [bare] * 3), name


def test_a_video_that_cannot_be_written_is_refused_before_the_sketch_runs(tmp_path, written, capsys, monkeypatch):
    runs = written("""
        from sigil import sketch

        @sketch(size=(33, 20), duration=2)
        class Runs:
            def setup(self):
                raise LookupError("the sketch ran")
    """)
    endless = written(FILMED.replace(", duration=0.3", ""), "endless.py")
    monkeypatch.setenv("PATH", str(tmp_path))
    for sketch_file, name, *flags, words in (
        (runs, "odd.mp4", "both sides are even: 33 by 20 pixels is not, and 34 by 20 is"),
        (runs, "fast.gif", "60/1 frames a second is more than 50"),
        (runs, "clip.webm", "ffmpeg could not be started: it is not installed"),
        (runs, "gone/clip.mov", "no video can be written at"),
        (runs, "none.mov", "--frames", "0", "'frames' is at least 1, not 0"),
        (endless, "endless.mp4", "does not say how long it runs"),
    ):
        assert cli.main(["render", sketch_file, "-o", str(tmp_path / name), *flags]) == 2, name
        told = capsys.readouterr().err
        assert words in told and told.startswith("sigil: ") and "ran" not in told.split(), name
    assert sorted(file.name for file in tmp_path.iterdir()) == ["counts.py", "endless.py"]


def test_a_terminal_is_told_how_far_a_video_has_come(tmp_path, written, capsys, monkeypatch, needs_device):
    monkeypatch.setattr("sys.stderr.isatty", lambda: True, raising=False)
    assert cli.main(["render", written(FILMED), "-o", str(tmp_path / "told.mp4")]) == 0
    assert capsys.readouterr().err == "\rframe 1 of 3\rframe 2 of 3\rframe 3 of 3\r\033[K"
