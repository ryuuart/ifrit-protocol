"""A dead man in a tiled room, held together by 24 sticks, and the paper that says how, corrected in red.

In the year 2000 a game let its dead fall by themselves. Its method was printed the year after and is a few lines long: a body is
particles that keep no velocity, only where they were a step before, and sticks between them that are put right one after
another, over and over. What is seen here is what was on the desk of whoever tried it: the game, with its lines of ``debug``
switched on, and the paper beside it.

Each side is made as it was. The game sends few triangles with a small picture on each, lit by one lamp; a leaf is a picture on a
rectangle, cut out; its console writes in letters of five dots by seven. The room is the paper's own cube, a thousand units to a
side, and a tile is a hundred of them. The man is worked out from his sixteen particles anew in every frame, which way each part
points and faces, since there is nothing else of him. The paper is a sheet of A4 off a laser printer, in Arial, Times and Courier.
What is in ballpoint is the reader's, in the marks that proofs are corrected by: struck through where it is wrong, and in the
margin what is to be there, with a stroke after it. Two signs of the paper's code are the wrong way round, so that a stick
pushes when it should pull; the sum that shows it is drawn under that.

He stands, is shot in the shoulder, falls, is thrown by a bomb over the bump in the floor, comes to lie, and is dragged off by a
hand. A stick is as green or as red as it is out of length. The pale tubes are the cylinders that the world is told of; the red
dots between the knees are a stick that holds only when they come too near; a ring with a stroke is something touched, and
which way is out. What the bomb, the towel and the plants are there to show stands beside them, and where the hand is held in the
ridge, which no round can put right, that is said too. The dots behind him are where he was at each step, so that how far apart
they lie is all there is to see of how fast he went. The plants and the towel are the same method, gone through once a step instead
of four times.

Under that one step is opened: where he was, where he is, where he would go, and what each of four rounds makes of it, with a bar
for each stick. The line at the foot is every step of the eleven seconds, as high as the worst stick was out in it; what is dim is
of the time before.

EDIT THESE FIRST, in ``hitman_verlet/run.py``. ``BLAST`` is how strong the bomb is and ``SITE`` where it lies, under the floor so
that it throws upward. ``iterations=4`` in ``corpse`` is how many rounds he is given: with 1 he is rubber, and with 10 stiff. ``HIT``,
``BOMB``, ``DRAG`` and ``LET_GO`` are when things are done to him, and ``TARGET`` where he is dragged. ``DRAG``, ``GRAVITY`` and
``FRICTION`` in ``solver.py`` are the world's. Here, ``EYE`` and ``TOWARD`` are the camera, and ``WRITING`` how long the reader
takes over the corrections.
"""

from math import radians

from hitman_verlet import debug, lettering, opened, room, sheet
from hitman_verlet.run import STEP, Run
from sigil import Frame, sketch, use_frame
from sigil.elements import box, canvas
from sigil.signals import signal
from sigil.world import camera, model, scene

WIDTH, HEIGHT = 1920, 1200
GAME = (1072, 804)                                           # four to three, as a screen was
EYE, TOWARD = (500, 500, 2060), (500, 360, 500)              # in units of the room
OPENS = 37                                                   # how much is seen from top to bottom, in degrees
BEGINS, WRITING = 0.6, 11.0                                  # when the pen is put to the paper, and for how long, in seconds
DARK = "#0b0c0e"


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=13.88)
def hitman_verlet():
    run = Run()
    steps, written, flash = signal(0), signal(0.0), signal(0.0)

    skins = [model(mesh, material=worn) for mesh, worn in zip(room.dressed(run.corpse.now), room.wardrobe())]
    towel = model(room.hung(run.cloth), material=room.towel())
    leaf = room.leaf()
    plants = [model(room.leaves(plant, number), material=leaf) for number, plant in enumerate(run.plants)]

    @use_frame(time_step=STEP)
    def step(frame: Frame):
        run.step()

    @use_frame
    def show(frame: Frame):
        for skin, mesh in zip(skins, room.dressed(run.corpse.now)):
            skin.mesh = mesh
        towel.mesh = room.hung(run.cloth)
        for number, (plant, body) in enumerate(zip(plants, run.plants)):
            plant.mesh = room.leaves(body, number)
        flash.set(60_000 * run.flash**2)
        written.set(min(max((run.steps * STEP - BEGINS) / WRITING, 0.0), 1.0))
        steps.set(run.steps)

    def live(draw):
        """The function of a canvas that is drawn again after every step."""
        def drawn(pen):
            steps()
            draw(pen)
        return drawn

    def laid(left, top, size):
        return dict(position="absolute", left=left, top=top, width=size[0], height=size[1])

    eye = debug.Eye(EYE, TOWARD, radians(OPENS), GAME)
    seen = camera(room.metres(EYE), room.metres(TOWARD), fov=eye.height)
    game = box(
        scene(room.room(), *room.lights(flash), *skins, towel, *plants, seen, ambient_intensity=300, tonemap="aces", background=DARK,
              **laid(0, 0, GAME)),
        canvas(live(debug.overlay(run, eye)), **laid(0, 0, GAME)),
        overflow="hidden", **laid(0, 0, GAME))
    strip = (GAME[0], HEIGHT - GAME[1])

    page, printed = sheet.printed()
    a4 = (sheet.WIDE, sheet.HIGH)
    left, top = 1090, 27
    paper = [box(background=tint, border="1px solid #55534e", **laid(left + 3 * under, top + 2 * under, a4))
             for under, tint in ((2, "#c9c7c1"), (1, "#d9d7d1"))]
    paper.append(box(
        canvas(printed, **laid(0, 0, a4)), canvas(live(sheet.live(run)), **laid(0, 0, a4)),
        canvas(sheet.corrected(page).drawing(written, lettering.INK), **laid(0, 0, a4)),
        background=sheet.PAPER, **laid(left, top, a4)))

    steps_opened = canvas(live(opened.opened(run, *strip)), **laid(0, GAME[1], strip))
    return box(game, steps_opened, *paper, background=DARK, position="relative")
