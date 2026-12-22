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
the catalogue's drew is entered under [written here](#written-here).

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

A count is of the catalogue's sketches whose source spells one of the
words its row names; a sketch that is a directory counts once, over all
its sources. A count says how often a thing was reached for, not how much
of a picture it is. It sees only what a sketch spells itself: a kit piece
that drew a stroke or a grain for the sketch is counted as the kit piece.

## The whole

| Of the 216 sketches | |
| --- | ---: |
| every word is said | 66 |
| nothing is absent, and something is by hand | 78 |
| something is absent | 72 |

Of the 72, one thing is absent for 53, two for 17, and three for 2.

## What is absent

"Alone" is the sketches for which the row is the only thing absent.

| What the catalogue's sketches draw | Their words | Sketches | Alone | What stands nearest |
| --- | --- | ---: | ---: | --- |
| Point operators and instancing | `pop::`, `instancing::`, `mesh::Cloud`, `points::` | 24 | 16 | every object of a scene is stated one by one |
| Natural-media brushes | `brush::` | 24 | 15 | none |
| Surfaces and lights past the plain ones: environment maps, lights with an area, clearcoat, transmission, anisotropy, sheen | `EnvironmentMap`, `rectLight`, `sphereLight`, `hemisphereLight`; `clearcoat`, `transmission`, `anisotropy`, `sheen` | 21 | 10 | `sun`, `lamp`, `spot`; colour, metal and roughness |
| Paths united, cut, offset and woven over and under | `operations::`, `path::Region`, `crossingPatch`, `path::crossing` | 9 | 2 | none |
| A texture another library holds on the device, taken as it is | `deviceImage`, `importNative` | 2 | 1 | a frame takes a texture on its device as a source from a library bound in Rust, which is how another program's picture comes in; nothing in Python makes one from a decoder's or another engine's |
| Ruby, emphasis marks, notes set in two lines, initial letters | `textAnnotation`, `kit::ruby`, `initialLetter`, `warichuSplit` | 4 | 3 | none |
| One element turned in depth | `perspective`, `translateZ`, `preserve3d`; `rotateX` and `rotateY` on an element, not on a body of a scene | 3 | 2 | a transform is affine; a whole page can be what a sheet in a world wears |
| Video | `media::Video` | 2 | 1 | none |
| Colour transforms through OCIO | `ocio::` | 2 | 2 | none |
| Compute passes on the device | `diligent::runtime` | 1 | 0 | a fragment program over a frame, and the last frame fed back |
| Substance materials | `substance::` | 1 | 1 | none |

Brushes and points lead: 24 sketches reach for each, and it is all that
is absent for 15 and for 16 of them. For 30 of the 72 everything absent
is in the scene: its surfaces and lights, its points, the textures
another library holds. For 25 it is in the 2D picture: brushes,
operations on paths, annotations of a text, an element turned in depth.

## What is reached by hand

