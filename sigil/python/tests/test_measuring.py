"""Where a thing is seen, asked of the thing: its shape on the page, a point in it and back, what it touches, and what is at a point."""

import math
import pathlib
import random
import re
from itertools import combinations

import numpy
import pytest

from sigil import Path, Session, on_cleanup, paths, shapes, sketch, use_bounds, use_frame
from sigil.arrange import Rectangle
from sigil.elements import Element, Kind, Place, Stylesheet, Tree, box, canvas, image, measuring, rule, text
from sigil.signals import computed, each, signal, untrack, when
from sigil.testing import mount

SIZE = (200, 120)


def shown(body, size=SIZE):
    """A session of a sketch whose function is ``body``, whose first frame was drawn."""
    session = Session(sketch(size=size, fps=10)(body))
    session.frame(0.0)
    return session


def standing(*things, **page):
    """A session of a page that holds ``things``, each made by its function, and those."""
    made = []

    def body():
        made.extend(make() for make in things)
        return box(made, **page)

    return shown(body), made


def in_a_frame(body, moments=1):
    """What the function that ``body`` answers beside its page answers, in each of the first frames."""
    said = []

    def page():
        root, ask = body()
        use_frame(lambda frame: said.append(ask()))
        return root

    session = Session(sketch(size=SIZE, fps=10)(page))
    for moment in range(moments):
        session.frame(moment / 10)
    return said


def at(left, top, width=20, height=20, **look):
    return box(position="absolute", left=left, top=top, width=width, height=height, **look)


def near(*numbers):
    return pytest.approx(numbers, abs=1e-6)


# -- the shape ---------------------------------------------------------------------


def test_the_shape_is_the_box_on_the_page_with_a_rotation_and_a_scale():
    _, (square, turned, larger) = standing(lambda: at(10, 20), lambda: at(50, 50, 40, 20, rotate="90deg"),
                                           lambda: at(100, 50, scale_x=2, transform_origin="left top"))
    assert square.shape.bounds() == near(10, 20, 20, 20)
    assert turned.shape.bounds() == near(60, 40, 20, 40)
    assert larger.shape.bounds() == near(100, 50, 40, 20)


def test_the_shape_holds_the_corners_and_the_border_shape():
    _, (disc, wedge, cut) = standing(lambda: at(0, 0, border_radius=10),
                                     lambda: at(40, 0, border_shape=Path.polygon([(0, 0), (1, 1), (0, 1)])),
                                     lambda: at(80, 0, border_shape=lambda width, height: Path.rect(0, 0, 2 * width, height)))
    assert disc.shape.area() == pytest.approx(100 * math.pi, rel=1e-3)
    assert not disc.shape.contains(1, 1) and disc.shape.contains(10, 1)
    assert wedge.shape.contains(42, 18) and not wedge.shape.contains(58, 2)
    # A function may answer a path that runs past the box.
    assert cut.shape.bounds() == near(80, 0, 40, 20) and cut.contains_point(115, 5)


def test_the_shape_holds_every_transform_round_it():
    inner = []

    def holder():
        inner.append(at(0, 0, 10, 20))
        return box(inner[0], position="absolute", left=50, top=20, width=40, height=40, rotate="90deg", translate_x=5)

    standing(holder)
    # The holder turns about its middle, (75, 40), so its top left corner is seen at the top right.
    assert inner[0].shape.bounds() == near(75, 20, 20, 10)


def test_the_shape_lies_on_the_pixels_that_are_painted():
    piece = []

    def holder():
        piece.append(at(12, 14, 50, 30, border_radius=12, rotate="25deg", skew_x="10deg", background="#ffffff",
                        border=(3, "solid", "#ffffff")))
        return box(piece[0], position="absolute", left=60, top=20, width=90, height=70, rotate="-40deg", scale=1.2,
                   border=(2, "solid", "#000000"))

    session, _ = standing(holder, background="#000000")
    painted = numpy.frombuffer(session.frame(0.1).render("cpu").rgba8(), numpy.uint8).reshape(120, 200, 4)[..., 0]
    outline = piece[0].shape
    for y in range(120):
        for x in range(200):
            level = painted[y, x]
            if level in (0, 255):
                assert outline.contains(x + 0.5, y + 0.5) is bool(level) and piece[0].contains_point(x + 0.5, y + 0.5) is bool(level)
    assert (painted == 255).sum() > 1000


def test_the_bounds_are_the_upright_box_round_the_box_as_it_is_painted():
    _, (turned, moved, past, cut) = standing(
        lambda: at(50, 50, 40, 20, rotate="90deg", translate_x=9),
        lambda: at(8, 4, 20.0, 10.0, translate_x=0.1, translate_y=0.2),
        lambda: at(80, 0, border_shape=lambda width, height: Path.rect(0, 0, 2 * width, height)),
        lambda: at(100, 0, 40, 40, rotate="45deg", border_radius=20))
    assert isinstance(turned.bounds, Rectangle) and turned.bounds == near(69, 40, 20, 40)
    # One that is only moved is exactly as large as the layout made it.
    assert moved.bounds == (8.1, 4.2, 20, 10)
    # It is the box, whatever outline stands in it or runs past it.
    assert past.bounds == (80, 0, 20, 20) and past.shape.bounds() == near(80, 0, 40, 20)
    assert cut.bounds.width == pytest.approx(40 * 2 ** 0.5) and cut.shape.bounds()[2] == pytest.approx(40, abs=0.1)


def test_the_bounds_lie_round_the_pixels_that_are_painted_with_every_transform_round_it():
    piece = []

    def holder():
        piece.append(at(12, 14, 50, 30, rotate="25deg", skew_x="10deg", background="#ffffff"))
        return box(piece[0], position="absolute", left=60, top=20, width=90, height=70, rotate="-40deg", scale=1.2)

    session, _ = standing(holder, background="#000000")
    painted = numpy.frombuffer(session.frame(0.1).render("cpu").rgba8(), numpy.uint8).reshape(120, 200, 4)[..., 0]
    down, across = numpy.nonzero(painted)
    left, top, width, height = piece[0].bounds
    assert (left, top) == pytest.approx((across.min(), down.min()), abs=1)
    assert (left + width, top + height) == pytest.approx((across.max() + 1, down.max() + 1), abs=1)
    assert session.context.tree.bounds("piece") is None
    piece[0].left += 3
    assert piece[0].bounds == piece[0].shape.bounds() != near(left, top, width, height)


class Slab(Kind):
    """An element that paints its box by the size it is asked for."""

    name = "slab"

    def check_content(self, content):
        pass

    def paint(self, graphics, placed):
        graphics.no_stroke()
        graphics.fill("#ff0000")
        graphics.rect(0, 0, placed.place.width, placed.place.height)


