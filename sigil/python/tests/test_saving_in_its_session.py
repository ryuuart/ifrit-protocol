"""A save whose body runs again stays in its session: what goes on over it, what is made anew, and what a version that fails leaves."""

import gc
import random
import textwrap
import weakref

import pytest

from sigil import device
from sigil.live import Live
from sigil.signals import owner as owners
from test_saving import NOTED, Saved, nothing_noted  # noqa: F401

#: What the sketches of a test hand out as their bodies run: things and live values, by a name.
HANDED: dict[str, list] = {}


@pytest.fixture(autouse=True)
def nothing_handed():
    HANDED.clear()


class Page(Saved):
    """A sketch that is saved, whose tree tells what it mounted, stated and drew since that was last asked."""

    def __init__(self, folder, source, target="cpu", **beside):
        super().__init__(folder, "from test_saving_in_its_session import HANDED\nhand = lambda name, value: "
                         "HANDED.setdefault(name, []).append(value)\n" + textwrap.dedent(source), target, **beside)
        self.counted = self.tree.counts

    @property
    def tree(self):
        return self.live.session.context.tree

    @property
    def mounted(self):
        return {*self.tree._mounted.values()}

    def counts(self):
        before, self.counted = self.counted, self.tree.counts
        return self.counted - before

    def fresh(self, target=None):
        """The picture of a sketch opened on the same files now and brought to the same time."""
        noted, handed = [*NOTED], {name: [*held] for name, held in HANDED.items()}
        live = Live(self.path, target=target or self.live.target)
        live.playback.time = self.live.playback.time
        live.step(0.0)
        NOTED[:] = noted
        HANDED.clear()
        HANDED.update(handed)
        assert live.error is None
        return live.image.rgba8()

    @property
    def picture(self):
        return self.live.image.rgba8()


CARDS = """
    @sketch(size=(120, 90), fps=10)
    def page():
        time = use_time()
        hand("time", time)
        names = signal(["a", "b", "c"])
        hand("names", names)

        def card(name):
            return box(text(name, font_size=9), width=20, height=12, background="#335577")

        return box(
            text("one", font_size=10, color="#aa2211"),
            box(text("two", font_size=10), padding=2, background="#ddccbb"),
            row(each(names, card), gap=2),
            when(computed(lambda: True), lambda: box(width=9, height=4, background="#00aa88")),
            box(width=10, height=6, background="#224466", opacity=computed(lambda: 0.5 + 0.1 * (time() % 1))),
            background="#ffffff")
"""
CARDS = "from sigil.elements import row\n" + CARDS.replace("\n    ", "\n")


def test_the_time_is_the_same_live_value_over_a_save_and_the_session_is_the_same(tmp_path):
    page = Page(tmp_path, CARDS).step(2)
    session, tree, clock, stream = page.live.session, page.tree, page.live.session.context.clock, page.live.session._stream
    page.save(('"one"', '"uno"'))
    page.step()
    assert page.live.session is session and page.tree is tree
    assert session.context.clock is clock and session._stream == stream
    first, second = HANDED["time"]
    assert first is second and second.peek() == pytest.approx(0.3)
    assert page.picture == page.fresh()


@pytest.mark.parametrize("edit", [('"one"', '"uno"'), ('"two"', '"zwei"'), ('text(name, font_size=9)', 'text(name + "!", font_size=9)'),
                                  ('"#00aa88"', '"#00aa99"')], ids=["a text", "one deeper", "in each row", "in a condition"])
def test_a_save_that_edits_one_thing_mounts_nothing_and_draws_that_alone(tmp_path, edit):
    page = Page(tmp_path, CARDS).step(2)
    mounted, before = page.mounted, page.picture
    page.counts()
    page.save(edit)
    page.step()
    assert page.mounted == mounted
    assert page.picture != before and page.picture == page.fresh()
    # What follows a live value of the body is drawn too, as that is another one now.
    counts = page.counts()
    assert counts.recorded == (3 if "name" in edit[0] else 1) + 1 and counts.arranged <= 1


