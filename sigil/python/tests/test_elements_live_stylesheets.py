"""Live stylesheets and conditions of classes: rules that come and go with a signal, and a class carried while something holds."""

import pytest

from sigil.color import rgba
from sigil.elements import Stylesheet, Tree, box, row, rule, text, var
from sigil.signals import computed, each, signal

from conftest import pixels

DAY = [rule(":root", background="#ffffff", color="#101820"), rule(".card", background="#dddddd", height=20)]
NIGHT = [rule(":root", background="#05070c", color="#56616c"), rule(".card", background="#203040")]
# Refused by the layout as an element with the class is stated, and not where the rule is written.
WRONG = [rule(":root", background="#ff0000", transition="none"), rule(".card", width="wide")]


def shown(description, width=60, height=60, **declared):
    """A new tree with a description in it, laid out and painted."""
    tree = Tree(width, height, **declared)
    tree.render(description)
    tree.paint()
    return tree


def did(tree, do):
    """The work a tree did for what ``do`` did, once painted."""
    tree.paint()
    before = tree.counts
    do()
    tree.paint()
    return tree.counts - before


def near(one, other):
    """Whether two colours are one, however each is written."""
    return rgba(one) == pytest.approx(rgba(other))


def page(stylesheet, **declared):
    return box(box(text("a"), key="card", classes="card", **declared), box(key="beside", height=5), key="page", height=60,
               stylesheet=stylesheet)


# -- rules that follow a signal ----------------------------------------------------


@pytest.mark.parametrize("given, plain", [
    (lambda night: computed(lambda: NIGHT if night() else None), lambda night: NIGHT if night else None),
    (lambda night: [DAY, computed(lambda: NIGHT if night() else None)], lambda night: [DAY, NIGHT] if night else DAY),
    (lambda night: [computed(lambda: NIGHT if night() else None), DAY], lambda night: [NIGHT, DAY] if night else DAY),
    (lambda night: [DAY, [computed(lambda: Stylesheet(NIGHT) if night() else [None])], None],
     lambda night: [DAY, NIGHT] if night else DAY),
    (lambda night: (each for each in (DAY, computed(lambda: NIGHT[0] if night() else []))),
     lambda night: [DAY, NIGHT[0]] if night else DAY),
])
def test_a_live_stylesheet_is_in_force_where_it_stands_in_the_list_and_gone_without_a_trace(given, plain, instrument):
    night = signal(False)
    tree = shown(page(given(night)), font_family=instrument)
    for present in (False, True, False, True):
        night.set(present)
        assert pixels(tree) == pixels(shown(page(plain(present)), font_family=instrument)), present
        assert tree.find("card").rules == shown(page(plain(present))).find("card").rules


@pytest.mark.parametrize("beside", [1, 40])
def test_a_live_stylesheet_on_a_card_states_the_card_and_what_it_holds_and_no_other(beside):
    night = signal(False)
    cards = [box(text("title"), text("note"), classes="card", key=number,
                 stylesheet=[computed(lambda: NIGHT if night() else None)] if number == 0 else None)
             for number in range(beside)]
    tree = shown(box(cards, stylesheet=DAY))
    for present in (True, False):
        assert did(tree, lambda: night.set(present)).stated == 3


def test_rules_equal_to_those_in_force_are_no_change():
    rules = signal(DAY)
    tree = shown(page([rules]))
    card = tree.find("card")
    matched = card.rules
    assert did(tree, lambda: rules.set(Stylesheet(DAY))).stated == 0
    assert did(tree, lambda: rules.set([rule(each.selector, **each.declared) for each in DAY])).stated == 0
    assert card.rules is matched
    assert did(tree, lambda: rules.set([*DAY, rule(".card", background="#00ff00")])).stated == 4


def test_a_rule_of_an_arriving_stylesheet_plays_the_transition_the_element_states():
    night = signal(False)
    tree = shown(page([DAY, computed(lambda: NIGHT if night() else None)], transition="background 1s linear"))
    card = tree.find("card")
    tree.update(0)
    night.set(True)
    tree.update(1)
    assert near(card.own["background"], "#dddddd") and tree.find("page").own["background"] == "#05070c"
    tree.update(1.5)
    half = card.own["background"]
    assert not near(half, "#dddddd") and not near(half, "#203040")
    night.set(False)
    tree.update(1.5)
    assert near(card.own["background"], half)
    tree.update(2.0)
    assert card.own["background"] == "#dddddd"


