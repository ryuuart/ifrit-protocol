import argparse
import os
import re
import select
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import textwrap
import threading

import pytest
from PIL import Image as Pillow

import sigil
from sigil import _arguments, _extras, _leaving, _window, cli, sketch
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
        file.write_text(textwrap.dedent(source), encoding="utf-8")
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
    # A file on a pipe is told of by its name and what it came to, and nothing is said of the way there.
    told = capsys.readouterr()
    assert told.out.splitlines() == [str(tmp_path / "all.mp4"), str(tmp_path / "LATE.MP4")]
    sizes = [(tmp_path / name).stat().st_size for name in ("all.mp4", "LATE.MP4")]
    assert told.err == (f"64 by 48 pixels, 0.3 seconds, 3 frames at 10 a second, {sizes[0]} bytes\n"
                        f"64 by 48 pixels, 0.2 seconds, 2 frames at 10 a second, {sizes[1]} bytes\n")
    assert reached == [(1, 4), (2, 4), (3, 4), (4, 4)]
    opened, pixels = shown(tmp_path / "all.mp4")
    assert (opened.width, opened.height, opened.fps, len(pixels)) == (64, 48, 10, 3)
    assert close(pixels, [(0, 200, 40, 255), (100, 200, 40, 255), (200, 200, 40, 255)])
    opened, pixels = shown(tmp_path / "part.mp4")
    assert opened.fps == 20 and close(pixels, [(red, 200, 40, 255) for red in (100, 150, 200, 250)])
    assert close(shown(tmp_path / "LATE.MP4")[1], [(100, 200, 40, 255), (200, 200, 40, 255)])


def test_what_a_sketch_leaves_bare_is_clear_in_a_mov_and_a_webp_and_black_in_an_mp4(tmp_path, written, needs_device):
    for name, bare in (("bare.mov", (0, 0, 0, 0)), ("bare.mp4", (0, 0, 0, 255)), ("bare.webp", (0, 0, 0, 0))):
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
        (runs, "fast.gif", "--fps", "60", "60/1 frames a second is more than 50"),
        (runs, "clip.gif", "ffmpeg could not be started: it is not installed"),
        (runs, "large.mov", "--max-size", "2MB", "a .webp or a .gif, and not of a .mov"),
        (runs, "both.webp", "--width", "20", "--pixel-ratio", "2", "give one of them"),
        (runs, "still.png", "--width", "20", "--quality", "0.5", "--width and --quality can be said of a video or a clip, and"),
        (runs, "clip.webm", "ffmpeg could not be started: it is not installed"),
        (runs, "gone/clip.mov", "no video can be written at"),
        (runs, "none.mov", "--frames", "0", "'frames' is at least 1, not 0"),
        (runs, "none.webp", "--duration", "0", "'duration' takes more than 0 seconds"),
        (runs, "both.webp", "--duration", "1", "--frames", "30", "both say how long a video is: give one of them"),
        (runs, "still.png", "--duration", "1", "--duration can be said of a video or a clip, and"),
        (runs, "long.webp", "--duration", "30000", "--pixel-ratio", "20", "--max-size", "2MB", "GB that are free there"),
        (endless, "endless.mp4", "--duration 4 at the command line"),
    ):
        assert cli.main(["render", sketch_file, "-o", str(tmp_path / name), *flags]) == 2, name
        told = capsys.readouterr().err
        assert words in told and told.startswith("sigil: ") and "ran" not in told.split(), name
    assert sorted(file.name for file in tmp_path.iterdir()) == ["counts.py", "endless.py"]


def test_a_terminal_is_told_how_far_a_video_has_come(tmp_path, written, capsys, monkeypatch, needs_device):
    monkeypatch.setattr("sys.stderr.isatty", lambda: True, raising=False)
    assert cli.main(["render", written(FILMED), "-o", str(tmp_path / "told.mp4")]) == 0
    assert capsys.readouterr().err.startswith("\rframe 1 of 3\rframe 2 of 3\rframe 3 of 3\r\033[K64 by 48 pixels, ")
    # A clip that is to be small is made over and over, which takes the longer part.
    assert cli.main(["render", written(FILMED), "-o", str(tmp_path / "told.webp"), "--max-size", "20B"]) == 2
    assert capsys.readouterr().err.startswith("\rframe 1 of 3\rframe 2 of 3\rframe 3 of 3\r\033[Kmaking the clip"
                                              "\r\033[Kmaking it smaller, attempt 2\r\033[Kmaking it smaller, attempt 3")


def test_a_clip_shows_the_sketch_as_it_runs_and_no_more_of_it_than_it_needs(tmp_path, written, capsys, needs_device):
    # The sketch counts the times it was drawn, so one that skips what is not written shows.
    counts = written(COUNTS.replace("fps=10", "fps=60, duration=0.2").replace("clock.time * 10", "clock.time * 60"))
    for name in ("counts.webp", "counts.gif"):
        reached = []
        try:
            clip = sigil.render_video(counts, tmp_path / name, quality=1, progress_callback=lambda *told: reached.append(told))
        except RuntimeError as problem:
            pytest.skip(str(problem))
        assert (clip.fps, clip.frames, clip.duration, clip.width) == (30, 6, pytest.approx(0.2), 16), name
        assert reached == [(index, 6) for index in range(1, 7)]
        with Pillow.open(tmp_path / name) as opened:
            seen = []
            for index in range(opened.n_frames):
                opened.seek(index)
                seen.append(opened.convert("RGB").getpixel((3, 3))[:2])
        assert seen == [(32 * index, 32 * index) for index in range(6)], name
    # Told how many a second, it has as many, at a clock that goes at that rate.
    assert sigil.render_video(counts, tmp_path / "told.webp", fps=20).frames == 4


