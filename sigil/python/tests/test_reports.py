"""What a mistake in a sketch is told as: the author's own lines, wherever it comes to light."""

import re
import sys
import textwrap
import warnings
from dataclasses import dataclass

import pytest

from sigil import _reports, cli, plates, sketch, use_frame, world
from sigil.elements import Kind, Layout, Place, Rule, Tree, box, rule, span, text
from sigil.elements import naming
from sigil.live import Live
from sigil.loader import load
from sigil.session import Session
from sigil.signals import ReadOnceWarning, each, owner, signal
from sigil.testing import mount

HEAD = """from sigil import sketch, use_bounds, use_frame
from sigil.elements import box, canvas, image, row, rule, span, text
from sigil.signals import computed, each, signal, when
from sigil.world import camera, cuboid, group, material, scene
"""


class Told:
    """The one report of a sketch file, or the one that says ``said``, and the lines that are marked ``#1`` and on.

    ``stands`` is what a host goes on saying of one that started.
    """

    def __init__(self, folder, source, frames=3, said=""):
        self.path = folder / "page.py"
        self.source = HEAD + textwrap.dedent(source)
        self.path.write_text(self.source, encoding="utf-8")
        self.reports = []
        try:
            live = Live(self.path, target="cpu", report=self.reports.append)
        except RuntimeError as problem:
            self.reports.append(str(problem))
        else:
            for _ in range(frames):
                live.step(0.1)
            self.stands = live.error
        self.reports = [report for report in self.reports if said in report]
        assert len(self.reports) == 1, self.reports
        self.text = self.reports[0]

    def line(self, mark, name):
        """The line of a mark, as a report names it."""
        number = next(number for number, line in enumerate(self.source.splitlines(), 1) if line.endswith(f"#{mark}"))
        return f'File "{self.path}", line {number}, in {name}\n'

    def names(self, *lines):
        """Whether these are the lines it names, in this order, and each once."""
        return self.text.count("  File ") == len(lines) and self.text.count(_reports.PACKAGE) == 0 and (
            [self.text.find(self.line(*each)) for each in lines] == sorted(self.text.find(self.line(*each)) for each in lines)
            and all(self.line(*each) in self.text for each in lines))


# -- the line -----------------------------------------------------------------------------------


def test_a_misspelt_keyword_and_a_wrong_value_name_the_component_and_the_line_that_called_it(tmp_path):
    for written, said in (("widht=3", "TypeError: 'widht' is not something a box declares: did you mean 'width'?"),
                          ("width='wide'", "ValueError: on a box under BoxLayout: 'wide' is not a value of 'width'"),
                          ("opacity='half'", "TypeError: 'opacity' takes a number")):
        told = Told(tmp_path, f"""
            def card(title):
                return box(text(title), {written})  #1

            @sketch
            def page():
                return box(card("Drums"))  #2
        """)
        assert said in told.text and told.names((2, "page"), (1, "card")), told.text


@pytest.mark.parametrize("word", ["widht=3", "backgroud='red'", "starting_style=dict(opactiy=0)"])
def test_a_misspelt_word_of_a_rule_is_warned_of_once_by_the_line_of_the_rule_though_nothing_matches_it(tmp_path, word):
    path, reports = tmp_path / "page.py", []
    path.write_text(HEAD + textwrap.dedent(f"""
        def sheet(wide):
            return [
                rule(".shown", width=wide),
                rule(".never", {word}),
            ]

        @sketch
        class Page:
            def draw(self):
                return box(box(classes="shown"), stylesheet=sheet(self.context.clock.frame_count))
    """), encoding="utf-8")
    with pytest.warns(UserWarning, match="in the rule '.never': .*did you mean '") as given:
        live = Live(path, target="cpu", report=reports.append)
        for _ in range(3):
            live.step(0.1)
    assert reports == []
    [warning] = given
    line = next(number for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if "never" in line)
    assert (warning.filename, warning.lineno) == (str(path), line)


@pytest.mark.filterwarnings("error")
def test_a_word_of_a_span_in_a_rule_is_not_taken_for_a_misspelt_one():
    Tree(20, 20, stylesheet=[rule(".never", vertical_align="super")]).render(box())


@pytest.mark.filterwarnings("error")
def test_a_rule_may_state_what_a_kind_or_a_layout_written_below_it_takes():
    sheet = [rule(".dial", needel_width=3), rule(".fan", colum_gaps=4), rule(".other", quite_unlike_anything=5)]

    class Dial(Kind):
        name = "dial"
        declares = Kind.declares | {"needel_width"}

    @dataclass
    class FanSettings:
        colum_gaps: float = 0.0

    class Fan(Layout):
        Settings = FanSettings

    assert Dial.declares >= {"needel_width"} and Fan.Settings is FanSettings
    assert {"needel_width", "colum_gaps"} <= naming.DECLARED | naming.SETTINGS

    tree = Tree(20, 20)
    tree.render(box(box(classes="shown"), stylesheet=sheet))
    assert tree.lay_out() is None


def test_a_misspelt_setting_of_a_sketch_and_a_word_of_a_span_say_the_nearest():
    with pytest.raises(TypeError, match=r"^sise is not a sketch setting: did you mean size\?$"):
        sketch(sise=(320, 160))
    with pytest.raises(TypeError, match="'vertical_algn' is neither: did you mean 'vertical_align'\\?$"):
        span("2", vertical_algn="super")


def test_a_computed_that_raises_in_a_text_names_its_own_line_and_the_texts(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            total = signal(0)

            def share():
                return 1 / total()  #1

            return box(text("Share"),
                       text(computed(share)))  #2
    """)
    assert told.names((1, "share"), (2, "page")) and "made here:" in told.text, told.text
    assert "'content' follows Computed(share: raises ZeroDivisionError" in told.text


def test_a_value_that_becomes_wrong_later_names_the_line_of_what_follows_it(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            wide = signal(10)

            @use_frame
            def change(frame):
                if frame.time > 0.05:
                    wide.set("wide")

            return box(box(width=wide),  #1
                       text("b"))
    """)
    assert told.names((1, "page")) and "'width' follows Signal('wide')" in told.text, told.text


