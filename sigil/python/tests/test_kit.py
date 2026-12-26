"""The kit's pieces: what each says, how the one stylesheet styles them and how a rule or a keyword restyles one."""

import re
import warnings
from functools import lru_cache
from pathlib import Path

import pytest

from sigil import kit, loader
from sigil import page as html
from sigil.elements import Element, Span, Tree, box, rule, text
from sigil.signals import computed, each, error_boundary, signal, when
from sigil.testing import mount

from conftest import boxed, pixels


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
        (kit.section("Heading", index=2), ["2", "Heading"]),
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
        (kit.tag(2, "Name"), ["2", "Name"]),
        (kit.tag("a"), ["a"]),
        (kit.dial(0), []),
        (kit.output({"Amplitude": "60 px", "Count": 3}), ["Amplitude", "60 px", "Count", "3"]),
        (kit.meter(0.5, "Load", "50%"), ["Load", "50%"]),
        (kit.meter(0.5), []),
        (kit.meter((0.5, 0.25), "Load", "75%"), ["Load", "75%"]),
        (kit.gauge(0.5, "50%"), ["50%"]),
        (kit.gauge(0.5), []),
        (kit.timeline([(0, "start"), 0.5, (1, "end")]), ["start", "end"]),
        (kit.legend([("red", "hot", "note"), ("blue", "cold")]), ["hot", "note", "cold"]),
        (kit.console(["one", ("two", "warn")]), ["one", "two"]),
        (kit.ticker("one", "two"), ["one", "two"]),
        (kit.strip(["red", ("blue", 0.5)]), []),
    ]
    assert [words(mounted(piece).root) for piece, _ in cases] == [said for _, said in cases]


def test_every_class_a_piece_carries_is_styled_by_the_stylesheet_and_every_rule_styles_one():
    whole = box(kit.stage(title="A title of a few words more"), kit.stage(
        kit.comparison(
            kit.figure(kit.well("body", dark=True), kit.output({"Count": 3}), index="01", label="Label", code="code=1",
                       caption="Caption"),
            kit.figure(kit.well("body"), code="code=1")),
        kit.columns(kit.section("Heading", note="Note", code="code=1"), kit.section("Heading", minor=True)),
        kit.panel(kit.title_card("Title", eyebrow="Eyebrow", notes=["one"], ruled=True), title="Title", note="Note"),
        kit.instrument(kit.thumbnail("body", size=(40, 20), width=20), "one"),
        kit.meter(0.5, "Load"), kit.gauge(0.5), kit.timeline([0, (1, "end")]), kit.legend([("red", "hot", "note")]),
        kit.meter((0.5, 0.25, 0.1)), kit.chart([1, 2]), kit.scrollbar(view=1, content=2), kit.scrollbar(view=1, content=2, orientation="horizontal"),
        kit.console([("one", "warn"), ("two", "fail")]), kit.ticker("one"), kit.strip(["red"]), kit.timeline([], at=0.5), kit.dial(0),
        kit.numeral(1, "px"), kit.numeral("12,345"), kit.numeral(1, "px", minor=True), kit.listing("one"),
        kit.table([("one", 1), ("two", 2)], heads=("name", "count"), marked=0, left=(1,)),
        kit.tag(1, "one"), kit.numeral(1, aside="beside"),
        title="A title that has a good deal more to say of itself", subtitle="Subtitle", footer="Footer"))

    def carried(element: Element) -> list[frozenset[str]]:
        return [frozenset(element.classes)] + [names for child in element.children for names in carried(child)]

    sets = carried(whole)
    named = [frozenset(each.selector.split(".")[1:]) for each in kit.STYLESHEET if each.selector != ":root"]
    # A chart is a plot, which names itself for a rule of an author's.
    assert set().union(*sets) - {"plot"} == set().union(*named)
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