def test_a_thing_that_is_put_in_before_the_others_is_all_that_is_mounted(tmp_path):
    page = Page(tmp_path, CARDS).step(2)
    mounted = page.mounted
    page.save(('row(each(names, card), gap=2),', 'row(each(names, card), gap=2), canvas(lambda pen: pen.rect(0, 0, 5, 5), height=5),'))
    page.step()
    assert mounted < page.mounted and len(page.mounted - mounted) == 1
    assert page.picture == page.fresh()


@pytest.mark.parametrize("wrong", [
    ("time = use_time()", "time = use_time(); nope"),
    ("time = use_time()", "time = use_time(); use_frame(lambda frame: nope)"),
    ("height=6,", "height=computed(lambda: nope),"),
    ("height=6,", "height='six',"),
    ('row(each(names, card), gap=2)', 'canvas(lambda pen: nope, height=5)'),
], ids=["in its body", "in its first frame", "as it is described", "as a thing is made", "as it is drawn"])
@pytest.mark.parametrize("target", ["cpu", "live"])
def test_a_version_that_fails_leaves_the_picture_before_and_the_next_good_save_is_taken(tmp_path, wrong, target, request):
    if target == "live":
        request.getfixturevalue("needs_device")
    page = Page(tmp_path, CARDS, target).step(2)
    page.live.playback.playing = False
    page.live.touch()
    page.step()
    session, shown, times = page.live.session, page.picture, len(HANDED["time"])
    page.save(wrong, ('"#ddccbb"', '"#000000"'), ('text("one"', 'text("another"'))
    page.live.step(0.0)
    assert "failed" in page.live.error and page.live.session is session
    page.live.touch()
    assert page.live.step(0.0) is not None and page.picture == shown
    assert "failed" in page.live.error and len(session._aside) == 0
    assert {*HANDED["time"]} == {HANDED["time"][0]} and len(HANDED["time"]) >= times
    page.save((wrong[1], wrong[0]), ('"#000000"', '"#ddccbb"'), ('text("another"', 'text("uno"'))
    page.live.step(0.0)
    assert page.live.error is None and page.live.session is session
    assert page.picture != shown and page.picture == page.fresh("cpu" if target == "cpu" else None)


ENDING = """
    from sigil import effect, on_mount

    @sketch(size=(20, 20), fps=10)
    def page():
        @use_frame
        def turn(frame):
            note("turned 1")

        @on_mount
        def stood():
            note("stood 1")
            return lambda: note("fell 1")

        on_cleanup(lambda: note("ended 1"))
        return box(width=5)
"""


def _version(before, after):
    return [(f'"{word} {before}"', f'"{word} {after}"') for word in ("turned", "stood", "fell", "ended")] + [
        (f"width={4 + before}", f"width={4 + after}")]


def test_the_run_before_ends_once_the_new_one_has_drawn_and_is_called_no_more(tmp_path):
    page = Page(tmp_path, ENDING).step()
    assert page.log == ["turned 1", "stood 1", "turned 1"]
    drawn = page.live.drawn
    page.save(*_version(1, 2))
    # Nothing of either is called until the new one is to be shown.
    assert page.log == [] and page.live.drawn is drawn
    page.step()
    log = page.log
    assert sorted(log[:2]) == ["stood 2", "turned 2"] and sorted(log[2:]) == ["ended 1", "fell 1"]
    assert page.step(2).log == ["turned 2", "turned 2"]
    # One saved over before it was drawn ends as the next goes on in its place, and the one that drew only after that has.
    page.save(*_version(2, 3))
    page.save(*_version(3, 4))
    assert page.log == ["ended 3"]
    page.step()
    log = page.log
    assert sorted(log[:2]) == ["stood 4", "turned 4"] and sorted(log[2:]) == ["ended 2", "fell 2"]
    page.live.session.finish()
    assert sorted(page.log) == ["ended 4", "fell 4"]


