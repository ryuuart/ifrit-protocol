"""A surveyor's yard: what a line of sight meets, who is told of a touch, and what is kept of it.

A point of the page is a line through the scene. The scene is asked what lies on it, the nearest first, and which way that
faces; the instrument asks the same from where it stands. A thing that is touched is told, then what holds it, out to the
page, and then what is behind it. What a touch changed is kept in a signal, in the thing itself, or not at all.

Point into the yard and what is there is ringed on its own face. A click plants a pole, or a target on a wall; a double
click takes it up. The head of the instrument is dragged round, and its telescope up and down. The wheel over the head is
its slow screw, which bears on the clamp: once that is down it turns the head by a minute of arc. The clamp, the hood of the
level and the red lever are clicked. While nobody is there a stand-in does all this by a script. The eight things of part 3
hear a pointer too.

EDIT THESE FIRST
  SCRIPT: the second, the place and what is done there, for as long as nobody points. The places are in `point_and_press/stage.py`.
  AGAIN: the seconds after which it begins anew.
  PEGS, WALLS, STEPS, STAFF, in `point_and_press/yard.py`: what stands where. The cut, the plan and the dead ground follow.
  RINGS, SPEED, in `point_and_press/survey.py`: how large a ring may be, and how fast the turntable goes.
  THINGS, in `point_and_press/touch.py`: what is touched. A thing is a name there and a few lines of thing().
"""

from point_and_press import kept, riding, sight, touch, wrong
from point_and_press.stage import Stage
from point_and_press.survey import Survey, name_of
from sigil import kit, sketch
from sigil.elements import Element, box, rule, text
from sigil.signals import computed, when

SCRIPT = [
    # The head is dragged round to the staff, by way of a place off the picture, clamped, and brought on by the slow screw. Then it does not turn.
    (0.0, "the low wall"), (0.5, "the head", "hold"), (1.2, "off the picture"), (2.2, "round to the staff", "let go"), (2.7, "the clamp", "clamp"),
    (3.2, "the head", "wheel"), (3.7, "the head", "hold"),
    # A target on the wall. The table is braked, and a pole is set on it.
    (4.8, "the wall", "click"), (5.9, "the brake", "brake"), (6.6, "the turntable", "click"), (7.7, "peg 1"), (9.0, "peg 1"),
    # Through the glass, and on: the table goes round again, with the pole.
    (10.0, "the glass"), (11.0, "the glass"), (12.2, "the brake", "brake"), (13.6, "the block"), (15.0, "the first pole", "double click"),
    (16.4, "the lid", "lid"), (17.2, "the clamp", "clamp"), (18.4, "peg 5"), (20.0, "a step"),
]
AGAIN = 22.0