def test_a_comparison_goes_on_in_further_rows_of_as_many_columns_as_it_is_told():
    tree = mounted(kit.comparison((kit.figure(f"{index}", height=30) for index in range(5)), columns=3, gap=10))
    placed = [boxed(each) for each in every(tree.root, "figure")]
    assert [(round(left), round(top)) for left, top, *_ in placed] == [(0, 0), (223, 0), (447, 0), (0, 40), (223, 40)]
    for columns in (0, 2.5, True):
        with pytest.raises(ValueError, match="'columns'"):
            kit.comparison("a", columns=columns)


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
    for opening in ([section], (each for each in [section]), [None, False, [[], section]], computed(lambda: [None, section]),
                    when(signal(True), lambda: section), kit.columns(each(["one"], kit.section), spans=(12,))):
        assert ruled(kit.stage(opening, title="Title")) == []
    for opening in ("body", box("body", section), computed(lambda: "body"), ["body", section]):
        assert ruled(kit.stage(opening, title="Title")) == [(0, 0, 3, 0)]


def test_a_stage_draws_the_rule_under_its_title_again_once_the_section_that_opened_it_is_gone():
    shown = signal(True)
    tree = mounted(kit.stage(when(shown, lambda: kit.section("Heading")), "body", title="Title"))
    assert every(tree.root, "ruled") == []
    shown.set(False)
    tree.lay_out()
    assert [each.border for each in every(tree.root, "ruled")] == [(0, 0, 3, 0)]


@pytest.mark.parametrize("starts", [0, 1])
def test_a_part_that_fails_first_in_a_stage_gives_way_to_its_fallback_and_the_stage_goes_on(starts):
    level = signal(starts)

    def broken(error, try_again):
        return kit.section("No reading", box("again", key="again", on_click=try_again))

    def page():
        return kit.stage(error_boundary(lambda: box(computed(lambda: f"{1 / level():.0f} a second")), broken), "the rest",
                         title="Title", stylesheet=kit.STYLESHEET)

    def shown(mounted):
        return mounted.words(), len(mounted.find_all(selector=".header.ruled"))

    with warnings.catch_warnings(record=True), mount(page) as mounted:
        if starts:
            assert shown(mounted) == ("Title 1 a second the rest", 1)
            level.set(0)
            mounted.advance()
        assert shown(mounted) == ("Title No reading again the rest", 0)
        [warned] = mounted.warnings
        assert "ZeroDivisionError" in str(warned.message)
        level.set(2)
        mounted.click(mounted.find("again"))
        mounted.advance()
        assert shown(mounted) == ("Title 0 a second the rest", 1)


def test_a_row_that_fails_first_in_a_stage_is_told_of_as_the_row_and_the_others_come():
    names, values = signal(["a"]), {"a": 1, "b": 2}
    with mount(lambda: kit.stage(each(names, lambda name: box(computed(lambda: values[name]), classes="value")), title="Title")) as mounted:
        names.set(["unknown", "a", "b"])
        with pytest.raises(RuntimeError, match=r"in <box.value .* a child follows .*KeyError: 'unknown'") as told:
            mounted.advance()
        assert "ruled" not in str(told.value) + "".join(told.value.__notes__)
        mounted.advance()
        assert mounted.words() == "Title 1 2"


def test_a_subtitle_stands_beside_a_title_it_has_room_by_and_under_one_it_has_not():
    def stands(width):
        tree = mounted(kit.stage("body", title="A title", subtitle="What there is to say of it"), width=width)
        (left, _, wide, _), (x, _, _, _) = (boxed(every(tree.root, name)[0]) for name in ("title", "subtitle"))
        return x >= left + wide

    assert (stands(900), stands(260)) == (True, False)


def test_a_subtitle_starts_on_the_ninth_of_the_twelve_columns_whatever_it_and_the_title_say():
    def starts(title, subtitle, width):
        tree = mounted(kit.stage(kit.columns("wide", box(key="narrow"), spans=(8, 4)), title=title, subtitle=subtitle), width=width)
        beside, = every(tree.root, "subtitle")
        return beside.origin[0] - tree.bounds("narrow")[0], beside.origin[1]

    for width in (900, 1200, 1480):
        for title, subtitle in (("Solids", "Few words"), ("Six ways", "A good many words, which go on " * 4)):
            off, _ = starts(title, subtitle, width)
            assert abs(off) <= 1


