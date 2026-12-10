# Findings

## A sized light's highlight is a representative point's, not the lobe's integral

`src/common/world/diligent/shaders/Surface.slang` lights the specular side
of a rect, sphere or disk light from the point of the light nearest the
reflected ray, with the lobe widened by the solid angle the light fills
(`areaNormalization` in `src/common/material/core/shaders/Shading.slang`).
The outline a mirror shows is exact; the brightness on a rough surface is
an estimate, the highlight of a light partly below the horizon is lit as
if all of it were above, and the rectangle's highlight on a rough surface
is rounder than the lobe integrated over the rectangle would be. The
intended treatment for a rect is linearly transformed cosines: two tables,
fitted on the host by roughness and viewing angle the way the split-sum
table is integrated, mapping the GGX lobe onto a clamped cosine so the
rectangle clipped to the horizon is integrated against it exactly. A test
should compare the rect's specular response on a plate at roughness 0.3,
0.6 and 0.9 against a direct numerical integral of the lobe over the
rectangle, within a stated bound, and the fitted tables against direct
integration at their texel centres.

## A sized light's sheen and brushing are simplified

Under a rect, sphere or disk light a sheen is lit as by a point light at
the light's centre carrying the whole light, and a brushing keeps the
isotropic representative point and stretches the lobe there; neither
follows the light's shape. A brushed strip aligned with the brushing
already shows a longer highlight than one across it, and a cloth plate
under a narrow and a wide grazing panel show nearly the same profile, so
no image test tells the shape-following treatment from today's; a
discriminating test needs a numerical integral of the lobe over the
light, as the representative-point entry states.

## The Library of Babel flips a few pixels by one level in about one run in five

`borges_library.py` flips two to five pixels by one level in about one
capture in five, alone as often as under a GPU load, and the 25-pixel,
seven-level move once seen under load did not reproduce in twenty-one
renders; Graphite snapshots are copies, the path atlas resets at
deterministic flushes and the sketch's random source is seeded, so the
cause is elsewhere. A capture is a pure function of scene time. A test
should take ten consecutive captures and find them identical, and the
original load condition should be re-run before more work goes in.

## A timed scene3d sweep frame can carry no pending wait under load

`DeviceSweep.ATimedScene3DFrameCarriesThePresentedPicturesWait`
(`src/sketch/plate/test/SweepTest.cpp`) failed in a parallel gpu run: under
load the frame carried no pending wait, while a timed scene3d frame is
meant to carry the presented picture's wait every time. The test should
hold under `ctest -j8` with the device loaded; the case asserts a wait,
not a duration, so the serial label is not its fix.

## A program over an undeclared effect gets no key from Skia

Skia lets a context declare one hundred runtime effects, of which the
stock effects take eleven; a sketch's own effects written down at exit
are declared on the next launch, and the store now names each sketch
whose programs run past the limit and go unkeyed. A program over an
undeclared effect carries a dynamic snippet identity for which this Skia
hands back no key, so keying such a program by its text hash wants a
Skia port patch. A test should key a program over an effect declared
past the limit and find it stood up on the next open.

## Two scene3d sessions stepped to one moment can differ under load

`Scene3DSession.TheSameMomentIsTheSamePicture` failed in two parallel
gpu runs beside a World bench: two sessions stepped to the same frame
read back different pictures, while a scene3d frame is meant to be a
pure function of scene time; this may share the cause of The Library
of Babel's one-level flips on the device, which also survive with its
texture bakes off and never appear on the raster. The two timed
PostChain cases also still fail under `ctest -j8` beside an external
load although they run serially. A test should assert the two runs
byte-equal under `-j8` with the bench running; the next step is to draw
the interior with antialiasing off and a fixed path strategy and diff.

## A buffer re-formed on another device's context starts transparent

