## A sheet that is finished: `sigil.finishing`

`sigil.finishing` prints on paper: ink, foil stamped by a die, leaf laid by
hand, varnish, and the sheet itself pushed up or down. It is an extra,
imported by its own name. `sheet(...)` is a material, which a plane of a
scene wears, and it is given stamps, each a die and its finish. This drawing,
in gold foil, on cotton paper, is `plane(4.4, 1.1, material=sheet((title, FOIL)))`.

A page of `sigil.elements` is finished by its colours, as a printer's artwork
is, where a foil is a spot colour. Style the page as any other, with a
colour of its own for each finish, and say once for the whole sheet what
each colour is:

```python
from sigil import kit
from sigil.elements import Tree, box, rule, span, text
from sigil.finishing import BLIND_EMBOSS, FOIL, sheet
from sigil.world import World, camera, lumens, plane, rect_light, scene

GILT, PRESSED = "#d9a520", "#c8c2b2"

page = Tree(480, 300, padding=30, gap=14, font_size=17, color="#1c1b18", stylesheet=[
    rule(".title", color=GILT, font_size=44, line_height=1.1),
    rule(".panel", background=PRESSED, border_radius=8, padding=12),
    rule(".framed", border=(2, "solid", GILT), padding=12),
])
page.render([
    text("In the beginning", classes="title"),
    text("A paragraph of ink, and ", span("these words of it in foil", color=GILT), ".", classes="framed"),
    box(text("On a panel that is pushed up."), classes="panel"),
])

lamp = rect_light((2, 1, 5), width=2, height=5, intensity=lumens(900, 5, width=2, height=5))
world = World(480, 300)
world.render(scene(
    plane(4.8, 3, material=sheet((page, {GILT: FOIL, PRESSED: BLIND_EMBOSS}), density=2)),
    kit.three_point(), lamp, camera((0, 0, 8), orthographic=3),
))
```

- What is drawn in a colour that is named is finished so, whatever states it: a
  class, a selector, an element it is inherited from, a `var`, a `span`, a
  border, a background, or a `canvas` that draws in it. So one element may have
  its border in foil and its text in ink. The rest is printed as the page
  shows it, in ink. The page on its own is the proof: it is drawn in the
  same colours on any surface
- A colour is a finish only where it is the same colour, its alpha too, however it is
  written: `"gold"` is `"#ffd700"`, and `"#ffd70080"` is another ink. Two finishes
  of one gold are two golds of the page, a shade apart. A page that has none of the
  colours named, or has one that is a digit away from one of them, is warned of when it
  is first printed. One dictionary may serve every page of a sketch, whichever of its
  colours each has
- A die that is no page is a `Path`, or any drawing, which touches the sheet as
  far as it is opaque, whatever its colours. A path has no sheet round it, so
  `sheet((outline, FOIL), width=900, height=590)` says how large that is.
  Stamps are laid in the order given, and a list of them is laid as if each was
  given: `sheet(stamps, (page, {GILT: FOIL}))`

| Finish | What it is |
| --- | --- |
| `INK` | ink that sank into the sheet |
| `METALLIC_INK` | flakes of bronze in a varnish, which shine and never mirror |
| `FOIL` | metal pressed on by a hot die, which breaks over the valleys of a grain |
| `RAISED_FOIL` | foil over an embossing die |
| `FILMED_FOIL` | silver foil under a clear film that has colours |
| `CLAY` | the raised red ground that leaf is laid on, left bare |
| `MATT_LEAF`, `BURNISHED_LEAF` | leaf laid in squares over that clay, as it is laid and once it was rubbed to a mirror |
| `VARNISH` | a gloss on one place, best over a dark ink |
| `BLIND_EMBOSS`, `DEBOSS` | the sheet pushed up, and down, with nothing printed |