def test_a_video_is_as_wide_as_it_is_told(tmp_path, written, needs_device):
    odd = written(FILMED.replace("size=(64, 48)", "size=(102, 52)"))
    for name, height in (("wide.mp4", 24), ("wide.mov", 24), ("wide.webp", 24)):
        clip = sigil.render_video(odd, tmp_path / name, width=48)
        assert (clip.width, clip.height) == (48, height), name
    # What is drawn from the frames themselves comes out as high.
    assert sigil.video.save((sigil.render(odd) for _ in range(2)), tmp_path / "saved.webp", width=48).height == 24
    for side in range(100, 200):
        assert sigil.render_video(sketch(size=(side, 20), duration=0.05)(type("Plain", (), {"draw": lambda self: None})),
                                  tmp_path / "plain.webp", width=48).width == 48


# A square that goes right by its width in every frame, on a ground of three colours.
MOVES = """
    from sigil import sketch, use_time
    from sigil.elements import box, row
    from sigil.signals import computed

    @sketch(size=(1000, 60), fps=10, duration=0.4)
    def Moves():
        time = use_time()
        return row(box(width=400, background="#ff0000"),
                   box(classes="middle", width=300, background="#00ff00",
                       translate_x=computed(lambda: round(time() * 10) * 100)),
                   box(width=300, background="#0000ff"))
"""


def test_a_part_of_a_sketch_is_written_by_a_region(tmp_path, written, capsys, needs_device):
    moves, still = written(MOVES), tmp_path / "still.png"

    def rendered(*flags):
        assert cli.main(["render", moves, "-o", str(still), *flags]) == 0, flags
        capsys.readouterr()

    rendered("--region", "350,10,100,40", "--pixel-ratio", "2")
    opened = sigil.io.image(still)
    assert (opened.width, opened.height) == (200, 80)
    assert opened.pixel(99, 40) == (255, 0, 0, 255) and opened.pixel(100, 40) == (0, 255, 0, 255)
    rendered("--region", ".middle", "--time", "0.2")
    opened = sigil.io.image(still)
    assert (opened.width, opened.height, opened.pixel(0, 0)) == (300, 60, (0, 255, 0, 255))
    # Of several frames an element is found in the first, and the rest stay there.
    rendered("--region", ".middle", "--frames", "2")
    first, second = (sigil.io.image(tmp_path / f"still_000{number}.png") for number in (1, 2))
    assert (first.width, second.width) == (300, 300)
    assert first.pixel(50, 30) == (0, 255, 0, 255) != second.pixel(50, 30)
    numbers = "--region takes four numbers with commas between them, as in 0,0,100,50, or a selector"
    for region, words in (("950,0,100,60", "outside the sketch; the sketch is 1000 by 60 units"),
                          *((almost, numbers) for almost in ("1,2,3", "0 0 100 60", "0,0,100px,50px", "10%,10%,50%,50%", "1,2,3,", "(1,2,30,40)",
                                                             "100x60+20+0", "-.5 1 2 3", "[1,2,3,4]", "", " ")),
                          (".none", "none that it finds is in the sketch"), ("text > .none", "a combinator")):
        for name in ("no.png", "no.webp"):
            assert cli.main(["render", moves, "-o", str(tmp_path / name), f"--region={region}"]) == 2
            told = capsys.readouterr().err
            assert words in told and told.startswith("sigil: "), region
    assert cli.main(["render", moves, "--region", ".middle", "--transcript"]) == 2
    assert "--transcript prints the whole frame" in capsys.readouterr().err
    assert not list(tmp_path.glob("no*"))


def test_a_video_of_a_region_is_as_wide_as_is_said_of_the_region(tmp_path, written, needs_device):
    moves = written(MOVES)
    for name, said, size in (("usual.webp", {"region": (0, 0, 1000, 60)}, (640, 38)), ("small.webp", {"region": (0, 10, 500, 40)}, (500, 40)),
                             ("told.webp", {"region": (100, 10, 400, 50), "width": 200}, (200, 25)),
                             ("large.webp", {"region": (100, 10, 100, 50), "width": 1000}, (1000, 500)),
                             ("named.mov", {"region": ".middle", "width": 150}, (150, 30)),
                             ("odd.mp4", {"region": (0.5, 0, 101.3, 60), "width": 90}, (90, 52)),
                             # One pixel more of what is beside it where the coding takes an even number and it has an odd one.
                             ("after.mp4", {"region": (10, 3, 101, 31)}, (102, 32)), ("before.mp4", {"region": (899, 0, 101, 60)}, (102, 60)),
                             ("between.webp", {"region": (0.5, 0.5, 101, 31)}, (102, 32)), ("most.webp", {"region": (0.5, 0.5, 640, 31)}, (640, 32)),
                             ("ratio.mov", {"region": ".middle", "pixel_ratio": 2}, (600, 120))):
        clip = sigil.render_video(moves, tmp_path / name, **said)
        assert (clip.width, clip.height, clip.frames) == (*size, 4), name
    with pytest.raises(ValueError, match="both sides are even: 91 by .* a width of 90 "):
        sigil.render_video(moves, tmp_path / "odd.mp4", region=(0, 0, 101, 60), width=91)
    # The middle has gone from the left of where it was by as much in each frame, and the video has not gone with it.
    film = Video(tmp_path / "ratio.mov")
    screen = sketch(size=(600, 120))(type("Screen", (), {"draw": lambda self: film.frame(self.at)}))
    greens = []
    for index in range(4):
        screen.at = (index + 0.5) / film.fps
        shown = sigil.render(screen)
        greens.append([shown.pixel(x, 60)[1] > 200 for x in (100, 300, 500)])
    assert greens == [[True, True, True], [False, True, True], [False, False, True], [False, False, False]]