A `Graphics` buffer now follows the device its host draws on, but a
picture standing on another device's context is not carried over, because
Graphite has no cross-context copy here and the host-less readback reads
only its current context; the headless window and `renderFile` still draw
their frames on the CPU, so a device stack is read back there once per
change. The picture is meant to carry across, and every host meant to draw
on the device it has. A test should draw a layer, install a different
device, and find the next composite still showing the marks; and a
headless capture of a stack pixel-equal to the window's.

## paint_shelf's swatch captions no longer state the window its code states

The captions still read the sweep window from three o'clock while the
code now states it from twelve, kept so the plate stays identical; a
caption is meant to state what the code states. The sketch pass rewrites
the captions and the plate moves with that cause.

## The triplet comment still explains shared TBB by a port that is gone

`cmake/triplets/arm64-osx.cmake` explains its shared oneTBB rule by the
vcpkg usd port, which the manifest no longer carries; the rule holds
because shared is the one linkage oneTBB supports, and the comment
should say so. Editing the triplet changes every port's ABI hash and
forces a full dependency rebuild, so the reword lands with the next
intentional triplet change.

## A face adopted by hand through a session's context outlives the session

`ctx.fonts.adopt(face, origin)` adopts into the context the host shares
across sessions and stays for the context's life, while every adoption a
session makes is meant to be released when it closes, as the ones its
files make now are. A test should find a face a session adopts by hand
through `ctx.fonts` not found by family after the session closes.

## A face arriving while two sessions stand is held by both

Sessions over one hub on one thread all receive a face that arrives, so a
face decoded while two stand gets a share for each, because the decoder
cannot tell which session asked, and the family lives until the older
session closes. A test should find a face loaded by one of two concurrent
sessions over one hub leaving when that session closes, whatever the
other did.

## vertigo_titles renders to more than one hash

The sketch's device plate has answered three different hashes across
sweeps of one tree, with the differences inside the hollow letters, a
text leaf whose ink is a clear material under stroke and underlay
effects; a plate is meant to be the same bytes on every render of one
tree. A test should find twenty renders of the sketch at its capture
moment hashing alike, or name the effect whose output varies.
## A layer's colour function on the CPU path clamps values past one

Compose applies a layer's filter as an image filter, and on Skia's CPU
rasteriser any image filter over a layer reads values past one held at
one; a layer also takes the destination's format, so an 8-bit destination
clamps before the filter on any backend. A colour function over float
content is meant to scale the stored value. A test should find
brightness(0.2) on an image element holding an F16 texel of 4.0 reading
0.8 on a raster F16 target, which wants a pure colour function on the
layer paint's colour filter rather than its image filter.

## A painted map's device texture can outlive its device

A PaintedMap handed a device destroys its texture through that device when
its last copy goes, so a material lowered and kept past the device's life
calls into a destroyed device; compose's TextureScene has the same shape.
The painting is meant to be released while its device stands or forgotten
once the device has gone. A test should find a lowered material worn by a
World and destroyed after its device touching no device.

## A device-painted data map rounds its straight alpha differently

On the device a data slot's straight values are divided before the 8-bit
quantisation, while the host route quantises premultiplied values and
converts on upload, so a translucent data map reads differently by route.
One picture is meant whichever route paints the map. A test should find a
translucent roughness channel painted on the device and on the host
reading within one level per texel.
## A filtered extent moves when content reaches past the anchor's reach

A layer effect's extent is the node's anchor grown by the filter's reach,
out on a 64-unit grid; content that reaches past that grows the extent by
grid cells on that side only, so a bleed or a child larger than the slack
still moves the picture, while a filter's picture is meant never to
depend on how far the marks reach. Growing the extent symmetrically about
the anchor still differs on the device, turned and under the device clip.
A test should find a blurred panel at a stroke bleed of one and of seventy
giving the same pixels on the device.

## The engine's clock can be written by any holder of a copy

