"""Where a thing is seen as a live value, ``use_bounds``: when it is told, what follows it, how often it goes round, and when it ends."""

import pathlib
import random
import warnings
from itertools import pairwise

import pytest

import sigil
from sigil import Session, route, sketch, use_bounds, use_frame
from sigil.arrange import Rectangle
from sigil.elements import Tree, box, canvas, image, row, text
from sigil.signals import computed, each, signal, when
from sigil.testing import mount
from sigil.world import cuboid, group

SKETCHES = pathlib.Path(__file__).resolve().parents[2] / "sketches"
SIZE = (300, 200)
GONE = Rectangle(0, 0, 0, 0)


def mounted(body, **given):
    return mount(body, size=SIZE, fps=10, **given)


# -- the promise, and its exception --------------------------------------------------------


def test_an_answer_holds_what_was_written_before_it_and_what_follows_use_bounds_stands_as_the_last_picture_had_it():
    said, shown = [], []

    def body():
        card, direct = box(width=60, height=20), signal(20)
        at = use_bounds(card)
        follows, bar = box(width=direct, height=5), box(width=computed(lambda: at().width / 2), height=5)

        @use_frame
        def write(frame):
            if frame.time > 0:
                card.width = 120
                direct.set(60)
                said.append((card.bounds.width, follows.bounds.width, bar.bounds.width, at().width))
                # The way out is to work from the thing itself.
                said.append(card.bounds.width / 2)
        shown.extend((card, follows, bar))
        return box(card, follows, bar, align_items="flex-start")

    with mounted(body) as page:
        assert [each.bounds.width for each in shown] == [60, 20, 30]
        page.advance()
        assert said == [(120, 60, 30, 60), 60]
        assert [each.bounds.width for each in shown] == [120, 60, 60]


