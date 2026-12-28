"""The package's modules import one way: from the values most of them share up to the command line."""

import ast
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import pytest

ROOT = Path(__file__).resolve().parents[1] / "sigil"

# The layers, the lowest first, each with the modules in it named from the
# package: ``"elements"`` is that module and all in it, and ``""`` is
# ``import sigil`` itself. A module imports from its own layer and from
# those below. One no layer names stands as high as the highest it
# imports, so a new one is named here only to hold it down.
LAYERS = [
    ("what the native code and the machine give", {"_device", "_extras", "_files", "_lines", "_native", "_numpy"}),
    ("values and how they are read", {
        "_angle", "_checked", "_length", "_position", "_stops", "_laid", "_ticks", "_times", "_travel",
        "clock", "color", "feed", "geometry", "io", "keys", "pointer", "reconcile", "size",
    }),
    ("numbers that move and numbers that are placed", {"arrange", "motion", "route", "scales", "shapes"}),
    ("drawing", {"_instances", "_mesh", "compositor", "draw", "glyphs", "painter", "text"}),
    ("what is done to a drawing, and what simulates one", {"fills", "filters", "masks", "physics"}),
    ("the makers", {"curves", "elements", "guest", "page", "solids", "surface", "video", "world"}),
    ("the extras", {"finishing", "kit", "plot"}),
    ("a sketch and what runs it", {
        "context", "host", "live", "loader", "plates", "reload", "session", "sketch", "sketchbook",
    }),
    ("the package as a sketch imports it", {""}),
    ("the command line", {"__main__", "cli", "prompt"}),
]


class Import(NamedTuple):
    """Where a module is first imported in another, and the name that is asked of it there."""

    line: int
    name: str


def modules(root):
    """Every module of the package by its name in it, with its file. The package itself is ``""``."""
    found = {}
    for file in sorted(root.rglob("*.py")):
        parts = file.relative_to(root).with_suffix("").parts
        found[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = file
    return found


def imported(found, name):
    """What the module ``name`` imports of the package, each with where, and the lines its imports climb on."""
    file = found[name]
    package = name.split(".") if name else []
    if file.name != "__init__.py":
        package = package[:-1]
    targets, climbing = {}, []
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"), str(file))):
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
            used = Import(node.lineno, member or full(target))
            targets.setdefault(target, used)
            # Importing a module of a package that this one is not in runs that package first.
            outer = target.split(".")
            for depth in range(1, len(outer)):
                around = ".".join(outer[:depth])
                if around in found and around != name and not f"{name}.".startswith(f"{around}."):
                    targets.setdefault(around, used)
    targets.pop(name, None)
    return targets, climbing


def graph(root):
    found = modules(root)
    return {name: imported(found, name)[0] for name in found}


def shortest(edges, start):
    """The modules on the shortest way from one module back to itself, itself first, or ``None`` where there is none."""
    came, waiting = {start: None}, [start]
    while waiting:
        name = waiting.pop(0)
        if start in edges.get(name, ()):
            way = [name]
            while came[way[-1]] is not None:
                way.append(came[way[-1]])
            return way[::-1]
        for target in sorted(edges.get(name, ())):
            if target not in came:
                came[target] = name
                waiting.append(target)
    return None


def closing(edges):
    """The imports to undo for no circle to be left, each as the shortest circle it closes, the module it is in first.

    An import that points the wrong way low down closes a circle through
    much of the package, so of all the imports the one on the most
    shortest circles is taken, and then the next of what is left without
    it. Between two on as many it is the one that climbs the layers the
    furthest, and then the one in the module more others import, which is
    the lower.
    """
    edges = {name: dict(targets) for name, targets in edges.items()}
    users = Counter(target for targets in edges.values() for target in targets)

    def climbed(name, target):
        layers = stated(name), stated(target)
        return 0 if None in layers else layers[1] - layers[0]

    found = []
    while ways := [way for name in sorted(edges) if (way := shortest(edges, name))]:
        # One statement can import a module and the package round it, and is one import here.
        through = {}
        for way in ways:
            for index, (name, target) in enumerate(zip(way, way[1:] + way[:1])):
                through.setdefault((name, edges[name][target].line), []).append(way[index:] + way[:index])

        def weight(statement):
            name, _ = statement
            target = through[statement][0][1]
            return len(through[statement]), climbed(name, target), users[name] - users[target]

        name, line = worst = max(sorted(through), key=weight)
        found.append(min(through[worst], key=len))
        edges[name] = {target: used for target, used in edges[name].items() if used.line != line}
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
    """What is wrong where modules import each other: the one import that closes each circle."""
    wrong = []
    for way in closing(edges):
        name, target = way[:2]
        line, asked = edges[name][target]
        taken = asked if asked == full(target) else f"{asked} and with it {full(target)}"
        wrong.append(f"{full(name)}, line {line}, imports {taken}, which comes back round: "
                     f"{' imports '.join(map(full, [*way[1:], name]))}. Import {asked} from a module below {full(name)} "
                     f"that has it, or move what both use down to the lowest module whose subject it is")
    return wrong


def ascents(edges):
    """What is wrong where a module imports one of a higher layer."""
    layers = {name: standing(edges, name) for name in edges.keys() | {"_native"}}
    return [f"{full(name)}, line {line}, imports {full(target)}, which stands above it: {full(name)} is among "
            f"{LAYERS[layers[name]][0]}, and {full(target)} among {LAYERS[layers[target]][0]}. Import a name "
            f"from the module that defines it, and where that is the higher one, move what both use to the lowest "
            f"module whose subject it is"
            for name, targets in edges.items() for target, (line, _) in targets.items()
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
            file.write_text(text, encoding="utf-8")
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
    assert circle.startswith("sigil.brush, line 1, imports Path and with it sigil.paths, which comes back round: "
                             "sigil.paths imports sigil.brush. Import Path from a module below sigil.brush")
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


def test_one_import_that_points_the_wrong_way_is_one_fault_however_many_circles_it_closes(package):
    above = {f"maker{index}": "from .draw import stroke\nfrom .color import mix\n" for index in range(6)}
    root = package(
        __init__="", color="import math\nfrom .elements.tree import Tree\n", draw="from .color import mix\n", **above,
        elements__in____init__="from .tree import Tree\n",
        elements__in__tree="".join(f"from sigil.{name} import make\n" for name in above))
    (wrong,) = rounds(graph(root))
    assert wrong.startswith("sigil.color, line 2, imports Tree and with it sigil.elements")
    assert "comes back round: sigil.elements.tree imports sigil.maker0 imports sigil.color. " in wrong
    # Two that have nothing to do with each other are two.
    root = package(feed="from .clock import now\n", clock="from .feed import read\n")
    assert len(rounds(graph(root))) == 2
