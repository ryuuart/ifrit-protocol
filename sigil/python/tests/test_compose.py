import pytest

from sigil import Transform
from sigil.compose import Page, Ref, canvas, column, declaration, div, html, p, row, text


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
    assert {given: declaration(*given) for given in table} == table


def test_a_description_lays_out_as_css_says(fonts, needs_page_engine):
    page = Page(200, 100, fonts=fonts)
    page.render(row(div(id="a", width=30, height=20), div(id="b", flex_grow=1, height=20), gap=10, padding=5))
    page.update()
    assert page.bounds("#a") == (5, 5, 30, 20)
    assert page.bounds("#b") == (45, 5, 150, 20)


def test_rendering_again_changes_only_what_differs(fonts, needs_page_engine):
    page = Page(200, 100, fonts=fonts)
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


def test_text_and_styles_follow_the_description(fonts, needs_page_engine):
    page = Page(200, 100, fonts=fonts, stylesheet=".note { color: rgb(1, 2, 3); }")
    page.render(column(p("one", id="line", class_="note", font_size=10), text("tail")))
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


def test_a_declaration_css_does_not_take_is_refused_by_name(fonts, needs_page_engine):
    page = Page(100, 100, fonts=fonts)
    with pytest.raises(ValueError, match="on <div>: 'purple-ish' is not a value 'color' takes"):
        page.render(div(color="purple-ish"))
    with pytest.raises(ValueError, match="'colour' is not a CSS property"):
        page.render(div(colour="red"))


def test_a_canvas_is_drawn_by_a_pen_the_size_layout_gave_it(fonts, needs_page_engine):
    seen = []

    def draw(pen):
        seen.append((pen.width, pen.height, pen.time))
        pen.no_stroke()
        pen.fill("#ff0000")
        pen.rect(0, 0, pen.width, pen.height)

    page = Page(200, 100, fonts=fonts)
    page.render(column(div(height=10), canvas(draw, width=50, height=30)))
    page.update(2.5)
    assert seen == [(50, 30, 2.5)]
    assert "fill rect (0, 0, 50, 30) #ff0000 at (0, 10)" in page.paint().transcript()


def test_markup_is_a_child_like_any_other(fonts, needs_page_engine):
    page = Page(200, 100, fonts=fonts)
    page.render(html("<b id='bold'>x</b><i>y</i>", id="host"))
    page.update()
    assert page.count("#host b") == 1 and page.count("#host i") == 1
    page.render(html("<b id='bold'>x</b>", id="host"))
    page.update()
    assert page.count("#host i") == 0


def test_css_transitions_run_on_the_callers_clock(fonts, needs_page_engine):
    page = Page(200, 100, fonts=fonts)
    page.render(div(id="box", width=10, height=10, transition="width 1s linear"))
    page.update(0.0)
    page.render(div(id="box", width=110, height=10, transition="width 1s linear"))
    page.update(0.0)
    assert page.animating
    page.update(0.5)
    assert page.bounds("#box")[2] == pytest.approx(60, abs=1)
    page.update(2.0)
    assert page.bounds("#box")[2] == pytest.approx(110)