@pytest.mark.parametrize("title", [
    "Lines, faces and all forms", "Borders, outlines and strokes round", "Six ways to place a thought upon one sheet",
    "漢字と仮名のあいだの組み方", "漢字と仮名のあいだのアキの組み方"])
def test_a_title_is_set_smaller_the_more_it_says_so_that_it_keeps_to_one_line_beside_a_subtitle(title):
    tree = mounted(kit.stage(title=title, subtitle="Beside it"), width=1200)
    (named,), (beside,) = every(tree.root, "title"), every(tree.root, "subtitle")
    size = named.inherited["font_size"]
    assert size < every(mounted(kit.stage(title="Short")).root, "title")[0].inherited["font_size"] or len(title) < 27
    assert named.place.height < 1.5 * size
    assert beside.origin[0] > named.origin[0] + 700


def test_what_frames_a_sheet_is_in_the_looks_face_whatever_face_the_sheet_is_in():
    tree = mounted(kit.stage(
        kit.section("Heading", kit.figure(box(key="held"), index="1", label="Label", caption="Caption"), note="Note"),
        kit.numeral(1), kit.table([("one", 1)]), kit.panel(eyebrow="Eyebrow"), title="Title", subtitle="Subtitle", footer="Footer"),
        rule(":root", font_family="Palatino"), rule(".caption", font_family="Menlo"), height=900)
    face = {name: every(tree.root, name)[0].inherited["font_family"] for name in (
        "title", "subtitle", "heading", "note", "index", "label", "eyebrow", "number", "cell", "footer")}
    assert set(face.values()) == {every(mounted(box(classes="stage")).root, "stage")[0].inherited["font_family"]}
    assert "Palatino" in str(tree.find("held").inherited["font_family"])
    assert "Menlo" in str(every(tree.root, "caption")[0].inherited["font_family"])


def test_the_wells_of_a_comparison_start_at_one_height_however_long_the_settings_said_of_them_are():
    def well(**said):
        return kit.figure(kit.well(height=40), label="Label", **said)

    tree = mounted(kit.comparison(well(), well(code="short=1"), well(code="a_long_setting=1, " * 6, caption="Caption")))
    assert {each.origin[1] for each in every(tree.root, "well")} == {every(tree.root, "well")[0].origin[1]}
    # Over a list the words of code introduce it, and stand before it.
    assert words(mounted(kit.figure("one", "two", label="Label", code="code=1")).root) == ["Label", "code=1", "one", "two"]
    assert words(mounted(kit.figure(kit.well("one"), label="Label", code="code=1", caption="Caption")).root) == [
        "Label", "one", "code=1", "Caption"]


def test_the_code_of_a_section_stands_at_its_far_edge():
    code, = every(mounted(kit.section("Heading", note="Note", code="made()")).root, "far")
    assert code.origin[0] + code.place.width == pytest.approx(660, abs=1)


def test_the_code_of_a_section_keeps_clear_of_the_words_before_it_or_goes_to_a_line_of_its_own():
    for heading in ("Heading " * count for count in range(1, 12)):
        tree = mounted(kit.section(heading.strip(), code="made(the, call)"), width=600)
        (named,), (code,) = every(tree.root, "heading"), every(tree.root, "far")
        x, y, width, _ = boxed(code)
        assert x + width == pytest.approx(600, abs=1)
        assert y >= named.origin[1] + named.place.height or x + 14 - (named.origin[0] + named.place.width) >= 23.5


def test_a_line_that_follows_a_signal_takes_no_room_while_that_says_nothing():
    said = signal("Label")
    tree = mounted(kit.figure(box(key="held", height=10), label=said, caption="Caption"))
    assert tree.bounds("held")[1] > 0
    for nothing in ("", None):
        said.set(nothing)
        tree.lay_out()
        assert tree.bounds("held")[1] == 0
    said.set("Label")
    tree.lay_out()
    assert tree.bounds("held")[1] > 0


