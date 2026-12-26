"""The bodies of the people, tailored in metres.

A body is its joints: hips, a back that bends, a head that nods, and hands and feet that are where they have something to do, so
that elbows and knees follow. A coat, a sleeve, a skull are surfaces round those.
"""

from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np


def bent(root, end, first, second, toward):
    """Where the joint between two bones comes, the one held at the root and the other to reach as near the end as it can."""
    root, end = np.asarray(root, float), np.asarray(end, float)
    way = end - root
    far = max(float(np.linalg.norm(way)), 1e-6)
    way, reached = way / far, min(far, (first + second) * 0.999)
    along = (first**2 - second**2 + reached**2) / (2 * reached)
    side = np.asarray(toward, float) - way * np.dot(toward, way)
    side /= max(float(np.linalg.norm(side)), 1e-6)
    return root + way * along + side * max(first**2 - along**2, 0) ** 0.5, root + way * reached


def tube(places, radii, around=16, flat=1.0, across=(1, 0, 0), crease=0.0):
    """A surface round a line of places, by its radius at each; ``flat`` makes it thinner one way than the other."""
    places, radii = np.asarray(places, float), np.asarray(radii, float)
    known, along = np.linspace(0, 1, len(places)), np.linspace(0, 1, 3 * len(places))
    line = np.column_stack([np.interp(along, known, places[:, part]) for part in range(3)])
    line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    wide = np.interp(along, known, radii) * (1 + crease * np.cos(along * 34) * np.exp(-((along - 0.52) / 0.2)**2))
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    side = np.asarray(across, float) - way * (way @ np.asarray(across, float))[:, None]
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    other = np.cross(way, side)
    turn = np.linspace(0, tau, around + 1)[None, :, None]
    return line[:, None] + wide[:, None, None] * (np.cos(turn) * side[:, None] + flat * np.sin(turn) * other[:, None])


#: How a body stands when it does nothing: every measure in metres and every turn in radians, z being the way that it faces.
STANDS = dict(hip=(0, 0.915, 0), lean=0.03, aside=0.0, twist=0.0, nod=0.1, look=0.0, left=(-0.24, 0.80, 0.05), right=(0.24, 0.80, 0.05),
              left_foot=(-0.09, 0, 0.02), right_foot=(0.09, 0, -0.03), heels=(0, 0), skirt=0.44, elbows=(0.55, -0.6, -0.6), book=0.0)

#: What people do here, each by what of the body is elsewhere for it.
DOES = {
    "stands": {},
    "writes": dict(lean=0.05, nod=0.52, left=(-0.10, 1.13, 0.27), right=(0.045, 1.17, 0.26), book=0.9),
    "reads": dict(lean=0.02, nod=0.50, left=(-0.10, 1.16, 0.30), right=(0.10, 1.16, 0.30), right_foot=(0.11, 0, 0.07), book=1.0),
    "reaches": dict(hip=(0.03, 0.95, 0.05), lean=0.02, aside=-0.10, nod=-0.35, right=(0.17, 1.80, 0.30), left=(-0.22, 1.10, 0.33), heels=(0.05, 0.08), elbows=(0.6, -0.3, -0.5)),
    "sleeps": dict(lean=-0.08, aside=0.10, nod=0.62, look=0.3, left=(-0.03, 0.83, 0.17), right=(0.04, 0.85, 0.18), right_foot=(0.14, 0, 0.12), left_foot=(-0.10, 0, 0.09)),
    "leans": dict(hip=(0, 0.50, -0.02), lean=0.62, nod=0.75, left=(-0.27, 0.45, 0.48), right=(0.24, 0.45, 0.50), left_foot=(-0.10, 0.03, -0.42), right_foot=(0.11, 0.03, -0.40), skirt=0.30, heels=(0.06, 0.06)),
    "lets go": dict(hip=(0, 0.90, -0.10), lean=0.38, nod=0.62, left=(-0.13, 0.98, 0.62), right=(0.13, 0.98, 0.62), left_foot=(-0.10, 0, 0.0), right_foot=(0.12, 0, -0.24), elbows=(0.8, -0.5, -0.2)),
    "sits": dict(hip=(0, 0.13, -0.10), lean=0.16, nod=0.66, left=(-0.11, 0.50, 0.27), right=(0.11, 0.50, 0.27), left_foot=(-0.11, 0, 0.47), right_foot=(0.12, 0, 0.55), skirt=0.10, book=1.0),
    "climbs": dict(hip=(0, 0.98, 0.04), lean=0.16, nod=-0.12, left=(-0.36, 1.06, 0.30), right=(0.24, 0.92, -0.06), left_foot=(-0.08, 0.17, 0.26), right_foot=(0.08, 0, -0.10), heels=(0, 0.04)),
    "crouches": dict(hip=(0, 0.36, -0.12), lean=0.42, nod=0.35, left=(-0.12, 0.38, 0.45), right=(0.14, 0.30, 0.42), left_foot=(-0.12, 0, 0.06), right_foot=(0.13, 0, -0.12), heels=(0.04, 0.09), skirt=0.26),
    "carries": dict(lean=-0.04, nod=0.12, left=(-0.12, 0.98, 0.26), right=(0.12, 0.98, 0.26), right_foot=(0.10, 0, 0.16), book=3.0),
}