def test_a_version_that_fails_ends_once_and_the_one_before_was_never_ended(tmp_path):
    page = Page(tmp_path, ENDING).step()
    page.log
    page.save(*_version(1, 2), ('note("turned 2")', 'note("turned 2"); nope'))
    page.step(3)
    assert page.log == ["turned 2", "ended 2", "turned 1", "turned 1"]
    page.save(*_version(2, 3), ('note("turned 3"); nope', 'note("turned 3")'))
    page.step()
    assert sorted(page.log) == ["ended 1", "fell 1", "stood 3", "turned 3"]


TURNING = """
    @sketch(size=(40, 20), fps=10)
    def page():
        held = box(width=4, height=4, background="#ff0000")

        @use_frame
        def turn(frame):
            held.width = 10

        return box(held, box(width=8, height=4, background="#0000ff"))
"""


@pytest.mark.parametrize("in_place, size", [(("held.width = 10", "held.width = 20"), (40, 20)), (("size=(40, 20)", "size=(50, 20)"), (50, 20))],
                         ids=["code that runs later", "a setting"])
def test_what_was_put_in_place_and_not_drawn_goes_back_with_a_version_that_fails_after_it(tmp_path, in_place, size):
    page = Page(tmp_path, TURNING).step()
    shown = page.picture
    page.save(in_place)
    page.save(("width=8", "width=9"), ("held.width =", "nope; held.width ="))
    page.step(2)
    assert "nope" in page.live.error and page.picture == shown
    page.save(("width=9", "width=8"), ("nope; held.width =", "held.width ="))
    page.step(2)
    assert page.live.error is None and (page.live.image.width, page.live.image.height) == size and page.picture == page.fresh()


def test_a_setting_of_a_version_that_never_drew_goes_with_the_next_that_fails(tmp_path):
    page = Page(tmp_path, TURNING).step()
    session, shown = page.live.session, page.picture
    page.save(("width=8", "width=9"))
    page.save(("size=(40, 20)", "size=(50, 20)"))
    page.save(("width=9", "width=7"), ("held.width =", "nope; held.width ="))
    page.step(2)
    assert "nope" in page.live.error and page.live.session is session and page.picture == shown and session.size == (40, 20)
    page.save(("width=7", "width=8"), ("nope; held.width =", "held.width ="))
    page.step(2)
    assert page.live.error is None and page.live.image.width == 50 and page.picture == page.fresh()


def test_a_cleanup_asks_where_a_thing_was_by_what_follows_it_since_another_stands_there_by_then(tmp_path):
    page = Page(tmp_path, """
        from sigil import use_bounds

        @sketch(size=(80, 80), fps=10)
        def page():
            card = box(width=20, height=6)
            at = use_bounds(card)
            on_cleanup(lambda: note("last"))
            on_cleanup(lambda: note(card.bounds.width))
            on_cleanup(lambda: note(at().width))
            return box(card)
    """).step()
    page.save(("width=20", "width=30"))
    page.step()
    assert page.log == [20, "last"] and "stands nowhere" in page.reports[0] and len(page.reports) == 1
    assert page.live.error is None and page.picture == page.fresh()
    page.live.session.finish()
    assert page.log == [30, 30, "last"]


def held_by(page):
    """How many elements, owners, functions of a frame and rows there are of a page, and what is kept beside them."""
    gc.collect()
    session, alive = page.live.session, [each for each in gc.get_objects() if isinstance(each, owners.Owner) and not each.has_ended]
    work = session.instance.owner.work
    return {"mounted": len(page.tree._mounted), "keyed": len(page.tree._drawing._placed), "calls": len(work.calls),
            "leaving": len(work.leaving), "observed": len(work.observed), "acting": len(work.acting), "feeds": len(work.feeds),
            "owners": len([each for each in alive if each.work is work]), "aside": len(session._aside),
            "all owners": len([each for each in gc.get_objects() if isinstance(each, owners.Owner) and each.work is work])}


