"""The fight as functions of the time, which every figure and every bar reads."""

from math import floor

import numpy as np

from .amounts import eased

FIGHT, BLOWS, STRIKE = 9.0, (0.8, 1.6, 2.4), 1.25
STRIKES = 5  # that the troll takes before it heals itself


def health(time):
    """The hero's health: three blows in the first three seconds of a round, a flask in the next half, then bleeding."""
    time %= FIGHT
    if time < 3:
        return 0.62 - 0.14 * sum(time >= blow for blow in BLOWS)
    return 0.20 + 0.55 * (time - 3) / 0.5 if time < 3.5 else 0.75 - 0.13 * (time - 3.5) / 5.5


def hurt(time):
    """What the pale end of the bar still shows: what a blow took runs out over the second after it."""
    since = [time % FIGHT - blow for blow in BLOWS]
    return health(time) + 0.14 * sum((1 - one) ** 2 for one in since if 0 <= one < 1)


def foe_health(time):
    """The troll's: 77 in a hundred go in five blows of the hero, and it all grows back after the last."""
    struck = time / STRIKE % STRIKES
    grown = np.clip(struck / 0.35, 0, 1) if time >= STRIKES * STRIKE else 1
    return 0.85 - 0.154 * floor(struck) if struck >= 1 else 0.08 + 0.77 * eased(grown)


def after(time, moments, round_):
    """The seconds since the last of some moments in a round, and until the next."""
    since = [(time - moment) % round_ for moment in moments]
    return min(since), round_ - max(since)


def swung(since, until, back, over, wind=0.45, blow=0.13, rest=0.5):
    """An angle through a blow: drawn back before it, thrown over as it lands, and let down after."""
    if until < wind:
        drawn = back * eased(1 - until / wind)
        return drawn if until > blow else back + (over - back) * (1 - until / blow) ** 2
    return over * (1 - eased((since - 0.12) / rest))
