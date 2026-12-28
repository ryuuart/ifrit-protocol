"""How far each thing on the quay is behind the wind: two minutes of them with no hand near, kept in ``delays.json``.

A delay goes up and down with the gusts that made it, so it is read off a long run. That takes longer than the sheet may
take to open: it is made once, by ``python -m forces.delays`` in the folder of the sketches, and kept with the numbers it
was made with. Where those are no longer the ones in force, a shorter run is made as the sheet opens.
"""

import json
from pathlib import Path

import numpy as np

from .air import BREEZE, GUSTS, METRE, PACE, breeze
from .washing import HOLD, POSTS, ROPE_HOLD, SHEETS, Rope, Washing

SECONDS, SETTLED, WINDOW, NOTED = 120.0, 4.0, 20.0, 1 / 30
THINGS = ["the sheet", "the towel", "the large sheet", "the rope"]
KEPT = Path(__file__).with_name("delays.json")
MADE_WITH = [BREEZE, GUSTS, PACE, HOLD, ROPE_HOLD, [list(post) for post in POSTS], [list(sheet) for sheet in SHEETS]]


def behind(times: np.ndarray, places: np.ndarray, leans: np.ndarray, counts: np.ndarray | None = None) -> tuple[float, float]:
    """How many seconds a lean is behind the wind at its place, and how like the two are when it is moved back by that.

    The two are laid over each other at every delay up to a second and a half, and the one at which they agree best is it.
    ``counts`` is which of the moments are to be gone by.
    """
    blows, step, best = breeze(places / METRE, times), float(np.median(np.diff(times))), (0.0, -1.0)
    counts = np.ones(len(times), dtype=bool) if counts is None else counts
    for late in range(round(1.5 / step)):
        which = counts[late:]
        if which.sum() > 60:
            agree = float(np.corrcoef(blows[:len(blows) - late][which], leans[late:][which])[0, 1])
            best = max(best, (late * step, agree), key=lambda each: each[1])
    return best


def run(seconds: float) -> dict[str, list[float]]:
    """For each thing its delay over the whole run, the least and the most of any twenty seconds in it, and how like the two are."""
    washing, rope, noted = Washing(), Rope(), []
    while washing.body.time < SETTLED + seconds:
        washing.step(NOTED)
        rope.step(NOTED)
        noted.append((washing.body.time, *(washing.lean(place)[:2] for place in range(len(SHEETS))), rope.lean()[:2]))
    noted = [each for each in noted if each[0] > SETTLED]
    times, found = np.array([each[0] for each in noted]), {}
    for column, name in enumerate(THINGS, start=1):
        places, leans = np.array([each[column] for each in noted]).T
        parts = [behind(times[here], places[here], leans[here])[0] for begins in np.arange(SETTLED, SETTLED + seconds - WINDOW + 1, 4)
                 if (here := (times > begins) & (times <= begins + WINDOW)).any()]
        late, agree = behind(times, places, leans)
        found[name] = [round(each, 3) for each in (late, min(parts), max(parts), agree)]
    return found


def measured() -> dict[str, list[float]]:
    kept = json.loads(KEPT.read_text(encoding="utf-8")) if KEPT.exists() else {}
    return kept["delays"] if kept.get("made_with") == MADE_WITH else run(24.0)


if __name__ == "__main__":
    KEPT.write_text(json.dumps({"made_with": MADE_WITH, "seconds": SECONDS, "delays": run(SECONDS)}) + "\n", encoding="utf-8")
    print(KEPT.read_text(encoding="utf-8"))