MANY = """
    from sigil import effect, use_bounds
    from sigil.elements import row

    @sketch(size=(120, 90), fps=10)
    def page():
        time = use_time()
        names = signal(["a", "b", "c"])

        def card(name):
            use_frame(lambda frame: None)
            held = box(text(name, font_size=9), width=20, height=12, background="#335577", transition="opacity 1s",
                       ending_style=dict(opacity=0))
            at = use_bounds(held)
            effect(computed(lambda: at().width), lambda: None)
            return held

        return box(
            text("one", font_size=10, color="#aa2211"),
            row(each(names, card), gap=2),
            canvas(lambda pen: pen.rect(0, 0, 5 + time() % 1, 5), height=5),
            background="#ffffff")
"""


@pytest.mark.parametrize("fails", [False, True], ids=["good ones", "each after one that fails"])
def test_after_ten_saves_a_session_holds_no_more_than_after_one(tmp_path, fails):
    page = Page(tmp_path, MANY).step(2)
    first = None
    for number in range(10):
        if fails:
            page.save(("time = use_time()", "time = use_time(); use_frame(lambda frame: nope)"))
            page.step(2)
            page.save(("time = use_time(); use_frame(lambda frame: nope)", "time = use_time()"))
        page.save((f'"{"one" if number == 0 else f"text {number}"}"', f'"text {number + 1}"'))
        page.step(2)
        first = first or held_by(page)
    assert held_by(page) == first and first["aside"] == 0
    assert page.picture == page.fresh()


def test_after_ten_saves_the_device_keeps_no_more_textures_than_after_one(tmp_path, needs_device):
    page = Page(tmp_path, MANY, "live").step(6)
    kept = []
    for number in range(10):
        page.save((f'"{"one" if number == 0 else f"text {number}"}"', f'"text {number + 1}"'))
        page.step(6)
        gc.collect()
        kept.append(device()._kept())
    assert kept[-1] == kept[0]


def test_what_the_run_before_made_is_let_go_of_once_the_new_one_has_drawn(tmp_path):
    page = Page(tmp_path, """
        class Held:
            pass

        @sketch(size=(20, 20), fps=10)
        def page():
            held = Held()
            hand("held", held)
            dot = box(width=5)

            @use_frame
            def turn(frame):
                dot.width = 5 + (held is None)

            return box(dot)
    """).step()
    held = weakref.ref(HANDED.pop("held")[0])
    owner = weakref.ref(page.live.session.instance.owner)
    page.save(("held = Held()", "held = Held(); held.pad = 1"))
    page.step()
    HANDED.clear()
    assert held() is None and owner() is None


# -- what is equal and may be another all the same ------------------------------


def test_what_an_equal_object_of_the_sketchs_own_draws_is_drawn_by_the_code_there_is_now(tmp_path):
    page = Page(tmp_path, """
        def ink():
            return "#ff0000"

        @dataclass(frozen=True)
        class Bars:
            wide: int

            def __call__(self, pen):
                pen.no_stroke(); pen.fill(ink()); pen.rect(0, 0, self.wide, pen.height)

        @sketch(size=(40, 20), fps=10)
        def page():
            quiet = 1
            return box(canvas(Bars(20), height=10), text("one", font_size=8))
    """).step()
    assert page.live.image.pixel(5, 5)[:3] == (255, 0, 0)
    page.save(('"#ff0000"', '"#00ff00"'), ("quiet = 1", "quiet = 2"))
    page.step()
    assert page.live.image.pixel(5, 5)[:3] == (0, 255, 0) and page.picture == page.fresh()
    page.save(('"#00ff00"', '"#0000ff"'), ("quiet = 2", "quiet = 3; use_frame(lambda frame: nope)"))
    page.step(3)
    assert page.live.image.pixel(5, 5)[:3] == (0, 255, 0)


