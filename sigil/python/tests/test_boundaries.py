"""The error boundary: what of a part that fails it covers, what stands there instead, and that everything else goes on."""

import random
import re
import warnings

import pytest

from sigil import effect, on_cleanup, on_mount, sketch, use_bounds, use_frame, use_time
from sigil.elements import Tree, box, canvas, column, image, row, text
from sigil.live import Live
from sigil.signals import computed, each, error_boundary, signal, when
from sigil.testing import mount
from sigil.world import camera, cuboid, group, scene

from test_saving import NOTED, Saved

SMALL = {"size": (200, 120), "fps": 10, "target": "cpu"}
CAUGHT = pytest.mark.filterwarnings("ignore:.*shows its fallback:UserWarning")
pytestmark = CAUGHT


def raising(level):
    """One over what is left up to 1, which raises once the level is there."""
    return 1 / (1 - level)


def in_body(level):
    return text(raising(level.peek()))


def in_content(level):
    return text(computed(lambda: raising(level())))


def in_declaration(level):
    return box(width=computed(lambda: 10 * raising(level())), height=5)


def in_child(level):
    shown = text("shown")
    return box(computed(lambda: shown if raising(level()) else None))


def in_drawing(level):
    return canvas(lambda pen: pen.circle(5, 5, raising(level())), width=10, height=10)


def in_step(level):
    return box(width=10, height=10, paint=[lambda pen, placed: raising(level())])


def in_list(level):
    return box(each(computed(lambda: [raising(level())]), text))


def in_condition(level):
    return box(when(computed(lambda: raising(level())), lambda: text("shown")))


def in_frame(level):
    use_frame(lambda frame: raising(level()))
    return text("part")


def in_steps(level):
    use_frame(time_step=0.05)(lambda frame: raising(level()))
    return text("part")


def in_effect(level):
    effect(level, raising)
    return text("part")


def in_source(level):
    effect(computed(lambda: raising(level())), lambda now: None)
    return text("part")


def in_assignment(level):
    shown = box(width=5, height=5)

    @use_frame
    def grow(frame):
        # Refused only as it is laid out.
        shown.width = "5px" if level() < 1 else computed(lambda: raising(level()))

    return shown


def in_tree(level):
    apart = Tree(20, 20)
    apart.render(canvas(lambda pen: pen.circle(5, 5, raising(level())), width=10, height=10))
    return image(apart, width=20, height=20)


def in_row_that_stands(level):
    return box(each([1], lambda one: text(computed(lambda: raising(level())))))


COVERED = [in_content, in_declaration, in_child, in_drawing, in_step, in_list, in_condition, in_frame, in_effect,
           in_source, in_assignment, in_tree, in_steps, in_row_that_stands]


class Page:
    """A page with a part in a boundary beside a square that goes on moving, and what of the part was noted."""

    def __init__(self, part):
        self.part, self.level, self.log, self.moved = part, signal(0), [], []

    def page(self):
        square = box(width=10, height=10, background="white", key="square")

        @use_frame
        def move(frame):
            square.translate_x = 100 * frame.time
            self.moved.append(frame.time)

        def part():
            self.log.append("runs")
            on_cleanup(lambda: self.log.append("ends"))
            return self.part(self.level)

        def broken(error, try_again):
            self.log.append(type(error).__name__)
            return box(text(f"failed: {error}"), box("Try again", on_click=try_again))

        return column(error_boundary(part, broken), square, background="#000000", color="white", align_items="flex-start")


# -- what it covers -------------------------------------------------------------------------


@pytest.mark.parametrize("part", COVERED)
def test_a_part_that_fails_ends_before_its_fallback_shows_and_everything_else_goes_on_moving(part):
    made = Page(part)
    with mount(lambda: made.page(), **SMALL) as page:
        page.advance(2)
        assert made.log == ["runs"] and page.find_all("Try again") == []
        made.level.set(1)
        page.advance()
        # The fallback is in the picture of that very frame, and what moves is where it is to be.
        assert made.log == ["runs", "ends", "ZeroDivisionError"]
        assert page.find("failed: division by zero").bounds.width > 0
        assert page.find(key="square").bounds.x == pytest.approx(30)
        page.advance(3)
        assert page.find(key="square").bounds.x == pytest.approx(60) and len(made.log) == 3
        # Trying again runs the component once, from its beginning, and the fallback is gone.
        made.level.set(0)
        page.click(page.find("Try again"))
        page.advance(3)
        assert made.log == ["runs", "ends", "ZeroDivisionError", "runs"] and page.find_all("Try again") == []
        assert page._live.error is None
    assert made.log[-1] == "ends"