Each is a `sigil.finishing.Finish`, and `dataclasses.replace` makes another:
`replace(FOIL, color="#d98a5f")` is copper, `replace(FOIL, reach=0.2)` is pressed
harder and breaks less, which small type wants, `replace(INK, color="#8a1c1c")` is
red, and `replace(BURNISHED_LEAF, leaf=30, seed=4)` lays smaller leaves that tear
elsewhere, over clay of another colour where `clay="#c79a3a"` is said. `skin=` is what the
face of a film is shaped as, by a name, or by a shader of `sigil.fills` that is half grey
where the face is level. Heights are in units of the drawing and amounts from 0 to 1. What a finish
leaves unsaid leaves the sheet as it was, so foil on an embossed panel lies as high as
the panel, and an emboss over foil is foil still.

`stock=` is the paper: `COTTON` unasked, `SMOOTH`, on which foil hardly breaks,
or `LAID`, with the lines of the wires it was lifted on. Each is a
`sigil.finishing.Stock`: `replace(COTTON, color="#1a1c22")` is a black one,
`tooth=` how many units its peaks stand over its valleys, and `grain=` a drawing
of the heights of a sheet of your own. `density=2` draws the sheet twice as fine, for
one that is seen close to.

A sheet is a material like any other. Each of its drawings is there to be read or
handed to `material()` by hand, `sheet(...).normal_texture`, and
`replace(sheet(...), roughness=0.4, roughness_texture=None)` changes one.
A metal mirrors what is round it, so give the scene an `environment` and a lamp with a
face, and move the lamp or the sheet: foil that is still is a brown. `kit.studio`, given a
`rect_light` of its own before the sheet, is such a scene. Foil that mirrors the lamp is as
light as pale paper and its letters are lost on it, so lines that are to burn are
stamped on a dark stock or over a solid of dark ink. A varnish is seen best where the ink
under it is dull and not quite black: its words are darker than that until the lamp is
mirrored in them, and `replace(sheet(...), clearcoat_roughness=0.1)` makes that lamp larger.

A sheet is drawn once and kept. A page on it that changed is gone through again, once
for each amount its finishes differ in: seven times where all of it is ink, twelve with foil
or an emboss, and one more for leaf, for a varnish and for a film. So a page that moves in
every frame costs that many paintings of it in each. A lamp or a sheet that moves costs none.
Whatever function draws on the page, that of a `canvas`, a step of a `paint` or a `move`, is run
once for each of those amounts too, so it has to draw the same every time it is run: by the time
or by a value of the sketch, and not by a count it adds to as it draws, or its colour is printed in
one place and its metal in another.

Its limits:

- An emboss is lit as raised and stays flat, so it throws no shadow, and no foil is
  a grating, which parts light by ruled lines.
- What a page draws in no plain colour, a gradient, an image, a composition such
  as a pattern of `sigil.fills`, and an element with a `filter`, a `backdrop_filter`, a
  `mask_image`, a `mix_blend_mode` or a `blur` with all it holds, is ink, though a colour of a
  finish is in it. It is printed as the page shows it, so a composition behind an element is as
  large as its box there too. An effect that does nothing, `filter="none"` or a `blur` that
  has come to rest at 0, takes no finish away.
- A shadow is ink whatever casts it, sharp or soft, `box_shadow`, `text_shadow`,
  `paint.shadow`, `paint.bevel` or the `shadow=` of a `pen.layer`. A line of foil beside
  letters is another text in that colour, moved. A `pen.layer(shadow=)` round what a finish of
  no colour presses, as `BLIND_EMBOSS` does, casts nothing.
- On a `canvas` a drawing made before and laid there by `pen.draw` is ink: call the function
  that draws it with the pen of that canvas, and its colours are seen. A colour for each of
  many, given to `pen.lines` or `pen.instances`, is ink as well, where the colour of the pen
  itself is finished, and so is a letter that is given a `tint`.
