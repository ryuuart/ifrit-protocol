"""Fonts registered from a file or from bytes: the names they are found by, what is refused, and text set before them."""

import threading
from pathlib import Path

import pytest

import sigil
from sigil import sketch, text
from sigil.elements import Element, Kind, Tree, box
from sigil.elements import text as shown
from sigil.live import Live
from sigil.sketch import as_sketch

from conftest import pixels

FONTS = Path(__file__).parents[2] / "assets" / "fonts"


def width(family, content="ab", **style):
    return text.layout(content, font_family=family, font_size=10, **style).width


def test_a_font_is_registered_from_its_file_or_its_bytes_and_found_by_the_name_it_is_given_or_states(instrument):
    assert not text.installed("Carried By A Path")
    assert text.register_font(FONTS / "Sans.ttf", "Carried By A Path") == ["Carried By A Path"]
    assert text.register_font(str(FONTS / "Sans.ttf"), family="Carried By A String") == ["Carried By A String"]
    data = (FONTS / "Variable.ttf").read_bytes()
    for number, given in enumerate((data, bytearray(data), memoryview(data))):
        assert text.register_font(given, f"Carried As Bytes {number}") == [f"Carried As Bytes {number}"]
    assert text.register_font(data) == ["Sigil Instrument Variable"]
    assert text.installed("Carried By A Path") and "Carried By A Path" in text.families()
    # A letter of the one is six wide, and of the other eight at its heaviest.
    assert width("Carried By A Path") == width("carried by a path, serif") == 12
    assert width("'Carried As Bytes 0'", font_weight=900) == 16


def test_a_font_registered_again_is_one_font_and_of_two_alike_the_later_is_used():
    before = text._revision()
    text.register_font(FONTS / "Sans.ttf", "Registered Twice")
    text.register_font((FONTS / "Sans.ttf").read_bytes(), "Registered Twice")
    assert text._revision() == before + 1
    assert width("Registered Twice", font_weight=900) == 12
    text.register_font(FONTS / "Variable.ttf", "Registered Twice")
    assert width("Registered Twice", font_weight=900) == 16


def test_what_is_no_font_is_refused_as_python_refuses_a_file_or_a_value(tmp_path):
    before = text._revision()
    missing = tmp_path / "missing.ttf"
    with pytest.raises(FileNotFoundError) as refused:
        text.register_font(missing)
    assert refused.value.filename == str(missing)
    with pytest.raises(IsADirectoryError):
        text.register_font(tmp_path)
    script = tmp_path / "script.ttf"
    script.write_text("no font", encoding="utf-8")
    with pytest.raises(ValueError, match="the font file '.*script.ttf' is not a TrueType or OpenType font"):
        text.register_font(script)
    whole = (FONTS / "Sans.ttf").read_bytes()
    with pytest.raises(ValueError, match="the font given as bytes holds a face that cannot be read"):
        text.register_font(whole[:len(whole) // 2])
    with pytest.raises(ValueError, match="packed for the web, as WOFF"):
        text.register_font(b"wOF2" + whole)
    for blank in ("", " "):
        with pytest.raises(ValueError, match=f"Sans.ttf' is given the family '{blank}', which is no name: give it one to be "
                                             "found by, or none for the one it states"):
            text.register_font(FONTS / "Sans.ttf", blank)
    with pytest.raises(TypeError, match="from the path of its file or from its bytes, not 12"):
        text.register_font(12)
    with pytest.raises(TypeError, match="'family' takes the name a font is to be found by, such as 'Signal', not 12"):
        text.register_font(whole, 12)
    assert text._revision() == before


def test_a_text_kept_is_measured_and_set_again_once_a_font_it_names_is_registered(instrument):
    kept = text.Paragraph("ab", font_family=f"'Arrives After A Paragraph', '{instrument}'", font_size=10, font_weight=900)
    set_before = kept.layout()
    assert (kept.measure()[0], kept.measure(80)[0], set_before.width) == (12, 12, 12)
    text.register_font(FONTS / "Variable.ttf", "Arrives After A Paragraph")
    assert (kept.measure()[0], kept.measure(80)[0], kept.layout().width) == (16, 16, 16)
    # What was set before is what it was.
    assert set_before.width == 12


def test_a_tree_sets_its_text_again_once_a_font_it_names_is_registered(instrument):
    asked = []

    class Own(Kind):
        """A kind that shows text it sets itself, kept painted until something about it changes."""

        name = "own"

        def paint(self, graphics, placed):
            asked.append(graphics.text("ab", 0, 10).width)

    description = box(shown("ab", key="words"), Element(Own(), key="own", width=20, height=20),
                      align_items="start")
    family = f"'Arrives After A Tree', '{instrument}'"

    def made():
        tree = Tree(60, 60, font_family=family, font_size=10, font_weight=900, color="#ffffff")
        tree.render(description)
        return tree

    tree = made()
    before = pixels(tree)
    assert tree.bounds("words")[2] == 12 and pixels(tree) == before and asked == [12]
    text.register_font(FONTS / "Variable.ttf", "Arrives After A Tree")
    # Asked where the text is, and painted, with nothing described again.
    assert tree.bounds("words")[2] == 16 and tree.find("words").text.width == 16
    assert pixels(tree) != before and asked == [12, 16]
    assert pixels(tree) == pixels(made())
    # Nothing is set again for a font that was registered already.
    counts = tree.counts
    text.register_font(FONTS / "Variable.ttf", "Arrives After A Tree")
    pixels(tree)
    assert tree.counts.arranged == counts.arranged and tree.counts.recorded == counts.recorded


def test_a_page_that_runs_once_is_painted_for_a_font_that_arrives_and_not_again():
    family = "'Arrives After A Page', 'Sigil Instrument Sans'"
    made = []

    def page():
        made.append(shown("ab"))
        return box(made[0], font_family=family, font_size=10, font_weight=900, color="#ffffff", align_items="flex-start")

    live = Live(sketch=as_sketch(sketch(size=(60, 60))(page)), target="cpu")
    before = live.step(0.0).image().rgba8()
    assert live.step(0.1) is None and made[0].bounds[2] == 12
    text.register_font(FONTS / "Variable.ttf", "Arrives After A Page")
    drawn = live.step(0.1)
    assert drawn is not None and drawn.image().rgba8() != before
    assert made[0].bounds[2] == 16 and live.step(0.1) is None


def test_a_font_registered_on_one_thread_is_found_on_every_other():
    widths, registered, measured = [], threading.Event(), threading.Event()

    def beside():
        widths.append(width("'Crosses Threads', 'Sigil Instrument Sans'", font_weight=900))
        measured.set()
        registered.wait(10)
        widths.append(width("'Crosses Threads', 'Sigil Instrument Sans'", font_weight=900))

    thread = threading.Thread(target=beside)
    thread.start()
    assert measured.wait(10)
    text.register_font(FONTS / "Variable.ttf", "Crosses Threads")
    registered.set()
    thread.join()
    assert widths == [12, 16]


def test_a_font_is_refused_while_its_fonts_are_setting_a_text(instrument):
    class Registering:
        width = 100

        def band(self, top, height):
            text.register_font(FONTS / "Sans.ttf", "Registered While Setting")

    with pytest.raises(RuntimeError, match="the fonts are setting another text"):
        text.layout("ab", font_family=instrument, flow=Registering())
    assert not text.installed("Registered While Setting")
    assert sigil._native.Fonts().revision == 0