def test_what_a_rule_states_wrongly_names_the_line_of_the_rule(tmp_path):
    told = Told(tmp_path, """
        SHEET = [
            rule(".title", padding=4),
            rule(".card", padding=16, width="wide"),  #1
        ]

        @sketch
        def page():
            return box(box(classes="card"), stylesheet=SHEET)
    """)
    assert told.names((1, "<module>")) and "in the rule '.card'" in told.text, told.text
    assert "the rule is written here:" in told.text


def test_what_was_assigned_names_the_line_that_assigned_it_where_nothing_could_tell_there(tmp_path):
    told = Told(tmp_path, """
        def narrow(thing):
            thing.display = "sideways"  #1

        @sketch
        def page():
            shown = box(width=3)
            narrow(shown)  #2
            return box(shown)
    """)
    assert told.names((2, "page"), (1, "narrow")) and "'display' was assigned here:" in told.text, told.text
    told = Told(tmp_path, """
        @sketch
        def page():
            shown, wide = box(), signal("wide")

            @use_frame
            def change(frame):
                shown.width = wide  #1

            return box(shown)
    """)
    assert told.names((1, "change")) and "'width' was assigned here:" in told.text, told.text


@pytest.mark.parametrize("word, value", [
    ("align_items", "'centre'"), ("margin_top", "'lots'"), ("flex_basis", "'wide'"), ("grid_template_columns", "'1fr 2frr'"),
    ("starting_style", "dict(width='wide')"), ("ending_style", "dict(margin_left='wide')"), ("z_index", "'nan'"),
    ("transition", "'widht 1s'"), ("background", "lambda width, height: {}"),
    ("border_shape", "lambda width, height: 3"), ("filter", "lambda drawing: 3"), ("opacity", "signal('half')"),
    ("border", "var('edge')"), ("white_space", "var('edge')")])
def test_a_word_that_was_assigned_names_that_line_however_the_error_spells_it(tmp_path, word, value):
    told = Told(tmp_path, f"""
        from sigil.elements import var

        @sketch
        def page():
            shown = box(height=9, width=8, background="red")
            shown.{word} = {value}  #1
            shown.height = 10
            return box(shown, variables=dict(edge=(1, 2, 3)))
    """)
    assert told.names((1, "page")) and "was assigned here:" in told.text, told.text


def test_a_word_that_an_error_only_quotes_is_not_blamed(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            song = signal({})
            title = text(computed(lambda: song()["color"]))  #1
            title.color = "red"
            return box(title)
    """)
    assert "assigned here" not in told.text and told.text.count(told.line(1, "page")) == 1, told.text
    told = Told(tmp_path, """
        @sketch
        def page():
            shown = box()
            shown.height = 10
            shown.width = "height"  #1
            return box(shown)
    """)
    assert told.names((1, "page")) and "'width' was assigned here:" in told.text, told.text


@pytest.mark.parametrize("items, said", [
    ("['a', ['a']]", "TypeError: ['a'] cannot be hashed"), ("'aa'", "TypeError: each takes a collection of items, not 'aa'"),
    ("{'a', 'b'}", "TypeError: each takes a collection of items, not {'a', 'b'}"),
    ("max", "TypeError: each takes a collection of items, not <built-in function max>")])
def test_what_is_wrong_with_a_list_names_the_line_of_its_each_at_the_start_and_later(tmp_path, items, said):
    for at in ("0", "1"):
        told = Told(tmp_path, f"""
            def names(items):
                return row(each(items, text))  #1

            @sketch
            def page():
                items = signal([] if {at} else {items})

                @use_frame
                def change(frame):
                    items.set({items})

                return box(names(items))  #2
        """)
        assert said in told.text and told.names((2, "page"), (1, "names")), told.text
        assert "raised by the list of each(Signal(" in told.text


def test_a_list_and_a_condition_that_raise_name_their_own_line_and_the_one_they_are_given_on(tmp_path):
    for given, what in (("each(chosen, text)", "raised by the list of each("),
                        ("when(chosen, lambda: text('a'))", "raised by the condition of when(")):
        told = Told(tmp_path, f"""
            @sketch
            def page():
                names = signal([])

                @computed
                def chosen():
                    return names()[3]  #1

                return box({given})  #2
        """)
        assert what in told.text and told.names((1, "chosen"), (2, "page")), told.text


def test_one_wrong_signal_that_many_follow_is_told_once_with_how_many(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            wide = signal(3)

            @use_frame
            def change(frame):
                wide.set("wide")

            return row(*[box(width=wide) for _ in range(300)])  #1
    """)
    assert told.names((1, "page")) and told.text.count("follows Signal('wide')") == 1, told.text
    assert told.text.endswith("\nand the same of 299 others"), told.text


def test_of_many_mistakes_in_one_frame_the_first_few_are_told_and_the_others_counted(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            wide = signal(3)

            @use_frame
            def change(frame):
                wide.set("wide")

            return row(*[box(width=wide, key=f"bar {each}") for each in range(30)])  #1
    """)
    assert told.text.count("follows Signal('wide')") == 5 and told.text.endswith("\nand 25 other mistakes"), told.text


def test_computeds_that_raise_in_one_frame_each_name_their_own_line(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            sizes = signal(dict(wide=2, high=3))
            first = computed(lambda: sizes()["wide"])  #1
            second = computed(lambda: sizes()["high"])  #2

            @use_frame
            def change(frame):
                sizes.set({})

            return box(
                box(width=first),  #3
                box(width=second))  #4
    """)
    assert told.names((1, "<lambda>"), (3, "page"), (2, "<lambda>"), (4, "page")), told.text