def test_a_kind_painted_in_a_holder_that_is_turned_later_equals_one_made_turned():
    def page(turned):
        def body():
            slab = Element(Slab(), content=1, width=80, height=20, position="absolute", left=40, top=40)
            holder = box(slab, width=120, height=120, rotate=0 if turned == "later" else 0.7)

            @use_frame
            def turn(frame):
                if frame.time > 0:
                    holder.rotate = 0.7
            return box(holder, background="#000000")

        with mount(body, size=(120, 120), target="cpu") as page:
            page.advance()
            slab = page.find(selector="slab")
            return bytes(page.image().rgba8()), slab.bounds, slab.place

    assert page("later") == page("as it is made")


# -- the place, and points in and out of it ----------------------------------------------


def test_the_place_is_where_the_layout_put_it_in_what_holds_it_and_inner_the_room_in_that():
    inner = []

    def holder():
        inner.append(box(width=30, height=20, padding=(1, 2, 3, 4), border=(5, "solid", "#000000"), rotate="45deg"))
        return box(inner[0], position="absolute", left=50, top=20, padding=7, align_items="flex-start")

    standing(holder)
    place = inner[0].place
    assert isinstance(place, Place) and (place.x, place.y, place.width, place.height) == (7, 7, 30, 20)
    assert place.inner == Rectangle(9, 6, 14, 6) and place.inner.width == 14


def test_the_room_inside_of_a_box_with_more_padding_than_width_has_no_size():
    assert Place(0, 0, 10, 10, padding=(2, 8, 2, 8)).inner == Rectangle(8, 2, 0, 6)


def test_to_local_undoes_to_global_in_a_turned_holder():
    inner = []

    def holder():
        inner.append(at(10, 10, rotate="33deg", scale=1.7, skew_y="12deg"))
        return box(inner[0], position="absolute", left=60, top=20, width=60, height=60, rotate="-71deg", scale_y=-0.5)

    _, (outer,) = standing(holder)
    for thing in (inner[0], outer):
        for point in ((0, 0), (3, 17), (-40, 200)):
            assert thing.to_local(*thing.to_global(*point)) == near(*point)
    # The corner of what is held is seen where the holder has it.
    x, y = outer.to_local(*inner[0].to_global(10, 10))
    assert (x, y) == near(20, 20)


# -- when it is true ----------------------------------------------------------------


def test_an_answer_holds_what_was_written_to_it_to_what_holds_it_and_to_a_signal_in_the_same_function():
    def body():
        wide = signal(20)
        direct = box(width=10, height=10)
        follows = box(width=wide, height=10)
        holder = box(direct, follows, align_items="flex-start", width=100)
        page = box(holder, width=200, height=120, align_items="flex-start")

        def ask():
            answers = [direct.shape.bounds()]
            direct.width = 30
            answers.append(direct.shape.bounds())
            holder.padding = 5
            holder.translate_x = 40
            answers += [direct.shape.bounds(), direct.place[:4], direct.to_local(45, 5), direct.contains_point(74, 14)]
            answers.append(follows.intersects(direct))
            wide.set(50)
            follows.margin_top = -4
            answers += [follows.place.width, follows.intersects(direct), page.elements_from_point(90, 12)[0] is follows]
            return answers
        return page, ask

    (said,) = in_a_frame(body)
    assert said == [(0, 0, 10, 10), (0, 0, 30, 10), (45, 5, 30, 10), (5, 5, 30, 10), (0, 0), True, False, 50, True, True]


def test_what_a_signal_brings_and_takes_in_a_function_is_asked_as_it_is_after_that():
    def body():
        shows = signal(None)
        mark = box(width=10, height=10)
        holder = box(shows, padding=3)

        def ask():
            answers = [mark.contains_point(5, 5)]
            shows.set([mark])
            answers += [mark.place.x, mark.parent is holder, mark.contains_point(5, 5)]
            shows.set(None)
            answers += [mark.contains_point(5, 5), mark.parent, mark.intersects(holder), holder.intersects(mark),
                        mark.elements_from_point(5, 5)]
            for name in ("shape", "place", "bounds"):
                with pytest.raises(ValueError, match=f"'{name}' is asked of .*, which stands nowhere on the frame"):
                    getattr(mark, name)
            return answers
        return box(holder, align_items="flex-start"), ask

    assert in_a_frame(body, 2) == 2 * [[False, 3, True, True, False, None, False, False, []]]


@pytest.mark.parametrize("listed", [
    lambda there, one: when(there, one),
    lambda there, one: each(computed(lambda: [1] if there() else []), lambda number: one())])
def test_a_row_comes_and_goes_after_the_function_that_wrote_the_signal(listed):
    there, made, said = signal(True), [], []

    def page():
        def one():
            made.append(at(0, 0))
            return made[-1]
        root = box(listed(there, one), width=50, height=50)

        @use_frame
        def ask(frame):
            before = made[-1].contains_point(5, 5)
            there.set(not there())
            said.append((before, made[-1].contains_point(5, 5), root.elements_from_point(5, 5) == [made[-1], root]))
        return root

    session = shown(page)
    for moment in range(1, 4):
        session.frame(moment / 10)
    # What the function finds as it begins is what it finds after it has written.
    assert said == [(True, True, True), (False, False, False)] * 2


def test_the_first_call_of_a_new_row_knows_where_it_stands():
    listed, said = signal([]), []

    def page():
        def one(number):
            made = box(width=20, height=10, rotate="90deg")

            @use_frame
            def ask(frame):
                said.append(made.shape.bounds())
            return made
        return box(each(listed, one), align_items="flex-start")

    session = shown(page)
    listed.set([1])
    session.frame(0.1)
    assert said == [near(5, -5, 10, 20)]


# -- in the middle of a change -----------------------------------------------------------


def test_a_width_asked_at_half_its_transition_is_the_width_in_that_picture():
    asked, seen = [], []

    def body():
        card = box(key="card", width=20, height=20, background="#ffffff", transition="width 1s linear")
        page = box(card, background="#000000", align_items="flex-start")

        @use_frame
        def grow(frame):
            if frame.time == 0.2:
                card.width = 120
            asked.append((round(frame.time, 1), card.bounds.width, card.place.width, card.shape.bounds()[2]))
        return page

    with mount(body, size=SIZE, fps=10, target="cpu") as page:
        while page.time < 1.4:
            row = numpy.frombuffer(page.image().rgba8(), numpy.uint8).reshape(120, 200, 4)[10, :, 0]
            seen.append((round(page.time, 1), *[int((row > 127).sum())] * 3))
            page.advance()
    assert asked[:len(seen)] == [pytest.approx(each, abs=0.51) for each in seen]
    assert (0.7, 70, 70, 70) in seen and seen[-1][1] == 120


