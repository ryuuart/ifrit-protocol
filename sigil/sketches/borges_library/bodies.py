"""The bodies of the people, tailored in metres.

A body is its joints: hips, a back that bends, a head that nods, and hands and feet that are where they have something to do, so
that elbows and knees follow. A coat, a sleeve, a hand are surfaces round those, and no two of the nearest wear the same.
"""

from collections import namedtuple
from math import cos, pi, sin, tau

import numpy as np

from .heads import Mark, cap, drawn_on, seen_past, skull

#: What somebody wears: his hair, whether a cap is on it, the cloth of the coat, how far that reaches under the hips against the
#: coat of most, whether the collar stands up or lies down, whether there is a belt, and how stout he is.
Dress = namedtuple("Dress", "hair cap coat long collar belt stout", defaults=("cropped", False, "dust", 1.0, "down", True, 1.0))

#: A surface of a body: a net of places, what it is of, with what it is drawn whole, how much of it there is, the lines sewn or
#: folded in it, what is drawn on it when it is laid, and whether it and those like it beside it have one outline together.
Part = namedtuple("Part", "net stuff group kept lines marks one", defaults=(None, (), (), False))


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
    for _ in range(3):                                       # a joint in cloth is round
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
              left_foot=(-0.09, 0, 0.02), right_foot=(0.09, 0, -0.03), heels=(0, 0), skirt=0.44, elbows=(0.55, -0.6, -0.6), book=0.0, pile=0.0, draws=0.0, asleep=0.0)