| What the catalogue's sketches draw | Their words | Sketches | How a sketch gets there |
| --- | --- | ---: | --- |
| Strokes on an element's outline: caps, joins, dashes, a part of the way round, inside or outside the edge | `stroke(...)` in `stroke`, `foreground`, `background`; `spans::upTo`, `corners`, `edges`; `StrokePosition`; `decorationOutline` | 64 | `border` is one colour all the way round; any other stroke is a step in the element's `paint` that strokes `placed.outline` with the pen's `stroke`, `stroke_cap`, `stroke_join` and `dash` |
| A page that states its own surface for a scene's light | `surface::program`, `surface::unlit`, `normalFromHeight`, `compose::relief` | 29 | a material's maps are drawings: the page is painted once more for each map |
| Filters past blur and shadow: bevel, blur along a direction, an outline of what is drawn, a filter on what lies beneath, a filter of the sketch's own | `Filter::bevel`, `directionalBlur`, `stroke`, `of`; `backdropFilter` | 27 | what is to be filtered is drawn in a graphics or a tree of its own, and a `shader` over it is shown with `image` where the drawing stood; for what lies beneath, the same drawing is shown plain and then filtered under a clip |
| Entrances, exits and transitions | `enter`, `exit`, `transition`, the kit's entrances | 24 | `sigil.motion` on values the sketch holds; an element that has left the tree is the sketch's to keep until it is gone |
| Fills that repeat, and a region cut from an image | `Repeat::Repeat`, `imageRegion` | 15 | a `shader` that reads a drawing of the tile at `fract` of where it is, shown with `image`; a region of an image is the image moved under a `layer(clip=)` |
| Glow | `Filter::glow` | 13 | the drawing again in a blurred `layer` blended `add` |
| Text flowing round its siblings and on from frame to frame | `contentFlowAround`, `textThreadTo`, `Story` | 12 | `sigil.text` sets text into a `Flow` with shapes cut out of it and says where the text that did not fit starts; a `text` element takes neither |
| Masks by another drawing's alpha, luminance or edge | `mask`, `by::alpha`, `by::luma`, `by::edge`, `by::spans` | 11 | by alpha, a `layer` blended `destination-in` inside the layer that holds what it masks; by luminance or an edge, a `shader` over two drawings that multiplies one by what it reads of the other, shown with `image` |
| Curves through points, and frames set along one | `curve::Spline`, `Frame`, `frames`, `hangFrames`, `project`, `poseAlong` | 9 | in the plane, `sigil.shapes.curve` through the points and `sigil.arrange.along` it; in space, NumPy |
| Messages from outside | `data::connect`, `Connection`, `Message` | 8 | a Python library of the sketch's choosing |
| Extruded solids and meshes read from files | `extrude`, `solids::`, `mesh::codec` | 7 | `sigil.world.Mesh` takes points and triangles |
| Particles, flocking and constrained bodies | `physics::` | 4 | NumPy |
| Effects that reach inside a glyph: an axis of a variable font swept glyph by glyph, a program over a line that knows each glyph's box, a glyph changed without the text being set again | `variableAxisSweep`, `textFx::pass` | 4 | the text set again for each glyph or each change; a `shader` handed the boxes `sigil.glyphs.split` answers |
| Wires through a run of stops: at any angle, at 45 degrees, round a centre | `routers::polyline`, `octilinear`, `orbit` | 3 | `sigil.shapes.polygon` through the stops with a `corner_radius`; trigonometry |
| A texture that plays through a sheet of frames | `flipbook` | 2 | the sketch draws the frame it is at |

Three of these rows go one way: filters past blur and shadow, masks and
repeating fills are each a composition shown in a drawing, made at the
size it is shown at, and 26 sketches reach for at least one of them and
for nothing that is absent. The way is open and bare: the program is WGSL
the sketch writes, there being no stock bevel, mask or tile to name; and
it is drawn on a graphics device only. A drawing a world wears takes one
as any drawing does.

Of the 144 sketches for which nothing is absent, 66 have every word. With
the strokes on an element's outline said there are 81; with presence and
glow as well, 91; with text flow and a page's own surface as well, 103.
With those three said as well, each step is 76, 96, 114 and 127.

## What is said

