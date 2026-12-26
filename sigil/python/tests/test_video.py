import gc
import inspect
import os
import random
import sys
import textwrap
import threading
import time
import weakref

import pytest

from sigil import Image, Session, _native, elements, page, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, image
from sigil.live import Live
from sigil.session import device
from sigil.sketch import as_sketch
from sigil.testing import mount
from sigil.video import Video, VideoFrame, Written, save
from sigil.world import World, camera, material, plane, scene

# Blue and red change places.
SWAPPED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return sample(input0, uv).bgra;
}
"""

WIDTH, HEIGHT, FPS, FRAMES = 64, 48, 30, 15


def colour(number, blue=40):
    """The colour that says which frame of a clip a frame is."""
    return (number * 16, 255 - number * 16, blue, 255)


def number(pixel):
    """Which frame of a clip a pixel is from."""
    return round(pixel[0] / 16)


def frames(count=FRAMES, blue=40, size=(WIDTH, HEIGHT)):
    for index in range(count):
        yield Image.from_rgba8(*size, bytes(colour(index, blue)) * (size[0] * size[1]))


def saved(pictures, path, fps=FPS):
    """A clip written to ``path``, or a skip where this machine lacks what writes one."""
    try:
        save(pictures, path, fps=fps)
    except RuntimeError as problem:
        if "could not be started" in str(problem):
            pytest.skip(str(problem))
        raise
    return path


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    """Half a second of fifteen frames, each a colour of its own, and exact at every time since nothing is waited out."""
    return saved(frames(), tmp_path_factory.mktemp("clips") / "clip.mp4")


def showing(shown, size=(WIDTH, HEIGHT), setup=lambda self: None):
    """A session of a sketch whose ``draw`` answers what ``shown(sketch)`` does."""
    return Session(sketch(size=size, fps=FPS)(type("Shows", (), {"setup": setup, "draw": shown})))


def seen(session, moment):
    """Which frame of its clip a still of the session at ``moment`` shows."""
    return number(session.run_to(moment).render().pixel(5, 5))


class Told:
    """Stands before a video's file and notes each frame it is asked for: its time, and whether it is waited for."""

    def __init__(self, video):
        self.native, self.asked = video._native, []
        video._native = self

    def frame(self, turn, at, wait):
        self.asked.append((round(at * FPS), wait))
        return self.native.frame(turn, at, wait)

    def __getattr__(self, name):
        return getattr(self.native, name)


def test_a_video_says_what_its_file_is(clip, needs_device):
    video = Video(clip)
    assert (video.width, video.height, video.fps) == (WIDTH, HEIGHT, FPS)
    assert video.duration == pytest.approx(FRAMES / FPS)
    assert (video.loop, video.playback_rate, video.current_time, video.paused, video.ended) == (False, 1, 0, False, False)


def test_a_still_shows_exactly_the_frame_of_its_time(clip, needs_device):
    video = Video(clip)
    for index in (0, 1, 7, 14, 3, 0):
        still = showing(lambda self: video).render(index / FPS)
        # Coding loses a level or two of a colour.
        assert all(abs(one - other) <= 4 for one, other in zip(still.pixel(5, 5), colour(index))), index
        # Again, and from a file opened for this one frame, it is the same to the last bit.
        assert still == showing(lambda self: video).render(index / FPS)
        assert still == showing(lambda self: Video(clip).frame(index / FPS)).render(0.0)
    # Between two frames it is the one that has begun, and at the end the last is held.
    session = showing(lambda self: video)
    assert [seen(session, moment) for moment in (2.9 / FPS, 3.1 / FPS, 0.5, 20.0)] == [2, 3, 14, 14]
    assert video.ended and video.current_time == video.duration


def test_only_the_frames_that_are_drawn_are_decoded(clip, needs_device):
    video = Video(clip)
    told = Told(video)
    frame = showing(lambda self: video).run_to(10 / FPS)
    assert told.asked == [] and frame.needs_device
    frame.render()
    assert told.asked == [(10, True)]