def test_every_answer_in_a_function_is_the_answer_once_that_frame_is_shown():
    """Over what moves by itself, by what it is in, by the type handed down to it, and as it is turned back half way."""
    asked, made = [], []

    def body():
        by_width = box(width=20, height=20, transition="width 500ms ease-in")
        by_type = box(width="2em", height="1em")
        moved = box(by_type, transition="translate 300ms, font-size 400ms linear, rotate 1s")
        page = box(by_width, moved, align_items="flex-start")
        made.extend((by_width, by_type, moved))

        @use_frame
        def move(frame):
            asked.append([thing.bounds for thing in made])
            at_frame = round(frame.time * 10)
            by_width.width = {1: 80, 4: 20, 5: 90}.get(at_frame, by_width.width)
            moved.translate_x = 30 if at_frame % 8 < 4 else 0
            moved.font_size = 16 if at_frame < 3 else 40
            moved.rotate = at_frame // 6
            asked[-1] = asked[-1], [thing.bounds for thing in made]
        return page

    session = Session(sketch(size=SIZE, fps=10)(body))
    for moment in range(20):
        session.frame(moment / 10).render("cpu")
        now = [thing.bounds for thing in made]
        # Nothing a change of this frame brings has moved yet as it is shown, so what was asked before it is so too.
        assert asked[-1][1] == now and (moment == 0 or asked[-1][0] == now)
    assert len({answer[1][0].width for answer in asked}) > 8


@pytest.mark.parametrize("told", [False, True])
def test_a_class_is_answered_as_the_last_picture_had_a_transition_and_as_this_one_has_it_once_the_tree_is_told_the_time(told):
    said = []

    @sketch(size=(200, 60))
    class Card:
        def draw(self):
            time, tree = self.context.clock.time, self.context.tree
            if told:
                tree.update(time)
            there = tree.bounds("card")
            said.append(there and round(there.x))
            return box(box(key="card", position="absolute", left=100 if time >= 0.1 else 0, width=20, height=10,
                           transition="left 1s linear"))

    session = Session(Card)
    session.start()
    shown = []
    for step in range(6):
        session.frame(step / 10).render("cpu")
        shown.append(round(session.context.tree.bounds("card").x))
    assert shown == [0, 0, 10, 20, 30, 40]
    assert said[1:] == (shown[1:] if told else shown[:-1])


@pytest.mark.parametrize("asks", [False, True])
def test_the_first_picture_of_a_thing_placed_under_a_transition_stays_as_it_is(asks):
    def body():
        listed = signal([])

        def piece(number):
            thing = at(0, 10 + 30 * number, background="#ffffff", transition="all 1s linear")

            @use_frame
            def put(frame):
                if asks:
                    thing.bounds
                thing.left = 50 + 10 * frame.time
                if asks:
                    assert frame.delta > 0 or thing.bounds.x == 50 + 10 * frame.time
            return thing

        @use_frame
        def come(frame):
            if frame.time == 1:
                listed.set([1])
        return box(piece(0), each(listed, piece), background="#000000")

    with mount(body, size=SIZE, fps=10, target="cpu") as page:
        assert page.image().pixel(51, 15)[0] == 255 and page.image().pixel(48, 15)[0] == 0
        page.advance(seconds=1.0)
        # The row that came in this frame is where its function put it, and nowhere on the way there.
        assert page.image().pixel(61, 45)[0] == 255 and page.image().pixel(58, 45)[0] == 0


def test_what_starts_from_somewhere_is_asked_where_it_starts():
    said = []

    def body():
        thing = at(40, 0, transition="left 1s linear", starting_style=dict(left=0))
        use_frame(lambda frame: said.append(thing.bounds.x))
        return box(thing)

    with mount(body, size=SIZE, fps=10) as page:
        page.advance(seconds=0.5)
        assert said == [pytest.approx(4 * number) for number in range(6)] and page.time == 0.5


def test_a_tree_resized_in_the_same_function_is_asked_as_it_is_shown():
    said = []

    def body():
        inner = Tree(20, 20)
        inner.render(box(width=90, height=20, background="#ffffff"))
        shows = image(inner)

        @use_frame
        def grow(frame):
            if frame.time > 0:
                inner.resize(90, 20)
            said.append((shows.bounds.width, shows.place.width, shows.contains_point(80, 10)))
        return box(shows, align_items="flex-start", background="#000000")

    with mount(body, size=SIZE, fps=10, target="cpu") as page:
        assert page.image().pixel(80, 10)[0] == 0
        page.advance()
        assert page.image().pixel(80, 10)[0] == 255 and said == [(20, 20, False), (90, 90, True)]


def test_what_a_condition_shows_in_a_tree_of_the_bodys_own_is_asked_where_it_is_before_the_first_picture():
    said = []

    @sketch(size=(200, 100), fps=10)
    def page():
        inner, there = Tree(100, 60), signal(True)
        card = box(width=40, height=20)
        inner.render(box(when(there, lambda: card), padding=5))
        use_frame(lambda frame: said.append(card.parent and tuple(card.bounds)))
        return box(image(inner))

    with mount(page):
        assert said == [(5, 5, 40, 20)]


@pytest.mark.parametrize("back", [0.3, 0.4])
def test_a_thing_that_has_gone_by_the_time_of_a_frame_stands_nowhere_in_its_functions_and_its_row_has_ended(back):
    said, made = [], []

    def body():
        there = signal(True)

        def panel():
            made.append(at(0, 0, transition="opacity 150ms linear", ending_style=dict(opacity=0)))
            on_cleanup(lambda: said.append("ended"))
            return made[-1]

        @use_frame
        def ask(frame):
            said.append(made[-1].parent is not None)
            there.set(not 0.1 <= frame.time < back)
        return box(when(there, panel))

    with mount(body, size=SIZE, fps=10) as page:
        page.advance(seconds=0.5)
        # It leaves from 0.1 on and has gone by 0.3, so one that is there again is another.
        assert said == [True, True, True, "ended", False] + [False] * (back == 0.4) + [True] * (1 + (back == 0.3))
        assert len(made) == 2 and made[0].parent is None and made[1].bounds == (0, 0, 20, 20)