def test_a_stylesheet_with_a_refused_rule_leaves_the_one_before_in_force_and_names_the_element_and_the_signal():
    extra = signal(None)
    tree = shown(page([DAY, extra]))
    before, card = pixels(tree), tree.find("card")
    extra.set(WRONG)
    with pytest.raises(ValueError, match=r"in <box key='page'.*'stylesheet' follows Signal\(.*in the rule '\.card': .*wide"):
        tree.paint()
    assert pixels(tree) == before and tree.find("card") is card and card.rules == (DAY[1],)
    extra.set(NIGHT)
    assert pixels(tree) == pixels(shown(page([DAY, NIGHT])))


def test_a_stylesheet_refused_while_something_changes_leaves_the_change_under_way():
    def moving():
        lit, extra = signal(False), signal(None)
        tree = shown(box(page([rule(".card", height=20, background=var("ink"), transition="background 1s linear")]),
                         key="outer", variables={"ink": computed(lambda: "#ff0000" if lit() else "#0000ff")},
                         background=computed(lambda: "#ffffff" if lit() else "#000000"), stylesheet=[
                             rule(":root", transition="background 1s linear"), extra]))
        tree.update(0)
        lit.set(True)
        tree.update(1)
        tree.update(1.25)
        return tree, extra

    (tree, extra), (other, _) = moving(), moving()
    extra.set([rule(":root", transition="none", background="#00ff00"), rule(".card", transition="none", width="wide")])
    with pytest.raises(ValueError, match="wide"):
        tree.paint()
    for time in (1.25, 1.5, 1.9, 2.5):
        tree.update(time)
        other.update(time)
        assert pixels(tree) == pixels(other), time


def test_a_live_stylesheet_reaches_the_elements_of_live_children_those_that_come_with_it_and_those_on_their_way_out():
    night, names = signal(False), signal(["a", "b"])

    def described(extra, listed):
        return box(listed, key="page", stylesheet=[DAY, [rule(".card", transition="opacity 1s", ending_style={"opacity": 0})],
                                                   extra])

    def card(name):
        return box(text(name), classes="card", key=name)

    tree = shown(described(computed(lambda: NIGHT if night() else None), each(names, card)))
    tree.update(0)
    names.set(["a"])
    tree.update(1)
    leaving = tree.root.children[0].children[1]
    night.set(True)
    names.set(["a", "c"])
    tree.update(1.5)
    assert leaving.leaving and leaving.own["background"] == "#203040"
    tree.update(3)
    assert pixels(tree) == pixels(shown(described(NIGHT, [card("a"), card("c")])))


def test_a_live_stylesheet_is_refused_where_it_is_not_followed_and_what_it_holds_where_it_is_no_rule():
    night = signal(None)
    with pytest.raises(TypeError, match=r"a Stylesheet is a value.*Signal\(None\).*stylesheet=\["):
        Stylesheet(DAY, night)
    with pytest.raises(TypeError, match="'stylesheet' is stated of a tree's surface.*outermost element"):
        Tree(10, 10, stylesheet=[DAY, night])
    with pytest.raises(TypeError, match=r"not <function.*wrap it, computed\(\.\.\.\)"):
        box(stylesheet=[DAY, lambda: NIGHT])
    tree = shown(page([DAY, night]))
    for wrong, says in ((False, "not False: None stands for no rules"), (".card", "a stylesheet holds rules and stylesheets"), (iter(NIGHT), "read again.*answer a list"),
                        ([signal(NIGHT)], "a signal holds a value and not another signal")):
        night.set(wrong)
        with pytest.raises(TypeError, match=f"'stylesheet' follows .*{says}"):
            tree.paint()
        assert tree.find("card").rules == (DAY[1],)


def test_a_mounted_element_is_given_a_live_stylesheet_and_loses_it():
    night = signal(False)
    tree = shown(page(DAY))
    tree.find("page").set(stylesheet=[DAY, computed(lambda: NIGHT if night() else None)])
    night.set(True)
    tree.find("page").set(padding=2)
    assert pixels(tree) == pixels(shown(page([DAY, NIGHT]).replace(padding=2)))
    tree.find("page").set(stylesheet=DAY)
    assert did(tree, lambda: night.set(False)).stated == 0
    assert pixels(tree) == pixels(shown(page(DAY).replace(padding=2)))