def test_how_a_video_plays_is_said_in_the_words_of_a_web_page(clip, needs_device):
    table = [
        (dict(loop=True), {0.4: 12, 0.5: 0, 0.6: 3, 5.1: 3}),
        (dict(playback_rate=0.5), {0.2: 3, 0.9: 13, 3.0: 14}),
        (dict(playback_rate=2, loop=True), {0.1: 6, 0.3: 3}),
        (dict(current_time=0.2), {0.0: 6, 0.1: 9, 1.0: 14}),
        (dict(current_time=0.41, playback_rate=-1), {0.0: 12, 0.3: 3, 2.0: 0}),
        (dict(current_time=0.2, paused=True), {0.0: 6, 2.0: 6}),
    ]
    for words, expected in table:
        session = showing(lambda self: self.video, setup=lambda self: setattr(self, "video", Video(clip, **words)))
        # A hair past the frame's start, where a rate or a round has rounded it.
        assert {moment: seen(session, moment + 1e-4) for moment in expected} == expected, words


def test_a_change_takes_hold_in_the_next_frame_that_shows_the_video(clip, needs_device):
    video = Video(clip, paused=True)
    session = showing(lambda self: video)

    def at(moment):
        """Which frame of the clip the session's next frame shows, with none drawn on the way to it."""
        return number(session.frame(moment + 1e-4).render().pixel(5, 5))

    assert at(1.0) == 0
    video.play()
    assert not video.paused and at(2.0) == 0
    assert at(2.1) == 3 and video.current_time == pytest.approx(0.1)
    # What it covered before the change it covered at the rate it had.
    video.playback_rate = 0.5
    assert at(2.2) == 6 and at(2.401) == 9
    video.pause()
    assert video.paused and at(2.41) == 9 and at(9.0) == 9
    video.current_time = 0.1
    assert video.current_time == 0.1 and at(10.0) == 3
    video.current_time = 7.0
    assert video.current_time == video.duration and at(10.1) == 14 and video.ended
    # At its end it is run over again.
    video.play()
    assert at(11.0) == 0 and at(11.4) == 6 and at(12.5) == 14
    # Set to loop there, it comes round.
    video.loop = True
    assert at(13.0) == 0 and at(13.2) == 3 and not video.ended


def test_what_is_said_while_a_video_is_not_shown_holds_when_it_is_and_does_not_pile_up(clip, needs_device):
    video, told = Video(clip), Video(clip)
    for step in range(5000):
        video.loop, video.playback_rate, video.current_time = step % 2 == 0, 1.0 + step / 5000, step / 10000
        video.pause()
        video.play()
        video.playback_rate, video.loop = 0.5, False
    assert len(video._said) < 10 and video.current_time == pytest.approx(0.4999)
    told.playback_rate, told.current_time = 0.5, 0.2
    for one, change, expected in (
        (told, lambda: None, 6),
        # To begin again it goes by where it stood and which way it ran when it was told to.
        (told, lambda: (setattr(told, "current_time", 0.5), told.play(), told.pause()), 0),
        (told, lambda: (told.play(), setattr(told, "current_time", 0.5), told.pause()), 14),
        (told, lambda: (setattr(told, "playback_rate", -1.0), told.play(), setattr(told, "playback_rate", 1.0)), 14),
        (told, lambda: (setattr(told, "playback_rate", 1.0), told.play(), setattr(told, "playback_rate", 1.0)), 0),
    ):
        change()
        frame = showing(lambda self: one).frame(1.0)
        assert number(frame.render().pixel(5, 5)) == expected


def test_two_videos_and_several_times_of_one_are_shown_at_once(clip, tmp_path, needs_device):
    other = saved(frames(blue=200), tmp_path / "other.mp4")
    first, second = Video(clip), Video(other, playback_rate=0.5)

    def draw(self):
        canvas, now = self.context.canvas, self.context.clock.time
        canvas.image(first, 0, 0)
        canvas.image(second, 64, 0)
        for place, late in enumerate((0.1, 0.2, 0.3)):
            canvas.image(first.frame(now - late), 128 + 64 * place, 0)

    session = showing(draw, (320, 48))
    for index in (0, 4, 8, 12):
        still = session.run_to(index / FPS).render()
        shown = [still.pixel(64 * place + 5, 5) for place in range(5)]
        assert [number(pixel) for pixel in shown] == [index, index // 2, max(index - 3, 0), max(index - 6, 0),
                                                      max(index - 9, 0)]
        assert shown[0][2] < 60 and shown[1][2] > 180
    # A time past an end is held there, or comes round where the video loops.
    first.loop = True
    assert seen(showing(lambda self: first.frame(0.6)), 0.0) == 3
    assert first.frame(0.6) == VideoFrame(first, 0.6) and (first.frame(0).width, first.frame(0).height) == (64, 48)