def test_a_place_asked_where_only_signals_are_followed_is_warned_of_once_with_what_to_write():
    def body():
        dot = box(width=10, height=10)
        wide = computed(lambda: dot.bounds.width)

        def mark(pen):
            pen.circle(*dot.shape.bounds()[:2], 3)

        def step(graphics, placed):
            graphics.circle(dot.bounds.x, 3, 3)

        @use_frame
        def ask(frame):
            dot.width += 1
            assert dot.bounds.width == 11 + round(frame.time * 10)
            # It read no signal, so what it was asked once is all it says.
            assert wide() == 11
        return box(dot, canvas(mark, height=20), box(paint=[step]))

    with pytest.warns(UserWarning) as warned, mount(body, size=SIZE, fps=10) as page:
        page.advance(seconds=0.3)
    said = [str(each.message) for each in warned]
    # A step of paint runs in every picture, and so does a function under @use_frame: they are told what is so.
    assert len(said) == 2 and all("not as the thing is moved: ask in the body for at = use_bounds(thing) and read at() here" in each for each in said)
    assert sorted(each.split(" of ")[0] for each in said) == ["'bounds'", "'shape'"]
    assert all(each.filename == __file__ for each in warned)


def test_a_place_asked_by_untrack_is_the_answer_of_that_moment_and_is_not_warned_of():
    count, said = signal(1), []

    def body():
        dot = box(width=10, height=10)

        def wide():
            # Before the first picture it stands nowhere.
            return untrack(lambda: dot.bounds.width) if count() > 1 else 0

        def step(graphics, placed):
            untrack(lambda: said.append(dot.bounds.width))

        @use_frame
        def grow(frame):
            dot.width += 1
        return box(dot, text(computed(wide)), canvas(lambda pen: pen.rect(0, 0, wide(), 5), height=20), box(paint=[step]))

    with mount(body, size=SIZE, fps=10) as page:
        page.advance()
        count.set(2)
        page.advance()
        assert page.warnings == [] and page.words() == "13.0" and said[-1] == 13
        page.advance()
        assert page.words() == "13.0" and said[-1] == 14


def test_a_place_asked_by_untrack_as_the_guide_writes_it_is_answered_from_the_first_picture_on():
    """In a drawing of the thing itself, and in a computed of what ``use_bounds`` answers, which is zeros before anything stands."""
    guide = pathlib.Path(__file__).resolve().parents[1].joinpath("README.md").read_text(encoding="utf-8")
    told, = (each for each in guide.split("\n\n") if each.startswith("**It is asked in a function under `@use_frame`,**"))
    forms = [form for form in re.findall(r"`([^`]+)`", told) if "untrack(" in form]
    assert [form.partition("(")[0] for form in forms] == ["canvas", "text"]
    count, drawn = signal(0), []

    class Pen:
        def circle(self, *given):
            drawn.append(given)

    def body():
        card = box(width=10, height=10)
        named = {"canvas": lambda draw: canvas(lambda pen: draw(Pen()), height=20), "text": text, "computed": computed,
                 "untrack": untrack, "count": count, "card": card, "at": use_bounds(card)}

        @use_frame
        def grow(frame):
            card.width += 1
            card.height += 1
        return box(card, [eval(form, named) for form in forms])

    with mount(body, size=SIZE, fps=10) as page:
        assert page.words() == "0 at 0" and drawn == [(0, 20, 11)]
        page.advance()
        # Neither follows the card, which has grown.
        assert page.words() == "0 at 0" and len(drawn) == 1
        count.set(1)
        page.advance()
        assert page.words() == "1 at 12" and drawn[1:] == [(1, 20, 13)]
        assert page.warnings == []


# -- what it costs ------------------------------------------------------------------


def test_asking_lays_out_once_for_all_that_was_written_and_never_for_a_transform():
    def body():
        things = [box(width=10, height=10) for _ in range(30)]
        page = box(things)

        def ask():
            counts = [things[0]._placed._tree.counts.arranged]

            def count():
                counts.append(things[0]._placed._tree.counts.arranged)
            for thing in things:
                assert thing.shape and thing.place and thing.parent is page
            page.elements_from_point(5, 5)
            count()
            for number, thing in enumerate(things):
                thing.height = 11 + number
            for thing in things:
                thing.shape
            count()
            for thing in things:
                thing.translate_x += 3
                thing.intersects(things[0])
            count()
            return [after - before for before, after in zip(counts, counts[1:])]
        return page, ask

    # The first question of the first frame lays out what was just mounted.
    assert in_a_frame(body) == [[1, 1, 0]]


def test_a_frame_in_which_nobody_asks_works_nothing_out_and_lays_nothing_out(monkeypatch):
    asked = []
    for name in ("standing", "shape", "contains", "touch", "from_point"):
        real = getattr(measuring, name)
        monkeypatch.setattr(measuring, name, lambda *given, real=real, name=name: asked.append(name) or real(*given))
    things = []

    def page():
        things.extend(at(10 * number, 0) for number in range(12))

        @use_frame
        def move(frame):
            for thing in things:
                thing.translate_y = 10 * frame.time
        return box(things)

    session = shown(page)
    tree = session.context.tree
    before = tree.counts.arranged
    for moment in range(1, 6):
        session.frame(moment / 10).render("cpu")
    assert not asked and tree.counts.arranged == before
    # The same questions are seen by what counts them.
    assert things[0].intersects(things[1]) and things[0].contains_point(1, 6) and {"touch", "contains"} <= {*asked}


# -- one that is not there, is not displayed or is flattened --------------------------------


def test_a_thing_that_stands_nowhere_says_no_and_is_refused_a_place_with_where_to_ask():
    def body():
        there = signal(False)
        ghost, ball = box(width=20, height=20), box(width=20, height=20)
        page = box(ball, when(there, lambda: ghost))

        def ask():
            for asked in (lambda: ghost.shape, lambda: ghost.place, lambda: ghost.to_local(1, 1),
                          lambda: ghost.to_global(1, 1), lambda: ghost.bounds):
                with pytest.raises(ValueError, match="stands nowhere on the frame.*ask in a function under @use_frame"):
                    asked()
            return [ghost.contains_point(1, 1), ghost.intersects(ball), ball.intersects(ghost), ghost.parent,
                    ghost.elements_from_point(1, 1)]
        return page, ask

    assert in_a_frame(body) == [[False, False, False, None, []]]


def test_in_the_body_nothing_stands_yet():
    said = []

    def page():
        one, other = box(width=9, height=9), box(width=9, height=9)
        said.extend([one.contains_point(1, 1), one.intersects(other), one.parent, one.elements_from_point(1, 1)])
        with pytest.raises(ValueError, match="'shape' is asked of .* once the body has returned what holds it"):
            one.shape
        return box(one, other)

    shown(page)
    assert said == [False, False, None, []]


