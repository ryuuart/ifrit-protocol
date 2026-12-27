# What the catalogue draws, and what is said here

The catalogue under `apps/grimoire/sketches` is the measure of this tree.
Its 215 sketches are written against the C++ libraries, most of them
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

| Of the 215 sketches | |
| --- | ---: |
| every word is said | 165 |
| nothing is absent, and something is by hand | 44 |
| something is absent | 6 |

For each of the 6, one thing is absent. Point
operators, which are set aside, are counted in none of these: 16 sketches
reach for them, 11 of those with every other word said, and 5 with something
by hand.

199 of the 215 are [written here](#written-here). 113 of the sketches that
draw them want a word that no row above counts, told under
[what the ports found](#what-the-ports-found).

## What is absent

"Alone" is the sketches for which the row is the only thing absent.
An element turned in depth leads, with 3 sketches. For 2 of the 6 everything
absent is in the scene: a material another program makes, and the textures
another library holds. For 3 it is in the 2D picture: an element turned in depth.

| What the catalogue's sketches draw | Their words | Sketches | Alone | What stands nearest |
| --- | --- | ---: | ---: | --- |
| One element turned in depth | `perspective`, `translateZ`, `preserve3d`; `rotateX` and `rotateY` on an element, not on a body of a scene | 3 | 3 | a transform is affine. The element leaves the layout of its page and is what a plane in a scene wears, as `card_flip` has it: a plane told the element's width and height, before a camera whose field of view is worked out from how far off it stands, so that a unit of the scene is one of the page. A panel that is a part of a solid thing is worn by the plate it is printed on (`metal_instrument`). Its turn is the body's and takes no `transition`, a point of the page comes to it by `scene.raycast` and `hit_test`, and it is seen through a texture. The words would be CSS's `perspective`, `rotate_x`, `rotate_y`, `translate_z`, `transform_style` and `backface_visibility`, in `sigil.elements`; short of them, a plane as large as its texture, and a `fit_camera` told a distance in the place of a field of view, in `sigil.world` |
| Colour transforms through OCIO, from one colour space to another or to a display's view | `ocio::convert`, `ocio::viewTransform` | 1 | 1 | none |
| A texture another engine holds on the device, taken as it is | `importNative` | 1 | 1 | a frame takes a texture on its device as a source from a library bound in Rust, which is how another program's picture and a video's frames come in; nothing in Python makes one from another engine's, and no slot of a material and no composition takes a texture that is on the device already, be it the one that `frame.draw("device")` answers, so another sketch's frame is read back to host memory and sent again (`import_native`, which shows each road a picture comes by, and this one as closed) |
| Substance materials | `substance::` | 1 | 1 | none |

## What is set aside

The catalogue draws these and this tree does not, on purpose. A row here is
not work waiting: nothing is to be built for it, and its sketches are not
counted as lacking it.

| What the catalogue's sketches draw | Their words | Sketches | Why it is set aside | What a sketch does in its place |
| --- | --- | ---: | --- | --- |
| Point operators: points made, moved and drawn by passes on the device | `pop::` | 16 | a system of point operators is not one this renderer can hold whole; what such a system makes is better encoded in a format of its own and brought in | the result made in another program comes in as a texture or as data; or the points are written directly: `sigil.physics` moves points on the CPU with NumPy and `graphics.instances` draws them in one call, and a fragment program of the sketch's own runs over a frame with the last frame fed back. `compute_variant`, `dart_flight`, `first_light`, `flipbook_fire`, `glow_trail`, `mesh_codecs`, `mesh_generators`, `metal_linework`, `scene_surfaces`, `shapeworks_lab` and `yarn_marquee` are written here so |

## What is reached by hand

| What the catalogue's sketches draw | Their words | Sketches | How a sketch gets there |
| --- | --- | ---: | --- |
| Generated fills past the stock ones: a halftone that swells along a ramp, cellular noise, a stipple, a woven cloth | `halftoneRamp`, `stipple`, `cellular`, `clothTile` | 11 | a `shader` of the sketch's own, which for cellular noise is a few lines (`surface_lab`); a halftone may be one path of circles whose radii follow the ramp (`stroke_atlas`), or a screen of soft `fills.dots` and a tone, half and half, brought to two values by `filters.contrast` (`stock_materials`) |
| Washes that bleed past the outline they fill, and lines bent by a field of directions | `fillBleed`, `bleed` and `field` of a brush engine | 5 | under a `sigil.brush.fill`, many faint copies of the outline, its points moved by chance, multiplied in one layer, out of which blooms and the grain of the paper are taken again (`brush_engine_atlas`); or a `shader` handed the outlines of the washes, which finds how far inside each a place is and from that where the wash bleeds, where it dries dark and how its second colour meets the first (`python_botanical_study`); or thin copies whose places run out as far as a noise of the place says and all one way, with clouds taken out of them and the rim stroked (`brush_botanical_study`, `brush_live_tutorial`); a bent line is a path stepped through `motion.noise`, and a bent outline one of which every step is turned by what the field answers there, closed again (`brush_engine_atlas`), the rings of one path together, so that a hole goes with what it is in (`brush_live_tutorial`). The words would be `bleed`, its angle and a `texture` of `sigil.brush.fill`, and a path bent by a field in `sigil.paths` |
| The surroundings as a picture the sketch makes: a studio of soft boxes, a sky with a ground, six faces, two mixed, one shown blurred, one mirrored softer by every surface at once; ambient light beside them | `kit::environmentMap`, `EnvironmentMap::baked`, `fromFaces`, `fromCubeMap`, `withGround`, `crossfade`, `blur`, `roughnessBias`; `hemisphereLight` beside an environment | 12 | a page, a pen or a `shader` paints the panorama `environment` takes, with what the ambient light would add painted into it; six faces on one sheet, in a row, a column or a cross, are unfolded to a panorama by a `shader` of some twenty lines, and may be six cameras in the middle of another scene, each a right angle wide; a picture of a chrome ball, or two from before and from behind it, and an angular map are unwrapped by another (`environment_maps`); two are mixed as light in a `shader` that writes sRGB's curve both ways (`environment_maps`); a panorama that is another is made ready anew for every roughness that mirrors it, so a mix that moves is slow; one shown blurred, or less bright than it is mirrored, is on a large `unlit` ball round the scene, or is the `background` of a second scene laid behind the first (`environment_maps`); a blur stops at the ends of the sheet, which meet, so they are taken from a second blur of the sheet turned half round (`environment_maps`); a panel many times brighter than the room is the white of the picture, with the room painted that much darker and the `intensity` raised to match, and a sun, for which that leaves the rest too few levels, is taken off the sheet and stood up as a lamp of its bearing, its width and its colour (`environment_maps`); and `kit.studio` makes lamps and panorama of one list of panels, so that each is mirrored where it lights from (`surface_lab`, `surface_lobes`, which paints only the rooms it measures in), or the sketch goes through its own list twice (`metal_linework`, `control_surfaces`); a room drawn with no panel in it has each mirrored once, as the lamp it is, and a white tent is one even white out of a `shader` (`ceramic_glaze`); a few broad panels and the walls between them told darker than they come are what metal and gold leaf show by (`carved_marks`); a window that a flat pane is to show stands in the scene as two lights (`metal_instrument`); what a bias adds is added to the `roughness` of each material, which widens the shine of a lamp in it too; a 2D program mirrors the same picture. The words would be a `cube_map` that `environment` takes, `background_blurriness` and `background_intensity` of a `scene` after three.js, a blur with `edge_mode="wrap"`, and a cross-fade of two pictures as light |
| Messages sent back, a WebSocket served, MIDI, Art-Net and shared memory | `Connection::send`, `reply`, `ws://:`, `midi:`, `artnet:`, `shm:` | 5 | an answer goes to the `origin` of a message by a socket of the sketch's own, so it leaves from another port than the one that was written to, and a device that hears that port alone does not hear it (`wardnet_live`), or the sketch owns the one socket for both ways and gives it to `Feed` as a source, which then has to put who sent into the data (`control_surfaces`); each kind of packet has a writer in the sketch, and so has what each lamp and motor was last told, by which it is told only what is news to it, and told all again when it comes back (`control_surfaces`); MIDI and Art-Net are read by functions given to `decode=`, and a controller is a source over the library `mido`, found by a piece of its name (`control_surfaces`); a browser is handed a page out of a folder and told by an event stream over Python's own `http.server`, heard by POST and answered on the same line, with a queue for each hand, beside no feed at all (`phone_sky`), or by a WebSocket server that is written out in the sketch and handed to `Feed` as a source (`wardnet_live`); a region of shared memory is looked at by a thread of the sketch's own, which `Feed(source)` starts, and Python's `multiprocessing.shared_memory` is the region (`feed_sky`). The words would be `feed.send(data, to=)` and `message.reply(data)`, an address `"ws://:8848/sky"` that is listened at, with `pages=` for the folder it hands out, a writer beside each reader, `midi` and `artnet` beside `osc`, and `"midi:Launchpad"` as an extra, in `sigil.feed` |
| Effects that reach inside a glyph: an axis of a variable font swept glyph by glyph, a program over a line that knows each glyph's box, a glyph changed without the text being set again | `variableAxisSweep`, `textFx::pass` | 5 | `font_variation_settings` of `Piece.draw`, and so of what a `move=` answers, in a text set once, or a `span` a letter where the room is to follow the axis (`axis_ripple`, `kinetic_card`); the text set again for any other change of a glyph; a `shader` handed the boxes `sigil.glyphs.split` answers, painted as a second drawing (`ember_decode`); one `graphics.instances` for each character, its mark the letter's outline (`matrix_rain`) |
| Edges of a box stroked with its corners left open | `edges` | 3 | a paint step that strokes the four lines; for any outline, dashes of the lengths that leave its corners out (`stroke_atlas`) |
| A light seen as a panel | `kit::visibleLight` | 3 | an `unlit` sheet of the light's size and colour where the light stands; for any light, a function that reads its shape, its size and its colour once and answers a group of it, such a body and what it comes out of, a box, a dish or a stand (`soft_boxes`), which tells one kind from another by the words it has, since `sigil.world` gives their classes no public name, lays a face with bars or a hole in it out of several lights, and is told each size itself, since the scale of a group does not reach a light's; a rectangle of light is mirrored as it is, so one that stands out of the picture needs no body (`painted_fields`), one of which only its direction counts is a panel of the panorama (`metal_linework`), and a tube is a cylinder that glows with a thin rectangle in it for each side it is to light (`control_surfaces`); a flame, a lens or a sheet of paper is a body told to cast no shadow, with the light in its middle, and its place, its size, its colour and how bright it is are each said of both (`lantern_room`). The word would be `visible_light(light)`, in `sigil.kit` |
| Surfaces that add their light: flames with a soft foot, a pane that only adds its reflection, heat haze | `PlusLighter`, `depthFade`, `depthWrite`, `distortion` | 3 | the flames in a second world over black, the bodies before them `unlit` and black, laid over the first with `blend_mode="plus-lighter"`; or, over a dark ground, a sheet of `alpha_mode="blend"` that wears how much the flame covers and gives its light off as `emissive_texture`, its foot faded in the picture it wears (`flipbook_fire`, `python_flipbook_fire`); a pane is a sheet with `transmission=1` and no thickness, which shows its reflection over what is behind it; a haze is the thinnest glass, `transmission=1` with an `ior` near 1, a `thickness` and a `normal_texture` of noise, turned to face the eye, since it shifts what is behind it as a pane does the farther it is turned away, and with no `thickness` its normals move nothing. The words would be `alpha_mode="add"`, after Bevy's `AlphaMode::Add`, and a `distortion` of what is behind, of a `material` |
| Points scattered inside a region by chance or evenly | `path::sample`, `path::distribution` | 2 | points drawn by chance over the bounds and kept where `Path.contains` says they are inside, and for even ones where no point kept before is too near; on the walls of a body, points strewn through space one to a cell, out of which each place finds the nearest, or, for a few that keep apart, of some places by chance the one farthest from those there are (`ceramic_glaze`) |
| The finished picture raised to a power, channel by channel | `ocio::exponent` | 2 | a `shader` over the picture that raises each channel to it, or that step in the program that draws the picture last |
| A motif repeated along an outline, with a piece of its own at each corner | `brush::Pattern`, `CornerArt` | 1 | as many repeats as fit each side, worked out by the sketch from where `sigil.paths.corners` says that the corners are, and a drawing put by the pen at each place that `sigil.arrange.on_path` answers, another at the corners (`stroke_atlas`) |
| Notes set in two small lines within a line | `warichuSplit` | 1 | an `InlineBox` keeps the room in a layout of `sigil.text`, and the note is a layout of its own, drawn where the box is, of two lines by `text_wrap="balance"`, or set at the narrowest measure at which it comes to no more lines than are asked for, which is looked for by halving (`warichu_placeholder`); the room is one word that does not break, so a note too long for what is left of its line goes to the next whole, or is cut in two by hand |
| A break forced before a given paragraph of a flow | `startInNextFrame` | 1 | the text is given as two texts, the second begun in the next element (`threaded_story`) |
| Compute passes on the device | `diligent::runtime` | 1 | places worked out as NumPy arrays by the sketch and handed to `instances` in every frame, which are there to be counted at once; or a fragment program over a picture whose columns are the places and whose rows are the numbers of each, handed what it answered last by `previous()`, each number put together from the red, the green and the blue of a pixel since a channel keeps 256 levels, so that a place is moved by all the others without leaving the device; what it comes to is read back before a body can stand there, by a sketch of its own that a `Session` runs, which is a wait, so it is done for stills and not in a frame that is watched (`compute_variant`). The word would be a compute stage over a buffer that `instances` takes for its places, after WebGPU's compute pipeline and three.js's `instancedArray`, in `sigil.compositor` |

Of the 209 sketches for which nothing is absent, 165 have every word. With
generated fills past the stock ones said there are 172; with effects that
reach inside a glyph as well, 177; with messages sent back and served as
well, 182; and with washes that bleed and lines bent by a field as well,
187.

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
| Gradient fills | `linearGradient`, `radialGradient` | 68 | `linear_gradient`, `radial_gradient`, `conic_gradient`, laid against the box, with stops before 0 or past 1 standing where they are written, one or a list with the first on top, a radial one as large as its `size=` says; a function of the box's size for any other, such as a `Gradient.radial` with its `focus` off the centre or a `Gradient.conic` from any angle to any other |
| Fills that are generated: fields, patterns, noise, distance fields, shader programs | `field::grain`, `field::noise`, `pattern::stripes`, `checker`, `speckle`, `sdf::`, `material::shader`, `material::grained` | 66 | `sigil.fills`: `stripes`, `rings`, `rays`, `checker`, `dots`, `turbulence` with SVG's words for noise, `grain`, either of which may be drawn out along an `angle`, and the `distance` field of a path, each the paint `shader` answers, so it fills shapes, outlines, text and elements, stated in units, the same at any scale and enlarged whole by `scale`; a sketch's own program is still a `shader`, whose uniforms are numbers, colours and lists of either, whose inputs are drawings and images, and which calls `chance` and `noise` without writing them. They are drawn on a graphics device only. Not said: cellular noise, a halftone that swells along a ramp, and a stipple |
| Strokes on an element's outline: caps, joins, dashes, a part of the way round, inside or outside the edge | `stroke(...)` in `stroke`, `foreground`, `background`; `spans::upTo`, `by::spans`, `corners`, `edges`; `StrokePosition`; `decorationOutline` | 64 | `border` by side in CSS's widths, colours and styles (`solid`, `dashed`, `dotted`, `double`), `outline` with `outline_offset`, and `stroke` or a list of `Stroke` in SVG's words (`stroke_linecap`, `stroke_linejoin`, `stroke_dasharray`, `stroke_dashoffset`), with `stroke_align` inside, on or outside the outline, `stroke_start` and `stroke_end` for a part of the way round, and `stroke_corners` for the corners alone. Not said: edges drawn with open corners |
| An element whose outline is a shape, not its box | `shape(...)` | 59 | `border_shape` on an element: a path stretched over its box, or a function of the box's size; its background, border, shadows and what it cuts off follow it |
| Stock shapes: star, squircle, sector, annulus, blob, arrow, spiral, ticks | `shapes::star`, `squircle`, `sector`, `annulus`, `blob`, `arrow`, `spiral`, `chamfered`, `notched`, `ticks`, `arc` | 48 | `sigil.shapes`: `star`, `regular_polygon`, `superellipse`, `parallelogram`, `blob`, `arrow`, `spiral` and `ticks`; one `sector` that is a slice, a ring or an arc; and CSS's `circle`, `ellipse`, `inset`, `rect`, `xywh`, `polygon` and `path`, whose rectangles and polygons take a `corner_radius` and CSS's `corner_shape`, which says the squircle, the chamfer and the notch, and a rectangle's radius may be CSS text such as `"min(26px, 45%)"`; `rounded` bends the corners of any shape. Each answers a `Path` for the pen, an element's `border_shape` or a layer's `clip`; in an element `contain` holds one to its proportions and `inscribed` lays it by the circle it is written about |
| Shadows and blur | `Filter::shadow`, `Filter::blur` | 36 | `box_shadow`, `text_shadow`, `blur`; the pen's `layer(shadow=, blur=)` |
| Tables and JSON | `data::Json`, `data::Table`, `data::Database` | 36 | Python's own libraries |
| A lit scene of bodies | `world::Frame`, `mesh`, `group`, `camera`, `directionalLight`, `pointLight`, `spotLight`, `castShadow`, `ToneCurve` | 35 | `sigil.world`; a `point_light` or a `spot_light` is stated by the light it delivers at a distance with `lumens`, a spot's edge by its `inner_cone_angle` and `outer_cone_angle`, a scene has an `exposure`, and `tonemap` is one of six curves or none; `sigil.kit.orbit_camera` is a camera that goes round; `cast_shadow=False` and `receive_shadow=False` leave a body, or all a group holds, out of the shadows. In a sketch that is a function the `scene` is an element, and its bodies, groups, lights and cameras are assigned to, follow signals, come and go with `each` and `when`, and are hidden and shown again by `visible` |
| Things placed round rings and ellipses and along paths | `arrange::onRing`, `onEllipse`, `along`, `cellRect`, `Turn` | 32 | `sigil.arrange`: `along` a path by a count or a spacing, over the whole of it or a part; `ring`, an ellipse by two radii and an arc by a start and a sweep; `cells` of a rectangle, and `union` for a block of them; `on_path` and `on_ring` for one place. How each turns is CSS's `offset-rotate`, and each place's `transform` puts a drawing there. An element of a tree goes along a path by `offset_path`, `offset_distance` and `offset_rotate` |
| A page that states its own surface for a scene's light | `surface::program`, `surface::unlit`, `normalFromHeight`, `compose::relief` | 29 | `sigil.surface`: `relief(drawing)` is a material whose drawing stands out of its sheet or sinks into it; `amount`, `height` and `normal` make the maps of metal, roughness, height and facing from a drawing painted once; a material takes a `normal_texture`, and `unlit` shows a drawing as it is. Not said: an occlusion map, and unlit for a part of a sheet |
| Filters past blur and shadow: bevel, blur along a direction, an outline of what is drawn, a filter on what lies beneath, a filter of the sketch's own | `Filter::bevel`, `directionalBlur`, `stroke`, `of`; `backdropFilter` | 27 | `sigil.filters`, each a function from a drawing to a composition: CSS's ten filter functions and `css(drawing, "blur(4px) saturate(1.4)")` for CSS's own text; `blur` with its own deviation across and down, along an angle; `morphology`, `color_matrix` and `displacement_map` in SVG's words; `outline`; `bevel`; one of the sketch's own is a `shader` over the drawing. What is filtered is a graphics or a tree of its own, shown with `image`. An element declares them with `filter`. Not said: a bevel that reflects a picture, a blur that a map varies |
| Easings, waves, chance and envelopes as signals | `chance::`, `envelope::` | 26 | `sigil.motion`: CSS's easings by name, as text or as calls, with the families from `sine` to `bounce`; `sine`, `square`, `sawtooth` and `triangle` with a frequency or a period and a phase; `envelope` with attack, decay, sustain and release; `random`, `random_item` and `noise`, the same for the same seed and index, at a number or at a place. A curve through points in space is geometry and is not among them |
| Entrances, exits and transitions | `enter`, `exit`, `transition`, the kit's entrances | 24 | CSS's `transition` on any declaration with values between; `starting_style` is what an element enters from and `ending_style` what it leaves to, kept in the tree until it has gone; a keyed element that comes back turns round from where it is. An `ending_style` states a transition or a delay of its own, so the rows of a list leave one after another. The rows of a list come and go with `each`, which hands a row its place in the list as a live value and shows its `fallback=` while the list is empty, and what a condition shows with `when`, which may hold the same things again each time it opens. A part that fails gives way to a fallback by `sigil.signals.error_boundary`, while everything beside it goes on, and a new row that fails, in its component or in a live value, is left out alone. Not said: an element carried to its new place when layout moves it, an element with no `ending_style` waiting for what it holds to leave |
| Which sibling stands in front | `zIndex` | 19 | `z_index` |
| Stretches of a text in their own type and colour | `span`, `weave::rich` | 17 | `span`, with a `background` behind its words |
| Stock effects on the glyphs of a text | `textFx` | 17 | `sigil.glyphs`: `split` a layout into its glyphs, words or lines, each piece drawn moved, turned, scaled, skewed and faded about its own centre, or another `transform_origin`, by a `Move`, tinted, outlined and told which word it is in; `enter`, `wave` and `jitter` answer a move for a piece's turn and the time, from any end, the middle or both edges, by a step, a total or a list of cues, and `scramble` a text that settles. In a tree, `text(..., move=, by=)` |
| One shape at many places from arrays | `instancing::`, `mesh::Cloud`, `points::` | 16 | `graphics.instances(mark, position, rotate=, scale=, fill=, stroke=, opacity=, blend_mode=, stroke_scaling=)` and `graphics.lines(ends)` on the pen, `sigil.world.instances(body, position, rotation=, scale=, color=)` in a world, each one operation; `tint=` multiplies whatever paints a mark. Not said: a stroke weight for each line, a material or texture for each body |
| Surfaces and lights past the plain ones: a clear coat, glass and the colour of its body, light through paper, a shine drawn out one way, velvet, a shine of its own colour; a rectangle of light, a lamp that is a ball, the soft shadows of both, a sky over a ground, an environment that lights a scene, is mirrored in it and is seen behind it | `clearcoat`, `clearcoatRoughness`, `transmission`, `ior`, `thickness`, `attenuationColor`, `attenuationDistance`, `anisotropy`, `anisotropyRotation`, `sheenColor`, `sheenRoughness`, `specular`, `specularColor`; `rectLight`, `sphereLight`, `hemisphereLight`; an environment's `intensity`, `diffuse`, `specular`, `rotation` and `shown` | 14 | `sigil.world`: `material(clearcoat=, clearcoat_roughness=, transmission=, diffuse_transmission=, thickness=, ior=, attenuation_color=, attenuation_distance=, anisotropy=, anisotropy_rotation=, sheen_color=, sheen_roughness=, specular=, specular_color=)`, in glTF's measures; `rect_light`, `radius` on a `point_light` or a `spot_light` and `angular_size` on a `directional_light`, each with `shadows=True`; `scene(ambient_ground_color=)`; `environment(panorama, intensity=, diffuse=, specular=, rotation=)`, where `intensity` is of both and each may be a signal, given to `scene(environment=)` and, to be seen, as its `background` |
| A drawing on a layer of a surface: a clear coat only where it says, a coat's own normals, brushing that follows an outline, several finishes on one page | `clearcoat` given a map, `clearcoatNormal`, `brushed`, finishes laid over one page | 6 | `material(clearcoat_texture=, clearcoat_roughness_texture=, clearcoat_normal_texture=, transmission_texture=, anisotropy_texture=, sheen_color_texture=)`, in glTF's measures, each a drawing beside the number its white stands for; `sigil.surface.brushed` makes the ways of a brushing from a drawing and `sigil.surface.normal` a coat's normals; several finishes on one page are the page painted once in its colours and once for each amount |
| A thin film's colours, and glass that splits colours | `iridescence`, `iridescenceIor`, `iridescenceThickness`, `iridescenceThicknessMap`, `dispersion` | 3 | `material(iridescence=, iridescence_ior=, iridescence_thickness=, iridescence_texture=, iridescence_thickness_texture=)` and `material(transmission=, thickness=, dispersion=)`, in glTF's measures; a thickness that runs from one number to another is a drawing whose darkest is the share the one has of the other |
| A light from one face of a disc | `diskLight` | 1 | `disk_light(position, target, radius=)`, mirrored round, with `shadows=True` as soft as it is large |
| An image fitted to its box | `Fit` | 15 | `object_fit` on an `image` |
| Fills that repeat, and a region cut from an image | `Repeat::Repeat`, `imageRegion` | 15 | `sigil.fills.tile(drawing)` in CSS's words for a background: `repeat` each way, `space`, `round` and one reflected, `size`, `position` and an `angle` for all of them; `sigil.fills.region(image, x, y, width, height)` cuts one picture out of a sheet; `image_rendering="pixelated"` keeps an image's pixels square |
| Text along a path | `textOnPath` | 13 | the pen's `text_on_path` and `TextLayout.on_path`, in SVG's words: `start_offset`, `text_anchor`, `side`, `baseline_shift`, `text_length` with `length_adjust`, and `offset_rotate` for how each letter is turned; in a tree, inside a `canvas` |
| The letters of a text outlined and dressed by their own shape | `decorationOutline` | 13 | `text_stroke` on an element, a width and a colour or a `Stroke` with its join, cap and dashes, over the fill or under it by `paint_order`; `Piece.draw(stroke=)` and the pen's `stroke` for letters a sketch draws. What a picture shows, letters or any other silhouette, is outlined, bevelled and lit by `sigil.filters` and an element's `filter`. Not said: a stroke or a `color` laid against the box, and a line of its own for one span |
| Glow | `Filter::glow` | 13 | `sigil.filters.glow(drawing, radius=, strength=, color=)`, the drawing over its own light |
| Bloom | `Filter::bloom`, `world::bloom` | 12 | a scene's `bloom`; of a drawing, `sigil.filters.bloom`, and `bright_pass` for the bright part by itself |
| Text flowing round its siblings and on from frame to frame | `contentFlowAround`, `textThreadTo`, `Story` | 12 | `float` with `shape_outside` and `shape_margin`, `wrap_flow` round an element out of the flow, `column_count` and `column_width` on a text, and `flow_into` and `flow_from` for one text continued through a chain of elements, `orphans` and `widows` kept; vertical text round the same floats and shapes, or round any path in a `Flow` of `sigil.text` made with its `writing_mode`. Not said: a break forced before a given paragraph |
| Text standing in columns | `WritingMode` | 11 | `writing_mode`, with `text_orientation` for which way characters stand and `text_combine_upright` for a few set across the column in the room of one |
| Strokes laid by a brush: a tip put down many times along a path, by pressure, tilt, speed and chance | `brush::Tool`, `brush::Scatter`; `marker`, `line`, `spline` of a brush | 11 | `sigil.brush.paint(graphics, path, brush)`, with `pencil`, `ink`, `nib`, `marker`, `charcoal`, `pastel`, `crayon`, `dry_brush`, `watercolor` and `spray`, any setting of which may be changed and driven by the hand, its speed worked out from `time` where that is what is known; dabs are spaced by a share or in units, jittered, laid several at a place, scattered over a radius or an area and set off the way the pen leans; the tip may be a path, an image or a drawing. Not said: pigment gathered along the edge of a wet stroke, and a stroke of more than one colour, which is laid in pieces, each a call with a colour of its own (`python_botanical_study`), or worked out as arrays of the sketch's own, hair by hair, where a stroke is to have a thickness and to take up what it lies on (`painted_fields`) |
| Lengths that follow the type: ems of an element's size, rems of the root's, and points | `_rem`, `_em`, `weave::em`, `"0.75rem"`, CSS's `em` and `pt` | 11 | text such as `"1.5em"`, `"0.75rem"` or `"12pt"` in the box layout's settings, `font_size`, `letter_spacing`, `word_spacing`, `border_radius`, `blur`, `translate_x`, `translate_y`, `transform_origin` and a `Shadow`, made units where the tree places the element; CSS's own in `sigil.page` |
| Masks by another drawing's alpha, luminance or edge | `mask`, `by::alpha`, `by::luma`, `by::edge` | 11 | `sigil.masks.mask(drawing, by)`, with CSS's `mode` of `alpha` or `luminance` and `invert`; an edge is a gradient given as the mask, a wipe when its stops move. By alpha it is vectors and needs no graphics device of itself; by luminance it is drawn on one. An element declares one with `mask_image` |
| Curves through points, and frames set along one | `curve::Spline`, `Frame`, `frames`, `hangFrames`, `project`, `poseAlong` | 9 | in the plane, `sigil.shapes.curve` through the points and `sigil.arrange.along` it; in space, `sigil.curves.curve`, `curves.along` and `curves.on_curve` for frames that do not flip, `curves.tube` and `curves.ribbon` that follow it, `curves.sweep` for an outline of the sketch's own set along it with its holes kept, and the path a camera sees |
| Paths united, cut, offset and woven over and under | `operations::`, `path::Region`, `crossingPatch`, `path::crossing` | 9 | `sigil.paths`: `union`, `intersect`, `subtract`, `exclude` and `offset`, each a `Path`; `displace`, a line moved sideways by a distance that varies; `weave`, strands drawn over and under one another by a rule (`alternate`, `sequence`, `pairs`, `pinned` or a function); and `crossings`, which answers where they cross and what to draw again there |
| Finding the element under a point | `hitTestable`, `boundsOf` | 8 | `Tree.hit_test`, by an element's outline and its `pointer_events`, and `Tree.find`; in a sketch that is a function `thing.elements_from_point`, `contains_point` and `intersects`, by the shape on the page, and `bounds`, the box round it as it is painted, `shape`, `place`, `to_local` and `to_global` for where a thing is, with `use_bounds(thing)` a live value of that for a wire, a text or a width to follow, `text_rects` and `text` for where its words are, `measure` for how large it would be in another room and `computed_style` for what each declaration has come to, and any element, body or group of one is told of the pointer, the wheel and the keys by `on_click`, `on_pointer_enter` and the DOM's other words, let through by `pointer_events="none"` and lit by `:hover`; in a test `sigil.testing.mount(...)`, whose `find` answers the thing by its words, a selector or its key |
| Bands whose width varies along a line, filled with one paint | `brush::ribbon`, `Ribbon`, `presets::taper`, `presets::calligraphic`, `bodyOf` | 8 | `sigil.brush.ribbon(path, width)`, a `Path` to fill, stroke or clip by, `width` one number or a run along the line, and along each line of a path of many, driven besides by what the hand did. Not said: a band with mitred corners, and one as wide as a nib held at one angle makes it, which the stroke of `sigil.brush.nib` is |
| Messages from outside | `data::connect`, `Connection`, `Message` | 8 | `sigil.feed.Feed`, opened on a `udp:`, `tcp:`, `ws:`, `wss:` or `file:` address: the newest message, every one since the last read, whether it is open, and how many came, were dropped and could not be decoded; JSON, text, bytes, Open Sound Control or a function of the bytes. One that the body of a sketch that is a function opens, or of a component in it, belongs to that and is closed with it, `on_message` hears every message in order at the start of a frame, a save hands its line on with what nobody had heard yet, as one component does to another that takes its place at the same port, `feed.listen` has other components hear them too, and `feed.open`, `feed.error` and `feed.latest` are live values there. It listens and calls out; sending back, serving a WebSocket, MIDI and shared memory are a Python library of the sketch's choosing, whose messages a feed brings where it is given a function that starts it, `Feed(source)` |
| Extruded solids and meshes read from files | `extrude`, `solids::`, `mesh::codec` | 7 | `sigil.solids`: `extrude` pushes a path into a solid with its holes kept and its edges bevelled as far as the outline has room for, whose front and sides are bodies of their own by `parts=` where each is to have its material, `cuboid(radius=)` is a box with its edges rounded, `lathe` turns a profile, `superellipsoid` is a box rounded over, `read` reads glTF, `.obj`, `.stl` and `.ply`; each answers a `sigil.world.Mesh`. Not said: writing a mesh out, Alembic and `.geo`, and a page projected down an extrusion's walls |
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
| Outlines roughened, zigzagged, puckered or twirled | `Roughen`, `Zigzag`, `PuckerBloat`, `Twirl` | 3 | `Path.transformed` by a function of all the x and all the y of an outline's places: `motion.noise` of the place for a roughened edge, and a line or two for a bloat, a pucker, a twirl or a bend, the holes and the other pieces with it; `sigil.paths.displace` moves an outline sideways by a function of the way along it, a sine for a wave or a zigzag; an edge cut to teeth may be in the `shader` that fills the shape (`black_watch`) |
| Video | `media::Video`, `deviceImage` | 2 | `sigil.video.Video`, a file whose frame at the sketch's time is shown by whatever shows a maker, in the words of HTML's video element, and `Video.frame` for the frame of a stated time; the frames stay on the device, and a still has exactly the one of its time. A sketch goes out as one with `sigil render -o` a name ending in `.mp4`, `.mov` or `.webm`, or `sigil.render_video`, and as a clip to share where the name ends in `.webp` or `.gif`, small unless told otherwise, as wide as `width=` says and no larger than `max_size=`; `region=` writes one part of it alone, of a still too. Not said: sound |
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
[each sketch](#each-sketch) are empty may stand here. So may a sketch that
draws none of the catalogue's, which [the whole](#the-whole) does not count.
A word that is added takes its row away.

A fault of a library is no missing word and stands under the limits of the
README beside its code.

| What is missing | The word an author would expect, and where | Wanted by |
| --- | --- | --- |
| The light that a colour stands for, and the colour that an amount of light is shown as. Each of these writes sRGB's curve, or a power of 2 or 2.2 in its place, for one way or for both, most of them in the program of a `shader`; the package has the curve for `color.mix` and for a scene, and keeps it to itself. The way back is a colour written as text, `color(srgb-linear ...)`, one at a time (`control_surfaces`), and `filters.color_matrix` works on the numbers of sRGB alone, so what an eye without green cones sees of a dye is worked out in Python (`phone_sky`) | `linear(color)` and the way back in `sigil.color`, after three.js's `convertSRGBToLinear` and `convertLinearToSRGB`, and the two beside `noise` in the program given to `sigil.compositor.shader` | `black_watch`, `book_of_hours`, `borges_volume`, `borges_well`, `carved_marks`, `ceramic_glaze`, `compute_variant`, `control_surfaces`, `daemon_console`, `environment_maps`, `flipbook_fire`, `float_planes`, `glass_forms`, `glow_trail`, `lantern_room`, `metal_instrument`, `metal_linework`, `painted_fields`, `passive_tree`, `phone_sky`, `scene_surfaces`, `set_stagger`, `shadow_play`, `shapeworks_lab`, `soft_boxes`, `surface_lobes`, `video_compose`, `voyager_instruction_plate`, `world_hud` |
| Rows against columns, each with its name at its head: every plating on every line, every way to take a message over every wire, every page on every body, every job on every thing. `kit.comparison` sets figures in columns and has no place for the name of a row, so each of these is a grid that is told its columns, with an empty box in the corner and the names among the cells | `kit.crossing(rows, columns, cell)` in `sigil.kit`, a cell made from the row and the column it is in | `arms_function`, `brush_botanical_study`, `brush_live_tutorial`, `carved_marks`, `ceramic_glaze`, `compute_variant`, `control_surfaces`, `environment_maps`, `foil_function`, `lantern_room`, `mesh_generators`, `metal_instrument`, `metal_linework`, `painted_fields`, `path_booleans`, `phone_sky`, `scene_surfaces`, `shapeworks_lab`, `soft_boxes`, `surface_layers`, `surface_lobes`, `wardnet_live`, `wires_function` |
| A picture of numbers finer than 256 levels and, where they are light, past white, wherever one is kept: an image from an array and the map of a material that wears it (`float_planes`), feedback, layers added and graded, a world's picture before its tone curve (`glow_trail`), and the panorama of an `environment`, in which nothing is brighter than white and a panel that lights a room has to be (`environment_maps`, `surface_lobes`, `surface_lab`), and the heights of a relief, of which a long slope has few and a low light or a mirror shows each as a line, so that a slow slope is in the mesh and only the scratches are in the map (`metal_linework`), or heights and all that is made of them are arrays of the sketch's own, since a drawing of them is cut off at black and at white as well (`painted_fields`). So a sketch that adds what several worlds show lights them at half (`set_stagger`, `shadow_play`), or takes each picture twice, once for its dark and once for its bright (`lantern_room`), and writes a tone curve again over the sum. One that reads light off a picture takes it several times, each with less of the light (`environment_maps`, `scene_surfaces`, `soft_boxes`, `surface_lobes`), and a sun is taken off its sheet and stood up as a lamp (`environment_maps`). Colours are kept multiplied by their alpha, so numbers that are no colours come out coarser the lower it is: the noise that pushes a grid, whose alpha is a noise too (`field_shelf`), and the second, the pigment and the strength that each mark carries in its colour for a program to read (`python_botanical_study`). A table of places on a page keeps each as a pair of bytes (`glass_forms`), and one that a program steps, each number in three (`compute_variant`). An array of fractions is cut off at 1, so a glow is given as a share of its peak with the peak as its strength (`flipbook_fire`), and a depth of enamel as a share of the deepest, while a face that leans hardly at all from true is a step or no step of 256, and each pixel of it is moved up or down by chance to hide that (`shapeworks_lab`). So how deep a glaze lies is written in two channels, the whole steps in one and the rest in the other, and put together again by the program that reads it (`ceramic_glaze`), and a lamp that is brighter than the white of its room is mirrored cut off there (`carved_marks`) | `color_type="float16"` of `io.image`, which would read an `.hdr` and an `.exr` so, of a composition, the maps of `sigil.surface` among them, and of a `World`, the last two with a linear `color_space`; SVG's component transfer in `sigil.filters`, and beside it the curves of a scene's `tonemap`, for such a picture | `carved_marks`, `ceramic_glaze`, `compute_variant`, `environment_maps`, `field_shelf`, `flipbook_fire`, `float_planes`, `glass_forms`, `glow_trail`, `lantern_room`, `metal_linework`, `painted_fields`, `python_botanical_study`, `scene_surfaces`, `set_stagger`, `shadow_play`, `shapeworks_lab`, `soft_boxes`, `surface_lab`, `surface_lobes` |
| How bright a colour is to the eye, for the grey of a picture, for a tone curve that keeps its hue, or for a light that is to deliver what it says whatever its colour: a colour takes light away, so a lamp of a warm one gives less than its `intensity` and has to be divided by this (`lantern_room`). Each of these writes the three shares of red, of green and of blue out, in Python or in the program of a `shader` | `luminance(color)` in `sigil.color`, after Bevy's `Luminance`, and the same in the program given to `sigil.compositor.shader` | `andromeda_optical_lab`, `borges_well`, `brush_engine_atlas`, `carved_marks`, `compute_variant`, `environment_maps`, `flipbook_fire`, `lantern_room`, `metal_instrument`, `metal_linework`, `painted_fields`, `phone_sky`, `python_flipbook_fire`, `scene_surfaces`, `set_stagger`, `soft_boxes`, `stargate_slit_scan`, `stock_materials`, `surface_lobes`, `tonhalle_posters` |
| Layers of a noise summed in the program of a `shader`, each finer and weaker than the one before. Each of these writes two to six, in shares and at sizes of its own | one function over `noise`, in the program given to `sigil.compositor.shader` | `chladni_tab1`, `compute_variant`, `cosmati`, `environment_maps`, `fallout2_charsheet`, `flipbook_fire`, `fludd_monochord`, `kumiko_asanoha`, `material_children`, `mesh_generators`, `metal_instrument`, `minard_1869`, `penrose_paving`, `python_botanical_study`, `shahnameh_folio`, `surface_layers`, `surface_lobes`, `text_paints` |
| Many places in one call, as `instances` takes them. What is asked of a path, of a curve or of a camera answers one place, or a list of values, so each of these goes round a loop and gathers what it needs in an array: the places along an outline, by `point_at_length` (`blend_options`, `brush_botanical_study`, `brush_engine_atlas`, `brush_live_tutorial`, `metal_linework`, `painted_fields`, `path_booleans`); how far each of a whole sheet of places is from one and on which side, where `nearest` and `contains` take one place (`carved_marks`, `shapeworks_lab`); whether each lies inside, by `contains` (`brush_engine_atlas`, `engine_turning`); the places along a curve in space, with the ways up and aside, out of the frames of `curves.along` (`compute_variant`, `first_light`); and where a camera sees them, which `scene.project` answers of one, in a sketch that is a function, so that a camera is written again for some hundreds in every frame (`hitman_verlet`) or for all the points of a mesh (`glass_forms`), and a short curve through the place stands in for it where a class renders the scene (`yarn_marquee`) | arrays taken and answered by `point_at_length`, `nearest` and `contains` of a `Path`, a form of `sigil.curves.along` whose places are arrays, and `project(points, width, height)` of a camera, after three.js's `Vector3.project` | `blend_options`, `brush_botanical_study`, `brush_engine_atlas`, `brush_live_tutorial`, `carved_marks`, `compute_variant`, `engine_turning`, `first_light`, `glass_forms`, `hitman_verlet`, `metal_linework`, `painted_fields`, `path_booleans`, `shapeworks_lab`, `yarn_marquee` |
| A word on the page that stands where a point of a scene is seen, and goes with it: the name of a lamp, what a leaf is doing, a number over a head or beside the joint of a lamp. Each asks `scene.project` for the place, takes the corner of the scene from it and assigns the two numbers to the element, in every frame, or once for a scene that stands still | an element that is a child of a scene or of a body and is drawn upright over it, after the `Html` of drei, in `sigil.world` | `arms_function`, `compute_variant`, `control_surfaces`, `flipbook_fire`, `lantern_room`, `mesh_generators`, `metal_instrument`, `metal_linework`, `python_flipbook_fire`, `scene_surfaces`, `shapeworks_lab`, `soft_boxes`, `surface_lab`, `surface_layers`, `world_hud` |
| What one body does to the light of another, past the shadow it casts from a lamp. The surroundings light the ground at the foot of a body as if nothing stood there, so a soft dark disc is laid under each, or the dark is worked out and painted into the sheet that is mirrored (`environment_maps`); what a body gives off lights nothing near it, so a lamp stands in the hot end of the iron, and one in each flame (`lantern_room`); a lit wall sends nothing back, so a rectangle of light is laid on it by hand (`lantern_room`), and a lamp stands before a white card (`soft_boxes`), and two dozen before a wall that shows a page (`scene_surfaces`), and gold throws none of its colour on what stands beside it (`shapeworks_lab`); glass, and paper that lets light through, are taken for solids by the shadows, so a glass casts none at all (`surface_lab`, `painted_fields`, `soft_boxes`), nor does a bubble (`surface_lobes`), or is shown beside one that does (`compute_variant`), its shade and the light it gathers are painted on the table by a program (`glass_forms`) or are a stain laid on it (`surface_layers`), and a lantern of four colours is four pictures added (`lantern_room`); and a surface mirrors the lamps and the surroundings and not the wire that stands on it, nor is it dark between grains that touch (`metal_linework`), so a polished desk wears a second scene, seen from under it (`scene_surfaces`). What is hollow has the same want: even light reaches the foot of a cut, a bottle and a pocket whole, so how much of the sky each place has over it is worked out and painted into its colour, where it dims the lamps as well (`carved_marks`, `ceramic_glaze`), and the inside of a case is laid in a dark of its own (`metal_instrument`) | the shade of what stands near, after the ambient occlusion of Bevy and of three.js, what stands near seen in what mirrors, after Bevy's screen space reflections, its light probes and the `Reflector` of three.js, an `emissive` that lights what is round it, and light that comes back from what is lit, and light let through, in its colour, by the shadow of a `transmission`, and an `occlusion_texture` of a material that weighs the light from all round alone, as glTF has it, in `sigil.world` | `carved_marks`, `ceramic_glaze`, `compute_variant`, `environment_maps`, `glass_forms`, `lantern_room`, `metal_instrument`, `metal_linework`, `painted_fields`, `scene_surfaces`, `shapeworks_lab`, `soft_boxes`, `surface_lab`, `surface_layers`, `surface_lobes` |
| The pixels of an element, of a scene, of a fill or of a composition, for a sketch that measures what it shows, or that stands stills of a scene beside a live one (`arms_function`, `carved_marks`, `metal_instrument`). `sigil.render` takes a sketch, and `render_cpu` a finished picture with no `shader` in it, so nearly all of these declare a second sketch round what they measure, within a function, and render that, `brush_botanical_study` works its clouds out as an array in the place of a `fills.turbulence`, and `brush_engine_atlas` leaves out how much of a stroke its paper, a `fills.tile`, lets through. What comes back has been through the curve of the page, so one that measures light turns it into amounts of light again (`environment_maps`, `scene_surfaces`, `soft_boxes`, `surface_lobes`). Each waits for the device, so none does it in every frame | `render(element, size=(width, height))`, and the same of a fill, in `sigil`, a scene with its light as it is, in fractions, and beside it one that does not wait and hands the pixels over in a later frame, after three.js's `readRenderTargetPixelsAsync` | `arms_function`, `brush_botanical_study`, `brush_engine_atlas`, `carved_marks`, `compute_variant`, `environment_maps`, `field_shelf`, `lantern_room`, `metal_instrument`, `metal_linework`, `scene_surfaces`, `soft_boxes`, `stock_materials`, `surface_lobes` |
| A flat drawing lit by its own relief: metal that is cut, a leaf of gold on its cushion, a coat of paint, glazed clay. Each reads a drawing of heights in a program of its own; `surface.normal` makes such a map for a body of a scene alone | `diffuse_lighting(heights, ...)` and `specular_lighting(heights, ...)`, after SVG's `feDiffuseLighting` and `feSpecularLighting`, in `sigil.filters` | `book_of_hours`, `chaucer_astrolabe`, `chladni_tab1`, `engine_turning`, `fallout2_charsheet`, `passive_tree`, `shahnameh_folio`, `voyager_instruction_plate`, `zellige` |
| The turn that faces a point, for a body or for an array of places, as a card that stands for a flame or a point of light is to face the eye wherever that goes, and the panel or the shade of a light what the light is aimed at (`lantern_room`, `soft_boxes`), and each tile on a dome away from its middle (`shapeworks_lab`) | `look_at(position, target)` in `sigil.world`, after three.js's `lookAt`; its `Sprite` faces the camera by itself | `ds2_bench`, `first_light`, `flipbook_fire`, `glow_trail`, `lantern_room`, `python_flipbook_fire`, `shapeworks_lab`, `soft_boxes` |
| A still of a sketch that listens, which is to need no sender and to open no port. A recording of a feed is timed and played by hand, in a function of the frame or by a program that is told the time (`control_surfaces`, `wardnet_live`), and an audience is played from a seed until the door opens (`phone_sky`) | `Feed(url, replay=path)` in `sigil.feed`, a recording played by the sketch's clock in the place of its address | `channel_bind`, `control_surfaces`, `cue_deck`, `feed_events`, `feed_sky`, `phone_sky`, `python_market_tape`, `wardnet_live` |
| Where on a body a drawing lies, and how large. Each shape spreads its drawing over itself from edge to edge, by shares of the body and not by its lengths, once and no more. So a strip is to wear the part of the plank that it was sawn from (`kumiko_asanoha`), a thing of wood the grain of the board that it stood in (`mesh_generators`), a spark one cell of a sheet of flames (`flipbook_fire`, `python_flipbook_fire`), a ring as many tickets as go round it with their type the right width (`scene_surfaces`), and gold leaf, an engraver's cuts and the wear of an edge are to be as large on one body as on another, and one sheet over face, bevel and walls, where a `solids.extrude` begins it anew on each (`shapeworks_lab`). And every copy of `instances` wears the same of it. So strips, sparks, the wood and all that is worked in metal are put together again from their corners, each told where on the texture it is, the last with how large its sheet is and where that has its edges and its hollows, the sparks are a call of `instances` for each cell of the sheet, and the tickets are drawn side by side on one page as often as was worked out. The marks of a tool are so many to a millimetre, so every finish is drawn anew for each face that wears it, by how wide and how high that is (`metal_instrument`). And a program that is worn is told its rectangle and nothing of the body, while a glaze runs down a wall, pools on a floor and thins over a lip, and a dip line is level, so where each point of the sheet is, which way it faces and how far round the pot is there are worked out in arrays, and the glaze from them (`ceramic_glaze`) | `texture_offset=` and `texture_scale=` of a material, after glTF's `KHR_texture_transform`, with a drawing that comes round again past its edge, an array of offsets for `instances`, how large the sheet of a body is each way, in its own units, and a word that takes the places from where a point is in the body and not from its shape, as triplanar mapping does, a `size=` of a `texture` in those units, and the place and the facing of each point handed to a program that is worn, in `sigil.world`; of `sigil.solids.extrude`, a function for them, after the `UVGenerator` of three.js's `ExtrudeGeometry` | `ceramic_glaze`, `flipbook_fire`, `kumiko_asanoha`, `mesh_generators`, `metal_instrument`, `python_flipbook_fire`, `scene_surfaces`, `shapeworks_lab` |
| A `shader` whose uniforms are signals. The whole program is wrapped in a `computed` that reads them | a signal for a uniform of `shader`, as an element's declaration takes one, in `sigil.compositor` | `ds2_bench`, `fallout2_charsheet`, `field_shelf`, `flipbook_fire`, `genesis_fire`, `passive_tree`, `python_flipbook_fire` |
| One scene in several views. A body stands in one scene, so what is seen six ways is made six times (`environment_maps`), a garden is stood up again for each still of it, in other surfaces, from another place, or in flat colours that number its parts and tell how far off each is (`compute_variant`), a stand is made again for every side it is seen from and for what its desk mirrors (`scene_surfaces`), a set for the ladder it is looked at from (`soft_boxes`), a table for the camera that a lamp's arm holds over it (`arms_function`), an instrument for each side of it that is shown (`metal_instrument`), and all that stands in a room is made again in black for a picture of the light in its air alone (`lantern_room`) | a view of a scene with a camera of its own and a material laid over a part of it, after the `overrideMaterial` and the layers of three.js, which can also answer how deep each pixel is and which body and which place is seen there, not smoothed at an edge, in `sigil.world` | `arms_function`, `compute_variant`, `environment_maps`, `lantern_room`, `metal_instrument`, `scene_surfaces`, `soft_boxes` |
| A coat that is a layer and not a shine alone: with a colour and a depth, as a lacquer over copper, an enamel in its cell or an old varnish has, which is darker where it lies thicker and where it is seen aslant; with a place in the order, as a dull varnish over a sharp ground, or a film on a coat and not beneath it; and with what it does to what it lies on, as water makes a stone dark. A `clearcoat` is clear however deep it is said to be, it lies over all else, and `attenuation_color` is of glass that is looked through. So the colour of the coat is worked into what is under it, and only its shine is a layer (`metal_linework`, `painted_fields`), an enamel by how deep it is worked out to lie at each place (`shapeworks_lab`), a wet stone is painted darker (`surface_lobes`), or each coat is a body of glass of its own, a little larger than the last (`surface_layers`). So is a celadon that pooled and an enamel ground level (`carved_marks`), and every glaze, by how much of each colour its depth takes, going in and coming out again, and by the clay that is under it; since that is worked out for an eye straight before it, none deepens on a slant (`ceramic_glaze`) | `clearcoat_color`, a thickness and an `ior` for it, each number with its drawing, after OpenPBR's `coat_color`, `coat_ior` and `coat_darkening`, among the words of `sigil.world.material`, and more than one coat, in the order they are given | `carved_marks`, `ceramic_glaze`, `metal_linework`, `painted_fields`, `shapeworks_lab`, `surface_layers`, `surface_lobes` |
| The part of a path between two distances as a path of its own, for a line that is still being drawn, or a side that is cut off where it meets the next. A dash of the whole stands in, or a line through places taken along it (`path_booleans`) | `paths.trim(path, start, end)` in `sigil.paths` | `chaucer_astrolabe`, `contour_poses`, `flourish`, `nightingale_coxcomb`, `path_booleans`, `stroke_atlas` |
| Letters as the strokes a hand or a cutter makes, in their order | a font of single lines whose layout answers its strokes, in `sigil.text` | `book_of_hours`, `command_of_hand`, `engine_turning`, `hitman_verlet`, `python_botanical_study`, `severance_macrodata` |
| Letters of the sketch's own drawing as a face, which `register_font` takes as a font file alone: tables of dots for a terminal, a game or the skin of a player, and outlines made for one poster. Each keeps its letters beside the sketch and sets every line by itself, with no layout, no `span` and no effect | a font made of characters, each a picture or a path with its advance, or read from a BDF file, then named as a `font_family`, in `sigil.text` | `constructivist_radio`, `daemon_console`, `fallout2_charsheet`, `form_system`, `winamp_base`, `xcom_battlescape` |
| A list of readings with a remark after each or a line between them, and a feed's own state as a piece: where it listens, whether it is open, how many came, were let go and could not be read, and who sent last | a note for a reading and `ruled=` of `kit.output`; `kit.connection(feed)` | `channel_bind`, `control_surfaces`, `feed_events`, `feed_sky`, `phone_sky`, `wardnet_live` |
| Ink and paint that take away the more light the thicker they lie, and add up where one lies over another. `multiply` has a colour and how much of it covers, and no thickness, so each of these adds up what is taken of red, of green and of blue in a program of its own, or in arrays, where a paint scatters light besides, so that a blue and a yellow come to a green and not to the grey of `color.mix` (`painted_fields`) | a blend beside `multiply` whose alpha is how thick a colour lies, in `sigil.compositor`, and a mix by what two paints take away and scatter beside `mix` in `sigil.color` | `chevreul_circle`, `chladni_tab1`, `command_of_hand`, `minard_1869`, `painted_fields`, `python_botanical_study` |
| What a mesh holds, by name, how large it is, and the same mesh with its points elsewhere. `measures` answers four lists in an order that has to be known, so each of these takes them apart by where they stand, and how large a body is has to be worked out from its points (`glass_forms`, `mesh_generators`). A form that is made cannot be bent, twisted, thinned or cut by a rule, as `Path.transformed` bends an outline, so a sketch moves the points, works the light out anew and makes another of them, and finds for itself what a plane cuts it in (`mesh_generators`), bends a plate over a ball so, whose flat face has no point but on its rim, and joins the wall of a cell to its floor by shifting the numbers of the triangles (`shapeworks_lab`) | `positions`, `normals`, `uvs`, `indices` and `bounds` of a `Mesh`, its `transformed(function)`, `section(plane)`, which answers a `Path`, and several joined to one, as `mergeGeometries` of three.js does, in `sigil.world` | `glass_forms`, `mesh_codecs`, `mesh_generators`, `scene_surfaces`, `shapeworks_lab`, `world_study` |
| How bright a face is, in one measure for all that has one: a light with a size, a body that glows, the surroundings and what is `unlit`. The `intensity` of a light is in lumens, that of an `environment` in candela per square metre, an `emissive_strength` is how many times its own colour a body glows, and what is `unlit` is as bright as its colour, takes no `emissive` and is left out of the tone curve, so a lamp and the body it is seen as are matched by a sum of the sketch's own (`lantern_room`), and a page that is lit from behind is no part of the light round it (`glass_forms`, `scene_surfaces`). `lumens` says what is delivered at a distance and is told the size once more, and by that a larger panel is a dimmer one in every mirror. The `exposure` of a scene is both how far the camera is open and the unit its lamps are stated in, while surroundings that say nothing stay as they are, so a sheet says how much light its white is in units of the sketch's own (`environment_maps`). So a sketch works the lumens out of a brightness and an area (`metal_instrument`, `soft_boxes`), and `kit.studio`, for its panorama, the brightness out of what a panel delivers | a luminance for a light that has a size, as the `intensity` of three.js's `RectAreaLight` is, or a function beside `lumens`, and the same measure for an `emissive`, and a unit of light for a scene apart from its `exposure`, in `sigil.world` | `environment_maps`, `glass_forms`, `lantern_room`, `metal_instrument`, `scene_surfaces`, `soft_boxes` |
| The ground of a studio as one sheet of paper that goes up behind what stands on it, with no horizon. The `floor` of `kit.studio` is level and ends some way off, `ground` colours that and what a mirror sees below, always shaded, and `background` is what is seen past the edge, and none of the three meets another. So each of these bends a sheet of its own by a formula, most of them darker as it goes up; and the ground in a mirror is not as bright as the one it stands for, so a panel is laid where the paper is (`metal_instrument`), and an even white all round is a program and no studio (`ceramic_glaze`) | `sweep=True` beside the `floor=` of `sigil.kit.studio`, a floor that turns up into a wall, and the ground of `studio_surroundings` as bright as that floor is lit | `ceramic_glaze`, `environment_maps`, `metal_instrument`, `soft_boxes`, `surface_lab`, `surface_layers` |
| Small letters of whole pixels fitted to them by the instructions their face carries, so that every stroke is as wide as the next. Pillow draws them for four of these | hinting under `font_smooth="never"`, or a `font_hinting` beside it, in `sigil.text` | `pixfont_dotsprite`, `spacejam_1996`, `thaumonomicon`, `vagrant_story_target`, `winamp_base` |
| A picture broken into dots whose size is its shade, as through the screen of a printer, or as holes in a slide that let light through by how many and how large they are (`lantern_room`). Of a gradient it is the halftone that swells along a ramp | `halftone(drawing, pitch, angle=)` in `sigil.filters` | `constructivist_radio`, `field_shelf`, `lantern_room`, `stock_materials`, `tonhalle_posters` |
| More of chance in the program of a `shader`, which calls `chance` and `noise` of a place in the plane: a noise of three coordinates (`genesis_fire`), three numbers for one place (`genesis_fire`, `chevreul_circle`) and the nearest of points strewn one to a cell (`book_of_hours`, `chevreul_circle`, `surface_lab`, `surface_layers`) | a `noise` of a `vec3<f32>`, and a function for each of the others, in the program given to `sigil.compositor.shader` | `book_of_hours`, `chevreul_circle`, `genesis_fire`, `surface_lab`, `surface_layers` |
| How finely a stock body is cut. A `torus` seen close shows the flats of its ring and its tube, and one is a `solids.lathe` of a circle instead (`surface_lab`); a ball with more sides than a `sphere` has is a `solids.superellipsoid` of exponent 2 (`environment_maps`, `scene_surfaces`, `surface_lab`) | `radial_segments` and `tubular_segments` of `sigil.world.torus`, `width_segments` and `height_segments` of `sigil.world.sphere`, after three.js's `TorusGeometry` and `SphereGeometry` | `dart_flight`, `environment_maps`, `scene_surfaces`, `surface_lab`, `vagrant_story_target` |
| A body of glass that light goes through from one side to the other. A surface bends what is behind it once, by its front, and one number, its `thickness`, is for the whole of the body, both how much colour it takes up and how far behind it the bent view is looked for. So what thins at its rim bends what is behind the rim too far and colours it too deep: a lens (`glass_forms`), a tumbler whose wall and foot are one number (`surface_lab`), a coat of dye that pools (`surface_layers`). A hollow body looks as a solid one does (`soft_boxes`), the far side of a tumbler is one body more (`surface_layers`), a prism shifts a page and does not turn it, a ball does not turn over what is far behind it, a rod in water is not broken at the surface, a reading glass enlarges only once it is told that it is as thick as it is held off the page (`arms_function`), and nothing is mirrored within; so the light is followed through each body in Python and a program reads the page where it ends (`glass_forms`) | `thickness_texture=` of `sigil.world.material`, as glTF's `KHR_materials_volume` has it, and beside it a word by which the back of the body is found and bends the light again | `arms_function`, `glass_forms`, `soft_boxes`, `surface_lab`, `surface_layers` |
| A drawing carried by a light, as a slide is by a lantern or the gathered light under a glass by the sun. The slides are sheets of holes that stand before three spots and cast their shadow (`lantern_room`), and the light on the table is painted there by a program that lights the table too (`glass_forms`). A picture that gives off light is said three times, as a sheet that glows, as rectangles of one colour each and as the panorama that is mirrored (`phone_sky`), or as a face and two dozen lamps before it, each in the colour of its part (`scene_surfaces`). A window with bars and the ring of a dish are laid out of many lights, so that a mirror has their shape (`soft_boxes`) | `texture=` of `sigil.world.spot_light`, `point_light` and `directional_light`, after the `map` of three.js's `SpotLight` and Bevy's `SpotLightTexture`, and the same of `rect_light` | `glass_forms`, `lantern_room`, `phone_sky`, `scene_surfaces`, `soft_boxes` |
| A drawing fitted to the program that reads it. In a composition an image or a world is stretched over the whole, and a graphics, a page or a tree is drawn from the corner at its own size and is nothing past that, so `sample(input0, uv)` means one thing for the one and another for the other, and a program that serves both has to be told the size of what it is given. `texture(drawing, width, height)` says besides how finely a program is drawn and how much room its inputs have | `object_fit` for an input of `sigil.compositor.shader` and a layer, as an `image` has it, and a size of a `texture` that is how fine it is alone | `ceramic_glaze`, `environment_maps`, `scene_surfaces`, `surface_layers`, `surface_lobes` |
| A material for a part of a surface. A body wears one, and a mark, a stroke and a mask have a colour and no more. So one laid over another as far as a mask is light is a map made of each word from what the two say of it, a number or a drawing: colour, roughness, metal and facing, the colours mixed as they are written and not as light, while every other word, a coat and a film among them, stays as the one beneath has it (`surface_lab`). What has happened to a line, its scratches, its hollows and its heat, is one drawing, out of which a program for each word of the material reads that word's answer (`metal_linework`). Wood, paint, leaf and varnish on one panel are arrays, one for each amount, which every stroke writes to, and twelve maps are made of them (`painted_fields`). Clay, leaf and grime, or bronze, its brown and its green, are a list of layers of one colour, one metal and one roughness, which three programs lay over one another (`shapeworks_lab`). `sigil.finishing.sheet` takes such pairs, a die and its finish, for paper alone. What a cut leaves bare, what is laid in it and what is worn off its edge are arrays of colour, roughness, metal and coat, mixed one over another by how much of each a place has (`carved_marks`) | `mix(base, top, mask)`, after the `mix` of MaterialX and of three.js's shading language, in `sigil.world`; a `material` where a pen and an element take a paint, with the drawing then worn whole | `carved_marks`, `metal_linework`, `painted_fields`, `shapeworks_lab`, `surface_lab` |
| Two of CSS's own spellings that a box refuses: `display="contents"` and a `subgrid`, which would stand the captions of a `kit.comparison` level | the same words, in `sigil.elements` | `mesh_codecs`, `live_settling`, `resource_hub`, `routers_straight` |
| The area that a nib held at one angle covers, as an outline or in pieces that each take their own ink. `brush.nib` lays marks of one paint | the slope of a nib for `brush.ribbon`, which answers a path, and that path in pieces, in `sigil.brush` | `book_of_hours`, `chaucer_astrolabe`, `command_of_hand`, `stroke_atlas` |
| What a feed says besides the data of the messages it read. `arrive` is given the data alone, so who sent travels in it, and so does news of a source itself, that it is open or that it failed and why, which the page then keeps in signals beside those of the feed (`control_surfaces`, `wardnet_live`), or the sketch goes without a feed (`phone_sky`). `decode` is not told who sent, and a message keeps none of the bytes it was read from, so a page that shows both keeps them by the function that decodes them (`control_surfaces`), or has one that never raises and answers why something could not be read (`wardnet_live`), and one that has no such function asks in every frame whether `feed.undecodable` has grown (`feed_sky`). And `feed.open` says that this end listens: whether anybody still speaks, or has been silent for too long, each works out from when the last message came | `arrive(value, origin=)`, and a second function given to a source by which it says that it is open or that it failed, after the `from` of Solid 2; `raw` of a `Message`; `on_error=` beside `on_message=`, after the web's `onmessageerror`; a live value that turns true after so long a silence; in `sigil.feed` | `control_surfaces`, `feed_sky`, `phone_sky`, `wardnet_live` |
| Whether a sketch is watched or drawn as a still. Two open the doors that others may come by only once so many seconds have passed (`phone_sky`, `wardnet_live`), another opens its own in a still too (`cue_deck`), and one that has more light to work out than a frame has time for compares the clock with the time its still is taken at (`lantern_room`) | `context.live` in `sigil.context` | `cue_deck`, `lantern_room`, `phone_sky`, `wardnet_live` |
| What a place of `instances` has of its own past its place, its turn, its size and its `color`, which is a colour and an alpha and no brighter than white. So sparks that cool as they rise are four bodies, each of one heat (`flipbook_fire`), or grow fainter by their alpha (`python_flipbook_fire`), pads and lamps that are each lit by themselves are a body each (`control_surfaces`), and the places that a rule picks are taken out of the one body and stood up as another in another surface, where they keep their `color`, since that is multiplied into any (`compute_variant`) | `emissive=` of `sigil.world.instances`, a colour or a strength for each place, `visible=` for each, and several materials with the number of one for each | `compute_variant`, `control_surfaces`, `flipbook_fire`, `python_flipbook_fire` |
| What draws, taken wherever a drawing is. A gradient is a paint: a mask takes one, and no other composition and no `texture` does, so to be filtered, read by a program or worn by a body it is a ramp drawn with a pen (`material_children`, `surface_lab`). An element of a sketch that is a function is a thing of its page, so to be worn by a body or read by a program it is described again in a `Tree` of a stated size, which keeps its own styles (`environment_maps`, `scene_surfaces`) | a `linear_gradient` and an element taken wherever a composition is, the element with a size, `texture(box(...), 320, 200)`, by `sigil.compositor` and by the `texture` of `sigil.world` | `environment_maps`, `material_children`, `scene_surfaces`, `surface_lab` |
| A section that changes as it is carried: larger, turned further, or going over into another. `curves.tube` keeps one radius and is round, `curves.sweep` carries any outline but keeps it one size and unturned, and `solids.extrude` keeps one all along. So a square bar that is twisted for part of its length is a surface by a function of two numbers (`surface_lab`); a wire that swells, rises over another or is twisted (`metal_linework`), and the shell of a machine that narrows and a key that is smaller at the top (`severance_macrodata`), are meshes stitched by the sketch; and a twisted leg, a gouged column and a bottle that is square at its foot and round at its neck are made straight and their points moved by a rule (`mesh_generators`) | `scale=` and `twist=` of `sigil.curves.sweep`, each a number or a function of the way along, and `solids.loft(sections)`, each an outline and where it stands, as CAD programs have it, in `sigil.solids` | `mesh_generators`, `metal_linework`, `severance_macrodata`, `surface_lab` |
| A band with mitred corners, of one width, of one that steps at stated distances or of one that swells. `brush.ribbon` goes round a corner in an arc, and its ends are cut off square, so what a round tool clears along a line, the slot of a disc or a groove, is that line moved to both its sides, closed, and united with a disc at each end (`path_booleans`) | `at=` in distances, a step `linejoin="miter"` and `linecap="round"` of `brush.ribbon` | `engine_turning`, `minard_1869`, `path_booleans`, `zellige` |
| One turn after another, as a ball rolls (`severance_macrodata`), or as a leaf is spun about its stalk, tipped a little and then laid along the ground at each of many places (`compute_variant`). A rod between two points is one turn that is worked out as well (`scene_surfaces`). `quaternion` makes a single turn, and `instances` refuses a body that has one of its own, so the first two multiply them by hand, the second for an array of places, with the turn that takes one direction to another. A thing of a scene answers where a point of it is and not how it stands there, so that is read off two or four of its points, and one that is given to another holder keeps the numbers it was told and jumps, unless its place and its turn are taken from the one space to the other by hand (`arms_function`) | a product of two quaternions, after three.js's `Quaternion.multiply`, and the turn from one direction to another, after its `setFromUnitVectors`, both of rows as well as of one, how a thing is turned in its scene, after `getWorldQuaternion`, and a thing given to another holder that stays where it is, after `attach`, in `sigil.world`, and `instances` of a body with a turn of its own, which comes before that of its place | `arms_function`, `compute_variant`, `scene_surfaces`, `severance_macrodata` |
| A sheet as tall as what stands on it. The `size` of a sketch is stated, and `kit.stage` puts its foot at the end of that and says nothing where what it holds is taller, or where a line of a listing runs past its box, so the height is a number written by hand, and another whenever something is added | a height of a sketch that follows from what it holds, and a warning from `kit.stage` and `kit.listing` that says by how much something stands over | `path_booleans`, `phone_sky`, `shapeworks_lab`, `wardnet_live` |
| A `Path` as what a thing made from it is kept by. It is no key, since it can be added to where it stands, so what is dear to make of an outline, a solid, a mesh, its sides in an array, is kept by the text of its SVG, which is written out at every asking, and read back where only the text is handed on | a `Path` that is not changed once it is made, equal to another by what it draws and hashed by it, in `sigil` | `carved_marks`, `metal_instrument`, `path_booleans`, `shapeworks_lab` |
| The red and the blue of a picture a little to either side of its green, as an old tube throws them. Each has it as a step in the program of its screen | `chroma=` of `sigil.filters.bloom`, and beside it a filter for the whole picture, after Bevy's `ChromaticAberration` | `ds2_bench`, `eva_magi_defense`, `eva_magi_deliberation` |
| An outline whose places are moved by a rule that goes by the way it heads there, or that shares a wave out so that it comes round whole on each of its contours: the edge of a wash whose every step is turned by what a field answers there (`brush_engine_atlas`, `brush_live_tutorial`), and a hole waved with what holds it (`path_booleans`), which takes the contours one by one and has besides to take out the loops that a hollow corner makes when it is moved past itself. The function of `Path.transformed` is told where a place is and not how the path runs through it, and `paths.displace` spreads one wave over every contour, end to end | the way each place heads and how far round its contour it is, handed to a function that asks for them, in `sigil.paths` | `brush_engine_atlas`, `brush_live_tutorial`, `path_booleans` |
| A line that grows from a place by its heading and by how it bends in each part of its way, as a stem or a tendril does. `arrange.turtle` walks equal steps, and `shapes.spiral` starts from a middle | a line of a heading, a length and its bends, in `sigil.shapes` | `book_of_hours`, `chaucer_astrolabe`, `flourish` |
| Type placed by the edges of its ink, and type grown or drawn together until it fills a width | CSS's `text_fit` in `sigil.elements`, and the bounds of the ink of a `TextLayout` in `sigil.text` | `eva_magi_defense`, `fallout2_charsheet`, `tonhalle_posters` |
| An element placed by a phrase or a letter of a text, or by another element with a second place where the first has no room | CSS's `anchor_name` on a `span` or an element, `position_anchor` and `position_try_fallbacks`, in `sigil.elements` | `axis_ripple`, `bousen`, `operator_dial` |
| What a tree is doing: whether anything in it still changes, how long its last render and paint took, how many recordings it holds, how one element's pixels were kept | `Tree.animating`, as a `Page` has it; times and a number held now beside `Tree.counts`; a reading on `Placed` | `composer_queries`, `motion_engine`, `tile_map` |
| A shadow within the silhouette of what is drawn, a spread for one that follows a shape other than the box, and a line that goes round it at a distance and turns no tighter than a knife does. All of them go by how far each place is from that edge, which nothing answers: `sigil.fills.distance` is of a path, and `morphology` grows a drawing by a rectangle. Four programs of its own work it out in `sticker_collection` | `distance(drawing)` in `sigil.filters`, and by it `inner_shadow(drawing, ...)` and `spread=` of `drop_shadow` and `glow`; `spread=` of a `Shadow` under a `border_shape` and of `paint.bevel` | `chrome_type`, `coverage_boundary`, `sticker_collection` |
| How tall the capitals of a face are. It is measured on the outline of an H (`bullets_dropcap`, `text_paints`) or written down as a number (`eva_magi_defense`) | a `cap_height` beside the `ascent` and `descent` of a `Line`, in `sigil.text` | `bullets_dropcap`, `eva_magi_defense`, `text_paints` |
| A blend for whatever the pen draws next, and one for each dab of a brush over those before it, as white charcoal that is brighter where it piles up within one stroke (`brush_live_tutorial`) | `graphics.blend_mode(...)`, p5's `blendMode`, in `sigil.draw`; `dab_blend_mode` of a `Brush` | `brush_live_tutorial`, `p5_liquid_layers`, `p5_refractive_metaballs` |
| A region covered by lines that a rule of the sketch's own lays: ruled wherever it says (`engine_turning`), or swung from an elbow and broken off (`brush_engine_atlas`). These two make the lines of the places that lie inside; `brush_botanical_study` has two straight hatches for veins that would bend away from the rib, and straight bands for a mass that would curve | a function for the region of `sigil.brush.hatch`; `strokes=` of `sigil.brush.fill`, a path or a function of the region | `brush_botanical_study`, `brush_engine_atlas`, `engine_turning` |
| A number that is told where to go and sets out from wherever it is, over a time and by an easing. `transition` does so for a declaration and a `Spring` by its stiffness, so for what a pen draws or a frame adds up each keeps where it began, when, and for how long, or steps a `Spring` in every frame, one for each number, since it takes no pair and no colour as `tween` does (`control_surfaces`, `phone_sky`) | a value that follows another so, after Svelte's `Tween`, in `sigil.motion` | `control_surfaces`, `feed_events`, `phone_sky` |
| Air that is seen: it takes the colour of what is far off, and shows a beam that goes through it. The one is worked out once, from where the eye is at first, and painted into the textures of each body (`world_hud`); for the other the room is filled with clear sheets, one behind another, that face the eye and have shadows fall on them (`lantern_room`), or each beam is a sheet of light turned to the one place it is looked at from (`control_surfaces`) | `fog=` of `scene`, after three.js's `Fog`, with a word that has the lamps light it and the bodies shade it, after Bevy's `VolumetricFog`, in `sigil.world` | `control_surfaces`, `lantern_room`, `world_hud` |
| When a message came, by the sketch's clock, and which of several feeds heard first. `time_stamp` is the time of day, while all that is drawn and every recording goes by the clock of the sketch; and a frame hears one feed to its end and then the next, so the last word is that of the feed that was opened last. So all the feeds are read together and put in order by their `time_stamp` | the time of the sketch on a `Message` beside its `time_stamp`, and all feeds of a sketch heard in the order their messages came, in `sigil.feed` | `control_surfaces`, `cue_deck`, `wardnet_live` |
| Which of the messages that wait may be let go. A feed lets go of the oldest, whatever it says, so a flood of readings, of which only the newest matters, drives out an alarm, and one loud hand those of all the others. Two make the room so large that nothing is let go (`control_surfaces`, `wardnet_live`), and the third has a queue for each hand (`phone_sky`) | a function given to `Feed` beside `capacity=` that names what a message takes the place of while it waits, and none for one that has to be heard, in `sigil.feed` | `control_surfaces`, `phone_sky`, `wardnet_live` |
| A surface by a formula, asked for a whole sheet of its places at once. `parametric` calls its function for one place at a time, and a little outside of 0 and 1 for the slope at the edge, and answers a body and no mesh to be shared. So each of these takes arrays of the two numbers, stitches the triangles and works out the way they face | `parametric` whose function takes arrays, and the same in `sigil.solids`, a `Mesh` | `environment_maps`, `surface_layers`, `surface_lobes` |
| How far an outline has to turn for that to be a corner. `stroke_corners` is not told (`contour_poses`), and `paths.corners` goes by it at a point alone: a curve between two straight lines is a corner to it however little it turns, so a sketch that counts corners leaves out all that are rounded (`shapeworks_lab`). And a corner whose point is cut off by a side too short to be seen is two, which are put together again to know how far it turns (`path_booleans`) | `threshold_angle` beside `stroke_corners`, as `paths.corners` has it, and that of `paths.corners` for rounded corners too, with a length within which several are one | `contour_poses`, `path_booleans`, `shapeworks_lab` |
| A body that is not seen and still casts its shadow, one that is not seen and still hides what is behind it, and one of which only the shadow that falls on it is seen, as the ground of a photograph is. `visible` is all three at once and `cast_shadow` the last alone. So the one is moved up the light of the sun until it is out of the picture, and shades what lies between as well, the second is `unlit` in the colour of the sky (`compute_variant`), and for the third the ground of a sheet is divided by the light that falls on it and worn by a floor that is lit anew (`environment_maps`), or a floor told the colour of the page has another, so that a case in a room is a photograph let into the page (`wires_function`) | a word for each beside `cast_shadow` of a body, after Blender's ray visibility and its holdout and three.js's `ShadowMaterial`, in `sigil.world` | `compute_variant`, `environment_maps`, `wires_function` |
| An area turned on a lathe, with what is hollow in it. A closed path is an area to `extrude` and to `sweep` and a line to `lathe`, which leaves a part of a turn open at its two ends, and of the three only `extrude` takes a `fill_rule`. So a cut body is closed by faces of the sketch's own, or by its section, thin, set at both ends, and a letter with holes is turned a line at a time (`shapeworks_lab`) | `solids.lathe` of a closed path as an area, its holes kept and its ends closed unless it is `open_ended`, and `fill_rule` of it and of `sigil.curves.sweep` | `arms_function`, `mesh_generators`, `shapeworks_lab` |
| What a light lights and what it is seen as in a mirror, each by itself. An `environment` has a `diffuse` and a `specular`, and a lamp has neither. A photographer's cards are only mirrored, and are panels of no light, or so dim that they hardly count, painted into the surroundings (`mesh_generators`, `soft_boxes`). A panel is mirrored both as a lamp and as a part of the panorama, so the room that a smooth glaze mirrors is given without its panels (`ceramic_glaze`) | `diffuse=` and `specular=` of every light in `sigil.world`, as an `environment` has them, and `cards=` beside the panels of `sigil.kit.studio` | `ceramic_glaze`, `mesh_generators`, `soft_boxes` |
| Where on the drawing it wears a body is met, by a pointer or by a ray. What is met is told as a point of space, so the sketch looks for the triangle that holds it and mixes the places of its corners, and works out from that what was pressed (`scene_surfaces`). The way back is by hand as well: a jack on a panel that a case wears is told as a place of the panel, which the sketch turns into one of the case, of the scene and of the page, in every frame, for a cord to go there (`wires_function`). A readout and a card worn by a plate in the scene are pictures there, and answer no press (`metal_instrument`) | `uv` of what `scene.raycast` answers and of a pointer's event, after three.js's `Intersection.uv`, the place in the scene of a point of the drawing, and an event passed on to a `Tree` that a body wears, in `sigil.world` | `metal_instrument`, `scene_surfaces`, `wires_function` |
| What a flat face mirrors. It shows the one place that stands where it throws the eye, and is black where nothing does. A panel of `sigil.kit.studio` is placed by a direction round the middle and is not told what is to show it. So a broad one is stood behind a sheet of brass as high as the eye (`path_booleans`), one is added for the flat faces of a bench, and which part of a cut limb shows a panel is worked out by a sum (`shapeworks_lab`). Seen with no perspective it is one tone, for the surroundings are endlessly far off, so a window with a bar is laid out of two lights where the eye sees it in the pane (`metal_instrument`) | a panel that is told the way a face looks and stands where the camera sees it there, beside `LightPanel` in `sigil.kit` | `metal_instrument`, `path_booleans`, `shapeworks_lab` |
| A surface whose heights stand in the way of light. What it is told of its heights turns its shine and casts no shadow, on itself or on what is beside it, however thick the paint, and `heightfield`, which makes a shape of heights, takes a function and no drawing. So one sheet of heights is made into a mesh, for the shadows, and into a map of the way it faces, for the shine. Every cut is such a sheet, whose near wall is to shade its far one and whose outline is to be seen from the side (`carved_marks`), and a glaze stands out from its pot by as much as it is deep, so the pot is made again as a mesh for every glaze (`ceramic_glaze`) | `displacement_texture` and its scale among the words of `sigil.world.material`, after three.js's `displacementMap`, and a drawing for `heightfield` | `carved_marks`, `ceramic_glaze`, `painted_fields` |
| A slope that ends where it meets its neighbour. `bevel_size` of `solids.extrude` is one width for a whole path, held down to what the narrowest place has room for, with no word of what it came to, and behind it the face is flat. So a limb filed to a ridge, a cell, a medal and its die are each a sheet of heights of the sketch's own, and how wide a bevel was is measured on the mesh. So is every letter cut to a V, which is deep in a stem and shallow in a hairline (`carved_marks`). And the one width is that of the rim and of each hole alike, and has the finish of the walls, so a chamfer that is brighter than its walls, and is not at every hole, is a body of its own (`metal_instrument`) | a bevel that each limb ends for itself, a face that rises by how far it is from its outline, a width for each outline, the bevel among the `parts`, and the width that was made, of `sigil.solids.extrude` | `carved_marks`, `metal_instrument`, `shapeworks_lab` |
| A grain on a relief. A surface has one place for the way it faces, and `relief` and `normal_texture` are refused together, so a medal that is only drawn on a plate goes without the unevenness that a hand leaves on every other piece. A cut is a millimetre deep and what the tool leaves on its walls a few thousandths, so the two are added as heights and the way they face is worked out in arrays (`carved_marks`), or only what the last tool left is there, and nothing of the one before (`metal_instrument`) | a `normal_texture` that lies over a `relief`, and several heights, each with a depth of its own, whose slopes are added, for `relief` and for `sigil.surface.normal`, among the words of `sigil.world.material` | `carved_marks`, `metal_instrument`, `shapeworks_lab` |
| A body with a part taken out of it, closed where it was cut. An outline has its holes taken out before it is a body, and a body cannot be cut again. So a sketch cuts a mesh by a plane, triangle by triangle, and lays a face over the cut (`mesh_generators`); a pocket is a plate with a hole through it, a floor under that and a wall between, and the wall is a plug that is seen from within, since a lone outline is always solid (`metal_instrument`); and a mark goes into the face of a flat slab and into no round thing (`carved_marks`) | `subtract` and `cut` of a `Mesh`, the new faces a mesh of their own to be finished by themselves, in `sigil.solids`, and a wall by itself that faces in | `carved_marks`, `mesh_generators`, `metal_instrument` |
| The mark that ends a cut text in a style of its own (`mawarikomi`), or in the place of whole words (`threaded_story`). `text_overflow` is its characters alone, so the one paints every glyph again to have it in red | a style for it, as CSS's `::marker` is one for the mark of a list, and CSS's `block-ellipsis`, beside `text_overflow` in `sigil.text` and `sigil.elements` | `mawarikomi`, `threaded_story` |
| How bright a scene's light must be to spread, and how far it does. The `bloom` of a `scene` is its strength alone, so one strong enough for what glows veils all the dark round it | `threshold` and `radius` for the `bloom` of `sigil.world.scene`, as `sigil.filters.bloom` has them | `flipbook_fire`, `python_flipbook_fire` |
| How a blend goes from one stop to the next. It goes evenly, so a glow or a shadow laid by distance ends in a rim that is seen, and each of these works out a run of stops along a curve | an easing for the stops of `sigil.fills.distance` and of the gradients; CSS has a hint between two stops, which bends the blend | `sdf_star`, `stock_materials` |
| Maps of a surface that know the line they go along. `surface.height` and `surface.brushed` are given a picture and work from the outlines in it. So the strands of a rope, a row of beads and a ring or a star of a given section are written out in a program (`passive_tree`). What a plating is told goes by how far along a line and how far over its section a place is, and a texture has shares from 0 to 1 of both, so each program is handed the length and the girth, and works out from them where the bends, the joints and the crossings are (`metal_linework`) | a path and its width where these take a drawing, with a profile across it and a rule along it for `sigil.surface.height`, and with the scratches as a map beside the way for `sigil.surface.brushed` | `metal_linework`, `passive_tree` |
| A piece repeated over an area by a rule of places, turns and mirrors | a lattice whose places carry a turn and a mirror, in `sigil.arrange` | `flourish`, `zellige` |
| Small light type on a dark ground as heavy as the catalogue draws it | a contrast for the edges of glyphs, in `sigil.text` | `cue_deck`, `tile_map` |
| A frame of angles and radii as a value: its centre, its unit, where zero points and which way it turns; and a run over part of a turn that stops a step short of the end | a polar frame in `sigil.arrange`; `endpoint=False` of `arrange.ring`, as NumPy's `linspace` has it | `foil_function`, `frame_grid` |
| A rule that reaches what is inside something: everything in an element, its children alone, or a run of a text, which has no class to be reached by. Parts carry classes of their own, and a run its declarations | CSS's combinators in the selector of `rule`, `".stage *"` and `".stage > box"`, and `classes=` on a `span`, in `sigil.elements` | `python_type_atelier`, `twoadvanced_v4` |
| An element that is not seen and keeps its place and its size. An `opacity` of 0 stands in, or `display`, which gives the place up | CSS's `visibility="hidden"`, in `sigil.elements` | `python_type_atelier`, `twoadvanced_v4` |
| What a file holds, told without decoding its pixels: its size, its channels, how it is packed, how many frames | `io.probe(source)` in `sigil.io` | `float_planes`, `gif_frames` |
| A scroll bar with arrows at its ends. Each puts one together from boxes | arrows for `kit.scrollbar` | `twoadvanced_equipment`, `twoadvanced_v4` |
| The pixels of a picture as squares, and a part cut from it, where it is no `Image` under the pen's `image`, which alone takes both words. An image that is a mark of `instances` is drawn into a graphics first (`pixfont_dotsprite`), and a program reads the few pixels wanted of a video's frame (`sticker_collection`) | `image_rendering="pixelated"` of `graphics.instances`; the same and `source_rect=` of `graphics.image` for a frame of a video | `pixfont_dotsprite`, `sticker_collection` |
| An animated image: its frames, how long each lasts, and the one that shows at a time. `sigil.io.image` answers the first, and a `Video` plays a GIF or a WebP and says nothing of where its frames begin, so Pillow takes the files apart | `io.animation(source)` with `frame_at(time)`, in `sigil.io` | `gif_frames`, `sticker_collection` |
| A setting of a piece of the kit that stays as it was made, where others beside it follow a live value: the words that a listing marks (`slang_portable`), and how long the list is that a scroll bar goes with, which is measured once it is laid out (`twoadvanced_v4`). The one is put together from a text with spans and the other from boxes | live values for the `marked=` of `kit.listing` and for the `view=` and `content=` of `kit.scrollbar` | `slang_portable`, `twoadvanced_v4` |
| A matrix as a uniform. It is given as a list of rows, and the program puts it together again or takes each row by itself | four rows of four numbers read as a `mat4x4<f32>`, and three of three as a `mat3x3<f32>`, by `sigil.compositor.shader` | `borges_volume`, `slang_portable` |
| Messages decoded by a FlatBuffers schema | a decoder beside `osc` and `json_lines` in `sigil.feed`, as an extra | `cue_deck`, `feed_sky` |
| Several drawings from one program: the heights of a metal, its colour and what of it takes the gilding (`passive_tree`), the light of a flame and how much it covers (`flipbook_fire`). The program is run once for each and works out every time what they share | several outputs of one `shader`, each a drawing, as WebGL's draw buffers are, in `sigil.compositor` | `flipbook_fire`, `passive_tree` |
| What room is left on a page for one more thing | an index of what is placed, asked whether a shape is free, in `sigil.arrange` | `book_of_hours`, `python_botanical_study` |
| Dots of which every other row stands half a step along. `fills.dots` has one to each square of a lattice, so the one draws a tile of two dots (`stock_materials`) and the other works it out in its program (`field_shelf`) | `stagger=` of `sigil.fills.dots` | `field_shelf`, `stock_materials` |
| A picture that swings aside in a sine, down or across. `filters.displacement_map` goes by a map, so the one smears two stripes until they rise and fall as a wave (`stock_materials`), and the other has a program (`field_shelf`) | `wave(drawing, amplitude=, wavelength=, phase=, angle=)` in `sigil.filters` | `field_shelf`, `stock_materials` |
| An element that stands in a line of a text and goes where the words take it. A layout keeps the room with an `InlineBox`, and the element is placed there by hand (`python_type_atelier`), or the whole sentence is drawn by a pen (`warichu_placeholder`) | an element among the parts of `text(...)`, as CSS's `inline-block`, in `sigil.elements` | `python_type_atelier`, `warichu_placeholder` |
| A picture carried along a map of the way it goes, and mixed with a second copy that is carried while the first begins again: two cells of a flipbook blended along their motion, and the glow of coals that streams along a flow. `fills.frame` steps from one cell to the next, and `filters.displacement_map` carries one copy, so both are programs of the sketch's own (`flipbook_fire`), or the stream alone is, and two cells are mixed as two layers and stand still while they are (`python_flipbook_fire`) | `blend=True` and `motion=` of `sigil.fills.frame`, and beside it `flow(drawing, by, strength=, time=)` | `flipbook_fire`, `python_flipbook_fire` |
| A pressure that chance makes another for each stroke. A `Drive` by chance is drawn for each dab, so the strokes of a mass are painted one call each, and the sketch draws the pressure of every one (`brush_engine_atlas`), or every line of a mass is pressed as the one beside it (`brush_botanical_study`) | a chance beside the `pressure` of a `Brush`, drawn once a stroke from its `seed`, in `sigil.brush` | `brush_botanical_study`, `brush_engine_atlas` |
| A page scrolled, told of the pointer, or changed by a script. A page that a phone is handed does the most of itself by its script, so on the phone in the scene each part that moves is a drawing laid over the place that `bounds` answers for it, and a press is met by those places again (`phone_sky`) | `Page.scroll_to(x, y)`, `Page.hit_test(x, y)` and a way to hand it the pointer; an element found by a selector, whose words, attributes and drawing can be set; its scripts are none on purpose | `phone_sky`, `web_panel` |
| A light that has both a face and a cone. The cone of a spot has its tip where the light is, so a sketch sets the light behind the lens that is seen, by the width of the one and the opening of the other (`lantern_room`), and a rectangle or a disc of light throws to every side before it, so a soft box and a dish cannot be given the grid that keeps their light off the wall (`soft_boxes`) | a width at the foot of the cone beside the `outer_cone_angle` of `sigil.world.spot_light`, or `inner_cone_angle` and `outer_cone_angle` of `rect_light` and `disk_light` | `lantern_room`, `soft_boxes` |
| A drawn `Path` as the curve that a thing is carried along. A `Path` has straight runs, arcs and corners side by side and is no rail; a curve in space is one, and has one `tension` for all of it, so it is all smooth or all corners. So a wire that turns a mitred corner is a mesh of the sketch's own laid along a `Path` (`metal_linework`), and a pipe of straight runs and bends is told so many points at each bend (`mesh_generators`) | a `Path` laid in a plane where `sigil.curves` takes a curve, with its corners kept sharp | `metal_linework`, `mesh_generators` |
| Light that goes into a body and comes out again beside where it went in, as in skin, wax and jade, which is less the thicker the body is and turns its colour on the way. `diffuse_transmission` is one share for a whole body, however thick, in the surface's own colour. So how far light has come is drawn into the colour of the jade and the wax and stays where it is as the lamp goes round (`surface_layers`), and the red at the edge of a shadow on a cheek is left out (`soft_boxes`) | a depth and a colour for it, after OpenPBR's `subsurface_radius`, with a drawing for `diffuse_transmission` and an `attenuation_color` that reaches it, among the words of `sigil.world.material` | `soft_boxes`, `surface_layers` |
| Which edges of a body are lit as edges, said of any of them. `crease_angle` is a word of `solids.extrude`, `solids.lathe` and `solids.read`: `world.lathe`, a sweep, a surface by a formula and a mesh from arrays have none. On a lathe it is one angle for the profile and for the way round, so a pot of eight flat sides is not told apart from a round one with few `segments` | `crease_angle` of every maker of a `Mesh`, and a word for flat sides beside the `segments` of `sigil.solids.lathe` | `environment_maps`, `mesh_generators` |
| The specks and the pieces too short to be seen that joining and cutting outlines leaves, and the hair of area that two which only touch are found to share | a clearing of them by size, in `sigil.paths` | `flourish`, `path_booleans` |
| A place on a thing that something else is fastened to, live: a jack on a panel, the pin that an arm turns on. `use_bounds` is live and says how much of the page a thing takes, an upright rectangle, so a wire to what is turned, leaned or round ends in the air beside it; `shape` and `to_global` say where a point is when they are asked, and nothing follows them. So a jack is two small marks on its panel, each followed by itself, out of which come its place and the way it faces, for a wire that goes on straight from there, and while its panel is not there it answers a rectangle of zeros, which is a place as well, so the last one is kept by hand (`wires_function`). Every joint of a lamp is asked in each frame and written to a signal (`arms_function`) | `use_place(thing, x, y)` beside `use_bounds`, after the `Handle` of React Flow: a live place with the way it faces, turned, leaned and scaled as the thing is, counted from the page or from another thing, and `None` while the thing is not there; the same of a thing of a scene; and that place taken as an end by `sigil.route.wire` | `arms_function`, `wires_function` |
| The pieces that an area falls into, each with its holes. `Path.subpaths` answers contours, and a hole is one as a piece is, so each parts them by the way they run, to say how many pieces there are, and the one gives every hole to the smallest piece that it lies in, to move, colour and weigh each | `paths.pieces(path)`, each a path with its holes, in `sigil.paths` | `path_booleans`, `shapeworks_lab` |
| A drawing that comes round, as one does that goes round a pot or is a whole sky. What reads beside a pixel, a blur, the facing of a relief, a `height`, stops at the ends of the sheet, so there is a line down the back of what wears it: a blur is made twice, the second of the sheet turned half round (`environment_maps`), or the blur is one of the sketch's own over arrays that goes on past the edge (`ceramic_glaze`) | `edge_mode="wrap"`, after SVG's `edgeMode`, for the `blur` of `sigil.filters`, for the maps of `sigil.surface`, and across or down alone; for a `texture` of `sigil.world`, glTF's `wrapS` and `wrapT` | `ceramic_glaze`, `environment_maps` |
| One panel of a studio that moves while the rest stand. A `LightPanel` is a number for each of its words, and `turn` is of all of them and of the room, so the lamp that goes round is one of the sketch's own at a place that is worked out in every frame, and its room goes round with it (`carved_marks`), or it is a line of the sketch's own table of lamps and no panel (`soft_boxes`) | a signal for the `azimuth`, the `elevation` and the `illuminance` of `LightPanel`, which its lamp and its picture in the surroundings both follow, in `sigil.kit` | `carved_marks`, `soft_boxes` |
| A key, a fill and a back light that are lamps and fall off with distance. `kit.three_point` answers directional lights | `distance=` of `sigil.kit.three_point` | `dart_flight` |
| One channel of a picture as a grey, where several amounts are packed in one: three masks here, and in glTF a roughness in green and a metal in blue. The sketch writes a matrix for `filters.color_matrix` | `channel(drawing, "G")` in `sigil.filters`, by the letters of SVG's channel selectors | `python_flipbook_fire` |
| Where a range of characters stands, a rectangle for each line, in a text the pen or a class sets. A thing of a function sketch answers it by `thing.text_rects(start, end)` | `TextLayout.rects(start, end)`, after the DOM's `Range.getClientRects`, in `sigil.text` | `bousen` |
| Paragraphs of one text with an indent and a space after of their own | `text_indent` and `margin_bottom` of a paragraph within `text(...)` | `threaded_story` |
| An element's shadows following the silhouette of what it drew, and that silhouette as an outline | a word for it beside `border_shape` in `sigil.elements`; a trace of a drawing to a `Path` in `sigil.paths` | `coverage_boundary` |
| An element that asks how it is kept | CSS's `will_change`, in `sigil.elements` | `composer_queries` |
| One outline turned into another | `paths.interpolate(start, end, amount)` in `sigil.paths` | `blend_options` |
| The hull of a set of points. This sketch's stand on a ring, where joining them is enough | `paths.hull(points)` in `sigil.paths` | `operator_dial` |
| Strands woven with a dash in their line | a dash beside the paint and width of a stroke of `paths.weave` | `cosmati` |
| A text along a path that is an element, whose letters fade and `move`, and one brought to a length by its size | a path for `text(...)` in `sigil.elements`; `opacity` of a `PlacedGlyph`; a `length_adjust` that changes the size | `cosmati` |
| A character for each of many places, given as arrays, and one scale across and down for every mark | a run of glyphs over arrays in `sigil.draw`; `scale=(across, down)` of `graphics.instances` | `matrix_rain` |
| An even bright edge where a surface turns from the eye | a rim among the words of `sigil.world.material` | `glow_trail` |
| A blur whose deviation a map says | `blur(drawing, 6, by=depth)` in `sigil.filters`, as `displacement_map` takes its map | `andromeda_optical_lab` |
| Grain summed over several octaves | `num_octaves` of `sigil.fills.grain`, as `turbulence` has it | `form_system` |
| A harmonograph that builds up from rest | a rise beside the `damping` of `sigil.shapes.harmonograph` | `vertigo_titles` |
| Files of points without faces, their named properties and Houdini's `.geo`; a mesh written out or read from bytes; points strewn over a mesh | `solids.read_points` and `solids.write`; a file object for `solids.read`; `sample(count, seed=)` of a `Mesh` | `mesh_codecs` |
| The planes of an OpenEXR file by their names, read and written. The sketch packs and unpacks the bytes itself, in halves and uncompressed, where the catalogue's gives 32-bit floats to an encoder | `io.read_exr` and `io.write_exr`, an array for each name, in `sigil.io`, as an extra | `float_planes` |
| An event loop turned once a step and closed with the sketch | `context.loop`, an `asyncio` loop, in `sigil.context` | `python_market_tape` |
| Delays bent by an easing, and the schedule of a run drawn under its text | `easing=` of `motion.stagger` and `motion.beat`; a piece of `sigil.kit` that takes the beats | `kinetic_card` |
| The corners of a plotted line left sharp | `stroke_linejoin` of `sigil.plot.line` | `motion_engine` |
| A curve through places that states which way it goes at them | a heading for a place of `sigil.shapes.curve`, as METAFONT has it | `command_of_hand` |
| A frame whose name breaks its top line | HTML's `fieldset` and `legend` as a piece of `sigil.kit` | `genesis_fire` |
| What a font family holds: its styles, with the weight, slant, width and file of each, and the characters it has. `families` and `register_font` answer names, so the sketch reads one style from the tables of its own file, leaves out how many the installed family has, and lists its characters by hand | `styles(family)` and `characters(family)` in `sigil.text` | `python_bundled_type` |
| A story through several elements weighed as a whole: its lines, each of which takes all that fits, and its frames, each of which is filled before the next. A text in two columns that nobody sees is asked how deep two even frames are | `text_wrap="pretty"` and `column_fill="balance"` of a text that states `flow_into`, in `sigil.elements` | `python_type_atelier` |
| A colour for each corner of a mesh. The colour of each block and the dark where blocks meet are painted into a texture | `colors=` of `Mesh.triangles` and `Mesh.grid`, as glTF's `COLOR_0`, in `sigil.world` | `world_hud` |
| Points held together in space. Those of `sigil.physics` are in the plane, so the sketch has a solver of its own, by the printed method it shows, which keeps places and no velocity | `Points` whose positions are rows of three, in `sigil.physics` | `hitman_verlet` |
| What the compiler makes of a program, asked before anything is drawn with it: the name, type, place, size, count and stride of each uniform, the textures it reads and how large its stages are, and a refusal with its line and column. A refusal is one text, raised when the program is first drawn, so the sketch reads the layout out of refusals it brings about, by how their sentences are worded, and leaves the rest out | `shader(...).compile()`, which answers the layout or raises an error with a `line` and a `column`, in `sigil.compositor` | `slang_portable` |
| What a video is doing in the frame that is being drawn, as a live value: whether it has a picture yet, and which of its frames it shows. `current_time` answers for the frame drawn before, so the sketch works the number out from the clock, and it has no cover for footage on its way | `ready_state` of `Video`, after HTML's `readyState`, and a `current_time` that a signal follows, in `sigil.video` | `video_compose` |
| A style that begins a paragraph and ends by a rule: after so many words, or through a mark. The sketch finds the end itself and makes a `span` of what is before it | the nested styles of typesetting programs, as a range of a `span`, in `sigil.text`; CSS has `::first-letter` and `::first-line` alone | `bullets_dropcap` |
| A list with its markers. A text with a tab after each marker, a hanging `text_indent` and a tab stop draws the same | a list as a piece of `sigil.kit`, with CSS's `list_style_type` | `bullets_dropcap` |
| An emphasis mark at another size than half of its base | a size beside `text_emphasis_position`, in `sigil.text` and `sigil.elements`; CSS has none | `ruby_kenten` |
| Where each character of a reading stands and each emphasis mark. `layout.annotations` answers one box for a whole reading and one for a run of marks, which the sketch divides by how many there are | `glyphs` of an `Annotation`, in `sigil.text` | `ruby_kenten` |
| Lines of Arabic or Persian brought to their measure by drawing out the joins between letters, as a scribe does. A justified line opens between its words alone, so each half-line of the verse is let out there and some stand loose | a value of `text_justify` that lengthens letters, beside those that open spaces, in `sigil.text` | `shahnameh_folio` |
| Lines counted whole where a shape in their way parts them. `max_lines` counts the head and the foot of a parted column as two, so how many columns to keep cannot be said where a shape stands across them | a parted line counted once, as CSS's `line-clamp` counts line boxes, in `sigil.text` | `mawarikomi` |
| A picture given to a brush that says how it is to be read: a tip that is dark on white, as one is scanned; how deep the grain of a paper is; and a grain that rides on the dab and keeps its size in units. A tip and a `paper` cover by their alpha, each as it is given, so the sketch makes further pictures of its two, and the grain on a dab grows and shrinks with that | `tip_mode="luminance"`, after CSS's `mask-type`, and the same of `paper`; `paper_opacity`; and a grain for the tip beside `paper`, of a `Brush` in `sigil.brush` | `brush_engine_atlas` |
| The lines of a hatch laid as one, along and back, by a hand that does not lift the pen. The sketch joins those of `brush.hatch` end to end | `continuous=True` of `sigil.brush.hatch` | `brush_engine_atlas` |
| A length that is so many characters of the face in force. The hanging lines of a listing are drawn in by the width of a letter that the sketch writes down in ems | CSS's unit `ch`, among the lengths of `sigil.elements` | `import_native` |
| What a page has beneath a scene, seen through the glass in it. A glass sees what its own scene drew, so a sheet that shows the page again stands behind it in the scene | the `background` of a `scene` taken from what lies under it, as CSS's `backdrop-filter` reads it, in `sigil.world` | `glass_forms` |
| The messages of one address on a wire: a fader, a pad, a dimmer. `feed.listen` gives every function every message, so the sketch has a table of its own that calls a function for the address it asked for | `feed.listen(function, address="/1/fader*")`, matched as OSC's patterns are, in `sigil.feed` | `control_surfaces` |
| An element that is scrolled by the wheel. `overflow="scroll"` cuts and moves nothing, so a handler for the wheel writes a number that says which lines of the log are shown, and holds it while more come in | `scroll_top` of an element with `overflow="scroll"`, followed by the wheel and read and set, after the DOM's `scrollTop`, in `sigil.elements` | `wardnet_live` |
| The rows of a list that go to their new places when it is sorted or one leaves. A row that is on its way out keeps its room, and those after it jump once it is gone, so each row of the alarms and of the log is put where it stands by hand, by its number in the list, and a transition follows that | a transition for the place of a row, of `each` in `sigil.signals`, after the `animate` of Svelte's keyed blocks | `wardnet_live` |
| A part of the page that is made later than the rest. A sheet of stills that each take a while holds up its first frame until all are there, so the sketch has a queue that makes one in each frame, with a box as tall as the still in its place until then | a component that is shown once it is made, with a `fallback=` until then, after Solid's `Suspense`, in `sigil.signals` | `compute_variant` |
| Paint as a stuff and not as a colour. A brush lays a colour that covers more or less; it is not told how thick it lies or how stiff it is, and does not find what is under it, wet or dry, high or low. So the strokes, each hair of them, are worked out in arrays | a brush that is handed the sheet it is laid on, held as several amounts, and answers what it leaves there and what it takes up, in `sigil.brush` | `painted_fields` |
| A colour that is given back under a light, as an old varnish glows green under ultraviolet. An `emissive` is given off whether a lamp reaches it or not, so nothing in it can be in shadow | a colour given back in proportion to the light that arrives, whatever the colour of that, among the words of `sigil.world.material` | `painted_fields` |
| The back of a sheet as a surface of its own. `double_sided` shows the same drawing there, mirrored, so a cloth, a tape and a card with two prints are two sheets back to back | a material for the back of a body, in `sigil.world` | `scene_surfaces` |
| A ribbon that a flat strip can make. That of `curves.ribbon` stands along the curve's up, held there or turned as little as may be, so on a line that climbs a page is pulled aslant. The sketch lays its own, which leans as the line bends and keeps every length | a third frame of `sigil.curves.ribbon`, which leans with its curve | `scene_surfaces` |
| How far off the surroundings are, and how high the eye that saw them stood. A sheet knows which way and not how far, so nothing stands on its ground. The sketch lays the lower half of the sheet on a floor, for the height of the tripod, and stands the walls of a room up as a mesh | a height and a radius for an `environment` that is shown, after three.js's `GroundedSkybox`, in `sigil.world` | `environment_maps` |
| A surface that is evenly dull. What a surface scatters follows its `roughness` and is lighter to one who looks along it, at 1 the most, so a dried lake is told a `roughness` of 0.42 and a `specular` of 0 | a word for how light is scattered, after OpenPBR's `base_diffuse_roughness`, among those of `sigil.world.material` | `environment_maps` |
| How much is blurred of what is seen through a body, apart from how dull its own shine is. `roughness` is both, so a dull varnish over a sharp ground is a smooth body of glass with no shine and a dull coat on it | a roughness of what is seen through, the same as the `roughness` unless it is given, in `sigil.world.material` | `surface_layers` |
| A page that keeps its colours under a pane of glass. What is `unlit` keeps them and takes no coat, and an `emissive_texture` has a coat over it and goes through the tone curve of the scene | an `emissive` that the `tonemap` leaves alone, in `sigil.world.material` | `scene_surfaces` |
| Roundness said twice for one body, across and upright, as of a cushion that is square from above and round from the side. `solids.superellipsoid` has one `exponent` for both, so an egg on a round plan is turned on a lathe instead | a pair for the `exponent` of `sigil.solids.superellipsoid` | `mesh_generators` |
| Stiff links set along a curve, each beginning where the last ends. Places are so far apart along the curve, and where it bends that is less straight across, so the ends of the links do not meet | a spacing measured straight across, of `sigil.curves.along` | `mesh_generators` |
| A side of an outline, by itself. What an operation answers is an outline alone, so which of its edges a cutter made and which were there is found by asking the middle of every side which of the outlines it lies nearest to, and one that two of them share cannot be told. And `paths.offset` moves all of an outline by one distance, so the seams of a bodice, a hem among them, are moved a side at a time, run on, and cut off where each meets the next | for each side of what an operation answers, the path that it is of; a distance for each side of `paths.offset`, in `sigil.paths` | `path_booleans` |
| A line in a scene: the way that a bulb goes, an axis, an outline of what stood there before. Each is a thin `curves.tube` that is `unlit` and casts no shadow, with a thickness in the units of the scene, tried for every view | a line through places whose width is in pixels, hidden by what stands before it, after the `Line2` of three.js, in `sigil.world` | `arms_function` |
| Where in a plane a rule of two numbers holds, as an area with an edge: how much of a sheet a lamp can light. The sketch looks for the edge along line after line, by halving, and joins what it finds | the contour of a function of two numbers, or of rows of them, as a `Path`, after the `contours` of D3, in `sigil.plot` | `arms_function` |
| A line that joins things, as a thing of the page. An outline is the edge of an area, which is pressed over all that it closes, and a canvas is pressed wherever it lies, so the pointer is held against every point of every cord to know which is meant. And a drawing lies at one depth, so the cords are two canvases, one behind the panels that are held out and one before them, and a cord from the one to the other is in the wrong one at one end | an element of an open `Path` that is pressed where its stroke is, after SVG's `pointer-events: stroke`, with a depth at each end, in `sigil.elements` | `wires_function` |
| A cord: a line that has a length, hangs by it, and does not reach where that is too short. `route.wire` is as long as it needs to be. The curve that a cord of a stated length hangs in, its swing, and the plug at its end are of the sketch's own, and one with an end that is free is a `physics.rope`, stepped and laid back on its jack in every frame | `kind="hang"` with a `length` of `sigil.route.wire` | `wires_function` |

## What is not weighed

The rows above are the things this ledger has counted, and a sketch may
reach for one that no row names. These are known to be unweighed:

- what `crates/sigil-text` names among its own limits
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
what is set aside is told beside them and counts for neither. `evangelion`
has no row: it is a directory of what two of the sketches share, their
type and the program of their screen, and holds no sketch.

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
| `path_booleans` |  |  |  |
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
| `chladni_tab1` |  | scattered points |  |
| `passive_tree` |  | open corners |  |
| `psx_doom_fire` |  | fills past the stock ones |  |
| `shahnameh_folio` |  | fills past the stock ones, bleeding washes |  |
| `black_watch` |  | fills past the stock ones |  |
| `spell_circle` |  | fills past the stock ones, sending and serving |  |
| `stroke_atlas` |  | fills past the stock ones, open corners, motifs along an outline |  |
| `metroid_scan_visor` | depth |  |  |
| `soft_boxes` |  | lights seen |  |
| `surface_lobes` |  | painted surroundings |  |
| `ocio_view` | OCIO | a power over all |  |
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
| `environment_maps` |  | painted surroundings |  |
| `severance_macrodata` |  |  |  |
| `lain_navi` |  |  |  |
| `bullets_dropcap` |  |  |  |
| `daemon_console` |  | a power over all |  |
| `kumiko_asanoha` |  |  |  |
| `cosmati` |  |  |  |
| `python_plaque` |  | painted surroundings |  |
| `python_mixed_materials` |  | painted surroundings |  |
| `carved_marks` |  | painted surroundings |  |
| `painted_fields` |  | painted surroundings, lights seen |  |
| `chaucer_astrolabe` |  |  |  |
| `surface_lab` |  | fills past the stock ones, painted surroundings |  |
| `ceramic_glaze` |  | scattered points, painted surroundings |  |
| `sticker_collection` |  |  |  |
| `metal_instrument` | depth | painted surroundings |  |
| `glass_forms` |  | painted surroundings, light that adds | points |
| `compute_variant` |  | steps on the device | points |
| `flipbook_fire` |  | light that adds | points |
| `metal_linework` |  | painted surroundings, lights seen | points |
| `shapeworks_lab` |  | painted surroundings | points |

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
| `black_watch.py` | `black_watch` |
| `blend_options.py` | `blend_options` |
| `borges_library.py` | `borges_library` |
| `bound_lane.py` | `bound_lane` |
| `bousen.py` | `bousen` |
| `brush_botanical_study.py` | `brush_botanical_study` |
| `brush_engine_atlas.py` | `brush_engine_atlas` |
| `brush_live_tutorial.py` | `brush_live_tutorial` |
| `bullets_dropcap.py` | `bullets_dropcap` |
| `card_flip.py` | `card_flip` |
| `carved_marks.py` | `carved_marks` |
| `cde_motif.py` | `cde_motif` |
| `ceramic_glaze.py` | `ceramic_glaze` |
| `channel_bind.py` | `channel_bind` |
| `chaucer_astrolabe.py` | `chaucer_astrolabe` |
| `chevreul_circle.py` | `chevreul_circle` |
| `chladni_tab1.py` | `chladni_tab1` |
| `chrome_type.py` | `chrome_type` |
| `composer_queries.py` | `composer_queries` |
| `compute_variant.py` | `compute_variant` |
| `constructivist_radio.py` | `constructivist_radio` |
| `contour_poses.py` | `contour_poses` |
| `control_surfaces.py` | `control_surfaces` |
| `cosmati.py` | `cosmati` |
| `coverage_boundary.py` | `coverage_boundary` |
| `crt_bloom.py` | `crt_bloom` |
| `cue_deck.py` | `cue_deck` |
| `daemon_console.py` | `daemon_console` |
| `dart_flight.py` | `dart_flight` |
| `ds2_bench.py` | `ds2_bench` |
| `dunhuang_star_chart.py` | `dunhuang_star_chart` |
| `ember_decode.py` | `ember_decode` |
| `environment_maps.py` | `environment_maps` |
| `eva_magi_defense.py` | `eva_magi_defense` |
| `eva_magi_deliberation.py` | `eva_magi_deliberation` |
| `fallout2_charsheet.py` | `fallout2_charsheet` |
| `feed_events.py` | `feed_events` |
| `feed_sky.py` | `feed_sky` |
| `field_shelf.py` | `field_shelf` |
| `first_light.py` | `first_light` |
| `flipbook_fire.py` | `flipbook_fire` |
| `float_planes.py` | `float_planes` |
| `flourish.py` | `flourish` |
| `fludd_monochord.py` | `fludd_monochord` |
| `form_system.py` | `form_system` |
| `frame_grid.py` | `frame_grid` |
| `genesis_fire.py` | `genesis_fire` |
| `gif_frames.py` | `gif_frames` |
| `glass_forms.py` | `glass_forms` |
| `glow_trail.py` | `glow_trail` |
| `guest_body.py` | `guest_body` |
| `hitman_verlet.py` | `hitman_verlet` |
| `import_native.py` | `import_native` |
| `kinetic_card.py` | `kinetic_card` |
| `ksp_mapview.py` | `ksp_mapview` |
| `kumiko_asanoha.py` | `kumiko_asanoha` |
| `lain_navi.py` | `lain_navi` |
| `loot_grid.py` | `loot_grid` |
| `material_children.py` | `material_children` |
| `matrix_rain.py` | `matrix_rain` |
| `mawarikomi.py` | `mawarikomi` |
| `mesh_codecs.py` | `mesh_codecs` |
| `mesh_generators.py` | `mesh_generators` |
| `metal_instrument.py` | `metal_instrument` |
| `metal_linework.py` | `metal_linework` |
| `minard_1869.py` | `minard_1869` |
| `motion_engine.py` | `motion_engine` |
| `nightingale_coxcomb.py` | `nightingale_coxcomb` |
| `nostromo_monitor.py` | `nostromo_monitor` |
| `observable_reaction_diffusion.py` | `observable_reaction_diffusion` |
| `operator_dial.py` | `operator_dial` |
| `p5_liquid_layers.py` | `p5_liquid_layers` |
| `p5_refractive_metaballs.py` | `p5_refractive_metaballs` |
| `painted_fields.py` | `painted_fields` |
| `passive_tree.py` | `passive_tree` |
| `path_booleans.py` | `path_booleans` |
| `persona_menu.py` | `persona_menu` |
| `phone_sky.py` | `phone_sky` |
| `pixfont_dotsprite.py` | `pixfont_dotsprite` |
| `place_repeat_tiles.py` | `place_repeat_tiles` |
| `python_bindings.py` | `python_bindings` |
| `python_botanical_study.py` | `python_botanical_study` |
| `python_bundled_type.py` | `python_bundled_type` |
| `python_flipbook_fire.py` | `python_flipbook_fire` |
| `python_market_tape.py` | `python_market_tape` |
| `python_type_atelier.py` | `python_type_atelier` |
| `resource_hub.py` | `resource_hub` |
| `ruby_kenten.py` | `ruby_kenten` |
| `scene_surfaces.py` | `scene_surfaces` |
| `service_map.py` | `service_map` |
| `severance_macrodata.py` | `severance_macrodata` |
| `shahnameh_folio.py` | `shahnameh_folio` |
| `shapeworks_lab.py` | `shapeworks_lab` |
| `slang_portable.py` | `slang_portable` |
| `soft_boxes.py` | `soft_boxes` |
| `spacejam_1996.py` | `spacejam_1996` |
| `stargate_slit_scan.py` | `stargate_slit_scan` |
| `sticker_collection.py` | `sticker_collection` |
| `stock_materials.py` | `stock_materials` |
| `stroke_atlas.py` | `stroke_atlas` |
| `surface_lab.py` | `surface_lab` |
| `surface_lobes.py` | `surface_lobes` |
| `thaumonomicon.py` | `thaumonomicon` |
| `threaded_story.py` | `threaded_story` |
| `tile_map.py` | `tile_map` |
| `tonhalle_posters.py` | `tonhalle_posters` |
| `twoadvanced_equipment.py` | `twoadvanced_equipment` |
| `twoadvanced_v4.py` | `twoadvanced_v4` |
| `vagrant_story_target.py` | `vagrant_story_target` |
| `vertigo_titles.py` | `vertigo_titles` |
| `video_compose.py` | `video_compose` |
| `voyager_instruction_plate.py` | `voyager_instruction_plate` |
| `wardnet_live.py` | `wardnet_live` |
| `warichu_placeholder.py` | `warichu_placeholder` |
| `web_panel.py` | `web_panel` |
| `winamp_base.py` | `winamp_base` |
| `world_hud.py` | `world_hud` |
| `xcom_battlescape.py` | `xcom_battlescape` |
| `y2k_chrome.py` | `y2k_chrome` |
| `yarn_marquee.py` | `yarn_marquee` |
