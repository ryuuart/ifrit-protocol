# Known limits

A limit of one subject is at the end of its page, under *Known limits*. What is here belongs to several pages, or to none.

- The colours CSS spells with `grey`, `grey` itself, `lightgrey`, `slategrey` and the four like them, are
  refused, where those with `gray` are taken. They were meant to be the same colours. A test should
  assert that `color.rgba("grey")` is `color.rgba("gray")`, and so each of the seven.
- Some refusals do not say what to write. `sigil.shapes.parametric` raises
  Python's own error for a function that answers no pair; `Path.transformed`
  raises NumPy's for a function that calls `math.sin`, where the numbers it is
  handed are arrays and `numpy.sin` is what to call; `sigil.curves.tube` calls a
  `Path` an "unhashable type", with no word of `curves.curve`; and a
  `corner_radius` of `"max(26px, 4px)"`
  or `"calc(26px + 4px)"` is called no length with no word that `"min()"`,
  in small letters, is the one function taken. `material(color=drawing)` says what a colour is
  written as, with no word of `color_texture`. `motion.spring` and the waves answer with Python's own error for
  a pair or a colour, which `motion.tween` takes, and an easing with NumPy's for an array; `time() * 2` said as `time * 2`, and
  `time > 1`, with Python's, and no word that a signal is called; `kit.meter(None)`, `kit.table(rows, left=10)`, `fills.dots(drawing)`
  and `fills.turbulence(("red", "3px"), "blue")` with Python's as well. A word that is none, as in `plot.label("a", 0, 0, anchor="left")`,
  is refused only as the plot is drawn, and `fills.distance(path, *stops, repeat="reflect")` is taken for
  `repeat=True`. `shapes.sector(inner_radius="50%")`, a share that is a number, answers with Python's error for a comparison, and
  `graphics.glyphs(layout, layout.glyphs)`, which takes the letters as `layout.rest` answers them, with one about the number of arguments. `brush.paint` and
  `brush.fill` with a gradient as the `color` say that it "is not iterable", with no word that a stroke is of one colour. Each was meant to name its
  argument and what it takes, and a test should assert that the message
  does.
- Light that covers nothing, a colour whose alpha is 0, is added to what lies beneath where a program makes it, and is lost
  as soon as a mask or a filter by colour takes it: a shader that answers `(0.5, 0.25, 0, 0)` lights a grey through `stack` and
  `filters.blur`, and not at all through `masks.mask(light, solid("white"))` or `filters.css(light, "brightness(1)")`. Both
  were meant to give back what they were given. A test should assert that each of the two draws the picture that the light alone
  does. Until then mask what the light is made from, or multiply it in a program of the sketch's own.
- The stock programs of `sigil.fills`, `sigil.filters`, `sigil.masks`,
  `sigil.surface` and `sigil.finishing` are drawn on a graphics device; a mask by alpha
  and a region of an image are the ones that need none.
- `finishing/sheet.py` shakes the way a sheet faces, by a level at most, with a `chance` of
  its own made of a sine of a large number, which each device rounds its own way, and
  `fills/patterns.py` has one of three whole numbers mixed as the library's `chance` is.
  Both were meant to be the one that a program calls without writing it. A test should
  assert that neither writes a `fn chance`. Every picture they draw changes with it, so
  it waits for a change of how they look.
- Nothing says what is under the pointer in a `sigil.page.Page` or in a scene that a
  `World` renders, and what is met on a body is a point of space, not one of the
  drawing the body wears.