def test_what_the_pointer_was_over_is_as_it_is_with_no_pointer_over_it_once_a_save_moved_it(tmp_path):
    page = Page(tmp_path, """
        @sketch(size=(40, 40), fps=10)
        def page():
            return box(box(width=20, height=20, margin_left=0, class_name="lit"), box(width=5, height=5, class_name="lit"),
                       stylesheet=[rule(".lit", background="#ff0000"), rule(".lit:hover", background="#00ff00")])
    """.replace("class_name", "classes"))
    page.live.session.pointer(5, 5)
    page.step()
    assert page.live.image.pixel(10, 10)[:3] == (0, 255, 0)
    page.save(("margin_left=0", "margin_left=18"))
    page.step(2)
    assert page.live.image.pixel(25, 10)[:3] == (255, 0, 0)
    page.save(("margin_left=18", "margin_left=1"))
    page.step(2)
    assert page.live.image.pixel(10, 10)[:3] == (0, 255, 0)


HEARING = """
    @sketch(size=(40, 40), fps=10)
    def page():
        quiet = 1
        held = box(width=20, height=20, on_pointer_down=lambda event: note("down"), on_pointer_up=lambda event: note("up"),
                   on_click=lambda event: note("click"), on_pointer_leave=lambda event: note("leave"),
                   on_wheel=lambda event: note(event.delta_y), on_key_up=lambda event: note(event.key))
        return box(held)
"""


@pytest.mark.parametrize("settings", [(), [("fps=10", "fps=20")]], ids=["in its session", "in another"])
def test_what_happened_as_a_version_that_fails_waited_is_handed_on_to_the_one_that_goes_on(tmp_path, settings):
    page = Page(tmp_path, HEARING)
    session = page.live.session
    session.pointer(5, 5, True)
    session.key("a")
    page.step()
    assert page.log == ["down"]
    page.save(("quiet = 1", "quiet = 2; use_frame(lambda frame: nope)"), *settings)
    # One more that has not drawn changes nothing of it.
    page.save(("quiet = 2", "quiet = 3"))
    page.log
    page.live.session.wheel(0, 3)
    page.live.session.pointer(5, 5, False)
    page.live.session.key("a", False)
    page.step()
    assert "nope" in page.live.error and page.live.session is session
    page.log
    page.step()
    assert page.log == [3, "up", "click", "a"]
    session.pointer(5, 5, True)
    session.pointer(5, 5, False)
    session.pointer(30, 30)
    page.step()
    assert page.log == ["down", "up", "click", "leave"]


def test_what_happened_as_a_version_that_draws_waited_is_heard_by_that_alone(tmp_path):
    page = Page(tmp_path, HEARING)
    page.live.session.pointer(5, 5, True)
    page.step()
    page.save(("quiet = 1", "quiet = 2"))
    page.log
    page.live.session.pointer(5, 5, False)
    page.step(2)
    assert page.log == ["up"]
    page.live.session.pointer(5, 5, True)
    page.live.session.pointer(5, 5, False)
    page.step()
    assert page.log == ["down", "up", "click"]


# -- what changes over time -----------------------------------------------------

MOVING = """
    @sketch(size=(40, 20), fps=10)
    def page():
        wide = signal(10)
        hand("wide", wide)
        use_frame(lambda frame: wide())
        return box(box(width=wide, height=10, background="#ff0000", transition="width 1s linear", starting_style=dict(width=0)),
                   box(width=8, height=4, background="#0000ff", transition="width 1s linear"))
"""


def widths(page):
    return [round(each.place.width, 3) for each in page.tree.root.children[0].children]


