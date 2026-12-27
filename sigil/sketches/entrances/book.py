"""The head of the sheet: the screen, the book of its cues under it, and the hand that takes hold of the playhead."""

from sigil import Frame, Graphics, kit, motion, use_frame
from sigil.elements import box, canvas, row, text
from sigil.signals import computed, signal

from entrances import title
from entrances.drawing import ASH, FAINT, INK, PALE, RATE, RULE, WARM, bar, filled, stroked, words
from entrances.sequence import ENTERS, FREEZE, HOLD, LETTER_LASTS, LETTERS_SPREAD, OUT, STATIONS, Placed, Sequence, on, ran_to, stay, titles, transport

WIDE = title.WIDE
NAMED, WORDS, STARTS, LONG, AXIS = 26, 150, 412, 452, 476          # where each column of the book is
HEAD, STEP, BAR, TALL = 42, 19, 13, 36                              # how high its head is, a row, a bar, and a row that has a bar for every letter
COUNTED = 40                                                        # and the count under the rows
SECOND = (WIDE - AXIS - 8) / titles().length


def rows(sequence: Sequence) -> list[Placed]:
    return sorted(sequence.moves, key=lambda move: (move.start is None, move.begins))


TOPS = [HEAD]                                                       # of each row, and of what is under the last
for _move in rows(titles()):
    TOPS.append(TOPS[-1] + (TALL if _move.name == "title" else STEP))
FOOT = TOPS[-1]
DEEP = FOOT + COUNTED + 18


def is_on(sequence: Sequence, time: float) -> int:
    """How many things there are on the screen: what has come and not gone."""
    lasting = sum(sequence.value(name, time) > 0 for name in ("title", "subtitle", *STATIONS)) + (0 < sequence.value("line", time) < 2)
    return lasting + sum(on(sequence, cue.name, time) > 0 for cue in sequence.cues)


def is_moving(sequence: Sequence, time: float) -> int:
    moves = sum(move.begins <= time < move.ends for move in sequence.moves)
    return moves + sum(begins <= time < begins + ENTERS or goes <= time < gone for begins, goes, gone in (stay(sequence, cue.name) for cue in sequence.cues))


def letters(sequence: Sequence, move: Placed) -> list[tuple[float, float]]:
    """From when to when each letter of the title is on its way, while the title makes a move."""
    count = len(title.title_letters()[1])
    times = [move.begins + move.lasts * share / 200 for share in range(201)]
    shown = [sequence.value("title", time) for time in times]
    spans = []
    for index in range(count):
        under_way = [time for time, all_of_them in zip(times, shown) if 0 < title.letter_there(all_of_them, index, count) < 1]
        spans.append((under_way[0], under_way[-1]))
    return spans


def lane(pen: Graphics, sequence: Sequence, move: Placed, x, foot: float, high: float, second: float, color=INK, under=PALE):
    """What a row has on the axis: a move with its curve in it, the title with a bar for each of its letters, or a credit, which comes, stays and goes."""
    if move.name == "title":
        spans = letters(sequence, move)
        filled(pen, under)
        pen.rect(x(move.begins), foot - high, second * move.lasts, high)
        filled(pen, color)
        for place, (begins, ends) in enumerate(spans):
            pen.rect(x(begins), foot - high + high * place / len(spans), second * (ends - begins), 0.72 * high / len(spans))
        return
    if move.lasts:
        bar(pen, x(move.begins), foot, second * move.lasts, high, move.easing, color, under)
        return
    begins, goes, gone = stay(sequence, move.name)
    filled(pen, color)
    times = [begins + ENTERS * share / 12 for share in range(13)] + [goes + (gone - goes) * share / 12 for share in range(13)]
    pen.polygon([(x(begins), foot), *((x(time), foot - high * on(sequence, move.name, time)) for time in sorted(times)), (x(gone), foot)])


