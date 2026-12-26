"""Those at the rails, from the fourth floor down. One of them walks, round and round the well.

They are the bodies that were tailored for the section of the same library, seen here from straight over them, so what is made
anew is what shows from there: hair as it is combed, the seam down the back of a coat and the folds that pull at its shoulders,
and arms, for the rail is low, and to lean on it is to have a forearm or a hand on it.
"""

from collections import namedtuple
from functools import cache
from math import atan2, cos, pi, radians, sin, tau

import numpy as np
from borges_library.bodies import DOES, STANDS, bent, body, hand_of, tube, turned, walking
from borges_library.heads import covered, shell, toward

from sigil.signals import computed
from sigil.world import group, material, model

from .sight import level
from .storey import RAIL
from .surface import faced, finer, folded, net

STUFFS = {"skin": ("#64493a", 0.8), "throat": ("#4a372a", 0.8), "hair": ("#1f1812", 0.55), "grey": ("#55524a", 0.8), "cloth": ("#23221f", 1), "shoe": ("#14110e", 0.5),
          "felt": ("#2f302c", 1), "leaf": ("#8f876e", 1), "calf": ("#5a4029", 0.6)}
COATS = {"dust": "#5f5b4f", "pale": "#7d7869", "slate": "#364046", "umber": "#41372d", "brown": "#372f27"}

#: An arm that has something to do: where the elbow and the wrist are, the way the palm is turned and how far the hand is shut.
Arm = namedtuple("Arm", "elbow wrist palm shut")

#: What people do at a rail that comes to their knees. ``rail`` is how far before him it is, and an arm that is given lies on it
#: or holds it; the others are where the pose has them.
AT_RAIL = {
    # On his knees, both forearms laid along the rail, one over the other.
    "rests": dict(rail=0.30, hip=(0, 0.49, -0.10), lean=0.62, nod=0.62, look=-0.15, left_foot=(-0.10, 0.03, -0.50), right_foot=(0.11, 0.03, -0.47), skirt=0.30, heels=(0.06, 0.06),
                  arms=(Arm((-0.30, 0.475, 0.27), (-0.055, 0.485, 0.33), (0, -1, 0.2), 0.25), Arm((0.31, 0.475, 0.27), (0.075, 0.520, 0.335), (0, -1, 0.1), 0.35))),
    # On his feet and bent double, a hand on the rail at either side, to see what is straight under him.
    "stoops": dict(rail=0.375, hip=(0, 0.84, -0.20), lean=1.12, nod=0.10, look=0.1, left_foot=(-0.13, 0, -0.10), right_foot=(0.13, 0, -0.28), skirt=0.40,
                   arms=(Arm((-0.44, 0.70, 0.22), (-0.36, 0.475, 0.355), (0, -1, 0.3), 1.5), Arm((0.45, 0.71, 0.22), (0.38, 0.475, 0.355), (0, -1, 0.3), 1.5))),
    # On one knee, a hand on the rail, and the other over it with a leaf that he is about to let go.
    "lets go": dict(rail=0.325, hip=(0, 0.52, -0.10), lean=0.50, aside=-0.10, nod=0.55, look=0.25, left_foot=(-0.13, 0.03, -0.50), right_foot=(0.17, 0.0, 0.22), skirt=0.26, heels=(0.06, 0), leaf=1.0,
                    arms=(Arm((-0.36, 0.62, 0.17), (-0.27, 0.475, 0.30), (0, -1, 0.3), 1.5), Arm((0.26, 0.66, 0.36), (0.18, 0.62, 0.59), (-0.3, -1, 0), 0.7))),
    # Sideways to it on the boards, an elbow on the rail and his head on that hand.
    "listens": dict(rail=0.30, hip=(-0.04, 0.13, -0.05), lean=0.40, aside=-0.12, nod=0.20, look=0.5, left_foot=(-0.24, 0, 0.18), right_foot=(0.20, 0, -0.42), skirt=0.12,
                    arms=(Arm((-0.33, 0.30, 0.08), (-0.20, 0.13, 0.20), (0, -1, 0), 0.4), Arm((0.20, 0.475, 0.30), (0.115, 0.655, 0.225), (-0.8, 0.2, -0.6), 0.8))),
}


def ridged(places, high, closed=False):
    """A surface with something standing out of it."""
    return places + faced(places, closed) * high[..., None]