def test_a_thing_moves_to_what_a_save_gave_it_and_what_is_as_it_was_does_not_come_in_again(tmp_path):
    page = Page(tmp_path, MOVING).step(12)
    assert widths(page) == [10, 8]
    page.save(("width=8", "width=18"))
    page.step(6)
    assert widths(page) == [10, 13]
    page.step(6)
    assert widths(page) == [10, 18]
    # One that a save puts there comes in as on a page opened then.
    page.save(('background="#0000ff", transition="width 1s linear"))',
               'background="#0000ff", transition="width 1s linear"), box(width=10, transition="width 1s linear", starting_style=dict(width=0)))'))
    page.step(6)
    assert widths(page)[:2] == [10, 18] and 0 < widths(page)[2] < 10


def test_a_change_under_way_goes_on_over_a_save_and_has_arrived_after_one_that_fails(tmp_path):
    page = Page(tmp_path, MOVING).step(12)
    HANDED["wide"][-1].set(30)
    page.step(6)
    assert widths(page) == [20, 8]
    page.save(("height=4", "height=5"))
    page.step(2)
    assert widths(page) == [24, 8]
    page.save(("height=5", "height=6"), ("wide = signal(10)", "wide = signal(10); use_frame(lambda frame: nope)"))
    page.step(3)
    assert "nope" in page.live.error and widths(page) == [30, 8]


def test_what_was_on_its_way_out_is_gone_with_the_run_it_was_of(tmp_path):
    page = Page(tmp_path, """
        @sketch(size=(40, 40), fps=10)
        def page():
            names = signal(["a", "b"])
            hand("names", names)
            use_frame(lambda frame: names())

            def bar(name):
                on_cleanup(lambda: note(name))
                return box(width=20, height=5, background="#ff0000", transition="opacity 1s", ending_style=dict(opacity=0))

            return box(each(names, bar), box(width=8, height=4, transition="opacity 1s", ending_style=dict(opacity=0)))
    """).step(2)
    HANDED["names"][-1].set(["a"])
    page.step(3)
    assert len(page.tree.root.children[0].children) == 3 and page.log == []
    page.save((', box(width=8, height=4, transition="opacity 1s", ending_style=dict(opacity=0))', ""))
    page.step()
    assert len(page.tree.root.children[0].children) == 1 and sorted(page.log) == ["a", "b"]
    assert page.live.image.pixel(10, 7) == (0, 0, 0, 0)


# -- where all begins in another session ----------------------------------------


@pytest.mark.parametrize("edit", [("fps=10", "fps=20"), ("def page()", "def other()")], ids=["settings", "another function"])
def test_a_save_of_another_sketch_or_of_other_settings_is_of_another_session(tmp_path, edit):
    page = Page(tmp_path, CARDS).step(2)
    session = page.live.session
    page.save(edit, ('"one"', '"uno"'))
    page.step()
    assert page.live.session is not session and session.instance is None and page.live._outgoing is None
    assert HANDED["time"][-1] is not HANDED["time"][0] and page.live.session.context.tree is not session.context.tree
    if edit[0] == "fps=10":
        assert page.picture == page.fresh()


@pytest.mark.parametrize("wrong", [False, True], ids=["good", "failing"])
def test_other_settings_saved_over_a_version_that_has_not_drawn_leave_the_one_that_did_until_they_have(tmp_path, wrong):
    page = Page(tmp_path, ENDING).step()
    page.log
    session, shown = page.live.session, page.picture
    page.save(*_version(1, 2))
    page.save(*_version(2, 3), ("fps=10", "fps=20"), *([('note("turned 3")', 'note("turned 3"); nope')] if wrong else []))
    assert page.log == ["ended 2"]
    page.step(3)
    if wrong:
        assert page.live.session is session and page.log[-1] == "turned 1" and page.picture == shown
    else:
        assert page.live.session is not session and sorted(page.log[:4]) == ["ended 1", "fell 1", "stood 3", "turned 3"]
        assert page.picture == page.fresh()


