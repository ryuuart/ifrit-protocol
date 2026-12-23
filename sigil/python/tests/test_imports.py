"""The package's modules import one way: from the values most of them share up to the command line."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "sigil"

# The layers, the lowest first, each with the modules in it named from the
# package: ``"elements"`` is that module and all in it, and ``""`` is
# ``import sigil`` itself. A module imports from its own layer and from
# those below. One no layer names stands as high as the highest it
# imports, so a new one is named here only to hold it down.
LAYERS = [
    ("what the native code and the machine give", {"_bound", "_device", "_native", "_numpy", "feed"}),
    ("values and how they are read", {
        "_angle", "_checked", "_length", "_position", "_stops", "_laid", "_ticks", "_times", "_travel",
        "clock", "color", "geometry", "io", "keys", "pointer", "reconcile", "size",
    }),
    ("numbers that move and numbers that are placed", {"arrange", "motion", "route", "scales", "shapes"}),
    ("drawing", {"_drawn", "_instances", "compositor", "draw", "glyphs", "painter", "text"}),
    ("what is done to a drawing, and what simulates one", {"fills", "filters", "masks", "physics"}),
    ("the makers", {"curves", "elements", "guest", "page", "solids", "surface", "world"}),
    ("the extras", {"kit", "plot"}),
    ("a sketch and what runs it", {
        "context", "host", "live", "loader", "plates", "reload", "session", "sketch", "sketchbook",
    }),
    ("the package as a sketch imports it", {""}),
    ("the command line", {"__main__", "cli", "prompt"}),
]


def modules(root):
    """Every module of the package by its name in it, with its file. The package itself is ``""``."""
    found = {}
    for file in sorted(root.rglob("*.py")):
        parts = file.relative_to(root).with_suffix("").parts
        found[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = file
    return found


def imported(found, name):
    """What the module ``name`` imports of the package, each with its line, and the lines its imports climb on."""
    file = found[name]
    package = name.split(".") if name else []
    if file.name != "__init__.py":
        package = package[:-1]
    targets, climbing = {}, []
    for node in ast.walk(ast.parse(file.read_text(), str(file))):
        if isinstance(node, ast.Import):
            named = [(alias.name.split("."), None) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level > 1:
                climbing.append(node.lineno)
            above = ["sigil", *package[:len(package) - node.level + 1]] if node.level else []
            base = above + (node.module.split(".") if node.module else [])
            named = [(base, alias.name) for alias in node.names]
        else:
            continue
        for base, member in named:
            if base[0] != "sigil":
                continue
            base = ".".join(base[1:])
            inner = f"{base}.{member}" if base else member
            # The extension has no file here, and is a module of the package all the same.
            target = inner if member and (inner in found or inner == "_native") else base
            targets.setdefault(target, node.lineno)
            # Importing a module of a package that this one is not in runs that package first.
            outer = target.split(".")
            for depth in range(1, len(outer)):
                around = ".".join(outer[:depth])
                if around in found and around != name and not f"{name}.".startswith(f"{around}."):
                    targets.setdefault(around, node.lineno)
    targets.pop(name, None)
    return targets, climbing


def graph(root):
    found = modules(root)
    return {name: imported(found, name)[0] for name in found}


def circles(edges):
    """The circles there are, each as the modules round it: the shortest through the first of every knot."""
    found, seen = [], set()
    for start in sorted(edges):
        if start in seen:
            continue
        came, waiting = {start: None}, [start]
        while waiting:
            name = waiting.pop(0)
            if start in edges.get(name, ()):
                way = [name]
                while came[way[-1]] is not None:
                    way.append(came[way[-1]])
                found.append(way[::-1])
                seen.update(way)
                break
            for target in sorted(edges.get(name, ())):
                if target not in came:
                    came[target] = name
                    waiting.append(target)
    return found


def stated(name):
    """The layer the longest name that covers a module puts it in, or ``None`` where no layer names it."""
    parts = name.split(".")
    for depth in range(len(parts), 0, -1):
        for layer, (_, names) in enumerate(LAYERS):
            if ".".join(parts[:depth]) in names:
                return layer
    return None


def standing(edges, name):
    """The layer a module stands in: the one it is named in, or the highest it reaches by way of others not named."""
    waiting, seen, layer = [name], {name}, 0
    while waiting:
        each = waiting.pop()
        if stated(each) is not None:
            layer = max(layer, stated(each))
            continue
        further = edges.get(each, {}).keys() - seen
        seen |= further
        waiting += further
    return layer


def full(name):
    return f"sigil.{name}" if name else "sigil"


def climbs(root):
    """What is wrong where an import begins with two dots or more."""
    found = modules(root)
    return [f"{full(name)}, line {line}, climbs out of its package with dots: write the full path, such as "
            f"'from sigil.color import Color', and keep one dot for a module beside it"
            for name in found for line in imported(found, name)[1]]


def rounds(edges):
    """What is wrong where modules import each other."""
    return [f"{full(way[0])} and {full(way[-1])} import each other"
            f"{': ' + ' imports '.join(map(full, [*way, way[0]])) if len(way) > 2 else ''}: move what both use to the "
            f"lowest module whose subject it is, and import it from there in each" for way in circles(edges)]


def ascents(edges):
    """What is wrong where a module imports one of a higher layer."""
    layers = {name: standing(edges, name) for name in edges.keys() | {"_native"}}
    return [f"{full(name)}, line {line}, imports {full(target)}, which stands above it: {full(name)} is among "
            f"{LAYERS[layers[name]][0]}, and {full(target)} among {LAYERS[layers[target]][0]}. Import a name "
            f"from the module that defines it, and where that is the higher one, move what both use to the lowest "
            f"module whose subject it is"
            for name, targets in edges.items() for target, line in targets.items()
            if layers.get(target, 0) > layers[name]]


def test_a_module_imports_anything_further_than_its_sibling_by_its_full_path():
    assert not (wrong := climbs(ROOT)), "\n".join(wrong)


def test_no_two_modules_import_each_other():
    assert not (wrong := rounds(graph(ROOT))), "\n".join(wrong)


def test_a_module_imports_only_from_its_own_layer_and_those_below():
    assert not (wrong := ascents(graph(ROOT))), "\n".join(wrong)


def test_every_name_in_the_layers_is_a_module_there_is_and_is_in_one_of_them():
    named = [name for _, names in LAYERS for name in names]
    assert len(named) == len(set(named)), "a module is named in two layers"
    gone = sorted(set(named) - modules(ROOT).keys() - {"_native"})
    assert not gone, f"no module is called {gone}: take it out of the layers"


@pytest.fixture
def package(tmp_path):
    def written(**files):
        for name, text in files.items():
            file = tmp_path / (name.replace("__in__", "/") + ".py")
            file.parent.mkdir(exist_ok=True)
            file.write_text(text)
        return tmp_path

    return written


def test_each_way_an_import_goes_wrong_is_found_and_named(package):
    root = package(
        __init__="", color="",
        kit__in____init__="from .look import SANS\n", kit__in__look="from ..color import Color\n",
        text="def set():\n    from sigil.kit.look import SANS\n", brush="from .paths import Path\n",
        paths="import sigil.brush\n")
    edges = graph(root)
    (climb,), (circle,) = climbs(root), rounds(edges)
    assert climb.startswith("sigil.kit.look, line 1, climbs")
    assert circle.startswith("sigil.brush and sigil.paths import each other: move")
    wrong = ascents(edges)
    assert any(each.startswith("sigil.text, line 2, imports sigil.kit.look, which stands above it") for each in wrong)
    # It runs the package round what it imports as well.
    assert any("imports sigil.kit," in each for each in wrong) and len(wrong) == 2


def test_a_module_no_layer_names_goes_wherever_its_imports_let_it(package):
    # What draws may import a new module that imports what draws, and the same one below that is in the wrong place.
    root = package(__init__="", text="", draw="from .brush import stroke\n", brush="from .text import layout\n")
    assert not ascents(graph(root))
    root = package(color="from .brush import stroke\n")
    (wrong,) = ascents(graph(root))
    assert wrong.startswith("sigil.color, line 1, imports sigil.brush, which stands above it")
