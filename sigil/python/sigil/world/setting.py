"""What a scene states beside the things in it: the light from all round it, what lies behind it and how it is seen."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from .materials import Texture, _is_drawing
from .surroundings import Environment, environment
from .values import _brightness, _color, _hex, _read_color
from .wearing import Wearing

__all__ = ["READ", "SAMPLES", "TONEMAPS", "UNSTATED", "lowered", "samples_at", "setting_described", "settled"]

#: How light brighter than a screen can show may be brought into range. ``reinhard`` takes red, green and blue each on
#: its own, which pales a bright colour, and ``reinhard-luminance`` how bright the colour is, which keeps its hue;
#: ``neutral`` is the Khronos group's curve, which leaves a colour nearly as it is until it nears white.
TONEMAPS = ("none", "reinhard", "reinhard-luminance", "aces", "agx", "tony", "neutral")


def _tonemap(_: str, tonemap: object) -> str:
    if tonemap not in TONEMAPS:
        raise ValueError(f"{tonemap!r} is not a tonemap: use {', '.join(TONEMAPS)}")
    return tonemap


def _exposure(_: str, exposure: Any) -> float:
    if not 0 < exposure < math.inf:
        raise ValueError(f"a scene's exposure is more than 0, not {exposure!r}")
    return float(exposure)


#: In how many places of a pixel a scene may be looked at.
SAMPLES = (1, 4, 16)

#: The most pixels a frame may have to be looked at in sixteen places each without being told to, for it takes the
#: device's memory for four frames of its size. A display four thousand pixels wide has fewer.
_REFINED = 4096 * 2048


def _samples(_: str, samples: Any) -> int:
    if samples not in SAMPLES or isinstance(samples, bool):
        raise ValueError(f"a scene looks at each pixel in {', '.join(map(str, SAMPLES[:-1]))} or {SAMPLES[-1]} places, "
                         f"not {samples!r}: leave samples out for as many as its edges need")
    return int(samples)


#: How each setting is read, by its name. The background is read with the environment beside it, by :func:`settled`.
READ = {
    "ambient_intensity": lambda name, amount: _brightness(name, amount, "candela per square metre"),
    "ambient_color": lambda _, color: _read_color(color),
    "ambient_ground_color": lambda _, color: _read_color(color),
    "environment": lambda _, around: around if isinstance(around, Environment) else environment(around),
    "exposure": _exposure,
    "bloom": lambda _, strength: float(strength),
    "tonemap": _tonemap,
    "samples": _samples,
}

#: What each setting is where nothing is said of it.
UNSTATED: Mapping[str, Any] = {
    "background": None, "ambient_intensity": 80.0, "ambient_color": "white", "ambient_ground_color": None,
    "environment": None, "exposure": 1.0, "bloom": None, "tonemap": "tony", "samples": None,
}


def settled(given: Mapping[str, Any]) -> dict[str, Any]:
    """Every setting of a scene from those that are given, ``None`` saying nothing, or a refusal of what does not go together."""
    given = {name: value for name, value in given.items() if value is not None}
    # Each is read in the order they stand in, so that of several that cannot be the same one is refused every time.
    stated = {name: read(name, given[name]) for name, read in READ.items() if name in given}
    around = stated.get("environment")
    if around is not None:
        tinted = "ambient_color" in stated and _color(stated["ambient_color"])[:3] != (1.0, 1.0, 1.0)
        beside = [name for name in ("ambient_intensity", "ambient_color", "ambient_ground_color")
                  if (tinted if name == "ambient_color" else name in stated)]
        if beside:
            raise ValueError("a scene's environment is all of the light around it, in place of the ambient light: "
                             f"drop {' and '.join(beside)}, or drop environment")
        stated["ambient_intensity"] = None
    if "background" in given:
        stated["background"] = _seen(given["background"], around)
    return {**UNSTATED, **stated}


def _seen(background: Any, around: Environment | None) -> Any:
    """What is seen where no object is: a colour as it was given, or the scene's own environment."""
    if not (isinstance(background, Environment) or _is_drawing(background)):
        return _read_color(background)
    if around is None:
        raise ValueError("a background that is a panorama is the scene's environment, seen: "
                         "give the same one as scene(environment=...)")
    # A drawing given on its own says nothing of how fine it is, how bright it is or how far it is turned.
    if isinstance(background, Environment):
        same = around._is(background)
    elif isinstance(background, Texture):
        same = background._identity() == around.texture._identity()
    else:
        same = background is around.texture.source
    if not same:
        raise ValueError("a scene has one panorama, its environment, and this background is another: "
                         "give both the same one, or a background that is a colour")
    return around


def lowered(setting: Mapping[str, Any], wearing: Wearing) -> dict[str, Any]:
    """The settings of a scene, settled, as the renderer takes them, the panorama among what ``wearing`` has ready."""
    background, brightness, ground = (setting[name] for name in ("background", "ambient_intensity", "ambient_ground_color"))
    ambient: dict[str, Any] = {"color": _color(setting["ambient_color"]), "brightness": 0.0 if brightness is None else brightness}
    if ground is not None:
        ambient["ground"] = _color(ground)
    surrounded = isinstance(background, Environment)
    stated = {
        "background": ((0.0, 0.0, 0.0, 1.0) if surrounded else (0.0, 0.0, 0.0, 0.0) if background is None
                       else _color(background)),
        "ambient": ambient, "exposure": setting["exposure"], "bloom": setting["bloom"], "tonemap": setting["tonemap"],
    }
    if setting["environment"] is not None:
        stated["environment"] = wearing.environment(setting["environment"], surrounded)
    return stated


def samples_at(setting: Mapping[str, Any], scale: float, width: int, height: int) -> int:
    """In how many places each pixel of a scene, settled, is looked at in a frame of ``scale`` pixels a unit.

    Unless the scene says it is enough for a unit to be seen in sixteen:
    where a unit is two pixels wide or more, four in each are that many. A
    frame of too many pixels has four in each too.
    """
    return setting["samples"] or (16 if scale < 2 and width * height <= _REFINED else 4)


def setting_described(setting: Mapping[str, Any]) -> str:
    """The settings of a scene, settled, as one line of text."""
    background, around = setting["background"], setting["environment"]
    said = "none" if background is None else "its environment" if isinstance(background, Environment) else _hex(background)
    ground = setting["ambient_ground_color"]
    notes = [f"background {said}", around.describe() if around is not None else
             f"ambient {_hex(setting['ambient_color'])} {setting['ambient_intensity']:g}"
             + ("" if ground is None else f" over {_hex(ground)}"), f"tonemap {setting['tonemap']}"]
    if setting["exposure"] != 1.0:
        notes.append(f"exposure {setting['exposure']:g}")
    if setting["bloom"] is not None:
        notes.append(f"bloom {setting['bloom']:g}")
    if setting["samples"] is not None:
        notes.append(f"samples {setting['samples']}")
    return "scene " + ", ".join(notes)