def test_a_sketch_that_reads_the_frame_before_begins_with_none_after_a_save(tmp_path, needs_device):
    page = Page(tmp_path, """
        from sigil.compositor import previous, shader
        from sigil.elements import image

        GROWS = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(sample(input0, uv).r + params.gain, 0.0, 0.0, 1.0); }"

        @sketch(size=(20, 20), fps=10)
        def page():
            hand("time", use_time())
            return box(image(shader(GROWS, previous(), gain=0.25), width=20, height=20))
    """, "device").step(2)
    page.live.touch()
    page.step()
    session, shown = page.live.session, page.live.image.pixel(5, 5)[0]
    assert shown > 100
    page.save(("height=20)", "height=19)"))
    page.step()
    assert page.live.session is session and HANDED["time"][0] is HANDED["time"][-1]
    assert page.live.image.pixel(5, 5)[0] == 64 and page.picture == page.fresh()
    page.save(("height=19)", "height=18)"), ('hand("time", use_time())', 'use_frame(lambda frame: nope)'))
    page.step()
    assert "nope" in page.live.error and page.live.image.pixel(5, 5)[0] == 64
    # The one before goes on from the frame it drew last.
    page.step()
    assert page.live.image.pixel(5, 5)[0] == 128


@pytest.mark.parametrize("edits", [
    [('"red"', '"blue"')], [("sphere(1,", "sphere(0.6,")], [("position=(1, 0, 0)", "position=(-1, 0, 0)")],
    [("group(ball)", "group(ball, sphere(0.4, position=(0, 1, 0)))")], [("point_light((0, 0, 4))", "point_light((3, 0, 4))")],
    [("group(ball)", "group()")], [("gain=0.5", "gain=0.9")], [('"#224466"', '"#664422"')],
], ids=["a material", "a shape", "a place", "one more", "a light", "one fewer", "a composition", "what a surface wears"])
def test_what_the_device_draws_of_a_page_saved_over_is_what_it_draws_of_one_opened_then(tmp_path, needs_device, edits):
    page = Page(tmp_path, """
        from sigil.compositor import shader, solid
        from sigil.elements import image
        from sigil.world import cuboid, group, material, point_light, scene, sphere, texture

        DIMS = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(sample(input0, uv).rgb * params.gain * uv.x, 1.0); }"

        @sketch(size=(80, 60), fps=10)
        def page():
            time = use_time()
            worn = texture(solid("#224466"), 8, 8)
            ball = sphere(1, position=(1, 0, 0), material=material("red"))
            shown = scene(group(ball), cuboid(1, 1, 1, position=(-1, -1, 0), material=material(color_texture=worn)), point_light((0, 0, 4)), height=40)
            return box(shown, image(shader(DIMS, solid("#ffaa00"), gain=0.5), width=20, height=8),
                       box(width=computed(lambda: 10 + 10 * time()), height=4, background="#ffffff"))
    """, "device").step(3)
    session, before = page.live.session, page.picture
    page.save(*edits)
    page.step(2)
    assert page.live.session is session and page.picture != before and page.picture == page.fresh()
    page.save(*[(after, once) for once, after in edits])
    page.step(2)
    assert page.picture == page.fresh()


def test_a_list_that_takes_the_place_of_another_shows_what_it_is_given_itself(tmp_path):
    page = Page(tmp_path, """
        @sketch(size=(40, 60), fps=10)
        def page():
            names = signal([5, 6, 7])
            first = each([1, 2], lambda item: box(width=item, height=3, background="#65d0f5"))
            second = each(names, lambda item: box(width=item, height=4, background="#ff0000"))
            third = each(names, lambda item: box(box(width=item, height=8), background="#f9ae0f"))
            return box(first, second, third)
    """).step()
    lines = [line for line in page.source.splitlines() if " = each(" in line]
    page.save((lines[0] + "\n", ""), (lines[1] + "\n" + lines[2], lines[2] + "\n" + lines[1]), ("box(first, second, third)", "box(third, second)"))
    page.step()
    assert page.live.error is None and len(page.tree.root.children[0].children) == 6 and page.picture == page.fresh()