def book(pen: Graphics):
    """All of it that stands still."""
    sequence = titles()
    listed = rows(sequence)
    place = {(move.name, move.start is None): row for row, move in enumerate(listed)}
    x = lambda time: AXIS + SECOND * time
    foot = lambda row: TOPS[row + 1] - (STEP - BAR) / 2
    tall = lambda row: BAR + TOPS[row + 1] - TOPS[row] - STEP
    for name, left in (("Move", NAMED), ("Placed by", WORDS)):
        words(pen, name, left, HEAD - 8, 10.5, ASH)
    for name, right in (("Starts", STARTS), ("Lasts", LONG)):
        words(pen, name, right, HEAD - 8, 10.5, ASH, align="right")

    stroked(pen, INK, 1)
    pen.line(0, HEAD, WIDE, HEAD)
    for frame in range(int(sequence.length * RATE) + 1):
        long = 8 if frame % RATE == 0 else 5 if frame % 12 == 0 else 3
        pen.line(x(frame / RATE), HEAD, x(frame / RATE), HEAD - long)
        if frame % RATE == 0:
            words(pen, frame // RATE, x(frame / RATE) + 3, HEAD - 11, 10, ASH)
            stroked(pen, RULE, 0.7)
            pen.line(x(frame / RATE), HEAD, x(frame / RATE), FOOT)
        stroked(pen, INK, 0.8)
    for top in TOPS:
        stroked(pen, RULE, 0.8)
        pen.line(0, top, WIDE, top)

    # The two labels are uprights through every row.
    for name, time in sequence.labels.items():
        stroked(pen, INK, 1)
        pen.line(x(time), 8, x(time), FOOT)
        filled(pen, INK)
        wide = 11 + 5.7 * len(name)
        pen.rect(x(time), 2, wide, 15)
        words(pen, name, x(time) + 5, 13, 10.5, "white", 700)

    # Two moments that are no label: what is held is the transport's, and the end is placed at a time.
    for name, time in (("hold", FREEZE), ("out", OUT)):
        stroked(pen, INK, 1)
        pen.line(x(time), 2, x(time), HEAD)
        pen.line(x(time), 2, x(time) + 7, 2)
        words(pen, name, x(time) + 5, 13, 10.5, INK, 700)

    for row, move in enumerate(listed):
        # Pale after a move: it has come, and is still there.
        if move.start is not None and move.lasts:
            leaves = next(last.begins for last in listed if last.start is None and last.name == move.name)
            stroked(pen, FAINT, 1.2)
            pen.line(x(move.ends), foot(row) - 1, x(leaves), foot(row) - 1)
        lane(pen, sequence, move, x, foot(row), tall(row), SECOND)

    # What each hangs on, drawn to where it starts.
    for row, move in enumerate(listed):
        how, which = move.hangs
        level, start = foot(row) - BAR / 2, x(move.begins)
        stroked(pen, INK, 0.9)
        if how == "label":
            from_label = x(sequence.labels[which])
            if start - from_label > 2:
                pen.stroke_dasharray([2.5, 2.5])
                pen.line(from_label, level, start - 2, level)
            continue
        if how == "time":
            continue
        # Of two moves of one thing it is the one that is under way when this starts.
        row_of = place[which, how == "on" and move.start is None]
        other, hung = listed[row_of], foot(row_of)
        if how == "with":
            pen.polygon([(x(other.begins), hung), (x(other.begins), level), (start - 5, level)], closed=False)
        elif how == "after":
            pen.line(start, hung, start, foot(row) - BAR - 1)
        else:
            come = hung - BAR * motion.tween(move.begins, 0, 1, other.lasts, other.begins, other.easing)
            pen.line(start, come, start, foot(row) - BAR - 1)
            pen.fill("white")
            pen.circle(start, come, 2.6)
            continue
        filled(pen, INK)
        if how == "with":
            pen.polygon([(start - 1, level), (start - 6, level - 3), (start - 6, level + 3)])
            pen.circle(x(other.begins), hung - 1, 2.2)
        else:
            pen.polygon([(start, foot(row) - BAR), (start - 3, foot(row) - BAR - 5), (start + 3, foot(row) - BAR - 5)])

    for row, move in enumerate(listed):
        level = TOPS[row] + 14
        leaving = move.start is None
        words(pen, f"{move.name} goes" if leaving else move.name, NAMED, level, 12, INK, 700)
        words(pen, move.said, WORDS, level - 0.5, 9.8, INK, face=kit.MONO)
        words(pen, f"{move.begins:.2f}", STARTS, level, 11, INK, align="right")
        lasts = move.lasts or stay(sequence, move.name)[2] - move.begins
        words(pen, f"{lasts:.2f}", LONG, level, 11, INK, align="right")
        if move.name == "title":
            count = len(title.title_letters()[1])
            says = f"{count} letters, the last goes first" if leaving else f"{count} letters of {LETTER_LASTS:g} s, cubic-out, over {LETTERS_SPREAD:g} s"
            words(pen, says, WORDS, level + 15, 10.5, ASH)

    # How many are on, and in black how many of them are moving.
    foot_of = FOOT + COUNTED
    count = [(frame / 60, is_on(sequence, frame / 60), is_moving(sequence, frame / 60)) for frame in range(int(sequence.length * 60) + 1)]
    most = max(there for _, there, _ in count)
    high = (COUNTED - 12) / most
    for at, color in ((1, PALE), (2, INK)):
        filled(pen, color)
        pen.polygon([(x(0), foot_of), *((x(one[0] + late), foot_of - high * one[at]) for one in count for late in (0, 1 / 60)), (x(count[-1][0]), foot_of)])
    stroked(pen, INK, 1)
    pen.line(0, foot_of, WIDE, foot_of)
    words(pen, "On the screen", NAMED, foot_of - 18, 12, INK, 700)
    words(pen, f"pale, {most} at the most", WORDS, foot_of - 18, 10.5, ASH)
    words(pen, "Moving", NAMED, foot_of - 4, 12, INK, 700)
    words(pen, f"black, {max(moving for *_, moving in count)} at the most", WORDS, foot_of - 4, 10.5, ASH)


EIGHT = {0.95: "the title rises", 1.55: "the line comes", 2.0: "four stations", 2.6: "the subtitle", 3.3: "credit 1", 4.5: "one blind, two names", 5.0: "held", 7.36: "all goes"}


def head(time):
    """The screen, the readings, the book and eight frames, all of one time that is run by a clock or held by a hand."""
    sequence = titles()
    listed = rows(sequence)
    at, mode, rests = signal(0.0), signal("runs"), signal(False)          # rests: it is run, and holds a frame by itself
    ran = [0.0]

    @use_frame
    def run(frame: Frame):
        if mode.peek() == "runs":
            ran[0] = ran[0] + frame.delta if frame.time else 0.0
            stands, held = transport(ran[0])
            at.set(stands)
            rests.set(held)

    def hold(to: float, how: str = "held"):
        mode.set(how)
        at.set(motion.clamp(to, 0, sequence.length))
        ran[0] = ran_to(at.peek())

    def key(event):
        if event.key == " ":
            mode.set("held" if mode() == "runs" else "runs")
        elif event.key in ("ArrowLeft", "ArrowRight"):
            hold((round(at() * RATE) + (1 if event.key == "ArrowRight" else -1)) / RATE)

    def dragged(holder, left: float, wide: float):
        """Takes hold of the time over a stretch of a picture, and has it go on from there once it is let go."""
        def to(event):
            across, down = holder().to_local(event.x, event.y)
            row = sum(top <= down for top in TOPS) - 1
            if left and across < left - 10 and event.pressed and not event.has_pointer_capture():
                if 0 <= row < len(listed):
                    hold(listed[row].begins)
            elif event.pressed:
                event.set_pointer_capture()
                hold(motion.clamp((across - left) / wide) * sequence.length, "in hand")
        return to

    def let_go(event):
        if mode() == "in hand":
            mode.set("runs")

    def playhead(pen: Graphics):
        x = AXIS + SECOND * at()
        stroked(pen, WARM, 1.6)
        pen.line(x, 20, x, FOOT + COUNTED + 4)
        filled(pen, WARM)
        pen.polygon([(x - 7, 16), (x + 7, 16), (x + 7, 24), (x, 32), (x - 7, 24)])

    screen = canvas(lambda pen: title.paint(pen, at()), width=WIDE, height=title.HIGH, background=kit.DARK.background, on_key_down=key)
    live = canvas(playhead, position="absolute", inset=0)
    screen.on_pointer_down = screen.on_pointer_move = dragged(lambda: screen, 0, WIDE)
    live.on_pointer_down = live.on_pointer_move = dragged(lambda: live, AXIS, WIDE - AXIS - 8)
    screen.on_pointer_up = live.on_pointer_up = let_go

    # The mark beside the rows is told which of them went last, and goes there by itself.
    last = computed(lambda: max((row for row, move in enumerate(listed) if move.begins <= at()), key=lambda row: listed[row].begins, default=0))
    mark = box(position="absolute", left=4, top=HEAD, width=12, height=STEP - 8, margin_top=4, background=WARM,
               translate_y=computed(lambda: TOPS[last()] - HEAD), transition="translate 300ms cubic-out")

    def coming() -> str:
        due = min((move for move in listed if move.begins > at()), key=lambda move: move.begins, default=None)
        return f"{due.name}{' goes' if due.start is None else ''}, in {due.begins - at():.2f} s" if due else "nothing"

    def gone() -> str:
        move = listed[last()]
        return f"{move.name}{' goes' if move.start is None else ''}" if move.begins <= at() else "nothing"

    def reading(name: str, said, wide: float):
        return box(text(name, font_size=11, color=ASH), text(computed(said), font_size=19, font_weight=700, letter_spacing="-0.01em", font_variant_numeric="tabular-nums"), width=wide, gap=1)

    frames = [box(canvas(lambda pen, time=time: small(pen, time), height=(WIDE - 7 * 12) / 8 * title.HIGH / WIDE, background=kit.DARK.background),
                  text(f"{time:.2f}  ", says, font_size=10.5, color=ASH, font_variant_numeric="tabular-nums"), gap=4) for time, says in EIGHT.items()]
    return (
        screen,
        row(reading("At", lambda: f"{at():.2f} s", 150), reading("Frame", lambda: f"{int(at() * RATE + 1e-6)}", 110), reading("Went last", gone, 216),
            reading("Standing by", coming, 330), reading("Transport", lambda: "holds" if mode() == "runs" and rests() else mode(), 130),
            text("Take hold of the playhead, or of the screen. Click a name to stand at its start. Space holds, an arrow is one frame. "
                 f"By itself it holds {FREEZE:g} for {HOLD:g} s, and the end as long.", classes="caption", flex_grow=1, flex_basis=0), align_items="flex-end"),
        box(canvas(book, position="absolute", inset=0), mark, live, position="relative", height=DEEP - 14),
        box(*frames, display="grid", grid_template_columns="repeat(8, 1fr)", column_gap=12),
    )


def small(pen: Graphics, time: float):
    pen.scale(pen.width / WIDE, pen.width / WIDE)
    title.paint(pen, time)