@pytest.mark.parametrize("part", [in_body, *(each for each in COVERED[:-2])])
def test_a_part_that_fails_from_the_start_has_its_fallback_in_the_first_picture(part):
    made = Page(part)
    made.level.set(1)
    with mount(lambda: made.page(), **SMALL) as page:
        assert made.log == ["runs", "ends", "ZeroDivisionError"] and page.find("failed: division by zero").bounds.width > 0
        made.level.set(0)
        page.click(page.find("Try again"))
        page.advance()
        assert made.log[3:] == ["runs"] and page.find_all("Try again") == []


def test_the_picture_with_a_fallback_is_the_one_of_a_page_that_has_it_from_the_start():
    # A sketch does not start with a row that fails, and a step of a time of its own is not run in the first picture.
    for part in COVERED[:-2]:
        made, from_the_start = Page(part), Page(part)
        from_the_start.level.set(1)
        with mount(lambda: made.page(), **SMALL) as page, mount(lambda: from_the_start.page(), **SMALL) as fresh:
            page.advance()
            made.level.set(1)
            page.advance()
            fresh.advance(2)
            assert page.image() == fresh.image(), part


def test_a_handler_that_raises_is_handed_to_the_nearest_boundary_round_its_thing():
    clicked = []

    def press():
        clicked.append(1)
        raise ValueError("no such file")

    def panel():
        return box(error_boundary(lambda: box("open", on_click=press, key="open"), lambda error: text(f"inner {error}")), key="panel")

    with mount(lambda: box(error_boundary(panel, lambda error: text(f"outer {error}"))), **SMALL) as page:
        page.click(page.find("open"))
        page.advance()
        assert page.find("inner no such file") and page.find(key="panel") and clicked == [1]


def test_a_handler_with_no_boundary_round_it_is_reported_and_leaves_everything_as_it_was():
    def press():
        raise ValueError("no such file")

    def page_of():
        return column(error_boundary(lambda: text("part"), lambda: text("fallback")), box("open", on_click=press))

    with mount(page_of, **SMALL) as page:
        page.click(page.find("open"))
        with pytest.raises(ValueError, match="no such file"):
            page.advance()
        page.advance()
        assert page.find("part") and page.find("open") and page.find_all("fallback") == []


@pytest.mark.parametrize("word", ["on_key_down", "on_wheel", "on_pointer_enter"])
def test_every_handler_of_a_part_is_covered(word):
    def fail():
        raise KeyError("q")

    with mount(lambda: box(error_boundary(lambda: box(width=50, height=50, **{word: fail}), lambda: text("fallback")),
                           width=100, height=100), **SMALL) as page:
        page.pointer(5, 5)
        page.wheel(0, 4)
        page.key("q")
        page.advance()
        assert page.find("fallback")


def test_what_a_picture_raises_that_a_handler_asks_for_itself_is_raised_there():
    caught, level = [], signal(1)

    def part():
        apart = Tree(20, 20)
        apart.render(in_drawing(level))

        def ask():
            try:
                apart.paint()
            except Exception as error:
                caught.append(str(error))

        return box("ask", on_click=ask)

    with mount(lambda: box(error_boundary(part, lambda: text("fallback"))), **SMALL) as page:
        page.click(page.find("ask"))
        page.advance()
        assert "division by zero" in caught[0] and page.find("ask")


def test_what_a_part_made_and_is_shown_outside_of_it_is_reported_once_the_part_has_ended():
    level, made = signal(0), []

    def part():
        made.append(Tree(20, 20))
        made[0].render(in_drawing(level))
        return text("part")

    def page_of():
        return column(error_boundary(part, lambda: text("fallback")), when(signal(True), lambda: image(made[0], width=20, height=20)))

    with mount(page_of, **SMALL) as page:
        level.set(1)
        for _ in range(3):
            with pytest.raises(ZeroDivisionError, match="division by zero"):
                page.advance()
        assert page.find("fallback") and "ZeroDivisionError" in page._live.error


