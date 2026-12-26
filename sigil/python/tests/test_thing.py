"""What a call in a body answers: how it is changed, what reading it gives, where it stands, and what is refused."""

import random
import warnings

import pytest

from sigil import Graphics, Image, Session, io, sketch, use_frame
from sigil.elements import Element, Kind, Shadow, Span, Stylesheet, Tree, box, canvas, image, rule, ruby, text, var
from sigil.signals import computed, each, signal, when
from sigil.text import _SHORTHANDS, STYLE

RED, WHITE, BLACK = (255, 0, 0, 255), (255, 255, 255, 255), (0, 0, 0, 255)


def shown(body):
    """A session of a sketch whose function is ``body``, whose first frame was drawn."""
    session = Session(sketch(size=(120, 60), fps=10)(body))
    session.frame(0.0)
    return session


def held(make, **ground):
    """What ``make`` answers, in a page that is shown, with its session."""
    kept = []

    def page():
        kept.append(make())
        return box(kept[0], **{"background": "#000000", "align_items": "flex-start", **ground})

    return shown(page), kept[0]


def pixels(session, time):
    return bytes(session.frame(time).render("cpu").rgba8())


# -- changing one, and reading it --------------------------------------------------


def test_what_is_assigned_to_a_thing_is_in_the_next_picture():
    session, square = held(lambda: box(width=10, height=10, background="#ff0000"))
    before = session.frame(0.1).render("cpu")
    square.translate_x = 40
    square.background = "#ffffff"
    after = session.frame(0.2).render("cpu")
    assert (before.pixel(5, 5), before.pixel(45, 5)) == (RED, BLACK)
    assert (after.pixel(5, 5), after.pixel(45, 5)) == (BLACK, WHITE)


def test_an_assignment_in_the_body_is_in_the_first_picture():
    def page():
        square = box(width=10, height=10, background="#ff0000")
        square.background = "#ffffff"
        return box(square, background="#000000")

    assert shown(page).frame(0.0).render("cpu").pixel(5, 5) == WHITE


def test_reading_gives_what_was_written_or_the_initial_value_of_css_and_never_what_came_of_it():
    square, session = None, None

    def page():
        nonlocal square
        square = box(classes="faint", background="#ff0000", font_size=20, transition="width 1s")
        return box(square, stylesheet=[rule(".faint", opacity=0.5, width=20, height=20)], color="#ffffff")

    session = shown(page)
    # Nobody wrote an opacity on it: a rule states one, which is not what was written.
    assert square.opacity == 1.0 and square.color != "#ffffff"
    assert (square.translate_x, square.background, square.font_size) == (0.0, "#ff0000", 20)
    square.width = 20
    session.frame(0.1)
    square.width = 60
    session.frame(0.2)
    session.frame(0.5)
    # It is on its way there, and what was written is where it goes.
    assert square.width == 60 and 20 < square.bounds[2] < 60
    square.opacity = None
    assert square.opacity == 1.0


@pytest.mark.parametrize("name, value", [
    ("padding", (1, 2, 3)), ("border", "1px solid red"), ("transition", "opacity 1s"), ("gap", 4), ("z_index", 3),
    ("mojikumi", {("ideographs", "letters"): 0.5}), ("tab_stops", [120, (300, "right", ".")]),
    ("text_decoration", "underline wavy red 2px"),
    ("background", "#123456"), ("classes", "card"), ("box_shadow", Shadow(0, 0, 4, 0, "#ff0000")), ("margin_left", 5),
])
def test_what_is_read_can_be_written_back_and_is_no_change(name, value):
    session, square = held(lambda: box(width=10, height=10))
    setattr(square, name, value)
    before = pixels(session, 0.1)
    setattr(square, name, getattr(square, name))
    assert pixels(session, 0.2) == before
    setattr(square, name, getattr(square, name))
    assert not session.instance.wants()


