"""A fight in a voxel valley with the game's status display over it, after the open-source game Veloren.

THE GAME'S LANGUAGE. There is one unit, a block, and everything in the world is blocks: a hill is a stack of terraces,
a tree is discs of leaves round a trunk, and a figure is blocks an eleventh as wide. A block has one colour, a shade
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
same blocks seen from above, and the name over the troll is put where the camera has its head.

The fight is one function of the time. Three blows in nine seconds take the hero's health, a flask gives it back; his
own blows wear the troll down until it heals itself, as trolls do. Every figure and bar reads that one clock. Now and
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

from math import atan2, cos, exp, floor, hypot, pi, sin, tau

import numpy as np

from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box
from sigil.signals import computed, signal
from sigil.world import camera, directional_light, group, point_light, scene
from world_hud.amounts import eased
from world_hud.blocks import LINEAR
from world_hud.chart import minimap
from world_hud.country import Country
from world_hud.display import FOE_HEALTH, HEIGHT, MOST_HEALTH, WIDTH, nameplate, rulers, status, told
from world_hud.fight import BLOWS, FIGHT, STRIKE, STRIKES, after, swung
from world_hud.figures import chips, figure, trail
from world_hud.land import EYE, HEADING, HERO, SUN, SWAY, TOWARD, TROLL, Land, chunks, far_land, meadow
from world_hud.pixels import reading
from world_hud.sky import sky

VIEW = "46deg"
ARRIVED, SURVEY = 3.2, (11.5, 16.5)


@sketch(size=(WIDTH, HEIGHT), capture_at=5.12, pixel_ratio=2, tags=("Interfaces/Game",))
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

    facing = atan2(TROLL[0] - HERO[0], HERO[1] - TROLL[1])
    hero, limbs = figure("hero", position=standing(HERO), rotation=(0, -facing, 0))
    troll, bulk = figure("troll", position=standing(TROLL), rotation=(0, -facing, 0))
    healing = point_light((HERO[0] + 0.8, standing(HERO)[1] + 1.6, HERO[1] + 0.8), color="#7dff8a", intensity=0.0, range=12)
    sparks, spark = chips(["#5f8a86", "#a3b592", "#ffe08a"], 3)
    clods, clod = chips(["#c9aa6e", "#4b8a2b", "#8a6a44"], 8, 6.5)
    motes, mote = chips(["#7dff8a", "#d8ffd0"], 5, 2.2, fall=-3.0)
    blade = trail()
    view = camera(EYE, TOWARD, fov=VIEW, near=0.4)
    stage = scene(far_land(country, land), *bodies, grass, hero, troll, sparks, clods, motes, blade, healing, view,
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

    @use_frame
    def go_on(frame: Frame):
        now = frame.time
        # The chunks come up out of the smooth land, nearest first, and are drawn again in rectangles in the same order.
        begun = [0.15 + (ARRIVED - 0.6) * index / len(made) for index in range(len(made))]
        if not all(shown) or bodies[-1].position.y < 0:
            for index, body in enumerate(bodies):
                share = (now - begun[index]) / 0.45
                body.visible = shown[index] = share > 0
                body.position.y = -9 * (1 - float(np.clip(share, 0, 1))) ** 3
            arrived.set(max((away for (_, away), there in zip(made, shown) if there), default=0.0))
        grass.visible = now > begun[min(3, len(begun) - 1)] + 0.4 and not surveying()
        since = now % (2 * FIGHT) - SURVEY[0]
        for index, (both, _) in enumerate(made):
            wanted = 1.4 * index / len(made) <= since < SURVEY[1] - SURVEY[0] - 1.4 + 1.4 * index / len(made)
            if wanted != lined[index]:
                lined[index] = wanted
                for body, textures in both:
                    body.material.color_texture = textures[wanted]

        # The eye goes a few steps round the hero.
        turn, reach = turned() - HEADING, (EYE[0] - HERO[0], EYE[2] - HERO[1])
        x, z = (reach[0] * cos(turn) - reach[1] * sin(turn), reach[0] * sin(turn) + reach[1] * cos(turn))
        view.position = (HERO[0] + x, EYE[1], HERO[1] + z)
        ahead = hypot(TOWARD[0] - EYE[0], TOWARD[2] - EYE[2])
        view.target = (HERO[0] + x + ahead * sin(turned()), TOWARD[1], HERO[1] + z - ahead * cos(turned()))

        # The hero.
        breath = sin(2.6 * now)
        since, until = now % STRIKE, STRIKE - now % STRIKE
        swing = swung(since, until, -0.35, 1.0)
        hit_since, hit_until = after(now, BLOWS, FIGHT)
        flinch = exp(-6 * hit_since) if now > BLOWS[0] else 0
        limbs["body"].position.y = (14 + 0.35 * breath) / 11
        limbs["head"].position.y = (15 + 0.5 * breath) / 11
        limbs["head"].rotation.x = 0.25 * flinch
        limbs["cape"].rotation.x = -0.12 - 0.10 * sin(2.1 * now + 1) - 0.25 * flinch
        # The blade is held up at his right, drawn back over the shoulder, and comes round and down to his left.
        limbs["right hand"].rotation = (0.10 - 1.35 * swing, 0, -0.40 + 1.55 * swing)
        limbs["right hand"].position = (0.64 - 0.45 * max(swing, 0), 0.95 + 0.15 * abs(swing), -0.10 - 0.55 * max(swing, 0))
        limbs["left hand"].rotation.x = 0.5 + 0.15 * breath - 0.6 * swing
        limbs["body"].rotation.y = 0.45 * swing
        limbs["left foot"].rotation.x, limbs["right foot"].rotation.x = -0.32, 0.34

        lunge = 1.9 * max(0, swing)
        ground = standing(HERO)[1]
        hero.position = (HERO[0] + lunge * sin(facing), ground, HERO[1] - lunge * cos(facing))
        blade.visible = now > STRIKE and since < 0.16
        blade.position, blade.rotation = (hero.position.x, ground + 1.2, hero.position.z), (0, -facing, 0)

        # The troll.
        blow = swung(hit_since if now > BLOWS[0] else 9, hit_until, -1.0, 0.75, wind=0.55, blow=0.14, rest=0.6)
        heave = sin(1.7 * now)
        jolt = exp(-7 * since) if now > STRIKE else 0
        troll.rotation.x = -0.10 * jolt
        step = 0.9 * max(0, blow)
        troll.position = (TROLL[0] - step * sin(facing), standing(TROLL)[1], TROLL[1] + step * cos(facing))
        # The club goes up over its head, and down on the ground beside the hero.
        bulk["club arm"].rotation = (2.5 * blow - 2.2 * max(0, blow) + 0.05 * heave, -0.35 * max(0, blow), 0.10)
        bulk["free arm"].rotation = (0.10 * heave - 0.35 * blow, 0, -0.10)
        bulk["head"].rotation = (0.04 * heave - 0.25 * jolt, 0.16 * sin(0.7 * now), 0)
        bulk["body"].scale = (1 + 0.012 * heave, 1 + 0.02 * heave, 1 + 0.02 * heave)
        spark((TROLL[0] - 1.6 * sin(facing), ground + 1.7, TROLL[1] + 1.6 * cos(facing)), since if now > STRIKE else -1)
        clod((HERO[0] + 0.6, ground + 0.2, HERO[1] - 0.9), hit_since if now > BLOWS[0] else -1)
        flask = now % FIGHT - 3
        mote((HERO[0], ground + 1.0, HERO[1]), flask)
        healing.intensity = 9 * sin(pi * flask / 0.9) if 0 < flask < 0.9 else 0

        # What stands over their heads stands where the picture has them.
        head_x, head_y, _ = stage.project((troll.position.x, troll.position.y + 6.6, troll.position.z))
        over_foe.translate_x, over_foe.translate_y = round(head_x - 110), round(max(head_y - 52, 96))
        struck.translate_x, struck.translate_y = round(head_x + 58), round(head_y + 40 - 38 * eased(since / 0.9))
        struck.opacity = float(1 - eased((since - 0.7) / 0.35))
        body_x, body_y, _ = stage.project((hero.position.x, hero.position.y + 2.2, hero.position.z))
        suffered.translate_x, suffered.translate_y = round(body_x - 120), round(body_y + 10 - 50 * eased(hit_since / 0.9))
        suffered.opacity = float(1 - eased((hit_since - 0.7) / 0.35)) if now > BLOWS[0] else 0

    return box(stage, chart, over_foe, struck, suffered, *status(time), survey, background=sky(turned), image_rendering="pixelated")