| What the catalogue's sketches draw | Their words | Sketches | Here |
| --- | --- | ---: | --- |
| Boxes in rows, columns and grids, with gaps, padding and placed boxes | `column`, `row`, `gap`, `padding`, `absolute`, `inset`, `alignItems`, `justifyContent`, `flexGrow` | 187 | the layout settings of `sigil.elements`, which are CSS's box properties; CSS itself in `sigil.page` |
| The house's pieces: stage, comparison, well, section, readout | `kit::stage`, `comparison`, `well`, `section`, `cell`, `readout`, `formatted` | 155 | `sigil.kit`: `stage`, `section`, `comparison`, `figure`, `well` and `output` each answer an element, styled by class from the one sheet `kit.SHEET`; a cell is a `figure` round a `well`, a readout is an `output`, and a formatted figure is Python's own format; figures side by side do not share rows, so a line that wraps in one moves that one alone |
| Style sheets, classes and custom properties | `StyleSheet`, `applyStyleSheet`, `styleClass`, `var`, `role` | 137 | `classes` on every element of `sigil.elements`, `rule(selector, ...)` stating the declarations an element takes, and a `Sheet` given to a tree or to any element, matched by kind, class and `:root` with CSS's precedence; CSS as text in `sigil.page`. Not said: custom properties, and selectors with combinators or structural pseudo-classes |
| Type: family, size, weight, spacing, alignment, wrapping, a limit of lines | `font`, `fontFamily`, `fontSize`, `fontWeight`, `letterSpacing`, `lineHeight`, `textAlign`, `textWrap`, `hyphens`, `textIndent`, `maxTextLines` | 135 | the text style every element hands down, and what `text` takes: `wrap`, `max_lines`, `ellipsis`, `indent`, `hanging` |
| The pieces of a document: headings, paragraphs, captions, rules | `document::h1`, `paragraph`, `caption`, `eyebrow`, `lead`, `label`, `footer` | 100 | the tags of `sigil.page` |
| An element moved, turned, scaled and sheared about a point | `translateX`, `translateY`, `rotate`, `scale`, `scaleX`, `scaleY`, `skewX`, `skewY`, `transformOrigin` | 91 | `translate_x`, `translate_y`, `rotate`, `scale`, `scale_x`, `scale_y`, `skew_x`, `skew_y`, `transform_origin` |
| Values that move with time | `Animatable`, `animate`, `bind`, `Tween`, `Spring`, `ease`, `stagger`, `Oscillator` | 89 | `sigil.motion`: `tween`, `spring`, `keyframes`, `stagger`, `loop`, `ping_pong`, called on the sketch's clock where the frame is built |
| Drawings laid under and over an element's content | `background`, `foreground`, `overlay`, `decorations::border`, `doubleBorder`, `wash` | 89 | the steps of an element's `paint`, under or over `paint.content` and `paint.children`: `paint.fill`, `paint.border`, `paint.shadow`, each in the element's outline or a shape it is handed, or a function of the sketch's own |
| Opacity and blend modes | `opacity`, `BlendMode` | 86 | `opacity`, `blend` |
| Rounded corners, and clipping to them | `borderRadius`, `overflow` | 84 | `border_radius`, `overflow` |
| Immediate drawing with a pen | `draw::Pen` | 72 | `sigil.draw.Graphics`, and `canvas` for a pen inside a tree |
| Gradient fills | `linearGradient`, `radialGradient` | 68 | `linear`, `radial`, `sweep`, laid against the box, with stops before 0 or past 1 standing where they are written; a function of the box's size for any other |
| Fills that are generated: fields, patterns, noise, distance fields, shader programs | `field::grain`, `field::noise`, `pattern::stripes`, `checker`, `speckle`, `sdf::`, `material::shader`, `material::grained` | 66 | `sigil.fills`: `stripes`, `rings`, `rays`, `checker`, `dots`, `turbulence` with SVG's words for noise, `grain` and the `distance` field of a path, each the paint `shader` answers, so it fills shapes, outlines, text and elements, stated in units and the same at any scale; a sketch's own program is still a `shader`. They are drawn on a graphics device only. Not said: a gradient that repeats, cellular noise, a halftone that swells along a ramp, a stipple |
| An element whose outline is a shape, not its box | `shape(...)` | 59 | `shape` on an element: a path stretched over its box, or a function of the box's size; its fill, border, shadows and what it cuts off follow it |
| Stock shapes: star, squircle, sector, annulus, blob, arrow, spiral, ticks | `shapes::star`, `squircle`, `sector`, `annulus`, `blob`, `arrow`, `spiral`, `chamfered`, `notched`, `ticks`, `arc` | 48 | `sigil.shapes`: `star`, `regular_polygon`, `blob`, `arrow`, `spiral` and `ticks`; one `sector` that is a slice, a ring or an arc; and CSS's `circle`, `ellipse`, `inset`, `rect`, `xywh`, `polygon` and `path`, whose rectangles and polygons take a `corner_radius` and CSS's `corner_shape`, which says the squircle, the chamfer and the notch. Each answers a `Path` for the pen, an element's `shape` or a layer's `clip`; `contain` holds one to its proportions in an element |
| Shadows and blur | `Filter::shadow`, `Filter::blur` | 36 | `box_shadow`, `text_shadow`, `blur`; the pen's `layer(shadow=, blur=)` |
| Tables and JSON | `data::Json`, `data::Table`, `data::Database` | 36 | Python's own libraries |
| A lit scene of bodies | `world::Frame`, `mesh`, `group`, `camera`, `directionalLight`, `pointLight`, `spotLight`, `ToneCurve` | 35 | `sigil.world` |
| Things placed round rings and ellipses and along paths | `arrange::onRing`, `onEllipse`, `along`, `cellRect`, `Turn` | 32 | `sigil.arrange`: `along` a path by a count or a spacing, over the whole of it or a part; `ring`, an ellipse by two radii and an arc by a start and a sweep; `cells` of a rectangle, and `union` for a block of them; `on_path` and `on_ring` for one place. How each turns is CSS's `offset-rotate`, and each place's `transform` puts a drawing there. Not said: `offset_path` on an element of a tree |
| Easings, waves, chance and envelopes as signals | `chance::`, `envelope::` | 26 | `sigil.motion`: CSS's easings by name, as text or as calls, with the families from `sine` to `bounce`; `sine`, `square`, `sawtooth` and `triangle` with a frequency or a period and a phase; `envelope` with attack, decay, sustain and release; `random`, `random_item` and `noise`, the same for the same seed and index. A curve through points in space is geometry and is not among them |
| Which sibling stands in front | `zIndex` | 19 | `z_index` |
| Stretches of a text in their own type and ink | `span`, `weave::rich` | 17 | `span` |
| Stock effects on the glyphs of a text | `textFx` | 17 | `sigil.glyphs`: `split` a layout into its glyphs, words or lines, each piece drawn moved, turned, scaled, skewed and faded about its own centre by a `Move`; `enter`, `wave` and `jitter` answer a move for a piece's turn and the time, and `scramble` a text that settles. In a tree, inside a `canvas` |
| An image fitted to its box | `Fit`, `imageRendering` | 15 | `fit` on an `image` |
| Text along a path | `textOnPath` | 13 | the pen's `text_along`; in a tree, inside a `canvas` |
| Bloom | `Filter::bloom`, `world::bloom` | 12 | a scene's `bloom`; a blurred layer added back in `sigil.compositor` |
| Text standing in columns | `WritingMode` | 11 | `writing_mode` |
| Lengths that follow the type: ems of an element's size, rems of the root's, and points | `_rem`, `_em`, `weave::em`, `"0.75rem"`, CSS's `em` and `pt` | 11 | text such as `"1.5em"`, `"0.75rem"` or `"12pt"` in the box layout's settings, `size`, `letter_spacing`, `word_spacing`, `border_radius`, `blur`, `translate_x`, `translate_y`, `transform_origin` and a `Shadow`, made units where the tree places the element, but not `text`'s `indent` or `paragraph_spacing`; CSS's own in `sigil.page` |
| Finding the element under a point | `hitTestable`, `boundsOf` | 8 | `Tree.hit`, `Tree.find` |
| Text in outline | `textStroke` | 5 | the pen's `stroke` with `no_fill`, before `text` |
| Passes over a frame | `geometryPass`, `postPass` | 4 | `sigil.compositor`: `stack`, `layer`, `shader`, `previous` |
| Wires routed between elements | `connect::`, `routers::orthogonal`, `arc`, `straight`, `Bend` | 4 | `sigil.route.wire` from one box to another: an elbow with a `corner_radius`, a curve, a straight line or an arc, leaving and entering by the sides that face each other unless told; a box is four numbers or what `Tree.find` answers |
| Another program's picture, read as the texture it is | `sketch::Guest`, Syphon | 3 | `sigil.guest.Guest`, a maker shown by whatever shows one; a sketch's own frames go out with `watch --syphon` |

