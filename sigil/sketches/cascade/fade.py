"""A color on its way: what is handed on while it goes over, what reads it as it is, and a child that has a time of its own."""

from sigil import Frame, Graphics, kit, use_frame
from sigil.color import css, mix, rgba
from sigil.elements import Tree, box, row, rule, text
from sigil.motion import ease
from sigil.page import Page, div, p
from sigil.signals import computed, signal

FADE, EASING = 0.9, "quad-out"                  # how many seconds a color takes to go over, and how
INK, RED, PAPER, FIELD = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.background, kit.PALETTE.cell

SHEET = [
    rule(".card", height=360, padding=(24, 24, 22), justify_content="space-between", background=FIELD, color=INK, transition=f"color {FADE}s {EASING}"),
    rule(".card.lit", color=RED),
    rule(".percent", font_size=190, font_weight=700, letter_spacing="-0.04em", line_height=0.8, padding=(8, 0, 0), font_variant_numeric="tabular-nums"),
    rule(".swatch", width=74, height=74, background="currentcolor", padding=8, justify_content="flex-end"),
    rule(".band", flex_grow=1, padding=(8, 12), justify_content="flex-end", background=PAPER, transition=f"background {FADE}s {EASING}"),
    rule(".band.lit", background=INK),
    rule(".ring", width=150, height=150, border_radius=75, border=(24, "solid", INK)),
]


def _share(second: float) -> float:
    return ease(EASING)(min(1.0, max(0.0, second / FADE)))


def _is_dark(color) -> bool:
    red, green, blue, _ = rgba(color)
    return 0.2126 * red ** 2.2 + 0.7152 * green ** 2.2 + 0.0722 * blue ** 2.2 < 0.18


def card(is_night):
    """One card that is told its color once, a ring that is told in every frame what the card has come to, and words that choose by it.

    Whatever is inside the card is handed the color as it is on its way. What
    is not reads it: ``computed_style`` answers with the color of this frame.
    """
    way = signal(0.0)
    ring, spoken = box(classes="ring"), text("", font_size=12, color=INK)
    words = text("These words are dark or light by what the field under them has come to.", font_size=13)
    band = box(words, classes=["band", {"lit": is_night}])

    @use_frame
    def read(frame: Frame):
        color = told.computed_style.color
        way.set((color[0] - rgba(INK)[0]) / (rgba(RED)[0] - rgba(INK)[0]))
        ring.border_color = color
        spoken.content = f"ring.border_color = {css(color)[:7]}"
        words.color = PAPER if _is_dark(band.computed_style.background) else INK

    def swatch(name: str, color=None):
        return box(text(name, font_size=12, color=PAPER), classes="swatch", **({} if color is None else {"background": color}))

    told = box(
        row(box(text(computed(lambda: f"{way():.0%}"), classes="percent"), text("of the way over, in the color it is about", font_size=16), gap=14),
            box(ring, spoken, gap=12, align_items="center"), justify_content="space-between", align_items="flex-start"),
        row(swatch("before", INK), swatch("now"), swatch("after", RED), band, gap=12),
        classes=["card", {"lit": is_night}])
    return told


def way_over(since):
    """Every color it has on the way: as high as it has come, in the color it is then."""
    def colors(pen: Graphics, field):
        pen.no_stroke()
        now = min(1.2, since())
        for left in range(int(field.left), int(field.right)):
            second = field.x.invert(left)
            color, top = mix(INK, RED, _share(second), "srgb"), field.y(_share(second)) + 1
            pen.fill(color if second <= now else mix(color, PAPER, 0.78, "srgb"))
            pen.rect(left, top, 2, field.bottom - top)

    return kit.chart(_share, colors, at=computed(lambda: min(1.2, since())), x=(0, 1.2), y=(0, 1), x_ticks={0: "0", FADE: f"{FADE} s"},
                     y_ticks=(0, 0.5, 1), y_tick_format=".0%", height=360)


def _came(until: float = 1.0) -> dict[str, list[tuple[float, float]]]:
    """How far a color has come at a child that states the time its parent does, asked of a tree and of a page made alike."""
    timed = "color 0.4s linear"

    def on_tree(ink: str):
        return box(text("x", key="child", transition=timed), color=ink, transition=timed)

    def on_page(ink: str):
        return div(p("x", classes="child"), classes="parent", color=ink)

    tree, page = Tree(9, 9), Page(9, 9, stylesheet=f".parent, .child {{ transition: {timed} }}")
    came: dict[str, list[tuple[float, float]]] = {"tree": [], "page": []}
    for ink in ("#000000", "#ffffff"):
        tree.render(on_tree(ink))
        page.render(on_page(ink))
        tree.update(0)
        page.update(0)
    for step in range(round(until * 50) + 1):
        second = step / 50
        tree.update(second)
        page.update(second)
        came["tree"].append((second, rgba(tree.find("child").inherited["color"])[0]))
        came["page"].append((second, rgba(page.style(".child", "color"))[0]))
    return came


def of_its_own():
    return kit.chart(_came(), marked="page", x=(0, 1), y=(0, 1), x_ticks={0: "0", 0.4: "0.4 s", 0.8: "0.8 s"}, y_ticks=(0, 0.5, 1), y_tick_format=".0%",
                     names_at={"tree": 0.2, "page": 0.6}, height=332)