# -- any page, saved any way ----------------------------------------------------


def _part(chance, number, depth=0):
    """A part of a page, as it is written."""
    ink = f'"#{chance.randrange(16 ** 6):06x}"'
    kinds = ["text", "box", "canvas", "own", "rows", "when", "computed"] + (["holder"] * 3 if depth < 2 else [])
    kind = chance.choice(kinds)
    if kind == "text":
        return f'text("part {chance.randrange(5)}", font_size={chance.randrange(6, 12)}, color={ink})'
    if kind == "box":
        return f'box(width={chance.randrange(4, 30)}, height={chance.randrange(3, 9)}, background={ink}, classes="{chance.choice(["a", "b"])}")'
    if kind == "canvas":
        return f'canvas(lambda pen: (pen.fill({ink}), pen.rect(1, 1, {chance.randrange(5, 30)}, 4)), height=6)'
    if kind == "own":
        return f'canvas(Bars({chance.randrange(2)}), height=5)'
    if kind == "rows":
        return f'each({[*range(chance.randrange(4))]}, lambda item: box(width=4 + item, height=3, background={ink}))'
    if kind == "when":
        return f'when(computed(lambda: {chance.choice([True, False])}), lambda: box(width=9, height=4, background={ink}))'
    if kind == "computed":
        return f'box(width=computed(lambda: 5 + level()), height=3, background={ink})'
    inside = ", ".join(_part(chance, number, depth + 1) for _ in range(chance.randrange(1, 4)))
    return f'box({inside}, padding={chance.randrange(3)}, background={ink}{chance.choice(["", ", key=chr(97)"]) if depth == 0 else ""})'


def _written(chance, parts):
    return f"""
        @dataclass(frozen=True)
        class Bars:
            which: int
            def __call__(self, pen):
                pen.fill("#{chance.randrange(16 ** 6):06x}"); pen.rect(0, 0, 10 + {chance.randrange(9)} * self.which, 4)

        @sketch(size=(80, 120), fps=10)
        def page():
            level = signal(1)

            @use_frame
            def turn(frame):
                level.set(3)
                WRONG

            return box({", ".join(each if "key=" not in each or index == 0 else each.replace(", key=chr(97)", "")
                                  for index, each in enumerate(parts))}, background="#ffffff",
                       stylesheet=[rule(".a", border_radius={chance.randrange(4)})])
    """


@pytest.mark.parametrize("seed", range(6))
def test_after_each_of_many_saves_the_picture_is_that_of_a_sketch_opened_then(tmp_path, seed):
    chance = random.Random(seed)
    parts = [_part(chance, 0) for _ in range(6)]
    page = Page(tmp_path, _written(chance, parts).replace("WRONG", "pass")).step(1)
    session = page.live.session
    head = page.source[:page.source.index("@dataclass")]
    for _ in range(12):
        for _ in range(chance.randrange(1, 3)):
            what = chance.choice(["edit", "add", "take", "move"])
            if what == "add":
                parts.insert(chance.randrange(len(parts) + 1), _part(chance, 0))
            elif what == "edit" or len(parts) < 2:
                parts[chance.randrange(len(parts))] = _part(chance, 0)
            elif what == "take":
                parts.pop(chance.randrange(len(parts)))
            else:
                parts.insert(chance.randrange(len(parts)), parts.pop())
        good, shown = head + textwrap.dedent(_written(chance, parts)), page.picture
        if chance.random() < 0.4:
            page.save((page.source, good.replace("WRONG", "nope")))
            page.step(2)
            assert page.live.error is not None and page.picture == shown
        page.save((page.source, good.replace("WRONG", "pass")))
        page.step(chance.randrange(1, 3))
        assert page.live.error is None and page.live.session is session
        assert page.picture == page.fresh()