@pytest.mark.parametrize("name, value, read", [
    ("classes", "wide tall", frozenset({"wide", "tall"})), ("classes", ["wide", "tall"], frozenset({"wide", "tall"})),
    ("classes", None, frozenset()),
    ("border", "1px solid", (1, "solid", "currentcolor")), ("border_left", "2px solid red", (2, "solid", "red")),
    ("outline", "1px solid red", (1, "solid", "red")), ("transition", "opacity 1s", "opacity 1.0s ease 0.0s normal"),
    ("stylesheet", [rule(".a", width=3)], Stylesheet(rule(".a", width=3))),
    ("text_decoration", "2px red underline", "underline red 2px"), ("text_decoration", "none", "none"),
    ("text_emphasis", "filled dot", "filled dot"), ("white_space", "nowrap", "nowrap"), ("white_space", "normal", "normal"),
    ("flex", "1 auto", (1, 1, "auto")), ("flex", 2, (2, 1, "0%")), ("flex_basis", None, "auto"),
    ("padding", "1px 2px", "1px 2px"), ("border_width", (1, 2), (1, 2)), ("background", "red", "red"),
])
def test_what_is_read_is_what_was_written_or_what_its_text_says_before_and_after_a_picture(name, value, read):
    session, square = held(lambda: box(width=10, height=10))
    setattr(square, name, value)
    assert getattr(square, name) == read
    session.frame(0.1)
    assert getattr(square, name) == read


def test_the_words_of_the_type_are_assigned_and_read_back():
    session, word = held(lambda: text("東京 one", font_size=8))
    wide, high = word.bounds[2:]
    word.text_transform = "uppercase"
    word.horizontal_scale = 2
    word.text_decoration = "underline"
    word.text_decoration_color = (1, 0, 0)
    assert (word.text_transform, word.horizontal_scale, word.text_decoration) == ("uppercase", 2, "underline #ff0000ff")
    assert word.bounds[2] > 1.9 * wide
    lined = pixels(session, 0.1)
    # One of the parts takes the place of what the whole said of it, and None takes back all it states.
    word.text_decoration_line = "none"
    assert word.text_decoration == "#ff0000ff" and pixels(session, 0.2) != lined
    word.text_decoration = word.text_transform = word.horizontal_scale = None
    assert (word.text_decoration, word.text_decoration_color, word.text_transform) == ("none", "currentcolor", "none")
    assert word.bounds[2:] == (wide, high)


def test_a_whole_of_which_a_part_is_followed_is_read_by_its_parts():
    _, word = held(lambda: text("one", text_decoration="underline"))
    ink = signal("#ff0000")
    word.text_decoration_color = ink
    assert word.text_decoration_color is ink and word.text_decoration_line == "underline"
    with pytest.raises(AttributeError, match="'text_decoration' has no text while its 'text_decoration_color' is"):
        word.text_decoration
    with pytest.warns(UserWarning, match="'text_decoration_color' of .* followed a signal"):
        word.text_decoration = "none"
    word.white_space = whole = computed(lambda: "pre")
    assert word.white_space is whole
    word.text_decoration = given = var("lines", "overline")
    assert word.text_decoration == given


@pytest.mark.parametrize("name", sorted({*STYLE, *_SHORTHANDS}))
def test_a_word_of_the_type_that_nobody_wrote_is_read_as_what_changes_nothing_or_refused(name):
    words = "漢字「かな」。Office 1/2 “A” dot, a_ long hyphen\u00adated word\tand\n more  spaces"

    def page():
        nonlocal shown
        shown = text(ruby("東京", "とうきょう"), words, width=150)
        return box(shown)

    shown = None
    session = Session(sketch(size=(200, 300))(page))
    before = pixels(session, 0.0)
    try:
        unwritten = getattr(shown, name)
    except AttributeError as refusal:
        assert "was never written, so there is nothing to read" in str(refusal)
        assert name in {"direction", "font_family", "hanging_punctuation", "lang", "line_margin", "no_line_end",
                        "no_line_start"}
    else:
        setattr(shown, name, unwritten)
        assert pixels(session, 0.1) == before


def test_a_ruby_is_the_content_of_a_text_and_refused_where_a_move_paints_it():
    session, word = held(lambda: text("東京", font_size=20))
    plain = word.bounds[3]
    word.content = ruby("東京", "とうきょう")
    assert word.bounds[3] > plain
    session.frame(0.1)
    _, moved = held(lambda: text("東京", move=lambda piece: None))
    with pytest.raises(TypeError, match="the annotation of a ruby belongs to no piece"):
        moved.content = ["へ", ruby("東京", "とうきょう")]
    assert moved.content == "東京"


def test_the_last_of_two_assignments_that_state_one_side_stands():
    _, square = held(lambda: box(width=10, height=10))
    square.padding = (1, 2, 3)
    assert (square.padding_top, square.padding_left, square.padding_bottom) == (1, 2, 3)
    square.padding_left = 9
    assert (square.padding_left, square.padding_right) == (9, 2)
    square.padding = 4
    assert (square.padding_left, square.padding_right) == (4, 4)