`Engine::time()` answers a const reference, but a copy of an `Animatable`
shares its cell and is writable, so `Animatable<float> clock =
engine.time(); clock = 5.0f;` writes the engine's own cell until the next
tick, and an animation started on the copy writes the same cell the engine
overwrites each frame; Python's `engine.time().set(3)` is the same. Only
the engine is meant to write the clock; a holder reads it and binds over
it. A test should find `engine.time().value()` equal to `elapsed()` after a
copy is assigned, and an animation on a copy leaving what `time()` reads
unchanged.

## Role rules carry palette colours by value

`Theme::styleSheet()` writes `palette.ink`, `ash` and `figure` into the
`h1`, `label`, `caption` and `.readout` rules as values, so a stage sheet
that sets `palette-ink` recolours wells and fills but not headings or
captions, and a sketch that wants another ink must stay its own theme. The
role rules are meant to ink with `var("palette-…")`, so a palette variant
is rules at the stage. A test should find a stage with `.styleSheet = houseStyleSheet() +
rule(":root").var("palette-ink", red)` setting an `h1` under it in red.

## A scope program cannot read properties

`compose::drawWith` takes `(Pen&, const Scope&)` with no paint context, so
a program under the stage captures the figure colour by value where a pen
program reads `PaintContext::vars`. A program under the stage is meant to
read the properties in force. A test should find a `drawWith` program
under a node that sets `var("x", red)` resolving `var("x")` to red.

## A reading's ink is a colour value

`compose::kit::Reading::ink` is an optional `material::Color`, so a lit
row cannot name `var("palette-ink")` and a readout reads the theme at
describe time, while `Bars::inks` takes a `Fill`. A test should find a
reading whose ink is `var("x")` setting its lines in x where x is in force.

## A whole-canvas Python draw gets no paint context

A sketch's `draw(self, pen)` under `@sketch(styleSheet=…)` is handed no
context, so it rebuilds the theme each frame to colour the pen, while a
pen program reads the stage's properties through `context.vars`. A test
should find `draw(self, pen, context)` under a themed sketch finding
`palette-ink` in `context.vars`.

## No colour can be derived from a property

A `Fill` or `ColorTerm` holds a `var` reference but nothing derives from
one, so a bar at half the figure colour's alpha keeps a theme read; CSS's
relative colour syntax says the same property at a stated alpha. A test
should find a fill of property p at alpha 0.5 painting p's colour at half
alpha where p is in force.

## A box in a column and text in a row shrink to nothing

A box in an over-full column and a text leaf in an over-full row shrink
to zero, while CSS floors a non-clipping item at its content, the longest
unbreakable word for text. A test should find a box with stated height H
in an over-full column keeping the smaller of H and its content height.

## The box page says a box's main axis is a row

`reference/pages/elements/box.md` says a box lays out as a row unless it
says otherwise, while `LayoutProps::direction` and the README say
column. A test should keep the page saying column.

## Three shader noises hash their lattice their own way

`material/.../Grain.slang`, `Noise.slang` and the compose kit's
`Sparkle.sksl` each carry a lattice hash of their own, while `Pop.slang`
reads the mixers core holds so that one noise means one picture on every
backend, which is the reason core holds them. A surface is meant to mean
the same noise wherever it is sampled. A test should find the three
bodies sampling the core mixer and a grained plate byte-identical across
the host and device paths.

## Core links measure, which links motion, which links core

`SigilTreeReconcile` links `SigilMeasure`, which links `SigilMotionTime`
only so `Stopwatch.h` can spell a chrono alias, so the three lowest
libraries form a cycle and no one of them can be built or read alone. A
duration is meant to be core's own word. A test should find the link
graph acyclic, with `core::Duration` spelled by measure and motion alike.

## Three world suites that need a device carry no gpu label

`Instancing`, `PresentedOnQueue` and `SurfaceRefusals` open the device
and are missing from world's gpu suite list, and compose's
`ComposeRepaint` makes a device with no gpu label on its suite, so a machine without one
fails them instead of skipping. A test should find every suite that opens
a device labelled gpu.