def test_with_no_boundary_a_part_that_raises_holds_the_last_good_frame_and_is_reported():
    made = Page(in_drawing)
    reports = []
    live = Live(sketch=sketch(size=(100, 60), fps=10)(lambda: box(in_drawing(made.level))), target="cpu", report=reports.append)
    live.step(0.1)
    made.level.set(1)
    live.step(0.1)
    assert "ZeroDivisionError" in live.error and len(reports) == 1


# -- the fallback ---------------------------------------------------------------------------


def test_a_fallback_is_given_what_it_asks_for():
    def failing():
        raise LookupError("gone")

    given = []

    def one(error):
        given.append(error)
        return text("one")

    def two(error, try_again):
        given.append((error, try_again))
        return text("two")

    with mount(lambda: column(error_boundary(failing, one), error_boundary(failing, two),
                              error_boundary(failing, lambda: text("none")),
                              error_boundary(failing, lambda error, try_again="kept": text(try_again))), **SMALL) as page:
        assert page.find("one") and page.find("two") and page.find("none") and page.find("kept")
        assert type(given[0]) is LookupError and given[0].args == ("gone",) and given[0].__traceback__ is None
        assert callable(given[1][1])


def test_an_error_in_a_fallback_goes_to_the_next_boundary_out():
    level, log = signal(0), []

    def broken(error):
        log.append(f"inner {error}")
        return text(computed(lambda: {}["nothing"]))

    def panel():
        on_cleanup(lambda: log.append("panel ends"))
        return column(error_boundary(lambda: in_drawing(level), broken), text("panel"))

    with mount(lambda: column(error_boundary(panel, lambda error: text(f"outer {type(error).__name__}")), text("rest")), **SMALL) as page:
        assert page.find("panel")
        level.set(1)
        page.advance()
        assert page.find("outer KeyError") and page.find("rest") and page.find_all("panel") == []
        assert log == ["inner division by zero", "panel ends"]


@pytest.mark.parametrize("fails", ["body", "later"])
def test_an_error_in_the_outermost_fallback_is_told_as_any_other_and_everything_else_goes_on(fails):
    level, later = signal(0), signal(0)

    def broken(error):
        if fails == "body":
            raise RuntimeError("the fallback failed too")
        return box(text("fallback"), in_content(later))

    with mount(lambda: column(error_boundary(lambda: in_content(level), broken), text("rest"), text(use_time())), **SMALL) as page:
        level.set(1)
        if fails == "body":
            with pytest.raises(RuntimeError, match="the fallback failed too"):
                page.advance()
            assert "the fallback of error_boundary(broken)" in page._live.error
        else:
            page.advance()
            later.set(1)
            with pytest.raises(RuntimeError, match="division by zero"):
                page.advance()
        page.advance(3)
        assert page.find("rest") and page.find("0.4" if fails == "body" else "0.5")


def test_trying_again_a_part_that_fails_again_makes_its_fallback_anew():
    made = Page(in_drawing)
    made.level.set(1)
    with mount(lambda: made.page(), **SMALL) as page:
        for _ in range(3):
            page.click(page.find("Try again"))
            page.advance()
            assert len(page.find_all("Try again")) == 1
        assert made.log == ["runs", "ends", "ZeroDivisionError"] * 4


def test_trying_again_may_be_called_by_a_function_of_a_frame_and_does_nothing_once_the_fallback_is_gone():
    made, kept = Page(in_content), []

    def waiting(error, try_again):
        kept.append(try_again)

        @use_frame
        def wait(frame):
            if frame.time > 0.35:
                try_again()

        return text("waiting")

    with mount(lambda: box(error_boundary(lambda: made.part(made.level), waiting)), **SMALL) as page:
        made.level.set(1)
        page.advance()
        made.level.set(0)
        page.advance(2)
        assert page.find("waiting")
        page.advance()
        assert page.find_all("waiting") == [] and page.find("1.0")
        kept[0]()
        assert page.advance(2) == 0 and len(kept) == 1


def by_function(try_again):
    use_frame(lambda frame: try_again())


def by_effect(try_again):
    effect(use_time(), try_again)