def test_a_thing_on_its_way_out_touches_and_contains_what_its_pixels_do_until_it_has_gone():
    there, made, said = signal(True), [], []

    def page():
        leaves = dict(translate_x=44, transition="translate 1s linear")
        made.append(at(0, 0, 60, 60, ending_style=leaves, background="#ff0000"))
        made.append(at(80, 0, 60, 60, background="#0000ff"))

        @use_frame
        def ask(frame):
            mark, still = made
            said.append((mark.contains_point(10.5, 30.5), mark.contains_point(70.5, 30.5), mark.intersects(still),
                         still.intersects(mark), mark.parent and mark.shape.bounds()[0]))
        return box(when(there, lambda: made[0]), made[1])

    session, painted = shown(page), []
    there.set(False)
    for moment in range(1, 14):
        row = numpy.frombuffer(session.frame(moment / 10).render("cpu").rgba8(), numpy.uint8).reshape(120, 200, 4)[30]
        # What is seen of the red box: at two points, up to the blue one that lies over it, and where it begins.
        red = row[:, 0] > 127
        painted.append((bool(red[10]), bool(red[70]), bool(red[79]), bool(red[79]), int(red.argmax()) if red.any() else None))
    # A function is called before its frame is painted, and is told of that very picture.
    for answer, seen in zip(said[1:], painted, strict=True):
        assert answer[:4] == seen[:4] and answer[4] == (None if seen[4] is None else pytest.approx(seen[4], abs=1))
    assert painted[0][0] and painted[7][3] and painted[-1][4] is None
    with pytest.raises(ValueError, match="'shape' is asked of .*, which stands nowhere on the frame"):
        made[0].shape


def test_what_is_in_a_thing_on_its_way_out_is_asked_too_and_only_what_is_at_a_point_passes_it_over():
    there, made = signal(True), []

    def page():
        made.append(at(5, 5))
        made.append(box(made[0], position="absolute", left=10, top=20, width=60, height=40, rotate="90deg",
                        transition="opacity 1s", ending_style=dict(opacity=0)))
        made.append(box(when(there, lambda: made[1]), width=200, height=120))
        return made[2]

    session = shown(page)
    mark, panel, root = made
    x, y = mark.to_global(3, 4)

    def answers():
        return (mark.shape, mark.bounds, mark.place, mark.parent, mark.to_local(x, y), mark.contains_point(x, y), mark.intersects(panel),
                panel.shape, panel.parent, root.parent)

    before = answers()
    assert root.elements_from_point(x, y) == [mark, panel, root]
    there.set(False)
    session.frame(0.1)
    session.frame(0.5)
    assert answers() == before and before[1].width == pytest.approx(20) and before[3] is panel and before[4] == near(3, 4) and before[8] is root
    assert root.elements_from_point(x, y) == [root] and mark.elements_from_point(x, y) == panel.elements_from_point(x, y) == []
    session.frame(2.0)
    assert (mark.parent, panel.parent, mark.contains_point(x, y), panel.intersects(root)) == (None, None, False, False)


def test_what_is_assigned_to_a_thing_on_its_way_out_is_in_no_answer_until_it_is_back():
    there, made = signal(True), []

    def page():
        def mark():
            made.append(at(0, 0, transition="opacity 1s", ending_style=dict(opacity=0)))
            return made[-1]
        return box(when(there, mark))

    session = shown(page)
    there.set(False)
    session.frame(0.1)
    made[0].left = 50
    assert made[0].shape.bounds() == (0, 0, 20, 20)
    there.set(True)
    session.frame(0.3)
    assert len(made) == 1 and made[0].shape.bounds() == made[0].bounds == (50, 0, 20, 20)
    there.set(False)
    session.frame(0.4)
    assert made[0].shape.bounds() == (50, 0, 20, 20)
    session.frame(2.0)
    assert made[0].parent is None


def test_a_thing_that_stands_again_while_what_it_was_fades_is_asked_where_it_stands():
    shows, made = signal(None), []

    def page():
        made.append(box(width=20, height=20, transition="opacity 1s", ending_style=dict(opacity=0)))
        return box(shows, align_items="flex-start")

    session = shown(page)
    shows.set([made[0]])
    session.frame(0.1)
    shows.set([])
    session.frame(0.2)
    assert made[0].place.y == 0
    # With no key it is another element beside the one that fades.
    shows.set([made[0]])
    session.frame(0.3)
    assert made[0].place.y == 20 and made[0].contains_point(5, 25) and not made[0].contains_point(5, 5)
    session.frame(2.0)
    assert made[0].place.y == 0


def test_a_thing_that_is_not_displayed_has_nothing_in_its_shape_nor_has_what_it_holds():
    inner = []

    def hidden():
        inner.append(box(width=9, height=9))
        return box(inner[0], width=20, height=20, display="none")

    _, (page, ball) = standing(hidden, lambda: at(0, 0))
    for thing in (page, inner[0]):
        assert thing.shape == Path() and thing.place[:4] == thing.bounds == (0, 0, 0, 0)
        assert not thing.contains_point(0, 0) and not thing.intersects(ball) and not ball.intersects(thing)
        assert thing.elements_from_point(0, 0) == []
    assert inner[0].parent is page
    page.display = "flex"
    assert inner[0].contains_point(5, 5) and inner[0].intersects(ball)


@pytest.mark.parametrize("flat", [dict(scale=0), dict(scale_x=0, rotate="30deg"), dict(scale_y=0)])
def test_a_flattened_thing_says_no_and_to_local_names_the_scale(flat):
    inner = []

    def flattened():
        inner.append(box(width=9, height=9))
        return at(10, 10, **flat)

    def holds():
        inner.append(box(width=9, height=9))
        return box(inner[-1], position="absolute", left=10, top=10, width=20, height=20, **flat)

    _, (alone, holder, ball) = standing(flattened, holds, lambda: at(5, 5, 30, 30))
    for thing in (alone, holder, inner[-1]):
        assert thing.shape.area() == pytest.approx(0) and thing.place.width > 0
        assert not thing.contains_point(20, 20) and not thing.intersects(ball) and not ball.intersects(thing)
        assert thing.elements_from_point(20, 20) == [] and all(map(math.isfinite, thing.to_global(1, 1)))
    with pytest.raises(ValueError, match="which its own transform flattens, as a scale of 0 does.*contains_point"):
        alone.to_local(1, 1)
    with pytest.raises(ValueError, match="which the transform of <box with 1 children> round it flattens"):
        inner[-1].to_local(1, 1)


# -- what touches --------------------------------------------------------------------------


def test_two_things_touch_where_their_shapes_overlap_and_not_their_boxes():
    _, (one, other, square, beside) = standing(lambda: at(0, 0, border_radius=10), lambda: at(16, 16, border_radius=10),
                                               lambda: at(60, 0), lambda: at(80, 0))
    # Their boxes overlap and the discs do not, and a side that is shared is no overlap.
    assert not one.intersects(other) and not square.intersects(beside)
    other.translate_x = other.translate_y = -4
    assert one.intersects(other) and other.intersects(one)
    square.rotate = 0.1
    assert square.intersects(beside)
    ring = paths.subtract(Path.circle(50, 50, 50), Path.circle(50, 50, 40))
    one.border_shape, one.width, one.height = ring, 100, 100
    other.left = other.top = 44
    assert not one.intersects(other)