## hangingPunctuation("allow-end") hangs as force-end does

Weave hangs a mark wherever it ends a line, while CSS's `allow-end` hangs
it only when the line would not otherwise fit. A test should find a line
that fits with its stop inside the measure not hanging the stop under
`allow-end`.

## fontVariationSettings merges axes where CSS replaces the list

The verb replaces only the axes it names, while CSS's
`font-variation-settings` replaces the whole list. A test should find a
later `fontVariationSettings("\"wdth\" 80")` under an inherited
`"GRAD" 50` dropping GRAD, or the merge stated as the rule in the verb's
own text.

## Weave has no automatic optical sizing

CSS's `font-optical-sizing: auto` sets a variable face's `opsz` to the
type size; weave has no such door, so `fontOpticalSizing` does not exist.
A test should find a face with an `opsz` axis set at 48 px shaping with
`opsz` 48 under the automatic setting.

## A key-index query inside a memo can read a freed node

`Composer::bounds`, `paragraphLayout`, `units` and the lookups beside
them read the key index directly, so a memo's component called during a
reconcile can be handed a node retired earlier in the same pass; only
`beatsOf` is guarded. A node that no longer stands is meant to answer
nothing. A test should find a memo calling `bounds("x")` on a sibling
retired in the same render getting nothing, clean under the address
sanitizer.

## Two memos that feed each other re-describe every frame

A memo that reads x and writes y beside one that reads y and writes x
re-describe once per frame for ever, bounded but unsaid, while a memo
that writes what it read is reported once; the same holds for a memo
whose own output moves the node its `beatsOf` query reads. A cycle
between memos is meant to be said once. A test should find such a pair
reported once and no longer re-describing.

## Sketches reach compose names only through the page header

About forty-six sketches reach `compose::kit::formatted`, `custom()`,
`stack()` and other compose names only because `Page.h` includes the
builder header, which includes the compose kit, while a sketch is meant
to include what it uses. A test should find every sketch compiling with
`Page.h` slimmed to the headers its own declarations need.
## A stamped plaque's line box crosses its plate's clip

fallout2_charsheet's top plaques set 25-pixel stamped type whose 61-pixel
line box is centred in a 52-pixel plate, so the line box crosses the
plate's top clip and the over-full report names NARG, AGE 20 and MALE;
the type is meant to fit its plaque. A test should find each plaque's
column fitting its box with no report in a headless render.

## Text keeping its lines overflows short boxes in nine sketches

With a text leaf keeping its lines, the headless sweep reports a column
too short for its text in crt_bloom (PHOSPHOR in a zero-height column),
elastic_type (the rest columns and the caption column), genesis_fire's
first panel, sigillum_aemeth's foot, twoadvanced_v4's aux row, and by
two to six pixels in channel_bind, resource_hub, axis_ripple and
lain_navi; each sketch's text is meant to fit the box it is set in. A
test should find a headless sweep of these sketches saying no over-full
report.
## The refused variation axis's warning is untested

`ComposeVariationDrive.AdvanceVariantAxisIsRefused` checks the drawn
coordinates only, while the docs promise a once-only warning as well. A
test should find one warning on the first refused frame and none on the
next.

## Ninety-five promises the tests pin are not in the README

Ninety-five compose cases pin promises the README and its pages do not
state, kept as tests because the promises are real, with a sentence
proposed for each; sixteen of them are material promises (paint-lane
programs, uniforms, blends, the kit stipple and dither) that belong in
material's tests and README. A test is meant to pin a stated promise. A
check should find every test named for a sentence its library's README
holds.

## A doc probe's generated source goes stale when a name moves library

