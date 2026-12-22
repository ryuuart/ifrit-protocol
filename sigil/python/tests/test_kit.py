"""The kit's pieces: what each says, how the one sheet styles them and how a rule or a keyword restyles one."""

import re
from pathlib import Path

import pytest

from sigil import kit
from sigil.elements import Element, Tree, box, rule


def mounted(piece: Element, *rules, width: float = 660, height: float = 400) -> Tree:
    """A tree holding one piece under the kit's sheet and any rules after it, laid out."""
    tree = Tree(width, height, sheet=[kit.SHEET, *rules])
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
        (kit.output({"Amplitude": "60 px", "Count": 3}), ["Amplitude", "60 px", "Count", "3"]),
    ]
    assert [words(mounted(piece).root) for piece, _ in cases] == [said for _, said in cases]


def test_every_class_a_piece_carries_is_styled_by_the_sheet_and_every_rule_styles_one():
    whole = kit.stage(
        kit.section("Heading", kit.comparison(
            kit.figure(kit.well("body"), kit.output({"Count": 3}), label="Label", code="code=1", caption="Caption"),
        ), note="Note"),
        title="Title", subtitle="Subtitle", footer="Footer")

    def carried(element: Element) -> set[str]:
        return set(element.classes).union(*(carried(child) for child in element.children))

    assert {f".{name}" for name in carried(whole)} | {":root"} == {each.selector for each in kit.SHEET}


def test_a_stage_fills_its_surface_and_keeps_its_footer_at_the_foot():
    tree = mounted(kit.stage("body", title="Title", footer="Footer"))
    stage, = every(tree.root, "stage")
    footer, = every(tree.root, "footer")
    assert stage.bounds == (0, 0, 660, 400)
    _, top, _, height = footer.bounds
    assert top + height == 400 - 24


def test_a_comparison_gives_every_figure_one_width_however_wide_what_it_holds_asks_to_be():
    tree = mounted(kit.comparison(kit.figure(box(width=400, height=10)), kit.figure("b"), kit.figure("c")))
    widths = [each.bounds[2] for each in every(tree.root, "figure")]
    assert widths == pytest.approx([(660 - 2 * 20) / 3] * 3, abs=1)


def test_a_well_centres_an_element_and_gives_a_function_all_the_room_inside_its_padding():
    sizes = []
    tree = Tree(300, 200, sheet=kit.SHEET)
    tree.render(kit.well(box(width=100, height=40), height=200))
    tree.lay_out()
    assert tree.root.children[0].children[0].bounds == (100, 80, 100, 40)

    tree.render(kit.well(lambda graphics: sizes.append((graphics.width, graphics.height)), height=200, padding=20))
    tree.paint()
    assert sizes == [(260, 160)]


def test_a_later_rule_restyles_every_piece_of_a_class_and_a_keyword_or_a_class_one_of_them():
    pieces = [kit.well(height=10), kit.well(height=10, fill="#ff0000"), kit.well(height=10, classes="lit")]
    tree = mounted(box(pieces), rule(".well", fill="#00ff00"), rule(".lit", fill="#0000ff"))
    assert [each.own["fill"] for each in every(tree.root, "well")] == ["#00ff00", "#ff0000", "#0000ff"]


def test_a_sheet_in_another_palette_changes_the_colours_and_no_distance():
    paper = kit.Palette(ground="#f1ead9", cell="#ffffff", ink="#1d1b19")
    tree = Tree(300, 200, sheet=kit.sheet(paper))
    tree.render(kit.well(height=100))
    well, = every(tree.root, "well")
    assert (tree.root.own["fill"], well.own["fill"]) == (paper.ground, paper.cell)

    def distances(sheet):
        return [{name: value for name, value in each.declared.items() if name not in ("fill", "ink")} for each in sheet]

    assert distances(kit.sheet(paper)) == distances(kit.SHEET)


def test_a_page_and_a_tree_name_the_same_parts_by_the_same_classes():
    """What one style sheet calls a part the other does too, so what is learnt of one is known of both."""
    on_a_page = set(re.findall(r"\.([a-z]+)", re.sub(r"\{.*?\}", "", kit.STYLESHEET, flags=re.DOTALL)))
    assert on_a_page <= {each.selector.lstrip(".") for each in kit.SHEET}
    frame = kit.page("body", title="Title", subtitle="Subtitle", footer="Footer")
    carried = {each.attributes["class"] for each in (frame, *frame.children)}
    assert carried == {"stage", "title", "subtitle", "content", "footer"}


def test_a_close_sheet_differs_from_a_roomy_one_in_the_size_of_its_title_and_its_margins():
    close = {each.selector: each.declared for each in kit.sheet(spacious=False)}
    roomy = {each.selector: each.declared for each in kit.SHEET}
    assert {name for name in roomy if close[name] != roomy[name]} == {".stage", ".title", ".subtitle"}
    assert close[".title"]["size"] < roomy[".title"]["size"]
    assert kit.stylesheet(spacious=False) != kit.STYLESHEET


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
    for given in ("a b", ["a", "b"], ("a", "b")):
        assert kit.well(classes=given).classes == {"well", "a", "b"}


def test_a_specimen_shows_its_calls_by_making_them():
    """A call kept as text is one no editor completes, checks or renames, so every sketch writes its own."""
    sketches = (Path(__file__).parents[2] / "sketches").glob("*.py")
    assert [file.name for file in sketches if re.search(r"\b(eval|exec)\(", file.read_text())] == []
