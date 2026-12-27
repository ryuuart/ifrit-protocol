"""How much of what an article shows is said nowhere near it: each part against every word that is stated of any."""

from sigil import Graphics, io, kit, render_cpu
from sigil.elements import INHERITED, Element, Placed, Tree, box, grid, row, var

from .claims import GREY, HAIR, INK, RED, parts_of, source
from .voices import RULES, series

# What makes an element that holds others, by the name of its kind.
KINDS = {"box": box, "row": row, "grid": grid}
VARIABLE = type(var("ink"))


def stated(placed: Placed) -> dict:
    """What the rules that match an element state of it, the stronger over the weaker, but for the variables."""
    merged: dict = {}
    for each in placed.rules:
        merged |= each.declared
    return {name: value for name, value in merged.items() if name != "variables"}


def words_of(article: Placed) -> list[str]:
    """Every word that any part of an article is told, those that are handed on first."""
    told = {name: None for placed in _all(article) for name in stated(placed)}
    return sorted(told, key=lambda name: name not in INHERITED)


def _all(placed: Placed):
    yield placed
    for child in placed.children:
        yield from _all(child)


def spelled_out(placed: Placed) -> Element:
    """An element and all in it with every word they show written on each, for a tree that has no sheet at all."""
    said = stated(placed) | dict(placed.element.declared)
    said.pop("variables", None)
    said = {name: placed.own.get(name, value) if name not in INHERITED else placed.inherited[name] for name, value in said.items()}
    said = {name: placed.inherited["variables"][value.name] if isinstance(value, VARIABLE) else value for name, value in said.items()}
    said |= {name: value for name, value in placed.inherited.items() if name != "variables"}
    if not placed.children:
        return placed.element.replace(**said)
    return KINDS[placed.element.kind.name](*map(spelled_out, placed.children), key=placed.key, **said)


class Counted:
    """An article told by its sheets and the same with every word written on every part, set beside one another once."""

    def __init__(self, tree: Tree):
        article = tree.find("article")
        self.words, self.parts, self.article = words_of(article), [placed for placed, _ in parts_of(article)], article
        self.every = [*_all(article)]
        self.spelled = Tree(tree.width, tree.height)
        self.spelled.render(spelled_out(article))
        size = int(tree.width), int(tree.height)
        self.apart = io.difference(render_cpu(tree.picture(), *size, 1), render_cpu(self.spelled.picture(), *size, 1)).differing
        told = [sum(name != "variables" for name in each.element.declared) for each in _all(self.spelled.find("article"))]
        self.all_said = sum(told)
        self.by_rule = sum(len(stated(each)) for each in self.every)
        ink = article.inherited["variables"]["ink"]
        self.of_ink = sum(value == ink for each in _all(self.spelled.find("article")) for value in each.element.declared.values())


HEAD, ROW = 112, 19                                      # the room that the words over the columns take


def said_and_taken(pen: Graphics, counted: Counted) -> None:
    """A row for each part and a column for each word: a square where a sheet states it, and a dash where it is taken from above."""
    first, head, deep = 62, HEAD, ROW
    wide = (pen.width - first) / len(counted.words)
    split = sum(name in INHERITED for name in counted.words)
    pen.text_style(kit.SANS, 9.5, font_variant_numeric="tabular-nums")
    for at, name in enumerate(counted.words):
        x = first + (at + 0.5) * wide
        with pen.state():
            pen.translate(x + 3, head - 6)
            pen.rotate(-1.5708)
            pen.no_stroke()
            pen.fill(INK if at < split else GREY)
            pen.text(name, 0, 0)
    for down, placed in enumerate(counted.parts):
        y = head + deep * (down + 0.5)
        pen.stroke(HAIR)
        pen.stroke_width(0.75)
        pen.line(0, y - deep / 2, pen.width, y - deep / 2)
        pen.no_stroke()
        pen.fill(INK)
        pen.text(placed.key, 0, y + 3.5)
        of_voice = {name for each in placed.rules if not any(each is kept for kept in RULES[series]) for name in each.declared}
        for at, name in enumerate(counted.words):
            x = first + (at + 0.5) * wide
            if name in stated(placed):
                pen.fill(RED if name in of_voice else INK)
                pen.rect(x - 4, y - 4, 8, 8)
            elif name in INHERITED and source(placed, name)[0] is not None:
                pen.fill(GREY)
                pen.rect(x - 3.5, y - 0.6, 7, 1.2)
    pen.stroke(GREY)
    pen.line(first + split * wide, head - 90, first + split * wide, head + deep * len(counted.parts))
