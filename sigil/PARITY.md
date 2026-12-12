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
| every word is said | 17 |
| nothing is absent, and something is by hand | 127 |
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
| The house's pieces: stage, comparison, well, section, readout | `kit::stage`, `comparison`, `well`, `section`, `cell`, `readout`, `formatted` | 155 | `sigil.kit` holds the palette, the type and a page with its style sheet; each piece is written out where it is wanted |
| Fills that are generated: fields, patterns, noise, distance fields, shader programs | `field::grain`, `field::noise`, `pattern::stripes`, `checker`, `speckle`, `sdf::`, `material::shader`, `material::grained` | 66 | a `shader` is a paint: the pen's `fill` and `stroke` take one for shapes, outlines and text, and `image` shows one in a rectangle; the program is the sketch's own WGSL, there being no stock field, noise or pattern |
| Strokes on an element's outline: caps, joins, dashes, a part of the way round, inside or outside the edge | `stroke(...)` in `stroke`, `foreground`, `background`; `spans::upTo`, `corners`, `edges`; `StrokePosition`; `decorationOutline` | 64 | `border` is one colour all the way round; any other stroke is a step in the element's `paint` that strokes `placed.outline` with the pen's `stroke`, `stroke_cap`, `stroke_join` and `dash` |
| Stock shapes: star, squircle, sector, annulus, blob, arrow, spiral, ticks | `shapes::star`, `squircle`, `sector`, `annulus`, `blob`, `arrow`, `spiral`, `chamfered`, `notched`, `ticks`, `arc` | 48 | a `Path` from its points and curves; the pen's `polygon` and `arc` |
| Curves, chance and envelopes as signals | `curve::`, `chance::`, `envelope::` | 35 | `random`, NumPy, `sigil.motion.keyframes` |
| Things placed round rings and ellipses and along paths | `arrange::onRing`, `onEllipse`, `along`, `cellRect`; `operators` | 32 | trigonometry, and `Path.sample` |
| A page that states its own surface for a scene's light | `surface::program`, `surface::unlit`, `normalFromHeight`, `compose::relief` | 29 | a material's maps are drawings: the page is painted once more for each map |
| Filters past blur and shadow: bevel, blur along a direction, an outline of what is drawn, a filter on what lies beneath, a filter of the sketch's own | `Filter::bevel`, `directionalBlur`, `stroke`, `of`; `backdropFilter` | 27 | what is to be filtered is drawn in a graphics or a tree of its own, and a `shader` over it is shown with `image` where the drawing stood; for what lies beneath, the same drawing is shown plain and then filtered under a clip |
| Entrances, exits and transitions | `enter`, `exit`, `transition`, the kit's entrances | 24 | `sigil.motion` on values the sketch holds; an element that has left the tree is the sketch's to keep until it is gone |
| Stock effects on the glyphs of a text | `textFx` | 21 | glyph by glyph: a `Layout` gives its glyphs and the pen's `glyph` and `glyphs` draw them where the sketch puts them |
| Fills that repeat, and a region cut from an image | `Repeat::Repeat`, `imageRegion` | 15 | a `shader` that reads a drawing of the tile at `fract` of where it is, shown with `image`; a region of an image is the image moved under a `layer(clip=)` |
| Glow | `Filter::glow` | 13 | the drawing again in a blurred `layer` blended `add` |
| Text flowing round its siblings and on from frame to frame | `contentFlowAround`, `textThreadTo`, `Story` | 12 | `sigil.text` sets text into a `Flow` with shapes cut out of it and says where the text that did not fit starts; a `text` element takes neither |
| Masks by another drawing's alpha, luminance or edge | `mask`, `by::alpha`, `by::luma`, `by::edge`, `by::spans` | 11 | by alpha, a `layer` blended `destination-in` inside the layer that holds what it masks; by luminance or an edge, a `shader` over two drawings that multiplies one by what it reads of the other, shown with `image` |
| Messages from outside | `data::connect`, `Connection`, `Message` | 8 | a Python library of the sketch's choosing |
| Wires routed between elements | `routers::`, `connect::` | 7 | `Tree.find` gives each box; the route is the sketch's |
| Extruded solids and meshes read from files | `extrude`, `solids::`, `mesh::codec` | 7 | `sigil.world.Mesh` takes points and triangles |
| Particles, flocking and constrained bodies | `physics::` | 4 | NumPy |
| A texture that plays through a sheet of frames | `flipbook` | 2 | the sketch draws the frame it is at |