def test_the_content_of_a_text_and_of_an_image_is_assigned(tmp_path):
    session, word = held(lambda: text("a", font_size=20))
    narrow = word.bounds[2]
    word.content = "abcdef"
    assert word.content == "abcdef" and word.bounds[2] > 3 * narrow
    word.content = Span("a", "b", color="#ff0000")
    session.frame(0.1)
    word.content = ""
    session.frame(0.2)
    assert word.bounds[2] == 0
    with pytest.raises(TypeError, match="None is nothing to show: write '' for no text"):
        word.content = None
    session, shown = held(lambda: image(Graphics(3, 3)))
    file = tmp_path / "six.png"
    io.save(Image.from_rgba8(6, 4, bytes(96)), file)
    shown.content = str(file)
    assert shown.content.width == 6 and shown.bounds[2:] == (6, 4)
    _, square = held(box)
    with pytest.raises(AttributeError, match="a box shows nothing of its own: assign to what is in it"):
        square.content = "a"


def test_the_classes_and_the_stylesheet_of_a_thing_are_assigned():
    session, square = held(lambda: box(width=10, height=10, background="#000000"),
                           stylesheet=[rule(".hot", outline_color="#ff0000", outline_style="solid", outline_width=2)])
    assert session.frame(0.1).render("cpu").pixel(11, 5) == BLACK
    square.classes = ["hot"]
    assert session.frame(0.2).render("cpu").pixel(11, 5) == RED
    square.classes = None
    assert session.frame(0.3).render("cpu").pixel(11, 5) == BLACK


def test_the_bounds_are_where_it_is_seen_with_all_that_was_assigned_before():
    _, square = held(lambda: box(width=10, height=20), padding=5)
    assert square.bounds == (5, 5, 10, 20)
    square.width, square.margin_top = 30, 4
    assert square.bounds == (5, 9, 30, 20)
    # A transform moves what is seen and nothing that is laid out.
    square.translate_y = 7
    assert square.bounds == (5, 16, 30, 20) and square.place[:4] == (5, 9, 30, 20)


def test_an_equal_assignment_is_none():
    session, square = held(lambda: box(width=10, height=10, background="#ff0000"))
    square.width, square.background, square.opacity = 10, "#ff0000", 0.5
    session.frame(0.1)
    square.opacity = 0.5
    square.width = 10
    assert not session.instance.wants()
    square.opacity = 0.25
    assert session.instance.wants()


# -- live values -------------------------------------------------------------------


def test_a_live_value_assigned_is_followed_and_a_plain_one_ends_that_with_one_warning():
    level = signal(10)
    session, square = held(lambda: box(width=10, height=10))
    square.width = level
    assert square.width is level and square.bounds[2] == 10
    level.set(30)
    assert square.bounds[2] == 30
    with pytest.warns(UserWarning, match="'width' of .* followed a signal, and the plain value assigned here ends") as told:
        square.width = 5
    assert told[0].filename == __file__
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        square.width = 6
        level.set(50)
        session.frame(0.1)
    assert square.bounds[2] == 6


def test_a_value_named_by_a_variable_is_assigned_as_it_is_given():
    session, square = held(lambda: box(width=10, height=10), variables={"ink": "#ff0000"})
    square.background = var("ink")
    assert session.frame(0.1).render("cpu").pixel(5, 5) == RED


# -- where one stands -----------------------------------------------------------------


def test_a_thing_given_to_two_elements_is_refused():
    def page():
        mark = text("a")
        return box(box(mark), box(mark))

    with pytest.raises(ValueError, match="stands in another already.*call its component again for another"):
        shown(page)


def test_a_thing_shown_in_two_places_by_what_comes_later_is_refused():
    both = signal(False)

    def page():
        mark = text("a")
        return box(box(mark), when(both, lambda: mark))

    session = shown(page)
    both.set(True)
    with pytest.raises(ValueError, match="is shown in two places: a thing stands in one, so call its component again"):
        session.frame(0.1)


