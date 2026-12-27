"""The same sequence with one thing changed in it, four times over: what follows, what stands, and what is left with nothing to stand on."""

from sigil import Graphics, kit, motion
from sigil.elements import box, canvas, text
from sigil.signals import computed, signal

from entrances.book import lane, rows
from entrances.drawing import ASH, FAINT, INK, PALE, ROSE, RULE, WARM, filled, grounded, stroked, words
from entrances.sequence import OUT, Sequence, stay, titles

LONGER = 0.7                                    # seconds. The end of the red bar in the first book is taken hold of
LATER, OFF = 0.4, 0.8                           # and how much later the title is, and the label of the credits

EDITS = {
    "The line is longer": ("line", lambda longer: titles().edited("line", lasts=1.4 + longer), "What is after it goes. What is with it stands."),
    "The title is later": ("title", lambda _: titles().edited("title", offset=LATER), "The line is with it, and the subtitle after that."),
    "The label is later": ("credits", lambda _: titles().edited("credits", time=titles().labels["credits"] + OFF), "Three cues go as one. The end is at a time, and stands."),
    "The line is cut": ("line", lambda _: titles().without("line"), "The one before the subtitle is now the title."),
}

WIDE, STEP, BAR, TOP = 440, 14, 9, 28
NAME, SECOND = 98, (440 - 98) / 8.3
NAMES = [(move.name, move.start is None) for move in rows(titles())]


def x(time: float) -> float:
    return NAME + SECOND * time


def small_book(pen: Graphics, changed: str, sequence: Sequence):
    """A row for each move: grey where it was, black where it is, and red what was changed."""
    was = {(move.name, move.start is None): move for move in titles().moves}
    now = {(move.name, move.start is None): move for move in sequence.moves}
    for second in range(9):
        stroked(pen, RULE, 0.7)
        pen.line(x(second), TOP, x(second), TOP + STEP * len(NAMES))
        words(pen, second, x(second), TOP - 6, 9, ASH, align="center")
    for (label, time), before in zip(sequence.labels.items(), titles().labels.values()):
        moved = time != before
        stroked(pen, WARM if moved else ASH, 1.6 if moved else 0.8)
        pen.line(x(time), 2 if moved else TOP, x(time), TOP + STEP * len(NAMES))
        if moved:
            words(pen, label, x(time) + 5, 10, 10, WARM, 700)
            stroked(pen, FAINT, 0.8, (2, 2))
            pen.line(x(before), TOP, x(before), TOP + STEP * len(NAMES))
    clash = meets(sequence)
    for row, name in enumerate(NAMES):
        foot = TOP + STEP * row + STEP - 2
        told = "" if name in now else "cut" if name[0] == changed else "nothing to stand on"
        words(pen, name[0] + (" goes" if name[1] else ""), 0, foot, 10, WARM if name == (changed, False) else FAINT if told else INK, 700 if name == (changed, False) else 400)
        stood = name in now and abs(now[name].begins - was[name].begins) < 1e-6
        old = was[name]
        if not stood:
            filled(pen, PALE)
            pen.rect(x(old.begins), foot - BAR, SECOND * (old.lasts or stay(titles(), old.name)[2] - old.begins), BAR)
        if told:
            grounded(pen, told, x(old.ends) - 6 - SECOND * old.lasts if name[1] else x(old.ends) + 6, foot, 9.5, WARM if told == "cut" else ASH, "right" if name[1] else "left")
            continue
        move = now[name]
        lane(pen, sequence, move, x, foot, BAR, SECOND, WARM if name == (changed, False) else INK, ROSE if name == (changed, False) else PALE)
        if not stood:
            stroked(pen, INK, 0.8)
            pen.line(x(old.begins), foot + 0.5, x(move.begins), foot + 0.5)
    for (first, second), says in clash:
        stroked(pen, WARM, 1.2)
        high = TOP + STEP * NAMES.index((second, False))
        pen.rect(x(first[0]), high + 0.5, max(SECOND * (first[1] - first[0]), 2), STEP - 1)
        begins, _, ends = stay(titles(), second)
        early = x(ends) < 300                   # it is said beside the credit, on the side where there is room
        grounded(pen, says, x(ends) + 6 if early else x(begins) - 6, high + STEP - 3, 9.5, WARM, "left" if early else "right")


def meets(sequence: Sequence) -> list:
    """Where an edit makes two things meet that did not: the subtitle and the first credit, and the last credit and the end."""
    found = []
    under = next(move for move in sequence.moves if move.name == "subtitle" and move.start is not None)
    begins, *_ = stay(sequence, "credit 1")
    if under.ends > begins + 1e-6:
        found.append((((begins, under.ends), "credit 1"), f"meets the subtitle for {under.ends - begins:.1f} s"))
    begins, goes, _ = stay(sequence, "credit 3")
    if goes - begins < 1:
        found.append((((begins, goes), "credit 3"), f"{goes - begins:.1f} s till it goes, and not {stay(titles(), 'credit 3')[1] - stay(titles(), 'credit 3')[0]:.1f}"))
    return found


def cells(longer: float) -> list[tuple]:
    """A row for each thing and a column for each edit, with how much later it starts."""
    edited = [{(move.name, move.start is None): move for move in edit(longer).moves} for _, edit, _ in EDITS.values()]
    made = []
    for move in rows(titles()):
        name = move.name, move.start is None
        shifts = []
        for sequence, (changed, *_) in zip(edited, EDITS.values()):
            if name not in sequence:
                shifts.append("cut" if name[0] == changed else "lost")
                continue
            shift = sequence[name].begins - move.begins
            shifts.append("·" if abs(shift) < 0.005 else f"+{shift:.2f}" if shift > 0 else f"−{-shift:.2f}")
        how, which = move.hangs
        said = {"label": f"on “{which}”", "with": f"with the {which}", "after": f"after the {which}", "on": f"on the {which}", "time": f"at {OUT}"}[how]
        made.append((move.name + (" goes" if name[1] else ""), said, f"{move.begins:.2f}", *shifts))
    return made


def section():
    longer = signal(LONGER)
    books = []
    for place, (title, (changed, edit, says)) in enumerate(EDITS.items()):
        drawn = canvas(lambda pen, changed=changed, edit=edit: small_book(pen, changed, edit(longer())), height=TOP + STEP * len(NAMES) + 2)
        if place == 0:
            def pull(event, drawn=drawn):
                if event.pressed:
                    event.set_pointer_capture()
                    across, _ = drawn.to_local(event.x, event.y)
                    line = next(move for move in titles().moves if move.name == "line")
                    longer.set(round(motion.clamp((across - NAME) / SECOND - line.ends, -1.2, 3), 2))
            drawn.on_pointer_down = drawn.on_pointer_move = pull
        name = computed(lambda: f"The line is {abs(longer()):.2f} s {'longer' if longer() >= 0 else 'shorter'}") if place == 0 else title
        books.append(box(text(name, font_size=12.5, font_weight=700), text(says, classes="caption", margin_bottom=6), drawn, gap=1))
    table = kit.table(computed(lambda: cells(longer())), heads=("", "Placed", "Was", "Line\nlonger", "Title\nlater", "Label\nlater", "Line\ncut"), left=[1],
                      grid_template_columns="104px 1fr repeat(5, auto)", font_size=11)
    return box(box(*books, display="grid", grid_template_columns="1fr 1fr", column_gap=20, row_gap=20, width=2 * WIDE + 20), box(table, flex_grow=1, flex_basis=0), flex_direction="row", gap=20)
