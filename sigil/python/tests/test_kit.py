"""The kit's pieces: what each says, how the one stylesheet styles them and how a rule or a keyword restyles one."""

import re
from pathlib import Path

import pytest

from sigil import kit
from sigil.elements import Element, Span, Tree, box, rule
from sigil.signals import computed, signal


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
        (kit.section("Heading", "one", note="Note", code="made()"), ["Heading", "Note", "made()", "one"]),
        (kit.section("Heading"), ["Heading"]),
        (kit.columns("one", "two"), ["one", "two"]),
        (kit.figure("body", index="01", label="Label", code="code=1", caption="Caption"),
         ["01", "Label", "code=1", "body", "Caption"]),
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
        (kit.numeral(12, "px", label="Label", caption="Caption"), ["Label", "12", "px", "Caption"]),
        (kit.numeral(0), ["0"]),
        (kit.table([("one", 1), ("two", None)], heads=("name", "count")), ["name", "count", "one", "1", "two", ""]),
        (kit.listing("one(1)", "two(2)"), ["one(1)\ntwo(2)"]),
        (kit.dial(0), []),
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
        kit.comparison(
            kit.figure(kit.well("body", dark=True), kit.output({"Count": 3}), index="01", label="Label", code="code=1",
                       caption="Caption")),
        kit.columns(kit.section("Heading", note="Note", code="code=1"), kit.section("Heading", minor=True)),
        kit.panel(kit.title_card("Title", eyebrow="Eyebrow", notes=["one"], ruled=True), title="Title", note="Note"),
        kit.instrument(kit.thumbnail("body", size=(40, 20), width=20), "one"),
        kit.meter(0.5, "Load"), kit.gauge(0.5), kit.timeline([0, (1, "end")]), kit.legend([("red", "hot", "note")]),
        kit.scrollbar(view=1, content=2), kit.scrollbar(view=1, content=2, orientation="horizontal"),
        kit.console([("one", "warn"), ("two", "fail")]), kit.ticker("one"), kit.timeline([], at=0.5), kit.dial(0),
        kit.numeral(1, "px"), kit.numeral(1, "px", minor=True), kit.listing("one"),
        kit.table([("one", 1), ("two", 2)], heads=("name", "count"), marked=0),
        title="A title of more than a few words", subtitle="Subtitle", footer="Footer")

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
    assert stage.bounds == (0, 0, 660, 400)
    _, top, _, height = footer.bounds
    assert top + height == 400 - 24


def test_a_comparison_gives_every_figure_one_width_however_wide_what_it_holds_asks_to_be():
    tree = mounted(kit.comparison(kit.figure(box(width=400, height=10)), kit.figure("b"), kit.figure("c")))
    widths = [each.bounds[2] for each in every(tree.root, "figure")]
    assert widths == pytest.approx([(660 - 2 * 20) / 3] * 3, abs=1)


def test_a_well_centres_an_element_and_gives_a_function_all_the_room_inside_its_padding():
    sizes = []
    tree = Tree(300, 200, stylesheet=kit.STYLESHEET)
    tree.render(kit.well(box(width=100, height=40), height=200))
    tree.lay_out()
    assert tree.root.children[0].children[0].bounds == (100, 80, 100, 40)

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
    filled = mounted(kit.well(box(key="held"), place="stretch", height=200), width=300)
    assert filled.bounds("held") == (0, 0, 300, 200)
    for wrong in ("middle", "", "start end start", 1):
        with pytest.raises(ValueError, match="'place'"):
            kit.well(place=wrong)


def ruled(piece: Element) -> list[tuple]:
    """The borders of what a rule is drawn along in a piece, from the top down."""
    return [each.border for each in every(mounted(piece).root, "ruled")]


def test_a_stage_has_a_heavy_rule_under_its_title_and_a_hairline_over_its_footer_unless_it_says_otherwise():
    assert ruled(kit.stage("body", title="Title", footer="Footer")) == [(0, 0, 3, 0), (1, 0, 0, 0)]
    assert ruled(kit.stage("body", title="Title", footer="Footer", ruled=False)) == []


def test_a_stage_that_opens_with_a_section_has_that_sections_rule_and_no_other_under_its_title():
    section = kit.section("Heading")
    for opening in (section, box(section, "beside"), kit.columns(section, "beside"), kit.section("Heading", minor=True)):
        assert ruled(kit.stage(opening, title="Title")) == []
    for opening in ("body", box("body", section), computed(lambda: section)):
        assert ruled(kit.stage(opening, title="Title")) == [(0, 0, 3, 0)]


def test_a_subtitle_stands_beside_a_title_it_has_room_by_and_under_one_it_has_not():
    def stands(width):
        tree = mounted(kit.stage("body", title="A title", subtitle="What there is to say of it"), width=width)
        (left, _, wide, _), (x, _, _, _) = (every(tree.root, name)[0].bounds for name in ("title", "subtitle"))
        return x >= left + wide

    assert (stands(900), stands(260)) == (True, False)


def test_a_title_of_many_words_is_set_smaller_so_that_it_stays_on_one_line():
    sizes = [every(mounted(kit.stage(title=title)).root, "title")[0].inherited["font_size"]
             for title in ("A short one", "One that has rather more to say")]
    assert sizes[0] > sizes[1]


