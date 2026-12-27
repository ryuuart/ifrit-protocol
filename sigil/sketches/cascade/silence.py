"""How much of what an article shows is said nowhere near it: each part against every word that is stated of any."""

from sigil import Graphics, io, kit, render_cpu
from sigil.elements import INHERITED, Element, Placed, Tree, box, grid, row, var

from .claims import GREY, HAIR, INK, RED, source
from .voices import RULES, series, written
from .voices import words_of as words_of_rule

# What makes an element that holds others, by the name of its kind.
KINDS = {"box": box, "row": row, "grid": grid}
VARIABLE = type(var("ink"))


# What a rule says in one word and the tree keeps as three.
WHOLE = {f"border_{side}_{what}": f"border_{side}" for side in ("top", "bottom") for what in ("width", "style", "color")}


def stated(placed: Placed) -> dict:
    """What the rules that match an element state of it, the stronger over the weaker, but for the variables."""
    merged: dict = {}
    for each in placed.rules:
        merged |= each.declared
    return {name: value for name, value in merged.items() if name != "variables"}


def words(names) -> dict[str, None]:
    """Declarations by the words they are written in, each once and in order."""
    return dict.fromkeys(WHOLE.get(name, name) for name in names if name != "variables")


def words_of(article: Placed) -> list[str]:
    """Every word that any part of an article is told, those that are handed on first."""
    return sorted(words(name for placed in _all(article) for name in stated(placed)), key=lambda name: name not in INHERITED)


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
    said |= {name: value for name, value in placed.inherited.items() if name != "variables" and source(placed, name)[0] is not None}
    if not placed.children:
        return placed.element.replace(**said)
    return KINDS[placed.element.kind.name](*map(spelled_out, placed.children), key=placed.key, **said)


class Kin:
    """The elements that bear the same classes, which every rule treats alike, and how many there are of them."""

    def __init__(self, first: Placed):
        self.first, self.count = first, 0

    @property
    def name(self) -> str:
        return self.first.key if self.count == 1 else f"{' '.join(sorted(self.first.element.classes))} × {self.count}"


class Counted:
    """An article told by its sheets and the same with every word written on every part, set beside one another once."""

    def __init__(self, tree: Tree, sheets):
        article = tree.find("article")
        every = [*_all(article)]
        self.words, self.kin = words_of(article), {}
        for placed in every:
            kin = self.kin.setdefault(tuple(placed.element.classes), Kin(placed))
            kin.count += 1
        self.spelled = Tree(tree.width, tree.height)
        self.spelled.render(spelled_out(article))
        size = int(tree.width), int(tree.height)
        self.apart = io.difference(render_cpu(tree.picture(), *size, 1), render_cpu(self.spelled.picture(), *size, 1)).differing
        written_out = [*_all(self.spelled.find("article"))]
        # What a part says of itself, such as how high the article is, is no word of a sheet.
        self.all_said = sum(len(words(out.element.declared).keys() - words(each.element.declared).keys()) for out, each in zip(written_out, every))
        self.by_rule = sum(len(words(stated(each))) for each in every)
        self.taken = sum(kin.count * sum(self.takes(kin.first, name) for name in self.words) for kin in self.kin.values())
        assert self.by_rule + self.taken == self.all_said, "a word on a part is stated of it or taken from above it"
        used = {id(each) for placed in every for each in placed.rules}
        self.enough = sum(words_of_rule(each, said) for sheet in sheets for each, (_, said) in zip(RULES[sheet], written(sheet)) if id(each) in used)
        ink = article.inherited["variables"]["ink"]
        self.of_ink = sum(value == ink for each in written_out for value in each.element.declared.values())

    def takes(self, placed: Placed, name: str) -> bool:
        return name in INHERITED and name not in stated(placed) and source(placed, name)[0] is not None


HEAD, ROW = 118, 19                                      # the room that the words over the columns take


def said_and_taken(pen: Graphics, counted: Counted) -> None:
    """A row for each part and a column for each word: a square where a sheet states it, and a dash where it is taken from above."""
    first, head, deep = 104, HEAD, ROW
    wide = (pen.width - first) / len(counted.words)
    split = sum(name in INHERITED for name in counted.words)
    pen.text_style(kit.SANS, 10.5, font_variant_numeric="tabular-nums")
    for at, name in enumerate(counted.words):
        x = first + (at + 0.5) * wide
        with pen.state():
            pen.translate(x + 3.5, head - 6)
            pen.rotate(-1.5708)
            pen.no_stroke()
            pen.fill(INK if at < split else GREY)
            pen.text(name, 0, 0)
    for down, kin in enumerate(counted.kin.values()):
        y = head + deep * (down + 0.5)
        pen.stroke(HAIR)
        pen.stroke_width(0.75)
        pen.line(0, y - deep / 2, pen.width, y - deep / 2)
        pen.no_stroke()
        pen.fill(INK)
        pen.text(kin.name, 0, y + 3.5)
        said = words(stated(kin.first))
        of_voice = words(name for each in kin.first.rules if not any(each is kept for kept in RULES[series]) for name in each.declared)
        for at, name in enumerate(counted.words):
            x = first + (at + 0.5) * wide
            if name in said:
                pen.fill(RED if name in of_voice else INK)
                pen.rect(x - 4, y - 4, 8, 8)
            elif counted.takes(kin.first, name):
                pen.fill(GREY)
                pen.rect(x - 3.5, y - 0.6, 7, 1.2)
    pen.stroke(GREY)
    pen.line(first + split * wide, head - 90, first + split * wide, head + deep * len(counted.kin))
