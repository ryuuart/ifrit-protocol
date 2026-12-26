"""A fight in a voxel valley with the game's status display over it, after the open-source game Veloren.

THE GAME'S LANGUAGE. There is one unit, a block, and everything in the world is blocks: a hill is a stack of terraces,
a tree is discs of leaves round a trunk, and a figure is made of smaller ones. A block has one colour, a shade
lighter or darker than its neighbour's, and gets its form from light alone, warm where the low sun reaches, teal where
only the sky does, dark in the corners where blocks meet. Past the last block that is loaded the land goes on as a
smooth sheet, paler the farther off. The display speaks another language on purpose: flat pixels, near-black glass with
a hairline of slate, one plain face for what is read and one broken face for the name of a place, each letter over a hard
black shadow, since what lies under it may be snow or forest. A colour there always means something: green is health,
blue energy, magenta poise, violet experience, and a thing found has the colour of its worth.

HOW IT IS MADE. The country is one height to a chunk of 32 by 32 blocks. The rock is lifted, most at the sides, and
rain runs from each chunk to the steepest of the eight round it and cuts deeper the more has gathered, some hundreds of
times over, until ridges and a branching river are left. Near the hero the heights are read between and rounded to
whole blocks. Of each chunk only the faces that are bare are kept, those side by side in one plane are joined into one
rectangle, and the colours go into a texture of a few texels to the block. The chunks arrive nearest first. The map is the
same blocks seen from above, turned with its compass rose so that the way the hero looks is up, and the name over the troll
is put where the camera has its head.

The fight is one function of the time. Three blows in nine seconds take the hero's health, a flask gives it back; his
own blows wear the troll down until it heals itself, as trolls do. Every figure and bar reads that one clock. The
sheet of light behind a blow is where the blade has been, asked of the hero's own hand at each moment of it. Now and
then the display that developers use comes on: the chunks show their rectangles, the map the whole country with its
rivers, and rulers how the bars are set out from the middle of the screen.

The folder beside this file holds a subject to a file; `figures.json` there has the hero and the troll as boxes of voxels,
part by part, and `hand.json` the two faces and the icons as pixels.

EDIT THESE FIRST
  SEED, STAND, STEEP in `country.py`: which country, how many chunks from its north edge the hero is, how high it is lifted.
  EYE, TOWARD, SUN in `land.py`: where the view is from and what it looks at, in blocks from the river, and which way the
    light goes. HAZE in `blocks.py` is the colour of the air at a distance.
  SLOTS, BUFFS, LOOT in `display.py`: what is in the belt, what the hero is under and what he picked up.
  BLOWS, STRIKE in `fight.py`: when the troll strikes in a round of the fight, and the seconds between the hero's blows.
  ARRIVED, SURVEY here: how long the chunks take to come, and when in every 18 seconds the developers' display is on.
"""

from math import atan2, cos, floor, hypot, pi, sin, tau

from sigil import Frame, on_mount, sketch, use_frame, use_time
from sigil.elements import box
from sigil.motion import clamp, smoothstep
from sigil.signals import computed, signal
from sigil.world import camera, directional_light, group, point_light, scene
from world_hud.blocks import LINEAR
from world_hud.chart import minimap
from world_hud.country import Country
from world_hud.display import FOE_HEALTH, HEIGHT, MOST_HEALTH, WIDTH, nameplate, rulers, status, told
from world_hud.fight import BLOWS, FIGHT, STRIKE, STRIKES, after
from world_hud.figures import chips, hero, trail, troll
from world_hud.land import EYE, HEADING, HERO, SUN, SWAY, TOWARD, TROLL, Land, chunks, far_land, meadow
from world_hud.pixels import reading
from world_hud.sky import sky

VIEW = "46deg"
ARRIVED, SURVEY = 3.2, (11.5, 16.5)


