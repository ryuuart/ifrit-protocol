# A drawing as a surface: `sigil.surface`

A material's maps are drawings, and `sigil.surface` makes them from the
drawing the material wears, so it is painted once and lit as more than a
flat print. `sigil.surface.relief` is the whole of it in one call: a
material whose drawing stands out of the plane that wears it.

```python
from dataclasses import replace

from sigil import Graphics, kit
from sigil.surface import amount, relief
from sigil.world import World, fit_camera, plane, scene

title = Graphics(480, 240)
title.fill("#efb87e")
title.text("Relief", 90, 150, font_size=100, font_weight=800)

# What is drawn is metal, and smoother than what it is drawn on.
plated = replace(relief(title, background="#6f6a5e"), metallic_texture=amount(title),
                 roughness_texture=amount(title, outside=0.9, inside=0.4))

world = World(480, 240)
world.render(scene(
    plane(4.8, 2.4, material=plated),
    kit.three_point(),
    fit_camera(2.4),
))
```

- `sigil.surface.relief(drawing, depth=, shoulder=, mode=, background=)`
  raises what is drawn `depth` units over its `background`, or sinks it
  when `depth` is less than 0. Each edge is rounded by a blur whose
  standard deviation is half the `shoulder`, so most of the slope lies
  within a shoulder of where the edge was. It is a `Material`, whose
  `relief`, `relief_depth` and `relief_shoulder` these are, and
  `dataclasses.replace` makes a variant with any of it changed
- `sigil.surface.amount(drawing, outside=, inside=)` is a map of one amount:
  what a material takes as `metallic_texture` or `roughness_texture`, as
  `clearcoat_texture` or as another amount of a layer
- `sigil.surface.brushed(drawing, shoulder=, mode=)` is a map of metal
  brushed along what is drawn, which a material takes as its
  `anisotropy_texture`: along a stroke, round a ring. An outline is looked
  for up to a `shoulder` away, so half the width of the widest stroke takes
  in the whole of it, and the radius of a disc brushes it round to a small hub
  in its middle, where every way meets and the shine is round. Where nothing is
  drawn the shine is not drawn out
- `sigil.surface.height(drawing, shoulder=)` is a drawing of heights, and
  `sigil.surface.normal(heights, depth=)` the normal map of any drawing of
  heights, a generated fill among them, which a material takes as
  `normal_texture`. That is glTF's normal map, green toward the top, so
  one made elsewhere is worn as it is, as an image. A surface has a
  `relief` or a `normal_texture`, not both

What counts of a drawing is CSS's `mask-mode`: `mode="alpha"`, the
default, is what is drawn, whatever its colour, and `mode="luminance"` is
what is light, for a drawing that covers its whole surface, as a page with
a background does.

A map is a composition. It is as large as the makers in it, so it goes
straight to a material; one of a generated fill alone is given a size,
`texture(normal(fills.turbulence("black", "white")), 480, 240)`, and
`texture(title, density=2)` makes every map of a relief as fine as the
drawing. A map holds 256 levels, so a slope that is long and gentle and
deep shows them as contours under a glancing light.

## Known limits

- `sigil.surface.brushed` answers the way of the brush, and a material draws its shine
  out that way, where a scratch throws light out across itself. So a disc brushed round
  is lit to the left and the right of its middle under a lamp that stands toward the
  top, and is dark on the line toward the lamp, and a stroke brushed along itself
  shines where it runs toward the lamp. It was meant to look as brushed metal does,
  which is lit on that line and where a stroke lies across it. A test should assert that
  a disc in `anisotropy_texture=brushed(disc, shoulder=...)`, seen from straight
  before it under a `directional_light` from in front and above, is brighter halfway up
  from its middle than halfway to the side. Until then turn it by
  `anisotropy_rotation="90deg"` beside the texture.
- A `relief_depth` that is no finite number and a `relief_shoulder` below 0 are taken by
  `material`: the first leaves the whole surface dark and the second is as if it were 0, where
  `surface.relief` refuses each by its name. They were meant to be refused as there. A test should assert that
  `material(relief=drawing, relief_depth=math.nan)` and one with a `relief_shoulder` of -4 are
  a `ValueError` that names the word. Until then see to a depth that is worked out.