def test_a_clip_whose_shape_is_no_whole_number_of_rows_is_not_seen_through(tmp_path, needs_device):
    # Drawn 32 wide it is 24.5 high, so the row that its ground covers by half is left out.
    ground = sketch(size=(64, 49), fps=20, duration=1)(type("Ground", (), {
        "draw": lambda self: self.context.canvas.clear((0.2, round(self.context.clock.time * 20) / 40, 0.4))}))
    for said in ({"width": 32}, {"pixel_ratio": 0.5}):
        for name in ("ground.webp", "ground.gif"):
            try:
                clip = sigil.render_video(ground, tmp_path / name, **said)
            except RuntimeError as problem:
                pytest.skip(str(problem))
            assert (clip.width, clip.height) == (32, 24)
            with Pillow.open(tmp_path / name) as opened:
                for index in range(opened.n_frames):
                    opened.seek(index)
                    assert opened.convert("RGBA").getextrema()[3] == (255, 255), (name, said, index)


def test_a_clip_is_small_where_nothing_is_said(tmp_path, written, capsys, needs_device):
    wide = written(FILMED.replace("size=(64, 48)", "size=(1000, 60), pixel_ratio=2").replace(", duration=0.3", "")
                   .replace("self.context.clock.time * 10", "self.context.clock.time % 2"))
    # No wider than it is shown, and a few seconds of what does not say how long it runs.
    clip = sigil.render_video(wide, tmp_path / "small.webp")
    assert (clip.width, clip.height, clip.duration) == (640, 38, pytest.approx(4))
    # Said, it is as large as the sketch and as long as is said.
    clip = sigil.render_video(wide, tmp_path / "large.webp", pixel_ratio=2, duration=0.5)
    assert (clip.width, clip.frames) == (2000, 5)
    assert cli.main(["render", wide, "-o", str(tmp_path / "said.webp"), "--width", "700", "--duration", "0.2"]) == 0
    assert capsys.readouterr().err.startswith("700 by 42 pixels, 0.2 seconds, 2 frames at 10 a second, quality 0.75, ")
    # A video is the sketch as it is.
    assert sigil.render_video(wide, tmp_path / "whole.mov", duration=0.2).width == 2000


def test_what_a_clip_gave_up_for_its_size_is_said_beside_its_name(tmp_path, written, capsys, needs_device):
    out = tmp_path / "small.webp"
    assert cli.main(["render", written(FILMED), "-o", str(out), "--width", "32", "--max-size", "2KB"]) == 0
    told = capsys.readouterr()
    assert told.out.splitlines() == [str(out)] and out.stat().st_size <= 2000
    assert told.err == f"32 by 24 pixels, 0.3 seconds, 3 frames at 10 a second, quality 0.75, {out.stat().st_size} bytes\n"
    assert cli.main(["render", written(FILMED), "-o", str(out), "--max-size", "20B"]) == 2
    assert "the smallest it came to is" in capsys.readouterr().err


@pytest.fixture
def start():
    """Starts a program at the head of a session of its own, and ends all that is left of each once the test is over."""
    if os.name != "posix":
        pytest.skip("this system has no sessions of programs to start one in, and no wait on what one says")
    started = []

    def begin(command, **more):
        # Unbuffered, so that what one read left is there for the next.
        started.append(subprocess.Popen(command, start_new_session=True, bufsize=0, **more))
        return started[-1]

    yield begin
    for process in started:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            # Nothing of it is left. macOS says of one that is gone and not waited for that it may not be ended.
            pass
        process.wait()
        for pipe in (process.stdin, process.stdout):
            if pipe:
                pipe.close()


def program(path, script="exit 0"):
    """Writes a program that can be run and answers its path."""
    if os.name != "posix":
        pytest.skip("this system runs no file by the shell that its first line names")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def test_a_window_program_is_the_one_that_is_named_then_the_one_built_here_then_one_on_the_path(tmp_path, monkeypatch):
    monkeypatch.setattr(_window, "_SOURCE", str(tmp_path / "source"))
    monkeypatch.setenv("PATH", str(tmp_path / "path"))
    monkeypatch.delenv("SIGIL_WINDOW")
    assert _window.find() is None
    assert "put sigil-window on the PATH, or name it in SIGIL_WINDOW" in _window.how_to_get_one()
    on_the_path = program(tmp_path / "path" / "sigil-window")
    assert _window.find() == on_the_path
    built = program(tmp_path / "source" / "target" / "release" / "sigil-window")
    assert _window.find() == built
    assert f"run `cargo build --release --manifest-path \"{tmp_path / 'source' / 'Cargo.toml'}\"`" in _window.how_to_get_one()
    # One that is named is the only one looked for, by its path or by its name on the PATH.
    other = program(tmp_path / "path" / "other")
    for named in (other, "other"):
        monkeypatch.setenv("SIGIL_WINDOW", named)
        assert _window.find() == other
    monkeypatch.setenv("SIGIL_WINDOW", "")
    assert _window.find() is None
    monkeypatch.setenv("SIGIL_WINDOW", "gone")
    with pytest.raises(FileNotFoundError, match="SIGIL_WINDOW names 'gone', and no program that can be run is there"):
        _window.find()