def test_a_thing_refused_a_second_place_goes_on_in_its_first_and_takes_the_other_once_that_is_free():
    first, second = signal(True), signal(None)

    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        page.beside = beside = box(width=10, height=10, background="#ff0000")
        page.holds = lambda: second.set([beside, mark])
        return box(box(when(first, lambda: mark), height=20), box(second, height=20), background="#000000")

    session = shown(page)
    here, there = session.context.tree.root.children[0].children
    page.holds()
    with pytest.raises(ValueError, match="is shown in two places"):
        session.frame(0.1)
    # Only the thing itself is kept out of there, it is told once, and what is assigned shows.
    for moment, width in ((0.2, 30), (0.3, 40)):
        page.mark.width = width
        image = session.frame(moment).render("cpu")
        assert [len(each.children) for each in (here, there)] == [1, 1]
        assert image.pixel(width - 5, 5) == RED and image.pixel(5, 25) == RED and image.pixel(5, 35) == BLACK
    first.set(False)
    image = session.frame(0.4).render("cpu")
    assert [len(each.children) for each in (here, there)] == [0, 2]
    assert image.pixel(35, 35) == RED and image.pixel(5, 5) == BLACK
    page.mark.width = 50
    assert session.frame(0.5).render("cpu").pixel(45, 35) == RED


def test_a_second_place_that_is_taken_back_leaves_the_thing_in_its_first():
    second = signal(None)

    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        page.take = lambda: second.set(mark)
        return box(box(mark, height=20), box(second, height=20), background="#000000")

    session = shown(page)
    page.take()
    with pytest.raises(ValueError, match="is shown in two places"):
        session.frame(0.1)
    second.set(None)
    page.mark.width = 30
    assert session.frame(0.2).render("cpu").pixel(25, 5) == RED and page.mark.bounds == (0, 0, 30, 10)


def test_a_thing_two_rows_answer_is_in_the_row_that_had_it():
    names = signal(["a"])

    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        return box(each(names, lambda name: mark), background="#000000")

    session = shown(page)
    names.set(["a", "b"])
    with pytest.raises(ValueError, match="is shown in two places"):
        session.frame(0.1)
    page.mark.width = 30
    assert session.frame(0.2).render("cpu").pixel(25, 5) == RED
    names.set(["b"])
    assert session.frame(0.3).render("cpu").pixel(25, 5) == RED and page.mark.bounds == (0, 0, 30, 10)


def test_a_thing_shown_on_another_tree_too_is_refused_there_and_goes_on_in_its_place():
    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        other = Tree(50, 50)

        @use_frame
        def show(frame):
            mark.width = 10 + 100 * frame.time
            if frame.time == 0.1:
                other.render(mark)
        return box(mark, background="#000000")

    session = shown(page)
    with pytest.raises(ValueError, match="is shown in two places"):
        session.frame(0.1)
    assert session.frame(0.2).render("cpu").pixel(25, 5) == RED and page.mark.bounds == (0, 0, 30, 10)


def test_a_thing_is_measured_as_it_is_now_and_goes_on_standing_where_it_does():
    measured, words = [], signal("one")

    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        holder = box(mark, each(["a"], lambda name: box(height=5)), text(words, font_size=10), padding=5)
        other = Tree(100, 100)
        measured.append(other.measure(holder))

        @use_frame
        def grow(frame):
            mark.width = 40 + 100 * frame.time
            measured.append(other.measure(holder))
        return box(holder, background="#000000", align_items="flex-start")

    session = shown(page)
    image = session.frame(0.2).render("cpu")
    assert measured[0][0] < 40 and [width for width, _ in measured[1:]] == [50, 70]
    assert page.mark.bounds == (5, 5, 60, 10) and image.pixel(60, 10) == RED
    session.frame(0.3)
    assert page.mark.bounds == (5, 5, 70, 10)


def test_a_thing_may_go_from_one_place_to_another_and_keeps_what_was_assigned():
    first = signal(True)

    def page():
        page.mark = mark = box(width=10, height=10, background="#ff0000")
        return box(box(computed(lambda: mark if first() else None), height=20),
                   box(computed(lambda: None if first() else mark), height=20), background="#000000")

    session = shown(page)
    page.mark.width = 30
    first.set(False)
    assert session.frame(0.1).render("cpu").pixel(25, 25) == RED
    assert page.mark.bounds == (0, 20, 30, 10)


def test_a_thing_that_is_gone_takes_an_assignment_and_shows_nothing():
    there = signal(True)

    def page():
        def mark():
            page.mark = box(width=10, height=10, background="#ff0000")
            return page.mark
        return box(when(there, mark), background="#000000")

    session = shown(page)
    there.set(False)
    session.frame(0.1)
    gone = page.mark
    gone.background = "#ffffff"
    gone.repaint()
    assert not session.instance.wants()
    assert gone.background == "#ffffff" and session.frame(0.2).render("cpu").pixel(5, 5) == BLACK
    with pytest.raises(ValueError, match="which stands nowhere on the frame"):
        gone.bounds