@pytest.mark.parametrize("component, begins", [("star", (1, "star")), ("lambda name: {}", (2, "<lambda>"))])
def test_a_row_that_answers_no_child_names_the_line_its_component_begins_on_that_of_a_lambda_too(tmp_path, component, begins):
    told = Told(tmp_path, f"""
        def star(name):  #1
            return {{}}

        @sketch
        def page():
            names = signal([])

            @use_frame
            def change(frame):
                names.set(["bad"])

            return box(each(names, {component}))  #2

        def another():
            pass
    """)
    assert "it is written here:" in told.text and "answered by the component of row 'bad' of each(" in told.text
    assert told.names(begins, (2, "page")), told.text


def test_a_live_value_that_raises_in_a_new_row_is_told_by_its_line_as_it_is_reported_and_for_as_long_as_it_keeps_the_row_out(tmp_path):
    told = Told(tmp_path, """
        def star(name):
            return text(computed(lambda: {"a": "first"}[name]))  #1

        @sketch
        def page():
            names = signal(["a"])

            @use_frame
            def change(frame):
                names.set(["a", "bad"])

            return box(each(names, star))  #2
    """)
    assert told.text.startswith("making a row failed:") and told.stands.startswith("making a row failed:")
    for said in (told.text, told.stands):
        # The value, and the thing that shows it by the way there from the list.
        assert said.count("  File ") == 3 and _reports.PACKAGE not in said, said
        assert [said.count(told.line(1, "<lambda>")), said.count(told.line(1, "star")), said.count(told.line(2, "page"))] == [1, 1, 1]


def test_a_thing_that_a_row_may_not_hold_names_its_own_line_for_as_long_as_the_row_is_left_out(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            card, left, right = text("card"), signal(["a"]), signal([])  #1

            @use_frame
            def change(frame):
                right.set(["b"])

            return box(row(each(left, lambda name: card)), row(each(right, lambda name: card)))
    """)
    assert "is shown in two places" in told.text and told.names((1, "page")), told.text
    assert told.stands.count(told.line(1, "page")) == told.stands.count("  File ") == 1, told.stands
    assert "raised for row 'b' of each(" in told.stands and "which is left out" in told.stands


def test_of_many_rows_that_fail_in_one_frame_the_first_are_told_with_their_lines_and_the_others_counted(tmp_path):
    for items, first, rest in (("range(300)", 5, "and 295 other mistakes"), ("[1] * 300", 1, "and the same of 299 others")):
        told = Told(tmp_path, f"""
            def star(number):
                raise ValueError(f"no star {{number}}")  #1

            @sketch
            def page():
                numbers = signal([])

                @use_frame
                def change(frame):
                    numbers.set({items})

                return box(each(numbers, star))  #2
        """)
        assert told.text == told.stands and told.text.count("ValueError: no star") == first and told.text.endswith(rest), told.text
        assert told.text.count(told.line(1, "star")) == told.text.count(told.line(2, "page")) == first
        assert told.text.count("  File ") == 2 * first


@pytest.mark.parametrize("later", [False, True])
@pytest.mark.parametrize("body, said", [
    ("return box(widht=10)  #1", "TypeError: 'widht' is not something a box declares"),
    ("yield box(width=10)", "whose code runs only as that is gone through"),
])
def test_one_mistake_in_the_component_of_a_list_is_told_once_with_the_rows_it_is_of(tmp_path, later, body, said):
    told = Told(tmp_path, f"""
        def star(number):
            {body}

        @sketch
        def page():
            numbers = signal({[] if later else "range(100)"})

            @use_frame
            def change(frame):
                numbers.set(range(100))

            return box(each(numbers, star))  #2
    """)
    assert told.text.count(said) == 1 and told.text.count("by the component of row 0 of each(") == 1, told.text
    assert told.text.endswith("\nand the same of 99 others: row 1, row 2, row 3, row 4 and 95 more"), told.text
    assert told.text.count("  File ") == 2 and told.line(2, "page") in told.text


def test_the_place_of_a_row_put_into_a_text_or_read_once_is_called_that_and_is_one_mistake_for_all_the_rows(tmp_path):
    source = """
        def star(name, place):
            return text(f"{%s} {name}")  #1

        @sketch
        def page():
            return box(each(["a", "b", "c"], star))  #2
    """
    told = Told(tmp_path, source % "place")
    assert "TypeError: <the place of a row> is put into a text here itself, as an f-string does" in told.text
    assert told.names((1, "star"), (2, "page")) and told.text.endswith("\nand the same of 2 others: row 'b', row 'c'"), told.text
    warnings.simplefilter("error", ReadOnceWarning)
    told = Told(tmp_path, source % "place()")
    assert "ReadOnceWarning: <the place of a row> is read here in the body of star, " in told.text
    assert told.names((1, "star"), (2, "page")) and told.text.endswith("\nand the same of 2 others: row 'b', row 'c'"), told.text


def test_the_place_of_a_row_that_no_body_holds_is_called_so_too():
    shown = each(["a", "b"], lambda name, place: f"{place!r} {place()}")
    assert [row() for row in shown()] == ["<the place of a row> 0", "<the place of a row> 1"]


def test_a_mistake_of_a_fallback_and_of_a_condition_is_told_beside_another_by_what_each_is(tmp_path):
    told = Told(tmp_path, """
        def star(*given):
            return box(widht=10)  #1

        @sketch
        def page():
            return row(each(["a"], star), each([], star, fallback=star), when(signal(True), star))
    """)
    assert told.text.endswith("\nand the same of 2 others: the fallback of each, the row of when"), told.text


def test_the_warning_of_a_still_without_a_row_is_at_the_line_that_raised_and_says_that_of_the_list_too(tmp_path):
    path = tmp_path / "page.py"
    path.write_text(HEAD + textwrap.dedent("""
        def star(name):
            return text({"a": "first"}[name])  #1

        @sketch
        def page():
            names = signal(["a"])

            @use_frame
            def change(frame):
                names.set(["a", "bad"])

            return box(each(names, star))  #2
    """), encoding="utf-8")
    lines = path.read_text(encoding="utf-8").splitlines()
    raised, listed = (next(number for number, line in enumerate(lines, 1) if line.endswith(mark)) for mark in ("#1", "#2"))
    session = Session(load(str(path)))
    with pytest.warns(UserWarning, match="making a row failed") as warned:
        for turn in range(3):
            session.frame(turn / 10)
    [warning] = warned
    said = str(warning.message)
    assert (warning.filename, warning.lineno) == (str(path), raised) and _reports.PACKAGE not in said
    assert said.count("  File ") == 2 and f"line {raised}, in star" in said and f"line {listed}, in page" in said


def test_two_lists_that_are_wrong_in_one_frame_each_name_their_line(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            names = signal(["a", ["a"]])
            return box(
                each(names, text),  #1
                each(computed(lambda: [*names(), "b"]), text),  #2
            )
    """)
    assert told.names((1, "page"), (2, "page")) and told.text.count("['a'] cannot be hashed") == 2, told.text