def test_columns_share_twelve_with_one_gutter_and_go_on_in_a_further_row():
    def stands(*spans):
        tree = mounted(kit.columns(*(box(height=10) for _ in spans), spans=spans))
        return [boxed(each)[:3] for each in every(tree.root, "column")]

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
    assert [each.own["background"] for each in every(tree.root, "bar")] == [kit.DARK.warm, kit.PALETTE.warm]
    well, = every(tree.root, "well")
    assert (well.own["background"], well.color) == (kit.DARK.background, kit.DARK.foreground)


def test_a_stage_has_one_room_each_side_of_the_rule_under_its_title_and_of_the_hairline_over_its_footer():
    tree = mounted(kit.stage(box(flex_grow=1, background="#00ff00"), title="Title", footer="Footer"))
    header, content, footer = (every(tree.root, name)[0] for name in ("header", "content", "footer"))
    assert (header.border, footer.border) == ((0, 0, 3, 0), (1, 0, 0, 0))
    under = content.origin[1] - header.origin[1] - header.place.height
    assert under == footer.origin[1] - content.origin[1] - content.place.height > 0
    # Beside the words the room is that to their letters, which stand in from the edges of their line.
    shown = pixels(tree)
    ground = shown.pixel(0, 0)
    inked = [y for y in range(400) if any(shown.pixel(x, y) != ground for x in range(40, 240))]
    rule_over, rule_under = int(header.origin[1] + header.place.height) - 3, int(footer.origin[1])
    above = rule_over - max(y for y in inked if y < rule_over) - 1
    below = min(y for y in inked if y > rule_under) - rule_under - 1
    assert (above, below) == pytest.approx((under, under), abs=2)


def test_a_thumbnail_is_the_shown_width_in_layout_and_paints_the_whole_of_what_it_holds():
    tree = mounted(kit.thumbnail(box(key="held", width=320, height=180), size=(320, 180), width=160, key="shown"))
    assert tree.bounds("shown") == (0, 0, 160, 90)
    assert (tree.hit_test(150, 80).element.key, tree.find("held").place[2:4]) == ("held", (320, 180))
    assert tree.bounds("held") == pytest.approx((0, 0, 160, 90))


def test_the_plain_stylesheet_differs_in_that_a_well_holds_its_content_at_the_top_left():
    tree = Tree(300, 400, stylesheet=kit.PLAIN_STYLESHEET)
    tree.render(kit.well(box(key="held", height=10), height=60))
    tree.lay_out()
    well, = every(tree.root, "well")
    assert tree.bounds("held") == (*boxed(well)[:3], 10)
    assert [plain.selector for plain, house in zip(kit.PLAIN_STYLESHEET, kit.STYLESHEET, strict=True) if plain != house] == [
        ".well"]


def test_a_well_has_square_corners_in_the_house_look_and_in_the_plain_one():
    for stylesheet in (kit.STYLESHEET, kit.PLAIN_STYLESHEET):
        tree = Tree(300, 400, stylesheet=stylesheet)
        tree.render(kit.well(height=60))
        tree.lay_out()
        well, = every(tree.root, "well")
        assert well.outline.bounds() == (0, 0, 300, 60)
        assert set(well.outline.points()) == {(0, 0), (300, 0), (300, 60), (0, 60)}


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
                 if name not in ("background", "color", "border_color", "variables")} for each in stylesheet]

    assert distances(kit.stylesheet(night)) == distances(kit.STYLESHEET)


def test_a_page_and_a_tree_name_the_same_parts_by_the_same_classes():
    """What one stylesheet calls a part the other does too, so what is learnt of one is known of both."""
    on_a_page = set(re.findall(r"\.([a-z]+)", re.sub(r"\{.*?\}", "", kit.PAGE_STYLESHEET, flags=re.DOTALL)))
    in_a_tree = {name for each in kit.STYLESHEET for name in each.selector.split(".")}
    assert on_a_page <= in_a_tree
    frame = kit.page("body", title="Title", subtitle="Subtitle", footer="Footer")
    header, *others = frame.children
    carried = {each.attributes["class"] for each in (frame, header, *header.children, *others)}
    assert carried == {"stage", "header ruled", "title", "subtitle", "content", "footer ruled"}