def sleeve(shoulder, elbow, wrist):
    """A sleeve as it lies on an arm that is bent: small folds pressed together within the elbow, long ones pulled from the shoulder to
    it, and slack over the cuff."""
    upper, fore = elbow - shoulder, wrist - elbow
    root = shoulder - upper / np.linalg.norm(upper) * 0.045
    places = tube([root, root + upper * 0.02, shoulder + upper * 0.12, shoulder + upper * 0.55, elbow, elbow + fore * 0.45, wrist - fore * 0.04, wrist], [0.012, 0.050, 0.067, 0.060, 0.054, 0.048, 0.044, 0.036], 24)
    places = finer(places, 2)
    rows, columns = places.shape[:2]
    along, around = np.linspace(0, 1, rows)[:, None], np.linspace(0, tau, columns)[None, :]
    inward = upper / np.linalg.norm(upper) - fore / np.linalg.norm(fore)
    within = np.clip(np.einsum("ijk,k->ij", faced(places, True), -inward) / max(np.linalg.norm(inward), 0.2), 0, 1)
    pressed, more, _ = folded(17 * along + 0.35 * np.sin(2 * around) + 64, 3)
    pulled, other, _ = folded(5 * around / tau + 1.6 * along + 64, 5)
    slack, third, _ = folded(24 * along + 0.5 * np.sin(around + 1) + 64, 9)
    high = 0.016 * pressed * (0.4 + more) * (0.25 + 0.75 * within) * np.exp(-((along - 0.52) / 0.13)**2) + 0.010 * pulled * other * np.exp(-((along - 0.28) / 0.22)**2)
    return ridged(places, high + 0.008 * slack * third * np.exp(-((along - 0.90) / 0.09)**2), True)


def cut(coat):
    """A coat with what a tailor and a pull have put into its back: the seam down the middle, and folds that run from the seam to where
    the arms take the cloth forward, and across the small of a back that is bent."""
    places = finer(coat, 3)
    rows, columns = places.shape[:2]
    up, around = np.linspace(0, 1, rows)[:, None], np.linspace(0, tau, columns)[None, :]
    back = np.clip(-np.cos(around), 0, 1)
    side = np.abs(np.abs(around - pi) - 0.75)
    pulled, more, _ = folded(8 * up + 1.5 * np.abs(around - pi) + 64, 11)
    across, other, _ = folded(13 * up + 0.5 * np.sin(3 * around) + 64, 12)
    hang, third, _ = folded(9 * around / tau + 0.4 * np.sin(5 * up) + 64, 13)
    high = 0.020 * pulled * (0.3 + more) * np.exp(-(side / 0.45)**2) * np.exp(-((up - 0.80) / 0.13)**2) + 0.012 * across * other * back * np.exp(-((up - 0.58) / 0.08)**2) + 0.014 * hang * third * np.clip(1 - up / 0.5, 0, 1)
    seam = np.exp(-((around - pi) / 0.045)**2) * (up < 0.965)
    return ridged(places, high - 0.012 * seam, True)


def combed(kind):
    """Hair in a few masses, each lying over the next the way it is combed, and where it is parted the skin shows; and how far each
    place of it is within the line where hair stops."""
    down, around = np.meshgrid(np.linspace(0.004, pi - 0.12, 46), np.linspace(0, tau, 97), indexing="ij")
    way = toward(around, np.cos(down))
    x, y, z = np.moveaxis(way, -1, 0)
    if kind == "parted":                                     # to either side from a line over one brow
        off = x - 0.36
        lock, more, _ = folded(5.5 * z + 0.9 * np.abs(off) + 0.25 * np.sin(7 * x) + 64, 21)
        high = 0.006 + 0.011 * lock * (0.5 + more) * np.clip(np.abs(off) * 5, 0, 1) - 0.014 * np.exp(-(off / 0.05)**2) * (z > -0.45) * (y > 0.2)
    elif kind == "grey":                                     # straight back
        lock, more, _ = folded(5.5 * x + 0.5 * np.sin(3 * z + 2 * x) + 64, 22)
        high = 0.004 + 0.006 * lock * (0.3 + more)
    else:                                                    # short, round the crown of the head, where it turns
        far, turn = np.hypot(x, z + 0.42), np.arctan2(x, z + 0.42)
        lock, more, _ = folded(9 * turn / tau + 1.5 * far + 64, 23)
        high = 0.002 + 0.010 * lock * (0.4 + more) * np.clip(far * 3, 0, 1) - 0.008 * np.exp(-(far / 0.12)**2)
    return shell(way) + way / np.linalg.norm(way / (0.074, 0.118, 0.095), axis=-1, keepdims=True) / (0.074, 0.118, 0.095) * high[..., None], covered(kind, way)


def hair_on(part, dress):
    """The hair of a body, put where the body has its own: the one is brought onto the other as they are both of one head."""
    own = np.asarray(part.net, float)
    down, around = np.meshgrid(np.linspace(0.004, pi - 0.12, own.shape[0]), np.linspace(0, tau, own.shape[1]), indexing="ij")
    plain = shell(toward(around, np.cos(down)), 1.10 if dress.hair == "grey" else 1.06).reshape(-1, 3)
    moved, *_ = np.linalg.lstsq(np.column_stack([plain, np.ones(len(plain))]), own.reshape(-1, 3), rcond=None)
    made, kept = combed(dress.hair)
    return made @ moved[:3] + moved[3], kept


