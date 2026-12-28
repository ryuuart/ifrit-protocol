import importlib
import pathlib
import re
import shutil

import pytest

README = pathlib.Path(__file__).resolve().parents[1] / "README.md"
DOCS = README.parent / "docs"


def guide() -> str:
    """All that the README and its pages say, the README first."""
    return "\n".join(page.read_text(encoding="utf-8") for page in (README, *sorted(DOCS.glob("**/*.md"))))


def resolve(name: str):
    """What a dotted name gives an author who wrote it out: attributes first, then submodules."""
    parts = name.split(".")
    found = importlib.import_module(parts[0])
    for part in parts[1:]:
        if hasattr(found, part):
            found = getattr(found, part)
        elif hasattr(found, "__path__"):
            found = importlib.import_module(f"{found.__name__}.{part}")
        else:
            raise AttributeError(name)
    return found


def test_every_name_the_guide_spells_exists():
    text = guide()
    names = sorted(set(re.findall(r"`(sigil(?:\.\w+)+)", text)))
    assert len(names) > 30
    missing = []
    for name in names:
        try:
            resolve(name)
        except (ImportError, AttributeError):
            missing.append(name)
    assert missing == []

    # The lifecycle, the settings, the verbs of a graphics and the shapes
    # the guide lists are the ones the package has.
    import sigil
    from sigil.sketch import LIFECYCLE

    for method in LIFECYCLE:
        assert f"`{method}(self)`" in text, method
    for setting in sigil.Settings.__dataclass_fields__:
        assert f"`{setting}`" in text, setting
    drawing = (DOCS / "drawing.md").read_text(encoding="utf-8").partition("\n## Known limits\n")[0]
    for verb in re.findall(r"`(\w+)`", drawing):
        if verb not in ("Graphics", "Picture", "Gradient", "Image", "translate", "scale", "rotate", "skew",
                        "inverse", "apply"):
            assert hasattr(sigil.Graphics, verb), verb
    worlds = (DOCS / "worlds.md").read_text(encoding="utf-8")
    for shape in re.findall(r"- shapes: (.*?)\n- ", worlds, re.S)[0].split("`")[1::2]:
        assert hasattr(sigil.world, shape.split(".")[-1]), shape


def prose(page: pathlib.Path) -> str:
    """A page without its blocks of code."""
    return re.sub(r"^ *```.*?^ *```$", "", page.read_text(encoding="utf-8"), flags=re.S | re.M)


def anchors(page: pathlib.Path) -> set[str]:
    """What a code host calls each heading of a page in an address: its words in small letters, joined by hyphens."""
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
            for heading in re.findall(r"^#+ (.+)$", prose(page), re.M)}


def test_every_link_between_the_readme_and_its_pages_leads_somewhere():
    faults = []
    for page in (README, *sorted(DOCS.glob("**/*.md"))):
        for link in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", prose(page))):
            if "://" in link:
                continue
            path, _, anchor = link.partition("#")
            target = (page.parent / path).resolve() if path else page
            if not target.exists():
                wrong = f"there is no {path}: write the path to the page from the folder {page.name} is in"
            elif anchor and anchor not in anchors(target):
                wrong = f"{target.name} has no heading #{anchor}: write one of {sorted(anchors(target))}"
            else:
                continue
            faults.append(f"{page.relative_to(README.parent)} links to {link}, but {wrong}")
    assert not faults, "\n".join(faults)


SIGIL = README.parents[1]


def programs():
    """Every Python block of every README here, and of the pages of the guide, that is a whole program, with where it starts.

    A block that begins with its imports and goes on at the margin is a
    program. One that goes on indented below its imports is part of a
    sketch's class, its imports saying where its names come from, and
    one with no imports is an excerpt.
    """
    found = []
    for readme in [*sorted(SIGIL.glob("**/README.md")), *sorted(DOCS.glob("**/*.md"))]:
        if any(part.startswith(".") or part == "target" for part in readme.relative_to(SIGIL).parts):
            continue
        text = readme.read_text(encoding="utf-8")
        for block in re.finditer(r"^```python\n(.*?)^```", text, re.S | re.M):
            lines = block[1].splitlines()
            if not lines or not lines[0].startswith(("import ", "from ")):
                continue
            body = [line for line in lines if line.strip() and not line.startswith(("import ", "from "))]
            if body and body[0][0].isspace():
                continue
            where = f"{readme.relative_to(SIGIL)}:{text[:block.start()].count(chr(10)) + 1}"
            found.append((where, block[1]))
    return found


def run(where: str, source: str) -> dict:
    namespace = {"__name__": "readme"}
    exec(compile(source, where, "exec"), namespace)
    # A test that a program shows is run as well, as pytest would.
    for name, test in [*namespace.items()]:
        if name.startswith("test_"):
            test()
    return namespace