@sketch(size=(WIDTH, HEIGHT), capture_at=5.04, pixel_ratio=2, tags=("Interfaces/Game",))
def world_hud():
    time = use_time()
    country = Country()
    land = Land(country)
    made, faces, rectangles = chunks(land)
    arrived, surveying = signal(0.0), computed(lambda: SURVEY[0] <= time() % (2 * FIGHT) < SURVEY[1])
    turned = computed(lambda: HEADING + SWAY * sin(tau * time() / 31))

    bodies = [group(*(body for body, _ in both), visible=False) for both, _ in made]
    grass = meadow(land)

    def standing(place):
        return place[0], float(land.height[floor(place[0]) - land.west, floor(place[1]) - land.north]), place[1]

    facing, ground = atan2(TROLL[0] - HERO[0], HERO[1] - TROLL[1]), standing(HERO)[1]
    fighter, hand, fight = hero(standing(HERO), facing)
    foe, answer = troll(standing(TROLL), facing)
    healing = point_light((HERO[0] + 0.8, ground + 1.6, HERO[1] + 0.8), color="#7dff8a", intensity=0.0, range=12)
    sparks, spark = chips(["#5f8a86", "#a3b592", "#ffe08a"], 3)
    clods, clod = chips(["#c9aa6e", "#4b8a2b", "#8a6a44"], 8, 6.5)
    motes, mote = chips(["#7dff8a", "#d8ffd0"], 5, 2.2, fall=-3.0)
    sheet, sweep, show = trail(fight, hand)
    view = camera(EYE, TOWARD, fov=VIEW, near=0.4)
    stage = scene(far_land(country, land), *bodies, grass, fighter, foe, sparks, clods, motes, sheet, healing, view,
                  directional_light(SUN, color="#ffd3a0", intensity=5.6, shadows=True),
                  ambient_intensity=1.45, ambient_color="#9cc0e6", ambient_ground_color="#5c5548",
                  exposure=1 / LINEAR, tonemap="none", position="absolute", inset=0)

    # The display.
    struck = reading(lambda: str(round(0.154 * FOE_HEALTH)) if time() > STRIKE and time() / STRIKE % STRIKES >= 1 else "", 0, 0, 80, "#ffd23c", scale=2)
    suffered = reading(lambda: f"-{round(0.14 * MOST_HEALTH)}", 0, 0, 80, "#ff5a4e", scale=2)
    over_foe, chart = nameplate(time), minimap(country, land, arrived, surveying, turned)
    survey = box(rulers().element(0, 0), told(made, faces, rectangles, land).element(28, 130), position="absolute", inset=0,
                 opacity=computed(lambda: 1 if surveying() else 0))

    shown = [False] * len(made)
    lined = [False] * len(made)

    @on_mount
    def swept():
        sweep()
        fight(time())

    @use_frame
    def load(frame: Frame):
        """The chunks come up out of the smooth land, nearest first, and are drawn again in rectangles in the same order."""
        begun = [0.15 + (ARRIVED - 0.6) * index / len(made) for index in range(len(made))]
        if not all(shown) or bodies[-1].position.y < 0:
            for index, body in enumerate(bodies):
                share = (frame.time - begun[index]) / 0.45
                body.visible = shown[index] = share > 0
                body.position.y = -9 * (1 - clamp(share)) ** 3
            arrived.set(max((away for (_, away), there in zip(made, shown) if there), default=0.0))
        grass.visible = frame.time > begun[min(3, len(begun) - 1)] + 0.4 and not surveying()
        into_survey = frame.time % (2 * FIGHT) - SURVEY[0]
        for index, (both, _) in enumerate(made):
            wanted = 1.4 * index / len(made) <= into_survey < SURVEY[1] - SURVEY[0] - 1.4 + 1.4 * index / len(made)
            if wanted != lined[index]:
                lined[index] = wanted
                for body, textures in both:
                    body.material.color_texture = textures[wanted]

    @use_frame
    def look(frame: Frame):
        """The eye goes a few steps round the hero."""
        turn, reach = turned() - HEADING, (EYE[0] - HERO[0], EYE[2] - HERO[1])
        x, z = (reach[0] * cos(turn) - reach[1] * sin(turn), reach[0] * sin(turn) + reach[1] * cos(turn))
        ahead = hypot(TOWARD[0] - EYE[0], TOWARD[2] - EYE[2])
        view.position = (HERO[0] + x, EYE[1], HERO[1] + z)
        view.target = (HERO[0] + x + ahead * sin(turned()), TOWARD[1], HERO[1] + z - ahead * cos(turned()))

    @use_frame
    def go_on(frame: Frame):
        """The fight at this moment: the two of them, what flies from a blow, and what is said over their heads."""
        now = frame.time
        fight(now), answer(now), show(now)
        since_strike = now % STRIKE if now > STRIKE else -1
        since_blow = after(now, BLOWS, FIGHT)[0] if now > BLOWS[0] else -1
        since_flask = now % FIGHT - 3
        spark((TROLL[0] - 1.6 * sin(facing), ground + 1.7, TROLL[1] + 1.6 * cos(facing)), since_strike)
        clod((HERO[0] + 0.6, ground + 0.2, HERO[1] - 0.9), since_blow)
        mote((HERO[0], ground + 1.0, HERO[1]), since_flask)
        healing.intensity = 9 * sin(pi * since_flask / 0.9) if 0 < since_flask < 0.9 else 0

        # What stands over their heads stands where the picture has them.
        head_x, head_y, _ = stage.project(foe.to_global((0, 6.6, 0)))
        over_foe.translate_x, over_foe.translate_y = round(head_x - 110), round(max(head_y - 54, 96))
        body_x, body_y, _ = stage.project(fighter.to_global((0, 2.2, 0)))
        for number, since, x, y, rise in ((struck, since_strike, head_x + 58, head_y + 40, 38), (suffered, since_blow, body_x - 120, body_y + 10, 50)):
            number.translate_x, number.translate_y = round(x), round(y - rise * smoothstep(0, 0.9, since))
            number.opacity = 1 - smoothstep(0.7, 1.05, since) if since >= 0 else 0

    return box(stage, chart, over_foe, struck, suffered, *status(time), survey, background=sky(turned), image_rendering="pixelated")