def test_an_element_fits_a_video_to_its_box(clip, needs_device):
    video = Video(clip)

    def shown(fit):
        return lambda self: elements.box(elements.image(video, object_fit=fit, width=96, height=48), background="#0000ff")

    blue = (0, 0, 255, 255)
    for fit, bars in (("contain", True), ("cover", False), ("fill", False)):
        session = showing(shown(fit), (96, 48))
        for index in (2, 9):
            still = session.run_to(index / FPS).render()
            assert number(still.pixel(48, 24)) == index
            assert (still.pixel(4, 24) == blue, still.pixel(91, 24) == blue) == (bars, bars), fit
    # Its own size is the picture's, and a tree described once shows it moving.
    session = showing(None, (96, 60), setup=lambda self: elements.row(elements.image(video), align_items="start"))
    del session.sketch.make.draw
    still = session.run_to(5 / FPS).render()
    assert (number(still.pixel(60, 44)), still.pixel(70, 5), still.pixel(5, 50)) == (5, (0, 0, 0, 0), (0, 0, 0, 0))
    assert seen(session, 8 / FPS) == 8


def test_whatever_shows_a_maker_shows_a_video_without_its_pixels_leaving_the_device(clip, needs_device, needs_page_engine):
    video = Video(clip)

    def painted(self):
        self.context.canvas.no_stroke()
        self.context.canvas.fill(video)
        self.context.canvas.rect(0, 0, 64, 48)

    def in_a_page(self):
        shown = page.Page(64, 48)
        shown.render(page.image(video))
        return shown

    def worn(self):
        world = World(64, 48)
        world.render(scene(plane(4, 4, material=material(color_texture=video, unlit=True)), camera(orthographic=2.0),
                           tonemap="none"))
        return world

    makers = {"a drawing": lambda self: self.context.canvas.image(video), "a paint": painted, "a page": in_a_page,
              "a world": worn, "an element": lambda self: elements.image(video, width=64, height=48)}
    for what, shown in makers.items():
        session = showing(shown)
        # An image given to the device is uploaded, and counted there; a video's frame never is one.
        uploaded = device()._kept()["images"]
        for index in (3, 11):
            frame = session.run_to(index / FPS)
            assert "texture 64 by 48" in frame.transcript(), what
            with pytest.raises(ValueError, match="a texture on the device"):
                frame.render("cpu")
            assert number(frame.render().pixel(32, 24)) == index, what
        assert device()._kept()["images"] <= uploaded, what
    # A shader reads it as an input.
    red, _, blue, _ = showing(lambda self: shader(SWAPPED, video)).render(12 / FPS).pixel(32, 24)
    assert red < 60 and round(blue / 16) == 12


def test_another_thread_may_ask_while_one_waits_for_a_frame(tmp_path, needs_device):
    video = Video(saved(frames(), tmp_path / "asked.webm"))
    done, said = threading.Event(), []

    def ask():
        while not done.is_set():
            try:
                said.append((video.width, video.height, video.duration, video.fps))
                video._native.set_looping(True)
            except RuntimeError as problem:
                said.append(problem)

    def shown(indices):
        # Backward each is a seek, which is waited for.
        return [number(video._native.frame(index, index / FPS, True)[0].image().pixel(5, 5)) for index in indices]

    asker = threading.Thread(target=ask)
    asker.start()
    try:
        assert shown([12, 9, 6, 3, 0]) == [12, 9, 6, 3, 0]
    finally:
        done.set()
        asker.join()
    assert set(said) == {(WIDTH, HEIGHT, 0.5, 30.0)}
    # Two that both ask for frames, the same ones among them, are each given textures of their own.
    found = {}
    wanted = {"one": [12, 9, 6, 3, 0] * 3, "other": [0, 3, 6, 9, 12] * 3}
    askers = [threading.Thread(target=lambda name=name: found.update({name: shown(wanted[name])}), daemon=True)
              for name in wanted]
    for asker in askers:
        asker.start()
    for asker in askers:
        asker.join(30)
    assert found == wanted


def test_the_same_frame_is_the_same_texture(clip, needs_device):
    video = Video(clip)
    first, again, next_ = (video._native.frame(turn, at, True)[0] for turn, at in ((1, 0.0), (2, 0.01), (3, 0.04)))
    assert first is again and next_ is not first
    assert isinstance(first, _native.Texture) and number(next_.image().pixel(0, 0)) == 1


