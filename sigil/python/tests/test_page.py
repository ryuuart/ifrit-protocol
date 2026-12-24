import pytest

from sigil import Graphics, Transform
from sigil.page import Page, Ref, _declaration, canvas, column, div, html, image, p, row, text


def test_keyword_arguments_become_css_declarations():
    table = {
        ("font_size", 26): ("font-size", "26px"),
        ("opacity", 0.5): ("opacity", "0.5"),
        ("padding", (8, 16)): ("padding", "8px 16px"),
        ("flex_grow", 1): ("flex-grow", "1"),
        ("transition_duration", 0.3): ("transition-duration", "0.3s"),
        ("rotate", 0.5): ("rotate", "0.5rad"),
        ("background_color", (1, 0, 0, 0.5)): ("background-color", "#ff000080"),
        ("transform", Transform.translate(10, 20)): ("transform", "matrix(1, 0, 0, 1, 10, 20)"),
        ("width", "50%"): ("width", "50%"),
        ("float_", "left"): ("float", "left"),
        ("--accent", "#fff"): ("--accent", "#fff"),
    }
    assert {given: _declaration(*given) for given in table} == table


def test_a_child_is_an_element_text_or_a_list_of_them_and_a_key_is_one_a_dict_can_hold():
    described = div(None, True, False, 0, "", [None, "a", True], (part for part in ["b"]))
    assert described.children == ("0", "", "a", "b")
    for given in ({"a": 1}, {"a"}, b"ab"):
        with pytest.raises(TypeError, match=r"not .*: (bytes are not text|a dict or a set holds no)"):
            div(given)
    with pytest.raises(TypeError, match=r"'key' takes a value a dict can hold as a key, such as a number or text"):
        div(key=[1])


def test_an_element_replaced_is_a_copy_with_some_declarations_stated_anew():
    ref = Ref()
    card = div("a", key="card", id="one", classes="raised", ref=ref, width=30, padding=4, color="red")
    wide = card.replace(width=60, padding=None, font_size=12, margin=None)
    assert wide.style == {"width": "60px", "color": "red", "font-size": "12px"}
    assert (wide.tag, wide.children, wide.key, wide.attributes, wide.ref) == (
        "div", ("a",), "card", {"id": "one", "class": "raised"}, ref)
    # The one it was made from is as it was, and what is done to the copy does not reach it.
    wide.attributes["id"] = "two"
    assert card.style == {"width": "30px", "padding": "4px", "color": "red"} and card.attributes["id"] == "one"
    # A drawing and a fragment of markup go with it.
    drawn = canvas(lambda graphics: None, width=10)
    assert drawn.replace(width=20).draw is drawn.draw and html("<b>a</b>").replace(color="red").markup == "<b>a</b>"
    for name in ("key", "classes", "id", "attrs", "style", "ref"):
        with pytest.raises(TypeError, match=f"'{name}' is given to an element where it is described, not stated anew"):
            card.replace(**{name: "a"})


def test_a_description_lays_out_as_css_says(needs_page_engine):
    page = Page(200, 100)
    page.render(row(div(id="a", width=30, height=20), div(id="b", flex_grow=1, height=20), gap=10, padding=5))
    page.update()
    assert page.bounds("#a") == (5, 5, 30, 20)
    assert page.bounds("#b") == (45, 5, 150, 20)


def test_rendering_again_changes_only_what_differs(needs_page_engine):
    page = Page(200, 100)
    refs = {name: Ref() for name in "abc"}

    def tree(order, wide):
        return row((div(key=name, ref=refs[name], width=40 if name == wide else 20, height=10) for name in order))

    page.render(tree("abc", "a"))
    page.update()
    nodes = {name: ref._node for name, ref in refs.items()}
    assert [refs[name].bounds[0] for name in "abc"] == [0, 40, 60]

    page.render(tree("cab", "b"))
    page.update()
    # The same three nodes, moved and restyled, not three new ones.
    assert {name: ref._node for name, ref in refs.items()} == nodes
    assert [refs[name].bounds[0] for name in "cab"] == [0, 20, 40]
    assert refs["a"].bounds[2] == 20 and refs["b"].bounds[2] == 40

    page.render(tree("b", "b"))
    page.update()
    assert refs["b"]._node == nodes["b"] and not refs["a"].mounted and not refs["c"].mounted
    assert page.count("div") == 2