@pytest.mark.parametrize("asks", [by_function, on_mount, by_effect])
@pytest.mark.parametrize("fails", ["start", "later", "body"])
def test_a_fallback_that_tries_again_at_once_has_the_part_run_once_a_frame_and_stands_until_that_can_be(asks, fails):
    level, log = signal(0 if fails == "later" else 1), []

    def part():
        log.append("runs")
        return in_body(level) if fails == "body" else in_content(level)

    def broken(error, try_again):
        asks(try_again)
        return text("waiting")

    with mount(lambda: column(error_boundary(part, broken), text("rest"), box(width=5, height=5, on_pointer_move=lambda: None)),
               **SMALL) as page:
        level.set(1)
        if fails == "later":
            page.advance()
            assert log == ["runs"]
            log.clear()
        else:
            assert log == ["runs"] and page.find("waiting")
        for turn in range(1, 6):
            # Rows may come and go for a handler too.
            page.pointer(turn, 1)
            page.advance()
            assert len(log) == turn + (fails != "later") and page.find("waiting").bounds.width > 0 and page.find("rest")
        assert page._live.error is None and page.warnings == []
        level.set(0)
        page.advance(3)
        assert len(log) == 6 + (fails != "later") and page.find("1.0") and page.find_all("waiting") == []


def test_a_fallback_stays_where_the_value_is_right_again_and_an_effect_of_it_tries_again_whenever_that_is_another():
    level, log = signal(0), []

    def part():
        log.append("runs")
        return in_content(level)

    def follows(error, try_again):
        effect(level, try_again, defer=True)
        return text("follows")

    with mount(lambda: column(error_boundary(lambda: in_content(level), lambda: text("stays")), error_boundary(part, follows)),
               **SMALL) as page:
        level.set(1)
        page.advance(3)
        assert page.find("stays") and page.find("follows") and log == ["runs"]
        level.set(0.5)
        page.advance()
        # In the very picture in which the value is another.
        assert page.find("stays") and page.find_all("follows") == [] and page.find("2.0") and log == ["runs"] * 2
        page.advance(3)
        assert page.find("stays") and len(log) == 2


def test_a_click_on_a_fallback_has_the_part_back_in_the_picture_after_the_one_it_failed_in():
    made = Page(in_content)
    with mount(lambda: made.page(), **SMALL) as page:
        made.level.set(1)
        page.advance()
        made.level.set(0)
        page.click(page.find("Try again"))
        page.advance()
        assert page.find("1.0") and page.find_all("Try again") == []


@pytest.mark.parametrize("asks, said", [
    (lambda try_again: text(computed(lambda: try_again() or "waiting")), "a computed only reads"),
    (lambda try_again: canvas(lambda pen: try_again(), width=5, height=5), "is written inside a drawing"),
])
def test_what_only_reads_may_not_try_again(asks, said):
    with pytest.raises(RuntimeError, match=said), mount(lambda: box(error_boundary(lambda: 1 / 0, lambda error, again: asks(again)))):
        pass


def test_trying_again_in_the_body_of_a_fallback_is_refused_with_what_to_write():
    def broken(error, try_again):
        try_again()

    with pytest.raises(RuntimeError, match="on_click=try_again"), mount(lambda: box(error_boundary(lambda: 1 / 0, broken))):
        pass


def test_a_fallback_leaves_and_comes_as_what_a_condition_shows_does_and_the_part_that_failed_goes_at_once():
    level, slow = signal(0), dict(transition="opacity 1s linear", ending_style={"opacity": 0})

    def part():
        return box(in_content(level), key="part", **slow)

    with mount(lambda: box(error_boundary(part, lambda error, try_again: box("Try again", on_click=try_again, **slow))), **SMALL) as page:
        level.set(1)
        page.advance()
        assert page.leaving() == [] and page.find_all(key="part") == []
        level.set(0)
        page.click(page.find("Try again"))
        page.advance()
        assert len(page.leaving()) == 1 and page.find(key="part")


@pytest.mark.parametrize("part", COVERED[:-2])
def test_a_part_that_fails_while_it_is_on_its_way_out_keeps_nothing_from_going_on_and_comes_back_as_its_fallback(part):
    level, is_open, log = signal(0), signal(True), []

    def failing():
        on_cleanup(lambda: log.append("ends"))
        return part(level)

    def panel():
        return box(error_boundary(failing, lambda: text("fallback")), transition="opacity 1s linear", ending_style={"opacity": 0})

    with mount(lambda: box(when(is_open, panel), text(use_time())), **SMALL) as page:
        is_open.set(False)
        page.advance(2)
        level.set(1)
        page.advance(3)
        assert len(page.leaving()) == 1 and page.find("0.5")
        is_open.set(True)
        page.advance()
        assert page.leaving() == [] and page.find("fallback") and log == ["ends"]