def test_a_thing_of_a_row_names_the_list_that_the_row_is_of(tmp_path):
    told = Told(tmp_path, """
        def named(name):
            return text(name, width="wide")  #1

        @sketch
        def page():
            return box(each(["a"], named))  #2
    """)
    assert told.names((2, "page"), (1, "named")), told.text


def test_a_component_of_a_row_that_raises_names_its_line_and_where_it_was_given(tmp_path):
    told = Told(tmp_path, """
        def named(name):
            return text(name[3])  #1

        @sketch
        def page():
            return box(each(["a"], named))  #2
    """)
    assert told.names((1, "named"), (2, "page")) and "raised by the component of row 'a' of each(['a'], named)" in told.text


def test_what_a_live_child_comes_to_names_the_line_of_what_holds_it(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            shows = signal(None)

            @use_frame
            def change(frame):
                shows.set(object)

            return box(text("a"), row(shows))  #1
    """)
    assert told.names((1, "page")) and "a child follows Signal(<class 'object'>" in told.text, told.text


def test_a_thing_that_comes_to_stand_in_two_places_names_the_line_that_made_it(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            shows, mark = signal(None), box()  #1

            @use_frame
            def change(frame):
                shows.set(mark)

            return box(mark, row(shows))
    """)
    assert told.names((1, "page")) and "is shown in two places" in told.text, told.text


def test_a_drawing_that_raises_names_its_line_alone_and_one_that_is_refused_as_it_is_painted_that_of_the_thing(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            def draw(pen):
                pen.circle(1, 2)  #1

            return box(canvas(draw, height=20))
    """)
    assert told.names((1, "draw")), told.text


@pytest.mark.parametrize("written, where", [
    ("cuboid(1, 1, 1, scale=size)", "in cuboid(), 'scale' follows"),
    ("cuboid(1, 1, 1, position=(size, 0, 0))", "in cuboid(), 'position' follows"),
    ("point_light((0, 1, 0), intensity=size)", "in point_light(), 'intensity' follows"),
    ("cuboid(1, 1, 1, material=material(size))", "in material(), 'color' follows"),
    ("size", "in scene(...), what Computed(size")])
def test_a_computed_that_raises_in_a_scene_names_its_own_line_and_the_things(tmp_path, written, where):
    told = Told(tmp_path, f"""
        from sigil.world import point_light

        @sketch
        def page():
            sizes = signal(dict(wide=2))

            @computed
            def size():
                return sizes()["high"]  #1

            return scene({written}, height=40)  #2
    """, frames=1)
    assert told.names((1, "size"), (2, "page")), told.text
    assert where in told.text and told.text.count("KeyError") == 2 and told.text.count("RuntimeError") == 1, told.text


def test_a_thing_of_a_scene_names_the_line_that_made_it_or_that_assigned_what_it_follows(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            place = signal((0, 0, 0))

            @use_frame
            def change(frame):
                place.set("far")

            return scene(cuboid(1, 1, 1),
                         cuboid(1, 1, 1, position=place), height=40)  #1
    """, frames=1)
    assert told.names((1, "page")) and "'position'" in told.text, told.text
    told = Told(tmp_path, """
        @sketch
        def page():
            place, body = signal("far"), cuboid(1, 1, 1)

            @use_frame
            def change(frame):
                body.position = place  #1

            return scene(body, height=40)
    """, frames=1)
    assert told.names((1, "change")) and "'position' was assigned here:" in told.text, told.text


@pytest.mark.parametrize("made, written, said", [
    ("cuboid(1, 1, 1)", "quaternion = (0, 0, 0, 0)", "a quaternion says which way a thing is turned"),
    ("cuboid(1, 1, 1)", "rotation = signal((0, 0, 0, 0))", "a quaternion says which way a thing is turned"),
    ("spot_light((0, 2, 2), inner_cone_angle=0.2, outer_cone_angle=0.4)", "inner_cone_angle = 0.9", "to its outer_cone_angle"),
    ("rect_light((0, 2, 2), (0, 0, 0))", "position = (0, 0, 0)", "a target that is not where it stands"),
    ("rect_light((0, 2, 0), (0, 0, 0))", "position.y = 0", "a target that is not where it stands"),
    ("camera((0, 0, 5))", "near = 2000", "a camera's near is less than its far")])
