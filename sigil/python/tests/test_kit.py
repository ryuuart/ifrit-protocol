"""The kit's pieces: what each says, how the one stylesheet styles them and how a rule or a keyword restyles one."""

import re
from pathlib import Path

import pytest

from sigil import kit
from sigil.elements import Element, Tree, box, rule
from sigil.signals import signal

from conftest import boxed


def mounted(piece: Element, *rules, width: float = 660, height: float = 400) -> Tree:
    """A tree holding one piece under the kit's stylesheet and any rules after it, laid out."""
    tree = Tree(width, height, stylesheet=[kit.STYLESHEET, *rules])
    tree.render(piece)
    tree.lay_out()
    return tree


def every(placed, name: str) -> list:
    """What carries a class at or beneath a placed element, in the order described."""
    found = [placed] if name in placed.element.classes else []
    return found + [inner for held in placed.children for inner in every(held, name)]


def words(placed) -> list[str]:
    """The text at and beneath a placed element, in the order described."""
    own = [str(placed.element.content)] if placed.element.kind.name == "text" else []
    return own + [word for held in placed.children for word in words(held)]


def test_each_piece_says_what_it_was_given_in_order_and_nothing_for_what_it_was_not():
    cases = [
        (kit.stage("body", title="Title", subtitle="Subtitle", footer="Footer"), ["Title", "Subtitle", "body", "Footer"]),
        (kit.stage("body"), ["body"]),
        (kit.section("Heading", "one", "two", note="Note"), ["Heading", "Note", "one", "two"]),
        (kit.section("Heading"), ["Heading"]),
        (kit.figure("body", label="Label", code="code=1", caption="Caption"), ["Label", "code=1", "body", "Caption"]),
        (kit.figure("body"), ["body"]),
        (kit.comparison(kit.figure(name) for name in "abc"), ["a", "b", "c"]),
        (kit.well("body"), ["body"]),
        (kit.panel("body", eyebrow="Eyebrow", title="Title", note="Note"), ["Eyebrow", "Title", "Note", "body"]),
        (kit.panel("body", note="Note"), ["Note", "body"]),
        (kit.panel("body"), ["body"]),
        (kit.title_card("Title", eyebrow="Eyebrow", subtitle="Subtitle", notes=["one", "two"]),
         ["Eyebrow", "Title", "Subtitle", "one", "two"]),
        (kit.title_card("Title"), ["Title"]),
        (kit.instrument("body", "one", "two"), ["Picture", "body", "Readings", "one", "two"]),
        (kit.thumbnail("body", size=(40, 20), width=20), ["body"]),
        (kit.output({"Amplitude": "60 px", "Count": 3}), ["Amplitude", "60 px", "Count", "3"]),
        (kit.meter(0.5, "Load", "50%"), ["Load", "50%"]),
        (kit.meter(0.5), []),
        (kit.gauge(0.5, "50%"), ["50%"]),
        (kit.gauge(0.5), []),
        (kit.timeline([(0, "start"), 0.5, (1, "end")]), ["start", "end"]),
        (kit.legend([("red", "hot", "note"), ("blue", "cold")]), ["hot", "note", "cold"]),
        (kit.console(["one", ("two", "warn")]), ["one", "two"]),
        (kit.ticker("one", "two"), ["one", "two"]),
    ]
    assert [words(mounted(piece).root) for piece, _ in cases] == [said for _, said in cases]


def test_every_class_a_piece_carries_is_styled_by_the_stylesheet_and_every_rule_styles_one():
    whole = kit.stage(
        kit.section("Heading", kit.comparison(
            kit.figure(kit.well("body"), kit.output({"Count": 3}), label="Label", code="code=1", caption="Caption"),
        ), note="Note"),
        kit.panel(kit.title_card("Title", eyebrow="Eyebrow", notes=["one"], ruled=True), title="Title", note="Note"),
        kit.instrument(kit.thumbnail("body", size=(40, 20), width=20), "one"),
        kit.meter(0.5, "Load"), kit.gauge(0.5), kit.timeline([0, (1, "end")]), kit.legend([("red", "hot", "note")]),
        kit.scrollbar(view=1, content=2), kit.scrollbar(view=1, content=2, orientation="horizontal"),
        kit.console([("one", "warn"), ("two", "fail")]), kit.ticker("one"),
        title="Title", subtitle="Subtitle", footer="Footer", ruled=True)

    def carried(element: Element) -> list[frozenset[str]]:
        return [frozenset(element.classes)] + [names for child in element.children for names in carried(child)]

    sets = carried(whole)
    named = [frozenset(each.selector.split(".")[1:]) for each in kit.STYLESHEET if each.selector != ":root"]
    assert set().union(*sets) == set().union(*named)
    assert [names for names in named if not any(names <= carrying for carrying in sets)] == []