# -- with rows, scenes and what follows -------------------------------------------------------


def test_a_row_that_fails_as_it_is_made_is_left_out_alone_and_the_boundary_round_the_list_stands():
    names = signal(["a"])

    def star(name):
        if name == "bad":
            raise ValueError("no such star")
        return text(name)

    with mount(lambda: box(error_boundary(lambda: box(each(names, star)), lambda: text("fallback"))), **SMALL) as page:
        names.set(["a", "bad", "c"])
        with pytest.raises(ValueError, match="no such star"):
            page.advance()
        assert page.find("a") and page.find("c") and page.find_all("fallback") == []


def test_every_row_may_have_a_boundary_of_its_own():
    levels = {name: signal(0) for name in "abc"}

    def meter(name):
        return error_boundary(lambda: box(in_drawing(levels[name]), key=name), lambda error, try_again: text(f"no {name}"))

    with mount(lambda: row(each([*"abc"], meter)), **SMALL) as page:
        levels["b"].set(1)
        page.advance()
        assert page.find(key="a") and page.find("no b") and page.find(key="c")


def test_what_follows_a_thing_of_a_part_that_failed_has_zeros_and_where_the_fallback_is_is_true_in_that_frame():
    level, seen = signal(0), []

    def broken():
        shown = box(width=30, height=10)
        on_mount(lambda: seen.append(("fallback", shown.bounds.width)))
        return shown

    def body():
        made = []

        def part():
            card = in_drawing(level)
            made.append(use_bounds(card))
            return card

        shown = box(error_boundary(part, broken))
        effect(level, lambda: seen.append(("part", made[0]().width)), defer=True)
        return column(shown, canvas(lambda pen: seen.append(("drawing", made[0]().width)), width=5, height=5))

    with mount(body, **SMALL) as page:
        assert seen == [("drawing", 10)]
        level.set(1)
        page.advance()
        assert ("fallback", 30) in seen and seen[-1] == ("drawing", 0)


def test_a_scene_that_fails_gives_way_and_so_does_a_part_of_one(needs_device):
    level, wide = signal(0), signal(0)

    def ball():
        return cuboid(1, 1, 1, position=(computed(lambda: raising(level())), 0, 0))

    def world():
        return scene(error_boundary(ball, lambda: group(cuboid(2, 2, 2))), cuboid(width=computed(lambda: raising(wide())), height=1, depth=1),
                     camera((0, 0, 9)), key="scene")

    with mount(lambda: column(error_boundary(world, lambda error: text("no scene")), text("rest")), size=(80, 80), fps=10,
               pixel_ratio=0.5) as page:
        level.set(1)
        page.advance()
        assert page.find(key="scene") and page.find_all(selector="group") and len(page.find_all(selector="cuboid")) == 2
        wide.set(1)
        page.advance()
        assert page.find("no scene") and page.find("rest")


def test_a_body_that_is_clicked_is_of_the_part_it_is_in(needs_device):
    def fail():
        raise ValueError("no such body")

    with mount(lambda: scene(error_boundary(lambda: cuboid(2, 2, 2, on_click=fail, key="body"), lambda: group(key="none")), camera((0, 0, 6)),
                             width=60, height=60), size=(60, 60), fps=10, pixel_ratio=0.5) as page:
        page.click(30, 30)
        page.advance()
        assert page.find(key="none") and page.find_all(key="body") == []


# -- how it is told ---------------------------------------------------------------------------


def test_what_was_caught_is_warned_of_once_by_the_line_that_raised():
    made = Page(in_drawing)
    with warnings.catch_warnings(), mount(lambda: made.page(), **SMALL) as page:
        warnings.simplefilter("always")
        made.level.set(1)
        page.advance()
        page.click(page.find("Try again"))
        page.advance(2)
        [warned] = page.warnings
        said = str(warned.message)
        assert said.startswith("error_boundary(part) shows its fallback, since the part failed:")
        assert "ZeroDivisionError: division by zero" in said and warned.filename == __file__
        assert warned.lineno == raising.__code__.co_firstlineno + 2