Four of these rows go one way: generated fills, filters past blur and
shadow, masks and repeating fills are each a composition shown in a
drawing, made at the size it is shown at, and 48 sketches reach for at
least one of them and for nothing that is absent. The way is open and
bare: the program is WGSL the sketch writes, there being no stock field,
noise, pattern, bevel or mask to name; and it is drawn on a graphics
device only. A drawing a world wears takes one as any drawing does.

Of the 144 sketches for which nothing is absent, 17 have every word. With
the house's pieces said there are 45; with the strokes on an element's
outline and the stock shapes as well, 51; with arranging, signals and
presence, 65. With those four said as well, each step is 24, 59, 72
and 93.

## What is said

| What the catalogue's sketches draw | Their words | Sketches | Here |
| --- | --- | ---: | --- |
| Boxes in rows, columns and grids, with gaps, padding and placed boxes | `column`, `row`, `gap`, `padding`, `absolute`, `inset`, `alignItems`, `justifyContent`, `flexGrow` | 187 | the layout settings of `sigil.elements`, which are CSS's box properties; CSS itself in `sigil.page` |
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
| An element whose outline is a shape, not its box | `shape(...)` | 59 | `shape` on an element: a path stretched over its box, or a function of the box's size; its fill, border, shadows and what it cuts off follow it |
| Shadows and blur | `Filter::shadow`, `Filter::blur` | 36 | `box_shadow`, `text_shadow`, `blur`; the pen's `layer(shadow=, blur=)` |
| Tables and JSON | `data::Json`, `data::Table`, `data::Database` | 36 | Python's own libraries |
| A lit scene of bodies | `world::Frame`, `mesh`, `group`, `camera`, `directionalLight`, `pointLight`, `spotLight`, `ToneCurve` | 35 | `sigil.world` |
| Which sibling stands in front | `zIndex` | 19 | `z_index` |
| Stretches of a text in their own type and ink | `span`, `weave::rich` | 17 | `span` |
| An image fitted to its box | `Fit`, `imageRendering` | 15 | `fit` on an `image` |
| Text along a path | `textOnPath` | 13 | the pen's `text_along`; in a tree, inside a `canvas` |
| Bloom | `Filter::bloom`, `world::bloom` | 12 | a scene's `bloom`; a blurred layer added back in `sigil.compositor` |
| Text standing in columns | `WritingMode` | 11 | `writing_mode` |
| Lengths that follow the type: ems of an element's size, rems of the root's, and points | `_rem`, `_em`, `weave::em`, `"0.75rem"`, CSS's `em` and `pt` | 11 | text such as `"1.5em"`, `"0.75rem"` or `"12pt"` in the box layout's settings, `size`, `letter_spacing`, `word_spacing`, `border_radius`, `blur`, `translate_x`, `translate_y`, `transform_origin` and a `Shadow`, made units where the tree places the element, but not `text`'s `indent` or `paragraph_spacing`; CSS's own in `sigil.page` |
| Finding the element under a point | `hitTestable`, `boundsOf` | 8 | `Tree.hit`, `Tree.find` |
| Text in outline | `textStroke` | 5 | the pen's `stroke` with `no_fill`, before `text` |
| Passes over a frame | `geometryPass`, `postPass` | 4 | `sigil.compositor`: `stack`, `layer`, `shader`, `previous` |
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
| `borges_library` |  | text flow |
| `cjk_rules` |  | house pieces |
| `constructivist_radio` |  | text flow |
| `data_scales` |  | house pieces |
| `data_sources` |  | house pieces |
| `decay_step` |  | house pieces |
| `document_styles` |  | house pieces |
| `evangelion` |  | filters |
| `fludd_monochord` |  | filters |
| `frame_inputs` |  | house pieces |
| `gif_frames` |  | house pieces |
| `grid_layouts` |  | house pieces |
| `guest_picture` |  | house pieces |
| `hello` |  | house pieces |
| `live_settling` |  | house pieces |
| `motion_engine` |  | house pieces |
| `optical_kerning` |  | house pieces |
| `paint_boxes` |  | house pieces |
| `pixfont_dotsprite` |  | house pieces |
| `python_bindings` |  | signals |
| `python_bloom_specimen` |  | house pieces |
| `python_hello_compose` |  | presence |
| `python_instrument_board` |  | house pieces |
| `python_kit_pieces` |  | house pieces |
| `rich_slot_reserve` |  | house pieces |
| `text_paints` |  | house pieces |
| `text_wrap` |  | house pieces |
| `voyager_instruction_plate` |  | filters |
| `encode_write` |  | house pieces |
| `fibonacci` |  | house pieces |
| `nine_slice` |  | house pieces |
| `observable_reaction_diffusion` |  | generated fills |
| `p5_fractal_garden` |  | generated fills |
| `p5_mixed_forms` |  | house pieces |
| `p5_refractive_metaballs` |  | generated fills |
| `python_kit_specimen` |  | house pieces |
| `python_layer_stack` |  | generated fills |
| `python_numpy_bridge` |  | signals |
| `resource_hub` |  | house pieces |
| `shadow_play` |  | lit page |
| `surface_components` |  | house pieces |
| `channel_bind` |  | house pieces, feeds |
| `control_surfaces` |  | house pieces, feeds |
| `cue_deck` |  | house pieces, feeds |
| `feed_events` |  | house pieces, feeds |
| `float_planes` |  | house pieces, lit page |
| `frame_grid` |  | arranging, house pieces |
| `guest_body` |  | house pieces, lit page |
| `material_atlas` |  | arranging, house pieces |
| `paragraph_sheet` |  | text flow, house pieces |
| `pattern_sequence` |  | house pieces, generated fills |
| `phone_sky` |  | house pieces, feeds |
| `python_entrances` |  | text effects, presence |
| `python_text_fx` |  | text effects, presence |
| `sdf_star` |  | house pieces, generated fills |
| `threaded_story` |  | text flow, house pieces |
| `winamp_base` |  | house pieces, generated fills |
| `border_weave` |  | stock shapes, house pieces |
| `l_systems` |  | house pieces, signals |
| `nostromo_monitor` |  | signals, filters |
| `paint_shelf` |  | house pieces, repeating fills |
| `twoadvanced_equipment` |  | house pieces, signals |
| `web_panel` |  | arranging, house pieces |
| `bg3_dice_roll` |  | strokes, stock shapes |
| `annotated_margin` |  | text effects, presence, house pieces |
| `blend_options` |  | stock shapes, arranging, house pieces |
| `blur_falloff` |  | house pieces, generated fills, filters |
| `bousen` |  | text effects, presence, house pieces |
| `chrome_type` |  | strokes, house pieces, filters |
| `contour_poses` |  | stock shapes, arranging, house pieces |
| `coverage_boundary` |  | strokes, stock shapes, house pieces |
| `ember_decode` |  | text effects, house pieces, generated fills |
| `feed_sky` |  | house pieces, signals, feeds |
| `field_shelf` |  | house pieces, generated fills, repeating fills |
| `kinetic_card` |  | text effects, presence, house pieces |
| `lantern_room` |  | arranging, house pieces, lit page |
| `matte_luma` |  | house pieces, generated fills, masks |
| `noise_shelf` |  | arranging, house pieces, generated fills |
| `penrose_paving` |  | strokes, house pieces, signals |
| `routers_straight` |  | arranging, house pieces, routing |
| `tategaki` |  | text effects, presence, house pieces |
| `tile_map` |  | arranging, house pieces, repeating fills |
| `zellige` |  | strokes, house pieces, generated fills |
| `bound_lane` |  | strokes, stock shapes, house pieces |
| `cascade` |  | strokes, presence, house pieces |
| `curve_shelf` |  | strokes, stock shapes, house pieces |
| `flocking` |  | house pieces, signals, physics |
| `horizontal_flow` |  | stock shapes, text flow, house pieces |
| `mawarikomi` |  | stock shapes, text flow, house pieces |
| `noise_sheet` |  | house pieces, signals, generated fills |
| `packing` |  | stock shapes, house pieces, signals |
| `python_type_atelier` |  | strokes, text flow, house pieces |
| `shape_tour` |  | strokes, stock shapes, house pieces |
| `stock_materials` |  | strokes, house pieces, generated fills |
| `vagrant_story_target` |  | arranging, text flow, lit page |
| `eva_magi_deliberation` |  | strokes, filters, masks |
| `operator_dial` |  | strokes, arranging, house pieces |
| `rota_convocationis` |  | strokes, stock shapes, glow |
| `crt_bloom` |  | glow, house pieces, generated fills, filters |
| `elastic_type` |  | strokes, text effects, house pieces, generated fills |
| `set_stagger` |  | presence, house pieces, lit page, solids |
| `spell_circle` |  | strokes, feeds, generated fills, masks |
| `chevreul_circle` |  | strokes, stock shapes, house pieces, generated fills |
| `dunhuang_star_chart` |  | strokes, house pieces, routing, generated fills |
| `service_map` |  | strokes, arranging, house pieces, routing |
| `text_on_path` |  | strokes, stock shapes, house pieces, repeating fills |
| `cde_motif` |  | arranging, house pieces, generated fills, masks |
| `karaoke_wipe` |  | strokes, text effects, house pieces, generated fills |
| `aero_desktop` |  | strokes, glow, house pieces, generated fills, filters |
| `vertigo_titles` |  | strokes, house pieces, signals, generated fills, filters |
| `axis_ripple` |  | strokes, text effects, house pieces, signals, generated fills |
| `black_watch` |  | strokes, stock shapes, house pieces, signals, generated fills |
| `flow_fields` |  | arranging, house pieces, signals, physics, generated fills |
| `matrix_rain` |  | glow, text effects, house pieces, signals, generated fills |
| `tonhalle_posters` |  | strokes, stock shapes, house pieces, generated fills, masks |
| `composer_queries` |  | strokes, stock shapes, arranging, house pieces, routing |
| `fallout2_charsheet` |  | strokes, glow, generated fills, filters, repeating fills |
| `spacejam_1996` |  | strokes, stock shapes, glow, house pieces, filters |
| `thaumonomicon` |  | stock shapes, arranging, house pieces, routing, generated fills |
| `wardnet_live` |  | glow, text effects, presence, feeds, generated fills, filters |
| `psx_doom_fire` |  | strokes, text effects, presence, house pieces, generated fills, filters |
| `ds2_bench` |  | strokes, stock shapes, glow, signals, generated fills, filters |
| `nightingale_coxcomb` |  | strokes, stock shapes, text effects, presence, house pieces, generated fills |
| `y2k_chrome` |  | strokes, stock shapes, glow, house pieces, generated fills, filters |
| `persona_menu` |  | strokes, stock shapes, glow, presence, house pieces, generated fills, filters |
| `shipping_forecast` |  | strokes, stock shapes, arranging, text effects, presence, house pieces, signals |
| `flourish` |  | strokes, stock shapes, arranging, text flow, presence, house pieces, routing, generated fills, filters, repeating fills |
| `metroid_scan_visor` | depth |  |
| `brush_dynamics` | brushes |  |
| `python_botanical_study` | brushes |  |
| `soft_boxes` | surfaces and lights |  |
| `surface_lobes` | surfaces and lights |  |
| `ocio_view` | OCIO | house pieces |
| `ruby_kenten` | annotations | house pieces |
| `shahnameh_folio` | brushes | text flow |
| `warichu_placeholder` | annotations | house pieces |
| `brush_botanical_study` | brushes | arranging |
| `brush_engine_atlas` | brushes | generated fills |
| `brush_live_tutorial` | brushes | arranging |
| `pop_operators` | points | house pieces |
| `python_compose_stamps` | brushes | house pieces |
| `python_plaque` | surfaces and lights | strokes |
| `form_system` | path operations | strokes |
| `deformed_cloud` | points | house pieces, lit page |
| `first_light` | points | house pieces, signals |
| `import_native` | device textures | house pieces, lit page |
| `mesh_attributes` | points | house pieces, lit page |
| `path_booleans` | path operations | stock shapes, house pieces |
| `python_flipbook_fire` | surfaces and lights | flipbook, repeating fills |
| `slang_portable` | surfaces and lights | house pieces, generated fills |
| `video_compose` | video | arranging, house pieces |
| `card_flip` | depth | strokes, house pieces |
| `p5_liquid_layers` | brushes | arranging, generated fills |
| `place_repeat_tiles` | points | stock shapes, house pieces |
| `dart_flight` | points | house pieces, lit page, signals |
| `glow_trail` | points | arranging, house pieces, signals |
| `mesh_codecs` | points | house pieces, lit page, solids |
| `yarn_marquee` | points | house pieces, lit page, signals |
| `bullets_dropcap` | annotations | stock shapes, text flow, house pieces |
| `environment_maps` | surfaces and lights | strokes, house pieces, lit page |
| `minard_1869` | brushes | strokes, generated fills, masks |
| `pop_sinks` | points | stock shapes, house pieces, lit page |
| `substance_swatches` | Substance | strokes, arranging, house pieces |
| `material_children` | surfaces and lights | strokes, stock shapes, house pieces, generated fills |
| `severance_macrodata` | surfaces and lights | strokes, signals, generated fills, filters |
| `astral_tome` | brushes | stock shapes, house pieces, generated fills, masks |
| `eva_magi_defense` | brushes | strokes, house pieces, repeating fills, masks |
| `ksp_mapview` | brushes | strokes, stock shapes, house pieces, generated fills |
| `thunder_fulu` | brushes | strokes, stock shapes, house pieces, generated fills |
| `daemon_console` | OCIO | text effects, presence, house pieces, signals, generated fills |
| `mesh_generators` | points | stock shapes, house pieces, lit page, signals, solids |
| `scene_surfaces` | points | arranging, house pieces, lit page, signals, repeating fills |
| `stroke_atlas` | brushes | strokes, stock shapes, arranging, house pieces, generated fills |
| `hitman_verlet` | points | strokes, text effects, presence, house pieces, physics, generated fills |
| `lain_navi` | surfaces and lights | strokes, stock shapes, glow, signals, generated fills, filters |
| `surface_lab` | surfaces and lights | stock shapes, house pieces, lit page, solids, generated fills, repeating fills |
| `genesis_fire` | points | strokes, arranging, text effects, presence, signals, physics, generated fills |
| `passive_tree` | brushes | strokes, stock shapes, arranging, presence, house pieces, routing, generated fills |
| `slitscan_2001` | points | strokes, stock shapes, arranging, text effects, text flow, presence, house pieces, generated fills, filters, masks |
| `twoadvanced_v4` | points | strokes, stock shapes, glow, presence, house pieces, lit page, generated fills, filters, repeating fills, masks |
| `metal_instrument` | depth, surfaces and lights | lit page |
| `sticker_collection` | device textures, video | house pieces |
| `python_mixed_materials` | surfaces and lights, brushes | lit page, signals |
| `compute_variant` | points, compute | house pieces, lit page, signals |
| `flipbook_fire` | surfaces and lights, points | lit page, flipbook, repeating fills |
| `carved_marks` | surfaces and lights, brushes | house pieces, lit page, solids |
| `crossing_rule` | brushes, path operations | strokes, stock shapes, arranging, house pieces |
| `glass_forms` | surfaces and lights, points | house pieces, lit page, solids, repeating fills |
| `metal_linework` | surfaces and lights, points | strokes, house pieces, lit page, signals |
| `painted_fields` | surfaces and lights, brushes | house pieces, lit page, solids, generated fills |
| `ceramic_glaze` | surfaces and lights, path operations | strokes, house pieces, lit page, generated fills, repeating fills |
| `chaucer_astrolabe` | surfaces and lights, brushes | strokes, stock shapes, house pieces, generated fills, filters |
| `loot_grid` | points, brushes | strokes, arranging, house pieces, generated fills, filters |
| `world_hud` | points, brushes | strokes, stock shapes, arranging, house pieces, lit page, generated fills |
| `kumiko_asanoha` | path operations, annotations | strokes, stock shapes, presence, house pieces, signals, generated fills, filters |
| `sigillum_aemeth` | brushes, path operations | strokes, stock shapes, glow, house pieces, signals, generated fills, filters |
| `chladni_tab1` | points, path operations | strokes, stock shapes, text effects, presence, house pieces, signals, generated fills, filters, masks |
| `shapeworks_lab` | surfaces and lights, points, path operations | stock shapes, house pieces, lit page, signals, generated fills, repeating fills |
| `cosmati` | surfaces and lights, brushes, path operations | strokes, stock shapes, text effects, presence, house pieces, signals, generated fills |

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