def test_a_stage_fills_its_surface_and_keeps_its_footer_at_the_foot():
    tree = mounted(kit.stage("body", title="Title", footer="Footer"))
    stage, = every(tree.root, "stage")
    footer, = every(tree.root, "footer")
    assert boxed(stage) == (0, 0, 660, 400)
    _, top, _, height = boxed(footer)
    assert top + height == 400 - 24


def test_a_comparison_gives_every_figure_one_width_however_wide_what_it_holds_asks_to_be():
    tree = mounted(kit.comparison(kit.figure(box(width=400, height=10)), kit.figure("b"), kit.figure("c")))
    widths = [each.place.width for each in every(tree.root, "figure")]
    assert widths == pytest.approx([(660 - 2 * 20) / 3] * 3, abs=1)


def test_a_well_centres_an_element_and_gives_a_function_all_the_room_inside_its_padding():
    sizes = []
    tree = Tree(300, 200, stylesheet=kit.STYLESHEET)
    tree.render(kit.well(box(width=100, height=40), height=200))
    tree.lay_out()
    assert boxed(tree.root.children[0].children[0]) == (100, 80, 100, 40)

    tree.render(kit.well(lambda graphics: sizes.append((graphics.width, graphics.height)), height=200, padding=20))
    tree.paint()
    assert sizes == [(260, 160)]


def test_place_stands_what_a_well_holds_down_and_then_across_and_refuses_any_other_word():
    def stands(place):
        tree = mounted(kit.well(box(key="held", width=100, height=40), place=place, height=200), width=300)
        return tree.bounds("held")[:2]

    assert [stands(place) for place in ("start", "center", "end", "start end", "center start")] == [
        (0, 0), (100, 80), (200, 160), (200, 0), (0, 80)]
    held = mounted(kit.well(box(key="held", height=40), place="end stretch", height=200), width=300)
    assert held.bounds("held") == (0, 160, 300, 40)
    for wrong in ("middle", "", "start end start", 1):
        with pytest.raises(ValueError, match="'place'"):
            kit.well(place=wrong)


def test_ruled_draws_a_hairline_under_a_header_and_over_a_footer_with_one_room_each_side_of_both():
    tree = mounted(kit.stage("body", title="Title", footer="Footer", ruled=True))
    header, content, footer = (every(tree.root, name)[0] for name in ("header", "content", "footer"))
    assert (header.border, footer.border) == ((0, 0, 1, 0), (1, 0, 0, 0))
    above, under = header.padding[2], content.origin[1] - header.origin[1] - header.place.height
    over, below = footer.origin[1] - content.origin[1] - content.place.height, footer.padding[0]
    assert above == under == over == below > 0
    plain = mounted(kit.stage("body", title="Title", footer="Footer"))
    assert every(plain.root, "ruled") == []


def test_a_thumbnail_is_the_shown_width_in_layout_and_paints_the_whole_of_what_it_holds():
    tree = mounted(kit.thumbnail(box(key="held", width=320, height=180), size=(320, 180), width=160, key="shown"))
    assert tree.bounds("shown") == (0, 0, 160, 90)
    assert (tree.hit_test(159, 89).element.key, tree.find("held").place[2:4]) == ("held", (320, 180))
    assert tree.bounds("held") == pytest.approx((0, 0, 160, 90))


def test_the_plain_stylesheet_squares_a_well_holds_its_content_at_the_top_left_and_makes_every_heading_the_lesser_one():
    tree = Tree(300, 400, stylesheet=kit.PLAIN_STYLESHEET)
    tree.render([kit.section("One"), kit.section("Two", minor=True), kit.well(box(key="held", height=10), height=60)])
    tree.lay_out()
    first, second = every(tree.root, "heading")
    assert first.inherited == second.inherited
    well, = every(tree.root, "well")
    assert (well.own["border_radius"], tree.bounds("held")) == (0, (*boxed(well)[:3], 10))