def test_every_program_a_readme_shows_runs_as_written(tmp_path, monkeypatch, needs_device, needs_page_engine):
    found = programs()
    assert len(found) >= 8
    # A program reads the sketches from a folder beside it and writes there as well.
    # They are copied, since a link to them is one that Windows makes only for who may.
    shutil.copytree(SIGIL / "sketches", tmp_path / "sketches", ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SIGIL_SKETCHBOOK", str(tmp_path / "sketchbook"))
    failures = {}
    for where, source in found:
        try:
            run(where, source)
        except Exception as problem:  # every block is run before any is reported
            failures[where] = f"{type(problem).__name__}: {problem}"
    assert failures == {}


def test_the_label_of_the_moon_hides_while_that_is_behind_the_camera_and_comes_back():
    from sigil.testing import mount

    (where, source), = [(where, source) for where, source in programs() if "def labelled()" in source]
    with mount(run(where, source)["labelled"]) as page:
        label, moon = page.find("Moon"), page.find(selector="sphere")
        shown, hidden_in_the_frame = [], False
        for _ in range(32):
            page.advance(seconds=0.25)
            assert label.opacity == (1 if moon.position.z < 4.9 else 0)
            if label.opacity != (shown or [None])[-1]:
                shown.append(label.opacity)
            hidden_in_the_frame |= not label.opacity and 0 < label.translate_x < 640 and 0 < label.translate_y < 360
        # It would be seen there without the question whether it is in front.
        assert shown == [1, 0, 1] and hidden_in_the_frame


def test_the_ring_a_layout_of_its_own_places_every_element_it_holds():
    (where, source), = [(where, source) for where, source in programs() if "class Ring(Layout)" in source]
    tree = run(where, source)["tree"]
    tree.lay_out()
    root = tree.root
    for placed in root.children:
        assert (placed.place.width, placed.place.height) == (placed.settings.span,) * 2
    held = root.children[0].children[0]
    assert held.place == held.place._replace(x=0, y=0, width=60, height=60)


def sketch_of_the_guide(name: str):
    """A sketch that is a function as the guide's own code has it."""
    source, = (source for where, source in programs() if where.startswith("python/") and f"\ndef {name}():" in source)
    namespace: dict = {}
    exec(compile(source, f"the guide's {name}", "exec"), namespace)
    return namespace[name]


def test_the_ring_the_guide_puts_beside_a_card_has_its_colour_and_a_phrase_of_two_lines_is_marked_on_both():
    from sigil.testing import mount

    def share(picture, spot, wanted):
        """How much of the picture in a rectangle has a colour."""
        there = [picture.pixel(x, y)[:3] for x in range(int(spot.x) + 1, int(spot.x + spot.width) - 1)
                 for y in range(int(spot.y) + 1, int(spot.y + spot.height) - 1)]
        return there.count(wanted) / len(there)

    with mount(sketch_of_the_guide("marked"), pixel_ratio=1, target="cpu") as page:
        lines = set()
        for time in (0.5, 0.5, 1, 1):
            page.advance(seconds=time)
            words, card, ring = page.children()[0].children[1:]
            looks, picture = card.computed_style, page.image()
            assert ring.computed_style.border_color == looks.background and looks.background[3] == 1
            colour = tuple(round(part * 255) for part in looks.background[:3])
            corner = picture.pixel(int(ring.bounds.x) + 4, int(ring.bounds.y) + 30)[:3]
            assert corner == pytest.approx(colour, abs=1) and card.bounds.height > 10
            start = words.text.text.index("where it is")
            spots = words.text_rects(start, start + len("where it is"))
            lines.add(len(spots))
            assert all(share(picture, spot, (0xFF, 0xE0, 0x8A)) > 0.5 for spot in spots)
        assert lines == {1, 2}


def test_the_wire_the_guide_draws_between_two_things_is_not_there_while_one_of_them_is_not():
    from sigil.testing import mount

    with mount(sketch_of_the_guide("joined"), pixel_ratio=1, target="cpu") as page:
        for seconds, wired in ((0.5, True), (3, False), (1, True)):
            page.advance(seconds=seconds)
            data = page.image().rgba8()
            # The pixels of about the colour of the wire.
            lit = [at for at in range(0, len(data), 4) if data[at] > data[at + 2] + 20]
            assert len(lit) > 100 if wired else not lit


def shown(name, *has):
    """The program of the guide that has all of these in it, run, and what it calls ``name``."""
    (where, source), = [(where, source) for where, source in programs() if all(each in source for each in has)]
    return run(where, source)[name]


def test_the_two_counters_of_the_guide_count_their_own_clicks():
    from sigil.testing import mount

    with mount(shown("page", "return box(counter(), counter(), stylesheet=SHEET")) as page:
        first, second = page.find_all(selector=".button")
        page.click(second)
        page.click(second)
        page.advance()
        assert (page.words(first), page.words(second)) == ("0 clicks", "2 clicks")


def test_the_note_of_the_guide_closes_by_a_click_that_goes_no_further():
    from sigil.testing import mount

    with mount(shown("page", "def note()", "event.stop_propagation()")) as page:
        page.click(300, 150)
        page.advance()
        assert page.find("opened at 300, 150")
        page.click(page.find("Click to close"))
        page.advance()
        assert page.find_all("Click to close") == []


def test_the_first_example_clicked_by_the_place_of_one_cube_finds_it_grown_and_the_other_not():
    from sigil.testing import mount

    with mount(shown("cubes", "def cube(x: float)")) as page:
        left, right = page.find_all(selector="cuboid")
        x, y, _ = page.find(selector="scene").project(right.position)
        page.click(x, y)
        page.advance()
        assert (left.scale.x, right.scale.x) == (1, 1.5)
        assert (left.material.color(), right.material.color()) == ("orange", "hotpink")
        page.click(right)
        page.pointer(0, 0)
        page.advance()
        assert (left.scale.x, right.scale.x) == (1, 1) and right.material.color() == "orange"


def test_the_piece_of_the_guide_goes_as_far_as_it_is_dragged():
    from sigil.testing import mount

    with mount(shown("page", "def piece(left: float)")) as page:
        one, other = page.children(page.children()[0])
        for x, y, held in ((150, 150, True), (330, 160, True), (600, 20, True), (600, 20, False), (100, 100, False)):
            page.pointer(x, y, held)
            page.advance()
        assert (one.translate_x, one.translate_y) == (450, -130)
        assert (other.translate_x, other.translate_y) == (0, 0)