def arms_of(pose, dress):
    """Sleeves and hands. What an arm that is told nothing does is what the pose says of its hand."""
    hip = np.asarray(pose["hip"], float)
    made = []
    for side, name, told in ((-1, "left", 0), (1, "right", 1)):
        shoulder = turned(np.array([side * 0.170, 0.468, -0.008]) + hip, pose["lean"], pose["aside"], pose["twist"], hip)
        if "arms" in pose:
            elbow, wrist, palm, shut = pose["arms"][told]
            elbow, wrist = np.array(elbow), np.array(wrist)
        else:
            hand = np.asarray(pose[name], float)
            elbow, wrist = bent(shoulder, hand, 0.29, 0.255, np.asarray(pose["elbows"], float) * (side, 1, 1))
            palm, shut = ((-side * 0.62, 0.70, 0.10), 0.8) if hand[2] > 0.2 else ((-side, 0.0, 0.15), 0.45)
        way = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        fingers, _ = hand_of(wrist, way, np.array(palm, float), side, shut, 1.0)
        made += [("coat", sleeve(shoulder, elbow, wrist))] + [("skin", each) for each in fingers]
        if told and pose.get("leaf"):
            across = np.linspace(-0.5, 0.5, 7)
            at = wrist + way * 0.12
            made.append(("leaf", np.array([[at + (0.235 * s - 0.06, -0.03 - 0.10 * (s + 0.2)**2 - 0.05 * t, 0.315 * t + 0.10) for s in across] for t in np.linspace(-0.5, 0.5, 5)])))
    return made


@cache
def skins(does, dress, phase=None):
    """The surfaces of a body, by what they are of."""
    pose = STANDS | (dict(walking(phase)) if does == "walks" else AT_RAIL[does] if does in AT_RAIL else DOES[does])
    made = []
    for part in body({key: value for key, value in pose.items() if key in STANDS}, 1.0, dress, (0, 9, 0)):
        if part.group.startswith("arm"):
            continue
        places, kept = np.asarray(part.net, float), None
        if part.stuff == "coat" and len(places) > 12:
            places = cut(places)
        elif part.stuff in ("hair", "grey"):
            places, kept = hair_on(part, dress)
        made.append((part.stuff, net(places, kept=kept)))
    return made + [(stuff, net(places)) for stuff, places in arms_of(pose, dress)]


def person(does, dress, phase=None, **placing):
    """One of them, in what he does and at which part of his step."""
    worn = {stuff: material(paint, roughness=rough, specular=0.3, double_sided=True) for stuff, (paint, rough) in (STUFFS | {"coat": (COATS[dress.coat], 1)}).items()}
    return group([model(mesh, material=worn[stuff]) for stuff, mesh in skins(does, dress, phase)], **placing)


def at_rails(of, cast, shown):
    """Those who stay where they are: by floor what each does, his dress, at which angle of the sheet he is seen from the axis, how
    far he is turned aside from it, and how far from the axis he is, where the rail does not say it."""
    people = []
    for floor, does, dress, turn, aside, *out in cast:
        way = radians(turn)
        middle = radians(30 + 60 * round((turn - 30) / 60))  # of the side that he is at
        if out:
            place = np.array([cos(way), sin(way)]) * out[0]
        else:                                                # so far from the rail that his arms are on it
            rail = (of.rim + RAIL) * 3**0.5 / 2
            along = rail * np.tan(way - middle)
            place = np.array([cos(middle), sin(middle)]) * (rail + AT_RAIL[does]["rail"]) + np.array([-sin(middle), cos(middle)]) * along
            way = middle
        here = level(*place)
        facing = -level(cos(way), sin(way))
        people.append(person(does, dress, position=tuple(here - (0, of.storey * floor, 0)), rotation=(0, atan2(facing[0], facing[2]) + radians(aside), 0), visible=shown(floor)))
    return people


PHASES, STRIDE = 10, 0.90                                    # pictures to two steps, and the metres that those take him


def walker(of, floor, dress, time, shown, pace=0.75):
    """One who walks round a well for ever, by the way that all feet go."""
    lane = (of.rim + 0.20) * 3**0.5 / 2 + 0.21
    turns = np.linspace(0, 2 * pi, 721)
    within = np.abs(turns % (pi / 3) - pi / 6)              # how far he is from the middle of a side
    far = lane / np.cos(within) * (1 - 0.35 * (1 / np.cos(within) - 1))  # he cuts the corners a little
    line = level(far * np.cos(turns), far * np.sin(turns))
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])

    def at():
        along = (pace * time()) % gone[-1]
        return np.array([np.interp(along, gone, line[:, part]) for part in range(3)]), np.array([np.interp((along + 0.2) % gone[-1], gone, line[:, part]) for part in range(3)])

    def turned_to():
        here, there = at()
        return (0, atan2(there[0] - here[0], there[2] - here[2]), 0)

    phase = computed(lambda: int(pace * time() / STRIDE * PHASES) % PHASES)
    steps = [person("walks", dress, index / PHASES, visible=computed(lambda index=index: phase() == index)) for index in range(PHASES)]
    return group(steps, position=computed(lambda: tuple(at()[0] - (0, of.storey * floor, 0))), rotation=computed(turned_to), visible=shown)