def test_a_page_described_again_with_the_same_live_stylesheet_is_the_page_it_was():
    night = signal(True)
    live = computed(lambda: NIGHT if night() else None)
    tree = shown(page([DAY, live]))
    assert page([DAY, live]) == page([[*DAY], live]) and page([DAY, live]) != page([live, DAY])
    assert did(tree, lambda: tree.render(page([DAY, live]))).stated == 0
    night.set(False)
    assert pixels(tree) == pixels(shown(page(DAY)))


# -- a class with a condition --------------------------------------------------------


def carried(tree, key="card"):
    return tree.find(key).element.classes


@pytest.mark.parametrize("given", [
    lambda near, count: ["disc", {"near": near, "struck": computed(lambda: count() > 3), "plain": True, "never": 0}],
    lambda near, count: {"disc": 1, "plain": "yes", "near": near, "struck": computed(lambda: count() > 3), "never": None},
    lambda near, count: ["disc", {"plain": [1]}, {"near": near}, computed(lambda: {"struck": count() > 3, "never": 0})],
])
def test_a_class_in_a_dictionary_is_carried_exactly_while_its_condition_is_true(given):
    near, count = signal(False), signal(0)
    tree = shown(box(key="card", classes=given(near, count), stylesheet=[rule(".near", width=20), rule(".struck", height=9)]))
    for beside, struck in ((True, 0), (True, 4), (False, 5), (False, 1), (True, 9)):
        near.set(beside)
        count.set(struck)
        assert tree.bounds("card")[2:] == (20 if beside else 60, 9 if struck > 3 else 0)
        assert carried(tree) == {"disc", "plain", *(["near"] if beside else []), *(["struck"] if struck > 3 else [])}


def test_a_class_with_a_plain_condition_is_a_plain_class():
    assert box(classes=["disc", {"near": 1, "far": ""}]) == box(classes="near disc")
    assert box(classes={"near": False}) == box()


def test_a_condition_that_goes_on_holding_states_nothing():
    count = signal(0)
    tree = shown(box(key="card", classes={"some": count}, stylesheet=[rule(".some", background="#ff0000")]))
    assert [did(tree, lambda: count.set(value)).stated for value in (1, 2, 3, 0, 0.0, 4)] == [1, 0, 0, 1, 0, 1]


def test_a_class_with_a_condition_is_described_again_and_set_as_any_other():
    near = signal(True)
    tree = shown(box(key="card", classes=["disc", {"near": near}]))
    assert did(tree, lambda: tree.render(box(key="card", classes=["disc", {"near": near}]))).stated == 0
    tree.find("card").set(height=5)
    near.set(False)
    tree.paint()
    assert carried(tree) == {"disc"}
    tree.find("card").set(classes={"lit": near})
    near.set(True)
    tree.paint()
    assert carried(tree) == {"lit"}


@pytest.mark.parametrize("classes, says", [
    ({"near": lambda: True}, r"'near' is carried while its condition is true.*wrap it, computed\(\.\.\.\)"),
    (["disc", {"near by": False}], "'near by' is not a class name.*holds a space: give each name an entry of its own"),
    ({"near by": signal(False)}, "'near by' is not a class name.*holds a space: give each name an entry of its own"),
    (["disc", False], "False is not a class name.*None stands for no class"),
    (False, "'classes' takes names.*not False: None stands for no class"),
    ({"near": signal(False), 3: False}, "3 is not a class name"),
])
def test_a_condition_that_is_none_and_a_name_that_is_none_are_refused_where_they_are_written(classes, says):
    with pytest.raises((TypeError, ValueError), match=says):
        box(classes=classes)


def test_a_signal_that_holds_false_for_classes_is_refused_saying_what_stands_for_none():
    for given in (signal(False), ["disc", signal(False)]):
        with pytest.raises(TypeError, match="'classes' follows Signal\\(False\\).*not False: None stands for no class"):
            shown(box(classes=given))


def test_an_error_names_the_element_by_the_conditions_of_its_classes():
    wrong = signal(None)
    tree = shown(row(box(classes=["disc", {"near": signal(True)}, wrong])))
    wrong.set(3)
    with pytest.raises(TypeError, match=r"in <box classes=\['disc', \{'near': Signal\(True\)\}, .*'classes' follows Signal\(3\)"):
        tree.paint()
    wrong.set(iter(["far"]))
    with pytest.raises(TypeError, match="names that can be read again.*answer a list"):
        tree.paint()