def test_the_bounds_are_not_asked_in_the_body():
    def page():
        return box(box().bounds)

    with pytest.raises(ValueError, match="once the body has returned what holds it.*under @use_frame"):
        shown(page)


def test_a_list_keeps_the_things_it_goes_on_showing():
    names = signal(["a", "b", "c"])
    made = {}

    def page():
        def one(name):
            made[name] = box(width=10, height=10)
            return made[name]
        return box(each(names, one), flex_direction="row", align_items="flex-start")

    session = shown(page)
    kept = dict(made)
    kept["c"].width = 40
    names.set(["c", "a"])
    session.frame(0.1)
    assert made == kept and [kept[name].bounds[0] for name in "ca"] == [0, 40]


# -- repainting --------------------------------------------------------------------------


def test_repaint_runs_a_drawing_again_that_read_a_plain_list():
    marks, ran = [], []

    def draw(pen):
        ran.append(len(marks))
        for x in marks:
            pen.no_stroke()
            pen.fill("#ff0000")
            pen.rect(x, 0, 4, 10)

    session, sheet = held(lambda: canvas(draw, width=60, height=10))
    marks.append(20)
    # Nothing tells of a plain list, so what was drawn stands.
    assert session.frame(0.1).render("cpu").pixel(22, 5) == BLACK and not session.instance.wants()
    sheet.repaint()
    assert session.instance.wants()
    assert session.frame(0.2).render("cpu").pixel(22, 5) == RED
    assert ran == [0, 1] and not session.instance.wants()


# -- what is refused ----------------------------------------------------------------------


@pytest.mark.parametrize("assign, error, said", [
    (lambda made: setattr(made, "widht", 3), AttributeError, "a box declares no 'widht': did you mean 'width'"),
    (lambda made: setattr(made, "opacity", "loud"), Exception, "opacity"),
    (lambda made: setattr(made, "width", "wide"), ValueError, "width"),
    (lambda made: setattr(made, "bounds", 1), AttributeError, "it is where it is seen, to be read: assign what moves it"),
    (lambda made: setattr(made, "key", "a"), AttributeError, "where it is called"),
    (lambda made: made.colour, AttributeError, "did you mean 'color'"),
    (lambda made: made.height, AttributeError, "bounds, which is"),
    (lambda made: setattr(made, "vertical_align", "super"), AttributeError, "is of a span and the text it is in"),
    (lambda made: made.replace(width=3), TypeError, "as in thing.width = 5"),
    (lambda made: delattr(made, "width"), AttributeError, "assign None to it"),
], ids=["a name", "a number", "a length", "bounds", "key", "a name read", "height", "of a span", "replace", "del"])
def test_what_a_thing_does_not_take_is_refused_at_its_line_with_what_to_write(assign, error, said):
    session, square = held(lambda: box(width=10))
    with pytest.raises(error, match=said):
        assign(square)
    # It stands as it was.
    session.frame(0.1)
    assert square.width == 10 and square.bounds[2] == 10


@pytest.mark.parametrize("name, wrong", [
    ("border", "2px solid redd"), ("border_left", "wide"), ("outline", (1, "solid", "redd")), ("border", (-1, "solid", "red")),
    ("transition", "widht 1s"), ("float", "middle"), ("clear", "up"), ("shape_outside", "round"), ("shape_margin", "wide"),
    ("wrap_flow", "all"), ("stylesheet", 3), ("column_count", 1.5), ("column_rule", "1px solid redd"), ("column_width", 0),
    ("text_transform", "loud"), ("text_decoration", "wavey"), ("tab_stops", 120), ("mojikumi", {"ideographs": 0.5}),
    ("hyphenate_limit_lines", 1.5), ("word_break", 3), ("text_indent", "far"), ("white_space", "some"), ("flex", "1 2 3"), ("flex", "wide"),
    ("column_fill", "even"), ("orphans", 0), ("widows", "two"), ("flow_into", 3), ("flow_from", 3),
])
def test_a_wrong_value_is_refused_at_its_line_and_what_else_is_assigned_shows(name, wrong):
    session, made = held(lambda: text("a", width=10))
    made.width = 40
    with pytest.raises((TypeError, ValueError)):
        setattr(made, name, wrong)
    made.opacity = 0.5
    session.frame(0.1)
    assert made.bounds[2] == 40 and session.context.tree.root.children[0].children[0].own["opacity"] == 0.5


