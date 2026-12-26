"""The table of declarations an editor reads, held to what the package takes."""

import importlib.util
import pathlib
import subprocess
import sys
import typing

import pytest

from sigil import Graphics
from sigil.elements import LAYOUT, PAINT, Tree, box, canvas, column, grid, image, row, rule, ruby, span, text
from sigil.elements import _declared, declarations, keywords, shorthand, style, transition
from sigil.elements.element import Element
from sigil.elements.flowing import _TEXT_ONLY
from sigil.elements.span import STATES
from sigil.text import _SHORTHANDS, SPAN_STYLE

SCRIPT = pathlib.Path(__file__).parents[1] / "make_declared.py"
TABLE = {part: typing.get_type_hints(getattr(declarations, part)) for part in declarations.__all__}


def generator():
    described = importlib.util.spec_from_file_location("make_declared", SCRIPT)
    module = importlib.util.module_from_spec(described)
    described.loader.exec_module(module)
    return module


def words(hint) -> set[str]:
    """The words a type lists, wherever in it they are."""
    if typing.get_origin(hint) is typing.Literal:
        return set(typing.get_args(hint))
    return set().union(*map(words, typing.get_args(hint)))


def test_the_keywords_and_the_attributes_are_what_is_written_out_from_the_table():
    written = pathlib.Path(_declared.__file__).read_text(encoding="utf-8")
    assert written == generator().written(), "run `python python/make_declared.py`, which writes _declared.py anew"


def test_what_is_written_out_is_the_same_where_the_file_is_missing():
    asked = "import make_declared; make_declared.stand_in(); print(make_declared.written(), end='')"
    ran = subprocess.run([sys.executable, "-X", "utf8", "-c", asked], cwd=SCRIPT.parent, capture_output=True, text=True,
                         encoding="utf-8")
    assert ran.stdout == generator().written(), ran.stderr


def test_the_table_has_every_declaration_an_element_may_state_and_no_other():
    named = [name for part, names in TABLE.items() for name in names if part != "OfSpans" or name not in TABLE["OfElements"]]
    assert len(named) == len(set(named)), "a declaration is in one part of the table, but for one a span has a type of its own for"
    stated = {*SPAN_STYLE, *PAINT, *style.INHERITED, *LAYOUT, *transition.NAMES, *shorthand.NAMES, *_TEXT_ONLY,
              *text().kind.declares, *image(Graphics(4, 4)).kind.declares}
    assert set(named) == stated, (
        f"add to python/sigil/elements/declarations.py {sorted(stated - set(named))}, remove from it "
        f"{sorted(set(named) - stated)}, and run `python python/make_declared.py`")


def test_a_span_an_image_and_a_text_have_the_part_of_the_table_that_is_theirs():
    assert {*TABLE["OfType"], *TABLE["OfSpans"]} == STATES | _SHORTHANDS.keys()
    assert set(TABLE["OfSpans"]) == set(SPAN_STYLE)
    assert set(TABLE["OfTexts"]) == text().kind.declares - box().kind.declares | _TEXT_ONLY
    assert set(TABLE["OfImages"]) == image(Graphics(4, 4)).kind.declares - box().kind.declares


@pytest.mark.parametrize("maker, gathers", [
    (box, keywords.BoxKeywords), (column, keywords.BoxKeywords), (row, keywords.BoxKeywords),
    (grid, keywords.BoxKeywords), (canvas, keywords.BoxKeywords), (text, keywords.TextKeywords),
    (image, keywords.ImageKeywords), (rule, _declared.RuleDeclarations), (span, _declared.SpanDeclarations), (ruby, _declared.TypeDeclarations),
])
def test_what_makes_an_element_a_rule_or_a_span_says_the_keywords_it_gathers(maker, gathers):
    gathered, = (hint for hint in typing.get_type_hints(maker).values() if typing.get_origin(hint) is typing.Unpack)
    assert gathered == typing.Unpack[gathers]


def test_an_element_has_an_attribute_for_each_declaration():
    said = typing.get_type_hints(_declared.Attributes)
    assert set(said) == {name for part, table in TABLE.items() if part != "OfSpans" for name in table}
    assert issubclass(Element, _declared.Attributes)
    # It says so to a checker alone: an element keeps what it states in one place, and nothing for each name.
    assert not vars(_declared.Attributes).keys() & said.keys() and not hasattr(box(), "__dict__")


@pytest.mark.parametrize("name, word", [(name, word) for part in TABLE.values() for name, hint in part.items()
                                        for word in sorted(words(hint))])
def test_a_word_the_table_lists_is_taken(name, word):
    if name in TABLE["OfSpans"]:
        assert span("One", **{name: word}).style[name] == word
        return
    tree = Tree(100, 100)
    maker = (lambda **stated: text("One", **stated)) if name in {**TABLE["OfTexts"], **TABLE["OfType"]} else \
        (lambda **stated: image(Graphics(4, 4), **stated)) if name in TABLE["OfImages"] else box
    tree.render(box(maker(**{name: word}, key="one")))
    stated = shorthand.several(name, word) if name in shorthand.NAMES else {name: word}
    declared = tree.find("one").element.declared
    assert {each: declared[each] for each in stated} == stated