@pytest.mark.parametrize("turn", [0, 0.3, 1.2])
def test_an_overlap_is_found_down_to_a_twenty_five_thousandth_of_how_far_the_two_reach(turn):
    """A line across a wide box, and two boxes side by side, narrowed until they are taken not to overlap."""
    _, (wide, line, beside) = standing(
        lambda: at(0, 0, 1000, 1000), lambda: at(200, 20, 400, 1, rotate=turn, transform_origin="left top"),
        lambda: at(1000, 0, 100, 1000))
    for width, found in ((0.05, True), (0.005, False)):
        line.scale_y, beside.translate_x = width, -width
        assert wide.intersects(line) is line.intersects(wide) is wide.intersects(beside) is found
        # contains_point has no such limit.
        assert line.contains_point(*line.to_global(200, 0.5))


def test_things_of_two_trees_touch_nothing_of_one_another():
    apart, there = [], []

    def page():
        there.append(at(0, 0))
        apart.append(at(0, 0))
        tree = Tree(40, 40)
        tree.render(apart[0])
        return box(there[0], image(tree))

    shown(page)
    assert apart[0].shape.bounds() == there[0].shape.bounds() and not apart[0].intersects(there[0])


@pytest.mark.parametrize("other", [None, (0, 0, 1, 1), Path.rect(0, 0, 5, 5)])
def test_what_is_no_thing_is_refused_with_what_to_write(other):
    _, (square,) = standing(lambda: at(0, 0))
    with pytest.raises(TypeError, match=r"intersects\(\) takes another thing that the body made.*paths.intersect"):
        square.intersects(other)


# -- what a tree has at a point --------------------------------------------


def keys_at(tree, *points):
    """The keys of what a tree has at some points."""
    return [getattr(tree.hit_test(*point), "key", None) for point in points]


def test_a_tree_has_an_element_at_a_point_by_its_outline_and_not_by_its_box():
    notched = shapes.polygon([(0, 0), (60, 0), (60, 60), (30, 20), (0, 60)])
    tree = Tree(200, 100)
    tree.render([box(key="notched", position="absolute", left=10, top=10, width=60, height=60, border_shape=notched),
                 box(key="disc", position="absolute", left=100, top=10, width=60, height=60, border_radius=30),
                 box(key="reaching", position="absolute", left=175, top=40, width=10, height=10,
                     border_shape=lambda width, height: Path.rect(-10, -10, 30, 30))])
    assert keys_at(tree, (40, 20), (12, 60), (40, 60)) == ["notched", "notched", None]
    assert keys_at(tree, (130, 40), (102, 12), (158, 68)) == ["disc", None, None]
    # A shape that runs past its box is hit where it does.
    assert keys_at(tree, (168, 33), (160, 33)) == ["reaching", None]


def test_a_tree_has_nothing_where_a_rounded_corner_or_a_shape_cuts_off_what_it_holds():
    tree = Tree(200, 100)
    tree.render([box(box(key="held", width=60, height=60), position="absolute", left=0, top=0, width=60, height=60,
                     border_radius=30, overflow="hidden"),
                 box(box(key="turned", width=40, height=40), position="absolute", left=100, top=20, width=40, height=40,
                     rotate="45deg", key="card")])
    assert keys_at(tree, (30, 30), (2, 2)) == ["held", None]
    assert keys_at(tree, (120, 40), (120, 14), (102, 22)) == ["turned", "turned", None]


def test_a_tree_passes_over_what_the_pointer_passes_over_and_finds_what_is_beneath_or_inside():
    tree = Tree(100, 100)
    tree.render([box(key="under", position="absolute", inset=0),
                 box(box(key="inner", width=20, height=20, pointer_events="auto"), box(key="other", width=20, height=20),
                     key="grain", position="absolute", inset=0, pointer_events="none")])
    assert keys_at(tree, (10, 10), (10, 30), (80, 80)) == ["inner", "under", "under"]


def test_a_tree_has_nothing_off_its_surface_though_an_element_reaches_past_it():
    tree = Tree(100, 60)
    tree.render(box(key="wide", position="absolute", left=-20, top=-20, width=140, height=100))
    assert keys_at(tree, (0, 0), (99, 59)) == ["wide", "wide"]
    assert keys_at(tree, (-1, 30), (100, 30), (50, -1), (50, 60)) == [None] * 4


def test_a_tree_and_its_things_have_the_same_in_front_at_every_point():
    def described(key):
        held = [box(position="absolute", left=5, top=8, width=40, height=30, border_radius=(12, 0), **key("a")),
                box(position="absolute", left=30, top=20, width=40, height=40, z_index=-1, rotate="20deg", **key("b")),
                box(text("on it"), box(position="absolute", left=-10, top=5, width=30, height=20, **key("d")),
                    position="absolute", left=60, top=5, width=30, height=50, overflow="hidden", border_radius=9,
                    border_width=3, **key("c"))]
        return box(held, width=100, height=70, **key("page"))

    tree = Tree(100, 70)
    tree.render(described(lambda name: dict(key=name)))

    @sketch(size=(100, 70))
    def page():
        return described(lambda name: dict(key=name))

    points = [(x + 0.5, y + 0.5) for x in range(0, 100, 7) for y in range(0, 70, 5)]
    with mount(page) as shown:
        whole = shown.find(key="page")
        front = [whole.elements_from_point(*point)[0] for point in points]
        # The words have no key, and lie in the element that has.
        names = [one.key or one.parent.key for one in front]
    assert keys_at(tree, *points) == names and set(names) == {"a", "b", "c", "d", "page"}


@pytest.mark.parametrize("asked", ["to_local", "to_global", "contains_point", "elements_from_point"])
def test_a_point_is_two_finite_numbers(asked):
    _, (square,) = standing(lambda: at(0, 0))
    with pytest.raises(ValueError, match="'y'"):
        getattr(square, asked)(1, math.nan)
    with pytest.raises(TypeError, match="'x'"):
        getattr(square, asked)("1", 1)


@pytest.mark.parametrize("name", ["shape", "place", "parent"])
def test_what_is_worked_out_is_not_assigned(name):
    _, (square,) = standing(lambda: at(0, 0))
    with pytest.raises(AttributeError, match=f"'{name}' is not assigned of .*: it is"):
        setattr(square, name, None)


def test_an_error_of_a_function_of_the_authors_is_raised_as_it_is():
    def body():
        square = box(width=5, height=5)

        def ask():
            square.border_shape = lambda width, height: width.wide
            with pytest.raises(AttributeError, match="'float' object has no attribute 'wide'"):
                square.shape
            square.border_shape = None
        return box(square), ask

    in_a_frame(body)


