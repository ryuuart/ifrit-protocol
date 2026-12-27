"""What the page is about: how full the storage lakes of Switzerland were in each week of 2026, and where its electricity came from.

The levels are from "Wochenbericht Speicherinhalt 2026" of the Swiss Federal Office of Energy, in GWh at each Monday's midnight. The
52nd Monday has no reading there yet, and has none here. The year is from the same office's "Schweizerische Elektrizitätsstatistik
2025", tables 1, 2 and 15. What is not printed in either, a share, a total, a gain, is worked out below.
"""

from datetime import date, timedelta

WEEKS = 52
MONDAYS = [date(2026, 1, 5) + timedelta(weeks=week) for week in range(WEEKS)]

#: How much each region holds when it is full, in GWh, and what it held each Monday.
HOLDS = {"Valais": 4070, "Grisons": 1980, "Ticino": 1245, "Elsewhere": 1600}
HELD = {
    "Valais": [
        2084, 1892, 1695, 1536, 1397, 1273, 1181, 1044, 928, 815, 716, 614, 482, 419, 411, 347, 323, 368, 328, 293, 306, 545, 715, 840, 1077,
        1341, 1617, 1815, 2127, 2341, 2610, 2867, 3089, 3181, 3340, 3407, 3475, 3465, 3453, 3440, 3415, 3303, 3147, 3093, 2909, 2711, 2650,
        2494, 2213, 1964, 1818],
    "Grisons": [
        1078, 955, 841, 719, 624, 538, 472, 426, 384, 331, 289, 262, 227, 210, 216, 219, 239, 280, 286, 306, 345, 463, 595, 708, 775, 818, 869,
        918, 964, 998, 1036, 1069, 1097, 1157, 1232, 1260, 1293, 1308, 1316, 1307, 1316, 1295, 1299, 1260, 1194, 1132, 1142, 1072, 969, 896, 861],
    "Ticino": [
        620, 529, 475, 416, 395, 356, 318, 276, 238, 197, 162, 123, 93, 76, 84, 97, 112, 144, 163, 177, 199, 273, 338, 386, 428, 456, 483, 500,
        521, 541, 557, 577, 587, 602, 639, 656, 663, 668, 628, 649, 653, 643, 675, 660, 653, 643, 639, 613, 551, 501, 477],
    "Elsewhere": [
        903, 819, 763, 685, 651, 638, 621, 583, 536, 460, 432, 395, 364, 350, 389, 388, 403, 434, 361, 359, 374, 489, 581, 649, 703, 770, 830,
        859, 921, 954, 1010, 1077, 1119, 1143, 1177, 1175, 1179, 1198, 1191, 1176, 1167, 1137, 1137, 1117, 1085, 1060, 1108, 1086, 1011, 964, 946],
}
FULL = sum(HOLDS.values())
TOTAL = [sum(held) for held in zip(*HELD.values(), strict=True)]
SHARE = [held / FULL for held in TOTAL]
GAINED = [after - before for before, after in zip(TOTAL, TOTAL[1:])]     # what the week from each Monday to the next brought

LOWEST, HIGHEST = TOTAL.index(min(TOTAL)), TOTAL.index(max(TOTAL))
GAINED_MOST, LOST_MOST = GAINED.index(max(GAINED)) + 1, GAINED.index(min(GAINED)) + 1     # the Monday at the end of that week

#: A kind of plant by its official name, and the GWh it gave in 2025 and in 2024. What pumps took to fill the lakes is below zero.
YEAR = {
    "Laufkraftwerke": (16326, 19403),
    "Speicherkraftwerke": (21159, 28934),
    "Kernkraftwerke": (18379, 22983),
    "Thermische Kraftwerke": (3549, 3602),
    "Windkraftanlagen": (161, 171),
    "Photovoltaikanlagen": (7948, 5961),
    "Verbrauch der Speicherpumpen": (-5215, -4817),
}
LONGEST = "Konventionell-thermische Kraft- und Fernheizkraftwerke (nicht erneuerbar)"
#: What two reactors gave, in GWh: one stood still for two years and gave nothing, and one was shut, and has no figure from then on.
REACTORS = {"Beznau I": {2016: 0, 2017: 0, 2018: 2452, 2019: 2815, 2020: 2747}, "Mühleberg": {2016: 2959, 2017: 2991, 2018: 2949, 2019: 3085, 2020: None}}

NONE = "\N{EN DASH}"
# A sixth of an em, held on both sides from breaking: a face may have the narrow no-break space in one weight and next to none of it in another.
THIN = "\N{WORD JOINER}\N{SIX-PER-EM SPACE}\N{WORD JOINER}"
MONTHS = "January February March April May June July August September October November December".split()


def of(values, week: int):
    """What a list of weeks has for one of them, and nothing for a week with no reading."""
    return values[week] if week < len(values) else None


def share(week: int, region: str | None = None) -> float | None:
    """How full the lakes were, all of them or a region's."""
    if region is None:
        return of(SHARE, week)
    held = of(HELD[region], week)
    return None if held is None else held / HOLDS[region]


def grouped(number: float | None) -> str:
    """A whole number with a thin space between its thousands, its own minus, and a dash for none."""
    return NONE if number is None else f"{number:,.0f}".replace(",", THIN).replace("-", "\N{MINUS SIGN}")


def percent(part: float | None, places: int = 1, sign: str = "") -> str:
    return NONE if part is None else f"{100 * part:{sign}.{places}f}".replace("-", "\N{MINUS SIGN}") + " %"


def day(week: int) -> str:
    return f"{MONDAYS[week].day} {MONTHS[MONDAYS[week].month - 1]}"


#: The first Monday of each month: its place among the weeks.
FIRSTS = [next(week for week, monday in enumerate(MONDAYS) if monday.month == month) for month in range(1, 13)]