## What is not weighed

The rows above are the things this ledger has counted, and a sketch may
reach for one that no row names. These are known to be unweighed:

- the finer rules of typography: kerning measured from the outlines of a
  pair, a house's own prohibitions on where a Japanese line may break,
  punctuation hung past the measure, the white inside pairs of brackets,
  tab stops and lists; `crates/sigil-text` lists its own limits
- an animated image's frames and their timing
- the ways a motion is run and bent while it runs: a timeline that
  retires what finished, a flight turned onto a new end, cues and
  schedules
- what belongs to a host: control surfaces, a sketch's own panel,
  publishing a frame

The first sketch written here that finds one of them, or anything else
no row names, adds its row.

## Each sketch

What each of the catalogue's sketches reaches for among the rows above,
those with the least in the way first. A sketch with both cells empty has
every word that was counted.

| Sketch | Absent | By hand |
| --- | --- | --- |
| `alpha_ground` |  |  |
| `python_alpha_ground` |  |  |
| `python_bundled_type` |  |  |
| `python_document` |  |  |
| `python_market_tape` |  |  |
| `python_p5_page` |  |  |
| `python_springs` |  |  |
| `python_timeline` |  |  |
| `andromeda_optical_lab` |  |  |
| `p5_hello` |  |  |
| `python_data_garden` |  |  |
| `python_hello` |  |  |
| `python_liquid_glass` |  |  |
| `python_p5_bounce` |  |  |
| `python_world_study` |  |  |
| `stargate_slit_scan` |  |  |
| `xcom_battlescape` |  |  |
| `python_bindings` |  |  |
| `python_numpy_bridge` |  |  |
| `cjk_rules` |  |  |
| `data_scales` |  |  |
| `data_sources` |  |  |
| `decay_step` |  |  |
| `document_styles` |  |  |
| `frame_inputs` |  |  |
| `gif_frames` |  |  |
| `grid_layouts` |  |  |
| `guest_picture` |  |  |
| `hello` |  |  |
| `live_settling` |  |  |
| `motion_engine` |  |  |
| `optical_kerning` |  |  |
| `paint_boxes` |  |  |
| `pixfont_dotsprite` |  |  |
| `python_bloom_specimen` |  |  |
| `python_instrument_board` |  |  |
| `python_kit_pieces` |  |  |
| `rich_slot_reserve` |  |  |
| `text_paints` |  |  |
| `text_wrap` |  |  |
| `encode_write` |  |  |
| `fibonacci` |  |  |
| `nine_slice` |  |  |
| `observable_reaction_diffusion` |  |  |
| `p5_fractal_garden` |  |  |
| `p5_mixed_forms` |  |  |
| `p5_refractive_metaballs` |  |  |
| `python_kit_specimen` |  |  |
| `python_layer_stack` |  |  |
| `resource_hub` |  |  |
| `surface_components` |  |  |
| `frame_grid` |  |  |
| `material_atlas` |  |  |
| `border_weave` |  |  |
| `l_systems` |  |  |
| `twoadvanced_equipment` |  |  |
| `web_panel` |  |  |
| `blend_options` |  |  |
| `contour_poses` |  |  |
| `packing` |  |  |
| `pattern_sequence` |  |  |
| `sdf_star` |  |  |
| `winamp_base` |  |  |
| `noise_shelf` |  |  |
| `noise_sheet` |  |  |
| `thaumonomicon` |  |  |
| `borges_library` |  | text flow |
| `constructivist_radio` |  | text flow |
| `evangelion` |  | filters |
| `fludd_monochord` |  | filters |
| `python_hello_compose` |  | presence |
| `voyager_instruction_plate` |  | filters |
| `shadow_play` |  | lit page |
| `nostromo_monitor` |  | filters |
| `bg3_dice_roll` |  | strokes |
| `channel_bind` |  | feeds |
| `control_surfaces` |  | feeds |
| `cue_deck` |  | feeds |
| `feed_events` |  | feeds |
| `float_planes` |  | lit page |
| `guest_body` |  | lit page |
| `paragraph_sheet` |  | text flow |
| `phone_sky` |  | feeds |
| `python_entrances` |  | presence |
| `python_text_fx` |  | presence |
| `threaded_story` |  | text flow |
| `paint_shelf` |  | repeating fills |
| `coverage_boundary` |  | strokes |
| `feed_sky` |  | feeds |
| `lantern_room` |  | lit page |
| `penrose_paving` |  | strokes |
| `routers_straight` |  | routes through stops |
| `tile_map` |  | repeating fills |
| `bound_lane` |  | strokes |
| `curve_shelf` |  | strokes |
| `flocking` |  | physics |
| `horizontal_flow` |  | text flow |
| `mawarikomi` |  | text flow |
| `shape_tour` |  | strokes |
| `operator_dial` |  | strokes |
| `annotated_margin` |  | presence |
| `blur_falloff` |  | filters |
| `bousen` |  | presence |
| `ember_decode` |  | glyph passes |
| `field_shelf` |  | repeating fills |
| `matte_luma` |  | masks |
| `tategaki` |  | presence |
| `zellige` |  | strokes |
| `stock_materials` |  | strokes |
| `chevreul_circle` |  | strokes |
| `service_map` |  | strokes |
| `cde_motif` |  | masks |
| `black_watch` |  | strokes |
| `flow_fields` |  | physics |
| `composer_queries` |  | strokes |
| `elastic_type` |  | strokes |
| `karaoke_wipe` |  | strokes |
| `vagrant_story_target` |  | text flow, lit page |
| `rota_convocationis` |  | strokes, glow |
| `chrome_type` |  | strokes, filters |
| `kinetic_card` |  | glyph passes, presence |
| `cascade` |  | strokes, presence |
| `python_type_atelier` |  | strokes, text flow |
| `text_on_path` |  | strokes, repeating fills |
| `crt_bloom` |  | glow, filters |
| `dunhuang_star_chart` |  | strokes, routes through stops |
| `vertigo_titles` |  | strokes, filters |
| `axis_ripple` |  | strokes, glyph passes |
| `matrix_rain` |  | glow, glyph passes |
| `tonhalle_posters` |  | strokes, masks |
| `shipping_forecast` |  | strokes, presence |
| `nightingale_coxcomb` |  | strokes, presence |
| `eva_magi_deliberation` |  | strokes, filters, masks |
| `set_stagger` |  | presence, lit page, solids |
| `spell_circle` |  | strokes, feeds, masks |
| `spacejam_1996` |  | strokes, glow, filters |
| `ds2_bench` |  | strokes, glow, filters |
| `aero_desktop` |  | strokes, glow, filters |
| `y2k_chrome` |  | strokes, glow, filters |
| `psx_doom_fire` |  | strokes, presence, filters |
| `fallout2_charsheet` |  | strokes, glow, filters, repeating fills |
| `wardnet_live` |  | glow, presence, feeds, filters |
| `persona_menu` |  | strokes, glow, presence, filters |
| `flourish` |  | strokes, text flow, presence, filters, repeating fills |
| `metroid_scan_visor` | depth |  |
| `brush_dynamics` | brushes |  |
| `python_botanical_study` | brushes |  |
| `soft_boxes` | surfaces and lights |  |
| `surface_lobes` | surfaces and lights |  |
| `brush_botanical_study` | brushes |  |
| `brush_live_tutorial` | brushes |  |
| `ocio_view` | OCIO |  |
| `ruby_kenten` | annotations |  |
| `warichu_placeholder` | annotations |  |
| `brush_engine_atlas` | brushes |  |
| `pop_operators` | points |  |
| `python_compose_stamps` | brushes |  |
| `path_booleans` | path operations |  |
| `video_compose` | video |  |
| `p5_liquid_layers` | brushes |  |
| `place_repeat_tiles` | points |  |
| `slang_portable` | surfaces and lights |  |
| `shahnameh_folio` | brushes | text flow |
| `python_plaque` | surfaces and lights | strokes |
| `form_system` | path operations | strokes |
| `deformed_cloud` | points | lit page |
| `first_light` | points | splines |
| `import_native` | device textures | lit page |
| `mesh_attributes` | points | lit page |
| `card_flip` | depth | strokes |
| `glow_trail` | points | splines |
| `bullets_dropcap` | annotations | text flow |
| `pop_sinks` | points | lit page |
| `substance_swatches` | Substance | strokes |
| `material_children` | surfaces and lights | strokes |
| `astral_tome` | brushes | masks |
| `ksp_mapview` | brushes | strokes |
| `thunder_fulu` | brushes | strokes |
| `stroke_atlas` | brushes | strokes |
| `daemon_console` | OCIO | presence |
| `python_flipbook_fire` | surfaces and lights | flipbook, repeating fills |
| `dart_flight` | points | lit page, splines |
| `mesh_codecs` | points | lit page, solids |
| `yarn_marquee` | points | lit page, splines |
| `environment_maps` | surfaces and lights | strokes, lit page |
| `minard_1869` | brushes | strokes, masks |
| `severance_macrodata` | surfaces and lights | strokes, filters |
| `eva_magi_defense` | brushes | strokes, repeating fills, masks |
| `mesh_generators` | points | lit page, splines, solids |
| `scene_surfaces` | points | lit page, splines, repeating fills |
| `lain_navi` | surfaces and lights | strokes, glow, filters |
| `surface_lab` | surfaces and lights | lit page, solids, repeating fills |
| `genesis_fire` | points | strokes, presence, physics |
| `passive_tree` | brushes | strokes, presence, routes through stops |
| `hitman_verlet` | points | strokes, presence, physics |
| `slitscan_2001` | points | strokes, text flow, presence, filters, masks |
| `twoadvanced_v4` | points | strokes, glow, presence, lit page, filters, repeating fills, masks |
| `sticker_collection` | device textures, video |  |
| `metal_instrument` | depth, surfaces and lights | lit page |
| `python_mixed_materials` | surfaces and lights, brushes | lit page |
| `crossing_rule` | brushes, path operations | strokes |
| `compute_variant` | points, compute | lit page, splines |
| `carved_marks` | surfaces and lights, brushes | lit page, solids |
| `painted_fields` | surfaces and lights, brushes | lit page, solids |
| `chaucer_astrolabe` | surfaces and lights, brushes | strokes, filters |
| `loot_grid` | points, brushes | strokes, filters |
| `world_hud` | points, brushes | strokes, lit page |
| `flipbook_fire` | surfaces and lights, points | lit page, flipbook, repeating fills |
| `glass_forms` | surfaces and lights, points | lit page, solids, repeating fills |
| `metal_linework` | surfaces and lights, points | strokes, lit page, splines |
| `ceramic_glaze` | surfaces and lights, path operations | strokes, lit page, repeating fills |
| `kumiko_asanoha` | path operations, annotations | strokes, presence, filters |
| `sigillum_aemeth` | brushes, path operations | strokes, glow, filters |
| `chladni_tab1` | points, path operations | strokes, presence, filters, masks |
| `cosmati` | surfaces and lights, brushes, path operations | strokes, presence |
| `shapeworks_lab` | surfaces and lights, points, path operations | lit page, splines, repeating fills |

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