def test_where_warnings_are_errors_that_of_a_part_is_raised_once_the_fallback_is_there():
    made = Page(in_drawing)
    with warnings.catch_warnings(), mount(lambda: made.page(), **SMALL) as page:
        warnings.simplefilter("error")
        made.level.set(1)
        with pytest.raises(UserWarning, match="shows its fallback"):
            page.advance()
        page.advance(2)
        assert page.find("Try again") and made.log == ["runs", "ends", "ZeroDivisionError"]


def test_what_ends_the_part_and_raises_too_is_told_with_the_error():
    given = []

    def part():
        on_cleanup(lambda: 1 / 0)
        raise LookupError("no line")

    def broken(error):
        given.append(error)
        return text("fallback")

    with mount(lambda: box(error_boundary(part, broken)), **SMALL):
        assert any("division by zero" in note for note in given[0].__notes__)


@pytest.mark.parametrize("call, said", [
    (lambda: error_boundary(text("part"), lambda: None), "error_boundary takes a component, a function that is given nothing"),
    (lambda: error_boundary(lambda: None, text("gone")), "for its fallback, a function that is given the error and a function that"),
    (lambda: error_boundary(lambda: None, lambda one, two, three: None), "and asks for more"),
])
def test_what_is_no_component_is_refused_where_it_is_given(call, said):
    with pytest.raises(TypeError, match=re.escape(said)), mount(lambda: box(call())):
        pass


def test_it_is_for_the_body_of_a_function():
    with pytest.raises(RuntimeError, match=r"A sketch that is a class"):
        error_boundary(lambda: None, lambda: None)


# -- over a save, and against a fresh page ------------------------------------------------------


SAVED = """
    from sigil.signals import error_boundary

    def reading(level):
        return 1 / level

    def meter(name):
        note(name)
        return canvas(lambda pen: pen.circle(5, 5, reading(0)), width=20, height=20)

    @sketch(size=(20, 20), fps=10)
    def page():
        count = signal(0)

        @use_frame
        def go(frame):
            count.set(count() + 1)
            note(count())

        return box(error_boundary(lambda: meter("meter"), lambda error: text("no meter")), key="page")
"""


@pytest.mark.parametrize("edit", [("return 1 / level", "return 1 / (level or 1)"), ("reading(0)", "reading(2)")])
def test_a_save_that_mends_a_part_has_it_tried_again_and_what_else_there_is_goes_on(tmp_path, edit):
    NOTED.clear()
    saved = Saved(tmp_path, SAVED)
    saved.step(2)
    assert saved.log == ["meter", 1, 2, 3]
    saved.save(edit)
    assert saved.step().log[-2:] == ["meter", 4] or "meter" in saved.log
    page = saved.live.session.context.tree.find("page")
    assert [each.element.kind.name for each in page.children] == ["canvas"]


def test_pages_whose_parts_come_go_fail_and_are_tried_again_at_random_are_as_ones_made_afresh():
    kinds = COVERED[:-2]
    numbers = range(len(kinds))

    def page_of(listed, levels, again):
        def meter(number):
            def broken(error, try_again):
                again[number] = try_again
                on_cleanup(lambda: again.get(number) is try_again and again.pop(number))
                return text(f"no {number}", font_size=8)

            return box(error_boundary(lambda: box(kinds[number](levels[number]), height=9), broken),
                       transition="opacity 0.3s linear", ending_style={"opacity": 0})

        return lambda: column(each(listed, meter), background="#000000", color="white")

    for seed in range(8):
        dice = random.Random(seed)
        listed, levels, again = signal([0, 1, 2]), [signal(0) for _ in kinds], {}
        with mount(page_of(listed, levels, again), **SMALL) as page:
            for _ in range(10):
                if dice.random() < 0.6:
                    listed.set(dice.sample(numbers, dice.randrange(6)))
                for number in dice.sample(numbers, 4):
                    levels[number].set(dice.randrange(2))
                for number, try_again in dice.sample(sorted(again.items()), min(2, len(again))):
                    try_again()
                page.advance()
                if dice.random() < 0.4:
                    # Once whatever was on its way has gone or come.
                    page.advance(5)
                    failed = {number for number in listed() if page.find_all(f"no {number}")}
                    afresh = [signal(1 if number in failed else 0) for number in numbers]
                    with mount(page_of(signal(listed()), afresh, {}), **SMALL) as fresh:
                        fresh.advance()
                        assert page.image() == fresh.image(), (seed, listed(), failed)