def test_it_is_told_of_every_way_a_thing_moves_in_the_picture_that_shows_it():
    """By an assignment, by a transform of what it is in, by its transition, by a sibling that grows and by the frame's size."""
    seen = []

    def body():
        grows = box(height=10)
        card = box(width="50%", height=20, transition="opacity 1s, scale 300ms linear")
        holder = box(card)
        at = use_bounds(card)
        mark = box(position="absolute", left=computed(lambda: at().x), top=computed(lambda: at().y),
                   width=computed(lambda: at().width), height=computed(lambda: at().height))

        @use_frame
        def move(frame):
            step = round(frame.time * 10)
            grows.height = 10 + 10 * (step // 2)
            holder.rotate = 0.1 * (step // 3)
            card.scale = 1 if step < 4 else 0.5
        seen.extend((card, mark))
        return box(grows, holder, mark)

    with mounted(body) as page:
        places = set()
        for _ in range(12):
            card, mark = seen
            # A layout puts a box on whole units.
            assert mark.place[:4] == pytest.approx(tuple(card.bounds), abs=1) and card.bounds.width > 0
            places.add(mark.place[:4])
            page.advance()
    assert len(places) > 8


def test_the_first_picture_of_what_follows_is_where_it_belongs_whatever_its_transition():
    def body():
        card = box(width=100, height=20)
        at = use_bounds(card)
        return box(card, box(key="bar", width=computed(lambda: at().width / 2), height=5, transition="width 1s linear"),
                   align_items="flex-start")

    with mounted(body) as page:
        bar = page.find(key="bar")
        assert bar.bounds.width == 50
        page.advance()
        assert bar.bounds.width == 50


# -- the rounds ----------------------------------------------------------------------------


@pytest.mark.parametrize("length", [12, 130])
def test_a_chain_of_siblings_each_as_wide_as_the_one_before_it_and_one_more_is_right_in_the_first_picture(length):
    links = []

    def body():
        links.append(box(width=5, height=1))
        for _ in range(length):
            before = use_bounds(links[-1])
            links.append(box(width=computed(lambda before=before: before().width + 1), height=1))
        return box(links, align_items="flex-start")

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with mounted(body) as page:
            assert [link.bounds.width for link in links] == [5 + number for number in range(length + 1)]
            counted = page.counts
            page.advance(3)
            assert page.counts.arranged == counted.arranged


def test_two_that_move_each_other_and_come_to_rest_do_so_in_one_picture_and_say_nothing():
    def body():
        one, other = box(height=10), box(height=10)
        at, to = use_bounds(one), use_bounds(other)
        one.width, other.width = computed(lambda: 40 + round(to().width) // 2), computed(lambda: round(at().width) // 2)
        return row(one, other, key="holder")

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with mounted(body) as page:
            one, other = page.find(key="holder").children
            width = one.bounds.width
            assert width == 40 + other.bounds.width // 2 and other.bounds.width == width // 2 > 20


def line_of(warning, text):
    """Whether a warning is of a line of this file with some text in it."""
    return warning.filename == __file__ and text in pathlib.Path(__file__).read_text(encoding="utf-8").split("\n")[warning.lineno - 1]


def test_a_loop_that_never_comes_to_rest_ends_with_one_warning_that_names_each_with_the_line_that_asked_for_it():
    def body():
        still = box(width=10, height=10)
        one, other = box(width=10, height=10), box(height=10)
        use_bounds(still)
        at = use_bounds(one)
        to = use_bounds(other)
        one.width, other.width = computed(lambda: to().width + 1), computed(lambda: at().width + 1)
        return box(still, one, other, align_items="flex-start")

    with pytest.warns(UserWarning) as warned, mounted(body) as page:
        arranged = [page.counts.arranged]
        for _ in range(3):
            page.advance()
            page.image()
            arranged.append(page.counts.arranged)
    said, = [str(each.message) for each in warned]
    line = warned[0].lineno
    assert said.startswith(f"use_bounds(<box with 0 children>) on line {line} and use_bounds(<box with 0 children>) on line {line + 1} "
                           "had not come to rest after 100 rounds of one frame")
    assert line_of(warned[0], "use_bounds(one)")
    # It goes round once for each frame, however often that is asked for its picture.
    assert 100 <= arranged[0] <= 105 and all(99 <= after - before <= 101 for before, after in pairwise(arranged))


def test_a_chain_that_comes_to_rest_late_is_not_said_never_to_and_does_in_the_next_frame():
    def body():
        one, other = box(height=10), box(height=10)
        at, to = use_bounds(one), use_bounds(other)
        one.width, other.width = computed(lambda: 10 + to().width), computed(lambda: at().width * 0.95)
        return box(one, other, align_items="flex-start")

    with pytest.warns(UserWarning, match="had not come to rest after 100 rounds") as warned, mounted(body) as page:
        assert page.advance() == 1
        one, other = page.children()[0].children
        assert one.bounds.width == 10 + other.bounds.width > 180
        assert page.advance() == 0
    assert "never" not in str(warned[0].message)


def test_of_many_that_never_come_to_rest_the_first_are_named_and_the_others_counted():
    def body():
        links = [box(height=1, key=name) for name in "abcdefghi"]
        places = [use_bounds(link) for link in links]
        for link, before in zip(links, places[-1:] + places[:-1]):
            link.width = computed(lambda before=before: before().width + 1)
        return box(links, align_items="flex-start")

    with pytest.warns(UserWarning, match="and 3 more had not come to rest") as warned, mounted(body):
        pass
    assert len(warned) == 1


def test_a_loop_that_begins_after_a_save_moved_its_lines_is_warned_of_by_where_they_are_now(tmp_path):
    from test_saving import Saved
    page = Saved(tmp_path, """
        from sigil import use_bounds

        def ink():
            return "#ff0000"

        @sketch
        def page():
            chases = signal(False)
            card = box(height=10)
            at = use_bounds(card)
            card.width = computed(lambda: at().width + 1 if chases() else 10)

            @use_frame
            def change(frame):
                chases.set(frame.time > 0.35)

            return box(card, background=computed(ink))
    """)
    page.save(('    return "#ff0000"', '    # Another\n    # and another.\n    return "#00ff00"'))
    with pytest.warns(UserWarning, match="had not come to rest") as warned:
        page.step(5)
    line = page.source.splitlines().index("    at = use_bounds(card)") + 1
    assert [(each.filename, each.lineno) for each in warned] == [(str(page.path), line)]
    assert f"on line {line} had not" in str(warned[0].message)


# -- lists, conditions and drawings that follow -----------------------------------------------


def test_the_rows_of_a_list_and_a_condition_that_follow_come_in_the_picture_that_moved_them_with_their_functions_called():
    called, dots = [], []

    def body():
        card = box(width=20, height=10)
        at = use_bounds(card)

        def dot(number):
            made = box(width=1, height=1)
            dots.append(made)

            @use_frame
            def put(frame):
                made.width = 5
                called.append((number, round(frame.time, 1)))
            return made

        @use_frame
        def grow(frame):
            card.width = 20 + 100 * frame.time
        return box(card, row(each(computed(lambda: [*range(int(at().width // 10))]), dot)),
                   when(computed(lambda: at().width > 35), lambda: text("wide")))

    with mounted(body) as page:
        for count in (2, 3, 4):
            assert [each.bounds.width for each in dots] == [5] * count
            assert len(page.find_all("wide")) == (count == 4)
            page.advance()
    assert called[:3] == [(0, 0.0), (1, 0.0), (0, 0.1)] and called[4] == (2, 0.1)


def test_a_drawing_that_reads_it_is_run_again_only_as_it_moves_and_a_frame_where_nothing_did_is_no_picture():
    ran = []

    def body():
        card = box(width=20, height=20)
        at = use_bounds(card)

        def mark(pen):
            ran.append(at())
            pen.no_stroke()
            pen.fill("#ffffff")
            pen.rect(*at())

        @use_frame
        def move(frame):
            card.translate_x = 40 if frame.time > 0.35 else 0
        return box(canvas(mark, position="absolute", inset=0), card, background="#000000")

    with mounted(body, target="cpu") as page:
        # Once it is known where the card is, and not before that.
        assert ran == [(0, 0, 20, 20)] and page.image().pixel(10, 10)[0] == 255
        arranged = page.counts.arranged
        assert page.advance(3) == 0 and page.advance(3) == 1
        assert ran == [(0, 0, 20, 20), (40, 0, 20, 20)] and page.image().pixel(50, 10)[0] == 255
        assert page.counts.arranged == arranged


def test_a_frame_in_which_nobody_asks_for_one_measures_nothing(monkeypatch):
    from sigil.elements import measuring

    def body():
        card = box(width=20, height=20)

        @use_frame
        def move(frame):
            card.translate_x += 1
        return box(card)

    asked = []
    seen = measuring.bounds
    monkeypatch.setattr(measuring, "bounds", lambda placed: asked.append(placed) or seen(placed))
    with mounted(body) as page:
        arranged = page.counts.arranged
        page.advance(3)
        assert not asked and page.counts.arranged == arranged


# -- a thing that is not there ----------------------------------------------------------------


def test_it_is_zeros_before_a_thing_is_there_and_after_it_has_gone_and_where_it_is_seen_while_it_leaves():
    said = []

    def body():
        there = signal(False)
        card = box(width=60, height=20, transition="scale 300ms linear", ending_style=dict(scale=0), transform_origin=(0, 0))
        at = use_bounds(card)

        @use_frame
        def turn(frame):
            step = round(frame.time * 10)
            there.set(1 <= step < 3 or step >= 8)
            said.append(at())
        return box(when(there, lambda: card), align_items="flex-start")

    with mounted(body) as page:
        page.advance(10)
    # Each is of the picture before: there from 1 on, leaving from 3 on, gone at 6, and there again from 8 on.
    assert [each.width for each in said] == pytest.approx([0, 0, 60, 60, 60, 40, 20, 0, 0, 60, 60])
    assert said[0] == said[7] == GONE


def test_a_thing_that_has_gone_and_one_that_never_came_give_the_same_picture():
    def page(steps):
        def body():
            there = signal(steps[0])
            card = box(width=60, height=20)
            at = use_bounds(card)
            use_frame(lambda frame: there.set(steps[min(round(frame.time * 10), len(steps) - 1)]))
            return box(when(there, lambda: card), box(width=computed(lambda: 10 + at().width / 2), height=20, background="#ffffff"),
                       background="#000000", align_items="flex-start")

        with mounted(body, target="cpu") as page:
            page.advance(len(steps))
            return bytes(page.image().rgba8())

    assert page([True, True, False]) == page([False]) != page([True]) == page([True, False, True])


def test_a_thing_in_a_tree_that_an_image_shows_is_told_of_as_its_bounds_are_in_every_picture():
    found, there = [], []

    def body():
        inner, width = Tree(100, 60), signal(40)
        card = box(width=width, height=20, background="#ff0000", transition="translate_x 300ms linear")
        shown = signal(True)
        at = use_bounds(card)
        inner.render(box(when(shown, lambda: card), padding=5))

        @use_frame
        def move(frame):
            step = round(frame.time * 10)
            card.translate_x = 30 if step >= 2 else 0
            width.set(50 if step >= 6 else 40)
            shown.set(step < 8)
        found.extend((card, at))
        return box(image(inner), text(computed(lambda: f"{at().x:.0f}, {at().width:.0f} wide")))

    with mounted(body) as page:
        for _ in range(10):
            card, at = found
            there.append(tuple(at.peek())[:3:2])
            assert at.peek() == (card.bounds if card.parent else GONE)
            assert page.words() == f"{at.peek().x:.0f}, {at.peek().width:.0f} wide"
            page.advance()
    assert [x for x, _ in there] == pytest.approx([5, 5, 5, 15, 25, 35, 35, 35, 0, 0])
    assert [width for _, width in there] == [40] * 6 + [50, 50, 0, 0]


def test_what_divides_by_it_says_what_it_is_before_the_first_layout():
    """What follows is worked out with zeros once, though the thing is there from the start."""
    worked_out = []

    def body():
        card = box(width=50, height=20)
        at = use_bounds(card)
        return box(card, box(width=30, height=5, scale=computed(lambda: worked_out.append(at().width) or 100 / (at().width or 100))))

    with mounted(body) as page:
        assert worked_out == [0, 50] and page.children()[0].children[1].bounds.width == pytest.approx(60)


# -- what is put by it ------------------------------------------------------------------------


def test_a_mark_in_a_holder_is_on_its_card_once_the_corner_of_the_holder_is_taken_off():
    def body():
        card = box(width=40, height=20)
        at = use_bounds(card)
        mark = box(position="absolute", width=computed(lambda: at().width), height=3)
        holder = box(card, mark, position="relative", margin=30, padding=20, border="4px solid")
        hold = use_bounds(holder)
        mark.left, mark.top = computed(lambda: at().x - hold().x - 4), computed(lambda: at().y - hold().y - 4)

        @use_frame
        def move(frame):
            holder.translate_x = 40 * frame.time
        return box(holder)

    with mounted(body) as page:
        for _ in range(3):
            card, mark = page.children()[0].children[0].children
            assert (mark.bounds.x, mark.bounds.y, mark.bounds.width) == pytest.approx((card.bounds.x, card.bounds.y, 40))
            page.advance()


def test_a_point_turned_into_a_thing_in_a_computed_is_told_to_count_from_its_corner():
    def body(asks):
        holder, there = box(width=100, height=80), signal(asks)
        return box(holder, box(width=computed(lambda: holder.to_local(5, 5)[0] if there() else 5), height=3)), there

    corner = r"count from the corner of hold = use_bounds\(thing\), hold\(\).x and hold\(\).y"
    with pytest.warns(UserWarning), pytest.raises(RuntimeError, match=corner), mounted(lambda: body(True)[0]):
        pass
    kept = []

    def later():
        made, there = body(False)
        kept.append(there)
        return made

    with pytest.warns(UserWarning, match=r"ask in the body for hold = use_bounds\(thing\) and count from hold\(\).x and hold\(\).y here"):
        with mounted(later) as page:
            kept[0].set(True)
            page.advance()


# -- whose it is -------------------------------------------------------------------------------


def test_it_goes_on_while_the_row_that_asked_is_on_its_way_out_and_is_zeros_once_that_has_ended():
    kept = {}

    def body():
        card, listed = box(width=20, height=10), signal(["a", "b"])

        def follower(name):
            at = kept[name] = use_bounds(card)
            return box(width=computed(lambda: at().width), height=5, transition="opacity 200ms", ending_style=dict(opacity=0))

        @use_frame
        def grow(frame):
            card.width = 20 + 100 * frame.time
            if frame.time > 0.15:
                listed.set(["b"])
        return box(card, each(listed, follower))

    session = Session(sketch(size=SIZE, fps=10)(body))
    session.start()
    work = session.instance.owner.work
    widths = []
    for moment in range(7):
        session.frame(moment / 10).render("cpu")
        widths.append((kept["a"]().width, kept["b"]().width, len(work.observed)))
    assert [width for width, *_ in widths] == pytest.approx([20, 30, 40, 50, 0, 0, 0])
    assert [width for _, width, _ in widths] == pytest.approx([20, 30, 40, 50, 60, 70, 80])
    assert [count for *_, count in widths] == [2, 2, 2, 2, 1, 1, 1]
    session.finish()
    assert not work.observed


@pytest.mark.parametrize("leaves", [{}, dict(transition="translate_x 300ms linear", ending_style=dict(translate_x=60))])
def test_a_drawing_outside_a_list_that_joins_its_rows_follows_one_out_and_then_is_the_drawing_of_a_new_page(leaves):
    cards, joined = {}, {}

    def page(names, later=None):
        joined.clear()

        def body():
            listed = signal(names)

            def card(name):
                cards[name] = made = box(width=60, height=20, background="#ff0000", **leaves)
                joined[name] = use_bounds(made)
                return made

            def wires(pen):
                pen.stroke("#00ff00")
                for at in joined.values():
                    if at().width:
                        pen.line(0, 150, at().x, at().y)

            @use_frame
            def leave(frame):
                if later is not None and frame.time > 0.15:
                    listed.set(later)
            return box(box(each(listed, card), left=100, gap=20, position="absolute"), canvas(wires, position="absolute", inset=0),
                       background="#000000")
        return mounted(body, target="cpu")

    with page(["a", "b"], ["a"]) as kept:
        kept.advance(3)
        if leaves:
            assert cards["b"].bounds.x == pytest.approx(120)
            assert joined["b"].peek() == cards["b"].bounds
        kept.advance(3)
        assert joined["b"].peek() == GONE != joined["a"].peek()
        shown = bytes(kept.image().rgba8())
    with page(["a"]) as new:
        assert bytes(new.image().rgba8()) == shown


@pytest.mark.parametrize("make", [lambda: cuboid(1, 1, 1), lambda: group(cuboid(1, 1, 1))], ids=["body", "group"])
def test_what_stands_in_a_scene_is_refused_with_the_way_to_follow_it(make):
    def body():
        with pytest.raises(TypeError, match=r"stands in a scene: ask for its bounds.*under @use_frame, and hand the answer on"):
            use_bounds(make())
        return box()

    with mount(body, size=(20, 20)):
        pass


def test_it_is_asked_in_a_body_of_a_thing_and_refused_elsewhere_with_what_to_write():
    with pytest.raises(RuntimeError, match=r"use_bounds\(\) is called outside the body.*self.context.tree.bounds\(key\)"):
        use_bounds(box())

    def body():
        with pytest.raises(TypeError, match=r"takes a thing that the body made, not 'card': write card = box"):
            use_bounds("card")
        card = box()

        @use_frame
        def ask(frame):
            with pytest.raises(RuntimeError, match="is called inside a function under @use_frame"):
                use_bounds(card)
        return box(card)

    with mounted(body):
        pass


@pytest.mark.parametrize("follows, wanted", [
    (lambda at: box(width=at), r"'width' takes .* not Rectangle\(.*\): give one part of it, .* computed\(lambda: at\(\).width\)"),
    (lambda at: box(padding=at), r"'padding' takes .* computed\(lambda: at\(\).width\)"),
    (lambda at: box(translate_x=at), r"'translate_x' takes a length: .* computed\(lambda: at\(\).width\)"),
    (lambda at: box(width=at.width), r"a signal has no attribute 'width': what it holds is asked by calling it, as in at\(\).width"),
    (lambda at: canvas(lambda pen: pen.path(route.wire(at, at)), width=9, height=9),
     r"'source' is a rectangle, and Signal\(.*\) is a live value that holds one: call it, as in route.wire\(at\(\), to\(\)\)"),
])
def test_a_live_value_that_is_not_called_or_given_whole_to_one_number_is_refused_with_what_to_write(follows, wanted):
    def body():
        card = box(width=20, height=10)
        return box(card, follows(use_bounds(card)))

    with pytest.raises((TypeError, AttributeError), match=wanted), mounted(body):
        pass


# -- a kept page and one made anew ---------------------------------------------------------------


@pytest.mark.parametrize("seed", range(6))
def test_after_any_history_a_page_that_follows_is_the_one_made_anew(seed):
    chance = random.Random(seed)
    states = [dict(width=chance.randrange(10, 90), left=chance.randrange(0, 40), rotate=chance.choice([0, 0, 0.4]),
                   there=chance.random() < 0.7, listed=chance.sample("abcd", chance.randrange(5))) for _ in range(6)]

    def page(states):
        def body():
            state = signal(states[0])
            card = box(width=20, height=12, background="#ff0000")
            holder = box(when(computed(lambda: state()["there"]), lambda: card), padding=3)
            at = use_bounds(card)

            def follower(name):
                chip = box(width=computed(lambda: 5 + at().width / 3), height=6, background="#00ff00")
                beside = use_bounds(chip)
                return row(chip, box(width=computed(lambda: beside().x + beside().width / 2), height=6, background="#0000ff"))

            def wire(pen):
                pen.stroke("#ffffff")
                pen.line(at().x, at().y, at().x + at().width, at().y + at().height)

            @use_frame
            def write(frame):
                now = states[min(round(frame.time * 10), len(states) - 1)]
                card.width, holder.margin_left, holder.rotate = now["width"], now["left"], now["rotate"]
                state.set(now)
            return box(holder, each(computed(lambda: state()["listed"]), follower), canvas(wire, position="absolute", inset=0),
                       background="#000000", align_items="flex-start")

        with mounted(body, target="cpu") as page:
            page.advance(len(states))
            return bytes(page.image().rgba8())

    for count in range(1, len(states) + 1):
        assert page(states[:count]) == page(states[count - 1:count]), states[:count]


# -- a sketch of it ------------------------------------------------------------------------------


def test_the_wires_of_the_sketch_begin_and_end_at_their_boxes_in_every_picture():
    def lit(picture, x, y):
        """Whether the colour of a wire is within two units of a point."""
        return any(picture.pixel(int(x) + a, int(y) + b)[0] > 200 for a in range(-2, 3) for b in range(-2, 3))

    with mount(sigil.load(SKETCHES / "wires_function.py"), pixel_ratio=1, target="cpu") as page:
        assert page.find(selector=".title") and not page._session().instance.owner.work.calls
        for _ in range(4):
            picture, boxes = page.image(), page.find_all(selector=".end")
            sizes = [page.words(each).split() for each in page.find_all(selector=".numbers")]
            assert len(boxes) == 16 and len(sizes) == 8
            for at, to, said in zip(boxes[::2], boxes[1::2], sizes, strict=True):
                shown = [f"{each.bounds.width:.0f} × {each.bounds.height:.0f}" for each in (at, to)]
                assert (" ".join(said[:3]), " ".join(said[-3:])) == tuple(shown)
            # The straight wire leaves the third pair on the line between their middles, and the first by a side.
            path = route.wire(boxes[4].bounds, boxes[5].bounds, kind="straight", gap=4)
            assert lit(picture, *path.point_at_length(3)[:2]) and lit(picture, *path.point_at_length(path.length() - 3)[:2])
            page.advance(seconds=1.3)