def test_a_word_of_a_scene_that_does_not_go_with_another_names_the_line_that_assigned_it(tmp_path, made, written, said):
    told = Told(tmp_path, f"""
        from sigil.world import rect_light, spot_light

        @sketch
        def page():
            thing = {made}

            @use_frame
            def change(frame):
                thing.{written}  #1

            return scene(thing, height=40)
    """, frames=1)
    assert said in told.text and told.names((1, "change")), told.text


def test_two_words_at_odds_name_the_line_of_the_one_that_changed(tmp_path):
    told = Told(tmp_path, """
        from sigil.world import spot_light

        @sketch
        def page():
            wide = signal(0.2)
            lamp = spot_light((0, 2, 2), outer_cone_angle=0.4)
            lamp.inner_cone_angle = wide  #1
            lamp.outer_cone_angle = 0.5  #2

            @use_frame
            def change(frame):
                if frame.time > 0.15:
                    wide.set(0.9)

            return scene(lamp, height=40)
    """, said="to its outer_cone_angle")
    assert told.names((1, "page")), told.text


def test_an_element_that_a_class_describes_names_the_line_that_wrote_it(tmp_path):
    told = Told(tmp_path, """
        @sketch
        class Page:
            def draw(self):
                return box(text("a"), box(width="wide"))  #1
    """)
    assert told.names((1, "draw")), told.text
    with pytest.raises(ValueError) as refused:
        Tree(20, 20).render(box(box(height="tall")))
    here = test_an_element_that_a_class_describes_names_the_line_that_wrote_it
    assert refused.value.__notes__[0].startswith("made here:\n") and here.__name__ in refused.value.__notes__[0]


def test_a_place_that_a_layout_gives_wrongly_names_the_line_of_its_arrange():
    class Emptying(Layout):
        def arrange(self, root, width, height):
            root.place, root.children[0].place = Place(0, 0, width, height), None

    class Answering(Layout):
        def arrange(self, root, width, height):
            return [3]

    for layout, said in ((Emptying, "Emptying gives <box with 0 children> the place None"),
                         (Answering, "Answering.arrange answers the placed")):
        tree = Tree(20, 20, layout=layout())
        tree.render(box())
        with pytest.raises(TypeError, match=said) as refused:
            tree.lay_out()
        assert f"line {layout.arrange.__code__.co_firstlineno}, in arrange" in refused.value.__notes__[0]


def test_an_element_that_is_restated_goes_by_the_line_that_wrote_it():
    tree = Tree(20, 20)
    wide = signal(3)
    tree.render(box(key="a", width=wide)); made = sys._getframe().f_lineno
    tree.find("a").set(height=4)
    wide.set("wide")
    with pytest.raises(ValueError, match="'width' follows") as refused:
        tree.paint()
    assert f"line {made}, in test_an_element_that_is_restated" in refused.value.__notes__[0]


def test_a_word_that_was_replaced_names_the_line_that_gave_it_and_another_the_one_that_made_the_element(tmp_path):
    for first, second, named in (("height=3", 'width="wide"', 2), ('height="high"', "width=3", 1),
                                 ("height=3", 'margin="wide"', 2)):
        told = Told(tmp_path, f"""
            @sketch
            class Page:
                def draw(self):
                    logo = box({first})  #1
                    return box(logo.replace({second}).replace(opacity=0.5))  #2
        """)
        assert told.names((named, "draw")), told.text


def test_what_a_mounted_element_was_set_to_follow_names_the_line_of_the_set():
    tree = Tree(20, 20)
    wide = signal(3)
    tree.render(box(key="a", height=3))
    tree.find("a").set(width=wide); given = sys._getframe().f_lineno
    wide.set("wide")
    with pytest.raises(ValueError, match="'width' follows") as refused:
        tree.paint()
    [note] = refused.value.__notes__
    assert note.startswith("'width' was given here:") and f"line {given}, in test_what_a_mounted" in note


@pytest.mark.parametrize("shown", [
    "box(width=lambda: count() * 2)", "box(opacity=lambda: count() / 2)", "text('a', font_size=lambda: count())",
    "text(lambda: count() * 2)", "text(span('a', color=lambda: 'red'))", "box(classes=lambda: 'on')",
    "box(starting_style=dict(opacity=0), margin=lambda: count())"])
def test_a_function_where_a_value_goes_is_told_to_be_wrapped_for_what_it_answers_to_be_followed(tmp_path, shown):
    told = Told(tmp_path, f"""
        @sketch
        def page():
            count = signal(1)
            return box({shown})  #1
    """)
    assert told.text.count("to have what it answers followed wrap it, computed(...)") == 1, told.text
    assert told.names((1, "page")), told.text


def test_a_function_assigned_to_a_thing_or_to_a_body_of_a_scene_is_told_to_be_wrapped():
    follow = re.escape("to have what it answers followed wrap it, computed(...)")

    def page():
        with pytest.raises(TypeError, match=f"'width' takes a number.*{follow}$"):
            box().width = lambda: 3
        for word, given in (("position", lambda: (0, 0, 0)), ("rotation", lambda: 0), ("scale", lambda: 1)):
            with pytest.raises(TypeError, match=f"three.*{follow}$"):
                setattr(world.cuboid(1, 1, 1), word, given)
        return box()

    with mount(page):
        pass


def test_a_rule_which_follows_nothing_is_not_told_to_wrap_a_function():
    with pytest.raises(TypeError, match="'opacity' takes a number, not <function[^:]*$"):
        rule("box", opacity=lambda: 1)


@pytest.mark.parametrize("size", ['"wide"', "None", "(3, float('nan'))"])
def test_a_kind_that_measures_no_size_names_where_it_measures(tmp_path, size, capsys):
    told = Told(tmp_path, f"""
        from sigil.elements import Element, Kind

        class Gauge(Kind):
            measured = True

            def measure(self, placed, known_width, known_height, width, height):  #1
                return {size}

        @sketch
        def page():
            return box(Element(Gauge()))
    """)
    assert told.names((1, "measure")) and "it measures here:" in told.text, told.text
    assert cli.main(["render", str(told.path), "-o", str(tmp_path / "page.png")]) == 2
    said = capsys.readouterr().err
    assert "Traceback" not in said and "it measures here:" in said