def walking(phase):
    """One of two steps, by how much of both is done: the feet by turns on the floor and in the air, and the arms against them."""
    swing = sin(tau * phase)
    feet = []
    for part, side in ((phase, -1), (phase + 0.5, 1)):
        part %= 1
        on = part < 0.6                                      # a foot is on the floor for longer than it is off
        along = 0.27 - 0.54 * part / 0.6 if on else -0.27 + 0.54 * (part - 0.6) / 0.4
        feet.append(((side * 0.07, 0 if on else 0.07 * sin(pi * (part - 0.6) / 0.4), along), max(0.0, (part - 0.42) / 0.18) * 0.07 if on else 0.07 * (1 - (part - 0.6) / 0.4)))
    return dict(hip=(0, 0.90 + 0.014 * cos(2 * tau * (phase - 0.3)), 0), lean=0.09, nod=0.20, twist=0.10 * swing, left=(-0.25, 0.83, 0.03 + 0.17 * cos(tau * phase + pi)),
                right=(0.25, 0.83, 0.03 + 0.17 * cos(tau * phase)), left_foot=feet[0][0], right_foot=feet[1][0], heels=(feet[0][1], feet[1][1]))


def between(one, other, share):
    """A body on its way from one thing to another."""
    one, other = STANDS | one, STANDS | other
    return {key: np.asarray(one[key], float) + (np.asarray(other[key], float) - np.asarray(one[key], float)) * share for key in STANDS}


def turned(places, lean, aside, twist, about):
    """Places turned forward, to a side and round, about a joint."""
    places = np.asarray(places, float) - about
    x, y, z = places[..., 0], places[..., 1], places[..., 2]
    x, z = x * np.cos(twist) + z * np.sin(twist), z * np.cos(twist) - x * np.sin(twist)
    y, z = y * np.cos(lean) - z * np.sin(lean), y * np.sin(lean) + z * np.cos(lean)
    x, y = x * np.cos(aside) - y * np.sin(aside), x * np.sin(aside) + y * np.cos(aside)
    return np.stack([x, y, z], -1) + about


# The back of a dust coat from the hips up: how high over them, half as wide, half as deep, and how far back.
BACK = np.array([(0, .178, .128, 0), (.08, .172, .122, .0), (.16, .163, .114, .004), (.27, .172, .118, .002), (.38, .190, .117, -.006), (.46, .197, .104, -.012),
                 (.505, .176, .090, -.012), (.535, .118, .076, -.010), (.56, .066, .062, -.004), (.59, .061, .061, .004), (.612, .070, .068, .006)])


@lru_cache(maxsize=64)
def skull(fine):
    """A head about its middle: a skull, a jaw that is narrower and stands forward, a brow, a nose; and the hair as a shell over
    it, with how far each place of that is from the line where hair stops."""
    down, round_ = np.meshgrid(np.linspace(0.02, pi - 0.12, fine), np.linspace(0, tau, 2 * fine + 1), indexing="ij")
    x, y, z = np.sin(down) * np.sin(round_), np.cos(down), np.sin(down) * np.cos(round_)
    low = np.clip(-y, 0, 1)
    front = np.clip(z, 0, 1)
    wide = 0.074 * (1 - 0.30 * low**1.2) * (1 + 0.04 * (y > 0) * y)
    deep = np.where(z > 0, 0.088 * (1 + 0.06 * low - 0.10 * np.exp(-((y - 0.12) / 0.10)**2)), 0.100 * (1 - 0.32 * low))
    nose = 0.021 * np.exp(-((y + 0.18) / 0.16)**2 - (round_ - np.round(round_ / tau) * tau)**2 / 0.045)
    chin = 0.010 * np.exp(-((y + 0.82) / 0.16)**2) * front**2
    face = np.stack([x * wide, y * 0.118, z * deep + nose + chin], -1)
    parting = np.exp(-((np.arctan2(x, y) - 0.45) / 0.10)**2) * (y > 0.3) * (z > -0.55)
    hair = np.stack([x * wide * 1.06, y * 0.118 * 1.06, z * deep * np.where(z > 0, 1.03, 1.08)], -1)
    hair = hair * (1 - 0.05 * parting[..., None])
    # Hair ends over the brow, before the ear and at the nape.
    kept = y - np.interp(np.abs(np.arctan2(x, z)), (0, 0.7, 1.05, 1.35, 1.75, 2.2, pi), (0.60, 0.44, 0.40, 0.00, 0.12, -0.52, -0.72)) + 0.02 * np.sin(5 * round_ + 1)
    return face, hair, kept