@pytest.mark.skipif(not hasattr(os, "openpty"), reason="this system has no terminal to give a program")
def test_a_window_opens_for_who_types_the_command_at_a_terminal_and_for_nothing_else(tmp_path, written, start):
    # It says that it was read and ends there, so that whoever shows it is told apart by what it says.
    sketch_file = written("raise RuntimeError('shown here')")
    stand_in = program(tmp_path / "stand-in", """echo "window: $*" """)
    typed = [sys.executable, "-m", "sigil", "watch", sketch_file]
    line = " ".join(f"'{word}'" for word in typed)
    # A shell under the name of uv, which stays there while what it started runs, as uv does.
    uv = tmp_path / "uv"
    uv.symlink_to("/bin/sh")
    opened = f"window: {sketch_file} --python {sys.executable}"
    cases = {
        "typed": (typed, {}, opened),
        "typed after uv run": ([str(uv), "-c", f"{line}; exit"], {}, opened),
        "with what is said of the sketch": ([*typed, "--target", "cpu", "--pixel-ratio", "2", "--syphon", "--out", "a.png"], {},
                                            f"{opened} -- --out a.png --syphon --target cpu --pixel-ratio 2.0"),
        "with a name to publish it under": ([*typed, "--syphon", "mine"], {}, f"{opened} -- --syphon mine"),
        "asked for by a script": (["/bin/sh", "-c", f"{line} --window --duration 1; exit"], {}, f"{opened} -- --duration 1.0"),
        "in a script": (["/bin/sh", "-c", f"{line}; exit"], {}, None),
        "in a script under uv run": ([str(uv), "-c", f"/bin/sh -c \"{line}; exit\"; exit"], {}, None),
        "in a script, in a shell that uv started": (["/bin/sh", "-c", f"{line}; exit"], {"UV": "uv"}, None),
        "by a program that is typed": ([sys.executable, "-c", f"from sigil import cli; cli.main(['watch', {sketch_file!r}])"], {}, None),
        "from another machine": (typed, {"SSH_CONNECTION": "there", "DISPLAY": "", "WAYLAND_DISPLAY": ""}, None),
        "with errors to a file": (["/bin/sh", "-c", f"exec {line} 2>&1 | cat"], {}, None),
        "with no window": ([*typed, "--no-window"], {}, None),
        "in a browser": ([*typed, "--open"], {}, None),
        "at a port": ([*typed, "--port", "0"], {}, None),
        "for a while": ([*typed, "--duration", "1"], {}, None),
        "by another program": ([*typed, "--until-eof"], {}, None),
        "by the window": ([*typed, "--port", "8764", "--until-eof"], {}, None),
        "opened": ([*typed[:3], "open", sketch_file], {}, None),
    }
    running = {}
    environment = {name: value for name, value in os.environ.items() if name not in ("UV", "SSH_CONNECTION")}
    environment |= {"SIGIL_WINDOW": stand_in, "DISPLAY": ":0"}
    for name, (command, more, _) in cases.items():
        terminal, end = os.openpty()
        # At the head of a session it leads a job, as what a shell starts for a line that was typed does.
        running[name] = start(command, stdin=end, stdout=end, stderr=end, env=environment | more), terminal
        os.close(end)
    said_there = {}
    for name, (_, terminal) in running.items():
        told = b""
        try:
            while select.select([terminal], [], [], 30)[0] and (part := os.read(terminal, 4096)):
                told += part
        except OSError:
            # A terminal that nobody has any more ends so on Linux.
            pass
        # One that ends does so only once what it wrote is read or its terminal is gone, so all are read before any is judged.
        os.close(terminal)
        said_there[name] = told.decode().splitlines()
    for name, lines in said_there.items():
        running[name][0].wait(timeout=20)
        windows = [each for each in lines if each.startswith("window: ")]
        expected = cases[name][2]
        assert windows == ([] if expected is None else [expected]), (name, lines)
        assert any("shown here" in each for each in lines) == (expected is None), (name, lines)
        said = f"opening {sketch_file} in a window with {stand_in}; if none comes, --no-window serves it at an address for a browser"
        assert (said in lines) == (expected is not None), (name, lines)


def test_a_window_is_opened_by_itself_only_where_the_one_at_the_terminal_sees_it(monkeypatch):
    for name in ("DISPLAY", "WAYLAND_DISPLAY", "SSH_CONNECTION"):
        monkeypatch.delenv(name, raising=False)
    seen = {}
    for system in ("darwin", "linux"):
        monkeypatch.setattr(sys, "platform", system)
        seen[system] = [_window.has_a_display()]
        for name in ("SSH_CONNECTION", "WAYLAND_DISPLAY"):
            monkeypatch.setenv(name, "there")
            seen[system].append(_window.has_a_display())
            monkeypatch.delenv(name)
    assert seen == {"darwin": [True, False, True], "linux": [False, False, True]}


