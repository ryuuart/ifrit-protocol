"""How a skill comes by a picture of its own: two of the named and two pillars made step by step, and a tray of others."""

from sigil.elements import box, canvas
from sigil.signals import computed

from .metal import FRAMES, reach_of, struck
from .page import NOTE, Bench, cells, figure, say, within
from .pictures import ALL, PILLARS, picture, put, seen_of, toward_middle
from .tree import GREATER, MAIN, NAMED, PILLAR, SKILLS, SUBJECTS

ROOM = cells(0, 12, 1, 4)
HEADS = ("colour", "ground", "behind", "before", "struck")
ROW, DISC, LAST = 79, 27, 112  # from row to row, a picture being made, and the column of those that are struck


def of_their_own(play, visible, first):
    """What is made here: ``first``, another named skill of the build on another ground, the pillar it goes for, and the pillar
    nearest to that; and for the tray, more of either that are in view."""
    grounds = {SKILLS[first].picture[0]}
    named = [one for one in play.taken_at if SKILLS[one].kind == NAMED and SKILLS[one].picture[0] not in grounds] or \
        [one for one in play.taken_at if SKILLS[one].kind == NAMED and one != first]
    goal = play.aims[-1].goal
    ground = {one: PILLARS[SKILLS[one].name]["ground"] for one, skill in enumerate(SKILLS) if skill.kind == PILLAR}
    pillar = goal if goal in ground else min(ground)
    x, y = SKILLS[pillar].at
    other = min((one for one in ground if ground[one] != ground[pillar]), key=lambda one: (SKILLS[one].at[0] - x) ** 2 + (SKILLS[one].at[1] - y) ** 2)
    made = [first, named[0] if named else first, pillar, other]
    subjects, tray = set(), []
    for one in [*play.taken_at, *visible]:
        if SKILLS[one].kind == NAMED and one not in made and SKILLS[one].subject not in subjects:
            subjects.add(SKILLS[one].subject)
            tray.append(one)
    return made, tray


def causes(one):
    """The word that each step comes from: the subject, the first word, the last, the sign, and the whole name."""
    skill = SKILLS[one]
    title = SUBJECTS[skill.subject]["title"].lower()
    if skill.kind == PILLAR:
        own = PILLARS[skill.name]
        far = [thing[0] for thing in own["things"] if thing[5] != "near"]
        near = [thing[0] for thing in own["things"] if thing[5] == "near"]
        return title, own["ground"], ", ".join(far[:1]) or "nothing", ", ".join(near[:1]), skill.name
    first, *rest = skill.name.split()
    return title, first, rest[-1] if rest else first, skill.picture[1], skill.name


def picturing(number_of, showing, first, visible):
    colors, (width, height) = showing.colors, within(ROOM)
    made, tray = of_their_own(showing.play, visible, first)
    step = (width - LAST) / (len(HEADS) - 1)
    place_of = lambda at: (at + 0.5) * step if at < len(HEADS) - 1 else width - LAST / 2 + 6
    bench = Bench(width, height)
    for down, one in enumerate(made):
        skill, y = SKILLS[one], 24 + ROW * down + DISC + 1
        light, shown = toward_middle(skill.at), None if skill.kind == PILLAR else tuple(skill.picture)
        for at in range(1, ALL + 1):
            with bench.cold.state():
                bench.cold.translate((at - 0.5) * step, y)
                bench.cold.scale(DISC / (FRAMES[skill.kind][0] + 2))
                picture(bench.cold, skill.kind, skill.subject, skill.name, shown, light, True, at)
    across, foot = 11, 24 + ROW * len(made)
    for at, one in enumerate(tray[:across]):
        with bench.at((at + 0.5) * width / across, (foot + height) / 2 + 2, 30 / 2 / reach_of(NAMED)) as (cold, stands, dress, _):
            stands.draw(struck(NAMED, "raised"))
            cold.instances(struck(NAMED, "flat"), [(0, 0)], tint=[colors.reach])
            put(dress, seen_of(SKILLS[one], True), NAMED, [(0, 0)])
    stood = computed(lambda: tuple(showing.color_of(one, showing.now(), showing.way(), colors.iron) for one in made))

    def as_they_stand():
        """The last column: struck, at their true size to one another, each in the frame that it has on the screen just now."""
        last = Bench(LAST, ROW * len(made))
        for down, (one, color) in enumerate(zip(made, stood())):
            kind, awake = SKILLS[one].kind, color != colors.iron
            with last.at(LAST / 2 + 6, ROW * down + DISC + 1, 0.22) as (cold, stands, dress, _):
                stands.draw(struck(kind, "raised"))
                cold.instances(struck(kind, "flat"), [(0, 0)], tint=[color])
                if awake:
                    dress.instances(struck(kind, "flat"), [(0, 0)], tint=[color])
                put(dress if awake else cold, seen_of(SKILLS[one], awake), kind, [(0, 0)])
        return last.shown()

    scenes = {(skill.subject, tuple(skill.picture or [skill.name]), toward_middle(skill.at)) for skill in SKILLS[:len(MAIN)]
              if skill.kind in (NAMED, PILLAR)}
    many = sum(SKILLS[one].kind in (NAMED, PILLAR) for one in MAIN)

    def labels(pen):
        for at, head in enumerate(HEADS):
            say(pen, head, place_of(at), 14, colors.ash, NOTE, "center")
        for down, one in enumerate(made):
            for at, cause in enumerate(causes(one)):
                say(pen, cause, place_of(at), 24 + ROW * down + 2 * DISC + 16, colors.cream if at == ALL else colors.struck, NOTE, "center")

    return figure(number_of, "A picture of its own", "step by step, and what each is of", ROOM, colors,
                  box(position="absolute", inset=0, background=bench.shown()),
                  box(position="absolute", left=width - LAST, top=24, width=LAST, height=ROW * len(made), background=computed(as_they_stand)), canvas(labels, position="absolute", inset=0),
                  count=f"{many:,}, no two alike" if len(scenes) == many else f"{len(scenes):,} for {many:,}")