def comes_to(live, index):
    """Has a paused window told once of a change show frame ``index`` in the end, and then draw no more."""
    live.touch()
    started = time.monotonic()
    while live.step(0.0) is not None:
        assert time.monotonic() - started < 10.0, "the frame sought never came"
        time.sleep(0.005)
    assert number(live.image.pixel(5, 5)) == index


@pytest.mark.parametrize("target", ["live", "auto", "device"])
def test_a_live_frame_waits_for_nothing_and_comes_to_the_frame_of_its_time(target, clip, tmp_path, needs_device):
    file = tmp_path / "plays.py"
    source = textwrap.dedent(f"""
        from sigil import sketch
        from sigil.video import Video
        @sketch(size=(64, 48), fps=30)
        class Plays:
            def setup(self):
                self.video = Video({str(clip)!r}, loop=True)
            def draw(self):
                self.context.canvas.image(self.video, 0, 0, 64, 48)
        """)
    file.write_text(source, encoding="utf-8")
    live = Live(file, target=target)
    video = live.session.instance.video
    told = Told(video)
    live.step(0.0)
    # There is nothing newer to show before the first frame, which is waited for; no other is.
    assert told.asked == [(0, True)] and number(live.image.pixel(5, 5)) == 0
    live.playback.playing = False
    for index in (8, 2):
        live.playback.time = index / FPS + 1e-4
        comes_to(live, index)
    assert not any(wait for _, wait in told.asked[1:])
    # The file saved again, the sketch goes on with the video it opened.
    file.write_text(source.replace("image(self.video,", f"image(self.video.frame({11 / FPS + 1e-4}),"), encoding="utf-8")
    assert live.poll()
    comes_to(live, 11)
    assert live.session.instance.video is video and live.error is None and told.asked[-1] == (11, False)
    # A still of the same session is exact again.
    assert seen(live.session, 0.4) == 11 and told.asked[-1] == (11, True)
    # Started again it waits once more, for its first frame alone.
    live.playback.playing = True
    live.restart()
    told = Told(live.session.instance.video)
    live.step(0.0)
    live.step(0.1)
    assert [wait for _, wait in told.asked] == [True, False]


@pytest.mark.parametrize("target", ["live", "device"])
def test_a_paused_page_that_runs_once_comes_to_the_frame_that_was_sought(target, clip, needs_device):
    video = Video(clip)

    def page():
        time = use_time()
        return box(canvas(lambda pen: pen.image(video.frame(time()), 0, 0, WIDTH, HEIGHT), height=HEIGHT))

    live = Live(sketch=as_sketch(sketch(size=(WIDTH, HEIGHT), fps=30)(page)), target=target)
    told = Told(video)
    live.step(0.0)
    assert told.asked[0] == (0, True) and number(live.image.pixel(5, 5)) == 0
    live.playback.playing = False
    for index in (8, 2, 11):
        live.playback.time = index / FPS + 1e-4
        # It is told once, and looks by itself until the frame has come.
        live.touch()
        started = time.monotonic()
        while live.step(0.0) is not None or live._dirty:
            assert time.monotonic() - started < 10.0, "the frame sought never came"
            time.sleep(0.002)
        assert number(live.image.pixel(5, 5)) == index
    assert not any(wait for _, wait in told.asked[1:])


def test_a_file_saved_again_while_it_is_shown_goes_on_as_it_was(tmp_path, needs_device):
    for ending in (".mp4", ".webm"):
        path = saved(frames(), tmp_path / f"again{ending}")
        video = Video(path, loop=True)

        def draw(self):
            now = self.context.clock.time
            for place in range(4):
                self.context.canvas.image(video.frame(now - place / 10), 16 * place, 0, 16, 48)

        session = showing(draw)
        for index in range(0, 40, 4):
            still = session.run_to(index / FPS).render()
            shown = [still.pixel(16 * place + 8, 5) for place in range(4)]
            assert [number(pixel) for pixel in shown] == [(index - 3 * place) % FRAMES for place in range(4)], ending
            assert all(pixel[2] < 60 for pixel in shown), ending
            if index == 0:
                saved(frames(9, blue=200), path)
        assert showing(lambda self: Video(path)).render(0.0).pixel(5, 5)[2] > 180