@pytest.fixture
def watched(written, capsys, monkeypatch):
    """Types ``watch`` on a sketch at a terminal, with a preview that is not one, and answers what was said."""
    import sigil.host.preview
    import sigil.live

    class Preview:
        url = "http://here/"
        closed = False

        def __init__(self, port):
            pass

        def close(self):
            pass

    monkeypatch.setattr(sigil.host.preview, "Preview", Preview)
    monkeypatch.setattr(sigil.live, "run", lambda *arguments, **more: None)
    monkeypatch.setattr(_window, "at_a_terminal", lambda: True)
    monkeypatch.setattr(_window, "has_a_display", lambda: True)
    counts = written(COUNTS)

    def watch(*flags, answers=0):
        monkeypatch.setattr(sys, "argv", ["sigil", "watch", counts, *flags])
        assert cli.main() == answers
        return capsys.readouterr().err.splitlines()

    return watch


ADDRESS = "showing Counts at http://here/"


def test_an_option_is_offered_only_by_the_command_it_acts_on(watched, written, capsys, monkeypatch):
    counts, opened = written(COUNTS), []
    monkeypatch.setattr("webbrowser.open", opened.append)
    for command, *refused in (("watch", "--size", "300x200"), ("open", "--size", "300x200"), ("open", "--open"), ("open", "--no-preview")):
        with pytest.raises(SystemExit) as ended:
            cli.main([command, counts, *refused])
        assert ended.value.code == 2 and f"unrecognized arguments: {' '.join(refused)}" in capsys.readouterr().err
    assert cli.main(["open", counts, "--target", "cpu"]) == 0 and opened == ["http://here/"]
    # A sketch that is read from a file has a size, and only one that is typed is told it.
    capsys.readouterr()
    assert cli.main(["repl", counts, "--size", "300x200"]) == 2
    assert capsys.readouterr().err == f"sigil: --size is of a sketch started at an empty prompt, and {counts} has a size of its own: give one of them\n"


def test_where_no_window_program_is_found_the_address_is_followed_by_how_to_get_one(watched, monkeypatch):
    monkeypatch.setattr(_window, "find", lambda: None)
    monkeypatch.delenv("SIGIL_WINDOW")
    address, advice = watched("--target", "cpu")
    assert address == ADDRESS
    assert advice.startswith("no window program was found, so open that address in a browser; to have a window, ")
    assert watched("--target", "cpu", "--no-window") == [ADDRESS]
    monkeypatch.setenv("SIGIL_WINDOW", "")
    assert watched("--target", "cpu") == [ADDRESS]
    monkeypatch.delenv("SIGIL_WINDOW")
    # One that is asked for and cannot be had is refused.
    assert watched("--window", answers=2)[0].startswith("sigil: no window program was found; to have a window, ")
    assert "--open and --port can be said only of the preview for a browser" in watched("--window", "--port", "80", "--open", answers=2)[0]
    monkeypatch.setattr(_window, "at_a_terminal", lambda: False)
    assert watched("--target", "cpu") == [ADDRESS]


@pytest.mark.parametrize("named, reason", [
    pytest.param("./no-program", "Exec format error",
                 marks=pytest.mark.skipif(os.name != "posix", reason="this system tells a program by its name, not by a mark on the file")),
    ("gone", "SIGIL_WINDOW names 'gone'")])
def test_a_window_program_that_cannot_be_run_leaves_the_sketch_at_its_address(watched, tmp_path, monkeypatch, named, reason):
    no_program = tmp_path / "no-program"
    no_program.write_bytes(b"\0")
    no_program.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SIGIL_WINDOW", named)
    *_, address, told = watched("--target", "cpu")
    assert address == ADDRESS
    assert told.startswith("no window could be opened, so open that address in a browser: ") and reason in told and named in told
    *_, refused = watched("--window", answers=2)
    assert refused.startswith("sigil: ") and reason in refused


def test_a_program_that_calls_the_command_for_a_window_goes_on_when_the_window_is_closed(written, tmp_path, monkeypatch):
    monkeypatch.setenv("SIGIL_WINDOW", program(tmp_path / "stand-in", "exit 3"))
    assert cli.main(["watch", written(COUNTS), "--window"]) == 3


def test_a_program_that_named_the_port_is_not_told_the_address(watched, monkeypatch):
    monkeypatch.setattr(_leaving, "with_input", threading.Event)
    assert watched("--target", "cpu", "--until-eof", "--port", "80") == []
    assert watched("--target", "cpu", "--until-eof", "--port", "0") == [ADDRESS]
    assert watched("--target", "cpu", "--port", "80") == [ADDRESS]


