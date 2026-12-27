"""Things an author of CSS would write, tried on the tree and on the page as the sheet is made, each judged by the picture it makes.

One that leaves the picture as it is without it has done nothing, whatever is
answered when the declaration is asked for. CSS asks for that of a word it does
not know, and so such a form is told apart from one that ought to have drawn.
"""

import warnings
from collections.abc import Callable
from typing import Any, NamedTuple

from sigil import io, page, render_cpu
from sigil.elements import Shadow, Tree, box, linear_gradient, rule, span, text, var
from sigil.text import hyphenate

SIZE = 200, 90
LINE = "The water does not come in. The quay goes round into it, and nobody is surprised."
RED = "#ff0000"


class Form(NamedTuple):
    name: str
    css: str
    markup: str
    tree: Callable[[bool], tuple[Any, list]] | None         # with it or without; None where there is no such word at all
    bare: str = ""                                          # the markup without it, where it is the markup that says it
    unknown: bool = False                                   # whether CSS has it do nothing


def _two(*rules):
    return box(text("High water", classes="b"), text("Fog", classes="c"), classes="a"), [*rules]


def _line(**said):
    return lambda on: (text(LINE, classes="p", **(said if on else {})), [])


def _ruled(selector: str, **said):
    return lambda on: (box(text(LINE, classes="p"), classes="a", variables={"tint": RED}), [rule(selector, **said)] if on else [])


TWO, ONE = "<div class='a'><h2 class='b'>High water</h2><p class='c'>Fog</p></div>", f"<p class='p'>{LINE}</p>"
FORMS = [
    Form("a part in a part   .a .b", ".a .b { color: red }", TWO, lambda on: _two(*[rule(".a .b", color=RED)] * on)),
    Form("the one after   h2 + p", "h2 + p { color: red }", TWO, lambda on: _two(*[rule("text + text", color=RED)] * on)),
    Form("the second   :nth-child(2)", "p:nth-child(2) { color: red }", TWO, lambda on: _two(*[rule("text:nth-child(2)", color=RED)] * on)),
    Form("all but   :not(.b)", ".a > :not(.b) { color: red }", TWO, lambda on: _two(*[rule("text:not(.b)", color=RED)] * on)),
    Form("one that holds   :has(p)", ".a:has(p) { color: red }", TWO, lambda on: _two(*[rule(".a:has(text)", color=RED)] * on)),
    Form("over all   !important", ".b { color: red !important } h2.b { color: black }", TWO, lambda on: _two(*[rule(".b", color="#ff0000 !important")] * on)),
    Form("a layer under all that is in none   @layer", "@layer x { .a h2.b { color: black } } .b { color: red }", TWO, None),
    Form("by the room   @media (max-width)", "@media (max-width: 300px) { .b { color: red } }", TWO, None),
    Form("by its holder   @container", ".a { container-type: inline-size } @container (max-width: 300px) { .b { color: red } }", TWO, None),
    Form("a rule in a rule   & .b", ".a { & .b { color: red } }", TWO, None),
    Form("a drop capital by a rule   ::first-letter", ".p::first-letter { font-size: 40px; color: red }", ONE, _ruled(".p::first-letter", color=RED)),
    Form("a drop capital in the words", "", "", lambda on: (text(span(LINE[0], initial_letter=2) if on else LINE[0], LINE[1:]), [])),
    Form("words put before   ::before", ".p::before { content: '1 '; color: red }", ONE, _ruled(".p::before", color=RED)),
    Form("an emphasis in a sentence   em", "em { color: red }", "<p>The <em>quay</em> goes round.</p>",
         lambda on: (text("The ", span("quay"), " goes round."), [rule("span", color=RED)] if on else [])),
    Form("columns in one text", ".p { column-count: 2 }", ONE, _ruled(".p", column_count=2)),
    Form("columns over several", ".a { column-count: 2 }", f"<div class='a'>{ONE}{ONE}</div>",
         lambda on: (box(text(LINE), text(LINE), **({"column_count": 2} if on else {})), [])),
    Form("a balanced title by a rule", ".p { text-wrap: balance }", ONE, _ruled(".p", text_wrap="balance")),
    Form("words that part by a rule   hyphens", ".p { hyphens: auto }", f"<p class='p' lang='en' style='width: 60px'>{LINE}</p>", None),
    Form("words that part where they are marked", "", f"<p style='width: 60px'>{hyphenate(LINE)}</p>",
         lambda on: (text(hyphenate(LINE) if on else LINE, width=60), []), f"<p style='width: 60px'>{LINE}</p>"),
    Form("the fewest letters that part", ".p { hyphenate-limit-chars: 12 }", f"<p class='p' style='width: 60px'>{hyphenate(LINE)}</p>",
         lambda on: (text(hyphenate(LINE), classes="p", width=60), [rule(".p", hyphenate_limit_chars=12)] * on)),
    Form("both edges straight   justify", ".p { text-align: justify }", ONE, _ruled(".p", text_align="justify")),
    Form("a line that hangs   hanging-punctuation", ".p { hanging-punctuation: first last }", f"<p class='p'>“{LINE}”</p>",
         lambda on: (text(f"“{LINE}”", **({"hanging_punctuation": "first last"} if on else {})), [])),
    Form("a sum   calc()", ".p { width: calc(100% - 40px) }", ONE, _ruled(".p", width="calc(100% - 40px)")),
    Form("a share of the type   120%", ".p { font-size: 120% }", ONE, _ruled(".p", font_size="120%")),
    Form("what is above   inherit", ".p { border: inherit }", f"<div style='border: 2px solid red'>{ONE}</div>", _ruled(".p", border="inherit")),
    Form("as it began   initial", ".p { color: initial }", f"<div style='color: red'>{ONE}</div>", _ruled(".p", color="initial")),
    Form("a name in a gradient", ".p { --tint: red; background: linear-gradient(var(--tint), white) }", ONE,
         lambda on: (text(LINE, **({"background": linear_gradient(var("tint"), "white"), "variables": {"tint": RED}} if on else {})), [])),
    Form("a name in a shadow", ".p { --tint: red; box-shadow: 0 3px 0 var(--tint) }", ONE,
         lambda on: (text(LINE, **({"box_shadow": Shadow(0, 3, 0, 0, var("tint"))} if on else {})), [])),
    Form("a name in a border", ".p { --tint: red; border: 2px solid var(--tint) }", ONE, _ruled(".p", border=(2, "solid", var("tint")))),
    Form("small capitals", ".p { font-variant-caps: small-caps; font-family: 'Iowan Old Style' }", f"<p class='p' style=\"font-family: 'Iowan Old Style'\">{LINE}</p>",
         lambda on: (text(LINE, font_family="Iowan Old Style", **({"font_variant_caps": "small-caps"} if on else {})), [])),
    Form("all of them small   all-small-caps", ".p { font-variant-caps: all-small-caps; font-family: 'Iowan Old Style' }", f"<p class='p' style=\"font-family: 'Iowan Old Style'\">{LINE}</p>",
         lambda on: (text(LINE, font_family="Iowan Old Style", **({"font_variant_caps": "all-small-caps"} if on else {})), [])),
    Form("a word misspelt", ".p { colour: red }", ONE, _ruled(".p", colour=RED), unknown=True),
    Form("a name misspelt", ".p { color: var(--tnit) }", ONE, _ruled(".p", color=var("tnit")), unknown=True),
]