`sigil_doc_probes` regenerates a library's probe source only when its own
READMEs, its own headers or its declared dependencies change, not the
headers under the roots it scans, so a name that moves to another library
leaves a probe spelling the old namespace until the generated files are
deleted by hand. The probe is meant to track every root it scans. A test
should find a touched header under a scanned root re-running the
generator.

## metroid_scan_visor renders to more than one hash

The sketch's device plate has rendered one hash in a full sweep and its
baseline's on a re-run of one tree, while a plate is meant to be the same
bytes on every render. A test should find twenty renders at its capture
moment hashing alike.

## Two entries fail under a parallel ctest and pass alone

`sketch.Scene3DSession` and `sigil_build_slot` fail under `ctest -j8` and
pass when run alone, while an entry is meant to pass beside the others
or carry the label or the serial mark that says what it needs. A test
should find them passing under `-j8`, or marked.

## A flex grow under an indefinite main size grows nothing and says nothing

A child's `flexGrow` grows into room its parent has along the main axis,
and a box's main size defaults to its content, so a spacer under a
column with no stated height, and no stretch or grow from above, stays at
its content size with no word said; the layout reports are meant to say
when a declaration can do nothing. A test should find a `flexGrow(1)`
child under a content-sized column reported once, naming the parent, and
nothing said once the parent has a definite height.
## An arranging operator reads a box child at the container's width

Under an arranging operator a box child with no stated width is measured
at the container's full width in the flex pre-pass, so an operator that
places by size, as the chart's anchored marks do, is handed that width,
while an operator is meant to read every child's natural size, as CSS
grid and absolute positioning do; a text leaf is special-cased to its
words' extent for this reason. A test should find a box with content and
no stated width under a size-placing scheme placed at its content width.

## A hyphenation limit hides the hyphen but still ends the line inside the word

`HyphenationOptions::consecutiveLimit` and `lastWordOfBlock` are applied
only when a line is placed: `hyphenAllowedHere` in
`src/sigilweave/layout/Greedy.cpp` is consulted from the greedy breaker's
line flush, and `placeBreaks` in `src/sigilweave/layout/KnuthPlass.cpp`
clears the hyphen of a line whose break a limit forbids. In both the line
still ends at that break, so the word is split across two lines with no
hyphen drawn; the optimizing breaker does not read either limit while it
chooses breaks, and scores the forbidden break with the hyphen's width and
penalty before placement drops the glyph. The limits are meant to decide
which hyphenation opportunities a line takes, so a forbidden break is not
taken: the greedy breaker should end the line before the whole word, as it
already does for the zone, and the optimizing breaker should not make the
break a candidate. A test, under both breakers, should set a block whose
last word is `extra­ordinarily` (one soft hyphen) at 110 px in the test
face with `lastWordOfBlock = false` and find both halves on one line; and
set a run of soft-hyphenated words at a measure where the unlimited setting
ends three lines in a row between the pieces of a word, with
`consecutiveLimit = 1`, and find no two lines in a row ending between the
pieces of a word, whether or not a hyphen is drawn there.

## A block whose hyphenation is off, and a degraded block, still break words without the hyphen