def test_a_number_that_cannot_serve_is_refused_by_the_option_it_was_given_to(written, tmp_path, capsys):
    counts, still = written(COUNTS), str(tmp_path / "still.png")
    for option, *values, meant in (("--fps", "0", "-3", "nan", "a number more than 0"), ("--pixel-ratio", "0", "x", "a number more than 0"),
                                   ("--time", "-1", "inf", "a number that is 0 or more")):
        for value in values:
            with pytest.raises(SystemExit) as ended:
                cli.main(["render", counts, "-o", still, option, value])
            assert ended.value.code == 2 and f"argument {option}: it takes {meant}, not '{value}'" in capsys.readouterr().err
    for frames in ("0", "-3"):
        assert cli.main(["render", counts, "-o", still, "--frames", frames]) == 2
        assert capsys.readouterr().err == f"sigil: 'frames' is at least 1, not {frames}\n"
    assert not os.path.exists(still)
    for port in ("65536", "-1", "http"):
        with pytest.raises(SystemExit):
            cli.main(["watch", counts, "--port", port])
        assert f"a port is a whole number from 0, for any that is free, to 65535, not '{port}'" in capsys.readouterr().err


def test_a_port_that_another_program_has_is_told_by_its_number(written, capsys):
    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
        assert cli.main(["watch", written(COUNTS), "--target", "cpu", "--port", str(port), "--duration", "0.1"]) == 2
    told = capsys.readouterr().err
    assert told.startswith(f"sigil: no preview can be served at port {port}: ") and "give another with --port" in told


def test_what_is_said_of_the_preview_is_refused_where_there_is_to_be_none(written, tmp_path, capsys):
    for idle in (["--open"], ["--port", "0"]):
        assert cli.main(["watch", written(COUNTS), "--no-preview", "--duration", "0.1", "--out", str(tmp_path / "latest.png"), *idle]) == 2
        assert f"--no-preview serves no address for a browser, and {idle[0]} can be said only of one" in capsys.readouterr().err


def test_a_transcript_takes_nothing_that_is_said_of_a_picture(written, tmp_path, capsys):
    counts = written(COUNTS)
    for said in (["-o", str(tmp_path / "still.png")], ["--frames", "3"], ["--pixel-ratio", "2"], ["--target", "cpu"],
                 ["--duration", "2"], ["--out", str(tmp_path / "clip.webp"), "--width", "8"]):
        assert cli.main(["render", counts, "--transcript", *said]) == 2, said
        told = capsys.readouterr()
        assert told.out == "" and "draws nothing, and " + " and ".join(
            {"-o": "--out"}.get(each, each) for each in said if each.startswith("-")) + " can be said only" in told.err
    # The frames a second of the sketch, and when, are of the frame that is printed.
    assert cli.main(["render", counts, "--transcript", "--time", "0.5", "--fps", "20"]) == 0
    assert "#a05000" in capsys.readouterr().out


def test_what_is_no_size_is_told_what_a_size_looks_like(capsys):
    for command in ("new", "repl"):
        for size in ("800", "800x", "x600", "800,600", "wide", "0x600", "800xnan", ""):
            with pytest.raises(SystemExit) as ended:
                cli.main([command, "--size", size])
            told = capsys.readouterr().err
            assert ended.value.code == 2 and f"argument --size: a size is WIDTHxHEIGHT, two numbers more than 0 with an x between them, as in 640x420, not '{size}'" in told
        assert _arguments.read([command, "--size", "800X450.5"]).size == (800, 450.5)


def test_a_package_that_is_not_installed_is_named_in_one_line_with_how_to_install_it(written, tmp_path, capsys, monkeypatch):
    counts = written(COUNTS)
    # What stands in the place of a module so refuses its import as one that is not there does.
    monkeypatch.setitem(sys.modules, "PIL", None)
    for has_pip, command in ((True, "pip install pillow"), (False, "uv pip install pillow")):
        monkeypatch.setattr(_extras, "find_spec", lambda name: has_pip or None)
        assert cli.main(["render", counts, "-o", str(tmp_path / "still.jpg")]) == 2
        assert capsys.readouterr().err == f"sigil: formats other than PNG are read and written by Pillow: install it with `{command}`\n"
    # An import that goes wrong in the package itself is no refusal, and is shown whole.
    monkeypatch.setitem(sys.modules, "sigil._machine", None)
    monkeypatch.delattr(sigil, "_machine", raising=False)
    with pytest.raises(ImportError, match="_machine"):
        cli.main(["info"])


def test_a_refusal_names_the_option_as_the_command_line_has_it(written, tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "book"))
    counts = written(COUNTS)
    assert cli.main(["new", "orbit"]) == cli.main(["save", counts, "counts"]) == 0
    for typed in (["new", "orbit"], ["save", counts, "counts"]):
        capsys.readouterr()
        assert cli.main(typed) == 2 and "--replace at the command line" in capsys.readouterr().err
        assert cli.main([*typed, "--replace"]) == 0
    blurred = written("""
        from sigil import sketch
        from sigil.compositor import layer

        @sketch(size=(16, 12))
        class Blurred:
            def draw(self):
                return layer(self.context.canvas, blur=2).node
    """, "blurred.py")
    assert cli.main(["render", blurred, "--target", "cpu", "-o", str(tmp_path / "blurred.png")]) == 2
    assert "which is --target device at the command line" in capsys.readouterr().err