def test_a_page_draws_its_rules_as_a_stage_does():
    def rules(*content, **said):
        header, _, footer = kit.page(*content, title="Title", footer="Footer", **said).children
        return ["ruled" in each.attributes["class"].split() for each in (header, footer)]

    section = html.div(html.h2("Heading", classes="heading"), classes="section")
    assert rules("body") == rules(html.div("body", section)) == [True, True]
    assert rules(section) == rules([None, html.div(section)]) == [False, True]
    assert rules("body", ruled=False) == [False, False]


def test_a_close_stylesheet_differs_from_a_roomy_one_in_the_size_of_its_title_and_its_margins():
    close = {each.selector: each.declared for each in kit.stylesheet(spacious=False)}
    roomy = {each.selector: each.declared for each in kit.STYLESHEET}
    assert {name for name in roomy if close[name] != roomy[name]} == {
        ".stage", ".title", ".title.long", ".title.longer", ".subtitle", ".header.ruled", ".footer.ruled"}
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
    for call in (len, eval("lambda: 1"), "written"):
        with pytest.raises(ValueError):
            kit.source(call)


def test_the_source_of_a_function_with_a_name_is_its_lines_from_the_margin_without_what_documents_or_decorates_it():
    class Held:
        @staticmethod
        def among(first,
                  second=2):
            """What is said of it.

            At length.
            """
            # A comment is part of what is written.
            if first:
                return second

        @lru_cache
        def kept(self):
            return "kept"

    assert kit.source(Held.among) == """def among(first,
          second=2):
    # A comment is part of what is written.
    if first:
        return second"""
    assert kit.source(Held.kept) == kit.source(Held().kept) == 'def kept(self):\n    return "kept"'
    # One that says no more than what it is for keeps that.
    def named():
        """All there is of it."""

    assert kit.source(named) == 'def named():\n    """All there is of it."""'

    def spaced():
        """What it is for."""

        return """
at the margin
    and in"""

    assert kit.source(spaced) == 'def spaced():\n    return """\nat the margin\n    and in"""'


def test_the_source_of_a_function_loaded_again_is_as_it_was_edited_where_only_a_comment_was(tmp_path):
    file = tmp_path / "edited.py"

    def loaded(words):
        file.write_text(f"def drawn():\n    # {words}\n    return 1\n", encoding="utf-8")
        found = {}
        exec(compile(file.read_text(encoding="utf-8"), str(file), "exec"), found)
        return found["drawn"]

    before = loaded("first words")
    assert "# first words" in kit.source(before)
    after = loaded("later words, edited")
    assert "# later words, edited" in kit.source(after)
    # What was loaded before the edit is still what it was.
    assert "# first words" in kit.source(before)


def test_the_source_of_a_function_of_a_sketch_is_what_is_running_though_its_file_was_saved_since(tmp_path):
    file = tmp_path / "edited.py"
    file.write_text("""from sigil import kit, sketch
from sigil.elements import text

def drawn():
    return "as it ran"

@sketch(size=(300, 200))
def page():
    return text(kit.source(drawn) + " | " + kit.source(lambda: drawn(1)))
""", encoding="utf-8")
    running = loader.load(str(file))
    for saved in ("# A line more.\n" + file.read_text(encoding="utf-8").replace("as it ran", "as it was saved"), "def drawn(:\n"):
        file.write_text(saved, encoding="utf-8")
        with mount(running) as shown:
            assert shown.words() == 'def drawn(): return "as it ran" | drawn(1)'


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
    assert [file.name for file in sketches if re.search(r"\b(eval|exec)\(", file.read_text(encoding="utf-8"))] == []
