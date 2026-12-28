"""One picture kept in four ways, and then asked for more light and for less."""

import numpy as np

from sigil import kit
from sigil.elements import Element, box, image as shown_image, text
from sigil.io import image
from sigil.motion import keyframes
from sigil.signals import computed

from float_planes.drawing import picture, signed
from float_planes.light import linear, lit
from float_planes.planes import Planes

STORES = {
    "Halves": lambda light: light.astype(np.float16).astype(np.float32),
    "Whole numbers, 16 bits": lambda light: np.round(light.clip(0, 1) * 65535) / 65535,
    "Bytes along sRGB": lambda light: linear(np.round(lit(light) * 255) / 255),
    "Bytes of plain light": lambda light: np.round(light.clip(0, 1) * 255) / 255,
}
CODES = {"Halves": 'light.astype("<f2")', "Whole numbers, 16 bits": "(65535 * cut).round()", "Bytes along sRGB": "(255 * lit(cut)).round()", "Bytes of plain light": "(255 * cut).round()"}
BITS = {"Halves": 16, "Whole numbers, 16 bits": 16, "Bytes along sRGB": 8, "Bytes of plain light": 8}
GLASS = slice(206, 350), slice(300, 556)        # the edge of the window, with the stone beside it
DARK = slice(182, 214), slice(1268, 1325)       # the side of the near pier that no lamp reaches
ASKED = ((-7, 1, GLASS), (-3.5, 1, GLASS), (0, 1, GLASS), (7, 1, DARK), (7, 4, DARK))       # stops, how much its contrast is raised after, and of what
ROW = 308                               # through the middle of the rose
LOOP = 14


def _graded(light: np.ndarray, stop: float, contrast: float) -> np.ndarray:
    """Light as levels, more or less of it, with what is about the middle spread apart."""
    return np.clip((lit(light * 2.0**stop) - 0.53) * contrast + 0.53, 0, 1) if contrast > 1 else lit(light * 2.0**stop)


def section(planes: Planes, time) -> list[Element]:
    cells = [box()]
    for stop, contrast, where in ASKED:
        cells.append(box(text(f"{signed(stop, 1 if stop % 1 else 0)} stops" + (f", contrast × {contrast}" if contrast > 1 else ""), classes="at_side"),
                         text("the edge of the window" if where is GLASS else "the dark side of the near pier", classes="at_side small"), classes="tight"))
    for name, store in STORES.items():
        cells.append(box(text(name, classes="at_side"), text(CODES[name], classes="code"), classes="tight", align_self="center"))
        cells += [picture(_graded(store(planes.light[where]), stop, contrast), 124, pixelated=where is DARK) for stop, contrast, where in ASKED]
    crossing = box(*cells, display="grid", grid_template_columns="190px repeat(5, 1fr)", gap=8)

    light, wall = planes.light, planes.light[DARK][..., 1]
    row = light[ROW, 440:832].max(axis=1)
    going = keyframes([(0, 0), (2, 0), (4.5, -6.5, "cubic-in-out"), (10, -6.5), (12.5, 0, "cubic-in-out"), (LOOP, 0)])
    stops = computed(lambda: going(time() % LOOP))
    across = np.arange(440, 832)

    def shown(name: str):
        kept = STORES[name](light[176:440, 432:840])
        return shown_image(computed(lambda: image(lit(kept * 2.0 ** stops()))), width="100%", height=270, object_fit="cover")

    def lines():
        return {name: list(zip(across, lit(STORES[store](row) * 2.0 ** stops()))) for name, store in (("halves", "Halves"), ("bytes", "Bytes along sRGB"))}

    said = computed(lambda: f"exposure {signed(stops(), 1)} stops")
    levels = {name: len(np.unique(store(wall))) for name, store in STORES.items()}
    rows = [("brightest pane, times white", *(f"{store(light).max():,.1f}" for store in STORES.values())),
            ("darkest stone, times white", *(f"{store(light.max(axis=2).min()):.2g}" for store in STORES.values())),
            ("levels in the dark of that pier", *(f"{levels[name]:,}" for name in STORES)),
            ("bits in each number", *(BITS[name] for name in STORES)),
            ("bytes in all", *(f"{light.size * BITS[name] // 8:,}" for name in STORES))]
    return [
        crossing,
        text(f"Down: only the halves have the glass, since every whole number ends at white. Up: in the dark of the pier bytes of plain light have {levels['Bytes of plain light']} levels, "
             f"and bytes along sRGB {levels['Bytes along sRGB']}, which part into bands once the contrast is raised. Sixteen bits have {levels['Whole numbers, 16 bits']}, and no band is seen.", classes="found"),
        kit.columns(
            kit.figure(shown("Halves"), label="Kept in halves", code=said, caption="Taken down, the glass is there."),
            kit.figure(shown("Bytes along sRGB"), label="Kept in bytes", code=said, caption="Taken down, a burnt pane is a grey pane."),
            kit.figure(kit.well(kit.chart(computed(lines), marked="halves", y=(0, 1.1), y_ticks=(0, 0.5, 1), x_ticks=()), height=270, padding=16, place="stretch"),
                       label="One row of it through the rose, as shown", code=f"light[{ROW}]", caption="As levels of the screen, from black to white."),
            spans=(4, 4, 4)),
        kit.columns(
            kit.table(rows, heads=("the whole picture kept in", "halves", "16 bits", "bytes, sRGB", "bytes, plain"), marked=0),
            kit.figure(kit.well(kit.chart(_steps(), marked="halves", names_at={"halves": 3.2, "16 bits": -9.6, "bytes, sRGB": -4.8, "bytes, plain": -5.4}, x=(-14, 7), y=(-17, 1.5), x_ticks={-14: "−14", -7: "−7", 0: "white", 7: "+7"},
                                          y_ticks={0: "all of it", -3.32: "a tenth", -6.64: "1/100", -9.97: "1/1000"}), height=190, padding=16, place="stretch"),
                       caption="How large one step is beside the light it stands at, in stops from white. A half keeps its share all the way; a whole number loses it in the dark and ends at white."),
            spans=(7, 5))]


def _steps() -> dict[str, list]:
    """For each store the step from one number to the next, as a share of the number, over the light it can hold."""
    stops = np.linspace(-14, 7, 170)
    light = 2.0**stops
    halves = np.log2(np.spacing(light.astype(np.float16)).astype(float) / light)
    dark = stops <= 0
    level = lit(light[dark])
    curved = (linear(level + 1 / 255) - light[dark]) / light[dark]
    found = {"halves": list(zip(stops, halves)), "16 bits": list(zip(stops[dark], np.log2(1 / 65535 / light[dark])))}
    for name, step in (("bytes, sRGB", curved), ("bytes, plain", 1 / 255 / light[dark])):
        keep = step <= 2.2
        found[name] = list(zip(stops[dark][keep], np.log2(step[keep])))
    return found