#: What people do here, each by what of the body is elsewhere for it.
DOES = {
    "stands": {},
    "writes": dict(lean=0.05, nod=0.52, left=(-0.10, 1.13, 0.27), right=(0.045, 1.17, 0.26), book=0.9),
    "looks": dict(lean=0.0, nod=-0.02, look=0.35, left=(-0.10, 1.10, 0.27), right=(0.06, 1.12, 0.26), book=0.9),
    "reads": dict(lean=0.02, nod=0.50, left=(-0.10, 1.16, 0.30), right=(0.10, 1.16, 0.30), right_foot=(0.11, 0, 0.07), book=1.0),
    "reaches": dict(hip=(0.03, 0.95, 0.05), lean=0.02, aside=-0.10, nod=-0.10, right=(0.52, 1.57, 0.15), left=(-0.27, 0.82, 0.03), heels=(0, 0.03), elbows=(0.0, -0.35, -1.0), draws=1.0),
    "sleeps": dict(lean=-0.08, aside=0.10, nod=0.62, look=0.3, left=(-0.03, 0.83, 0.17), right=(0.04, 0.85, 0.18), right_foot=(0.14, 0, 0.12), left_foot=(-0.10, 0, 0.09), asleep=1.0),
    "leans": dict(hip=(0, 0.50, -0.02), lean=0.62, nod=0.75, left=(-0.27, 0.45, 0.48), right=(0.24, 0.45, 0.50), left_foot=(-0.10, 0.03, -0.42), right_foot=(0.11, 0.03, -0.40), skirt=0.30, heels=(0.06, 0.06)),
    "lets go": dict(hip=(0, 0.90, -0.10), lean=0.38, nod=0.62, left=(-0.13, 0.98, 0.62), right=(0.13, 0.98, 0.62), left_foot=(-0.10, 0, 0.0), right_foot=(0.12, 0, -0.24), elbows=(0.8, -0.5, -0.2)),
    "sits": dict(hip=(0, 0.13, -0.10), lean=0.16, nod=0.66, left=(-0.11, 0.50, 0.27), right=(0.11, 0.50, 0.27), left_foot=(-0.11, 0, 0.47), right_foot=(0.12, 0, 0.55), skirt=0.10, book=1.0),
    "climbs": dict(hip=(0, 0.98, 0.04), lean=0.16, nod=-0.12, left=(-0.36, 1.06, 0.30), right=(0.24, 0.92, -0.06), left_foot=(-0.08, 0.17, 0.26), right_foot=(0.08, 0, -0.10), heels=(0, 0.04)),
    "crouches": dict(hip=(0, 0.36, -0.12), lean=0.42, nod=0.35, left=(-0.12, 0.38, 0.45), right=(0.14, 0.30, 0.42), left_foot=(-0.12, 0, 0.06), right_foot=(0.13, 0, -0.12), heels=(0.04, 0.09), skirt=0.26),
    "carries": dict(lean=-0.04, nod=0.12, left=(-0.12, 0.98, 0.26), right=(0.12, 0.98, 0.26), right_foot=(0.10, 0, 0.16), pile=3.0),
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


def hand_of(wrist, way, inward, side, curl, fine):
    """A hand: its palm, four fingers that bend together toward the side it holds with, and a thumb, which stands forward when the arm
    hangs. ``way`` is that of the forearm, and ``inward`` that which the palm is turned."""
    inward = np.asarray(inward, float) - way * np.dot(inward, way)
    inward /= max(np.linalg.norm(inward), 1e-6)
    across = np.cross(way, inward)
    leans = lambda turn: way * cos(turn) + inward * sin(turn)
    made = [tube([wrist - way * 0.03, wrist + way * 0.012, wrist + way * 0.045, wrist + leans(curl * 0.3) * 0.086], [0.021, 0.026, 0.037, 0.036], 10, 0.42, across)]
    for index, long in enumerate((0.058, 0.074, 0.080, 0.070)):
        root = wrist + leans(curl * 0.3) * 0.080 + across * (index - 1.5) * 0.0178 * side
        middle = root + leans(curl * 0.8) * long * 0.52
        made.append(tube([root, middle, middle + leans(curl * 1.7) * long * 0.48], [0.0105, 0.0098, 0.0060], 6 if fine < 0.8 else 8))
    root = wrist + way * 0.022 - across * side * 0.026
    middle = root + (way * 0.75 - across * side * 0.62 + inward * 0.35 * curl) * 0.042
    made.append(tube([root, middle, middle + (way * 0.9 - across * side * 0.1 + inward * (0.2 + 0.4 * curl)) * 0.034], [0.0145, 0.0125, 0.0070], 7))
    # Between the fingers there is a line, on the back of the hand and on its palm.
    lines = []
    for index in (0.5, 1.5, 2.5):
        for turn in (1, -1):
            places = np.array([wrist + leans(curl * 0.3) * 0.088, wrist + leans(curl * 0.3) * 0.080 + leans(curl * 0.8) * 0.034, wrist + leans(curl * 0.3) * 0.080 + leans(curl * 0.9) * 0.062])
            lines.append(Mark("finger", places + across * (index - 1.5) * 0.0178 * side * 1.02 + inward * turn * 0.006, np.repeat(inward[None] * turn, 3, 0), np.ones(3)))
    return made, lines


def body(pose, fine=1.0, dress=Dress(), eye=(0, 1, 9)):
    """The surfaces of a body that does something, seen by an eye, which says what of a head is behind the rest of it."""
    pose = STANDS | pose
    around = max(int(30 * fine), 10)
    hip = np.asarray(pose["hip"], float)
    lean, aside, twist = float(pose["lean"]), float(pose["aside"]), float(pose["twist"])
    made = []

    def part(net, stuff, group, kept=None, lines=(), marks=(), one=False):
        made.append(Part(net, stuff, group, kept, lines, marks, one))

    # The coat: over the hips it bends as the back does, each part of it by its share; under them it hangs, and reaches round the knees.
    turn = np.linspace(0, tau, around + 1)
    up = np.linspace(0, 0.635, max(int(16 * fine), 7))
    wide, deep, back = (np.interp(up, BACK[:, 0], BACK[:, index]) for index in (1, 2, 3))
    girth = 1 + (dress.stout - 1) * np.clip(1.4 - up / 0.40, 0, 1)
    wide, deep, back = wide * girth, deep * girth * girth, back + (girth - 1) * 0.05
    if dress.collar == "down":                               # the band of the collar is hidden under the part that is turned over
        wide, deep = np.where(up > 0.55, wide * 0.94, wide), np.where(up > 0.55, deep * 0.94, deep)
        up = np.minimum(up, 0.60)
    upper = np.stack([wide[:, None] * np.sin(turn), np.repeat(up[:, None], around + 1, 1), back[:, None] + deep[:, None] * np.cos(turn)], -1) + hip
    share = np.clip(up / 0.45, 0, 1)[:, None] * 0.75 + 0.25
    upper = turned(upper, lean * share, aside * share, twist * share, hip)
    skirt = float(pose["skirt"]) * dress.long
    fall = np.linspace(1, 0, max(int(12 * fine), 5))[:-1]
    feet = np.asarray(pose["left_foot"], float), np.asarray(pose["right_foot"], float)
    spread = np.clip((feet[0][2] - feet[1][2]) * 0.5, -0.2, 0.2)
    middle = (feet[0] + feet[1]) / 2
    fold = 1 + (0.05 + 0.05 * fall[:, None]) * fall[:, None] * np.cos(7 * turn + 0.9 * np.sin(3 * turn))
    if hip[1] > 0.6:
        lower = np.stack([hip[0] + (middle[0] - hip[0]) * 0.4 * fall[:, None] + (0.178 * dress.stout + 0.035 * fall[:, None]) * np.sin(turn) * fold, np.repeat((hip[1] - skirt * fall)[:, None], around + 1, 1),
                          hip[2] + (middle[2] - hip[2]) * 0.5 * fall[:, None] + (0.128 * dress.stout**2 + (0.045 + 0.55 * abs(spread)) * fall[:, None]) * np.cos(turn) * fold], -1)
    else:                                                    # of one that sits or kneels the coat lies on the thighs
        lower = np.stack([hip[0] + (0.178 + 0.05 * fall[:, None]) * np.sin(turn) * fold, np.maximum(hip[1] - skirt * fall[:, None] * (1 - 0.35 * np.cos(turn)), 0.02), hip[2] + (0.128 + 0.12 * fall[:, None]) * np.cos(turn) * fold], -1)
    coat = np.vstack([lower, upper])
    waist = len(lower) + int(np.argmin(abs(up - 0.15)))
    rows, columns = len(coat), around
    half = columns // 2
    folds = [[(row, column % columns) for row in range(int(0.1 * len(lower)), waist - 1)] for column in (int(columns * 0.21), int(columns * 0.36), int(columns * 0.64), int(columns * 0.79))]
    # The seam of the back is open from the hips down where the coat is long, and what closes in front has a facing beside its edge.
    sewn = [[(row, half) for row in range(rows - 2)], [(row, 0) for row in range(rows - 2)], *folds]
    if dress.belt:
        sewn += [[(waist, column) for column in range(columns + 1)], [(waist + 1, column) for column in range(int(columns * 0.36), int(columns * 0.64) + 1)]]
    else:
        sewn += [[(row, max(columns // 14, 1)) for row in range(rows - 5)]]
    chest = lambda places: turned(np.asarray(places, float) + hip, lean, aside, twist, hip)
    # The shadow of the jaw lies on the breast under it.
    bib = np.array([(-0.075, 0.515, 0.060), (0.0, 0.47, 0.100), (0.075, 0.515, 0.060), (0.055, 0.565, 0.060), (0, 0.565, 0.074), (-0.055, 0.565, 0.060), (-0.075, 0.515, 0.060)])
    ahead_of_it = turned(np.repeat([(0.0, 0.35, 0.94)], len(bib), 0), lean, aside, twist, np.zeros(3))
    shade = Mark("shade", chest(bib + (0, 0, 0.012)), ahead_of_it, np.ones(len(bib)), 2)
    made.append(None)                                        # the neck, which stands in the collar, is laid before the coat
    part(coat, "coat", "body", lines=sewn, marks=(shade,))
    if dress.collar == "down":
        open_ = np.linspace(0.30, tau - 0.30, max(int(18 * fine), 8))
        front = np.clip(np.cos(open_), 0, 1)**2              # the collar is longest at its two points
        part(chest(np.stack([np.stack([wide_ * np.sin(open_), up_ - fall_ * front, back_ + deep_ * np.cos(open_)], -1) for wide_, up_, back_, deep_, fall_ in
                             ((0.054, 0.596, 0.004, 0.056, 0.02), (0.074, 0.604, 0.002, 0.073, 0.03), (0.100, 0.566, -0.006, 0.086, 0.05), (0.126, 0.540, -0.012, 0.094, 0.07))])), "coat", "body")
    root = chest((0, 0.57, 0))
    # The head sits on a neck that is bent with the back, and nods and looks from there.
    nod, look = float(pose["nod"]) + lean * 0.55, float(pose["look"])
    head_at = root + turned(np.array([0, 0.112, 0.028]), nod * 0.7, aside, 0, np.zeros(3))
    made[0] = Part(tube([root - (0, 0.05, 0), head_at - (0, 0.045, 0.012)], [0.052, 0.046], around // 2), "throat", "body")
    face, hair, kept = skull(max(int(24 * fine), 10), dress.hair)
    way = lambda places: turned(places, nod, aside * 0.6, look + twist, np.zeros(3))
    settle = lambda net: way(net) + head_at
    settled = lambda mark: mark._replace(places=settle(mark.places), normals=way(mark.normals))
    from_head = (np.asarray(eye, float) - head_at) @ way(np.eye(3)).T
    on_face, on_hair = drawn_on(dress.hair, bool(pose["asleep"]))
    # Of what comes in pairs the half on the far side of the nose is not drawn once the face is seen from the side.
    near = [settled(mark) for side, mark in on_face if side * from_head[0] > -0.55 * from_head[2] or side == 0]
    ears = []
    for side in (-1, 1):
        ear = tube([(side * 0.074, 0.030, -0.004), (side * 0.083, 0.018, -0.014), (side * 0.084, -0.002, -0.014), (side * 0.077, -0.028, -0.002)], [0.009, 0.017, 0.015, 0.007], 9, 0.42, (0, 0, 1))
        past = seen_past(ear, from_head)
        if past.max() > 0:                                   # an ear on the side that is turned away is behind the head
            ears.append((side * from_head[0] > 0, settle(ear), past))
    for before, ear, past in ears:
        if not before:
            part(ear, "skin", "head", past)
    part(settle(face), "skin", "head", marks=near)
    part(settle(hair), dress.hair if dress.hair == "grey" else "hair", "head", kept, marks=() if dress.cap else [settled(mark) for mark in on_hair])
    for before, ear, past in ears:
        if before:
            part(ear, "skin", "head", past)
    if dress.cap:
        crown, peak = cap(max(int(26 * fine), 10))
        part(settle(peak), "felt", "head")
        part(settle(crown), "felt", "head", lines=[[(3, column) for column in range(crown.shape[1])]])

    for name, foot, side, heel in (("left", feet[0], -1, float(pose["heels"][0])), ("right", feet[1], 1, float(pose["heels"][1]))):
        shoulder = chest((side * 0.170, 0.468, -0.008))
        hand = np.asarray(pose[name], float)
        elbow, wrist = bent(shoulder, hand, 0.29, 0.255, np.asarray(pose["elbows"], float) * (side, 1, 1))
        inner = shoulder + (elbow - shoulder) * 0.12
        way = (wrist - elbow) / max(np.linalg.norm(wrist - elbow), 1e-6)
        sleeve = Part(tube([shoulder - (side * 0.03, -0.005, 0), inner, (inner + elbow) / 2, elbow, (elbow + wrist) / 2, wrist], [0.052, 0.066, 0.057, 0.052, 0.047, 0.043], around // 2, crease=0.10), "coat", f"arm{side}")
        # A palm is turned to the wall it reaches for, up under what it holds, and to the thigh when the arm hangs.
        if hand[1] > hip[1] + 0.35:
            inward, curl = (-side * 0.15, -1.0, 0.5), 0.45
        elif hand[1] > hip[1] + 0.05 or hand[2] > 0.2:
            inward, curl = (-side * 0.62, 0.70, 0.10), 0.80 if pose["book"] + pose["pile"] > 0.05 else 0.40
        else:
            inward, curl = (-side, 0.0, 0.15), 0.45
        palm, between_them = hand_of(wrist, way, inward, side, curl, fine)
        palm = [Part(net, "skin", f"arm{side}", marks=between_them if net is palm[-1] else (), one=True) for net in palm]
        # Where the arm points away from the eye the cuff is before the hand.
        made += [*palm, sleeve] if (np.asarray(eye) - wrist) @ way < 0 else [sleeve, *palm]
        ankle = foot + (0, 0.075 + heel, -0.045 + heel * 0.3)
        top = hip + turned(np.array([side * 0.085, -0.03, 0]), 0, 0, twist * 0.5, np.zeros(3))
        knee, ankle = bent(top, ankle, 0.42, 0.42, (side * 0.12, 0.25, 1))
        cloth = "coat" if hip[1] < 0.6 else "cloth"
        part(tube([top, (top + knee) / 2, knee], [0.092, 0.082, 0.064], around // 2, crease=0.03), cloth, f"leg{side}")
        part(tube([knee - (knee - top) * 0.05, (knee + ankle) / 2, ankle], [0.064, 0.060, 0.052], around // 2, crease=0.05), "cloth", f"leg{side}")
        flat = -min(heel * 6, 0.6)
        ahead = np.array([side * 0.10, flat, 1.0])
        ahead /= np.linalg.norm(ahead)
        # A shoe is closed at the heel as it is at the toe, or its sole would be a hole.
        part(tube([ankle - (0, 0.052, 0.050), ankle - (0, 0.044, 0.046), ankle - (0, 0.03, 0.03), ankle + (0, -0.044, 0) + ahead * 0.05, ankle + (0, -0.052, 0) + ahead * 0.14, ankle + (0, -0.056, 0) + ahead * 0.20, ankle + (0, -0.057, 0) + ahead * 0.212], [0.002, 0.026, 0.038, 0.042, 0.039, 0.022, 0.003], 11, 0.75), "shoe", f"leg{side}")

    held = (np.asarray(pose["left"], float) + np.asarray(pose["right"], float)) / 2 + (0, 0.035, 0.055)
    if (book := float(pose["book"])) > 0.05:                 # leaves between two boards, open on both hands
        wide, long = (0.235, 0.315) if book > 0.95 else (0.15, 0.20)
        for side in (-1, 1):
            sheet = np.array([[(0, 0, 0), (0, long * 0.7, long * 0.55)], [(side * wide * 0.5, 0.045, 0), (side * wide * 0.5, 0.045 + long * 0.7, long * 0.55)],
                              [(side * wide, 0.05, 0), (side * wide, 0.05 + long * 0.7, long * 0.55)]]) * min(book, 1.0)
            part((sheet - (0, long * 0.35, long * 0.2) + held)[::side], "leaf", "book")
    for level in range(int(pose["pile"])):                   # or some of them shut, one on the other
        part(brick(held + (0, -0.02 + level * 0.052, 0.03), (0.30, 0.049, 0.225)), "calf", "book")
    if pose["draws"] > 0.5:                                  # or one that he tips out of the shelf by its head
        part(turned(brick((0, 0, 0), (0.050, 0.315, 0.17)), 0.24, 0, 0, np.zeros(3)) + pose["right"] + (0.005, -0.175, 0.13), "calf", "book")
    return made


def brick(middle, sides):
    """A shut book: a net round a box, which is a tube with four corners and two flat ends."""
    x, y, z = np.array(sides) / 2
    ring = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)[::-1]
    rows = [(-x, 0), (-x, 1), (x, 1), (x, 0)]
    return np.array([[(along, a * y * whole, b * z * whole) for a, b in ring] for along, whole in rows]) + middle