`layoutParagraph` in `src/sigilweave/layout/LineBreak.cpp` decides whether
a soft hyphen or a pattern point opens a break from the layout's own
`HyphenationOptions::enabled`, so a block whose style turns hyphenation off
over a hyphenating layout, and a block the candidate floor hands to the
greedy breaker (which turns it off on that block's copy of the setting),
keep every opportunity in the word list. Both breakers still break there,
the flag suppressing only the hyphen's width and glyph, so the word is
split across lines with no hyphen. Turning hyphenation off is meant to
remove the opportunity and not just the glyph, so the word wraps or
overflows whole, and a degrade is meant to drop the hyphens with the rest
of the costly setting. A test should set `extra­ordinarily` (one soft
hyphen) at 110 px under a layout with hyphenation on and a block style with it off, under both
breakers, and find the word whole on one line; and set the same word in a
block that a candidate floor of 1 degrades and find it never split between
its halves.

## lastWordOfBlock protects only the last break point of the last word

Both breakers forbid a break under `lastWordOfBlock = false` when the
piece after it is the block's last word piece (`endWordIndex + 1 >=
block.endWord` in `src/sigilweave/layout/Greedy.cpp`, the same test in
`placeBreaks` in `src/sigilweave/layout/KnuthPlass.cpp`), so a last word
with two or more hyphenation opportunities may still break at every one but
its final one. The option is meant to keep the block's last word whole. A
test should end a block with `hy­phen­ation` (two soft hyphens) at a
measure that holds `hy-` beside the words before it but not the whole word,
with `lastWordOfBlock = false`, and find all three pieces on one line under
both breakers.

## The optimizing breaker fits a block's last line to the measure without its last-line indent

`knuthPlassBlock` in `src/sigilweave/layout/KnuthPlass.cpp` scores every
candidate line, the block's final one included, against the interval's
full length, and `placeBreaks` then sets the final line in that length less
`IndentOptions::lastLine`; a final line whose natural width falls between
the two is accepted at a ratio of zero and placed running past the end of
its interval. The greedy breaker fits the final line against the shortened
measure, and the indent is meant to be part of the measure the last line is
set in. A test should set a ragged block under the optimizing breaker with
`indent.lastLine = 40` at a measure where the final line, unindented, is
wider than the measure less 40 px, and find every run of the final line
ending within its interval.

## A frame's last line of a block that continues is set as the block's last line by the settled optimizing breaker

When the geometry runs out before a block does, `knuthPlassBlock` in
`src/sigilweave/layout/KnuthPlass.cpp` keeps the path that placed the most
words, so its break list ends at the frame's last line, and `placeBreaks`
treats the last entry of any list as the block's final line: that line is
set at `JustificationOptions::lastLineAlignment` rather than justified,
takes `IndentOptions::lastLine`, and draws no hyphen when it ends at a
hyphenation point. The greedy breaker and the live composer, which decides
every break of the block before it places one, do not. Only a
paragraph-final or hard-break-final line is meant to be set as a last line.
A test should set a justified block of six lines into a frame three lines
deep under the optimizing breaker without `live`, and find the third line
justified to the measure, standing at the start indent, and drawing the
hyphen glyph when it ends at a soft hyphen.

## A block resumed in the next frame indents its first line there again

`layoutParagraph` in `src/sigilweave/layout/LineBreak.cpp` resumes a block
part-way by moving its first word to the resume point and dropping its air,
but opens it like any other block, so `IntervalSequence` in
`src/sigilweave/layout/ParagraphLayoutInternal.h` counts the resumed line
as the block's line zero, adds `IndentOptions::firstLine` to it and asks
the geometry for it as the block's first line. The first-line indent is
meant for the block's own first line only, in whichever frame that line
falls. A test should set a block with `indent.firstLine = 24` into a frame
that holds two of its lines, lay the next frame out from
`firstUnplacedWord`, and find that frame's first line starting at 0 px,
under both breakers.

## A live block reuses breaks decided at a wider measure within the same whole pixel

`knuthPlassBlock` in `src/sigilweave/layout/KnuthPlass.cpp` decides a live
block's breaks at the interval's exact length but keeps them under that
length taken down to the whole pixel (`quantisedMeasure`), so breaks
decided at 300.9 px are reused at 300.1 px: a ragged line wider than
300.1 px then runs past its interval, and which breaks a measure gets
depends on which measure inside its pixel was asked first. Kept breaks are
meant to be decided at the whole pixel below the measure, so a line is
never broken for a measure wider than the one it is set in and a measure
between two seen ones is set as the narrower would be. A test should
compose a live ragged block at N + 0.9 px and then at N + 0.1 px, with N
chosen so that one line's natural width lies between the two, and find at
the second measure every line ending within its interval and the same line
breaks as a settled layout at N px.

## A kept break list places a block in the intervals it was first set in

`ChosenBreak::interval` records the absolute index of the interval each
line occupied, and `placeBreaks` in `src/sigilweave/layout/KnuthPlass.cpp`
places a kept list at those indices, while `BreakKey` in
`src/sigilweave/layout/ParagraphLayoutInternal.h` does not hold the
interval the block starts at. A block reused from a different start — a
second frame of a chain whose block, once the first frame grows deeper,
lands part-way down the first; a block after one whose own breaks were
decided afresh at a different line count — is placed over the lines before
it, or leaves lines empty. Break decisions are meant to be a function of
the words, the setting, the measure and the first word, so a kept list is
meant to be placed from the interval the block starts at now. A test should,
live and at one width, lay the second block of a two-block text out alone
from its first word, then lay the whole text out from word 0 in a frame
deep enough for both, and find every line of the second block below the
first block's last line, no line holding runs of both.

## A live block's kept breaks ignore the mojikumi table and tsume

`breakSetting` in `src/sigilweave/layout/KnuthPlass.cpp` folds into the
kept-break key every field of the setting the optimizing breaker reads
except `ParagraphLayoutOptions::mojikumi` and `tsume`, while the room they
put after each word is part of every candidate line's width
(`LinePrefixSums::ensureTo` in
`src/sigilweave/layout/KnuthPlassPrefix.h`). A live text whose tsume or
table changes at an unchanged measure is placed from breaks decided under
the old ones. The key is meant to hold everything about the setting a break
decision reads. A test should compose a live full-width passage with tsume
0 and then with tsume 0.25 at the same measure, and find the second layout
reusing no block and breaking as a settled layout under tsume 0.25 does.

## The ellipsis is fitted to the geometry's last interval, not to the line it ends

`applyEllipsis` in `src/sigilweave/layout/Ellipsis.cpp` takes the last
interval the geometry yields to be the one the last placed line sits in: it
trims that line against the end of that interval, sets the marker after the
line's last run, and names that interval on the marker. The fill can stop
before the geometry does — a block ends in the left part of a band an
exclusion splits and the next block finds no band, keeps retract lines, a
block starts in the next frame — and then the marker can stand past the end
of its own interval, over the exclusion, or be measured against a band of
another length. The marker is meant to end inside the interval of the last
placed line, that line trimmed as far as it needs. A test should set two
blocks into an exclusion flow whose last band an exclusion splits in two,
the first block's last line filling the left part and the second block left
unplaced, with an ellipsis, and find the marker ending within the left part
and reporting that interval's index.

## A line ending in an inserted hyphen hangs the letter before it, not the hyphen

`placeWords` in `src/sigilweave/layout/Placement.cpp` looks the line's end
up in `ParagraphLayoutOptions::hanging` by the last character of the last
word's text and measures it by that word's last glyph, so when the line
ends at a hyphenation break the hyphen drawn after the word, which is the
line's last glyph, is never asked about. The stock Latin table hangs the
hyphen by 0.55 of its advance, and a hanging table is meant to hang the
character that ends the line. A test should set a justified passage with
`kit::hanging::latin()` at a measure where a line ends at a soft hyphen,
and find that line's hyphen glyph ending 0.55 of its own advance past the
measure.

## An exclusion's margin misses the edge that closes an open sub-path

`PathFlowShape` in `src/sigilweave/layout/FlowShape.cpp` reads an open
sub-path as closed for its fill, but builds the margin by stroking the path
as given, and the stroke of an open contour follows its drawn segments and
caps their two ends without the closing edge, so the band within the margin
of that edge, away from its ends, is left to the text. The margin is meant
to be every point within that distance of the region the path encloses. A
test should exclude an open semicircular arc 200 px across with a margin of
20 px and find the free intervals of a band 5 px beyond its chord the same
as those of the same arc closed.

## The strike-out band's comment and its code disagree on which edge the font metric names

`resolveDecorationBand` in `src/sigilweave/decoration/Decoration.cpp`
states beside the strikethrough case that the font's strike-out position is
the distance from the baseline to the band's bottom, and then sets
`ResolvedDecorationBand::position`, which is the band's near edge, the top
along a line, to that value. If the comment is right the strike stands one
thickness lower than the face asks; if the code is right the comment is
wrong. The band is meant to stand where the face's own strike-out metrics
put it. A test should resolve a strikethrough in a face whose table states
the strike-out stroke's top and size, at a known size, and find the band's
near edge at that top and its thickness that size, the comment then saying
which edge the metric names.

## A word exactly as long as the two letter limits together is never hyphenated

`Paragraph::openPatternBreaks` in
`src/sigilweave/paragraph/ParagraphAnalysis.cpp` asks the hyphenator only
about a word longer than `minimumLettersBefore + minimumLettersAfter`, and
then holds every point it answers to both limits again. A word exactly that
long with its one point between the two runs of letters is refused: under
the default limits of 5, 2 and 3 no five-letter word is ever broken, though
the minimum word length says only shorter words are never broken. A test
should hand the analysis a hyphenator that answers offset 2 for `about`,
under the default limits, and find the word list carrying an opportunity
after `ab`.

## A code point with no script answers Unknown and starts a script run of its own

`scriptOf` in `src/sigilweave/unicode/Unicode.cpp` returns ICU's script
code as it comes, which for an unassigned code point (and a private-use
one) is `USCRIPT_UNKNOWN`, while the function is meant to answer
`kCommonScript` for an unassigned code point. `isSpecificScript` counts
Unknown as a specific script, so `itemize` ends the run before such a code
point and opens one for it, and `shaperScript` hands the shaper the Unknown
tag rather than the default rules. A test should find `scriptOf(U+0378)`
equal to `kCommonScript` and `itemize` over `a`, U+0378, `b` answering one
Latin run.

## Word spacing opens a gap inside a word at a typed soft hyphen

`Paragraph::shapeWordContent` in
`src/sigilweave/paragraph/ParagraphShaping.cpp` takes a word's glue from
the end of its content, which for a word that ends in a typed soft hyphen
leaves the soft hyphen itself as the glue's text; that text is not empty,
so the style's `wordSpacing` is added to its zero advance, and two pieces
of one word set on the same line stand a word space apart. Word spacing is
meant to widen the gaps between words. A test should set `co­operate` (one
soft hyphen) with `wordSpacing = 10` at a measure that holds the whole word
and find the second piece starting where the first one's advance ends.
## sigil prompt: `sketch` names the running instance, so a sketch cannot be declared with `@sketch`

`sigil/python/sigil/prompt.py` puts the running instance in the prompt's
namespace as `sketch` before every statement, over the package's
decorator of the same name that `python -m sigil repl` with no file
starts with. `@sketch(size=...)` typed there raises
`TypeError: 'Blank' object is not callable`; only `import sigil` and
`@sigil.sketch(...)` declares one. The guide says declaring a new sketch
class at the prompt runs it in place, and evidently means the short
spelling to work. A test should type `@sketch(size=(10, 10))` over a
class at a prompt started with no file and assert that class is the one
running.

## sigil live: a failure in `draw` after a reload is shown for one frame only

`sigil/python/sigil/live.py` puts the code that last drew back when a new
version raises in `update` or `draw`, and the next frame, drawn by that
code, clears `Live.error` because the error does not start with
"reading". A host is handed the error in one status and its absence in
the next, so the preview and the window show it for one frame while the
terminal keeps it. The guide says the last code that worked runs on "with
the error under the frame", and evidently means the error to stay until a
new version draws. A test should reload a version whose `draw` raises,
step twice, and assert `live.error` still names the failure, then reload
a version that draws and assert it is `None`.