def test_text_and_styles_follow_the_description(instrument, needs_page_engine):
    page = Page(200, 100, stylesheet=f"body {{ font-family: '{instrument}'; }} .note {{ color: rgb(1, 2, 3); }}")
    page.render(column(p("one", id="line", classes="note", font_size=10), text("tail")))
    page.update()
    assert page.style("#line", "color") == "rgb(1, 2, 3)"
    assert page.style("#line", "font-size") == "10px"
    before = page.paint().transcript()
    page.render(column(p("one!", id="line", font_size=20), text("tail")))
    page.update()
    assert page.style("#line", "font-size") == "20px"
    assert page.style("#line", "color") != "rgb(1, 2, 3)"
    assert page.paint().transcript() != before
    page.render(column(p("one!", id="line"), text("tail")))
    page.update()
    assert page.style("#line", "font-size") == "16px"


def test_a_declaration_css_does_not_take_is_refused_by_name(needs_page_engine):
    page = Page(100, 100)
    with pytest.raises(ValueError, match="on <div>: 'purple-ish' is not a value 'color' takes"):
        page.render(div(color="purple-ish"))
    with pytest.raises(ValueError, match="'colour' is not a CSS property"):
        page.render(div(colour="red"))


def test_a_canvas_is_drawn_on_a_graphics_the_size_layout_gave_it(needs_page_engine):
    seen = []

    def draw(graphics):
        seen.append((type(graphics).__name__, graphics.width, graphics.height))
        graphics.no_stroke()
        graphics.fill("#ff0000")
        graphics.rect(0, 0, graphics.width, graphics.height)

    page = Page(200, 100)
    page.render(column(div(height=10), canvas(draw, width=50, height=30)))
    page.update(2.5)
    assert seen == [("Graphics", 50, 30)]
    assert "fill rect (0, 0, 50, 30) #ff0000 at (0, 10)" in page.paint().transcript()


def test_a_page_shows_another_maker_at_its_size(needs_page_engine):
    figure = Graphics(10, 5)
    figure.no_stroke()
    figure.fill("#00ff00")
    figure.rect(0, 0, 10, 5)
    page = Page(100, 50)
    page.render(column(image(figure), image(figure, width=40, height=20)))
    transcript = page.picture().transcript()
    assert "fill rect (0, 0, 10, 5) #00ff00" in transcript
    assert "under [4 0 0 4 0 5]" in transcript


def test_a_page_answers_questions_about_the_tree_it_was_last_handed(needs_page_engine):
    page = Page(200, 100)
    page.render(div(id="box", width=30, height=20))
    assert page.bounds("#box") == (0, 0, 30, 20)
    page.render(div(id="box", width=60, height=20))
    assert page.bounds("#box") == (0, 0, 60, 20)


def test_markup_is_a_child_like_any_other(needs_page_engine):
    page = Page(200, 100)
    page.render(html("<b id='bold'>x</b><i>y</i>", id="host"))
    page.update()
    assert page.count("#host b") == 1 and page.count("#host i") == 1
    page.render(html("<b id='bold'>x</b>", id="host"))
    page.update()
    assert page.count("#host i") == 0


def test_css_transitions_run_on_the_callers_clock(needs_page_engine):
    page = Page(200, 100)
    page.render(div(id="box", width=10, height=10, transition="width 1s linear"))
    page.update(0.0)
    page.render(div(id="box", width=110, height=10, transition="width 1s linear"))
    page.update(0.0)
    assert page.animating
    page.update(0.5)
    assert page.bounds("#box")[2] == pytest.approx(60, abs=1)
    page.update(2.0)
    assert page.bounds("#box")[2] == pytest.approx(110)


def test_a_page_is_a_size_it_can_be_laid_out_at_and_refuses_another_by_name(needs_page_engine):
    import numpy

    assert Page(numpy.float32(120.5), 80).width == 120
    page = Page(100, 50)
    for width, height in [(float("inf"), 50), (100, float("nan")), (-1, 50), (100, 2.0 ** 40), (True, 50),
                          ("100", 50), (None, 50), (numpy.True_, 50), (10 ** 400, 50), (1j, 50)]:
        named = "width" if width != 100 else "height"
        for make in (lambda: Page(width, height), lambda: page.resize(width, height)):
            with pytest.raises((TypeError, ValueError), match=f"a page's {named} is a number of units from 0 to "):
                make()
    assert (page.width, page.height) == (100, 50)