@sketch(size=(1440, 6440), capture_at=8.4, fps=30)
def point_and_press() -> Element:
    survey = Survey()
    yard = Stage(survey, SCRIPT, AGAIN)
    cut, ground = sight.Cut(yard), sight.Ground(yard)
    glass, readings = sight.seen_through(yard, ground)
    trials = {name: touch.tried(name) for name in touch.THINGS}
    bench = touch.Bench(trials)

    @computed
    def is_there() -> bool:
        survey.met()
        return survey.seen() is not None

    def far() -> str:
        survey.met()
        seen = survey.seen()
        return f"{seen.distance:.2f}" if seen else ""

    def from_the_eye() -> str:
        """What the large figure is of. It goes by the hand, which goes through glass."""
        met, seen = survey.met(), survey.seen()
        what = "nothing" if seen is None else name_of(seen) if seen.body.key == "pegs" else f"the {name_of(seen).replace(',', ' in')}"
        return "from the eye" + (", through the glass," if met and met[0].body.key == "glass" else "") + f" to {what}"

    def on_the_line() -> list[tuple]:
        rows = []
        for index, met in enumerate(survey.met()[:6]):
            passed = met.body.key == "glass"
            rows.append((f"{index + 1}", name_of(met) + (", which lets the hand through" if passed else ""), f"{met.distance:.2f}", *(sight.number(part) for part in met.normal)))
        return rows

    def first_seen() -> int | None:
        return next((index for index, met in enumerate(survey.met()[:6]) if met.body.key != "glass"), None)

    def between_poles() -> str:
        if yard.length() is None:
            return "Two poles stretch a tape between them."
        whole, stops = yard.length()
        return f"The tape from the last pole but one to the last is {whole:.2f} m, " + (f"and the {stops} is in its way." if stops else "with nothing in its way.")

    return kit.stage(
        yard.element,
        kit.columns(
            box(box(when(is_there, lambda: kit.numeral(computed(far), "m"), fallback=lambda: text("nothing there", font_size=34, font_weight=700, color=kit.PALETTE.warm)),
                    height=140, justify_content="flex-end"),
                text(computed(lambda: f"{from_the_eye()}, and what it was in the last eight seconds"), classes="caption"), sight.last_seconds(yard), gap=10),
            kit.figure(kit.table(computed(on_the_line), heads=("", "all that is on the line, the nearest first", "m", "x", "y", "z"), left=[1], marked=computed(first_seen), min_rows=6,
                                 grid_template_columns="auto 1fr 44px 44px 44px 44px"), caption=computed(lambda: "x, y and z are the way each faces where it is met. " + between_poles())),
            kit.figure(kit.console(computed(survey.lines), visible=8, levels={"act": kit.PALETTE.foreground}, color=kit.PALETTE.ash, min_height=173), caption="What was done, and at the foot what the hand is over. A handler and the stand-in call the same few functions."),
            spans=(4, 5, 3)),
        kit.section("The line of sight", kit.well(cut.element(), padding=14, place="stretch"), cut.questions(), index=1,
                    note=computed(lambda: f"The yard cut through where the line lies, as {cut.count()} rays found it, straight down and straight up. A hollow in a side is met by neither.")),
        kit.section("From the instrument", kit.columns(
            kit.figure(ground.element(), caption="The same question from another place: scene.raycast(origin, direction), from the axis of the telescope to each place of the ground. What is hatched it does not see, "
                       "which a surveyor calls dead ground. It is asked for sixty places in every frame, so the shadow of the block goes round with the table. The circle is read from its nought, as a clock goes, to the sight."),
            box(box(glass, align_items="center"), readings, gap=12), spans=(7, 5)), index=2,
                    note="There are two eyes. What you see over a wall may be hidden from the telescope, and the other way about."),
        kit.section("Who hears", bench.element(), touch.crossing(bench),
                    text("A cell is read from left to right. The lines are the body, its group, the scene and the page, from the foot up, and a dot is a handler that was called. Red is the thing in front, black what is behind it. "
                         "A bar is where the event was ended. A ring is a call while the pointer is off the thing. The line under a drag says that the pointer is kept: from then on the front thing alone hears, "
                         "and what is behind it no more. The ring on each picture is where it was touched.", classes="caption"),
                    kit.columns(touch.three_times(), touch.two_answers(trials), touch.kept_peg(), spans=(4, 4, 4)), index=3,
                    note="Eight things by five touches. As the sheet opened a pointer did each, and what was called was written down."),
        kit.section("Three ways to keep an angle", kept.three_ways(), kept.three_trials(), kept.samples(), index=4, note="They look alike until one is held, a frame comes late, or a moment is asked for."),
        kit.section("What rides", riding.riding(), index=5, note="A corner keeps its numbers in the block while they change in the yard and on the page."),
        kit.section("What goes wrong", wrong.six(), index=6, note="Each beside the way that holds. The changed words are in red."),
        title="Point and press",
        subtitle="A place on the page is a line through the yard. What does it meet, who is told of the touch, and what is kept of it?",
        footer="A model; lengths are read as metres. The instrument is a little larger than life. Not shown: a pointer that changes its form over what can be taken hold of, which a sketch cannot say, and the stand-in's own "
               "coming and leaving, which are not events: it calls what the handlers call.",
        stylesheet=[kit.STYLESHEET, rule(".title", font_size=72)],
    )