# -- what is at a point ------------------------------------------------------------------------


def test_what_is_at_a_point_is_answered_front_first_with_and_without_a_key():
    made = {}

    def page():
        made["back"] = at(0, 0, 40, 40, z_index=0)
        made["front"] = at(10, 10, 40, 40, key="front", z_index=2)
        made["label"] = text("label", key="label", position="absolute", left=0, top=0)
        made["later"] = box(made["label"], position="absolute", left=15, top=15, width=40, height=40)
        made["page"] = box(made["back"], made["front"], made["later"], width=200, height=120)
        return made["page"]

    shown(page)
    names = {thing: name for name, thing in made.items()}

    def seen(x, y):
        return [names[thing] for thing in made["page"].elements_from_point(x, y)]
    assert seen(20, 20) == ["front", "label", "later", "back", "page"]
    assert seen(5, 5) == ["back", "page"] and seen(100, 100) == ["page"] and seen(300, 5) == []
    assert made["later"].elements_from_point(20, 20) == [made["label"], made["later"]]


def test_what_is_at_a_point_is_turned_missed_at_a_corner_and_cut_off():
    made = {}

    def page():
        made["turned"] = at(100, 40, 60, 10, rotate="90deg")
        made["disc"] = at(0, 0, 40, 40, border_radius=20)
        made["run over"] = at(-5, 0, 60, 10)
        made["cuts"] = box(made["run over"], position="absolute", left=10, top=60, width=40, height=40, border_radius=20,
                           border=(4, "solid", "#000000"), overflow="hidden")
        made["one way"] = at(-20, -20, 80, 80)
        made["cuts across"] = box(made["one way"], position="absolute", left=150, top=70, width=20, height=20, overflow_x="clip")
        return box(*(made[name] for name in ("turned", "disc", "cuts", "cuts across")))

    shown(page)
    root = made["disc"].parent
    assert root.elements_from_point(130, 20) == [made["turned"], root] and root.elements_from_point(105, 45) == [root]
    assert root.elements_from_point(2, 2) == [root] and root.elements_from_point(20, 2) == [made["disc"], root]
    # In the hole of the border, on the border, in the corner that is rounded off, and past it.
    run_over, cuts = made["run over"], made["cuts"]
    assert root.elements_from_point(30, 66) == [run_over, cuts, root] and root.elements_from_point(30, 61) == [cuts, root]
    assert root.elements_from_point(16, 65) == [root] and root.elements_from_point(60, 66) == [root]
    assert run_over.contains_point(60, 66) and run_over.elements_from_point(60, 66) == []
    # Cut off across alone, it runs over down.
    assert root.elements_from_point(160, 60) == [made["one way"], root] and root.elements_from_point(145, 80) == [root]


def test_nothing_is_at_a_point_off_the_frame_whatever_runs_over_its_edge():
    _, (over, before) = standing(lambda: at(190, 10), lambda: at(-10, -10))
    page = over.parent
    assert page.elements_from_point(199.5, 15) == [over, page] and page.elements_from_point(0, 0) == [before, page]
    assert page.elements_from_point(200, 15) == over.elements_from_point(205, 15) == page.elements_from_point(-1, 5) == []
    assert page.elements_from_point(5, 120) == []
    # A shape is asked of by itself, and is not cut.
    assert over.contains_point(205, 15) and before.contains_point(-1, 5)


def test_a_bare_text_is_answered_as_the_thing_it_is_in():
    made = []

    def page():
        made.append(box("four words run over", width=40, height=10, align_items="flex-start", position="absolute"))
        return box(made)

    shown(page)
    card = made[0]
    y = card._placed.children[0].place.height - 1
    assert y > 20 and not card.contains_point(5, y)
    assert card.parent.elements_from_point(5, y) == [card, card.parent]


def test_what_holds_a_thing_is_walked_outward_to_the_page():
    made = []

    def page():
        made.append(text("save"))
        made.append(box(made[0]))
        made.append(box(when(signal(True), lambda: made[1])))
        return made[2]

    shown(page)
    label, button, root = made
    assert (label.parent, button.parent, root.parent) == (button, root, None)


# -- over random trees ------------------------------------------------------------------------------


class Piece:
    """A box as the test knows it: what it states, what it holds, and where that puts it, worked out without the package."""

    def __init__(self, chance, depth, holder=None):
        self.holder, self.chance = holder, chance
        self.left, self.top = (0, 0) if holder is None else (chance.randrange(-20, 90), chance.randrange(-20, 60))
        self.width, self.height = SIZE if holder is None else (chance.randrange(10, 90), chance.randrange(10, 70))
        self.border = chance.choice([0, 0, 3]) if holder is not None else 0
        self.radius = chance.choice([0, 0, 6, 200]) if holder is not None else 0
        self.turn = chance.choice([0, 0, 0.6, -2.1]) if holder is not None else 0
        self.scale = chance.choice([1, 1, 1.4, 0.5, -0.8, 0]) if holder is not None else 1
        self.lean = chance.choice([0, 0, 0.4])
        self.across = chance.choice([0, 11.5])
        self.z = chance.choice([0, 0, 1, -1])
        self.cuts = chance.random() < 0.3
        self.shown = chance.random() > 0.08 or holder is None
        self.key = chance.choice([None, id(self)])
        self.held = [Piece(chance, depth + 1, self) for _ in range(chance.randrange(4) if depth < 3 else 0)]

    def look(self):
        return dict(left=self.left, top=self.top, width=self.width, height=self.height, border_radius=self.radius,
                    border=(self.border, "solid", "#000000") if self.border else None, rotate=self.turn, scale=self.scale,
                    skew_x=self.lean, translate_x=self.across, z_index=self.z, overflow="hidden" if self.cuts else "visible",
                    display="flex" if self.shown else "none")

    def make(self):
        self.thing = box([piece.make() for piece in self.held], position="absolute", key=self.key, **self.look())
        return self.thing

    def all(self):
        return [self, *(one for piece in self.held for one in piece.all())]

    def around(self):
        return [] if self.holder is None else [*self.holder.around(), self.holder]

    def matrix(self):
        """How a point of the box comes to the page."""
        whole = numpy.eye(3)
        for piece in [*self.around(), self]:
            edge = 0 if piece.holder is None else piece.holder.border
            middle = piece.width / 2, piece.height / 2
            sine, cosine = math.sin(piece.turn), math.cos(piece.turn)
            for step in ([[1, 0, piece.left + edge + piece.across + middle[0]], [0, 1, piece.top + edge + middle[1]], [0, 0, 1]],
                         [[cosine, -sine, 0], [sine, cosine, 0], [0, 0, 1]],
                         [[piece.scale, 0, 0], [0, piece.scale, 0], [0, 0, 1]], [[1, math.tan(piece.lean), 0], [0, 1, 0], [0, 0, 1]],
                         [[1, 0, -middle[0]], [0, 1, -middle[1]], [0, 0, 1]]):
                whole = whole @ numpy.array(step, float)
        return whole

    def there(self):
        return all(piece.shown and piece.scale for piece in [*self.around(), self])

    def covers(self, x, y, inset=0):
        """Whether a point of the page is in the box, or in it ``inset`` from every side, by the distance to its corners."""
        if not self.there():
            return False
        x, y, _ = numpy.linalg.solve(self.matrix(), (x, y, 1))
        x, y, width, height = x - inset, y - inset, self.width - 2 * inset, self.height - 2 * inset
        if not (0 <= x < width and 0 <= y < height):
            return False
        radius = max(0, min(self.radius, self.width / 2, self.height / 2) - inset)
        away = max(radius - x, x - (width - radius), 0), max(radius - y, y - (height - radius), 0)
        return math.hypot(*away) <= radius if all(away) else True

    def polygon(self):
        """Its outline as many corners on the page."""
        radius = min(self.radius, self.width / 2, self.height / 2)
        corners = []
        for quarter, (x, y) in enumerate(((self.width - radius, self.height - radius), (radius, self.height - radius),
                                          (radius, radius), (self.width - radius, radius))):
            for step in range(33):
                angle = (quarter + step / 32) * math.pi / 2
                corners.append((x + radius * math.cos(angle), y + radius * math.sin(angle), 1))
        return (numpy.array(corners) @ self.matrix().T)[:, :2]


