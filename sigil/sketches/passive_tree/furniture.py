"""What lies over the tree on the screen: whose tree it is, the points that are left, the search, what giving back costs, and
the hand of the player."""

from sigil import Gradient, Path
from sigil.color import with_alpha
from sigil.elements import box, canvas, row, text
from sigil.motion import smoothstep
from sigil.signals import computed, when

from .choosing import choice_at, choice_middle
from .metal import FRAMES
from .page import DISPLAY, NOTE, WORDS, points
from .pictures import ATTRIBUTES
from .screen import HEIGHT, WIDTH
from .tree import SKILLS

COUNTER, SEARCH, WHOSE = (WIDTH - 254, 14, 240, 152), (WIDTH - 254 - 344, 14, 332, 40), (14, 14, 316, 40)
PLATES = COUNTER, SEARCH, WHOSE


def placed(plate):
    left, top, wide, tall = plate
    return {"position": "absolute", "left": left, "top": top, "width": wide, "height": tall}


def whose(beginning, level, colors):
    return row(text("Passive Skills", color=colors.cream, font_size=WORDS), text(f"{beginning}, level {level}", font_size=NOTE),
               justify_content="space-between", classes="plate", padding="0 12px", align_items="center", white_space="nowrap", **placed(WHOSE))


def counter(spent, pools, hand, colors):
    """The points that are left, what is spent of each purse of them, and the mark that would explain it."""
    def purse(label, name, color):
        return row(text(label, color=color, font_size=WORDS, flex=1),
                   text(computed(lambda: f"{spent()[name]}"), color=colors.cream, font_size=WORDS),
                   text(f"of {pools[name]}", font_size=NOTE, width=42, text_align="right"), align_items="baseline", gap=5,
                   padding="0 8px", background=computed(lambda: with_alpha(color, 0.17) if hand() == name else "#00000000"))

    help_mark = box(text("i", font_size=NOTE, font_style="italic", color=colors.ash, line_height=1), width=18, height=18, border_radius=9,
                    border=(1, "solid", colors.faint), align_items="center", justify_content="center", margin="0 6px 0 0")
    return box(row(box(row(text("Points left", font_size=WORDS, color=colors.cream), help_mark, gap=7, align_items="center"),
                       text(computed(lambda: f"{spent()['common']} of {pools['common']} spent"), font_size=NOTE)),
                   text(computed(lambda: str(pools["common"] - spent()["common"])), font_size=DISPLAY, color=colors.cream, line_height=1),
                   justify_content="space-between", align_items="center", padding="0 8px 5px"),
               purse("Weapons I", "first", colors.first), purse("Weapons II", "second", colors.second), purse("Calling", "calling", colors.ash),
               classes="plate", padding="8px 5px 7px", justify_content="space-between", **placed(COUNTER))


def search(word, whole, in_view, found, colors):
    """The word as it is written, and once it is, how much of the tree has it: of all that is found, what is in view."""
    def lens(pen):
        pen.no_fill()
        pen.stroke(colors.ash)
        pen.stroke_width(1.5)
        pen.circle(6.5, 6.5, 4.9)
        pen.line(10.2, 10.2, 14.6, 14.6)

    return row(canvas(lens, width=16, height=16),
               row(text(computed(lambda: word() or "Search"), color=computed(lambda: colors.cream if word() else colors.quiet), font_size=WORDS, white_space="nowrap"),
                   box(width=1, height=17, background=computed(lambda: colors.cream if word() else "#00000000")), gap=1, align_items="center", flex=1, overflow="hidden"),
               text(computed(lambda: (f"{in_view()} of {found} in view" if found else "on no card") if whole() else ""), font_size=NOTE, white_space="nowrap", flex_shrink=0),
               classes="plate", padding="0 12px", gap=10, align_items="center", **placed(SEARCH))


def refunding(seconds, play, price, purse, left, colors):
    """What giving back costs so far, in the coin of the game, under the medallion while it is done, and the coin that is left."""
    many = len(play.given_at)
    given = computed(lambda: sum(at <= seconds() for at in play.given_at.values()))
    paid = computed(lambda: seconds() >= play.applied)
    first = min(play.given_at.values(), default=play.round)
    return when(computed(lambda: seconds() >= first), lambda: row(
        text(computed(lambda: f"{points(given())} given back"), width=158, color=colors.cream, font_size=WORDS),
        text(f"{price} gold each", width=102),
        text(computed(lambda: f"{given() * price:,}"), color=colors.taken, font_size=WORDS, width=58, text_align="right"),
        text(computed(lambda: f"of {purse:,}" if not paid() else f"{purse - many * price:,} left"), width=84),
        box(text(computed(lambda: "Apply" if not paid() else "Applied"), color=computed(lambda: "#17120a" if paid() else colors.cream if given() == many else colors.quiet)),
            width=74, align_items="center", padding="3px 0", border=(1, "solid", "#6d5b3c"), background=computed(lambda: colors.taken if paid() else "#00000000")),
        classes="plate", position="absolute", top=HEIGHT - 58, left=left, width=REFUND, height=42, padding="0 14px", gap=10,
        align_items="center", white_space="nowrap"))


REFUND = 552


class Hand:
    """The hand of the player, going from one goal to the next, and to the attribute that is chosen on the way."""

    def __init__(self, play, view, apply_at):
        self.play, self.view, self.apply_at = play, view, apply_at

    def rim(self, one):
        """The tip lies at the rim of the skill it points to, so that it hides nothing of the picture."""
        x, y = self.view.to_page(SKILLS[one].at)
        away = (FRAMES[SKILLS[one].kind][0] + 22) * self.view.scale
        return x + away * 0.72, y + away * 0.72

    def at(self, time):
        def reach(place, goal, since):
            share = float(smoothstep(-0.3, 0.0, since))
            return tuple(from_ + (to - from_) * share for from_, to in zip(place, goal))

        play = self.play
        place = self.rim(play.gate)
        for aim in play.aims:
            place = reach(place, self.rim(aim.goal), time - aim.begins)
        for one, asked in play.asked_at.items():
            ends = asked + play.asking(one)
            if asked - 0.05 < time < ends + 0.3:
                middle = choice_middle(one)
                across, down = choice_at(one, list(ATTRIBUTES).index(play.chosen[one]))
                goal = self.view.to_page((middle[0] + across + 24, middle[1] + down + 24))
                place = reach(place, goal, time - asked - 0.45 * play.asking(one)) if time < ends else reach(goal, place, time - ends - 0.3)
        if time >= play.all_taken and play.given_at:
            place = reach(place, self.apply_at, time - min(play.given_at.values()))
        return place

    def draw(self, pen, time):
        pen.translate(*self.at(time))
        dart = Path.polygon([(0, 0), (5.2, 21), (9.1, 13.4), (17.5, 12)])
        pen.stroke("#0a0908")
        pen.stroke_width(2.8)
        pen.fill(Gradient.linear(0, 0, 13, 16, [("#fff4d8", 0), ("#b79b64", 0.55), ("#6b5733", 1)]))
        pen.path(dart)
        pen.stroke("#f8e6ca")
        pen.stroke_width(0.8)
        pen.path(dart)
