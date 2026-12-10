import importlib
import pathlib
import re

README = pathlib.Path(__file__).resolve().parents[1] / "README.md"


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
    text = README.read_text(encoding="utf-8")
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
    drawing = text.split("## Drawing")[1].split("## Text")[0]
    for verb in re.findall(r"`(\w+)`", drawing):
        if verb not in ("Graphics", "Picture", "Gradient", "Image", "translate", "scale", "rotate", "skew",
                        "inverse", "apply"):
            assert hasattr(sigil.Graphics, verb), verb
    worlds = text.split("## Worlds")[1].split("## Composition")[0]
    for shape in re.findall(r"- shapes: (.*?)\n- placement", worlds, re.S)[0].split("`")[1::2]:
        assert hasattr(sigil.world, shape.split(".")[-1]), shape