- The `background` of a `span` is ink too, whatever its colour, and only the `color` of a
  span has a finish. A ground of foil behind words is the `background` of an element.
- A line of a `text_decoration` and the marks of a `text_emphasis` that are given a colour
  of their own, and the spans of a `text.layout` that a `canvas` draws, put that colour
  itself into every drawing of the sheet, as if it were an amount, so a red underline comes
  out part metal and leaning. They are meant to be ink like all else that has no finish:
  a test should assert that under such a line there is no metal and the sheet faces as it
  does under the letters. Leave them in the colour of their text, whose finish they have.
- An element whose `paint` has a step that paints what it holds in its own way, as
  `kit.ticker` does, is refused, since the colours in it are not seen. Such a tree is
  given one finish.
- A face that leans and a film that thickens do so over the box of an element, over all the
  letters of a span and over the whole of a drawing, not letter by letter, and leaf lies the
  same way in every element of one finish. A path has its own, and so has an initial that is
  a span.
- A finish says how far a film reaches down into the grain, and where a die is soft at its edge or something clear lies over it that is
  mixed with nothing, which is taken for a film that holds everywhere. So foil with a `VARNISH` over it is bare in fewer places than
  without, and a hairline of foil on a rough sheet, drawn in few pixels, is whole where a broad one breaks. A test should assert that
  as much of a foil is bare under a varnish as without it. Until then varnish what is not foil, and draw small type at a higher `density`.
- A varnish takes a part of what it lies on away: under `VARNISH` a film is drawn a tenth thinner, which is another colour. It was meant
  to lie over it and change nothing beneath but how dark that is. A test should assert that the
  `iridescence_thickness_texture` is the same with a varnish over it as without.
- A varnish faces as its own edge does and not as the sheet beneath, so over an emboss its shine is that of a flat sheet. It was meant to
  go up and down with it. A test should assert that across the edge of a `BLIND_EMBOSS` under a `VARNISH` the
  `clearcoat_normal_texture` leans as the `normal_texture` does. Until then `replace(made, clearcoat_normal_texture=made.normal_texture)`,
  which has the grain in it too.
- Where a film breaks only its colour, its metal and its roughness are gone: the thickness of a `FILMED_FOIL` is there in the holes as
  well, and foil over a varnish takes the coat from them. What shows in a hole was meant to be what lay there before. A test should
  assert that in the holes of a foil stamped over a `VARNISH` the `clearcoat_texture` is white.
- A finish of no colour that is told a `roughness`, `replace(DEBOSS, roughness=0.1)`, leaves the sheet as rough as it was and says
  nothing. It was meant to polish it, as a warm die does, or to be refused as other words without a colour are. A test should assert the
  one or the other. Until then give it the colour of the paper.
- Whether the laps of leaf stand up is read from whether it has an `anisotropy`, so a `BURNISHED_LEAF` told `anisotropy=0` for an even
  shine has its laps back. The one was meant to have no part in the other. A test should assert that the `normal_texture` of the two
  is the same.
- A `grain=` that is a `Graphics` smaller than the sheet lies once in its corner, and past it the paper counts as all valley, where foil
  does not hold. It was meant to be laid over the whole sheet. A test should assert that foil on a sheet with a white grain of any size
  is metal all over. Until then draw it as large as the sheet, or give a `shader`, which is stretched over it.
- The edge of what is `struck` is seen as a flight of steps at a high `density`, from about 24, since a height has 256 levels and is asked
  at one pixel to either side, where a `raised` one is asked at several. It was meant to be as smooth. A test should assert that across a
  struck edge at 24 the `normal_texture` leans one way and back once. Until then draw the sheet in more units, not in more pixels.
- A `Stock` whose `color` is a drawing raises an error about what can be gone through, with no word of `color`. It was meant to say that a
  paper has one colour. A test should assert that the message names it.
- A height is over the sheet and not over what is there: a panel pushed down inside one
  pushed up goes down past the sheet.

