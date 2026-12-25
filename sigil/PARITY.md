# What the catalogue draws, and what is said here

The catalogue under `apps/grimoire/sketches` is the measure of this tree.
Its 216 sketches are written against the C++ libraries, most of them
studies that rebuild something that existed, and the aim is that every one
of them can be drawn here. This chapter is the ledger of how far that is:
what those sketches draw, how many of them draw it, and whether this tree
has the word for it.

**Keep it current.** A pass that changes what can be drawn moves the rows
it touches in the same commit: a thing that gained a word moves to the
table of what is said, and its name leaves the rows of
[each sketch](#each-sketch). A sketch written here that draws what one of
the catalogue's drew is entered under [written here](#written-here), and a
word it wanted that no row names under
[what the ports found](#what-the-ports-found).

**A row is not a feature owed.** It names something the catalogue draws
that is to be reachable here; it does not ask the library nearest to it
for a declaration. A thing is said when some library says it over a seam
this tree offers, and that library may be a crate or a package of its
own. Where no seam reaches a row, the seam is the work, and a seam is
judged by how many rows it closes without knowing any of them.

## The three states

- **Said**: one word here says it.
- **By hand**: there is no word, but a sketch can put it together from
  words that are here: a pen in a `canvas`, the glyphs of a layout, a few
  more boxes, plain Python. The sketch is longer for it.
- **Absent**: the mechanism is missing. Nothing a sketch can put together
  draws it.

One thing more is **set aside**: the catalogue draws it and this tree, on
purpose, does not, because it is better made elsewhere and brought in, or
written directly. It is no gap, and a sketch that reaches for it is counted
by the rest of what it reaches for. What is set aside has
[a table of its own](#what-is-set-aside).

A count is of the catalogue's sketches whose source spells one of the
words its row names; a sketch that is a directory counts once, over all
its sources. A count says how often a thing was reached for, not how much
of a picture it is. It sees only what a sketch spells itself: a kit piece
that drew a stroke or a grain for the sketch is counted as the kit piece.

## The whole

| Of the 216 sketches | |
| --- | ---: |
| every word is said | 165 |
| nothing is absent, and something is by hand | 34 |
| something is absent | 17 |

Of the 17, one thing is absent for 9, two for 6 and three for 2. Point
operators, which are set aside, are counted in none of these: 16 sketches
reach for them, 11 of those with every other word said, 2 with something by
hand and 3 with something absent.

139 of the 216 are [written here](#written-here). 56 of the sketches that
draw them want a word that no row above counts, told under
[what the ports found](#what-the-ports-found).

## What is absent

"Alone" is the sketches for which the row is the only thing absent.
What a scene's surroundings and a surface's layers still lack leads: 8
sketches dial the matte and the mirrored light of an environment apart, and
6 put a drawing on a layer of a surface. For 11 of the 17 everything absent
is in the scene: its surroundings and lights, the layers of its surfaces,
its materials, the textures another library holds. For 2 it is in the 2D
picture: an element turned in depth.

| What the catalogue's sketches draw | Their words | Sketches | Alone | What stands nearest |
| --- | --- | ---: | ---: | --- |
| The matte and the mirrored light of an environment dialled apart | an environment's `diffuse` and `specular` | 8 | 1 | `environment(intensity=)` turns both together |
| A drawing on a layer of a surface: a clear coat only where it says, a coat's own normals, brushing that follows an outline, several finishes on one page | `clearcoat` given a map, `clearcoatNormal`, `brushed`, finishes laid over one page | 6 | 0 | `clearcoat`, `anisotropy` and `sheen_color` are one amount over a whole material; a drawing says its colour, roughness, metal, relief and glow |
| One element turned in depth | `perspective`, `translateZ`, `preserve3d`; `rotateX` and `rotateY` on an element, not on a body of a scene | 3 | 2 | a transform is affine; a whole page can be what a plane in a world wears |
| A thin film's colours, and glass that splits colours | `iridescence`, `iridescenceIor`, `iridescenceThickness`, `dispersion` | 3 | 0 | `specular_color` tints what a surface mirrors with one colour; `ior` bends every colour alike |
| A light from one face of a disc | `diskLight` | 1 | 1 | `rect_light`, whose face is square, and the ball of a lamp's `radius` |
| Colour transforms through OCIO | `ocio::` | 2 | 2 | none |
| A texture another engine holds on the device, taken as it is | `importNative` | 1 | 1 | a frame takes a texture on its device as a source from a library bound in Rust, which is how another program's picture and a video's frames come in; nothing in Python makes one from another engine's |
| Substance materials | `substance::` | 1 | 1 | none |
| A body that casts no shadow under a light that casts them | `castShadow(false)` | 1 | 0 | `shadows` is a light's: every body in its way casts one, a see-through one too; bodies in a world of their own, laid over the lit one through a matte of what stands before them, cast none on it (`scene_surfaces`) |
| Compute passes on the device | `diligent::runtime` | 1 | 1 | a fragment program over a frame, and the last frame fed back |

## What is set aside

The catalogue draws these and this tree does not, on purpose. A row here is
not work waiting: nothing is to be built for it, and its sketches are not
counted as lacking it.

| What the catalogue's sketches draw | Their words | Sketches | Why it is set aside | What a sketch does in its place |
| --- | --- | ---: | --- | --- |
| Point operators: points made, moved and drawn by passes on the device | `pop::` | 16 | a system of point operators is not one this renderer can hold whole; what such a system makes is better encoded in a format of its own and brought in | the result made in another program comes in as a texture or as data; or the points are written directly: `sigil.physics` moves points on the CPU with NumPy and `graphics.instances` draws them in one call, and a fragment program of the sketch's own runs over a frame with the last frame fed back. `dart_flight`, `first_light`, `glow_trail`, `mesh_codecs`, `mesh_generators`, `scene_surfaces` and `yarn_marquee` are written here so |

## What is reached by hand

| What the catalogue's sketches draw | Their words | Sketches | How a sketch gets there |
| --- | --- | ---: | --- |
| Generated fills past the stock ones: a halftone that swells along a ramp, cellular noise, a stipple, a woven cloth | `halftoneRamp`, `stipple`, `cellular`, `clothTile` | 11 | a `shader` of the sketch's own |
| Washes that bleed past the outline they fill, and lines bent by a field of directions | `fillBleed`, `bleed` and `field` of a brush engine | 5 | under a `sigil.brush.fill`, many faint copies of the outline, its points moved by chance, multiplied in one layer; a bent line is a path stepped through `motion.noise` |
| The surroundings as a picture the sketch makes: a studio of soft boxes, a sky with a ground, six faces, two mixed, one shown blurred; ambient light beside them | `kit::environmentMap`, `EnvironmentMap::baked`, `fromFaces`, `fromCubeMap`, `withGround`, `crossfade`, `blur`; `hemisphereLight` beside an environment | 12 | a page, a pen or a `shader` paints the panorama `environment` takes, with what the ambient light would add painted into it; two are mixed in the picture; a blurred one is shown on a large `unlit` ball round the scene; a 2D program mirrors the same picture |
| Messages sent back, a WebSocket served, MIDI, Art-Net and shared memory | `Connection::send`, `reply`, `ws://:`, `midi:`, `artnet:`, `shm:` | 5 | a Python library of the sketch's choosing |
| Effects that reach inside a glyph: an axis of a variable font swept glyph by glyph, a program over a line that knows each glyph's box, a glyph changed without the text being set again | `variableAxisSweep`, `textFx::pass` | 5 | `font_variation_settings` of `Piece.draw`, and so of what a `move=` answers, in a text set once, or a `span` a letter where the room is to follow the axis (`axis_ripple`, `kinetic_card`); the text set again for any other change of a glyph; a `shader` handed the boxes `sigil.glyphs.split` answers, painted as a second drawing (`ember_decode`); one `graphics.instances` for each character, its mark the letter's outline (`matrix_rain`) |
| Edges of a box stroked with its corners left open | `edges` | 3 | a paint step that strokes the four lines |
| Outlines roughened, zigzagged, puckered or twirled | `Roughen`, `Zigzag`, `PuckerBloat`, `Twirl` | 3 | `sigil.paths.displace` moves an outline sideways by a function of the way along it, a sine for a zigzag or `motion.noise` for a roughened edge; puckered and twirled, the points of `Path.points` moved by a function of the sketch's own, and a path made of them |
| A light seen as a panel | `kit::visibleLight` | 3 | an `unlit` sheet of the light's size and colour where the light stands |
| Surfaces that add their light: flames with a soft foot, a pane that only adds its reflection, heat haze | `PlusLighter`, `depthFade`, `depthWrite`, `distortion` | 3 | the flames in a second world over black, the bodies before them `unlit` and black, laid over the first with `blend_mode="plus-lighter"`; a pane or a haze is a sheet with `transmission=1` and no thickness, a haze with a `normal_texture` of noise |
| Points scattered inside a region by chance or evenly | `path::sample`, `path::distribution` | 2 | points drawn by chance over the bounds and kept where `Path.contains` says they are inside, and for even ones where no point kept before is too near |
| A motif repeated along an outline, with a piece of its own at each corner | `brush::Pattern`, `CornerArt` | 1 | `sigil.arrange.along` the outline and a drawing put at each place by the pen; the corners from `Path.points` |
| Notes set in two small lines within a line | `warichuSplit` | 1 | an `InlineBox` keeps the room in a layout of `sigil.text`, and the note is a layout of its own of two lines, `text_wrap="balance"`, drawn where the box is; a note too long for its line is cut in two by hand |
| A break forced before a given paragraph of a flow | `startInNextFrame` | 1 | the text is given as two texts, the second begun in the next element (`threaded_story`) |

Of the 199 sketches for which nothing is absent, 165 have every word. With
generated fills past the stock ones said there are 171; with effects that
reach inside a glyph as well, 176; with messages sent back and served as
well, 181; and with washes that bleed and lines bent by a field as well,
186.

## What is said

| What the catalogue's sketches draw | Their words | Sketches | Here |
| --- | --- | ---: | --- |
| Boxes in rows, columns and grids, with gaps, padding and placed boxes | `column`, `row`, `gap`, `padding`, `absolute`, `inset`, `alignItems`, `justifyContent`, `flexGrow` | 187 | the layout settings of `sigil.elements`, which are CSS's box properties; CSS itself in `sigil.page` |
| The house's pieces: stage, comparison, well, section, readout | `kit::stage`, `comparison`, `well`, `section`, `cell`, `readout`, `formatted` | 155 | `sigil.kit`: `stage`, `section`, `comparison`, `figure`, `well` and `output` each answer an element, styled by class from the one stylesheet `kit.STYLESHEET`; a cell is a `figure` round a `well`, a readout is an `output`, and a formatted figure is Python's own format; figures side by side do not share rows, so a line that wraps in one moves that one alone |
| Stylesheets, classes and custom properties | `StyleSheet`, `applyStyleSheet`, `styleClass`, `var`, `role` | 137 | `classes` on every element of `sigil.elements`, in a dictionary each carried while a condition or a signal is true, `rule(selector, ...)` stating the declarations an element takes, and a `Stylesheet` given to a tree or to any element, matched by kind, class and `:root` with CSS's precedence; an element's stylesheet, or a part of its list, may follow a signal, and comes and goes with its transitions; `variables` on an element or a rule are custom properties, taken by `var(name, fallback)` in what is in it, and `"currentcolor"` is the `color` in force, in a gradient's stop too; CSS as text in `sigil.page`. Not said: selectors with combinators or structural pseudo-classes |
| Type: family, size, weight, spacing, alignment, wrapping, a limit of lines | `font`, `fontFamily`, `fontSize`, `fontWeight`, `letterSpacing`, `lineHeight`, `textAlign`, `textWrap`, `hyphens`, `textIndent`, `maxTextLines` | 135 | the text style every element hands down, and what `text` takes: `text_wrap`, `max_lines`, `text_overflow`; `text_indent` by CSS's words, `last_line_indent` and `tab_stops` with their alignment and leader; where a word may be broken by `word_break`, `overflow_wrap` and the `hyphenate_limit` words, and whether a line may by `text_wrap_mode`; `white_space` and the `tab_size`; `direction`, `line_height_step` and `justification_limits`; a face drawn for several sizes is set in the cut for its size, and `lang` says what language it is in; `text_align_last` and `text_justify` for how justified lines stand and open, `line_height` as a number, a length or `"normal"`, `text_box_trim` for a box cut back to the letters, and `font_smooth` for letters of whole pixels; lines under, over and through the letters as CSS draws them, by `text_decoration` and its longhands, `text_underline_offset`, `text_underline_position` and `text_decoration_skip_ink`; a lean by an angle, `font_synthesis`, the forms a face holds by the words of `font_variant`, `text_transform`, `horizontal_scale` for letters narrowed as they are set, and a `span` raised or sunk by `vertical_align`; a font of the sketch's own, from its file or its bytes, by `sigil.text.register_font`. Not said: how many lines a balanced or a pretty text may weigh in a frame, and which settings of a moving measure were kept |
| The pieces of a document: headings, paragraphs, captions, rules | `document::h1`, `paragraph`, `caption`, `eyebrow`, `lead`, `label`, `footer` | 100 | the tags of `sigil.page` |
| An element moved, turned, scaled and sheared about a point | `translateX`, `translateY`, `rotate`, `scale`, `scaleX`, `scaleY`, `skewX`, `skewY`, `transformOrigin` | 91 | `translate_x`, `translate_y`, `rotate`, `scale`, `scale_x`, `scale_y`, `skew_x`, `skew_y`, `transform_origin` |
| Values that move with time | `Animatable`, `animate`, `bind`, `Tween`, `Spring`, `ease`, `stagger`, `Oscillator` | 89 | `sigil.motion`: `tween`, `spring`, `keyframes`, `loop`, `ping_pong`, called on the sketch's clock where the frame is built; `stagger` and `beat` from the first, the last, the centre, both edges or any item, by a step, a `total` or a list of cues; a `Spring` stepped toward a target that moves; springs by stiffness and damping or by period and damping ratio; `hold`, `step_index` and `decay`. A value bound to a source is a `signal` or a `computed` of `sigil.signals` given where the value goes: `equals=` says which writes are changes, `untrack` reads without following and `access` reads what may be plain or live |
| Drawings laid under and over an element's content | `background`, `foreground`, `overlay`, `decorations::border`, `doubleBorder`, `wash` | 89 | the steps of an element's `paint`, under or over `paint.content` and `paint.children`: `paint.fill`, `paint.border`, `paint.shadow`, `paint.bevel`, and `paint.layer` for several laid down as one, each in the element's outline or a shape it is handed, or a function of the sketch's own |
| Opacity and blend modes | `opacity`, `BlendMode` | 86 | `opacity` and `mix_blend_mode`, and `background_blend_mode` among an element's own fills; a layer of the pen's and of `sigil.compositor` takes a 2D canvas's compositing names besides, to erase and to mask |
| Rounded corners, and clipping to them | `borderRadius`, `overflow` | 84 | `border_radius`, `overflow` |
| Immediate drawing with a pen | `draw::Pen` | 72 | `sigil.draw.Graphics`, and `canvas` for a pen inside a tree, which starts in the colour and type of its element |
| Gradient fills | `linearGradient`, `radialGradient` | 68 | `linear_gradient`, `radial_gradient`, `conic_gradient`, laid against the box, with stops before 0 or past 1 standing where they are written, one or a list with the first on top; a function of the box's size for any other, such as a `Gradient.radial` with its `focus` off the centre or a `Gradient.conic` from any angle to any other |
| Fills that are generated: fields, patterns, noise, distance fields, shader programs | `field::grain`, `field::noise`, `pattern::stripes`, `checker`, `speckle`, `sdf::`, `material::shader`, `material::grained` | 66 | `sigil.fills`: `stripes`, `rings`, `rays`, `checker`, `dots`, `turbulence` with SVG's words for noise, `grain`, either of which may be drawn out along an `angle`, and the `distance` field of a path, each the paint `shader` answers, so it fills shapes, outlines, text and elements, stated in units, the same at any scale and enlarged whole by `scale`; a sketch's own program is still a `shader`. They are drawn on a graphics device only. Not said: cellular noise, a halftone that swells along a ramp, a stipple, and a uniform that is a table of numbers, which goes in as an image painted into a graphics |
| Strokes on an element's outline: caps, joins, dashes, a part of the way round, inside or outside the edge | `stroke(...)` in `stroke`, `foreground`, `background`; `spans::upTo`, `by::spans`, `corners`, `edges`; `StrokePosition`; `decorationOutline` | 64 | `border` by side in CSS's widths, colours and styles (`solid`, `dashed`, `dotted`, `double`), `outline` with `outline_offset`, and `stroke` or a list of `Stroke` in SVG's words (`stroke_linecap`, `stroke_linejoin`, `stroke_dasharray`, `stroke_dashoffset`), with `stroke_align` inside, on or outside the outline, `stroke_start` and `stroke_end` for a part of the way round, and `stroke_corners` for the corners alone. Not said: edges drawn with open corners |
| An element whose outline is a shape, not its box | `shape(...)` | 59 | `border_shape` on an element: a path stretched over its box, or a function of the box's size; its background, border, shadows and what it cuts off follow it |
| Stock shapes: star, squircle, sector, annulus, blob, arrow, spiral, ticks | `shapes::star`, `squircle`, `sector`, `annulus`, `blob`, `arrow`, `spiral`, `chamfered`, `notched`, `ticks`, `arc` | 48 | `sigil.shapes`: `star`, `regular_polygon`, `superellipse`, `parallelogram`, `blob`, `arrow`, `spiral` and `ticks`; one `sector` that is a slice, a ring or an arc; and CSS's `circle`, `ellipse`, `inset`, `rect`, `xywh`, `polygon` and `path`, whose rectangles and polygons take a `corner_radius` and CSS's `corner_shape`, which says the squircle, the chamfer and the notch, and a rectangle's radius may be CSS text such as `"min(26px, 45%)"`; `rounded` bends the corners of any shape. Each answers a `Path` for the pen, an element's `border_shape` or a layer's `clip`; in an element `contain` holds one to its proportions and `inscribed` lays it by the circle it is written about |
| Shadows and blur | `Filter::shadow`, `Filter::blur` | 36 | `box_shadow`, `text_shadow`, `blur`; the pen's `layer(shadow=, blur=)` |
| Tables and JSON | `data::Json`, `data::Table`, `data::Database` | 36 | Python's own libraries |
| A lit scene of bodies | `world::Frame`, `mesh`, `group`, `camera`, `directionalLight`, `pointLight`, `spotLight`, `ToneCurve` | 35 | `sigil.world`; a `point_light` or a `spot_light` is stated by the light it delivers at a distance with `lumens`, a spot's edge by its `inner_cone_angle` and `outer_cone_angle`, a scene has an `exposure`, and `tonemap` is one of six curves or none; `sigil.kit.orbit_camera` is a camera that goes round. In a sketch that is a function the `scene` is an element, and its bodies, groups, lights and cameras are assigned to, follow signals, come and go with `each` and `when`, and are hidden and shown again by `visible` |
| Things placed round rings and ellipses and along paths | `arrange::onRing`, `onEllipse`, `along`, `cellRect`, `Turn` | 32 | `sigil.arrange`: `along` a path by a count or a spacing, over the whole of it or a part; `ring`, an ellipse by two radii and an arc by a start and a sweep; `cells` of a rectangle, and `union` for a block of them; `on_path` and `on_ring` for one place. How each turns is CSS's `offset-rotate`, and each place's `transform` puts a drawing there. An element of a tree goes along a path by `offset_path`, `offset_distance` and `offset_rotate` |
| A page that states its own surface for a scene's light | `surface::program`, `surface::unlit`, `normalFromHeight`, `compose::relief` | 29 | `sigil.surface`: `relief(drawing)` is a material whose drawing stands out of its sheet or sinks into it; `amount`, `height` and `normal` make the maps of metal, roughness, height and facing from a drawing painted once; a material takes a `normal_texture`, and `unlit` shows a drawing as it is. Not said: an occlusion map, and unlit for a part of a sheet |
| Filters past blur and shadow: bevel, blur along a direction, an outline of what is drawn, a filter on what lies beneath, a filter of the sketch's own | `Filter::bevel`, `directionalBlur`, `stroke`, `of`; `backdropFilter` | 27 | `sigil.filters`, each a function from a drawing to a composition: CSS's ten filter functions and `css(drawing, "blur(4px) saturate(1.4)")` for CSS's own text; `blur` with its own deviation across and down, along an angle; `morphology`, `color_matrix` and `displacement_map` in SVG's words; `outline`; `bevel`; one of the sketch's own is a `shader` over the drawing. What is filtered is a graphics or a tree of its own, shown with `image`. An element declares them with `filter`. Not said: a bevel that reflects a picture, a blur that a map varies |
| Easings, waves, chance and envelopes as signals | `chance::`, `envelope::` | 26 | `sigil.motion`: CSS's easings by name, as text or as calls, with the families from `sine` to `bounce`; `sine`, `square`, `sawtooth` and `triangle` with a frequency or a period and a phase; `envelope` with attack, decay, sustain and release; `random`, `random_item` and `noise`, the same for the same seed and index, at a number or at a place. A curve through points in space is geometry and is not among them |
| Entrances, exits and transitions | `enter`, `exit`, `transition`, the kit's entrances | 24 | CSS's `transition` on any declaration with values between; `starting_style` is what an element enters from and `ending_style` what it leaves to, kept in the tree until it has gone; a keyed element that comes back turns round from where it is. An `ending_style` states a transition or a delay of its own, so the rows of a list leave one after another. The rows of a list come and go with `each`, which hands a row its place in the list as a live value and shows its `fallback=` while the list is empty, and what a condition shows with `when`, which may hold the same things again each time it opens. A part that fails gives way to a fallback by `sigil.signals.error_boundary`, while everything beside it goes on, and a new row that fails, in its component or in a live value, is left out alone. Not said: an element carried to its new place when layout moves it, an element with no `ending_style` waiting for what it holds to leave |
| Which sibling stands in front | `zIndex` | 19 | `z_index` |
| Stretches of a text in their own type and colour | `span`, `weave::rich` | 17 | `span` |
| Stock effects on the glyphs of a text | `textFx` | 17 | `sigil.glyphs`: `split` a layout into its glyphs, words or lines, each piece drawn moved, turned, scaled, skewed and faded about its own centre, or another `transform_origin`, by a `Move`, tinted, outlined and told which word it is in; `enter`, `wave` and `jitter` answer a move for a piece's turn and the time, from any end, the middle or both edges, by a step, a total or a list of cues, and `scramble` a text that settles. In a tree, `text(..., move=, by=)` |
| One shape at many places from arrays | `instancing::`, `mesh::Cloud`, `points::` | 16 | `graphics.instances(mark, position, rotate=, scale=, fill=, stroke=, opacity=, blend_mode=, stroke_scaling=)` and `graphics.lines(ends)` on the pen, `sigil.world.instances(body, position, rotation=, scale=, color=)` in a world, each one operation; `tint=` multiplies whatever paints a mark. Not said: a stroke weight for each line, a material or texture for each body |
| Surfaces and lights past the plain ones: a clear coat, glass and the colour of its body, light through paper, a shine drawn out one way, velvet, a shine of its own colour; a rectangle of light, a lamp that is a ball, the soft shadows of both, a sky over a ground, an environment that lights a scene, is mirrored in it and is seen behind it | `clearcoat`, `clearcoatRoughness`, `transmission`, `ior`, `thickness`, `attenuationColor`, `attenuationDistance`, `anisotropy`, `anisotropyRotation`, `sheenColor`, `sheenRoughness`, `specular`, `specularColor`; `rectLight`, `sphereLight`, `hemisphereLight`; an environment's `intensity`, `rotation` and `shown` | 14 | `sigil.world`: `material(clearcoat=, clearcoat_roughness=, transmission=, diffuse_transmission=, thickness=, ior=, attenuation_color=, attenuation_distance=, anisotropy=, anisotropy_rotation=, sheen_color=, sheen_roughness=, specular=, specular_color=)`, in glTF's measures; `rect_light`, `radius` on a `point_light` or a `spot_light` and `angular_size` on a `directional_light`, each with `shadows=True`; `scene(ambient_ground_color=)`; `environment(panorama, intensity=, rotation=)` given to `scene(environment=)` and, to be seen, as its `background` |
| An image fitted to its box | `Fit` | 15 | `object_fit` on an `image` |
| Fills that repeat, and a region cut from an image | `Repeat::Repeat`, `imageRegion` | 15 | `sigil.fills.tile(drawing)` in CSS's words for a background: `repeat` each way, `space`, `round` and one reflected, `size`, `position` and an `angle` for all of them; `sigil.fills.region(image, x, y, width, height)` cuts one picture out of a sheet; `image_rendering="pixelated"` keeps an image's pixels square |
| Text along a path | `textOnPath` | 13 | the pen's `text_on_path` and `TextLayout.on_path`, in SVG's words: `start_offset`, `text_anchor`, `side`, `baseline_shift`, `text_length` with `length_adjust`, and `offset_rotate` for how each letter is turned; in a tree, inside a `canvas` |
| The letters of a text outlined and dressed by their own shape | `decorationOutline` | 13 | `text_stroke` on an element, a width and a colour or a `Stroke` with its join, cap and dashes, over the fill or under it by `paint_order`; `Piece.draw(stroke=)` and the pen's `stroke` for letters a sketch draws. What a picture shows, letters or any other silhouette, is outlined, bevelled and lit by `sigil.filters` and an element's `filter`. Not said: a stroke or a `color` laid against the box, and a line of its own for one span |
| Glow | `Filter::glow` | 13 | `sigil.filters.glow(drawing, radius=, strength=, color=)`, the drawing over its own light |
| Bloom | `Filter::bloom`, `world::bloom` | 12 | a scene's `bloom`; a blurred layer added back in `sigil.compositor` |
| Text flowing round its siblings and on from frame to frame | `contentFlowAround`, `textThreadTo`, `Story` | 12 | `float` with `shape_outside` and `shape_margin`, `wrap_flow` round an element out of the flow, `column_count` and `column_width` on a text, and `flow_into` and `flow_from` for one text continued through a chain of elements, `orphans` and `widows` kept; vertical text round the same floats and shapes, or round any path in a `Flow` of `sigil.text` made with its `writing_mode`. Not said: a break forced before a given paragraph |
| Text standing in columns | `WritingMode` | 11 | `writing_mode`, with `text_orientation` for which way characters stand and `text_combine_upright` for a few set across the column in the room of one |
| Strokes laid by a brush: a tip put down many times along a path, by pressure, tilt, speed and chance | `brush::Tool`, `brush::Scatter`; `marker`, `line`, `spline` of a brush | 11 | `sigil.brush.paint(graphics, path, brush)`, with `pencil`, `ink`, `nib`, `marker`, `charcoal`, `pastel`, `crayon`, `dry_brush`, `watercolor` and `spray`, any setting of which may be changed and driven by the hand, its speed worked out from `time` where that is what is known; dabs are spaced by a share or in units, jittered, laid several at a place, scattered over a radius or an area and set off the way the pen leans; the tip may be a path, an image or a drawing. Not said: pigment gathered along the edge of a wet stroke, and a stroke of more than one colour |
| Lengths that follow the type: ems of an element's size, rems of the root's, and points | `_rem`, `_em`, `weave::em`, `"0.75rem"`, CSS's `em` and `pt` | 11 | text such as `"1.5em"`, `"0.75rem"` or `"12pt"` in the box layout's settings, `font_size`, `letter_spacing`, `word_spacing`, `border_radius`, `blur`, `translate_x`, `translate_y`, `transform_origin` and a `Shadow`, made units where the tree places the element; CSS's own in `sigil.page` |
| Masks by another drawing's alpha, luminance or edge | `mask`, `by::alpha`, `by::luma`, `by::edge` | 11 | `sigil.masks.mask(drawing, by)`, with CSS's `mode` of `alpha` or `luminance` and `invert`; an edge is a gradient given as the mask, a wipe when its stops move. By alpha it is vectors and needs no graphics device of itself; by luminance it is drawn on one. An element declares one with `mask_image` |
| Curves through points, and frames set along one | `curve::Spline`, `Frame`, `frames`, `hangFrames`, `project`, `poseAlong` | 9 | in the plane, `sigil.shapes.curve` through the points and `sigil.arrange.along` it; in space, `sigil.curves.curve`, `curves.along` and `curves.on_curve` for frames that do not flip, `curves.tube` and `curves.ribbon` swept along it, and the path a camera sees. Not said: an outline of the sketch's own swept along a curve |
| Paths united, cut, offset and woven over and under | `operations::`, `path::Region`, `crossingPatch`, `path::crossing` | 9 | `sigil.paths`: `union`, `intersect`, `subtract`, `exclude` and `offset`, each a `Path`; `displace`, a line moved sideways by a distance that varies; `weave`, strands drawn over and under one another by a rule (`alternate`, `sequence`, `pairs`, `pinned` or a function); and `crossings`, which answers where they cross and what to draw again there |
| Finding the element under a point | `hitTestable`, `boundsOf` | 8 | `Tree.hit_test`, `Tree.find`; in a sketch that is a function `thing.elements_from_point`, `contains_point` and `intersects`, by the shape on the page, and `bounds`, the box round it as it is painted, `shape`, `place`, `to_local` and `to_global` for where a thing is, with `use_bounds(thing)` a live value of that for a wire, a text or a width to follow, `text_rects` and `text` for where its words are, `measure` for how large it would be in another room and `computed_style` for what each declaration has come to, and any element, body or group of one is told of the pointer, the wheel and the keys by `on_click`, `on_pointer_enter` and the DOM's other words, let through by `pointer_events="none"` and lit by `:hover`; in a test `sigil.testing.mount(...)`, whose `find` answers the thing by its words, a selector or its key |
| Bands whose width varies along a line, filled with one paint | `brush::ribbon`, `Ribbon`, `presets::taper`, `presets::calligraphic`, `bodyOf` | 8 | `sigil.brush.ribbon(path, width)`, a `Path` to fill, stroke or clip by, `width` one number or a run along the line, driven besides by what the hand did. Not said: a band with mitred corners, and one as wide as a nib held at one angle makes it, which the stroke of `sigil.brush.nib` is |
| Messages from outside | `data::connect`, `Connection`, `Message` | 8 | `sigil.feed.Feed`, opened on a `udp:`, `tcp:`, `ws:`, `wss:` or `file:` address: the newest message, every one since the last read, and whether it is open; JSON, text, bytes, Open Sound Control or a function of the bytes. One that the body of a sketch that is a function opens, or of a component in it, belongs to that and is closed with it, `on_message` hears every message in order at the start of a frame, a save hands its line on with what nobody had heard yet, as one component does to another that takes its place at the same port, `feed.listen` has other components hear them too, and `feed.open`, `feed.error` and `feed.latest` are live values there. It listens and calls out; sending back, serving a WebSocket, MIDI and shared memory are a Python library of the sketch's choosing, whose messages a feed brings where it is given a function that starts it, `Feed(source)` |
| Extruded solids and meshes read from files | `extrude`, `solids::`, `mesh::codec` | 7 | `sigil.solids`: `extrude` pushes a path into a solid with its holes kept and its edges bevelled, `cuboid(radius=)` is a box with its edges rounded, `lathe` turns a profile, `superellipsoid` is a box rounded over, `read` reads glTF, `.obj`, `.stl` and `.ply`; each answers a `sigil.world.Mesh`. Not said: writing a mesh out, Alembic and `.geo`, and a page projected down an extrusion's walls |
| Several strokes laid over one another as one: a rope, a filament, a cased rule | `LayeredBrush`, `brush::layers`, `presets::rope`, `pulse`, `filament`, `circuit`, `dottedCore`, `heavyHairHeavy` | 6 | a list of `Stroke` on an element, the first on top, each with its width and dashes; on the pen, `stroke` given a list of paints and widths, the first on top |
| Text in outline | `textStroke` | 5 | `text_stroke` on an element, with `paint_order`; the pen's `stroke` with `no_fill`, before `text`, in all its strokes with their cap, join and dash |
| Regions covered by a brush: hatchings, washes, dry strokes | `wash`, `hatch` and `Mass` of a brush engine | 5 | `sigil.brush.fill` covers a region with the strokes of any brush, cut off at its outline, with `edge` for colour gathered along it; `sigil.brush.hatch` is lines at an angle cut to a region by either fill rule, evenly spaced or crowding to one side, painted with any brush or the pen |
| An image enlarged to the nearest pixel | `imageRendering` | 5 | `image_rendering="pixelated"` on the pen's `image`, on `Image.pattern()` and on `sigil.fills.tile`, as CSS says it; the pen's `image` takes a `source_rect` |
| Passes over a frame | `geometryPass`, `postPass` | 4 | `sigil.compositor`: `stack`, `layer`, `shader`, `previous`, `faded` toward a colour for a trail that ends, and layers that erase or mask what their stack holds |
| Curves traced by a rule: Lissajous figures, roses, trochoids, a harmonograph, any function of one number | `shapes::lissajous`, `rose`, `trochoid`, `harmonograph`, `parametric` | 4 | `sigil.shapes`: `lissajous`, `rose`, `trochoid`, `harmonograph` and `parametric`, each a `Path` |
| The rules of a line's edges and its brackets: characters kept from a line's ends, punctuation hung past the measure, the white inside pairs of brackets, characters set tight | `kinsoku`, `kit::hanging`, `mojikumi`, `tsume` | 4 | `no_line_start`, `no_line_end`, `line_break`, `hanging_punctuation` and `text_spacing_trim` on a text, which says where a mark gives its blank half up: where two meet, at either edge of a line or everywhere; `hanging_marks` for how much of each hangs, `mojikumi` for a house's own table of the room between kinds of characters, `text_autospace` and `text_autospace_size` beside letters and digits, and `font_feature_settings='"palt"'` or `letter_spacing` |
| Ruby, emphasis marks and initial letters | `textAnnotation`, `kit::ruby`, `kit::kenten`, `initialLetter` | 3 | `ruby` among the parts of a text, or the `ruby=` of a layout, with `ruby_position`, `ruby_align` and `ruby_overhang`; `text_emphasis` and its longhands; `initial_letter` of a span, with `initial_letter_wrap`; `layout.annotations` says where notes and marks stand |
| Wires routed between elements | `connect::`, `routers::orthogonal`, `arc`, `straight`, `Bend` | 4 | `sigil.route.wire` from one box to another: an elbow with a `corner_radius`, a curve, a straight line or an arc, leaving and entering by the sides that face each other unless told; a box is four numbers or what `Tree.find` answers |
| Particles, flocking and constrained bodies | `physics::` | 4 | `sigil.physics`: `Points` moved on by `step` on a fixed `time_step`, under `gravity`, `drag`, `attract`, `wind`, `flock` or any function of positions and velocities; an `Emitter` bears points and a lifetime retires them; `connect` and `pinned` hold them, with `rope` and `cloth` made so. Weights per point, and mouths that are tilted or round, are NumPy by hand |
| Another program's picture, read as the texture it is | `sketch::Guest`, Syphon | 3 | `sigil.guest.Guest`, a maker shown by whatever shows one; a sketch's own frames go out with `watch --syphon` |
| Wires through a run of stops: at any angle, at 45 degrees, round a centre | `routers::polyline`, `octilinear`, `orbit` | 3 | `sigil.route.through(stops)`: a wire through a run of stops at any angle with a `corner_radius`, in runs at 45 degrees, or round a centre |
| Video | `media::Video`, `deviceImage` | 2 | `sigil.video.Video`, a file whose frame at the sketch's time is shown by whatever shows a maker, in the words of HTML's video element, and `Video.frame` for the frame of a stated time; the frames stay on the device, and a still has exactly the one of its time. A sketch goes out as one with `sigil render -o` a name ending in `.mp4`, `.mov`, `.webm` or `.gif`, or `sigil.render_video`. Not said: sound |
| A texture that plays through a sheet of frames | `flipbook` | 2 | `sigil.fills.frame(sheet, index, columns=, rows=)` is one picture of a sheet of equal ones, counted row by row and round again, so the frame worked out from the time plays it; `sigil.fills.Spritesheet(image, description)` reads the JSON of TexturePacker or Aseprite, and answers pictures and runs of them by name |
| Kerning measured from the outlines of a pair | `opticalKerning` | 1 | `font_kerning="optical"` |
| Room kept before or after every line, for what is drawn there | `ReservedBand` | 1 | `line_margin`, and `inline_boxes` for a box that stands in a line, in a layout of `sigil.text` |
| A filter on what lies beneath an element | `backdropFilter` | 2 | `backdrop_filter` in CSS's filter functions, on what the tree painted beneath the element inside its outline |
| Where a point of a scene is seen, and where a thing in groups is in it | `Camera::project` | 1 | in a sketch that is a function `scene.project(point)`, a point of the page, with `scene.ray(x, y)` for the way back and `scene.raycast(x, y)` for the bodies there; `body.to_global()`, `to_local(point)` and `body.bounds`, of a body and of a group; each true of all that was written before |

## What the ports found

Words that a sketch written here wanted and did not find, each said once
with the sketches that want it, those that several want first. The pictures
are drawn without them: the sketch says in several lines, or in a roundabout
way, what one word would, or a small part of it is worded otherwise or left
out. The rest of the catalogue has not been searched for these words, so they
are counted in none of the tables above, and a sketch whose cells under
[each sketch](#each-sketch) are empty may stand here. A word that is added
takes its row away.

A fault of a library is no missing word and stands under the limits of the
README beside its code. The size of a radial gradient and a shader as a
background are told there too, since each is what a word that is there was
meant to take.

| What is missing | The word an author would expect, and where | Wanted by |
| --- | --- | --- |
| A radial gradient of a stated size, past the four words from `closest-side` to `farthest-corner` | CSS's `radial-gradient(60% 40% at 50% 46%, ...)`, and `size=("60%", "40%")` of `sigil.elements.radial_gradient`; a radius across and another down of `sigil.Gradient.radial` | `aero_desktop`, `astral_tome`, `lain_navi`, `matrix_rain`, `nostromo_monitor`, `y2k_chrome` |
| A bloom of what is bright alone, which each writes as a program that keeps the bright part and a few blurs of it | `bloom(drawing, radius=, strength=, threshold=, knee=)` in `sigil.filters` | `andromeda_optical_lab`, `bloom_specimen`, `eva_magi_deliberation`, `nostromo_monitor`, `stargate_slit_scan` |
| Small letters of whole pixels fitted to them by the instructions their face carries, so that every stroke is as wide as the next. Pillow draws them for three of these | hinting under `font_smooth="never"`, or a `font_hinting` beside it, in `sigil.text` | `pixfont_dotsprite`, `thaumonomicon`, `vagrant_story_target`, `winamp_base` |
| A sign that no named family has, looked for in the machine's other fonts. The sketch names a face that has it | no new word: `font_family` as CSS matches it, in `sigil.text` | `aero_desktop`, `cosmati`, `ksp_mapview`, `twoadvanced_equipment` |
| A uniform of a shader that is a list | `shader(wgsl, balls=[(x, y, radius), ...])`, read as `params.balls[index]`, in `sigil.compositor` | `ember_decode`, `liquid_glass`, `material_children`, `p5_refractive_metaballs` |
| A recording of a feed played by the sketch's clock in the place of its address, so that a still needs no sender and opens no port | `Feed(url, replay=path)` in `sigil.feed` | `channel_bind`, `cue_deck`, `feed_events`, `python_market_tape` |
| How many messages a feed let go because nobody heard them, and how many it could not decode, as numbers to show. The first of either is warned of | `Feed.dropped` and `Feed.undecodable` in `sigil.feed` | `channel_bind`, `cue_deck`, `feed_events` |
| Whether the sketch is shown live or drawn as a still | `context.live` in `sigil.context` | `cue_deck`, `python_market_tape`, `tile_map` |
| An element placed by a phrase or a letter of a text, or by another element with a second place where the first has no room | CSS's `anchor_name` on a `span` or an element, `position_anchor` and `position_try_fallbacks`, in `sigil.elements` | `axis_ripple`, `bousen`, `operator_dial` |
| What a tree is doing: whether anything in it still changes, how long its last render and paint took, how many recordings it holds, how one element's pixels were kept | `Tree.animating`, as a `Page` has it; times and a number held now beside `Tree.counts`; a reading on `Placed` | `composer_queries`, `motion_engine`, `tile_map` |
| CSS's own spellings that a box refuses: a `border_radius` in percent, the `flex` shorthand, `display="contents"` and a `subgrid`, which would stand the captions of a `kit.comparison` level | the same words, in `sigil.elements` | `lain_navi`, `mesh_codecs`, `scene_surfaces` |
| The turn that faces a point, for a body or for an array of places | `look_at(position, target)` in `sigil.world`, after three.js's `lookAt` | `first_light`, `glow_trail` |
| A key, a fill and a back light that are lamps and fall off with distance. `kit.three_point` answers directional lights | `distance=` of `sigil.kit.three_point` | `dart_flight`, `scene_surfaces` |
| How many sides a torus has round its ring and round its tube | `radial_segments` and `tubular_segments` of `sigil.world.torus`, after three.js's `TorusGeometry` | `dart_flight`, `vagrant_story_target` |
| A shadow within the silhouette of what is drawn, and a spread for one that follows a shape other than the box | `inner_shadow(drawing, ...)` and `spread=` of `drop_shadow` and `glow` in `sigil.filters`; `spread=` of a `Shadow` under a `border_shape` and of `paint.bevel` | `chrome_type`, `coverage_boundary` |
| An image as an input of a shader. It is drawn into a graphics first | `shader(wgsl, image)` in `sigil.compositor` | `fludd_monochord`, `material_children` |
| The nearest pixel of an image that is a mark of `instances` or an input of a shader | `image_rendering="pixelated"` of `graphics.instances` and of an input | `material_children`, `pixfont_dotsprite` |
| Many places along a path or a curve answered as arrays | an array of distances taken by `Path.point_at_length`; a form of `curves.along` whose places are arrays | `blend_options`, `first_light` |
| A list of readings with a remark after each or a line between them, and a feed's own state as a piece | a note for a reading and `ruled=` of `kit.output`; `kit.connection(feed)` | `channel_bind`, `feed_events` |
| A ground behind the words of a span | `background` of a `span` | `bousen`, `chevreul_circle` |
| A blend for whatever the pen draws next, and one for each dab of a brush over those before it | `graphics.blend_mode(...)`, p5's `blendMode`, in `sigil.draw`; `dab_blend_mode` of a `Brush` | `p5_liquid_layers`, `p5_refractive_metaballs` |
| Small light type on a dark ground as heavy as the catalogue draws it | a contrast for the edges of glyphs, in `sigil.text` | `cue_deck`, `tile_map` |
| A shader as an element's background made at the size of the element's box | no new word: `background=shader(...)` as CSS sizes a background, in `sigil.elements` | `chrome_type` |
| Where a range of characters stands, a rectangle for each line, in a text the pen or a class sets. A thing of a function sketch answers it by `thing.text_rects(start, end)` | `TextLayout.rects(start, end)`, after the DOM's `Range.getClientRects`, in `sigil.text` | `bousen` |
| Paragraphs of one text with an indent and a space after of their own, and an ellipsis that takes the place of whole words | `text_indent` and `margin_bottom` of a paragraph within `text(...)`; CSS's `block-ellipsis` | `threaded_story` |
| An element's shadows following the silhouette of what it drew, and that silhouette as an outline | a word for it beside `border_shape` in `sigil.elements`; a trace of a drawing to a `Path` in `sigil.paths` | `coverage_boundary` |
| An element hit by its outline and not by its box, one never hit, and one that asks how it is kept | `Tree.hit_test` by `border_shape` and `border_radius`, as `thing.elements_from_point` has it; `pointer_events` read by both, as the handlers of a sketch that is a function read it; CSS's `will_change`, in `sigil.elements` | `composer_queries` |
| The corners of a path with the headings into and out of each, and the part of a path between two distances | `paths.corners(path, angle="30deg")` and `paths.trim(path, start, end)`; an angle beside `stroke_corners`, and what lies between the corners | `contour_poses` |
| One outline turned into another | `paths.interpolate(start, end, amount)` in `sigil.paths` | `blend_options` |
| The hull of a set of points. This sketch's stand on a ring, where joining them is enough | `paths.hull(points)` in `sigil.paths` | `operator_dial` |
| Strands woven with a dash in their line | a dash beside the paint and width of a stroke of `paths.weave` | `cosmati` |
| A text along a path that is an element, whose letters fade and `move`, and one brought to a length by its size | a path for `text(...)` in `sigil.elements`; `opacity` of a `PlacedGlyph`; a `length_adjust` that changes the size | `cosmati` |
| A character for each of many places, given as arrays, and one scale across and down for every mark | a run of glyphs over arrays in `sigil.draw`; `scale=(across, down)` of `graphics.instances` | `matrix_rain` |
| A band whose width steps at stated distances, with mitred corners | `at=` in distances, a step and `linejoin="miter"` of `brush.ribbon` | `minard_1869` |
| Feedback kept finer than 256 levels, layers added and graded as light, and a world's picture as light before its tone curve | `color_type="float16"` and a linear `color_space` of a composition and of a `World`; SVG's component transfer in `sigil.filters` | `glow_trail` |
| An even bright edge where a surface turns from the eye | a rim among the words of `sigil.world.material` | `glow_trail` |
| A blur whose deviation a map says | `blur(drawing, 6, by=depth)` in `sigil.filters`, as `displacement_map` takes its map | `andromeda_optical_lab` |
| Grain summed over several octaves | `num_octaves` of `sigil.fills.grain`, as `turbulence` has it | `form_system` |
| A drawing kept from frame to frame, onto which each frame lays what is new | a graphics that is not cleared, in `sigil.draw` | `vertigo_titles` |
| A harmonograph that builds up from rest | a rise beside the `damping` of `sigil.shapes.harmonograph` | `vertigo_titles` |
| One point as a camera sees it | `project(point, width, height)` of a camera, after three.js's `Vector3.project`, in `sigil.world` | `yarn_marquee` |
| A uniform Catmull-Rom curve in space, where `curves.curve` is centripetal | `curve_type="catmullrom"` of `sigil.curves.curve`, after three.js | `mesh_generators` |
| Files of points without faces, their named properties and Houdini's `.geo`; a mesh written out or read from bytes; names for what a mesh holds; points strewn over one | `solids.read_points` and `solids.write`; a file object for `solids.read`; `positions`, `normals`, `uvs`, `indices`, `bounds` and `sample(count, seed=)` of a `Mesh` | `mesh_codecs` |
| Messages decoded by a FlatBuffers schema | a decoder beside `osc` and `json_lines` in `sigil.feed`, as an extra | `cue_deck` |
| An animated image: its frames, how long each lasts, and the one that shows at a time; and what a file holds, told without decoding it | `io.animation(source)` with `frame_at(time)`, and `io.probe(source)`, in `sigil.io` | `gif_frames` |
| A page scrolled, told of the pointer, or changed by a script | `Page.scroll_to(x, y)`, `Page.hit_test(x, y)` and a way to hand it the pointer; its scripts are none on purpose | `web_panel` |
| An event loop turned once a step and closed with the sketch | `context.loop`, an `asyncio` loop, in `sigil.context` | `python_market_tape` |
| A small label on a ground of its own | `kit.chip(label)` | `python_market_tape` |
| Delays bent by an easing, and the schedule of a run drawn under its text | `easing=` of `motion.stagger` and `motion.beat`; a piece of `sigil.kit` that takes the beats | `kinetic_card` |
| A scroll bar that a signal moves, with arrows at its ends | `at=` a signal, of `kit.scrollbar` | `twoadvanced_equipment` |
| The corners of a plotted line left sharp | `stroke_linejoin` of `sigil.plot.line` | `motion_engine` |
| A frame of angles and radii as a value: its centre, its unit, where zero points and which way it turns; and a run over part of a turn that stops a step short of the end | a polar frame in `sigil.arrange`; `endpoint=False` of `arrange.ring`, as NumPy's `linspace` has it | `frame_grid` |

## What is not weighed

The rows above are the things this ledger has counted, and a sketch may
reach for one that no row names. These are known to be unweighed:

- lists in a text; `crates/sigil-text` lists its own limits
- the ways a motion is run and bent while it runs: a timeline that
  retires what finished, a flight turned onto a new end, cues and
  schedules
- what belongs to a host: control surfaces, a sketch's own panel,
  publishing a frame

The first sketch written here that finds one of them, or anything else
no row names, adds its row to [what the ports found](#what-the-ports-found).

## Each sketch

What each of the catalogue's sketches reaches for among the rows above,
those with the least in the way first. A sketch whose cells for what is
absent and what is by hand are both empty has every word that was counted;
what is set aside is told beside them and counts for neither.

| Sketch | Absent | By hand | Set aside |
| --- | --- | --- | --- |
| `alpha_ground` |  |  |  |
| `python_alpha_ground` |  |  |  |
| `python_bundled_type` |  |  |  |
| `python_document` |  |  |  |
| `python_market_tape` |  |  |  |
| `python_p5_page` |  |  |  |
| `python_springs` |  |  |  |
| `python_timeline` |  |  |  |
| `andromeda_optical_lab` |  |  |  |
| `p5_hello` |  |  |  |
| `python_data_garden` |  |  |  |
| `python_hello` |  |  |  |
| `python_liquid_glass` |  |  |  |
| `python_p5_bounce` |  |  |  |
| `python_world_study` |  |  |  |
| `stargate_slit_scan` |  |  |  |
| `xcom_battlescape` |  |  |  |
| `mawarikomi` |  |  |  |
| `python_bindings` |  |  |  |
| `python_numpy_bridge` |  |  |  |
| `cjk_rules` |  |  |  |
| `data_scales` |  |  |  |
| `data_sources` |  |  |  |
| `decay_step` |  |  |  |
| `document_styles` |  |  |  |
| `frame_inputs` |  |  |  |
| `grid_layouts` |  |  |  |
| `guest_picture` |  |  |  |
| `hello` |  |  |  |
| `live_settling` |  |  |  |
| `motion_engine` |  |  |  |
| `optical_kerning` |  |  |  |
| `paint_boxes` |  |  |  |
| `pixfont_dotsprite` |  |  |  |
| `python_bloom_specimen` |  |  |  |
| `python_instrument_board` |  |  |  |
| `python_kit_pieces` |  |  |  |
| `rich_slot_reserve` |  |  |  |
| `text_paints` |  |  |  |
| `text_wrap` |  |  |  |
| `encode_write` |  |  |  |
| `fibonacci` |  |  |  |
| `nine_slice` |  |  |  |
| `observable_reaction_diffusion` |  |  |  |
| `p5_fractal_garden` |  |  |  |
| `p5_mixed_forms` |  |  |  |
| `p5_refractive_metaballs` |  |  |  |
| `python_kit_specimen` |  |  |  |
| `python_layer_stack` |  |  |  |
| `resource_hub` |  |  |  |
| `surface_components` |  |  |  |
| `frame_grid` |  |  |  |
| `material_atlas` |  |  |  |
| `border_weave` |  |  |  |
| `l_systems` |  |  |  |
| `twoadvanced_equipment` |  |  |  |
| `web_panel` |  |  |  |
| `blend_options` |  |  |  |
| `contour_poses` |  |  |  |
| `packing` |  |  |  |
| `pattern_sequence` |  |  |  |
| `sdf_star` |  |  |  |
| `winamp_base` |  |  |  |
| `noise_shelf` |  |  |  |
| `noise_sheet` |  |  |  |
| `thaumonomicon` |  |  |  |
| `evangelion` |  |  |  |
| `fludd_monochord` |  |  |  |
| `voyager_instruction_plate` |  |  |  |
| `shadow_play` |  |  |  |
| `nostromo_monitor` |  |  |  |
| `channel_bind` |  |  |  |
| `cue_deck` |  |  |  |
| `feed_events` |  |  |  |
| `float_planes` |  |  |  |
| `guest_body` |  |  |  |
| `paint_shelf` |  |  |  |
| `lantern_room` |  |  |  |
| `flocking` |  |  |  |
| `blur_falloff` |  |  |  |
| `matte_luma` |  |  |  |
| `flow_fields` |  |  |  |
| `crt_bloom` |  |  |  |
| `routers_straight` |  |  |  |
| `gif_frames` |  |  |  |
| `tile_map` |  |  |  |
| `penrose_paving` |  |  |  |
| `bound_lane` |  |  |  |
| `curve_shelf` |  |  |  |
| `shape_tour` |  |  |  |
| `operator_dial` |  |  |  |
| `zellige` |  |  |  |
| `chevreul_circle` |  |  |  |
| `service_map` |  |  |  |
| `composer_queries` |  |  |  |
| `elastic_type` |  |  |  |
| `karaoke_wipe` |  |  |  |
| `rota_convocationis` |  |  |  |
| `ds2_bench` |  |  |  |
| `fallout2_charsheet` |  |  |  |
| `dunhuang_star_chart` |  |  |  |
| `text_on_path` |  |  |  |
| `spacejam_1996` |  |  |  |
| `borges_library` |  |  |  |
| `constructivist_radio` |  |  |  |
| `python_hello_compose` |  |  |  |
| `paragraph_sheet` |  |  |  |
| `python_entrances` |  |  |  |
| `python_text_fx` |  |  |  |
| `horizontal_flow` |  |  |  |
| `annotated_margin` |  |  |  |
| `bousen` |  |  |  |
| `tategaki` |  |  |  |
| `vagrant_story_target` |  |  |  |
| `set_stagger` |  |  |  |
| `cascade` |  |  |  |
| `python_type_atelier` |  |  |  |
| `aero_desktop` |  |  |  |
| `flourish` |  |  |  |
| `place_repeat_tiles` |  |  |  |
| `genesis_fire` |  |  |  |
| `hitman_verlet` |  |  |  |
| `twoadvanced_v4` |  |  |  |
| `brush_dynamics` |  |  |  |
| `python_compose_stamps` |  |  |  |
| `p5_liquid_layers` |  |  |  |
| `form_system` |  |  |  |
| `ksp_mapview` |  |  |  |
| `eva_magi_defense` |  |  |  |
| `loot_grid` |  |  |  |
| `crossing_rule` |  |  |  |
| `sigillum_aemeth` |  |  |  |
| `coverage_boundary` |  |  |  |
| `chrome_type` |  |  |  |
| `vertigo_titles` |  |  |  |
| `eva_magi_deliberation` |  |  |  |
| `y2k_chrome` |  |  |  |
| `persona_menu` |  |  |  |
| `slitscan_2001` |  |  |  |
| `astral_tome` |  |  |  |
| `thunder_fulu` |  |  |  |
| `minard_1869` |  |  |  |
| `world_hud` |  |  |  |
| `threaded_story` |  | paragraph breaks |  |
| `shipping_forecast` |  | glyph passes |  |
| `control_surfaces` |  | sending and serving |  |
| `phone_sky` |  | sending and serving |  |
| `feed_sky` |  | sending and serving |  |
| `field_shelf` |  | fills past the stock ones |  |
| `cde_motif` |  | fills past the stock ones |  |
| `bg3_dice_roll` |  | open corners |  |
| `ember_decode` |  | glyph passes |  |
| `matrix_rain` |  | glyph passes |  |
| `stock_materials` |  | fills past the stock ones |  |
| `tonhalle_posters` |  | fills past the stock ones |  |
| `axis_ripple` |  | glyph passes |  |
| `wardnet_live` |  | sending and serving |  |
| `kinetic_card` |  | glyph passes |  |
| `nightingale_coxcomb` |  | fills past the stock ones |  |
| `python_botanical_study` |  | bleeding washes |  |
| `brush_botanical_study` |  | bleeding washes |  |
| `brush_live_tutorial` |  | bleeding washes |  |
| `brush_engine_atlas` |  | bleeding washes |  |
| `path_booleans` |  | bent outlines |  |
| `chladni_tab1` |  | scattered points |  |
| `passive_tree` |  | open corners |  |
| `psx_doom_fire` |  | fills past the stock ones |  |
| `shahnameh_folio` |  | fills past the stock ones, bleeding washes |  |
| `black_watch` |  | fills past the stock ones, bent outlines |  |
| `spell_circle` |  | fills past the stock ones, sending and serving |  |
| `stroke_atlas` |  | fills past the stock ones, open corners, motifs along an outline |  |
| `metroid_scan_visor` | depth |  |  |
| `soft_boxes` | round lights | lights seen |  |
| `surface_lobes` | thin films, environment dials, layer maps | painted surroundings |  |
| `ocio_view` | OCIO |  |  |
| `ruby_kenten` |  |  |  |
| `warichu_placeholder` |  | notes in two lines |  |
| `pop_operators` |  |  | points |
| `video_compose` |  |  |  |
| `slang_portable` |  |  |  |
| `deformed_cloud` |  |  | points |
| `import_native` | device textures |  |  |
| `mesh_attributes` |  |  | points |
| `pop_sinks` |  |  | points |
| `mesh_codecs` |  |  | points |
| `first_light` |  |  | points |
| `glow_trail` |  |  | points |
| `python_flipbook_fire` |  | light that adds |  |
| `dart_flight` |  |  | points |
| `yarn_marquee` |  |  | points |
| `mesh_generators` |  |  | points |
| `scene_surfaces` |  |  | points |
| `card_flip` | depth |  |  |
| `substance_swatches` | Substance |  |  |
| `material_children` |  |  |  |
| `environment_maps` | environment dials | painted surroundings |  |
| `severance_macrodata` |  |  |  |
| `lain_navi` |  |  |  |
| `bullets_dropcap` |  |  |  |
| `daemon_console` | OCIO |  |  |
| `kumiko_asanoha` |  |  |  |
| `cosmati` |  |  |  |
| `python_plaque` |  | painted surroundings |  |
| `python_mixed_materials` | thin films, layer maps | painted surroundings |  |
| `carved_marks` | environment dials, layer maps | painted surroundings |  |
| `painted_fields` | environment dials, layer maps | painted surroundings, lights seen |  |
| `chaucer_astrolabe` |  |  |  |
| `surface_lab` |  | fills past the stock ones, painted surroundings |  |
| `ceramic_glaze` | environment dials, layer maps | scattered points, painted surroundings |  |
| `sticker_collection` |  |  |  |
| `metal_instrument` | depth, environment dials | painted surroundings |  |
| `glass_forms` | thin films, environment dials, shadowless bodies | painted surroundings, light that adds | points |
| `compute_variant` | compute |  | points |
| `flipbook_fire` |  | light that adds | points |
| `metal_linework` | environment dials, layer maps | painted surroundings, lights seen | points |
| `shapeworks_lab` |  | bent outlines, painted surroundings | points |

## Written here

The sketches under `sketches/` that draw what one of the catalogue's
drew. A row says the sketch is written, not that the two pictures have
been set side by side: a plate of a catalogue sketch comes from its own
host, Grimoire.

| Here | The catalogue's |
| --- | --- |
| `alpha_ground.py` | `alpha_ground`, `python_alpha_ground` |
| `bloom_specimen.py` | `python_bloom_specimen` |
| `bounce.py` | `python_p5_bounce` |
| `data_garden.py` | `python_data_garden` |
| `document.py` | `python_document` |
| `entrances.py` | `python_entrances` |
| `guest.py` | `guest_picture` |
| `hello.py` | `python_hello` |
| `hello_cards.py` | `hello` |
| `hello_page.py`, `hello_elements.py` | `python_hello_compose` |
| `kit_specimen.py` | `python_kit_specimen` |
| `liquid_glass.py` | `python_liquid_glass` |
| `numpy_bridge.py` | `python_numpy_bridge` |
| `page_of_time.py` | `python_p5_page` |
| `page_stamps.py` | `python_compose_stamps` |
| `plaque.py` | `python_plaque` |
| `springs.py` | `python_springs` |
| `timeline.py` | `python_timeline` |
| `world_study.py` | `python_world_study` |
| `routers_straight.py` | `routers_straight` |
| `python_kit_pieces.py` | `python_kit_pieces` |
| `flocking.py` | `flocking` |
| `noise_sheet.py` | `noise_sheet` |
| `sdf_star.py` | `sdf_star` |
| `blur_falloff.py` | `blur_falloff` |
| `matte_luma.py` | `matte_luma` |
| `fibonacci.py` | `fibonacci` |
| `grid_layouts.py` | `grid_layouts` |
| `text_paints.py` | `text_paints` |
| `flow_fields.py` | `flow_fields` |
| `nine_slice.py` | `nine_slice` |
| `border_weave.py` | `border_weave` |
| `data_scales.py` | `data_scales` |
| `data_sources.py` | `data_sources` |
| `python_instrument_board.py` | `python_instrument_board` |
| `shadow_play.py` | `shadow_play` |
| `paint_boxes.py` | `paint_boxes` |
| `text_wrap.py` | `text_wrap` |
| `document_styles.py` | `document_styles` |
| `p5_hello.py` | `p5_hello` |
| `p5_mixed_forms.py` | `p5_mixed_forms` |
| `p5_fractal_garden.py` | `p5_fractal_garden` |
| `l_systems.py` | `l_systems` |
| `packing.py` | `packing` |
| `cjk_rules.py` | `cjk_rules` |
| `optical_kerning.py` | `optical_kerning` |
| `python_text_fx.py` | `python_text_fx` |
| `set_stagger.py` | `set_stagger` |
| `rich_slot_reserve.py` | `rich_slot_reserve` |
| `horizontal_flow.py` | `horizontal_flow` |
| `curve_shelf.py` | `curve_shelf` |
| `shape_tour.py` | `shape_tour` |
| `surface_components.py` | `surface_components` |
| `python_layer_stack.py` | `python_layer_stack` |
| `encode_write.py` | `encode_write` |
| `pattern_sequence.py` | `pattern_sequence` |
| `paint_shelf.py` | `paint_shelf` |
| `frame_inputs.py` | `frame_inputs` |
| `live_settling.py` | `live_settling` |
| `decay_step.py` | `decay_step` |
| `noise_shelf.py` | `noise_shelf` |
| `cascade.py` | `cascade` |
| `brush_dynamics.py` | `brush_dynamics` |
| `crossing_rule.py` | `crossing_rule` |
| `text_on_path.py` | `text_on_path` |
| `tategaki.py` | `tategaki` |
| `paragraph_sheet.py` | `paragraph_sheet` |
| `annotated_margin.py` | `annotated_margin` |
| `elastic_type.py` | `elastic_type` |
| `karaoke_wipe.py` | `karaoke_wipe` |
| `zellige.py` | `zellige` |
| `penrose_paving.py` | `penrose_paving` |
| `lantern_room.py` | `lantern_room` |
| `material_atlas.py` | `material_atlas` |
| `aero_desktop.py` | `aero_desktop` |
| `andromeda_optical_lab.py` | `andromeda_optical_lab` |
| `astral_tome.py` | `astral_tome` |
| `axis_ripple.py` | `axis_ripple` |
| `blend_options.py` | `blend_options` |
| `bound_lane.py` | `bound_lane` |
| `bousen.py` | `bousen` |
| `channel_bind.py` | `channel_bind` |
| `chevreul_circle.py` | `chevreul_circle` |
| `chrome_type.py` | `chrome_type` |
| `composer_queries.py` | `composer_queries` |
| `constructivist_radio.py` | `constructivist_radio` |
| `contour_poses.py` | `contour_poses` |
| `cosmati.py` | `cosmati` |
| `coverage_boundary.py` | `coverage_boundary` |
| `crt_bloom.py` | `crt_bloom` |
| `cue_deck.py` | `cue_deck` |
| `dart_flight.py` | `dart_flight` |
| `dunhuang_star_chart.py` | `dunhuang_star_chart` |
| `ember_decode.py` | `ember_decode` |
| `eva_magi_deliberation.py` | `eva_magi_deliberation` |
| `feed_events.py` | `feed_events` |
| `first_light.py` | `first_light` |
| `fludd_monochord.py` | `fludd_monochord` |
| `form_system.py` | `form_system` |
| `frame_grid.py` | `frame_grid` |
| `gif_frames.py` | `gif_frames` |
| `glow_trail.py` | `glow_trail` |
| `guest_body.py` | `guest_body` |
| `kinetic_card.py` | `kinetic_card` |
| `ksp_mapview.py` | `ksp_mapview` |
| `lain_navi.py` | `lain_navi` |
| `loot_grid.py` | `loot_grid` |
| `material_children.py` | `material_children` |
| `matrix_rain.py` | `matrix_rain` |
| `mesh_codecs.py` | `mesh_codecs` |
| `mesh_generators.py` | `mesh_generators` |
| `minard_1869.py` | `minard_1869` |
| `motion_engine.py` | `motion_engine` |
| `nostromo_monitor.py` | `nostromo_monitor` |
| `observable_reaction_diffusion.py` | `observable_reaction_diffusion` |
| `operator_dial.py` | `operator_dial` |
| `p5_liquid_layers.py` | `p5_liquid_layers` |
| `p5_refractive_metaballs.py` | `p5_refractive_metaballs` |
| `persona_menu.py` | `persona_menu` |
| `pixfont_dotsprite.py` | `pixfont_dotsprite` |
| `place_repeat_tiles.py` | `place_repeat_tiles` |
| `python_bindings.py` | `python_bindings` |
| `python_market_tape.py` | `python_market_tape` |
| `resource_hub.py` | `resource_hub` |
| `scene_surfaces.py` | `scene_surfaces` |
| `service_map.py` | `service_map` |
| `stargate_slit_scan.py` | `stargate_slit_scan` |
| `thaumonomicon.py` | `thaumonomicon` |
| `threaded_story.py` | `threaded_story` |
| `tile_map.py` | `tile_map` |
| `twoadvanced_equipment.py` | `twoadvanced_equipment` |
| `vagrant_story_target.py` | `vagrant_story_target` |
| `vertigo_titles.py` | `vertigo_titles` |
| `web_panel.py` | `web_panel` |
| `winamp_base.py` | `winamp_base` |
| `xcom_battlescape.py` | `xcom_battlescape` |
| `y2k_chrome.py` | `y2k_chrome` |
| `yarn_marquee.py` | `yarn_marquee` |
