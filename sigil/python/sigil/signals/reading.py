"""What is said of a signal that a body reads by calling it, which is read once and never again.

The mend depends on what the reading is for: a value that is shown is worked
out by a computed, a piece that is there while something holds is brought by
``when``, and one for every item of a list by ``each``. The author's own
code says which it is, so the source of the line is looked at, where there is
any, once something is to be said and never before.
"""

from __future__ import annotations

import ast
from itertools import islice
from types import CodeType
from typing import Any

from sigil._reports import Site, written

__all__ = ["ReadOnceWarning", "read_once"]


class ReadOnceWarning(UserWarning):
    """A signal or a computed is read in the body of a component, which runs once, so what was made of it never changes.

    It has a class of its own so that it can be made an error, or be passed
    over, and nothing else with it::

        warnings.simplefilter("error", ReadOnceWarning)
    """


# What answers another shape of what it is given, and so is no end of the way to what a reading is for.
_PASSED = frozenset({"abs", "all", "any", "bool", "dict", "enumerate", "filter", "float", "int", "isinstance", "iter", "len",
                     "list", "map", "max", "min", "range", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip"})

# The most of an author's own words that are quoted in a mend.
_QUOTED = 60


def read_once(source: object, site: Site, body: str) -> ReadOnceWarning:
    """The warning of a reading of ``source`` at the ``site``, the last of its calls, in the body called ``body``."""
    called = [body, *(code.co_name for code, _ in site[1:] if code.co_name != "<genexpr>")]
    names = ["a lambda" if name == "<lambda>" else name for name in called]
    way = "".join(f", called by {name}" for name in reversed(names[1:-1]))
    where = f"in the body of {names[0]}" if len(names) == 1 else f"in {names[-1]}{way}, called in the body of {names[0]}"
    use, live = _use(site)
    if use == "when":
        mend = (f"what it decides is decided once: give what is there only while it holds by when({live}, "
                "component), and a value that it chooses by a computed, as in computed(lambda: \"red\" if count() > 3 "
                "else \"blue\")")
    elif use == "each":
        mend = (f"no item that comes later is seen: give what is made for each by each({live}, component), which "
                "runs the component for an item that comes and lets go of what one that is gone had")
    else:
        mend = ("what is made of the value never changes: give the signal itself, as in text(count, \" pressed\"), or a "
                "computed, as in text(computed(lambda: f\"{count()} pressed\"))")
    return ReadOnceWarning(f"{source!r} is read here {where}, which runs once, so {mend}; count.peek() says that one "
                           "reading is meant")


def _use(site: Site) -> tuple[str | None, str]:
    """What a reading is for, ``"when"``, ``"each"`` or neither, and what the author looks at there as a live value.

    That is the signal itself where nothing is made of its value first. Where
    a function only answers what it read, what is made of that where it was called is
    what the reading is for.
    """
    for code, offset in reversed(site):
        line, last, column, end = next(islice(code.co_positions(), offset // 2, None), (None, None, None, None))
        way = _way(code, (line, column, last, end))
        for inner, outer in zip(way, way[1:]):
            use = _of(inner, outer)
            if use == "answered":
                break
            if use != "passed":
                if inner is way[0] and code is site[-1][0] and not inner.args:
                    return use, ast.unparse(inner.func)
                words = ast.unparse(inner)
                return use, f"computed(lambda: {words})" if len(words) <= _QUOTED else "count"
        else:
            break
    return None, "count"


def _way(code: CodeType, place: tuple[int | None, int | None, int | None, int | None]) -> list[Any]:
    """The call at a place of the file a code is in and all that is round it, the nearest first; nothing where it is not as it was run."""
    try:
        way: list[Any] = [ast.parse("".join(written(code)))]
    except (SyntaxError, ValueError):
        return []
    while True:
        node = way[0]
        if isinstance(node, ast.Call) and (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset) == place:
            return way
        within = next((child for child in ast.iter_child_nodes(node) if _holds(child, place)), None)
        if within is None:
            return []
        way.insert(0, within)


def _holds(node: Any, place: tuple[Any, ...]) -> bool:
    """Whether a node, or what stands for no place of its own, has a place within it."""
    if not hasattr(node, "lineno"):
        return any(_holds(child, place) for child in ast.iter_child_nodes(node))
    if any(_holds(each, place) for each in getattr(node, "decorator_list", ())):
        return True
    return (node.lineno, node.col_offset) <= place[:2] and place[2:] <= (node.end_lineno, node.end_col_offset)


def _of(inner: Any, outer: Any) -> str | None:
    """What ``inner`` is for in what is right round it: ``"passed"`` on, ``"answered"`` by its function, or its use."""
    if isinstance(outer, (ast.If, ast.While, ast.IfExp)):
        return "when" if inner is outer.test else "passed" if isinstance(outer, ast.IfExp) else None
    if isinstance(outer, ast.Match):
        return "when" if inner is outer.subject else None
    if isinstance(outer, ast.BoolOp):
        return "passed" if inner is outer.values[-1] else "when"
    if isinstance(outer, ast.comprehension):
        return "each" if inner is outer.iter else "when"
    if isinstance(outer, (ast.For, ast.Starred)):
        return "each" if isinstance(outer, ast.Starred) or inner is outer.iter else None
    if isinstance(outer, (ast.Return, ast.Lambda)):
        return "answered"
    if isinstance(outer, ast.Call):
        # A method of what was read, as items() of a dictionary, and what a plain function makes of it.
        return "passed" if inner is outer.func or isinstance(outer.func, ast.Name) and outer.func.id in _PASSED else None
    if isinstance(outer, (ast.UnaryOp, ast.BinOp, ast.Compare, ast.Attribute, ast.Subscript, ast.NamedExpr)):
        return "passed"
    return None