def body(pose, fine=1.0):
    """The surfaces of a body that does something: each as a net of places, with what it is of, how much of it there is, and the
    lines that are sewn or folded in it."""
    pose = STANDS | pose
    around = max(int(30 * fine), 10)
    hip = np.asarray(pose["hip"], float)
    lean, aside, twist = float(pose["lean"]), float(pose["aside"]), float(pose["twist"])
    made = []

    def part(net, of, group, kept=None, lines=()):
        made.append((net, of, group, kept, lines))

    # The coat: over the hips it bends as the back does, each part of it by its share; under them it hangs, and reaches round the knees.
    turn = np.linspace(0, tau, around + 1)
    up = np.linspace(0, 0.635, max(int(16 * fine), 7))
    wide, deep, back = (np.interp(up, BACK[:, 0], BACK[:, index]) for index in (1, 2, 3))
    upper = np.stack([wide[:, None] * np.sin(turn), np.repeat(up[:, None], around + 1, 1), back[:, None] + deep[:, None] * np.cos(turn)], -1) + hip
    share = np.clip(up / 0.45, 0, 1)[:, None] * 0.75 + 0.25
    upper = turned(upper, lean * share, aside * share, twist * share, hip)
    skirt = float(pose["skirt"])
    fall = np.linspace(1, 0, max(int(12 * fine), 5))[:-1]
    feet = np.asarray(pose["left_foot"], float), np.asarray(pose["right_foot"], float)
    spread = np.clip((feet[0][2] - feet[1][2]) * 0.5, -0.2, 0.2)
    middle = (feet[0] + feet[1]) / 2
    fold = 1 + (0.05 + 0.05 * fall[:, None]) * fall[:, None] * np.cos(7 * turn + 0.9 * np.sin(3 * turn))
    if hip[1] > 0.6:
        lower = np.stack([hip[0] + (middle[0] - hip[0]) * 0.4 * fall[:, None] + (0.178 + 0.035 * fall[:, None]) * np.sin(turn) * fold, np.repeat((hip[1] - skirt * fall)[:, None], around + 1, 1),
                          hip[2] + (middle[2] - hip[2]) * 0.5 * fall[:, None] + (0.128 + (0.045 + 0.55 * abs(spread)) * fall[:, None]) * np.cos(turn) * fold], -1)
    else:                                                    # of one that sits or kneels the coat lies on the thighs
        lower = np.stack([hip[0] + (0.178 + 0.05 * fall[:, None]) * np.sin(turn) * fold, np.maximum(hip[1] - skirt * fall[:, None] * (1 - 0.35 * np.cos(turn)), 0.02), hip[2] + (0.128 + 0.12 * fall[:, None]) * np.cos(turn) * fold], -1)
    coat = np.vstack([lower, upper])
    waist = len(lower) + int(np.argmin(abs(up - 0.15)))
    rows, columns = len(coat), around
    half = columns // 2
    folds = [[(row, column % columns) for row in range(int(0.1 * len(lower)), waist - 1)] for column in (int(columns * 0.21), int(columns * 0.36), int(columns * 0.64), int(columns * 0.79))]
    sewn = [[(row, half) for row in range(rows - 2)], [(waist, column) for column in range(columns + 1)], [(waist + 1, column) for column in range(int(columns * 0.36), int(columns * 0.64) + 1)],
            [(row, 0) for row in range(rows - 2)], *folds]
    made.append(None)                                        # the neck, which stands in the collar, is laid before the coat
    part(coat, "coat", "body", lines=sewn)

    chest = lambda place: turned(np.asarray(place, float) + hip, lean, aside, twist, hip)
    root = chest((0, 0.57, 0))
    # The head sits on a neck that is bent with the back, and nods and looks from there.
    nod, look = float(pose["nod"]) + lean * 0.55, float(pose["look"])
    head_at = root + turned(np.array([0, 0.112, 0.028]), nod * 0.7, aside, 0, np.zeros(3))
    made[0] = tube([root - (0, 0.05, 0), head_at - (0, 0.045, 0.012)], [0.052, 0.046], around // 2), "skin", "body", None, ()
    face, hair, kept = skull(max(int(22 * fine), 9))
    settle = lambda net: turned(net, nod, aside * 0.6, look + twist, np.zeros(3)) + head_at
    part(settle(face), "skin", "head")
    for side in (-1, 1):
        ear = np.array([(side * 0.077, 0.022, -0.010), (side * 0.083, 0.004, -0.014), (side * 0.077, -0.022, -0.004)])
        part(tube(settle(ear), [0.009, 0.015, 0.006], 8, 0.5, (0, 0, 1)), "skin", "head")
    strands = [[(row, column) for row in range(1, len(hair) * 2 // 3)] for column in range(0, hair.shape[1] - 1, max(hair.shape[1] // 22, 1))]
    part(settle(hair), "hair", "head", kept, strands)

    for name, foot, side, heel in (("left", feet[0], -1, float(pose["heels"][0])), ("right", feet[1], 1, float(pose["heels"][1]))):
        shoulder = chest((side * 0.170, 0.468, -0.008))
        hand = np.asarray(pose[name], float)
        elbow, wrist = bent(shoulder, hand, 0.29, 0.255, np.asarray(pose["elbows"], float) * (side, 1, 1))
        inner = shoulder + (elbow - shoulder) * 0.12
        part(tube([shoulder - (side * 0.03, -0.005, 0), inner, (inner + elbow) / 2, elbow, (elbow + wrist) / 2, wrist], [0.052, 0.066, 0.057, 0.052, 0.047, 0.043], around // 2, crease=0.10), "coat", f"arm{side}")
        way = (wrist - elbow) / max(np.linalg.norm(wrist - elbow), 1e-6)
        grip = way * 0.6 + np.array([-side * 0.55, 0.12, 0.35]) * (0.8 if hand[1] > hip[1] + 0.05 else 0.1) + (0, -0.25, 0)
        grip /= np.linalg.norm(grip)
        knuckles = wrist + way * 0.055
        part(tube([wrist - way * 0.02, wrist + way * 0.02, knuckles, knuckles + grip * 0.045, knuckles + grip * 0.085], [0.024, 0.031, 0.037, 0.031, 0.012], 10, 0.55, np.cross(way, (0.1, 0.3, 1))), "skin", f"arm{side}")
        thumb = wrist + way * 0.025 + np.array([-side * 0.026, 0.012, 0.012])
        part(tube([thumb, thumb + way * 0.035 + (-side * 0.012, 0.008, 0.010), thumb + grip * 0.065], [0.014, 0.013, 0.006], 7), "skin", f"arm{side}")
        ankle = foot + (0, 0.075 + heel, -0.045 + heel * 0.3)
        top = hip + turned(np.array([side * 0.085, -0.03, 0]), 0, 0, twist * 0.5, np.zeros(3))
        knee, ankle = bent(top, ankle, 0.42, 0.42, (side * 0.12, 0.25, 1))
        cloth = "coat" if hip[1] < 0.6 else "cloth"
        part(tube([top, (top + knee) / 2, knee], [0.092, 0.082, 0.064], around // 2, crease=0.03), cloth, f"leg{side}")
        part(tube([knee - (knee - top) * 0.05, (knee + ankle) / 2, ankle], [0.064, 0.060, 0.052], around // 2, crease=0.05), "cloth", f"leg{side}")
        flat = -min(heel * 6, 0.6)
        ahead = np.array([side * 0.10, flat, 1.0])
        ahead /= np.linalg.norm(ahead)
        part(tube([ankle - (0, 0.03, 0.03), ankle + (0, -0.044, 0) + ahead * 0.05, ankle + (0, -0.052, 0) + ahead * 0.14, ankle + (0, -0.056, 0) + ahead * 0.20, ankle + (0, -0.057, 0) + ahead * 0.212], [0.036, 0.042, 0.039, 0.022, 0.003], 9, 0.75), "shoe", f"leg{side}")

    if (book := float(pose["book"])) > 0.05:                 # leaves between two boards, open on both hands, or a pile of them shut
        held = (np.asarray(pose["left"], float) + np.asarray(pose["right"], float)) / 2 + (0, 0.035, 0.055)
        if book < 1.5:
            wide, long = (0.235, 0.315) if book > 0.95 else (0.15, 0.20)
            for side in (-1, 1):
                sheet = np.array([[(0, 0, 0), (0, long * 0.7, long * 0.55)], [(side * wide * 0.5, 0.045, 0), (side * wide * 0.5, 0.045 + long * 0.7, long * 0.55)],
                                  [(side * wide, 0.05, 0), (side * wide, 0.05 + long * 0.7, long * 0.55)]]) * (min(book, 1.0),) * 1
                part((sheet - (0, long * 0.35, long * 0.2) + held)[::side], "leaf", "book")
        else:
            for level in range(int(book)):
                part(brick(held + (0, -0.02 + level * 0.052, 0.03), (0.30, 0.049, 0.225)), "calf", "book")
    return made


def brick(middle, sides):
    """A shut book: a net round a box, which is a tube with four corners and two flat ends."""
    x, y, z = np.array(sides) / 2
    ring = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)[::-1]
    rows = [(-x, 0), (-x, 1), (x, 1), (x, 0)]
    return np.array([[(along, a * y * whole, b * z * whole) for a, b in ring] for along, whole in rows]) + middle