def test_a_later_rule_restyles_every_piece_of_a_class_and_a_keyword_or_a_class_one_of_them():
    pieces = [kit.well(height=10), kit.well(height=10, background="#ff0000"), kit.well(height=10, classes="lit")]
    tree = mounted(box(pieces), rule(".well", background="#00ff00"), rule(".lit", background="#0000ff"))
    assert [each.own["background"] for each in every(tree.root, "well")] == ["#00ff00", "#ff0000", "#0000ff"]


def test_a_stylesheet_in_another_palette_changes_the_colours_and_no_distance():
    paper = kit.Palette(background="#f1ead9", cell="#ffffff", foreground="#1d1b19")
    tree = Tree(300, 200, stylesheet=kit.stylesheet(paper))
    tree.render(kit.well(height=100))
    well, = every(tree.root, "well")
    assert (tree.root.own["background"], well.own["background"]) == (paper.background, paper.cell)

    def distances(stylesheet):
        return [{name: value for name,
                 value in each.declared.items() if name not in ("background", "color")} for each in stylesheet]

    assert distances(kit.stylesheet(paper)) == distances(kit.STYLESHEET)


def test_a_page_and_a_tree_name_the_same_parts_by_the_same_classes():
    """What one stylesheet calls a part the other does too, so what is learnt of one is known of both."""
    on_a_page = set(re.findall(r"\.([a-z]+)", re.sub(r"\{.*?\}", "", kit.PAGE_STYLESHEET, flags=re.DOTALL)))
    assert on_a_page <= {each.selector.lstrip(".") for each in kit.STYLESHEET}
    frame = kit.page("body", title="Title", subtitle="Subtitle", footer="Footer")
    carried = {each.attributes["class"] for each in (frame, *frame.children)}
    assert carried == {"stage", "title", "subtitle", "content", "footer"}


def test_a_close_stylesheet_differs_from_a_roomy_one_in_the_size_of_its_title_and_its_margins():
    close = {each.selector: each.declared for each in kit.stylesheet(spacious=False)}
    roomy = {each.selector: each.declared for each in kit.STYLESHEET}
    assert {name for name in roomy if close[name] != roomy[name]} == {
        ".stage", ".title", ".subtitle", ".header.ruled", ".footer.ruled"}
    assert close[".title"]["font_size"] < roomy[".title"]["font_size"]
    assert kit.page_stylesheet(spacious=False) != kit.PAGE_STYLESHEET


def written(first, second=0, *rest, **options):
    return first


NOTED = lambda: written("naïve",  # what is not the call is left out of it
                        second=[1,
                                2],
                        )


def test_the_source_of_a_lambda_is_its_expression_as_it_is_written_on_one_line():
    calls = [lambda: written(1, (2, 3)), lambda index, time: written(index) + time,
             lambda: written(lambda: 1, second="é"), lambda: written]
    assert [kit.source(call) for call in calls] == [
        "written(1, (2, 3))", "written(index) + time", 'written(lambda: 1, second="é")', "written"]
    assert kit.source(lambda: written(
        1,
        second=2,
    )) == "written(1, second=2)"
    for call in (written, len, eval("lambda: 1")):
        with pytest.raises(ValueError):
            kit.source(call)


def test_a_piece_keeps_its_own_class_beside_the_classes_it_is_given():
    for given in ("a b", ["a", "b"], ("a", "b"), {"a": True, "b": 1, "c": False}):
        assert kit.well(classes=given).classes == {"well", "a", "b"}
    for given in (signal("a b"), {"a": signal(True), "b": signal(1), "c": signal(False)}):
        tree = Tree(20, 20)
        tree.render(kit.well(key="well", classes=given))
        assert tree.find("well").element.classes == {"well", "a", "b"}


def test_a_specimen_shows_its_calls_by_making_them():
    """A call kept as text is one no editor completes, checks or renames, so every sketch writes its own."""
    sketches = (Path(__file__).parents[2] / "sketches").glob("*.py")
    assert [file.name for file in sketches if re.search(r"\b(eval|exec)\(", file.read_text())] == []