def test_the_help_of_every_command_says_what_it_does_and_every_option_what_it_is(monkeypatch, capsys):
    built = []
    monkeypatch.setattr(argparse.ArgumentParser, "parse_args", lambda parser, arguments: built.append(parser) or argparse.Namespace(command=None))
    _arguments.read([])
    root, = built
    commands = next(action for action in root._actions if isinstance(action, argparse._SubParsersAction))
    assert "sigil COMMAND --help" in root.epilog and len(commands.choices) == len(commands._choices_actions) == 9
    for name, command in {"": root, **commands.choices}.items():
        # Text that is a format to argparse is no longer one here.
        assert command.description and "  sigil " in command.epilog and command.format_help(), name
        for action in command._actions:
            assert action.help or action is commands, f"{name} {action.option_strings or action.dest}"
            # What each choice means is said.
            assert all(f"{choice}: " in action.help or f"{choice}, when left out: " in action.help
                       for choice in action.choices or () if action is not commands), f"{name} {action.option_strings}"


def test_the_examples_of_the_help_work_as_they_are_printed(tmp_path, monkeypatch, capsys):
    def examples(*command):
        with pytest.raises(SystemExit):
            cli.main([*command, "--help"])
        # What an example is for stands two spaces and more behind it.
        return [shlex.split(re.split("  +", line.strip())[0])[1:]
                for line in capsys.readouterr().out.splitlines() if line.startswith("  sigil ")]

    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "book"))
    monkeypatch.chdir(tmp_path)
    assert cli.main(["new", "orbit"]) == 0
    shutil.copy(capsys.readouterr().out.strip(), "orbit.py")
    assert [line[0] for line in examples()] == ["info", "new", "watch"]
    for command in ("render", "watch", "open", "repl", "new", "save", "list", "plates", "info"):
        lines = examples(command)
        # Those of each command begin with nothing kept.
        shutil.rmtree(tmp_path / "book", ignore_errors=True)
        assert command in [line[0] for line in lines]
        for line in lines:
            options = _arguments.read(line)
            # A video is long to write, and what is shown stays until it is closed.
            if options.command not in ("watch", "open", "repl") and not getattr(options, "duration", None) and not getattr(options, "max_size", None):
                assert cli.main(line) == 0, line
                capsys.readouterr()
    assert {"orbit.png", "part.png", "plates", "stills"} <= set(os.listdir())


def test_a_sketch_written_after_syphon_is_not_taken_for_a_name(written, tmp_path, capsys, monkeypatch):
    counts = written(COUNTS)
    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "book"))
    assert cli.main(["save", counts, "orbit"]) == 0
    for typed, taken in ((("watch", "--syphon", counts), counts), (("watch", "--syphon", "orbit"), "orbit"), (("open", "--syphon", counts), counts),
                         (("repl", "--syphon", counts), counts), (("repl", "--syphon", "orbit"), "orbit"), (("repl", "--syphon", "gone.py"), "gone.py"),
                         (("watch", "orbit", "--syphon", counts), counts)):
        with pytest.raises(SystemExit) as ended:
            cli.main([*typed])
        told = capsys.readouterr().err
        assert ended.value.code == 2, typed
        assert f"'{taken}' is a sketch: write the sketch first, as in `sigil {typed[0]} {taken} --syphon`" in told, typed
    for typed in (("watch",), ("watch", "--syphon", "mine"), ("open",)):
        with pytest.raises(SystemExit) as ended:
            cli.main([*typed])
        assert ended.value.code == 2 and "the following arguments are required: SKETCH" in capsys.readouterr().err
    # A name is one still, that of a kept sketch among them where another is published.
    for typed, sketch_there in ((("repl", "--syphon", "mine"), None), (("watch", counts, "--syphon", "orbit"), counts), (("repl", "--syphon"), None)):
        assert _arguments.read([*typed]).sketch == sketch_there


@pytest.mark.parametrize("flags, told", [
    ((), True), (("--syphon",), True), (("--syphon", "mine"), False), (("--out", "frame.png"), False),
    (("--syphon", "--syphon"), False), (("--syphon", "--syphon", "mine"), False),
], ids=["pixels", "a publication for the window", "one by name for another program", "a file",
        "one asked for beside that of the window", "one by name beside that of the window"])
def test_a_view_is_passed_on_where_nobody_else_is_given_the_picture(watched, monkeypatch, tmp_path, flags, told):
    import sigil.host.preview
    import sigil.host.syphon
    import sigil.live

    class Syphon:
        closed, identity = False, "one"

        def __init__(self, name):
            self.name = name

        def events(self):
            return []

        close = events

    view, key = {"type": "view", "pixel_ratio": 0.5}, {"type": "key", "key": "a"}
    passed, names = [], []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sigil.host.syphon, "Syphon", lambda name: names.append(name) or Syphon(name))
    monkeypatch.setattr(sigil.host.preview.Preview, "events", lambda self: [view, key], raising=False)
    monkeypatch.setattr(sigil.live, "run", lambda live, host, **more: passed.extend(host.events()))
    monkeypatch.setattr(_leaving, "with_input", threading.Event)
    # As the window starts it.
    watched("--until-eof", "--port", "80", *flags)
    assert passed == ([view, key] if told else [key])
    # One publication serves both.
    assert len(names) == ("--syphon" in flags) and (names == ["mine"]) is ("mine" in flags)
    # A publication that nobody but who typed the command could have asked for is another program's.
    passed.clear()
    watched("--no-window", *flags)
    assert passed == ([key] if flags else [view, key])