def test_a_page_that_shows_a_video_is_painted_while_that_plays_and_once_for_what_is_said_to_it(clip, needs_device):
    video = Video(clip)
    live = Live(sketch=as_sketch(sketch(size=(WIDTH, HEIGHT), fps=30)(lambda: box(image(video)))))

    def painted(moment):
        live.playback.time = moment
        live._dirty = True
        return live.step(0.0) is not None

    def comes_to(moment, index):
        started = time.monotonic()
        while number(live.image.pixel(5, 5)) != index:
            painted(moment)
            assert time.monotonic() - started < 10.0, "the frame never came"
            time.sleep(0.005)

    live.playback.playing = False
    assert painted(0.0)
    for index in (1, 2, 3):
        comes_to(index / FPS + 1e-3, index)
    # Between two frames of the video, what is shown is that of before.
    assert not painted(3 / FPS + 2e-3) and not painted(3 / FPS + 3e-3)
    video.pause()
    assert painted(3 / FPS + 3e-3)
    assert not painted(6 / FPS) and number(live.image.pixel(5, 5)) == 3
    video.play()
    # It goes on from the frame it stood at, from the first that is painted after that is said.
    assert painted(6 / FPS)
    comes_to(11 / FPS, 8)


@pytest.mark.parametrize("make", [
    lambda watched: lambda: box(image(watched())),
    lambda watched: lambda: scene(plane(2, 2, material=material(color_texture=watched(), unlit=True)), camera((0, 0, 1))),
    lambda watched: sketch(type("Shows", (), {"setup": lambda self: setattr(self, "video", watched()),
                                              "draw": lambda self: self.video})),
], ids=["in a page", "worn in a scene", "in a class"])
def test_in_a_test_every_frame_waits_for_the_frame_of_the_video_at_its_time_each_time(make, clip, needs_device):
    videos = []

    def watched():
        video = Video(clip)
        videos.append(Told(video))
        return video

    for _ in range(3):
        # Two frames of the sketch to one of the video, and between two of those in time.
        with mount(make(watched), size=(WIDTH, HEIGHT), fps=2 * FPS) as shown:
            shown.advance(seconds=0.25 / FPS)
            told = []
            for _ in range(2 * FRAMES - 1):
                told.append((number(shown.image().pixel(5, 5)), shown.advance()))
        assert [index for index, _ in told] == [count // 2 for count in range(2 * FRAMES - 1)]
        if not inspect.isclass(make(watched)):
            # The second frame of each two shows what the first does, and is known to without a picture.
            assert [pictures for _, pictures in told] == [count % 2 for count in range(2 * FRAMES - 1)]
        assert videos[-1].asked and all(waits for _, waits in videos[-1].asked)


@pytest.mark.skipif(not os.path.isdir("/dev/fd"), reason="this system lists no open files of a process in a folder")
def test_what_was_mounted_has_closed_its_video_as_the_block_ends(clip, needs_device):
    def files():
        """How many files this process has open."""
        return len(os.listdir("/dev/fd"))

    def page():
        square = box(image(Video(clip)), width=20)
        use_frame(lambda frame: setattr(square, "translate_x", frame.time))
        return square

    def closes(count):
        """Whether no more than so many are open in a while: the system closes a video on a thread of its own."""
        started = time.monotonic()
        while files() > count and time.monotonic() - started < 5.0:
            time.sleep(0.005)
        return files() <= count

    gc.collect()
    # Nothing here has the collector come, and it does not by itself.
    gc.disable()
    try:
        with mount(lambda: box(width=1)) as shown:
            shown.advance()
        before = files()
        for _ in range(3):
            with mount(page) as shown:
                shown.advance(2)
                assert files() > before
            assert closes(before)
        with pytest.raises(ZeroDivisionError), mount(page):
            1 / 0
        assert closes(before)
    finally:
        gc.enable()


def test_a_video_nothing_holds_is_let_go(clip, needs_device):
    video = Video(clip)
    session = showing(lambda self: self.video, setup=lambda self: setattr(self, "video", video))
    session.render(0.1)
    held = weakref.ref(video)
    session.finish()
    del video, session
    gc.collect()
    assert held() is None


def test_a_live_sketch_started_again_lets_its_videos_go(clip, tmp_path, needs_device):
    # The tree holds the sketch by the method it calls, and the sketch the tree by its context.
    source = textwrap.dedent(f"""
        from sigil import sketch
        from sigil.elements import box, canvas
        from sigil.video import Video
        @sketch(size=(64, 48))
        class NAME:
            def setup(self):
                self.video = Video({str(clip)!r}, loop=True)
                return box(canvas(self.trail, width=64, height=48))
            def trail(self, graphics):
                graphics.image(self.video, 0, 0)
        """)
    file = tmp_path / "again.py"
    file.write_text(source.replace("NAME", "First"), encoding="utf-8")
    # Nothing but starting again collects what is left.
    gc.disable()
    try:
        live = Live(file)
        opened = weakref.WeakSet()
        for start in range(6):
            opened.add(live.session.instance.video)
            assert live.step(0.0) is not None and live.error is None
            assert len(opened) == 1, f"after {start} starts"
            if start % 2:
                # One that declares another class is started too.
                file.write_text(source.replace("NAME", f"Another{start}"), encoding="utf-8")
                assert live.poll()
            else:
                live.restart()
    finally:
        gc.enable()


def test_a_function_whose_body_runs_again_lets_the_videos_of_the_version_before_go(clip, tmp_path, needs_device):
    source = textwrap.dedent(f"""
        from sigil import sketch
        from sigil.elements import box, canvas
        from sigil.video import Video
        @sketch(size=(64, 48))
        def page():
            video = Video({str(clip)!r}, loop=True)
            OPENED.add(video)
            def trail(pen):
                pen.image(video, 0, 0)
            return box(canvas(trail, height=48), padding=PADDING)
        """)
    file = tmp_path / "page.py"
    opened = weakref.WeakSet()

    def written(padding):
        file.write_text(source.replace("PADDING", str(padding)).replace("OPENED", "__import__('sys')._opened"), encoding="utf-8")

    sys._opened = opened
    written(0)
    # Nothing but the end of a version collects what is left of it.
    gc.disable()
    try:
        live = Live(file)
        for padding in (1, 2, 3):
            assert live.step(0.0) is not None and live.error is None
            assert len(opened) == 1, f"before a padding of {padding}"
            written(padding)
            assert live.poll()
        live.step(0.0)
        live.restart()
        assert live.step(0.0) is not None and len(opened) == 1
    finally:
        gc.enable()
        del sys._opened


def test_a_file_that_is_no_video_is_refused_by_name(tmp_path, needs_device, monkeypatch):
    with pytest.raises(FileNotFoundError, match="the video '.*gone.mp4' cannot be read"):
        Video(tmp_path / "gone.mp4")
    (tmp_path / "notes.mp4").write_text("no video at all\n" * 40, encoding="utf-8")
    with pytest.raises((ValueError, RuntimeError), match="notes.mp4"):
        Video(tmp_path / "notes.mp4")
    # What only ffmpeg reads says how to install it where it is not.
    (tmp_path / "clip.webm").write_bytes(b"\x1a\x45\xdf\xa3" + bytes(400))
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(RuntimeError, match="clip.webm.*ffprobe could not be started.*brew install ffmpeg"):
        Video(tmp_path / "clip.webm")


def test_a_number_that_cannot_serve_is_refused_by_its_name(clip, needs_device):
    video = Video(clip)
    for word in ("playback_rate", "current_time"):
        with pytest.raises((TypeError, ValueError), match=word):
            Video(clip, **{word: float("nan")})
        with pytest.raises((TypeError, ValueError), match=word):
            setattr(video, word, "fast")
    with pytest.raises((TypeError, ValueError), match="time"):
        video.frame(float("inf"))
    assert (video.playback_rate, video.current_time) == (1, 0)


def test_the_frames_of_a_sketch_are_saved_as_a_video(tmp_path, needs_device):
    @sketch(size=(64, 48), fps=30)
    class Grows:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke()
            canvas.fill("#ff8000")
            canvas.rect(0, 0, round(self.context.clock.time * 30) * 8, 48)

    for target in ("device", "cpu"):
        session = Session(Grows)
        # Alpha is kept in a .mov, and in an .mp4 a frame is seen over black.
        for name, clear in ((f"{target}.mov", (0, 0, 0, 0)), (f"{target}.mp4", (0, 0, 0, 255))):
            path = saved((session.frame(index / 30).draw(target) for index in range(8)), tmp_path / name)
            still = showing(lambda self: Video(path)).render(4 / 30)
            assert still.pixel(50, 20)[3] == clear[3] and max(still.pixel(50, 20)[:3]) <= 4, name
            assert all(abs(one - other) <= 5 for one, other in zip(still.pixel(10, 20), (255, 128, 0, 255))), name


def test_a_save_that_fails_leaves_what_was_there(tmp_path):
    path = saved(frames(3), tmp_path / "clip.mp4")
    before = path.read_bytes()

    def breaks():
        yield from frames(2)
        raise LookupError("no more")

    mixed = [*frames(1), *frames(1, size=(32, 32))]
    for pictures, problem, words in (
        (breaks(), LookupError, "no more"), ([], ValueError, "given no frame"), (["a frame"], TypeError, "'a frame'"),
        ([None], TypeError, "a video is saved from images, or from frames .* not None"),
        (mixed, ValueError, "64 by 48 pixels, was refused"), (frames(1, size=(33, 32)), ValueError, "cannot be written as asked"),
    ):
        with pytest.raises(problem, match=words):
            save(pictures, path, fps=30)
        gc.collect()
        assert path.read_bytes() == before and [file.name for file in tmp_path.iterdir()] == ["clip.mp4"]
    # Told the size, it refuses what cannot be written before it asks for a frame.
    with pytest.raises(ValueError, match="both sides are even"):
        save(breaks(), path, size=(33, 32))
    with pytest.raises(ValueError, match="given no frame"):
        save([], path, size=(64, 48))
    with pytest.raises(ValueError, match="it ends in one of .mp4, .mov, .webm, .gif, .webp"):
        save(frames(1), tmp_path / "clip.avi")
    with pytest.raises(ValueError, match="fps"):
        save(frames(1), path, fps=0)


def noise(count, size=(120, 80)):
    """Frames that no file makes small, each new."""
    source = random.Random(1)
    for _ in range(count):
        yield Image.from_rgba8(*size, b"".join(source.randbytes(3) + b"\xff" for _ in range(size[0] * size[1])))


def looped(path):
    """How often a clip is played, 0 being for ever, and how long each of its frames lasts, in milliseconds, as Pillow reads them."""
    from PIL import Image as Pillow

    with Pillow.open(path) as opened:
        lasts = []
        for index in range(getattr(opened, "n_frames", 1)):
            opened.seek(index)
            opened.load()
            lasts.append(round(opened.info["duration"]))
        return opened.info["loop"], lasts


def test_a_name_that_ends_in_webp_or_gif_is_a_clip_that_loops(tmp_path):
    for name in ("clip.webp", "clip.gif"):
        path = saved(frames(6), tmp_path / name, fps=20)
        assert looped(path) == (0, [50] * 6), name


def test_a_save_says_what_it_wrote(tmp_path):
    path = tmp_path / "clip.webp"
    written = save(frames(6), path, fps=20, width=32, quality=0.5)
    assert isinstance(written, Written)
    assert (written.width, written.height, written.fps, written.frames, written.quality) == (32, 24, 20, 6, 0.5)
    assert written.duration == pytest.approx(0.3) and written.bytes == path.stat().st_size
    assert repr(written) == f"Written(32x24, 6 frames at 20.0000 fps, {written.bytes} bytes, quality=0.50)"


def test_a_clip_is_no_larger_than_it_may_be(tmp_path):
    path = tmp_path / "clip.webp"
    whole = save(noise(12), path, fps=24)
    for allowed, most in ((whole.bytes // 2, whole.bytes // 2), ("40KB", 40_000), (" 0.02 MB ", 20_000), ("30 kib", 30_720),
                          ("25000", 25_000), ("40k", 40_000)):
        written = save(noise(12), path, fps=24, max_size=allowed)
        assert path.stat().st_size == written.bytes <= most and written.quality < whole.quality, allowed
        assert written.duration == pytest.approx(0.5)
    with pytest.raises(ValueError, match="cannot be made as small as 300 bytes: the smallest it came to is [0-9]+ bytes, 30 pixels wide"):
        save(noise(12), path, fps=24, max_size=300)
    assert path.stat().st_size == written.bytes
    for word, value, says in (("max_size", "2 apples", "'max_size' takes a number of bytes.*'2MB'"), ("max_size", 0, "'max_size'"),
                              ("quality", 2, "'quality'"), ("width", 0, "'width'"), ("width", 200, "not made larger")):
        with pytest.raises(ValueError, match=says):
            save(noise(1), path, **{word: value})
    with pytest.raises(ValueError, match="a .webp or a .gif, and not of a .mp4"):
        save(noise(1), tmp_path / "clip.mp4", max_size="1MB")
    assert [file.name for file in tmp_path.iterdir()] == ["clip.webp"]