def test_columns_share_twelve_with_one_gutter_and_go_on_in_a_further_row():
    def stands(*spans):
        tree = mounted(kit.columns(*(box(height=10) for _ in spans), spans=spans))
        return [each.bounds[:3] for each in every(tree.root, "column")]

    one = (660 - 11 * 20) / 12
    assert stands(8, 4) == [(0, 0, pytest.approx(8 * one + 140, abs=1)), (pytest.approx(8 * one + 160, abs=1), 0,
                                                                          pytest.approx(4 * one + 60, abs=1))]
    assert stands(6, 6, 6)[2][:2] == (0, 30)
    assert [each.declared["grid_column"] for each in kit.columns("a", "b", "c").children] == ["span 4"] * 3
    for parts, spans in ((5, None), (0, None), (2, (12,)), (2, (0, 12)), (1, (13,)), (1, (1.5,))):
        with pytest.raises(ValueError, match="columns"):
            kit.columns(*"abcde"[:parts], spans=spans)


def test_a_dark_well_sets_the_pieces_in_it_light_on_dark_and_what_is_beside_it_as_it_was():
    tree = mounted(box(kit.well(kit.meter(0.5, "Load"), dark=True), kit.meter(0.5, "Load")))
    names, tracks = every(tree.root, "reading"), every(tree.root, "track")
    assert [each.color for each in names] == [kit.DARK.ash, kit.PALETTE.ash]
    assert [each.own["background"] for each in tracks] == [kit.DARK.rule, kit.PALETTE.rule]
    well, = every(tree.root, "well")
    assert (well.own["background"], well.color) == (kit.DARK.background, kit.DARK.foreground)


def test_a_thumbnail_is_the_shown_width_in_layout_and_paints_the_whole_of_what_it_holds():
    tree = mounted(kit.thumbnail(box(key="held", width=320, height=180), size=(320, 180), width=160, key="shown"))
    assert tree.bounds("shown") == (0, 0, 160, 90)
    assert (tree.hit_test(159, 89).element.key, tree.bounds("held")[2:]) == ("held", (320, 180))


def test_the_plain_stylesheet_differs_in_that_a_well_holds_its_content_at_the_top_left():
    tree = Tree(300, 400, stylesheet=kit.PLAIN_STYLESHEET)
    tree.render(kit.well(box(key="held", height=10), height=60))
    tree.lay_out()
    well, = every(tree.root, "well")
    assert tree.bounds("held") == (*well.bounds[:3], 10)
    assert [plain.selector for plain, house in zip(kit.PLAIN_STYLESHEET, kit.STYLESHEET, strict=True) if plain != house] == [
        ".well"]


def test_a_later_rule_restyles_every_piece_of_a_class_and_a_keyword_or_a_class_one_of_them():
    pieces = [kit.well(height=10), kit.well(height=10, background="#ff0000"), kit.well(height=10, classes="lit")]
    tree = mounted(box(pieces), rule(".well", background="#00ff00"), rule(".lit", background="#0000ff"))
    assert [each.own["background"] for each in every(tree.root, "well")] == ["#00ff00", "#ff0000", "#0000ff"]


def test_a_stylesheet_in_another_palette_changes_the_colours_and_no_distance():
    night = kit.Palette(background="#101820", cell="#203040", foreground="#e6edf3")
    tree = Tree(300, 200, stylesheet=kit.stylesheet(night))
    tree.render(kit.well(height=100))
    well, = every(tree.root, "well")
    assert (tree.root.own["background"], well.own["background"]) == (night.background, night.cell)

    def distances(stylesheet):
        return [{name: value for name, value in each.declared.items()
                 if name not in ("background", "color", "border_color")} for each in stylesheet]

    assert distances(kit.stylesheet(night)) == distances(kit.STYLESHEET)


def test_a_page_and_a_tree_name_the_same_parts_by_the_same_classes():
    """What one stylesheet calls a part the other does too, so what is learnt of one is known of both."""
    on_a_page = set(re.findall(r"\.([a-z]+)", re.sub(r"\{.*?\}", "", kit.PAGE_STYLESHEET, flags=re.DOTALL)))
    in_a_tree = {name for each in kit.STYLESHEET for name in each.selector.split(".")}
    # A stretch of code takes its colour from the piece that sets it, and in HTML from a class.
    assert on_a_page - in_a_tree == {"acting"}
    frame = kit.page("body", title="Title", subtitle="Subtitle", footer="Footer")
    header, *others = frame.children
    carried = {each.attributes["class"] for each in (frame, header, *header.children, *others)}
    assert carried == {"stage", "header", "title", "subtitle", "content", "footer"}


def test_a_close_stylesheet_differs_from_a_roomy_one_in_the_size_of_its_title_and_its_margins():
    close = {each.selector: each.declared for each in kit.stylesheet(spacious=False)}
    roomy = {each.selector: each.declared for each in kit.STYLESHEET}
    assert {name for name in roomy if close[name] != roomy[name]} == {
        ".stage", ".title", ".title.long", ".subtitle", ".header.ruled", ".footer.ruled"}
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


def test_a_listing_sets_its_marked_words_in_the_accent_wherever_they_stand_and_the_longest_first():
    def marked(*lines, **said):
        content = mounted(kit.listing(*lines, **said)).root.children[0].children[0].element.content
        return [(str(part.parts[0]), part.style["color"]) if isinstance(part, Span) else part
                for part in content.parts]

    red = kit.PALETTE.warm
    assert marked("ray, array, (ray_cast)", marked="ray") == [("ray", red), ", array, (ray_cast)"]
    assert marked("met = ray(x)", "met.ray", marked="ray") == ["met = ", ("ray", red), "(x)\nmet.", ("ray", red)]
    assert marked("raycast(x) + ray", marked=("ray", "raycast"), accent="#ffffff") == [
        ("raycast", "#ffffff"), "(x) + ", ("ray", "#ffffff")]
    assert marked("a.b", marked=".") == ["a", (".", red), "b"]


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