def test_what_is_refused_only_in_the_picture_is_let_go_of_alone():
    # What a variable comes to is not known at the line.
    session, made = held(lambda: box(width=10), variables={"size": "red"})
    made.width, made.height, made.opacity = 40, var("size"), 0.5
    made.border = "2px solid #ff0000"
    with pytest.raises(ValueError, match="height"):
        session.frame(0.1)
    image = session.frame(0.2).render("cpu")
    assert made.bounds == (0, 0, 40, 4) and made.opacity == 0.5
    assert image.pixel(20, 1) == (128, 0, 0, 255) and image.pixel(41, 1) == BLACK


def test_a_thing_is_not_assigned_to_in_a_drawing_or_a_computed():
    def by_drawing():
        square = box()
        return box(square, canvas(lambda pen: setattr(square, "width", 3), height=5))

    def by_computed():
        square = box()
        return box(square, text(computed(lambda: setattr(square, "width", 3) or "")))

    for body in (by_drawing, by_computed):
        with pytest.raises(RuntimeError, match="'width' of .* is assigned inside .*: assign it in a function under "
                                               "@use_frame, or give it a signal or a computed to follow"):
            shown(body)


def test_elements_of_a_sketch_that_is_a_class_are_values_as_before():
    class Page:
        def setup(self):
            self.mark = box(width=5)
            return box(self.mark, self.mark)

    made = Session(sketch(size=(20, 20))(Page))
    made.frame(0.0)
    mark = made.instance.mark
    assert mark == box(width=5) and mark.replace(width=6) == box(width=6)
    with pytest.raises(AttributeError):
        mark.width = 6


# -- what is kept is what a new one would be ---------------------------------------------------


def test_a_kept_page_is_the_one_made_anew_and_the_one_played_again_whatever_was_assigned():
    """Over a random history of assignments, lists and conditions."""
    offered = {
        "width": [10, 25, "50%", None], "opacity": [0.2, 0.5, 1.0, None], "background": ["#ff0000", "#00ff00", None],
        "translate_x": [0, 7, 21], "padding": [0, 3, (1, 5)], "padding_left": [0, 8], "classes": [None, "wide", "wide faint"],
        "color": ["#ffffff", "#8080ff", None], "font_size": [8, 14, None], "border": ["2px solid blue", None],
    }
    chance = random.Random(11)
    history = [[(chance.randrange(4), name, chance.choice(offered[name]))
                for name in (chance.choice(list(offered)) for _ in range(chance.randrange(4)))] for _ in range(50)]
    lists = [chance.sample(range(4), chance.randrange(5)) for _ in range(50)]

    def page_of(things, order):
        def page():
            for number in range(4):
                things.append(box(text(str(number)), width=20, height=12, background="#404040"))
            return box(each(order, lambda number: things[number]), background="#101820",
                       stylesheet=[rule(".wide", height=20), rule(".faint", opacity=0.4)])
        return page

    def played(until):
        things, order = [], signal([0, 1, 2, 3])
        session = shown(page_of(things, order))
        for moment in range(until):
            for number, name, value in history[moment]:
                setattr(things[number], name, value)
            order.set(lists[moment])
            yield session, things, order, (moment + 1) / 10

    for moment, (session, _, order, time) in enumerate(played(50), start=1):
        kept = pixels(session, time)
        if moment % 7:
            continue
        # All assigned at once to things that never stood anywhere.
        things, fresh_order = [], signal(lists[moment - 1])
        fresh = Session(sketch(size=(120, 60), fps=10)(page_of(things, fresh_order)))
        fresh.start()
        for step in history[:moment]:
            for number, name, value in step:
                setattr(things[number], name, value)
        assert pixels(fresh, time) == kept, moment
    again = [pixels(session, time) for session, _, _, time in played(50)]
    assert again[-1] == kept


def test_a_kind_of_an_authors_own_is_a_thing_too():
    class Plate(Kind):
        name = "plate"

    session, plate = held(lambda: Element(Plate(), width=10, height=10, background="#ff0000"))
    plate.width = 40
    assert session.frame(0.1).render("cpu").pixel(35, 5) == RED