def test_info_says_what_is_there_and_how_what_is_not_is_to_be_had(tmp_path, monkeypatch, capsys):
    from sigil import _extras, _machine, text

    def told():
        assert cli.main(["info"]) == 0
        return dict(line.split(": ", 1) for line in capsys.readouterr().out.splitlines()[1:])

    path = tmp_path / "path"
    for name in ("ffmpeg", "ffprobe"):
        program(path / name)
    monkeypatch.setenv("PATH", str(path))
    monkeypatch.setattr(text, "installed", lambda family: True)
    there = told()
    if sigil.has_page_engine():
        assert os.path.isfile(there["page engine"].removeprefix("found, "))
    assert there["NumPy"].startswith("found, ") and there["Pillow"].startswith("found, ")
    assert there["FFmpeg"].startswith(f"found, {path / 'ffmpeg'}") and there["fonts of the tests"].startswith("found, all ")

    monkeypatch.setattr(sigil, "has_page_engine", lambda: False)
    monkeypatch.setattr(_machine._native, "check_declaration", lambda *_: (_ for _ in ()).throw(RuntimeError("looked for here: build it so")))
    monkeypatch.setitem(sys.modules, "PIL", None)
    monkeypatch.setitem(sys.modules, "numpy", None)
    monkeypatch.setattr(_extras, "find_spec", lambda name: None)
    monkeypatch.setattr(text, "installed", lambda family: family != "Sigil Instrument Han Sans")
    os.remove(path / "ffprobe")
    missing = told()
    assert missing["page engine"].startswith("not found; ") and "looked for here: build it so" in missing["page engine"]
    assert missing["Pillow"].endswith("`uv pip install pillow`") and missing["NumPy"].endswith("`uv pip install numpy`")
    assert "1 of 7 not found, Sigil Instrument Han Sans; " in missing["fonts of the tests"]
    # A Mac writes and reads the first two itself. Windows alone has what a program is looked for with there.
    monkeypatch.setattr(_machine, "which", lambda name: None if name == "ffprobe" else name)
    for system, written, mended in (("darwin", "; .webm and .gif are", "`brew install ffmpeg`"),
                                    ("win32", "; .mp4, .mov, .webm and .gif are", "`winget install Gyan.FFmpeg`"),
                                    ("linux", "; .mp4, .mov, .webm and .gif are", "install the package ffmpeg of this system")):
        monkeypatch.setattr(sys, "platform", system)
        said = _machine._ffmpeg()
        assert said.startswith("not found, since the PATH has no ffprobe; ") and written in said and said.endswith(mended)


def test_what_is_said_of_the_window_program_tells_none_found_from_none_wanted(tmp_path, monkeypatch, capsys):
    def told():
        assert cli.main(["info"]) == 0
        return next(line for line in capsys.readouterr().out.splitlines() if line.startswith("window: "))

    assert told() == "window: none is opened, since SIGIL_WINDOW is set to nothing"
    named = program(tmp_path / "named")
    monkeypatch.setenv("SIGIL_WINDOW", named)
    assert told() == f"window: {named}"
    monkeypatch.delenv("SIGIL_WINDOW")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(_window, "_SOURCE", str(tmp_path))
    assert told().startswith("window: no program for one was found; to have a window, ")


@pytest.mark.skipif(not hasattr(os, "fork"), reason="this system starts no process that keeps watch")
def test_a_sketch_ends_with_the_program_that_started_it_whatever_it_is_doing(written, start):
    # The sum is worked out within one call, in which no other thread of the interpreter runs.
    busy = {
        "read": "import time\nprint('busy', flush=True)\ntime.sleep(60)\n",
        "drawn": """
            from sigil import sketch

            @sketch(size=(16, 12))
            class Drawn:
                def draw(self):
                    print("busy", flush=True)
                    sum(range(10 ** 13))
        """,
    }
    watch = [sys.executable, "-m", "sigil", "watch"]
    running = [start([*watch, written(source, f"{name}.py"), "--port", "0", "--target", "cpu", "--until-eof"],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE) for name, source in busy.items()]
    for process in running:
        assert process.stdout.readline() == b"busy\n"
        # Its input is closed first. Whoever kept watch over it has the same output, which ends once both are gone.
        assert process.communicate(timeout=20)[0] == b""
        assert process.returncode == -signal.SIGKILL


@pytest.mark.skipif(sys.platform != "win32", reason="Windows synchronous input pipes")
def test_a_sketch_can_import_numpy_while_the_window_holds_input_open(written, tmp_path):
    pytest.importorskip("numpy")
    path = written("import numpy\n" + textwrap.dedent(COUNTS))
    output = tmp_path / "frame.png"
    command = [sys.executable, "-m", "sigil", "watch", path, "--until-eof", "--no-preview",
               "--out", str(output), "--target", "cpu", "--duration", "0.2"]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        try:
            assert process.wait(timeout=15) == 0
        finally:
            if process.poll() is None:
                process.kill()
    assert output.is_file()


def test_nothing_keeps_watch_over_a_sketch_that_has_ended(written, start):
    process = start([sys.executable, "-m", "sigil", "watch", written(COUNTS), "--port", "0", "--target", "cpu", "--until-eof",
                     "--duration", "0.1"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # Its output ends once nobody is left to write to it, while its input is held open still.
    assert select.select([process.stdout], [], [], 30)[0] and process.stdout.read() == b""
    assert process.wait(timeout=20) == 0