def on_tree(form: Form) -> tuple[str, str]:
    """Whether the tree draws it, does nothing, or refuses it and in which words."""
    if form.tree is None:
        return "no word", ""
    pictures = []
    try:
        for on in (False, True):
            tree = Tree(*SIZE, background="#ffffff", color="#000000", font_size=13)
            content, rules = form.tree(on)
            tree.render(box(content, stylesheet=rules))
            pictures.append(render_cpu(tree.picture(), *SIZE, 1))
    except (TypeError, ValueError) as refusal:
        return "refused", str(refusal)
    return _judged(form, pictures), ""


def _judged(form: Form, pictures: list) -> str:
    return "drawn" if io.difference(*pictures).differing else "ignored" if form.unknown else "nothing"


def on_page(form: Form) -> str:
    if not form.markup:
        return "no word"
    pictures = []
    for markup, css in ((form.bare or form.markup, ""), (form.markup, form.css)):
        made = page.Page.from_html(f"<body>{markup}</body>", *SIZE)
        made.stylesheet("body { margin: 0; background: white; font: 13px/1.3 Helvetica } h2, p { margin: 0; font-size: 13px } " + css)
        pictures.append(render_cpu(made.picture(), *SIZE, 1))
    return _judged(form, pictures)


def tried() -> list[tuple[str, str, str, str]]:
    """Every form with what the tree did, in which words it was refused, and what the page did."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return [(form.name, *on_tree(form), on_page(form)) for form in FORMS]