def test_each_of_several_mistakes_names_its_own_line(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            wide = signal(3)

            @use_frame
            def change(frame):
                wide.set("wide")

            return box(box(width=wide),  #1
                       box(height=wide))  #2
    """)
    assert told.names((1, "page"), (2, "page")) and "\nand ValueError: " in told.text, told.text


# -- what noting it costs, and that it is no part of what an element is ---------------------------


def test_a_thing_notes_no_more_calls_however_deep_it_is_made():
    noted, looked = {}, {}

    def deep(calls):
        return box(width=3) if not calls else deep(calls - 1)

    def counted(calls):
        steps = 0

        def count(frame, event, argument):
            nonlocal steps
            steps += event == "opcode" and frame.f_code is owner.nearest.__code__

        def trace(frame, event, argument):
            if frame.f_code is owner.nearest.__code__:
                frame.f_trace_opcodes = True
                frame.f_trace = lambda *given: (count(*given), frame.f_trace)[1]
                return frame.f_trace

        before = sys.gettrace()
        sys.settrace(trace)
        try:
            noted[calls] = deep(calls)._element._site
        finally:
            sys.settrace(before)
        looked[calls] = steps

    def page():
        for calls in (4, 50, 200):
            counted(calls)
        return box()

    with mount(page):
        pass
    assert [len(site) for site in noted.values()] == [owner.MOST] * 3
    assert looked[4] and looked[4] == looked[50] == looked[200]


def test_a_thing_holds_no_frame_and_nothing_of_what_the_functions_that_made_it_held():
    def page():
        page.made = box(width=3)
        return box(page.made)

    with mount(page):
        assert all(type(code).__name__ == "code" and type(offset) is int for code, offset in page.made._element._site)


def test_elements_and_rules_written_alike_on_two_lines_are_equal():
    one = box(text("a"), width=3)
    other = box(text("a"), width=3)
    assert one == other and one._site != other._site
    assert rule(".a", width=3) == Rule(".a", width=3)
    tree = Tree(20, 20)
    tree.render(one)
    before = tree.counts
    tree.render(other)
    assert (tree.counts - before).stated == 0


def test_a_misspelt_name_of_a_computed_style_is_told_with_the_one_name_it_is_nearest_to(tmp_path):
    told = Told(tmp_path, """
        @sketch
        def page():
            card = box(width=10, height=10)

            @use_frame
            def ask(frame):
                card.computed_style.widht  #1

            return box(card)
    """, frames=1)
    assert told.names((1, "ask")) and told.text.endswith("a box has no declaration 'widht': did you mean 'width'?"), told.text


def test_a_warning_made_an_error_names_the_line_where_none_of_the_sketchs_was_running(tmp_path):
    loop = """
        def chased():
            card = box(width=10, height=10)
            at = use_bounds(card)  #1
            card.width = computed(lambda: at().width + 1)
            return card

        @sketch
        def page():
            return box(chased())  #2
    """
    misspelt = """
        SHEET = [rule(".never", widht=3)]  #1

        @sketch
        def page():
            return box(stylesheet=SHEET)
    """
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        told = Told(tmp_path, loop, said="had not come to rest")
        assert "asked for here:" in told.text and told.names((2, "page"), (1, "chased"))
        told = Told(tmp_path, misspelt, said="did you mean 'width'?")
        assert "the rule is written here:" in told.text and told.names((1, "<module>"))


def test_a_warning_made_an_error_keeps_every_row_out_that_does_the_same_and_goes_on_doing_so_as_the_list_changes():
    names, count, reports = signal([]), signal(1), []
    live = Live(sketch=sketch(size=(60, 30), fps=10)(
        lambda: box(each(names, lambda name: text(name if name == "good" else f"{name} {count()}")), key="page")),
        target="cpu", report=reports.append)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ReadOnceWarning)
        for listed in (["a", "good", "b", "c"], ["a", "good", "b", "c", "d"], ["e", "good"]):
            names.set(listed)
            for _ in range(3):
                live.step(0.1)
            assert [shown.shows for shown in live.session.context.tree.find("page").children] == ["good"]
            others = [name for name in listed if name not in ("good", listed[0])]
            assert f"by the component of row '{listed[0]}' of" in live.error and live.error.count("ReadOnceWarning: ") == 1
            assert not others or f"the same of {len(others)} others: row 'b'" in live.error
    assert len(reports) == 3


def test_a_misspelt_word_of_a_rule_made_an_error_refuses_the_stylesheet_each_time_it_comes_into_force():
    sheet, wrong = signal([]), [rule(".never", widht=3)]
    with warnings.catch_warnings(), mount(lambda: box(text("a"), stylesheet=sheet), target="cpu") as mounted:
        warnings.simplefilter("error")
        for _ in range(3):
            sheet.set([*wrong])
            with pytest.raises(RuntimeError, match="UserWarning: .* did you mean 'width'"):
                mounted.advance()


# -- where it is told ---------------------------------------------------------------------------


def test_a_save_that_moves_the_lines_has_the_report_name_where_the_line_is_now(tmp_path):
    from test_saving import Saved
    page = Saved(tmp_path, """
        def ink():
            return "#ff0000"

        @sketch
        def page():
            wide = signal(3)

            @use_frame
            def change(frame):
                if frame.time > 0.35:
                    wide.set("wide")

            return box(box(width=wide), background=computed(ink))
    """)
    page.save(('    return "#ff0000"', '    # Another\n    # and another.\n    return "#00ff00"'))
    page.step(5)
    [report] = page.reports
    number = page.source.splitlines().index("    return box(box(width=wide), background=computed(ink))") + 1
    assert f"line {number}, in page\n    return box(box(width=wide)" in report


def test_a_report_names_its_own_file_though_another_of_the_same_text_had_its_lines_moved_by_a_save(tmp_path):
    from test_saving import Saved
    source = """
        @sketch
        def page():
            wide = signal(3)

            @use_frame
            def change(frame):
                if frame.time > 0.35:
                    wide.set("wide")

            return box(box(width=wide), padding=3)
    """
    pages = []
    for name in ("first", "second"):
        (tmp_path / name).mkdir()
        page = Saved(tmp_path / name, source)
        if name == "first":
            page.save(("@sketch\n", "# One\n# and two.\n@sketch\n"))
        pages.append(page.step(5))
    for page in pages:
        [report] = page.reports
        number = page.source.splitlines().index("    return box(box(width=wide), padding=3)") + 1
        assert f'File "{page.path}", line {number}, in page' in report


@pytest.mark.parametrize("star, first", [
    ('raise ValueError("no star")', "ValueError: no star"),
    ("return text(computed(lambda: {}[name]))", "KeyError: 'bad'"),
    ('return text(name, width="wide")', "ValueError: in <"),
    ("return {}", "TypeError: "),
])
@pytest.mark.parametrize("refused", [False, True])
def test_what_stands_for_a_row_that_is_left_out_names_the_lines_as_they_are_after_a_save_that_only_moves_them(
        tmp_path, star, first, refused):
    from test_saving import Saved
    page = Saved(tmp_path, f"""
        def star(name):
            if name == "bad":
                {star}
            return text(name)

        @sketch
        def page():
            names = signal(["a"])

            @use_frame
            def change(frame):
                names.set(["a", "bad"])

            return box(each(names, star))
    """)
    page.step(5)
    before = page.live.error
    assert first in before
    page.save(("def star(name):", "# One\n# and two.\ndef star(name):"))
    page.step(3)
    if refused:
        # A version that does not run is put back, and with it its lines.
        page.save(("def star(name):", "# Three.\ndef star(name):"), ("return text(name)", "return text(nome)"))
        page.step(3)
        page.save(("# Three.\n", ""), ("return text(nome)", "return text(name)"))
        page.step(3)
    now = re.sub(r"line (\d+)", lambda number: f"line {int(number[1]) + 2}", before)
    assert page.live.error == now


@pytest.mark.parametrize("saved_before", [False, True])
@pytest.mark.parametrize("wrong", ["    return box(shown", "    return bix(shown)"])
def test_while_a_save_that_fails_is_on_disk_a_report_shows_the_lines_that_run(tmp_path, saved_before, wrong):
    from test_saving import Saved
    page = Saved(tmp_path, """
        def size(time):
            return 3 if time < 1 else [][0]

        @sketch
        def page():
            now = use_time()
            shown = box(width=computed(lambda: size(now())))
            return box(shown)
    """)
    if saved_before:
        page.save(("3 if time", "4 if time"))
        assert page.reports == []
    ran = page.source
    page.save(("def size(time):", "# One\n# two\n# three.\ndef size(time):"), ("    return box(shown)", wrong))
    [failed] = page.reports
    assert wrong.strip() in failed
    page.step(20)
    _, report = page.reports
    for text, name in (("if time < 1 else [][0]", "size"), ("shown = box(width=", "page")):
        number, line = next((number, line) for number, line in enumerate(ran.splitlines(), 1) if text in line)
        assert f"line {number}, in {name}\n    {line.strip()}" in report, report


@pytest.mark.parametrize("source, name, said", [
    ("@sketch\ndef page():  #1\n    box()\n", "page", "not None: is a return missing?"),
    ("@sketch(\n    size=(320, 160),\n)\ndef page():  #1\n    return box(), box()\n", "page", "the one element that fills"),
    ("LOGO = box(width=3)  #1\n@sketch\ndef page():\n    return box(LOGO)\n", "<module>", "call it in the body"),
    ("@sketch\nclass Page:\n    def setup(self):  #1\n        return 3\n", "setup", "setup() returns nothing, or"),
    ("@sketch\nclass Page:\n    def draw(self):  #1\n        return 3\n", "draw", "draw() returns nothing to show"),
])
def test_a_function_that_answers_no_element_is_told_by_the_line_it_begins_on(tmp_path, capsys, source, name, said):
    path = tmp_path / "page.py"
    path.write_text(HEAD + source, encoding="utf-8")
    assert cli.main(["render", str(path), "-o", str(tmp_path / "page.png")]) == 2
    told = capsys.readouterr().err
    number = next(number for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if line.endswith("#1"))
    assert said in told and told.count(f'File "{path}", line {number}, in {name}\n') == 1, told
    assert told.count("  File ") == 1 and "Traceback" not in told, told


def test_the_command_line_tells_a_sketchs_mistake_by_its_lines_alone(tmp_path, capsys):
    path = tmp_path / "page.py"
    path.write_text(HEAD + "@sketch\ndef page():\n    return box(width='wide')\n", encoding="utf-8")
    for command in (["render", str(path), "-o", str(tmp_path / "page.png")],
                    ["watch", str(path), "--no-preview", "--duration", "0.1", "--out", str(tmp_path / "page.png")]):
        assert cli.main(command) == 2
        said = capsys.readouterr().err
        assert said.count("'wide' is not a value of 'width'") == 1 and f'File "{path}", line 7, in page' in said
        assert _reports.PACKAGE not in said and "Traceback" not in said
    [result] = plates.check([path], tmp_path)
    assert result.status == "failed" and f'File "{path}", line 7, in page' in result.detail


def test_an_error_of_the_package_itself_is_no_sketchs():
    with pytest.raises(OSError) as raised:
        open("/nowhere/at/all", encoding="utf-8")
    assert _reports.names_a_line(raised.value)
    raised.value.__traceback__ = None
    assert not _reports.names_a_line(raised.value) and _reports.told(raised.value).startswith("FileNotFoundError")


# -- handlers --------------------------------------------------------------------------


def clicked(folder, source, frames=4):
    """A sketch file that is clicked at (5, 5) before each frame but the first, with its reports."""
    path = folder / "page.py"
    path.write_text(HEAD + textwrap.dedent(source), encoding="utf-8")
    reports = []
    live = Live(path, target="cpu", report=reports.append)
    live.step(0.1)
    for _ in range(frames):
        live.session.pointer(5, 5, True)
        live.session.pointer(5, 5, False)
        live.step(0.1)
    return live, reports


def named(report):
    """The lines a report names, as the text of each."""
    return [line.strip() for before, line in zip(report.splitlines(), report.splitlines()[1:]) if before.startswith("  File ")]


@pytest.mark.parametrize("made, where", [
    ("card = box(width=50, height=50, on_click=lambda: grow())", ["card = box(width=50, height=50, on_click=lambda: grow())"]),
    ("""card = box(width=50, height=50)
            card.on_click = lambda: grow()""", ["card.on_click = lambda: grow()"]),
], ids=["given", "assigned"])
def test_what_a_handler_raises_is_told_once_by_its_own_line_and_that_of_the_thing_or_the_assignment(tmp_path, made, where):
    live, reports = clicked(tmp_path, f"""
        @sketch(size=(100, 100))
        def page():
            def grow():
                raise ValueError("no such piece")

            {made}
            return box(card, width=100, height=100)
        """)
    report, = reports
    assert report.startswith("calling a handler failed:") and report == live.error
    assert named(report) == [*where, 'raise ValueError("no such piece")', *where]
    assert "raised by the on_click of" in report and ("which was assigned here" in report) is where[0].startswith("card.on_click")


def test_one_mistake_in_the_handler_of_many_things_is_told_once_with_how_many(tmp_path):
    _, reports = clicked(tmp_path, """
        @sketch(size=(100, 100))
        def page():
            def fail():
                raise ValueError("no such piece")

            return box(*[box(position="absolute", left=0, top=0, width=50, height=50, key=at, on_click=fail) for at in range(5)],
                       width=100, height=100)
        """)
    report, = reports
    assert report.count("ValueError: no such piece") == 1 and "and the same of 4 others" in report


def test_a_handler_and_a_function_of_the_frame_that_raise_the_same_words_are_each_told_by_their_own_line(tmp_path):
    _, reports = clicked(tmp_path, """
        LEVELS = {"drums": 3}

        @sketch(size=(100, 100))
        def page():
            who = signal("drums")

            def press():
                who.set("bass")
                LEVELS["bass"]  # of the handler

            @use_frame
            def look(frame):
                if who() == "bass":
                    who.set("drums")
                    LEVELS["bass"]  # of the frame

            return box(width=50, height=50, on_click=press)
        """, frames=1)
    of_the_handler, of_the_frame = reports
    assert of_the_handler.startswith("calling a handler failed:") and "# of the handler" in of_the_handler
    assert of_the_frame.startswith("drawing a frame failed:") and named(of_the_frame) == ['LEVELS["bass"]  # of the frame']


def test_a_frame_that_fails_by_the_words_a_handler_raised_too_says_both_lines():
    levels = {"drums": 3}

    def page():
        who = signal("drums")

        def press():
            who.set("bass")
            levels["bass"]  # of the handler

        @use_frame
        def look(frame):
            levels[who()]  # of the frame

        return box(width=50, height=50, on_click=press)

    with mount(page) as page:
        page.click(5, 5)
        with pytest.raises(KeyError, match="bass") as raised:
            page.advance()
    said = _reports.told(raised.value)
    assert "# of the frame" in said and said.count("and KeyError: 'bass'") == said.count("# of the handler") == 1


def test_what_a_handler_wrote_and_a_function_of_the_frame_asks_about_is_told_once(tmp_path):
    _, reports = clicked(tmp_path, """
        @sketch(size=(100, 100))
        def page():
            wide = signal(20)
            card = box(width=wide, height=20)

            @use_frame
            def look(frame):
                card.bounds

            return box(card, width=100, height=100, on_click=lambda: wide.set("wide"))
        """, frames=1)
    report, = reports
    assert report.startswith("drawing a frame failed:") and "card.bounds" in named(report)


def test_what_a_handler_wrote_and_the_picture_refuses_is_told_once_as_the_picture_that_failed(tmp_path):
    _, reports = clicked(tmp_path, """
        @sketch(size=(100, 100))
        def page():
            wide = signal(20)
            return box(box(width=wide, height=20), width=100, height=100, on_click=lambda: wide.set("wide"))
        """)
    report, = reports
    assert report.startswith("drawing a frame failed:") and report.count("'wide' is not a value of 'width'") == 1


def test_a_list_that_a_handler_wrote_and_that_is_refused_is_told_once_as_that_of_the_list(tmp_path):
    live, reports = clicked(tmp_path, """
        @sketch(size=(100, 100))
        def page():
            names = signal(["a"])
            return box(each(names, text), width=100, height=100, on_click=lambda: names.set([{}]))
        """)
    report, = reports
    assert report.startswith("making a row failed:") and "cannot be hashed" in report and live.error == report


@pytest.mark.parametrize("word, said", [("on_clicked", "give an element itself 'on_click'"), ("on_context_menu", "event.button == 2")])
def test_a_misspelt_handler_in_a_rule_is_refused_where_the_rule_is_written(word, said):
    with pytest.raises(TypeError, match=f"in the rule '.a': '{word}' is no declaration, and a rule states no handler: .*{said}"):
        rule(".a", **{word: print})