def common_area(one, other):
    """The area two convex outlines share, one being cut by each side of the other in turn."""
    def area(corners):
        x, y = corners[:, 0], corners[:, 1]
        return ((x * numpy.roll(y, -1) - y * numpy.roll(x, -1)).sum()) / 2

    if area(other) < 0:
        other = other[::-1]
    for start, end in zip(other, numpy.roll(other, -1, axis=0)):
        if not len(one) or numpy.allclose(start, end):
            continue
        way = end - start
        side = way[0] * (one[:, 1] - start[1]) - way[1] * (one[:, 0] - start[0])
        kept = []
        for index in range(len(one)):
            before, after = one[index - 1], one[index]
            if (side[index - 1] >= 0) != (side[index] >= 0):
                kept.append(before + (after - before) * side[index - 1] / (side[index - 1] - side[index]))
            if side[index] >= 0:
                kept.append(after)
        one = numpy.array(kept)
    return abs(area(one)) if len(one) else 0.0


def searched(root, x, y):
    """What is seen at a point, by asking every box there is and putting what is hit in the order it is painted in."""
    if not (0 <= x < SIZE[0] and 0 <= y < SIZE[1]):
        return []
    hit = []
    for piece in root.all():
        chain = [*piece.around(), piece]
        if piece.covers(x, y) and all(not each.cuts or each.covers(x, y, each.border) for each in chain[:-1]):
            order = [(each.z, each.holder.held.index(each)) for each in chain[1:]]
            hit.append((order, piece))
    # What holds another is painted before it, and a list is less than a longer one it begins.
    return [piece for _, piece in sorted(hit, key=lambda each: each[0], reverse=True)]


@pytest.mark.parametrize("seed", range(24))
def test_over_random_trees_every_answer_is_what_a_slow_search_finds(seed):
    chance = random.Random(seed)
    root = Piece(chance, 0)
    session = shown(lambda: root.make())
    for moment in range(3):
        pieces = root.all()
        for piece in pieces:
            matrix, thing = piece.matrix(), piece.thing
            assert thing.parent is (None if piece.holder is None else piece.holder.thing)
            if all(each.shown for each in [*piece.around(), piece]):
                assert thing.to_global(3, 5) == near(*(matrix @ (3, 5, 1))[:2])
                corners = piece.polygon()
                low, high = corners.min(axis=0), corners.max(axis=0)
                assert thing.shape.bounds() == pytest.approx((*low, *(high - low)), abs=0.1)
            else:
                assert thing.shape == Path()
        for _ in range(60):
            x, y = chance.uniform(-10, SIZE[0] + 10), chance.uniform(-10, SIZE[1] + 10)
            for piece in pieces:
                assert piece.thing.contains_point(x, y) == piece.covers(x, y)
            assert root.thing.elements_from_point(x, y) == [piece.thing for piece in searched(root, x, y)]
            inside = chance.choice(pieces)
            assert inside.thing.elements_from_point(x, y) == [
                piece.thing for piece in searched(root, x, y) if inside in (piece, *piece.around())]
        for one, other in combinations(pieces, 2):
            area = common_area(one.polygon(), other.polygon()) if one.there() and other.there() else 0.0
            # The corners of the test's own outlines lie on the curve and their sides within it.
            if area == 0.0 or area > 0.5:
                assert one.thing.intersects(other.thing) == other.thing.intersects(one.thing) == (area > 0), (area, one.look(), other.look())
        # Another place and another look for some, asked again before a picture and after one.
        for piece in chance.sample(pieces[1:], len(pieces) // 3):
            fresh = Piece(chance, 9, piece.holder)
            for name in ("left", "top", "width", "height", "turn", "scale", "lean", "across", "cuts", "shown", "radius"):
                setattr(piece, name, getattr(fresh, name))
            for name, value in piece.look().items():
                setattr(piece.thing, name, value)
        if moment:
            session.frame(moment / 10)


def test_an_answer_of_a_kept_page_is_that_of_one_made_anew():
    """A thing under a rule, a variable and a computed, moved about and asked in the same words."""
    turn, wide = signal(0.0), signal(20)

    def page_of(made):
        def page():
            made.append(text("mark", classes="mark", width=wide, rotate=computed(lambda: turn() / 2)))
            made.append(box(made[0], classes="holds"))
            return box(made[1], stylesheet=Stylesheet(rule(".mark", border_radius="1em", padding=3),
                                                      rule(".holds", skew_x="8deg", translate_y="50%")))
        return page

    def answers(made):
        mark, holds = made
        return mark.shape, mark.place, mark.to_local(40, 30), holds.elements_from_point(12, 40), mark.intersects(holds)

    kept: list = []
    session = shown(page_of(kept))
    for moment, (angle, width) in enumerate(((0.4, 30), (0.0, 12), (-1.3, 90)), start=1):
        turn.set(angle)
        wide.set(width)
        session.frame(moment / 10)
        afresh: list = []
        shown(page_of(afresh))
        one, other = answers(kept), answers(afresh)
        assert one[:3] == other[:3] and one[4] == other[4]
        assert [kept.index(thing) for thing in one[3]] == [afresh.index(thing) for thing in other[3]]
