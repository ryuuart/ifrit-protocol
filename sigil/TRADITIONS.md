# Traditions

These sketches draw things that people made by hand, by plate and by press: a
tiled wall, a stone floor, a founder's ornaments, a book of hours, a writing
master's sheet, an engraved certificate, an astrolabe, a map, a poster. None
of them is web content. Each belongs to a tradition with its own rule of
construction, its own tools and its own material, and each is built here from
that rule, on the same framework that lays out and draws every other Sigil
page.

This document records two things for each tradition. The first is the
tradition itself and how such a thing is constructed, with enough numbers that
a person could draw one with a rule, a compass and a pen. The second is how
the sketch says it: which function holds which step, what the library
supplies, what the sketch writes for itself, and what follows when an author
changes something.

How to read it:

- Names in `code` are functions, classes and constants of the sketch the
  section is about, or of the `sigil` package where a module is given
  (`paths.offset`, `Graphics.instances`). The sketches are in `sketches/`, one
  file each.
- Numbers are the sketch's own, in units of its picture, unless another unit
  is given. Where a number belongs to a real object, the object is named.
- What is said of a tradition is what is confirmed about it. Where a sketch
  does something for which there is no such ground, the section says that it
  is the sketch's own.
- "What the library lacked" lists what the sketch had to write because `sigil`
  has no word for it. The last part, "What recurs", gathers the constructions
  that two or more traditions share.

## The traditions

| Tradition | Where and when | Its rule in one line | Sketch |
| --- | --- | --- | --- |
| [Cut-tile dado, zellij](#cut-tile-zellij) | Morocco, western Algeria and al-Andalus; the classic wall from the late 13th century | Octagons and squares edge to edge, two rays from the middle of every edge at one angle, and every length of strap and every cell cut as its own piece | `zellige.py` |
| [Cosmatesque pavement](#cosmatesque-pavement) | Rome, 12th and 13th centuries; Westminster Abbey, 1268 | One band of small stones between two courses of slab loops every roundel, over and under itself, and each field it leaves is cut to a tiling of its own | `cosmati.py` |
| [Penrose paving](#penrose-paving) | Found in the 1970s; a court at Oxford, designed in 2012 | Two rhombs of one side, cut and cut again by the golden ratio, with an arc round each of two corners that must run on across every joint | `penrose_paving.py` |
| [Founder's flowers, *vignettes de fonte*](#founders-flowers) | France; Fournier's *Manuel typographique*, Paris, 1764 and 1766 | One square flower whose stems meet the middle of every side, cast also in mirror image, turned by quarters | `flourish.py` |
| [Book of hours](#book-of-hours) | Paris, about 1400 to 1415 | Skin ruled, text written with a broad pen, gold laid and burnished before any colour, and ivy grown into the room that is left | `book_of_hours.py` |
| [Writing master's sheet, striking by command of hand](#command-of-hand) | England, chiefly London, late 16th century to the end of the 18th | One line struck through ovals without lifting the pen, dark on one slope and thin on the other | `command_of_hand.py` |
| [Engine turning and security engraving](#engine-turning) | Europe from the 16th century; bank notes and certificates of Britain and the United States in the 19th | A small circle whose middle goes round a waving course, in two counts with no common factor | `engine_turning.py` |
| [Colour circle in aquatint](#colour-circle-in-aquatint) | Paris, 1864 | Seventy-two hues round a circle, each bitten so deep on a yellow, a red and a blue plate that the three together leave its light of the paper | `chevreul_circle.py` |
| [English astrolabe and its treatise](#english-astrolabe) | England; a dated astrolabe of 1326, Chaucer's *Treatise* of 1391 | The sky projected from the south pole on the plane of the equator, so that every circle stays a circle | `chaucer_astrolabe.py` |
| [Armillary sphere](#armillary-sphere) | Florence, 1564, and a sphere of 1602 at Greenwich | Raise the polar axis by the latitude and turn the circles of the sky about it inside a fixed horizon | `armillary.py` |
| [Planetary week](#planetary-week) | Roman antiquity | Put seven planets in order round a circle. Mark the first hour of each day and join those marks to make a seven-pointed star | `spell_sphere.py` |
| [Engraved cosmological diagram](#the-divine-monochord) | Oppenheim, from 1617 | One string stopped at 8/9 for a tone and 243/256 for a semitone, and the world hung on its notes | `fludd_monochord.py` |
| [Polar area diagram](#polar-area-diagram) | London, 1858 | Twelve sectors of 30 degrees whose radius is the square root of a rate, so that area is the rate | `nightingale_coxcomb.py` |
| [Flow map](#flow-map) | Chiefly France, middle of the 19th century; Minard's Russian campaign, 1869 | A band along the way that was gone, one millimetre wide to ten thousand men, stepped at every loss and cut on the halved angle at every turn | `minard_1869.py` |
| [Washed section in perspective](#washed-section-in-perspective) | France, from the late 17th century; a popular drawing again in the 1960s | A building opened by one plane, what the plane cuts washed red, and all behind it drawn to the points where its lines meet | `borges_library.py` |
| [Iron book stack and lead line](#iron-book-stack-and-lead-line) | France and the United States, 1860s and 1870s; the lead line is far older | Every floor one casting repeated, open in the middle for the light, and a line let down it whose marks a hand can tell in the dark | `borges_well.py` |
| [Engraved plan on linen, surveyed](#engraved-plan-on-linen-surveyed) | Western Europe, chiefly the 17th to 19th centuries | A plate cut the wrong way round, what is solid ruled along its shore; the print cut in squares and pasted on cloth a little apart; a line plotted from angles and lengths, checked only where it closes | `borges_survey.py` |
| [Etched plate and its prints](#etched-plate-and-its-prints) | Western Europe; the plates and prints looked at are of the 1560s to 1761 | No grey anywhere: a place is as dark as its lines are wide, a second set crosses where one is not enough, and the picture is cut the wrong way round | `borges_plate.py` |
| [Volume sewn on raised cords](#volume-sewn-on-raised-cords) | Western Europe; the frames, bands and calf bindings looked at bear no date here | Leaves of one thickness that all leave the back square, turn about one corner and lie down, so that each falls short of the one under it | `borges_volume.py` |
| [Constructivist poster](#constructivist-poster) | Soviet Russia, 1919 to the early 1930s | One climbing slope for the title, the bars and the street, in two flat inks that make a third where they lie over each other | `constructivist_radio.py` |
| [Swiss concert poster](#swiss-concert-poster) | Zürich 1955, Basel in the 1970s | Rings that double in width, cut on thirty-seconds of a circle; then dots, films and strips on eight verticals | `tonhalle_posters.py` |

# Tile and paving

## Cut-tile zellij

`sketches/zellige.py`: a dado of three panels between pilasters, under a
written frieze and a stepped battlement, with the setting-out of each panel
drawn on the plaster below it.

### The tradition

Zellij (زليج) is the mosaic of glazed and cut tile that covers the lower part
of a wall in Morocco, western Algeria and al-Andalus. Its forerunners include
tile fragments from al-Mansuriyya in Tunisia, of the middle of the 10th or of
the 11th century, and pavements at Qal'at Bani Hammad, of the 11th. Bands of
ceramic stand on the minaret of the Kutubiyya in Marrakesh, of the middle of
the 12th. The classic wall is of the late 13th and the 14th centuries, under
the Marinids in Morocco, the Zayyanids at Tlemcen and the Nasrids at Granada.
The al-Attarine madrasa in Fez, built from 1323 to 1325 by order of the
Marinid sultan Abu Sa'id Uthman II, has the full order: tile mosaic below, a
written frieze in tile at about the height of the eye, and carved stucco
above. The craft is still practised in Fez and Meknes.

Louis Werner recorded the work in "Zillij in Fez" (*Saudi Aramco World*,
May/June 2001), and it goes so. Square tiles of about 10 centimetres are
fired, glazed on one face and fired again. A cutter traces a finished piece on
the tile as a template, scores the line with a chisel-headed hammer over an
anvil, and snaps the piece out. A finisher bevels the back, so that only the
glazed edges touch. A layer sets the pieces face down, from the central star
outward, and backs them, so that the panel goes to the wall in one piece. The
letters of the frieze are made the other way about: a whole tile is glazed
black and the glaze is chipped away around the writing, down to the bare clay.

### Its rule

The rule below produces these patterns. It is the one called polygons in
contact, after E. H. Hankin, who described it in *The Drawing of Geometric
Patterns in Saracenic Art* (1925) from Mughal buildings in India. It is not
claimed that the masters of Fez set out their walls by it.

1. Draw a circle and eight diameters, 22.5 degrees apart. Join every other end
   and you have an octagon. Call its side *a*.
2. Set octagons edge to edge in rows and columns, 1 + √2 = 2.414*a* from
   middle to middle. Squares of side *a*, standing on their corners, fill the
   gaps.
3. From the middle of every edge draw two rays into each polygon, one to
   either side, at the contact angle to the edge. The three panels use 30, 45
   and 60 degrees.
4. Stop each ray where it meets the ray from the next edge. In a polygon of
   *n* sides whose edges lie *h* from its middle, that is at *h* cos(angle) /
   cos(angle - 180/*n*) from the middle. With *a* = 1, that is 1.054, 0.924
   and 0.761 in the octagon, and 0.448, 0.354 and 0.259 in the square.
5. If the angle is greater than 180/*n* (22.5 degrees in an octagon, 45 in a
   square), let the ray run on to its second meeting, at *h* cos(angle) /
   cos(angle - 360/*n*), turn there and return to the edge after the next one.
   In the octagon that is at 1.082, 0.854 and 0.625. Of the three angles only
   60 degrees runs on in the square.
6. Give every line a breadth: 0.17*a* at 30 degrees and 0.15*a* at the others,
   less the joint. Rays that meet in one line are one strap.
7. Weave the straps. Stand at a crossing and turn left: the strap that you
   come to first lies on top. Where you begin to turn from depends on the
   crossing. Inside a polygon, face straight out from the polygon's middle. On
   the middle of an edge, face along the edge, either way. Each strap then
   goes over and under by turns.
8. Cut each strap where it goes under. Its end follows the edge of the strap
   above. Fourteen lengths serve one step of the pattern at 30 and 45 degrees,
   and eighteen at 60.
9. The cells between the straps are the other pieces. Drop the ones the straps
   close up. At 30 degrees there remain a great star of sixteen corners, one
   eight-sided piece and four darts. At 45 there are an octagon, a square,
   four five-sided pieces and eight triangles. At 60 there are a great star, a
   small eight-sided piece, four six-sided pieces and eight darts.
10. At 45 and 60 degrees cut the great piece again, into a small star and
    eight petals. The small star reaches 0.25 of the way out at 45 degrees and
    0.50 at 60.
11. That is 20, 36 and 40 pieces to a step. Take 0.8 off for the joint between
    two pieces, whatever the size of the tile.
12. Give one colour to each kind of piece, and lay outward from a great star
    in the middle of the panel.

### Its material, and the cause of each mark

- **No two pieces of one colour are alike.** The glaze lies thicker or thinner
  and fires differently. Each piece takes its glaze to a power drawn by chance
  (`FIRING`), and light clouds run over it.
- **The wall glitters.** Each piece is set a little out of plane, so each face
  catches the light on its own. The lean is drawn by chance (`TILT`).
- **A thin light edge and a dark joint.** The glazed edge catches the light,
  and mortar fills what the cutter took away.
- **Lost corners show clay.** Glaze is brittle, and the longer the edge of a
  piece the likelier it is to have lost some (`CHIPS`).
- **Letters stand up shiny out of matt clay**, and the joints of the tiles run
  through them. The writing was done on whole tiles.
- **Nothing overlaps.** A strap that goes under is two pieces that stop short.
- **Trowel arcs, cracks and brown runs under the wall.** Lime plaster is put
  on in sweeps, shrinks, and draws damp through the joint below the tile.

### In the sketch

`strapwork` lays five by five polygons, sends out the rays with `meeting` and
`way_on`, and joins them into a net of points. `cells` walks the net to the
outline of every cell. `lengths` follows each strap from one going-under to
the next, and `mitred` gives it a breadth with sharp bends. `cut_again`
divides the great piece. `tesserae` answers one step of the pattern as named
outlines, and `CUT` holds the strap, the small star and its colour for each
angle.

`Laid` is the hand. `Laid.lay` sets a piece at many places, each fired, turned
by about 0.7 of a degree and leaning by chance, and `Laid.chip` breaks
corners. `course` lays one panel, at the size, glaze and turn that `courses`
gives. `border` holds what is not laid again: `merlons`, `frieze`, `fillet`
and `chain`. `bed` draws what is behind: `plaster`, the mortar and the `vine`
on the clay. `setting_out`, `caption` and `spread` are the drawing and the
samples under each panel.

The library gives `Graphics.instances` (one piece at many places in one call),
layers with a clip, `paths.offset` with a mitre, `paths.intersect` and
`paths.subtract`, `shapes.star`, `shapes.curve` and `shapes.sector`,
`fills.turbulence` for mortar and clay, and `compositor.shader`. The geometry
of straps and cells is written by hand, as is the `GLAZE` shader. It reads two
drawings: the colour of every piece, and a second in which red and green are
how a piece leans and blue is when it is set.

### What an author changes, and what follows

- **`CONTACT`, the angle of a panel**, with the same key in `CUT`. At 22.5
  degrees the darts close, the great star is a plain octagon, and the first
  panel falls from 2,815 pieces to 1,687. The straps run straight only at 45
  degrees. At 40 they bend by 10 degrees at each turn, and at 30 by 30. The
  counts and captions follow; the words of the frieze and the subtitle are
  written out and do not. Above 45 degrees there is one more kind of cell, and
  in the first two panels the missing colour stops the sketch with a
  `KeyError`.
- **The strap in `CUT`.** At 0.08*a* it is a hair and the smallest cells
  appear; at 0.26*a* it is a broad band.
- **The small star in `CUT`.** 0.4 in the first panel makes flowers of its
  stars. `None` in the third leaves them whole.
- **`GLAZES`.** One entry changes every piece of that colour.
- **`FIRING`, `TILT`, `CHIPS`.** Firing at 0 looks like new factory tile. No
  tilt makes the wall one sheet of light. More chips make it old.
- **`courses`.** The size and turn of each panel. Larger tiles are fewer: a
  side of 40, turned by 22.5 degrees, takes 217 in the first panel.
- **`HOLD` and `SETTING`.** How long a wall stands and how long one takes to
  change. The second must stay the shorter.

### How its making is shown

Under each panel stand its two circles, eight diameters and octagon in black,
with the rays of one angle in red earth, the angle shaded, and one loose piece
of every kind. Beside them are the angle, the size and the number of pieces.
In time, a wall is laid every 3 seconds: 1.2 to lay it, and 1.8 in which it
stands whole. The old pieces come off from the foot up and new ones follow,
with a strip of bare mortar between. At each laying the first two panels trade
colours, the third turns by 22.5 degrees, and all three change the size of
their tiles. This is the order of the picture and not of the workshop, where a
panel is made face down.

### What the library lacked

- The cells and the lengths that a set of crossing lines encloses.
  `paths.crossings` answers where lines cross and `paths.weave` draws the
  crossings; neither gives the pieces.
- A band of even breadth with mitred corners and ends cut to another line.
  `brush.ribbon` rounds its corners.
- A pattern repeated by a lattice or a symmetry over an area.
- Values of the sketch's own for each place of `Graphics.instances`. The
  second drawing carries them as colour.

## Cosmatesque pavement

`sketches/cosmati.py`: the Great Pavement of Westminster Abbey seen from
straight above and laid while it is watched, with a slab of black stone beside
it that gives its lines, its quarries and the sum its letters hold.

### The tradition

Marble workers of Rome, several families of them over the 12th and 13th
centuries, laid the floors of churches with pieces sawn from the columns and
slabs of ancient buildings. The name Cosmati comes from Cosma, which recurs
among them. Porphyry, green porphyry and giallo antico could no longer be had
from their quarries, so a round slab is a slice of an old column, and what was
left over from it went into small triangles and squares. The work is called
opus sectile: every piece is cut to its own outline, where in a mosaic of cubes
the pieces are alike and the picture is made of many.

The pavement before the high altar at Westminster is of 1268, in the reign of
Henry III, and measures 24 feet 10 inches a side. It is by Roman masters and in
the Roman manner but for its ground: where the floors of Rome have white
marble, this one has Purbeck, a dark shelly limestone from Dorset. Letters of
brass, let into the Purbeck, named the king, the City, Odoricus and the abbot,
gave the date in a riddle of numbers, and reckoned the age of the world. Few
of them are left in place. The floor was cleaned and mended about 2009.

### Its rule

1. Everything is drawn by one kind of line, the band: two courses of Purbeck,
   11.5 wide, with a strip of small stones, 10.5, let in between them. In the
   border they are 8 and 8.5. The floor is 720 a side, so one unit is 0.41
   inches.
2. Set a roundel in the middle and four about it on a circle of 115.5. One
   band loops all five, at 70 round the middle and 39 round the others, and
   passes over and under itself by turns. This is a quincunx.
3. Put it in a square turned on its point, which is a band too. Half way along
   each side the band leaves the straight, goes once round a great roundel in
   the corner that is left, and comes back over its own end.
4. Frame that in Purbeck, 17 wide, with letters. Outside the frame runs a
   border 108 wide: at each corner five roundels, 78 apart, in one band that
   goes by them on either side in turn, and a long panel between two corners.
5. Which way the crossings go is part of the plan. The strip leaves the top
   roundel at its lower left and goes down over the middle one to its right,
   and the other crossings follow from that.
6. Cut the strip to another pattern each time its band comes out from under.
   No two lengths of it that meet are alike.
7. Fill each field that is left with one tiling, from its own corner, and cut
   the pieces at the edge to fit. The tilings are triangles, squares, hexagons
   and lozenges, and the same with a smaller one set in each.

### Its material, and the cause of each mark

- **Large quiet slabs beside pieces a finger wide.** A slab is a slice of a
  column, and the small ones are the waste of it.
- **Porphyry reads as one dark red**, since its crystals are too small to tell
  apart from where one stands. Green porphyry shows a few pale laths.
- **Purbeck differs from slab to slab.** The snails in it lie as they were
  swept together, so one slab is full of them and the next has none, and some
  are trodden pale.
- **The onyx is beds, not rings**: cream, flesh and smoke, each let down on
  the ragged edge of the last, with red where water stood.
- **Straight joints in a round course.** A course is cut in lengths, each a
  wedge (`Course.lengths`).
- **Low light breaks up over it.** Every stone was set by hand and lies a hair
  out of true (`TILT`), and none is quite of its shape (`BY_EYE`).
- **A field with odd stones in it.** It broke, and was laid again with what
  there was (`MENDED`).
- **Grey patches the size of a stone.** The bed of a lost one was filled with
  mortar, level with the floor.
- **Margins that are butted and cracked.** The long panels stand in slabs of
  pale giallo, no two of a length, with no mitre at a corner (`butted`).

### In the sketch

A piece is the corners of its outline. `Floor.lay` draws it twice, in two
drawings of numbers: in one what stone it is and where in the block it was
sawn, in the other how it leans and when it is set. The shader `STONE` works
out from the first what each stone looks like, once, and `LIGHT` from both
what the floor looks like at a moment. `Floor.sink` cuts a bed.

`belt` answers the line of a band round circles by turns, `quincunx` and
`chain` are the two of the floor, and `turned_square` is the third. `Course`
lays pieces along a line and bends them with it, and `lay_woven` finds the
crossings and cuts what goes under. The patterns of the strips are functions
from `on_points` to `coursed`, gathered in `BANDS` and `BORDER_BANDS`; the
tilings are functions from `triangles` to `latticed`, gathered in `QUADRANTS`,
`CORNERS`, `PANELS` and `SPANDRELS`; `covering` cuts one to a field. How a
roundel is cut is again a function, from `slabbed` to `inset`, and
`medallions` lays the panel that is no tiling. The brass letters are made of
stems, bows, bars and wedges in `alphabet` and set by `spelled`.

The measures are read from photographs, but for the length of the side. The
order of the work, which tiling fills which field, how the border's roundels
are cut, where the verses divide and the letters themselves are the sketch's
own, and so is the black slab.

### What an author changes, and what follows

- **`cosmati/pavement.json`.** The words in brass and the names of the
  quarries. A letter with no strokes stops the sketch with a `KeyError`.
- **`BANDS`, `BORDER_BANDS`.** The cutting of the strips, one after another
  along a band.
- **`QUADRANTS`, `CORNERS`, `PANELS`, `SPANDRELS`.** The first number of a
  tiling is the size of its stones. At half of it there are four times as many
  to cut before the first frame. The counts on the slab follow.
- **`MENDED`.** Which fields were laid again, and how much of each.
- **`RAIL`, `STRIP`.** The breadth of a band. The great roundels are placed
  from it, so that they still touch the frame.
- **`WORN`.** How many small stones of a hundred are gone, far from the middle
  and near it.
- **`TILT`, `THROW`.** At 0 the floor takes the light as one sheet.

### How its making is shown

The lines are struck in red on bare mortar, by cord and compass. The Purbeck
comes down round them, then the roundels from the middle outward, the small
stones likewise, the strips along their bands, and the letters one by one.
Each stone falls the last of its way. The floor is rubbed from the middle
outward, which takes it from dusty to deep and floats the joints full, and
then it loses some stones. From there the light of a window goes over it every
eight seconds. The order is one in which such a floor could be laid; no record
of the real one says.

### What the library lacked

- A tiling clipped to a region that gives back each piece as an outline of its
  own.
- A pattern laid along a line and bent with it, as separate pieces.
- The visible lengths of a band that goes over and under itself.
  `paths.crossings` finds where it crosses.
- More than four numbers carried by a shape to a shader. Two drawings carry
  them.
- `Path.contains` for many points at once. `covered` counts how a region winds
  about them.

## Penrose paving

`sketches/penrose_paving.py`: a forecourt paved in two rhombs that never
repeat, laid sett by sett from a brass pin, inside a drain and a kerb, with a
slate threshold and a step at the foot.

### The tradition

Roger Penrose found in the 1970s that two shapes can cover the plane without
ever repeating, if a rule is kept where they meet. In one form of it the two
are rhombs of one side, a fat one of 72 degrees and a thin one of 36. The rule
can be drawn as two arcs on each: a joint is allowed where every arc runs on
across it into its like.

It has been laid as a floor. The court before the Andrew Wiles Building of the
University of Oxford has such a paving in two granites, each sett with arcs of
stainless steel let into it, in a version that by its plaque Penrose designed
in 2012. There the setts are sawn flat, with joints of about a sixtieth of a
side and no bevel. A strip is about a ninth of a side wide, level with the
stone, with a thin dark line along both of its edges. A slotted drain of cast
iron runs along the sides and turns the corner with the paving. The outer setts
are sawn off along it, and plain flags begin beyond. The plaque stands apart,
so the paving itself carries no words.

What bounds a court is a craft of its own. Stone steps are dished in the middle
by feet, with a pale line along the worn edge. Names are let into paving in
brass, level with it. Where the brass of an old floor slab is lost, its bed is
seen: a shallow place cut to the outline, with a rough floor, a thin hard
shadow along one wall and a pale lip on the other. Public measures of length
have been let into walls in bronze, and on one of them every length is taken
from a common stop.

The sketch keeps the setts and the way of setting them, and has stones and
metals of its own: limestone for the fat rhomb and slate for the thin, brass
for one arc and steel for the other, so that the two rules are told apart by
colour. Its threshold joins those customs to the paving's own rule. That is
the sketch's idea, not the custom of any court.

### Its rule

1. Strike ten half rhombs about a pin, thin ones, each the mirror of the next.
2. Cut every half by the golden ratio, 1.618. A thin half gives one thin and
   one fat, and a fat half gives one thin and two fat. The new halves are
   smaller by the same ratio.
3. Do that six times. The setts are then 78 a side.
4. Join the halves in pairs along the line they share. Each pair is a sett.
5. On every sett strike two arcs, one round each of two opposite corners: the
   sharp ones of a fat sett, the blunt ones of a thin one. For brass the radius
   is the side over 1.618 on a fat sett and over its square on a thin one; for
   steel it is the side over its cube on both. Each arc then ends where its
   like on the sett beside it begins. Brass is 8 wide and steel 7.2.
6. Leave a joint of 2.0. Set outward from the pin.
7. Saw the outer setts off along a drain, and set a kerb round it.
8. At the foot lay a threshold in slabs. From one stop at its right end measure
   back the side of a sett at each cut, and begin a slab at each mark. Each
   slab is then 1.618 times the next, but for the last, which is the side of a
   finished sett whole.

Fat to thin comes to 1.618 in the whole figure, and to about that among the
setts that show.

### Its material, and the cause of each mark

- **A strip keeps one tone over a long stretch and jumps at a joint.** It is a
  flat mirror, and shows what stands over it: sky, cloud, trees, the front of
  a building. No two setts lie quite level (`SETTLED`).
- **Steel is a step darker than the limestone, with fine hairs.** It is
  brushed along its length, and flares where the sun runs along the hairs.
- **Brass is straw, not orange.** It gives the sky back in its own colour.
- **Shells stand out of the limestone** in nests of arcs, whole ones, broken
  edges and grit, thick in one sett and missing from the next: a bed holds
  what the sea left there.
- **The slate is smooth with a few low steps**, where it was riven.
- **A hard shadow in one side of a joint only.** The mortar lies below the
  face, and the sun is low.
- **The bed is combed in long arcs**, by an arm with a toothed trowel.
- **A letter in slate has one pale wall and one less so.** It is cut in a V, and
  slate is pale where it is fresh. On York stone, which is not, a letter is
  dark: dirt lies in the bottom of the V.
- **An empty groove is nearly as light as the slate, not black.** The sun reaches its
  floor, but for the shadow of one wall. The floor is rough from the chisel,
  with lime of the bedding on it.
- **The measure's steel mirrors little.** It is ground dull so that its figures
  can be read.
- **The step's edge is dished in the middle, and flaked.** Feet cross it there,
  and a flake leaves a hollow of fresh slate. The brass is brightest there too.
- **The drain is black, and rusted at its slots**, where the wet stays. The
  slate beside it is stained.
- **Dark runs on the flags** begin under a joint or a flake, where water comes
  over the step, and end in a line where it dried.

### In the sketch

`subdivided` cuts the halves, `setts` joins them, and `generation` answers all
of one cut. Places are complex numbers, so that a turn is a product. `rows`
and `listed` make the table of setts that a shader reads, and `numbered` works
out which of them covers each place. `DRESSED` is what each stone and each
strip is in itself: grain, shells, cleft, rust, the hairs of the metal.
`COURT` puts the sun on them, and works out for each strip what an eye above
the pin sees in it. `CARVED` turns drawn letters into the walls of a V.
`bounds` places the kerbs, the drain, the flags and the slabs, `lettering`
draws what is cut into them and what is let in, and `scribed` the two setts in
outline. `cuts_made`, `sun_at` and `aloft` within `penrose_paving` say what is done
at a moment.

### What an author changes, and what follows

- **`EDGE`, `GENERATIONS`.** A side, and how many cuts lead to it. The
  threshold has a slab for each cut, and its figures follow. With a cut more or
  less the side has to change by 1.618, so that the first side still fits the
  foot: 126.2 for five cuts, 48.2 for seven.
- **`MILLIMETRES`.** What a sett's side is in stone. Every length lettered on
  the foot comes from it.
- **`KERB`, `NOSING`, `STEP`.** The breadth of the kerb, where the foot steps
  down and how far. What is on the slabs moves with them.
- **`WORN`, `INSET`.** Where feet have crossed the step and how deep they have
  worn it, and how deep the metal of the threshold is let in.
- **`LIMESTONE`, `SLATE`.** Four beds each, two tones to a bed.
- **`BRASS`, `STEEL`.** Colour and breadth of the two strips.
- **`JOINT`, `LIPPAGE`, `SETTLED`.** How well it is laid. With no `SETTLED`
  the strips mirror one unbroken picture.
- **`ZENITH`, `CLOUD`, `TREES`, `FRONT` and those by them.** What stands about
  the court and is seen in the metal.
- **`MORNING`, `NOON`, `EVENING`.** Where the sun stands. A low one shows the
  shells.

### How its making is shown

Each cut is snapped in blue chalk outward from the pin, then sawn, and new
setts are laid between the old in the same order, each let down until it meets
its shadow. At the foot a slab comes down on its own chalked bed as each cut
begins, and is lettered before the next. The arcs of the court are let in after
the sixth cut, outward from the pin, and in the same time the empty grooves of
the threshold are filled from left to right. Then the sun crosses. At
the end plain setts take the place of the inlaid ones, and the paving is
gathered back into the ten halves. On a real site each sett comes from the saw
finished; the cutting in place is how the figure is found, not how it is laid.

### What the library lacked

- A picture of which shape covers each pixel. `numbered` makes one with
  `numpy`.
- A stated room for a list given to a shader. `listed` fills the list up with
  empty rows.
- A relief made from a drawing. `CARVED` works one out for the letters, and
  `cut_out` with `sunk_in` one for the grooves.
- Names for the parts of a drawing that a shader reads. What is brass, steel or
  engraved is told by red, blue and green.

# Type and print

## Founder's flowers

`sketches/flourish.py`: a specimen sheet for one cast flower, with its nine
combinations, a stock of smaller ornaments by body, and a title page inside a
border of 224 flowers.

### The tradition

A printer's flower is a piece of type that prints an ornament instead of a
letter. Set side by side, a few flowers make a border, a headpiece or a page.
Combinable flowers were cast by the middle of the 16th century. Pierre-Simon
Fournier the younger, punchcutter and founder in Paris, gave the craft its
book: the *Manuel typographique*, in two volumes of 1764 and 1766. He calls
them *petits ornemens mobiles*. His second volume shows his own by the body
each is cast on, from the smallest size to the largest, numbered in one run.

The tool is a steel punch. The cutter dresses its face, draws on it with a
point, clears the ground with graver, chisel or counterpunch, and proves it by
blacking it in a candle flame and pressing it on paper. The finished punch is
struck into copper, and type is cast from that matrix in a mould. A piece can
be turned but it cannot be turned over, so a mirrored flower needs a second
punch, which Fournier calls the *pendant*. He traces it from the smoked print
of the first. His rule for flowers that combine is that they fill their body
and that their widths equal other bodies. A square one is cast alike on all
sides and can be set four ways.

The flower of this sheet, its name Aurélie, the founder and the four-letter
names are the sketch's own.

### Its rule

1. Draw a square of 100, corners *a*, *b*, *c*, *d* clockwise from the top
   left.
2. Let every stem that leaves the square cross its side at the middle, square
   to it, 3 thick. This is the whole secret: any side then meets any other.
3. At *a*, a crescent. A quarter circle of radius 50 runs from the middle of
   the left side to the middle of the top, swelling from 3 to 13, hollowed and
   hatched with 18 rungs. Within it a sun: a disc of radius 6.5, four slit
   petals 25 long at 0, 30, 60 and 90 degrees, and seeds between them.
4. Round *c*, a bow: a quarter circle from the middle of the foot to the
   middle of the right side, 3 thick at its ends and 6.4 at its middle.
5. Toward *b*, a leaf of seven lobes that leaves the bow at 0.42 of its
   length, its lobes parted by white lines 1.5 wide. Toward *c*, a scroll 104
   long that bends ever harder and ends in a ball. Toward *d*, a tendril with
   berries and two small leaves.
6. Unite everything, cut it by the square, and drop any speck under half a
   square unit.
7. Mirror it. That is the *pendant*.
8. Set four by four. Put the flower where column and row add up to an even
   number and the *pendant* elsewhere.
9. Name a combination by four letters: the corner that each of the first four
   pieces turns toward the middle of the block, in reading order. The other
   three quarters of the block mirror the first. There are 256 such words. The
   sheet shows nine: abdc, aaaa, abcb, ccaa, ccbd, baab, acdd, acca and abad.
10. For the frame, run one combination round a page of 16 by 20 pieces, four
    rings deep: 68, 60, 52 and 44 pieces, 224 in all.
11. For a line of small ornaments, keep room for the piece or pieces that
    close the row at its far end, set as many of the others before them as the
    measure takes, and share what is left equally between all.

### Its material, and the cause of each mark

- **The mirrored piece is another piece.** Metal prints one face. Only the
  *pendant* is therefore laid with a scale of -1, in `Forme.put` and in
  `Frame.print`, and everything else is a turn. `lie` answers nothing but
  quarter turns.
- **White lines between lobes.** The graver takes out metal, so what it draws
  prints white.
- **Tone is hatching.** A place prints or it does not, so grey is made of
  rungs.
- **Pieces stand a hair out of true**, by about 0.12 and 0.004 of a radian,
  since type is held in a forme by pressure. The 224 of the frame are kept
  exact, or the stems would not meet.
- **Gaps in the rules.** A long rule is made up of lengths.
- **Two flat inks**, black and red, each its own printing.

### In the sketch

`aurelie` cuts the flower. Its hand is a small set of shapes: `shoot` grows a
line by length and bend, `on` finds a place and a heading along one, `outline`
gives a line a breadth, and `stem`, `leaf`, `blade`, `curl`, `dot` and `spray`
are made from those. `turned`, `around` and `both` repeat a shape by a turn or
in a mirror, `paths.union` joins the parts, and `polished` drops the specks
and the segments too short to see. Seventeen more punches follow, from
`etoile` and `losange` to `tulipe` and `soleil`. `PUNCHES`, `WIDE`, `BODIES`
and `TABLE` say what is in the case.

`Forme` is the press: `Forme.put` gathers places for a piece, and
`Forme.print` lays each piece at all its places at once. `lie` answers how a
piece must turn to show a corner. `Frame` holds the 224 and turns them.
`set_border` and `set_table` compose, `draw_rule` and `draw_rules` rule, and
`cut_flower` draws the punch being cut. `quad` answers the place and the size
of each body in the row of twelve black squares.

The library gives `paths.union`, `paths.subtract`, `paths.intersect` and
`paths.offset`, `Graphics.instances` with a negative scale, layers with a
clip, and page type with an initial letter and hyphenation. `motion.tween`
times the ruling, the scribing and cutting of the large flower and its turning
over, and `motion.lerp` says when each piece of the frame and the border is
set. The turning of the frame is an ease written out in `Frame.quarters`. The
line that grows by its heading, the lobed leaf and the counting out of a
measure are written by hand.

### What an author changes, and what follows

- **A word in `COMBINATIONS`.** The sample block, the frame, its turnings and
  the bill of pieces follow. Keep nine. A tenth prints over the note and the
  row of bodies below the combinations, and the frame never comes to it. With
  eight the sketch stops with an `IndexError` after 85.5 seconds, when the
  frame looks for the ninth.
- **A line in `aurelie`.** Every block, the frame and its mirror change
  together. Stem ends must stay at the four middles; at 7 thick they still
  meet.
- **`TABLE` and `BODIES`.** Other rows of small stock, each counted out to the
  measure.
- **`REST` and `TURNING`.** How long a frame stands and how long it takes to
  become the next.
- **`PAPER`, `INK`, `RED`.** The sheet and its two inks.
- **`DEEP`, the rings of the frame.** Two rings set correctly, but the title
  page inside is placed for four.

### How its making is shown

The rules are drawn. A point scribes each stem of the flower, the ground is
cut away, and the punch is turned over to show the *pendant*. The stock fills
row by row and the frame is set clockwise, ring within ring, until 8.2
seconds. The red line comes last, as a second printing. After 12 seconds the
frame turns every 10.5 seconds from one combination to the next. While they
turn the flowers shrink so that they clear each other, which metal could not
do.

### What the library lacked

- Clearing the specks and near-zero edges that union and intersection leave.
- A line grown from a place by heading, length and changing bend.
  `arrange.turtle` walks a word of equal steps.
- Repeating a shape by a rule of symmetry.
- Spreading a run of drawn pieces over a measure.

# Pen and manuscript

## Book of hours

`sketches/book_of_hours.py`: an open Parisian book of hours. On the right is a
lesson of Matins under a gilded initial; the calendar page for December is
beside it; the lesson stands in a border of gold ivy, and the calendar in a
vine of blue and rose with gold and coloured leaves, with a strip of gold ivy
by the fold.

### The tradition

A book of hours held the prayers of the day for a lay person. This sketch
follows two that were made in Paris soon after 1400: the Hours of Charles the
Noble (Cleveland Museum of Art, 1964.40), made in Paris about 1404 to 1405 by
the Master of the Brussels Initials and associates, 20.3 by 15.7 centimetres;
and a book in the Victoria and Albert Museum (MSL/1902/1646), Paris, about
1405 to 1415, with fourteen lines of textura, a French calendar and ivy
borders.

The makers were lay artisans of the city. The skin was pricked and ruled. The
scribe wrote first, with a quill and iron-gall ink, and left room. An
illuminator, paid by the number and size of the decorations, then drew, gilded
and painted. Gold leaf was laid on a raised ground and burnished before any
colour went on, because the rubbing would spoil the paint. Cennino Cennini,
writing about 1400, gives the order: draw with lead and then the pen, lay a
size of gesso and white lead with a little sugar, put down the gold, burnish
it. Colours were azurite or lapis for blue, vermilion for red, malachite or
verdigris for green, and lead white. Powdered gold in a binder is painted on
afterwards like a colour.

The lesson, "Quasi cedrus exaltata sum in Libano", is the third of Matins in
the Hours of the Virgin.

### Its rule

1. Cut the leaf to 920 by 1290. Prick it 28 from its edge and rule 18 lines,
   47.5 apart, in a column 440 wide, for 17 lines of writing. The inner margin
   is 148, the head 168, the foot 314.5 and the outer margin, the widest, 332.
2. Cut the nib 6.4 broad and hold its edge at 40 degrees. A small letter is
   4.3 nibs high, a tall one 6 nibs, and a tail goes 1.7 below the line.
3. Write textura from one stroke, the minim, from the head down: a diamond
   head, an upright, a diamond foot. After each letter move on by its own
   width in the table; no two are fused. Write long *s* except at the end of a
   word, and round *r* after *o*, *b*, *p* and *d*.
4. Dip every 46 letters or so. The ink is black at the dip and brown at its
   end.
5. Fill each line. Word spaces run from 1 to 2.25 nibs, 1.35 when nothing
   presses. Close short lines with a painted bar.
6. Head the lesson with a letter five lines high, and each sentence with a
   gold letter on blue and rose.
7. Stand a bar beside the text. Swell it about every 35, and wind two strands
   round it, one blue and one rose, over and under by turns, with a leaf on
   either side at each swell. At the ends it forks into the margins.
8. Draw the main stems of the ivy. In the outer margin they swing from side to
   side about every 176. From each bend let a coil leave the stem into the
   hollow, winding in about once from a radius of 34 to 47, and set a flower
   in it. End the stem in a leaf 22 long.
9. Let sprays leave the stem on alternate sides, one about every 50 and
   smaller ones every 29. A spray leaves 26 degrees forward of the stem and
   bends on by 50 to 85 more. It ends in a leaf 21 long. If the spray or its
   leaf would touch anything, do not draw it.
10. Look for bare places two thirds of a leaf across, within 74 of a stem, and
    send a leaf there; then smaller ones at 0.86 and 0.72 of the size.
11. Fill what is left with hairs that end in a hook and a dot, and strew gold
    dots with hairs and small flourishes of the pen. Flowers stand only in the
    coils.
12. Gild. Lay the gesso, then a red-brown ground a little past its edge, then
    loose leaf that overhangs by 4 to 10. Burnish; what is not held comes
    away.
13. Outline in ink. Lay flat colour, then a darker glaze, then fine white
    lines last.

### Its material, and the cause of each mark

- **The other side shows.** Skin is thin. The sketch writes and paints the
  back of the leaf and lets it through, reversed.
- **The page is not flat.** Skin moves with the damp, so there are swells, a
  curl at the edges and a shadow at the fold.
- **Letters darken at their feet.** Ink runs down a wet stroke and dries last
  there.
- **Gold flares and dies as the light moves.** Each leaf lies on its own
  raised cushion, and polished metal shows the room. Its edge is round, its
  middle flat.
- **Red-brown at the rims of the gold.** The ground was laid a little beyond
  the leaf.
- **Seams, pits and pinholes** in the large initial: it took four leaves of
  gold, and the gesso held bubbles.
- **Blue is grainy, white stands up, painted gold is matt.** Azurite is
  coarse, lead white is thick, and powdered gold is not polished.

### In the sketch

`skins` rules and pricks. `HANDS` holds each letter as strokes, `rounded`
softens a stroke's corners and `quill` sweeps the nib along it. `spell`
applies the rules of spelling, `advance` spaces, and `Script.line` lays a line
and dips the pen. `write_lesson` and `write_calendar` set the two pages.

`Vine` grows the ivy: `Vine.stem`, `Vine.spray`, `Vine.sprout`, `Vine.seek`,
`Vine.wisp` and `Vine.strew`, with `Vine.is_free` and `Vine.cover` keeping
count of the room that is taken. `coil`, `bend` and `through` make its lines,
and `ivy` makes a leaf that is never the same twice. `twined_bar`, `staff`,
`fork` and `tips` are the bar; `great_initial`, `champie`, `lombard` and
`line_filler` are the letters and their grounds.

`Bench` is the illuminator's table. Its methods are his steps: `Bench.ground`,
`Bench.leaf`, `Bench.gild`, `Bench.ink`, `Bench.trace`, `Bench.dot` and
`Bench.paint`. `Bench.turn` is no step: it gives what is drawn within it its
share of the timetable. Each keeps its layer apart, so that light can treat
gold, gesso and paint each in its own way.

The library gives paths with their union, difference and offset,
`Path.polygons`, drawings kept as pictures and laid by `Graphics.image`, the
blur of a `compositor.stack`, and `compositor.shader`. The pen, the letters,
the growing of the vine and the shaders for skin and gold (`GROUND`, `LIGHT`,
`CRUMPLED`) are written by hand.

### What an author changes, and what follows

- **`LESSON`.** The page is ruled for 17 lines and refuses another number. A
  letter the hand cannot write is refused by name. A line that is too long is
  not refused: it runs over. A full line holds about 26 letters.
- **`FEASTS`, `NUMBERS`, `DECEMBER`.** The calendar. Give one feast to each
  day. `NOVEMBER` holds the page seen through it.
- **`SEED`.** Another growth of sprays on the same main stems.
- **`LEAVES`, `X_HEIGHT`, `EDGE`.** The proportions of a leaf, the height of
  the writing, the slope of the pen.
- **`BLUE`, `ROSE`, `RED`**, with their darker partners in `SHADES`. The red
  and blue of the writing are `RUBRIC` and `AZURE`.
- **`SNAIL`.** Move the snail in the margin and the vine grows round him where
  he now is.
- **`WORK`.** When each stage is done. **`SWEEP`** is how long the light takes
  to cross.
- **`MEASURE`** alone does not carry the page: the margins and the borders are
  placed for 440.

### How its making is shown

In 37 seconds the page is ruled, written, planned, grounded, gilded,
burnished, outlined, coloured, shaded and touched with white, in that order
and with each stage passing over the page. After that only the light moves,
once in 26 seconds. A small strip shows one spray in its eight states, from
the lead drawing to the last white, named in French.

### What the library lacked

- A stroke written by a nib at an angle, answered as shapes that can be
  coloured one by one.
- A way to ask what room is left on a page.
- A drawing that only grows, and that can be shown as it was earlier.
- A lit surface that takes its polish and its relief from a drawing.

## Command of hand

`sketches/command_of_hand.py`: a sheet of laid paper on which a master has
written the word Aurelia, struck a line of ovals that ends as a fly, and shown
his hands, with a scholar's copy at the foot.

### The tradition

To strike by command of hand is to draw a figure in one line, from the
shoulder, without lifting the pen or resting the hand. It is the show piece of
the English writing masters, from the late 16th century to the end of the
18th, most of them in London. Martin Billingsley's *The Pen's Excellencie*
came out in 1618, with an engraved title. Edward Cocker's *The Pen's
Transcendencie* followed in 1657. John Seddon, who died in 1700, published
*The Penman's Paradise* in 1695, full of beasts and figures in one line, and
George Shelley's *Penman's Magazine* (1705) carries work of his. John Clark's
*Writing Improv'd* (1714) printed rules for it. George Bickham engraved *The
Universal Penman*, in 52 parts from 1733 to 1741, after about twenty-five
masters.

The master wrote with a quill in iron-gall ink, sometimes over black lead, and
an engraver cut his sheet in copper. Clark's rules, as Sybille van Zuylen
reports them in "The golden secrets of flourishing" (Penna Volans): move from
the shoulder, let no two dark strokes cross, let no two crossings fall on one
point, and place a few strokes well sooner than a crowd.

The sketch strikes with a broad edge held at one angle, which is its own
reading; pointed pens that open under pressure were also used. *Aurelia* is an
old English word for a chrysalis, and so the line ends as a fly.

### Its rule

1. Take a sheet of 19 by 14 inches, at 100 units to the inch. Rule the
   heading, the great word and each verse with two lines, and the scholar's
   copy with four. The note and the small print are written without.
2. For the line, cut a quill 8.8 broad with an edge 0.95 thick, and hold it at
   42 degrees throughout. A stroke that runs along the edge is a hair; one
   that runs across it is full.
3. Strike in ovals. An oval is given by its middle, its two half-widths and
   its lean. Go round it once and more, then leave for the next.
4. To pass from an oval to the next that turns the same way, blend the two. To
   pass to one that turns the other way, cross by the S that bends least, and
   look for it in steps of 12 degrees, then 3, then 0.75.
5. Begin with the worm: nine ovals 20 apart on a low arch, gone round nine
   times more. Let it grow through ovals from 148 by 104 to 290 by 270.
6. Add two scrolls that wind opposite ways, 232 by 98 inward and 206 by 98
   inward, their middles 332 apart.
7. Add the chrysalis: eight ovals 37.5 apart that swell and shrink, from 46
   wide to 68 and down to 14.
8. Add three figures of eight, open at the waist.
9. End as the fly: a climb, a body of eight ovals, four wings of a large and a
   small oval each, and two feelers.
10. Let the hand press where it swings wide, and lift where it turns tight.
    Fullness follows the square root of the radius.
11. Count what was done. This line is 16 feet 3 inches long, goes round 18
    times with the sun and 30 times against it, crosses itself 114 times, and
    takes one dip of ink.
12. Write the great word with a reed 45.8 broad, in black letter whose full
    strokes are 34 broad with as much white between them, so that they stand
    68 from one to the next. Write round hand at a slope of 33 degrees, 22.5
    high for its small letters, with a fine pen that swells as it presses.

### Its material, and the cause of each mark

- **Thick and thin without a change of pressure.** It is the edge that is
  turned to the stroke. `Stroke.edges` works from the slope of the nib and the
  heading of the line.
- **Darker crossings.** Ink lies over ink. The line is parted into two
  drawings that are multiplied, so a crossing gets both.
- **Dark at the foot of a stroke and at its rim.** Wet ink runs down and dries
  at its edge.
- **The tone falls and then jumps.** The pen runs out and is dipped. What it
  holds is an area (`Pen.holds`), and `covered` measures what has been used.
- **White specks in a dry stroke.** The nib rides on the tooth of the paper.
- **Ink is pale when wet and black later.** Iron-gall ink darkens in the air.
- **Ribs and chain lines in the paper, and a soft edge.** The mould is made of
  wire and the frame leaves a deckle.
- **Lead rules broken by the grain, a blot, a wavering copy.** The scholar's
  pen is blunt and his letters shrink toward the end of the line.

### In the sketch

`Pen` names a nib: its breadth, edge, slope and hold. There are six: `REED`,
`BROAD`, `TEXT`, `PRINT`, `FINE` and `BLUNT`. `Stroke` is a line with its
fullness, and `Stroke.edges` answers its two sides. `SWINGS` lists the figures
as groups of ovals. `swung` runs one line through them with `on`, `between`
and `crossing`; `labour` measures how hard an S is. `wing` and `FEELERS`
finish the fly. `struck_line` joins all, and `turns` and `crossings` count it.
`curve` is a line through places with headings, by the rule of Hobby that
METAFONT uses, with `velocity` for its handles.

`minim`, `arched` and `ascender` build the black letter in `BLACK`. `broad`
writes it. `round_hand` and `formed` write from the tables `UPRIGHT` and
`ROUND`, `copied` is the scholar, and `lettered` refuses what a table does not
hold. `fits` and `centred` keep words in their room. `lead_work` rules,
`measure` writes the figures of the line from the line, and `Laid.write` puts
ink on the sheet.

The library gives `paths.crossings` to count, `Graphics` for the drawings of
the ink, `compositor.shader` for the sheet and the quill, `filters.blur` for
ink that soaks into the paper, and `motion.tween` for the hand. The ink is
kept in three drawings, which the shader `GATHERED` brings together and the
shader `SHEET` multiplies. The ovals, the nib, the letters and the ink are
written by hand.

### What an author changes, and what follows

- **An oval in `SWINGS`.** The line, its lead measures and every figure in the
  note are counted again. Clark's rule of crossings is not kept for you.
- **`REED`, `BROAD`, `TEXT`, `FINE`, `BLUNT`.** The slope of `BROAD` moves the
  dark sides of every oval. If it holds 40,000 the line takes three dips, and
  says so. A `TEXT` pen of 9.4 is too wide for its line, and is refused by
  name.
- **`VERSES`, `RULES`, `COPY`, `HEADING`.** The words. A letter that has no
  strokes, or words that have no room, are refused by name.
- **`HOURS`.** When each piece is written. Move neighbours together.

### How its making is shown

The sheet is written from the top to the bottom in 39 seconds, each pen at its
own pace, and dries as it goes. Then the pen goes through the whole line again
in the air, from 44 to 52 seconds. The sheet browns with age, and a new one is
laid. The lead lines and measures stay under the ink.

### What the library lacked

- A stroke of a nib whose ink varies along its length. `brush.nib` lays one
  paint.
- A curve through places that have headings. `shapes.curve` takes places
  alone.
- Ink that adds to ink already laid, within one line.
- Nothing checks the rules of crossing; 28 of the 114 crossings meet at less
  than 45 degrees.

# Engraving

## Engine turning

`sketches/engine_turning.py`: a certificate for "one line", with a sheet of
eighteen coupons, printed in green from a steel plate cut by a geometric
lathe.

### The tradition

Turning engines cut waving and crossing lines into ivory, wood and horn from
the 16th century, and into metal from the middle of the 18th. In a rose engine
the work turns against a shaped cam and rocks as it turns, while the tool
stands still. Early in the 19th century the engine was turned against forgery.
A geometric lathe draws, through wheels, figures that no hand can copy and
that only the same wheels can repeat. Asa Spencer worked such a lathe in
Philadelphia. Jacob Perkins, who is credited with the transfer roller and its
press, brought his methods to England about 1819, and the Penny Black of 1840
has an engine-turned ground.

C. W. Dickinson described the trade in *Popular Science Monthly* in March
1895. The tool is fixed, and the plate turns under it on a chuck that slides.
Trains of wheels set the ratio. A figure cut in soft steel is hardened and
rolled under great pressure into a soft roller, and the hardened roller
presses it into the plate. That turns it over: what was cut now stands up, and
prints white. Letters are cut by hand. The plate is inked, its face is wiped,
and damp paper is forced into the lines.

### Its rule

1. Give the plate two motions: a small circle, and a course that goes round
   while it waves. The line is their sum.
2. Choose the counts so that they have no common factor. The oval makes 1,633
   loops in 7 turns, or 233 and 2/7 to a turn. It comes back to its beginning
   only after the last turn. With a common factor it would close early and be
   cut twice over.
3. Find wheels for the ratio. Three pairs give it: 92 on 14, 72 on 12, 71 on
   12.
4. The small circle has a radius of 17. The course has a radius of 202 and
   waves by 23, 48 times in a turn. The line is 122 feet long at the scale of
   the sheet and 0.85 wide.
5. Stretch the ring into an oval in the chuck: `Chuck` adds 259 to the breadth
   and times the turn by the length of the ellipse, so that the loops stay
   evenly spaced.
6. Lay figures inside. Bands of waves are crossed by bands turned by half a
   wave. Straight rows stand 2.7 apart, with two waves on each.
7. Write in depth. The words ONE LINE in the heart are the same rows, cut
   wider inside the letters and thinner in their shade. No outline is drawn.
8. Cut each coupon at its own setting. Of eighteen figures no two are alike.
   One is fed inward in 34 turns with 38½ waves to a turn, and another in 30
   turns with 24 and 1/12. Because each turn is out of step with the last, the
   waves build a pattern: barley grains from the first, scales from the
   second.
9. Make the border of dies: eyes, crossings and pearls set along two strands,
   24 eyes along the sheet and 15 down it, 1,224 dies in five bands, with six
   knots at the meetings.
10. Case each figure. Leave a solid ground round it, scalloped to its edge,
    then a gap and a hairline.
11. Letter by hand: a shaded roman, small capitals, and a script that swells
    on the way down.
12. Print a tint of waved lines first, in the same green at about a tenth of
    its strength. Then print the plate, then the numbers in red.

### Its material, and the cause of each mark

- **White lines on dark.** The roller turned the cut over.
- **Everything on the steel is backward**, and comes right on the paper.
- **The groove flashes.** Two bright walls answer the lamp when the line runs
  across it. The face between is a mirror.
- **A curl of steel** runs ahead of the point, and breaks off now and then.
- **Tone is depth.** A deep line holds more ink. The middle of a broad cut is
  starved, where the wiping reached the ink.
- **The ink stands up, and the back of the sheet is embossed.** The paper was
  pressed into the plate, whose edge leaves a dent.
- **The tint misses the plate a little.** It was another printing.
- **The red numbers repeat their faults.** `NumberingBox` holds wheels, and
  each wheel sits a little off and a little turned, always by as much. The
  figures on them are clean.
- **Silk threads and a mark in the paper** show against the light.

### In the sketch

`Chuck` turns an angle into a place, round or oval. `coil` cuts loops on a
course, `band` cuts waves between two circles, `feed` runs a figure inward,
and `rows` cuts straight ones. `once` refuses counts with a common factor, and
`train` finds the wheels among `WHEELS` and `PINIONS`. A `Figure` is a set of
lines in a `Case`. `Figure.struck` answers it as the roller leaves it. `head`
and `corner_figure` are the large oval and the knots. `coupon_figures` holds
the eighteen settings, and refuses two that are alike. `heart_line` and
`lettered` write by depth.

`Graver` cuts by hand: `Graver.roman`, `Graver.script`, `Graver.raised` and
`Graver.line`. Letters are strokes in `ROMAN` and `SCRIPT`, and `quads` and
`swelling` give them breadth. `train_in_line`, `wheel` and `ruled` draw the
train itself in line. `lay_ground` prints the tint, and `signature` signs.

The library gives `Graphics` kept as pictures, `Graphics.instances` for the
dies, layers that add light, `Path.polygons`, gradients and
`compositor.shader`. The figures and the letters are written by hand, as is
`SURFACES`, the shader that is steel, ink and paper in turn. Green in the
drawing of a figure is the order of cutting and red is depth, so one picture
serves for cutting, inking and printing.

### What an author changes, and what follows

- **`LOOPS`, `TURNS`, `LOBES`.** With 605 loops the ring opens; the words, the
  length and the wheels on the sheet follow (66 on 14, 55 on 12, 48 on 12).
  1,631 loops in 7 turns are refused as a line gone over seven times. 1,637
  are refused because no wheel gives them. A change of `LOBES` changes the
  scallops of the case with it, one to a lobe; only their size, 24, stays.
- **`coupon_figures`.** The setting of any coupon. Two alike are refused,
  since the certificate says there are none.
- **`WHEELS` and `PINIONS`.** What the shop owns. Without the wheel of 71 the
  oval is refused.
- **`CUES`.** When each stage begins. Later ones do not move by themselves.
- **`INK` and `PAPER`**, in `SURFACES`.

### How its making is shown

A point cuts the oval in bright steel, with a curl before it. The plate is
laid down, a roller passes, and the letters are cut. Ink and a rag go over it,
the press comes down, and the sheet is turned over. It is numbered and signed
at 23 seconds. A red bead then follows the line. At 32 seconds a lamp behind
the sheet shows its mark and its silk, and at 37 the coupons are cut away. The
vignette on the certificate is the train of wheels that cut it.

### What the library lacked

- A curve summed from more than two turnings. `shapes.trochoid` is the case of
  one circle on another.
- A line whose breadth varies and whose corners stay sharp. `brush.ribbon`
  rounds them.
- Ruling wherever a rule says yes. `brush.hatch` rules the inside of a path.
- `Path.contains` for many points at once.
- The strokes of an installed typeface in the order a hand makes them.
- A surface for metal that is cut, inked and printed from.

## Colour circle in aquatint

`sketches/chevreul_circle.py`: the first of Chevreul's ten colour circles as
its printer pulls it, plate by plate, and the nine after it.

### The tradition

Michel-Eugène Chevreul, a chemist, directed the dyeing at the Gobelins in
Paris, and needed names for colours that a dyer and a weaver could agree on.
He divided a circle into 72 hues, twelve with names and five between each and
the next, gave every hue twenty tones from white to black, and made nine more
circles in which each hue is dulled by one more tenth of black. The circles
were published in colour in 1864, in a book on colours and their use in the
industrial arts, by J. B. Baillière et fils. The plates are signed by Digeon,
who engraved them, and Lamoureux, who printed them.

They are intaglio prints: the ink stands in places cut and bitten into steel,
and is drawn out by damp paper under a cylinder. Each is on a thin cream leaf
of India paper laid on a stouter and whiter sheet, and pressed on to it in the
printing. A flat tint in this work is aquatint: resin is dusted on the plate
and melted, acid bites round every grain, and the depth of the bite is the
depth of the tone.

### Its rule

1. Divide a circle in 72, beginning at its upright. ROUGE stands to the left
   of the foot, and the scale runs anticlockwise: ROUGE, five numbers, ROUGE
   ORANGÉ, five numbers, and so on round.
2. Give each hue a blade of five degrees less a strip of paper of even breadth,
   5.4. The strip has parallel sides, so it is the blade that narrows inward.
3. Letter a ring outside the blades with a cell to each, 0.05 of the radius
   deep, the heads of the letters toward the middle. The title stands in a
   round in the middle, its three long lines all of one width, 262.
4. Print the hues from three plates, yellow, red and blue. For each hue find
   how much of each ink takes from the paper the light which that hue lacks,
   and bite each plate that deep, to a tenth of a bite of which 20 are the
   deepest.
5. Print a fourth plate over them for the grey rims of the blades, the tints
   of the ring and the round, the lines and the letters.
6. For the next circle bite the three less, each time by one share of what the
   first has, 0.062, and give the blades 0.92 bites more of black. The tenth
   has 0.44 of the first one's inks and 8.3 bites of black.

### Its material, and the cause of each mark

- **The same fringe runs along the same side of every blade.** Each plate
  falls a little off its place, and all of its blades with it (`REGISTER`).
- **A hole at head and foot with rings of ink about it.** Two needles held the
  sheet to each plate in turn.
- **A tint is a net or a scatter of dots.** Ink lies where acid came between
  the grains (`aquatint`, `dotted`).
- **The strips between blades are not quite white.** The rag that wipes the
  plate leaves a film, and draws a little ink out of the bitten places.
- **The letters are a soft grey.** A broad line is wiped shallow.
- **No two capitals of the plain lines are of a height or a width.** They were
  drawn on the steel one by one (`drawn_by_hand`).
- **Specks of every ink** where the acid came through the ground, and none by
  a letter, where they were looked for.
- **A dotted frame that is set down twice on each side.** It was run with a
  toothed wheel along a ruler.
- **A dent and a broken line of ink round the whole**, from the filed edge of
  the plate.
- **A yellowed edge and brown spots.** The sheet has been damp.

### In the sketch

`bites` solves for the three inks from the colours in `SCALES`, and `DEPTHS`
holds what comes of it. `tints` draws the three plates as one drawing, a plate
to each of its colours. `lines` draws the fourth, what is cut in red and what
is bitten in green, from `limb`, `title`, `numbered`, `division`, `scale`,
`proofs` and `credits`. `drawn_out` spreads the ink of a plate. The shader
`PRESS` inks them, lays each where it falls, and multiplies the light of the
paper by what every ink leaves of it. `at_press` says which circle is on the
press and how far down each plate has come.

What the plates do not say is the sketch's own account: that there were four
and in this order, how often each was bitten, the four proofs in the corners,
the scale of bites and the divisions.

### What an author changes, and what follows

- **`SCALES`.** The names and their colours. The bites, the proofs and the
  words beside them follow. A colour these inks cannot make on this paper comes
  out as near as they can.
- **`INKS`.** What each ink takes of red, green and blue light. All 72 are
  worked out anew.
- **`REGISTER`.** At 0 there are no fringes and the rings of ink are one.
- **`DULLED`.** How the later circles go: how much of their inks they lose and
  how much black they gain.
- **`GAP`.** The strip of paper between two blades.
- **`PASS`, `STAND`, `FIRST`.** The seconds of the press.

### How its making is shown

The corners show what each plate prints alone, with its bites, and the scale
at the foot every depth from bare paper to 20. Four small circles at the head
show the division by 3, 6, 12 and 72, with the pricks of the compass. In time,
the leaf goes under the cylinder four times, yellow, red, blue and black, and
each ink dries. The sheet stands, a clean one slides over it, and the next
circle is printed.

### What the library lacked

- A blur of a drawing that does not change, kept between frames. `drawn_out`
  draws it once into a drawing of its own.
- A line of text set to a stated width by its spacing.
- A fraction with one number over the other, in a line of text.
- A noise and a number by chance that a program of the sketch can call.

# Instrument and diagram

## English astrolabe

`sketches/chaucer_astrolabe.py`: a brass astrolabe for the latitude of Oxford,
lying on two leaves of a vellum book that explains it, set to the moment
Chaucer works in his treatise.

### The tradition

An astrolabe is the sky made flat in brass: a plate for one latitude, a
pierced net of stars that turns over it, a rule, and a rim of hours. The
British Museum has an English one dated 1326 (1909,0617.1), 132 millimetres
across, the oldest dated one from Christian Europe. Its net is held by a fork
like a Y, and the star Sirius is a dog's head. Older dated ones were made in
al-Andalus: National Museums Scotland has one that Muhammad ibn al-Saffar made
in Cordoba in the year 417 of the Hijra, 1026 to 1027. Two more English ones
of about 1370 are in the History of Science Museum in Oxford (47869 and
49359). In this English family Capricorn is often a dragon or a serpent.

Geoffrey Chaucer wrote *A Treatise on the Astrolabe* in 1391. The numbers here
are his: an obliquity of 23° 50′, circles of altitude "by two and two", 24
azimuths, 23 letters and a cross round the rim for the hours, twilight at 18
degrees under the horizon, Oxford at 51° 50′.

An instrument was made of latten, a brass. One of about 1350 in the Whipple
Museum in Cambridge has a rim that was cast and riveted on. The net is
pierced, and the lines are cut with a graver. The book was pricked, ruled in
lead, written with a quill in iron-gall ink on scraped skin, and its initial
flourished with a fine pen in red and blue.

### Its rule

All of it is one projection. Stand at the south pole of the sky and draw what
you see on the plane of the equator. Every circle of the sky is then a circle
or a straight line on the plate.

1. Draw the Tropic of Capricorn with radius *R*, here 452. It is the edge of
   the plate.
2. The equator has radius *R* tan((90° - 23° 50′) / 2) = 0.6515*R*, and the
   Tropic of Cancer 0.4244*R*. A star of declination *d* stands at the
   equator's radius times tan((90° - *d*) / 2) (`seen`).
3. For latitude *L*, the circle of altitude *h* has its middle up the meridian
   at *E* cos *L* / (sin *L* + sin *h*) and the radius *E* cos *h* / (sin *L*
   + sin *h*), where *E* is the equator's radius (`almucantar`). At *h* = 0 it
   is the horizon. Draw one every 2 degrees, 0.95 wide, and make those at the
   tens of degrees 1.8 wide and the horizon 2.
4. An azimuth *a*, counted from due east or west and not from north, has its
   middle *E* tan *L* below and *E* tan *a* / cos *L* aside, with radius *E* /
   (cos *L* cos *a*) (`azimuth`). Draw one every 15 degrees and stop at an
   altitude of 76, or the lines clog.
5. For the unequal hours, part each of the three circles below the horizon
   into twelve, and draw a circle through each set of three places
   (`unequal_hour`).
6. Divide the rim into 360 degrees, number each fifth, and letter each
   fifteenth with a letter of Chaucer's.
7. The zodiac is a circle that touches both tropics: radius 0.712*R*, its
   middle 0.288*R* off the pin. Its degrees are uneven. Lay each from its own
   place in the sky.
8. Place twelve stars by right ascension and declination. Give each a pointer,
   but where a star falls on the zodiac, as Alnath does, cut it in the zodiac
   itself. Join all with as little brass as will hold: a ring, two arms,
   braces and a stem.
9. Pierce the net. Where one part springs from another, round the inner corner
   as a saw leaves it: move the outline out by 7 and in again.
10. Turn the net until the sun's degree stands at its measured altitude. For
    12 March, sun 25½ degrees up, the rule points to the letter X, which is
    just before nine.
11. For the leaf, rule 39 lines 36 apart in a double frame, write at a slope
    of 42 degrees, and dip every 6 to 12 words.
12. For the flourish, run thin stems down the margin, loop along them, larger
    toward the middle of a run and then smaller, change from red to blue
    between runs, and lift for three beads.

### Its material, and the cause of each mark

- **Cuts are bright on one side and dark on the other**, and dirt fills them.
  A graver leaves a groove with two walls, and thumbs polish what stands
  between.
- **The parts differ in colour.** Each is its own alloy in `LATTEN`.
- **Beasts are raised.** They were chased from behind before they were cut.
- **Shadows part the layers.** Rim, net, rule and pin stand at their own
  heights.
- **The skin has pores on one page only.** The hair side keeps its follicles,
  in threes, and is yellower.
- **The other side of the leaf shows through**, soft and reversed
  (`other_side`).
- **Ink is black where the pen was full and brown where it was not**, and
  darker at the edge of a stroke.
- **A stain ends in a dark shore.** Damp carries what it loosens and leaves it
  where it dries.

### In the sketch

`seen`, `of_zodiac`, `on_rete`, `altitude`, `almucantar`, `azimuth` and
`unequal_hour` are the projection. `engrave`, `ladder`, `circle`, `prick` and
`letter` are the graver. Its weight is `LINE`, 1.35, unless a circle or a
beast is given its own. `limb_cuts`, `plate_cuts`, `rete_cuts` and
`label_cuts` draw each part. `pierced` unites the net from `strip`, `curve`,
`flame` and `placed_beasts`. `cast` turns a part into the drawings its metal
needs, `latten` lights it, and `instrument` stacks the parts.

For the book, `written` inks words and dips the pen, `hairline` grows a stroke
by its heading, `flourishes` and `penwork` make and write the margin, and
`spray` and `initial` make the letter. `ruling`, `skin`, `scraped` and
`other_side` are the vellum. The writing, on brass and skin alike, is a font
that the sketch's own `cut_hand.py` cuts with a nib: `glyph` builds a letter
of strokes, and `inked` sweeps the nib along each. `WEIGHTS` cuts it three
times, for the pen, the graver and the lead.

The library gives `shapes.sector` and `shapes.ticks`, `Graphics.text_on_path`,
`paths.union` and `paths.offset`, layers, page text and `compositor.shader`.
The projection, the net, the hand and the metal are written by the sketch.

### What an author changes, and what follows

- **`LATITUDE`.** Every circle of the plate follows, at 30 degrees or at 60.
  The words on the leaf that name Oxford do not. At 65 degrees and more the
  sketch stops with an error, because the sun does not rise there to the
  height that is asked for. It stops too at 0, at 18, and at southern
  latitudes such as -34, because one of the circles has become a straight
  line.
- **`ALTITUDE` and `SUN`.** The moment: the net and the rule turn to it.
- **`STARS`**, from `sky.json`. The place, the pointer and the name of each.
- **`LATTEN`.** The alloy of each part.
- **`REST` and `DAY`.** How long it stands at Chaucer's moment, and how long
  one turn of the sky takes.

### How its making is shown

The instrument stands for 5 seconds at the moment of the treatise and then
turns through one day in 26, over and over. The flourishes are written once,
in the first 1.8 of those seconds, each stroke as far as the pen has come. The
making of the brass is shown only by its marks: grooves, chased beasts, rubbed
letters, and the hairlines of the abrasive.

### What the library lacked

- Part of a path by its share of the whole, for a pen that is still writing. A
  dash as long as the share stands in.
- Marks set at even steps along a line. `arrange.along` places things, not
  strokes across a path.
- Height and light for a flat drawing.
- `Graphics.text_on_path` fills and does not stroke.

## Armillary sphere

`sketches/armillary.py` sets a brass sphere on a table beside a printed
dragon. The same two directions can be found on the paper and in the air.

### The tradition

An armillary sphere gives the circles of the sky thickness enough to take
a scale. On Girolamo della Volpaia's sphere of 1564 the observer could
set the polar axis for the place of observation. Pierced arms carried the
horizon. The maker put rock crystal at the centre for the Earth.

A sphere of 1602 at Greenwich has a small wooden Earth. Four arms rise
from a turned stand to a horizon marked with eight winds. Inside the
primary sphere are two more sets of rings, one carrying the Sun and the
other the Moon.

Peter Apian gave the same problem to a paper instrument. The head and
tail of his dragon indicate the two nodes of the Moon, the directions in
which its orbit crosses the plane of the Sun's apparent path.

### Its rule

1. Put the centre of the Earth in the plane of the horizon. Stand a
   meridian upright through north and south. In it set a pin pointing
   north, here 48° above the horizontal.
2. Turn an equator of radius 1.62 about the pin. Give it 24 equal parts.
   A parallel at latitude *a* on the same sphere has radius 1.62 cos *a*
   and stands 1.62 sin *a* along the pin from the centre. Make two such
   rings at the tropics, here 23.44° north and south.
3. Incline the zodiac to the equator by that same angle. Its middle line
   touches the two tropics in direction. Divide it into twelve signs of
   30° each. The extra radius of the band lets it pass over the other
   rings.
4. Set a smaller circle in that plane and another inclined by 5.15° to
   it. Run a straightedge through the centre along the line common to
   their planes. Its ends point at the nodes even though the rings
   themselves are of different radii.

### The sketch

`frame` stands the horizon over a turned foot on four copies of one
pierced and bevelled profile. `inscription` draws each scale straight
on a strip, then `hoop` wraps it round the metal as colour and relief.
`cage` turns the parallels and zodiac together. The globe stays on the
fixed pin. Its painted coasts come from the Natural Earth land polygons
at 1:110 million. `sheet` lays a scan of a dragon volvelle from Peter
Apian's *Astronomicum Caesareum* on a gently curled leaf.

The combination of instruments, the woodwork and the stones are the
sketch's own. `carriers` puts a red stone at the ascending node and a
green one opposite. Press N to stop the silver bead at the next crossing.
The model holds the nodes fixed in the zodiac and advances the two beads
uniformly, one turn in 365.25 and 27.32 days respectively. The opening
positions are chosen for the view. The model shows how to find a node
and leaves the prediction of eclipse dates to other instruments.

## Planetary week

`sketches/spell_sphere.py` sets the week out twice, once as a plate laid
on a stone table and once as a spell suspended above it. The reckoning
of the days is historical. The floating instrument is an invention.

### Its rule

In one ancient account of the planetary week the seven bodies take the
hours in turn. Write Saturn, Jupiter, Mars, Sun, Venus, Mercury and Moon
clockwise at equal intervals round a circle. Beginning with Saturn,
advance one place an hour. In 24 hours go round three times and three
places further. The first hour of the next day belongs to the Sun.

Join the rulers of the first hours in turn. From Saturn go to the Sun,
the Moon, Mars, Mercury, Jupiter, Venus and back to Saturn. The seven
lines make a star. There are 168 hours round the whole plate. The outer
ring of the sphere divides each of them in two.

### The sketch

`engraving` draws the seven characters and their chords on the plate.
`star` lifts the first chord out of the plane by one sine wave along its
length. It turns the same wire six more times about the centre. The
ends stop at the rims of the medallions. `trace` follows the wire by
distance along the curve while `echoes` lights the corresponding chord
on the table.

`vault` puts seven pointed arches on the far hemisphere. The ring of
names, the hour scale and the medallions turn on separate axes. Once
each week they stand in one plane. Looking squarely at that plane, the
eye sees each arch between two points of the star and the whole depth
of each wire as a straight line. Press S to hold this view and drag
sideways to see where the curves go.

## The divine monochord

`sketches/fludd_monochord.py`: a plate from Robert Fludd's book, with one
string that sounds, facing a leaf that explains it.

The left page is a scan of the engraving, printed again as ink on paper. Only
its string has been moved. The right page is constructed, and the rule below
is the rule of that page.

### The tradition

Robert Fludd (1574 to 1637) was an English physician. His *Utriusque Cosmi
Historia* was printed at Oppenheim from 1617, published by Johann Theodor de
Bry and printed by Hieronymus Galler. On page 90 of the first volume a single
string is strung from the earth to the highest heaven, and a hand from a cloud
turns its peg.

Such a book went through two presses. Its words are type, printed from raised
metal on the common press. Its pictures are copper, cut with a burin. The
rolling press squeezes damp paper into the lines, and the edge of the plate
leaves a dent in the sheet.

### Its rule

1. Draw a string. Stop it so that 8/9 of it sounds, and it gives a tone
   higher. Stop it at 243/256, and it gives a semitone.
2. Take fourteen steps from the open string: tone, tone, semitone, tone, tone,
   tone, semitone, semitone, then five tones and a semitone. Their products
   are 1, 8/9, 64/81, 3/4, 2/3, 16/27, 128/243, 1/2, 243/512, 27/64, 3/8, 1/3,
   8/27, 64/243 and 1/4: two octaves (`sounding`).
3. Mark each stop at its share of the string, here 379 long, and letter them
   Γ, A to G, a to g, and gg at the top.
4. Rule a table beside it, 15 lines evenly 27.1 apart, and join each mark to
   its line by a bent leader, because the marks crowd toward the bridge.
5. Hang the worlds on it: the elemental from Γ to C, the ethereal from C to d,
   the empyrean from d to gg. Rule their borders whole and all other lines
   dotted.
6. For an interval, set two circles on one middle, of 76 and 107, and stretch
   a string across the inner one. Draw the part that sounds in red, with a bow
   30 high over it. Write the name of the proportion round the top of the
   inner circle, and how many parts sound round the foot of the outer one.
   Shade the lower half by a crescent of hatching: hatch the half disc, and
   clear from it another of 0.93 its size, moved by 5 and 3.
7. For the overtones, draw the string at rest and in its two extreme places,
   in one, two and three parts.
8. For the dying of a note, draw 58 slanting lines whose spacing gives each
   the same area under a falling curve.

The overtones and the dying curve are later acoustics, and are not in Fludd.

### Its material, and the cause of each mark

- **Engraved lines are thick in the middle and sharp at the ends**
  (`engrave`). The burin enters, goes deep, and comes out.
- **Shade is parallel lines.** Copper prints a line or nothing.
- **A dent runs round the figures, with a faint grey inside.** That is the
  plate, and the film of ink that wiping left.
- **Type bites and copper stands up.** `LETTERPRESS` spreads the edges
  unevenly, and thins and mottles the ink. It lies over the whole right leaf,
  engraved lines and words alike, so it does not tell the two presses apart.
- **Red lies exactly in place.** On a press it is a second inking. The sketch
  draws it together with the black, and shows no slip between them.
- **Close ribs and wide chains**, 6 and 158 apart, are the mould the paper was
  made in.

### In the sketch

`STEPS`, `LETTERS`, `REGIONS` and `WORLDS` are the scale, and `sounding`
answers its lengths. `draw_scale` draws the neck, the marks and the table with
`bridge`, `brace` and `dotted`. `draw_interval` draws a ring from `INTERVALS`.
`wave`, `draw_rest`, `draw_quiet` and `draw_second` draw the string in motion.
`lay_sheet`, `passage`, `draw_initial` and `flowers` compose the page, and
`old` puts in the long *s*. `draw_cord` within `fludd_monochord` moves the
string of the plate, as `swing` beside it says.

The library gives `brush.ribbon` under `engrave`, `brush.hatch` for shade,
`Graphics.text_on_path` for the lettering round a ring, page text that runs
round an initial, `motion.decay` and `compositor.shader`. Written by hand are
the scale and its table, dotted lines, the crescent, and the shaders `PRESS`,
`PAPER` and `LETTERPRESS`.

### What an author changes, and what follows

- **`STEPS`.** Another order of tones and semitones moves every stop, leader
  and line of the table. A shorter scale needs `WORLDS` changed with it, since
  they name its notes.
- **`INTERVALS`.** The rings. The words of a ratio and its fraction are both
  written, so change both.
- **`EVERY`.** Seconds between plucks, in whole numbers. **`FADE`** is the
  time in which a note falls to about a third, and must be below 11.
- **`PITCH` and `SWING`.** How fast and how far the string goes. Above about
  20 it leaves the strip that was cleared for it.

### How its making is shown

It is not shown in time. The right leaf is a worked page: the stops, their
leaders and their names are the construction. The string is plucked every 12
seconds, in one part, then two, then three, and the cord on the plate turns
red as loud as it sounds. On the leaf the figure that is sounding is red for
its whole 12 seconds, and swings less and less.

### What the library lacked

- A hatch that follows a curve.
- Text round the inside of a curve that spaces itself. The sketch opens it by
  hand.
- A shader input at its own size.
- A noise that shaders share.

## Polar area diagram

`sketches/nightingale_coxcomb.py`: Florence Nightingale's diagram of the
deaths of the army in the East, two wheels of twelve months, drawn from the
figures.

### The tradition

Florence Nightingale's "Diagram of the Causes of Mortality in the Army in the
East" is a folded plate in her *Notes on Matters Affecting the Health,
Efficiency, and Hospital Administration of the British Army*, printed by
Harrison and Sons in 1858. It appeared again in Harriet Martineau's *England
and Her Soldiers* in 1859. William Farr advised her on the figures. Circular
diagrams of this kind were older: André-Michel Guerry had used one in 1829,
and Léon Lalanne drew one of the winds. She called the parts wedges. The name
coxcomb was attached to the diagram later.

The copies are lithographs. Lithography, which Alois Senefelder found in 1796,
draws in grease on a flat grained stone. The wet stone refuses ink and the
grease takes it, and each colour needs a stone of its own.

### Its rule

1. For each month take the deaths from each cause, times twelve, times a
   thousand, over the strength of the army. That is a yearly rate to a
   thousand men.
2. Give each month a sector of 30 degrees. July begins at the top and the year
   runs clockwise.
3. Measure each cause from the middle: radius = 17 × √rate. A wedge of twice
   the area is then twice the deaths. January 1855 gives 1,022.8 from disease,
   and reaches 544.
4. Draw the three causes over one another from the same middle, the largest
   first.
5. Use the same measure for both wheels. The first year stands on the right,
   the second and smaller on the left.
6. Letter each month outside its own wedge, 26 beyond the rim on the large
   wheel and 11 on the small, and never nearer the middle than 172 and 160.
7. Join the last month of the first year to the first of the second by a
   dashed line, 7 long and 5 apart.
8. Write below how it is to be read: each area is measured from the common
   centre, and the coloured lines are followed to compare them.

### Its material, and the cause of each mark

- **The tints are grain, not flat colour.** Crayon touches only the tops of
  the stone (`stone`).
- **Outlines stand beside their tints** by 0.9 and 0.6 (`REGISTRATION`): they
  are another stone.
- **A tint is darker at its edge**, where ink gathers.
- **A pale mirrored copy lies over each half.** The sheet was folded while the
  ink was fresh.
- **Faint words in reverse** come through from the other side of the paper.
- **A fold down the middle, brown spots, a tooth.** It was bound in a book.

The brass needle that turns over the sheet is the sketch's own, and was never
on the print.

### In the sketch

`read_months` reads `deaths.csv`. `reach` is the whole rule: the root of a
rate, times `RADIUS`. `wedge` answers a month's sector, or its arc alone when
words are to run on it, and `rim` its outer edge. `Diagram` holds one wheel,
and `FIRST` and `SECOND` are the two. `draw_wedges`, `draw_letters`,
`draw_notes`, `draw_leader` and `draw_needle` draw. `stone` makes a tint of
`fills.turbulence`, and `paper`, `heading` and `centred` compose the sheet.

The library carries most of this one: `shapes.sector`, `shapes.ticks`,
`Graphics.text_on_path`, `Path.point_at_length`, `fills.turbulence`, layers,
page text with a stylesheet, `motion.tween`, and `glyphs.enter` for the title.
What is written by hand is the measure and the dashed line.

### What an author changes, and what follows

- **`deaths.csv`.** Another set of rates. The wedges, their order and the
  places of the letters follow.
- **`RADIUS`.** The size of all wedges on both wheels. Names that stand at
  their smallest distance stay.
- **`STONES`.** The paper, the grain and the outline of each cause.
- **`FIRST` and `SECOND`.** Where a wheel stands, how it is lettered, when it
  is drawn.
- **`REGISTRATION`.** How badly the two stones fit.

### How its making is shown

The title is set. The months of the large wheel open one after another out of
the middle, the largest cause first, then its letters. The small wheel
follows, then the dashed line and the written note. A brass needle goes once
round each wheel and rings each month it passes. From 13.6 seconds the sheet
lies still.

### What the library lacked

- A pen that draws part of a path, for a dashed line that grows.
- `Graphics.text_on_path` fills and does not stroke.
- A word for the reversed other side of a sheet. The sketch draws the plate
  again in a mirrored canvas.

## Flow map

`sketches/minard_1869.py`: Minard's map of the Russian campaign of 1812, drawn
day by day as a lithograph from two stones.

### The tradition

Charles-Joseph Minard, a French engineer of bridges and roads, drew maps for
some twenty-five years on which goods or people are bands as wide as their
number. The last of them, of 1869, is one sheet with two: the army of Hannibal
on its way to Italy, and the French army that went into Russia in 1812. The
printers are Régnier and Dourdet. The second is what the sketch draws. It
shows in one figure the size of the army, its place, the way it went, the days
of the retreat and the cold.

It is a lithograph from two stones, one for black and one for the red of the
advance. Earlier maps of his have lines round their colours, put on by hand.
This has none.

### Its rule

1. Place each station by longitude and latitude. The stations are few, and the
   courses between them straight.
2. Make the band as wide as the men: one millimetre to ten thousand, on both
   sides of its course. 422,000 at the Niemen is 42 millimetres. A millimetre
   is 4.2 units of the picture.
3. Change the width at a station and never between, so that a loss is a square
   step.
4. Where two lengths meet at an angle, cut both on the line that halves it.
5. Red is those who go in, black those who come out. The black lies over the
   red, except where a column that was out on its own comes back past it, where
   the red is left whole.
6. Write the men across the band and off its edge, or within it where there is
   no room.
7. Under the map draw the cold against the same longitudes, in degrees
   Réaumur, and drop a line from the band to each reading on its day. The
   graph goes from right to left, as the army did.
8. Rule one frame, and a double line between map and graph.

### Its material, and the cause of each mark

- **The red is one flat tint with no outline**, a hair out of place. It is a
  stone of its own.
- **Black has a nibbled edge and specks.** Greasy ink on a grained stone takes
  a little more or less than it was given.
- **A ruled line skips now and then**, where the pen left the stone.
- **The letters are of four hands by one man**: ronde for the title and the
  legend, small italic for the places, upright figures for the men, bold for
  the readings.
- **Ronde is upright and round, heavy down and fine up.** The pen is broad, is
  held at one slope and is pressed as it comes down. A t at the end of a word
  is swung out along the line.
- **No word is twice alike.** It was written each time.
- **The paper is grey-beige, worn at its margin and spotted.**

### In the sketch

The figures are Minard's, in four tables in `minard_1869/`. `place` puts a
longitude and latitude on the sheet, and `cold` a reading on the graph. `Zone`
is one column of the army: `Zone.leg` answers a length of its band with both
ends cut, `Zone.until` all of it as far as a day, `Zone.axis` its middle line.
Within `minard_1869`, `set_out` rules the pencil ahead, `lay` the colours,
`ink` the words and `thermometer` the graph.

The ronde is `RONDE`, a way of the pen for each letter. `stroke` makes a curve
of it, `swept` moves the nib along it, `penned` writes a word by a chance of
its place on the sheet, and `ronde` sets a line. The shader `PRINT` tells
apart what is ruled, filled and written, and prints each as the stone would.

The dates of the advance are the campaign's own, as Minard gives none. The
pencil, the wandering of the rivers, the centigrade figures, the folds, the
date and count in the corner, the table and the enlarged crossing of the
Berezina are the sketch's own, worked out from the same numbers.

### What an author changes, and what follows

- **`minard_1869/march.csv`.** The men and the days. The band, the count, the
  table and the numbers follow. A name or a number that then stands in another
  is moved by hand, in `cities.csv` or `MOVED`.
- **`MILLIMETRE`.** How wide a man is, and with him the rule of widths.
- **`CAMPAIGN`, `PENCIL`.** Which day it is at each second, for the ink and for
  the pencil.
- **`NIB`, `HELD`, `UPRIGHT`.** The pen of the ronde: how broad it is, at what
  slope it is held and how far the letters lean. A wider nib makes the page
  black.
- **`ROUGE`, `NOIR`.** The two inks, by what they take of the light.

### How its making is shown

A pencil runs ahead from station to station, marks the width of the men across
each, and rules the edges. The red follows it east from the Niemen, day by
day, and waits at Moscow. The black comes back, thinner at every step, and its
readings drop on their days. As a band dries its pencil is rubbed out to a
trace. The army of the real sheet does not move; the order is that of the
campaign and not of the lithographer, who drew one stone whole and then the
other.

### What the library lacked

- A ribbon with mitred corners whose width steps. `brush.ribbon` swells from
  one width to the next.
- A band drawn as far as a distance along it, cut off square.
- A brush with a nib held at one angle that answers an outline.
- Raised letters within a line of `Graphics.text`.
- Labels that find a place clear of what is there and of each other.

## Washed section in perspective

`sketches/borges_library.py`: the endless library of a tale by Jorge Luis
Borges as an architect's section, with the notebook of a man who walks in it.
What the sketch is made of is in the folder of the same name beside it.

### The tradition

A section shows a building as if one plane had opened it. In French drawings
of fortresses of the late seventeenth century the masonry that the plane goes
through is washed red, and that red stayed the sign of cut masonry until the
end of the nineteenth. A section in perspective keeps the plane and draws what
stands behind it as an eye would see it. A plate of 1711, engraved by Gérard
Scotin after Ferdinand Delamonce, shows the royal church of the Invalides so.
Paul Rudolph made the kind popular again in the 1960s.

In those the plane lies in the sheet and there is one point for all that goes
away from it. Here the eye is turned along the plane and looks down, so that
the plane itself runs away. That is the sketch's own.

### Its rule

1. Choose the plane of the cut and an eye before it. Here the eye stands 4.30
   metres off, turned 48 degrees along the row of rooms and 40 degrees down.
2. All that is level and along the row runs to V1, all that is upright to V2.
   A row and a well that never end come to those points and no nearer, so the
   whole of the plane lies on one side of the line between them.
3. Level with the eye a floor is only a line. Put the eye there, and the
   building needs no roof.
4. Work the size of all things from the smallest. A leaf is 0.2 millimetres
   and a book 410 pages, so a volume is thick, a shelf of 32 is long, a wall
   of five shelves is high, and six walls make the room.
5. Draw what is farther first and let what is nearer cover it.
6. Rule three weights of line by cause: what the plane goes through, where a
   form ends against depth, and what lies within a form.
7. Work out the light. Two lamps give each place of a wall so many lux, less
   with the square of the distance and with the slant. Lay a coat wherever
   less falls than 5.3, than 4, than 2.6 and so on; the edge of each is a line
   of equal light.
8. Lay one coat more for every floor down. It is a sign for depth, and no
   light that fails.
9. Try each coat on the edge of the sheet first: seven for the light, with the
   lux each is for, and apart from them three for the depth.
10. Let rooms go on only through opposite sides. Sides that touch bring whoever
   crosses them back after three rooms, sides with one wall between after six;
   the sheet has a small figure of each, walked out by the program.

### Its material, and the cause of each mark

- **Lead.** The two points, the level of the eye, the edges of the floors
  drawn on past the building. It catches on what stands up in the paper and
  stays under the ink.
- **Ink.** Lines stop at the left where the pen was lifted, no two at one
  place, and lower down each floor is left off along an upright of its own. One
  line is ruled from V1 to V2, and against it the wash dries dark.
- **Wash.** Each coat takes a share of the light that the ones before it left,
  settles in the hollows of the paper and is darker at the edge where it
  dried. Where a floor was begun the brush was nearly dry and leaves streaks.
- **Bare paper.** The lamps, the pools under them, the backs of the books, and
  a rim about each person.
- **Thin yellow.** One coat round each lamp, begun at the globe and drawn out
  with water until nothing is left of it.
- **Carmine.** Thin over the floors that are cut, with the ends of the joists
  crossed as sawn timber is.
- **Blue and red.** One man, and the way he has walked.

### In the sketch

| Step | In the sketch | In the library |
| --- | --- | --- |
| The eye and its two points | `View` | `numpy` |
| Sizes from a leaf | `Library` | |
| Coats as lines of equal light | `rings_over`, `Library.coated` | `paths.intersect`, `Path.polygons` |
| What is seen and what is covered | `Mason`, `Board.lay`, `Library.reached` | `Graphics.path`, `Graphics.lines` |
| People | `body`, `clipped`, `draw` | `Path.polygons` |
| Paper, coats, ink and lead | `SHOWN` | `sigil.compositor.shader` |
| Text of a book from its place, and back | `text_of`, `address_of` | |
| Letters | `lettered`, `Hand` | `Path` |

The building is drawn once. The pigments, the coats, the lines and the way are
four drawings whose colours are measures, and the shader makes the sheet of
them at any moment of its making. The man is a small drawing over those four.

### What an author changes, and what follows

- **`LEAF`, `PAGE`.** The library grows or shrinks as a whole. It refuses a
  size at which nobody could stand in a room, or at which the plane would miss
  the wells.
- **`LUMENS`.** Where each coat ends.
- **`AWAY`, `YAW`, `DIP`.** The two points move, and with them the edge of the
  building, the plan's lines of sight and the levels at the left.
- **`SOUGHT`, `START`, `PLACE`.** Which book is opened in each room, and the
  page that is copied. A letter that the library does not have is refused.

### How its making is shown

The lead is ruled. The ink comes from the near end of the cut toward the
points. Seven coats of light follow, then the coats of depth, a floor at a
time, then the carmine and the letters, and at last the man. He copies the
page, finds his word, and walks on to the next room; one volume is let fall
down a well as he comes, and falls as a book would, with the air against it.
After three rooms the sheet is taken away and the next is begun.

### What the library lacked

- A drawing of a solid as lines and areas. `sigil.world` answers pixels, and
  has no word for the edges of a thing or for which of them are hidden.
- The lines on which a field of numbers has one value, as paths.
- A line whose weight changes along it.
- A drawing of very many edges that keeps its fineness. Beyond a number of
  them every second column of pixels is shown twice, so the sketch divides the
  building into several drawings by distance.

## Iron book stack and lead line

`sketches/borges_well.py`: the endless library of a tale by Jorge Luis Borges,
looked at from the rail straight down its well. The building is the one of
`borges_library.py` and is taken from there. What the sketch is made of is in
the folder of the same name beside it.

### The tradition

From the middle of the nineteenth century libraries kept their books in stacks
of cast iron, floor over floor, with openings that let light down. Henri
Labrouste's stacks for the imperial library in Paris, finished in 1868, have
floors of iron grating. The Peabody library in Baltimore, opened in 1878, has
five tiers of cast balconies round one open hall. Iron suits it because a
pattern is made once and cast as often as there are floors.

A lead line measures a depth of water by hand. Its marks are told by touch and
by colour: strips of leather at two and at three fathoms, white rag at five and
fifteen, red at seven and seventeen, leather again at ten, blue at thirteen.

A hexagonal well, a storey of 2.195 metres, letters cast in the edge and a lead
line used in a building are the sketch's own.

### Its rule

1. Lay the sheet level. Each floor is then parallel to it and is drawn in its
   true shape: what is B wide and D below the eye is `FOCAL` x B / D wide.
2. The floors lie a storey apart and the eye 1.55 metres over the first, so
   the rings are to each other as 1 over n + 0.71. All of them, without end,
   go into one point, straight under the eye.
3. Put the eye out over the well, 0.58 metres from its axis. Every ring then
   sits off the middle of the one before, and one wall of each floor is seen
   where the opposite one is hidden.
4. Hang the lamps over the well. Over the boards each floor would hide the
   lamps of the next.
5. Light comes up as the inverse square of how far it is, and in every metre
   dust keeps back a share of what is left. The first floor down gives most of
   all the light that an endless number of them sends up.
6. A glass is so much brighter than what it lights that it stays white long
   after its floor has gone dark, so the lamps make two rows down to the point.
7. What falls is held back by air as the square of its speed, and has a speed
   that it never passes. There is no floor that it comes to.
8. Follow every point of what falls, as it turns, past the iron, the lamps, the
   line and the eye. If one comes within a centimetre, the way is refused.

### Its material, and the cause of each mark

- **Green.** Oil paint against rust, laid on by hand. Where it has chipped,
  red lead or rust shows.
- **Bright iron.** The top of the rail and what is cast to stand up of the
  edge, where hands and sleeves lie. The title is read because it is bare.
- **Rust.** It starts at a rivet, along a seam or at the foot of a plate, where
  water stands, and runs down from there. The middle of a plate is sound.
- **Lozenges.** On the plates where nothing is written, so that a foot does
  not slip.
- **Pale track.** The boards are worn where all feet go, between rail and
  shelves, and dark at the foot of the shelves, where no broom reaches. What is
  painted on them goes with the track: the grain stands through it there, and
  where two boards meet it is gone.
- **Glow about a lamp.** Dust, which sends on the light that comes to it.
- **Glass.** Brightest round the mantle and amber at the rim, where the look
  goes through more of it, with soot at the crown on the side the smoke takes.
- **Blue-green in the dark.** In little light an eye sees by its rods, which
  tell no colours and are most awake to that one.
- **Red.** The line that measures, and what is ruled before the building
  stands.
- **Linen.** One of the dead, sewn in along one side and tied with cord at
  seven places. Pleats run to each tie and thin out between them, and at the
  crown and the feet the cloth is gathered and tied off.
- **Leaves.** Each is two pages of the volume, as the numbering has them. Wind
  bends a leaf more the farther it is from the fold, and paper lets some of the
  light through to its other side.

### In the sketch

| Step | In the sketch | In the library |
| --- | --- | --- |
| The eye and its one rule | `Sight` | `sigil.world.camera` |
| Light through dust | `Sight.clear`, `Sight.sent_up`, `light` | `point_light` |
| Falling through air | `Fall` | |
| One floor, many times | `on_floors` | `sigil.world.instances` |
| Cast letters and bolts | `kerb`, `cast` | `material(relief=...)` |
| Books, shelves | `volumes`, `backs`, `cases` | `Mesh.triangles` |
| Eyes in little light | `SEEING` | `sigil.compositor.shader` |
| The line and its marks | `sounding`, `RAGS`, `CARDS` | |
| The loose card | `sliding` | `computed`, a texture that is drawn anew |
| A way that touches nothing | `Way.checked` | |
| Pleats, hem and cords | `lies`, `linen`, `around_all`, `rope` | `Mesh.triangles`, `material(relief=...)` |
| Leaves in the wind | `open_volume`, `printed` | `material(diffuse_transmission=...)` |
| Soft shadows of a globe | `light` | `point_light(radius=...)` |

### What an author changes, and what follows

- **`EYE_UP`, `LEAN`, `FOCAL`, `NADIR`.** The rings, the table and what is
  painted on the boards follow. It refuses a `LEAN` that is not over the well.
- **`DUST`.** At 0 the light is lost by distance alone. At twice as much the
  lamps are gone within half as many floors.
- **`LEAF`, `PAGE`.** The building grows or shrinks as in the section.
- **`SOUGHT`, `ROOM`, `PLACE`.** Another book falls, open where most of the
  word stands.
- **`CAST`, `LYING`.** Who stands at the rails, and what lies on the boards.

### How its making is shown

The rings are ruled in red from the corners of the well to the point under the
eye. The floors stand up on them from the top, the iron first, then shelves,
books and lamps. A volume is let go and one of the dead falls by, and a loose
card goes down the line beside each and has on it how deep he is and how fast,
until it is too far down to read. Then the eye goes down a
floor and has the same before it, down to the table, which is painted on every
floor.

### What the library lacked

- A fall of light with distance in a scene. The sketch makes the lamps of each
  floor weaker by what the dust keeps back, which is right only while no lamp
  lights a floor other than its own.
- A camera whose axis is not in the middle of its picture. The scene is made
  larger than the sheet and hung aside, and what is beyond the edge is drawn
  for nothing.
- Light brighter than white between a scene and the shader over it. The scene
  is taken darker than it is, and the shader brings it back.
- A drawing over a scene that the bodies in it can hide. The ruled rings lie
  over everything, and so they go before anything comes in front of them.
- Lines of text set to an edge that slopes.
- A sheet with a picture on each side. A leaf is two sheets, back to back and a
  hair apart.
- Detail that goes to its mean before it is thinner than a dot. A rail or a
  bead that shines breaks into dots far down, so the lower floors are given
  iron that does not shine.

## Engraved plan on linen, surveyed

`sketches/borges_survey.py`: one floor of the endless library of a tale by
Jorge Luis Borges as a map, and the line of a man who goes on measuring over
the same print for years. What it is made of is in the folder of the same name.

### The tradition

A plan to be printed was cut in copper the wrong way round. On charts the sea
was set off from the land by lines that run beside the coast and follow it,
each a little farther out and farther from the last. A map to be carried was
cut in pieces and pasted on linen with a gap between them, so that the cloth
took the fold and the paper did not. Colour was laid on the print by hand,
thin enough for the engraved line to stand through it.

A surveyor's traverse is a chain of stations: at each he reads an angle and
measures a length to the next. Every small error in an angle turns all that
comes after it. Bring the chain back to its first station and the gap is the
sum of what went wrong. A chain that does not close tells nothing.

### Its rule

1. Take the room from the sizes of a book, as the section does. A wall of
   books comes to 1.65 metres, a side of the room to 1.98, and the hall
   between two rooms to 3.02.
2. Set the next row half a room along and as near as its halls and closets
   allow. The program tries whether anything runs into anything.
3. Rule what is solid by moving the wall outward, step after step, each a
   little wider, and keep what falls into the cell of one room. Every cell
   then joins its neighbours, and one mark laid many times makes the ground.
4. Rule a well by where its floors are seen to end, each smaller and nearer
   the last, until they are nearer than a graver can part.
5. Make the print five rooms broad. It joins itself: he leaves at its right
   edge and goes on from its left.
6. Set up three stations to a room, since no chain is laid across a well.
   Turn each angle by chance as finely as the circle is read, 20 seconds of
   arc, and stretch each length by two millimetres.
7. Plot what his figures say, in red. Half way to the next row is reached,
   as likely as not, after 275 rooms.
8. Walk the two ways that do close, three rooms and six, a great many times,
   and write down by how much they fail to.
9. Name a room by its number, in the twenty-five signs of the library. So
   every word is a room, and how far off it is can be worked out.

### Its material, and the cause of each mark

- **Copper.** Scribed lines throw off the burnish and hold hardly any ink. A
  cut line has a dark side and one that catches the light.
- **Ink.** It fills the lines and is wiped off between them. A cloth drawn
  over once more pulls a grey out of lines that lie close, most where they
  stand apart, so that the solid is even from afar.
- **Paper.** The plate's edge is pressed into it. Each square has cockled by
  itself where the paste drew it, and is dirty first where hands hold it.
- **Wash.** It follows the brush: floors first, then along the walls, then
  the books, the wells and the lamps. It wanders a little from the engraved
  line, is pale where the brush ran dry, and dries with a rim.
- **Red.** What his figures say. The ink is a dye and goes with the light,
  most of it soon, so a walk is the fainter the longer ago it was. Every tenth
  he draws over and names in the margin. Where he letters over old lines he
  has scraped them out.
- **His hand.** A nib cut broad and held at one angle: a stroke across it is
  broad, one along it a hair. Letters run on from each other where the pen
  need not be lifted, and none is made twice alike, as the engraver's italic
  beside it is.
- **A ring.** Where his line first goes through a case, a wall and a well,
  with the number of the room. No man could have gone there.
- **Blue on the last walk.** What he cannot know: where he stands.
- **Lamplight.** It stands where he works. The rest of the sheet is dim.
- **The packet.** Each fold comes up out of the light and down into it, and
  the squares belly a little by themselves. What is folded shows at two sides,
  creases of cloth at one and at the other cut edges of paper on cloth.
- **The table.** Boards with a grain each, knots that push it aside, a ring
  where ink stood, and cuts along the edges where squares were cut.

### In the sketch

| Step | In the sketch | In the library |
| --- | --- | --- |
| The floor, and that nothing runs into anything | `Floor` | `paths.union`, `paths.intersect` |
| Lines along a shore | `Floor.shores`, `runs_within` | `paths.offset`, `Graphics.instances` |
| The line and its errors | `Survey`, `measured`, `closing_error` | `numpy` |
| Copper, print, wash, linen and folds | `SHOWN` | `sigil.compositor.shader` |
| Which place is coloured when | `Floor.laid`, `hours_table` | `sigil.io.image` |
| His handwriting | `script.LETTERS`, `Pen` | `brush.nib`, `brush.paint` |
| Where he can write | `Bare`, `Places`, which refuses what has no room | `numpy` |
| His lines, faded and scraped out | `Added` | `Graphics.layer` |
| How far off a word's room is | `Plate.row_of_words`, ruled as a slide rule is, ten times as far at each long tick | `Graphics.line`, `Graphics.text` |

### What an author changes, and what follows

- **`START`.** Every number and name, and how far off each word is. A word
  that lies behind him is left out.
- **`READS`.** A finer circle keeps him in his row for longer.
- **`ROWS_OUT`.** How far out he is when he takes the row for his own.
- **`LEAF`, `PAGE`.** All sizes. Rooms too low to stand in are refused, and
  so are rooms that the sheet does not hold.

### How its making is shown

The plan is scribed and cut from the head of the plate to its foot, inked,
wiped and printed; the sheet is lifted, turned over, cut and mounted. He
measures five rooms, names them and colours them. The walks after that are a
line each and come faster. The last is measured, named and coloured like the
first. The map is looked at, folded along the linen, and another is opened,
where he goes on from the room he had come to.

### What is chosen

Chance can lead a line up, down or back again. The errors on each print are
those of the first seeds that take him down two rows without a turn; the 275
rooms are worked out over all errors, not from these.

### Limits

- The lines of the ground are nearer to each other than two dots of a small
  picture. The sketch goes over to their mean grey when it is itself drawn
  small. A picture that is made smaller afterwards it cannot know of, and
  there the lines may beat against the dots.
- The hand has the letters that names and notes need, small ones and figures,
  and no capitals.

### What the library lacked

- Clipping a mark that is laid by `Graphics.instances` to its own cell. The
  runs of each line inside the cell are cut by hand.
- Asking a `Path` about many places at once.
- An image of more than eight bits to a channel. When each place is coloured
  is kept in two channels and put together in the shader.
- A sheet that turns or folds with a drawing on it, short of a scene in
  three dimensions.

## Etched plate and its prints

`sketches/borges_plate.py`: a row of rooms of the endless library of a tale by
Jorge Luis Borges, cut through, with its well looked down in a roundel, drawn
on smoked copper, bitten, inked and printed. What it is made of is in the
folder of the same name.

### The tradition

A plate that is kept with a print from it shows the first rule: the picture
and every word on it stand the wrong way round on the copper. A cut in it is
dark or shines by how it lies to the light.

A print of 1643 by Abraham Bosse has an engraver and an etcher at one table,
and tells below how the second works: the plate is covered with a varnish,
that is blackened with the smoke of a candle, a needle draws through it to
the copper, and acid eats what the needle laid bare.

Tone is made of lines alone, and the prints looked at do it in three ways. In
a Hercules by Goltzius of 1592 a line swells and thins as it goes round a
muscle, a second set crosses it in lozenges, and a dot stands in each. In a
portrait by Nanteuil of 1653 level and upright lines leave small white cells
between them, the sitter is in an oval frame with his name in its band, and a
tablet below is lettered. In a face by Mellan of 1649 a single line goes round
and round from its middle, and is thick where it is dark; the parting of the
hair is where it stays thin.

The one of Bosse's two men who draws has hair in strokes that go the way it
falls, a face left nearly bare with a dark brow, and folds that run together
at the bend of his arm.

### Its rule

1. Take the building from the sizes of a book, as the section of the same
   library does.
2. Choose one point. The row is cut by a plane and keeps its measure there;
   what lies behind runs to the point. The well is seen from straight above
   and runs to the same point.
3. Ask of every place on the plate what a line of sight meets there, and of
   that place how much light each lamp gives it, if nothing stands between.
4. An eye counts light by doublings. So the darkness of a place goes down by
   as much for each doubling, and the line through it is as wide a share of
   the distance between two lines as that says. A line asks this of a stretch
   of itself, so at the edge of a shadow it runs out to a point.
5. Keep the lines at one distance on the plate. Where a floor goes back and
   they draw together, every other one thins until it is gone.
6. Let a line follow what it is on: along boards, up a wall, round a well,
   and one to each back of a book.
7. Cross it with a second set only where one would have to be too wide.
8. Draw an edge, a rail and a baluster from its two ends, with a width of its
   own that is less farther off, and stop it where something stands before it.
9. Give each line an hour, and each place on it a later one, from the middle
   of the plate outward. What comes after the last hour is not cut.

### Its material, and the cause of each mark

- **Smoke.** It lies thicker in some places than in others, as the candle
  went. A line just drawn is brighter than one drawn before.
- **Acid.** Bubbles stand on the lines and nowhere else.
- **A cut line.** One side of it is lit and the other dark.
- **Ink.** It is dabbed on in round prints of one size, row after row and then
  once more between them. The first coat is thin and fills the lines. Wet, it
  shines on every line that it lies in.
- **Wiping.** The hand goes over the plate in so many strokes. The front of
  each is streaked as a palm is and pushes a ridge before it; what film is left
  comes off on the paper as a faint tone, and is another for each print.
- **The roller.** It is held at its ends and gives in the middle, so lines
  there come off narrower. None comes off grey.
- **Paper.** It has the marks of its wires. Where a hollow of it lies over a
  line that is hardly pressed, a white speck stays. The plate's edge stays in it.
- **Setting-out.** It is scratched and not drawn through, so it holds little
  ink. It can be made out in the print where nothing was cut through it, and
  its four measures stand at the ends of the lines that they belong to.
- **Pencil.** It is pressed hardest where a stroke comes down, and leaves the
  hollows of the paper white.
- **Empty corners.** The time was up.

### In the sketch

| Step | In the sketch | In the library |
| --- | --- | --- |
| What a line of sight meets, and the light there | `RAYS` | `sigil.compositor.shader` |
| Edges, rails and stairs from their ends | `OUTLINES` | `sigil.compositor.shader` |
| Lines as wide as a place is dark, and their hours | `CUTS`, `TIMES` | `sigil.compositor.shader`, each kept in a `Graphics` |
| People, cut by lines that go round them | `figures.engraved` | `numpy`, `sigil.io.image` |
| The two eyes | `Plate.section`, `Plate.well` | `numpy` |
| Setting-out, letters, scale | `Letters` | `Graphics.text`, `TextLayout.outline`, `Graphics.layer` |
| Copper, smoke, acid, ink and paper | `PRESS`, `strokes` | `sigil.compositor.shader` |

### What an author changes, and what follows

- **`LEAF`, `PAGE`, `LUMENS`.** The building, its light and so every line.
- **`AWAY`.** A nearer eye sees more of floors and ceilings.
- **`FOLK`, `UNDER`.** Who is there. Each throws a shadow.
- **`SHELF`.** The ring is lettered with what stands first in its volumes.
- **`SCALE`.** How many rooms the plate has, and so how many plates all the
  volumes would need. How many volumes are in sight is counted too.

### Limits

- The shadow of a person is that of an upright rounded post as tall as he is.
- How many volumes are in sight is counted by the middle of each back, and one
  behind a baluster counts.
- What a glass shows is ruled and has no outlines.
- The lines are about as near to each other as a screen can show. A picture
  that is made smaller afterwards may have them beat against its dots.

### What the library lacked

- Hatching: lines along a surface whose width follows a tone. A dash or a
  brush changes width along one path, not over an area, so it is written as a
  shader.
- An hour carried by each part of a mark. The hours are a second drawing.
- A shader kept while what it is made of stands. One that is read by another
  shader is made again with it in every frame, unless it is first drawn into a
  `Graphics`.

## Volume sewn on raised cords

`sketches/borges_volume.py`: one volume of the endless library of a tale by
Jorge Luis Borges, open on a desk at a true page. Its text is by the numbering
of `borges_library`, and the rooms behind it are that building. What the
sketch is made of is in the folder of the same name.

### The tradition

What is said here was seen in pictures of the things.

A sewing frame is a bed with two upright screws and a beam across them. Cords
are stretched from the beam to the bed, and the folded quires are laid against
them and sewn, one on top of the other. The frames looked at have three cords
and five.

On a finished book the cords stand up under the leather of the back as bands,
with gilt panels between them and the title on a piece of red leather. The gold
is rubbed on the bands and whole in the panels. A calf cover looked at has a
frame within a frame, its fields mottled unlike, and its tooled lines are
mostly rubbed away. At head and tail is a band sewn over in two colours by
turns.

A slate that was written on is dark and matt. It is crossed by pale straight
scratches at every slant, has rust-brown patches and is chipped along its edge.

A reading stone is a piece of glass, round above and flat below. Over a part of
it the print stands large and clear; the rest is silver, and there are coloured
fringes at the rim.

A slab with a title cut in it, the chalked section, a strip with the number of
all the books, and the making of the book leaf by leaf on its own desk are the
sketch's own. So are the widths of the paper's margins, by ninths.

### Its rule

1. Start from the thickness of a leaf, 0.2 millimetres (`LEAF`). 410 pages are
   205 leaves, and the block is 41 millimetres.
2. Open it at a page. So many leaves lie on the left and the rest on the right,
   and the back of either part slopes up to the fold.
3. Every leaf leaves the back square to it, turns about the outer corner of its
   part and lies down. The one on top goes round the widest bend, so its edge
   falls short of the lowest by the thickness times the angle.
4. The topmost has nothing on it. How far it stands off comes from its
   stiffness against its weight, and so does each shape of a leaf that goes
   over: that which bends least while its edge is held.
5. Divide the page by nine each way: one part to the back and to the head, two
   to the fore edge and to the tail, and the type in the six between.
6. Give each of eighty signs in a line a body of the same width. A space is a
   sign here and may not be widened; a letter too wide for its body is cut
   narrower.
7. Look for a word that is known, and open the book where it stands.
8. Write out how many books there are, 25 to the power of 1,312,000. It has
   1,834,098 figures. Twelve to a row on the strip of an adding machine, it is
   718 metres, and wound up a reel 25 centimetres across.
9. Look through the stone by following the look: bent into the glass, down to
   the flat face, and there out to the page, or back up where it comes too
   aslant.
10. See the rooms from places all over the pupil and add them up, with the page
    kept still. What is far is drawn out to a disc, and no blur is laid on.

### Its material, and the cause of each mark

- **Mottled calf.** The sketch takes it that iron water was knocked off a
  brush, and that a frame of pasteboard kept a part of the cover plain.
- **Dark lines.** A hot tool with no gold browns what it presses.
- **Rubbed gold.** It goes first from what stands proud: bands, caps, joints.
  The grain of the skin goes after it, and then the pale flesh shows.
- **Frayed cords.** Their ends come through the board and are pasted down.
- **Bands on the edges of the leaves.** Every eighth leaf a quire ends, and
  there is a gap.
- **Red specks on the edges.** Colour sprinkled on the shut book.
- **Brown margins.** Air comes to a shut book from its edges.
- **A dark corner at the tail.** That is where a leaf is taken.
- **Faint letters.** The other side of the leaf shows through.
- **A red line under a word.** It was found before.
- **Light in the fold.** Paper sends back most of what falls on it, so a page
  that is turned from the lamps has the light of the page across from it.
- **A brown line inside the boards.** The turned-in skin was wet with paste, and
  its tan went into the board as far as the wet did. Paste dried to a like line
  round each frayed cord.
- **Thread in the fold.** It is seen only where the book is open at the middle
  of a quire, which is one opening in eight.
- **Broad and dry strokes in the chalk.** A round stick is pressed on the way
  down and let go on the way up. Between letters it may drag.
- **Halos, and a row that fades.** An eye spreads the light of a lamp, and dust
  takes light from what is far and gives some of the lamps' own.
- **Bows on the slate.** Sand when it was rubbed flat, and a sleeve that wiped
  off a sum. Chalk takes only on what stands up.
- **Bright patch by the stone.** It gathers the light of the lamp.

### In the sketch

| Step | In the sketch | In the library |
| --- | --- | --- |
| How leaves lie and go over | `Lying.lies`, `Lying.turning` | `numpy` |
| Leaves as bodies | `leaf`, `pile`, `sheet` | `sigil.world.Mesh` |
| A page set in type | `Book.set_type` | `Graphics.text_layout`, `TextLayout.outline`, `Graphics.instances` |
| Calf and its wear | `CALF`, `Shut.dyed`, `Shut.tooled` | `sigil.compositor.shader`, `sigil.surface.normal`, `material` |
| Cords, bands, back, thread | `back_meshes`, `thread` | `sigil.curves.tube`, `sigil.solids.extrude` |
| Inside of the boards and the back | `pasteboard`, `flesh` | `Graphics.instances`, `Graphics.layer` |
| Light from leaf to leaf | `handed`, `Thrown` | `numpy`, `material(emissive_texture=)` |
| Slate, chalk, the cut title | `STONE`, `chalked`, `title` | `sigil.compositor.shader`, `sigil.masks` |
| The hand in chalk | `LETTERS`, `write` | `sigil.brush` |
| The number and its strip | `count`, `Strip` | `decimal`, `sigil.solids.lathe` |
| The stone | `LOOK`, `gathering` | `sigil.compositor.shader` |
| Rooms out of focus | `PUPIL`, `rooms.seen` | `Tree`, `sigil.world.scene`, `sigil.compositor.shader` |
| What the reader does | `Reader` | `use_frame`, `frame.pointer` |

### What an author changes, and what follows

- **`ROOM`, `PLACE`.** Another book: its text, the letters on its back, the
  card, and the volumes that lie behind.
- **`WORDS`, `OPEN`.** Where the book is opened, and so how thick either side
  is and the whole section.
- **`LEAF`, `PAGE`.** A thicker leaf makes a thicker book that stands off
  farther. The room is built to the size of its books.
- **`STONE`.** A taller stone of the same width enlarges more.
- **`SLOPE`, `EYE`, `AIM`, `PUPIL`.** What is seen, and how much of what is far
  is drawn out.

### How its making is shown

The quires come down on both boards, over the cords, and the section on the
slate grows by as many leaves, with its thickness, its angle and how far it
falls short. The back starts flat and is thrown up as leaves are laid. The stone
is then carried to the word, and the card is typed when it lies there. From there the book is read
on, a leaf at a time. The pointer carries the stone, turns a leaf forward or
back, and has a volume that lies behind laid open in its place.

### What the library lacked

- A scene drawn into a picture from inside a sketch that is a function. It is
  an element in a tree of its own, and the shader reads the tree.
- A camera with an opening. The rooms are gathered over the pupil by a shader
  that has to know how far away each wall is.
- A drawing given to a shader at its own size. It is laid over all of the
  shader's area, so the page is drawn as large as the sheet is.
- A texture made ready before a body wears it. The next pages are worn inside
  the slab, where nobody sees them.
- Light brighter than white between a scene and the shader over it.
- Light from surface to surface in a scene. What paper throws on paper is worked
  out in one plane and worn as light that the page gives off.
- A scene drawn at fewer pixels than the page while it moves.
- The moment at which the pointer is pressed. The sketch keeps whether it was
  down in the frame before.

# Poster

## Constructivist poster

`sketches/constructivist_radio.py`: a sheet in black and red for the wireless,
with a tower, a loudspeaker, a street and the dial of a receiver.

### The tradition

Constructivism in Russia, from about 1915 to 1934, held that a picture is
built like a machine, from plain parts and for use. El Lissitzky's lithograph
*Beat the Whites with the Red Wedge* is of 1919. From 1923 to 1925 Alexander
Rodchenko and Vladimir Mayakovsky signed their advertisements
"Advertising-Constructor". The brothers Vladimir and Georgii Stenberg drew
film posters from 1924 to 1933; they enlarged frames by projector and drew
them by hand for lithography, so that even the photographs are drawings. The
tower on this sheet is after Vladimir Shukhov's radio tower on Shabolovka
street in Moscow, of 1920 to 1922: six hyperboloids of straight steel beams,
one on another.

The sheet copies no single poster. The tower, the horn and the dial together,
and the letters drawn on a grid, are the sketch's own.

### Its rule

1. Choose one slope: 0.2016 up for each step along, or 11.4 degrees. Set the
   title, the bars and the programme on it, and let their uprights stay
   upright. Turn the street and the small words that go with the slope by the
   same angle, so that they lean whole. What belongs to the mast, the wedge
   and the dial keeps a line of its own.
2. Draw letters on a grid ten high, with stems 3 wide and corners cut by 1.5.
   Leave 0.85 between letters. A space is 3 wide with the same gap on either
   side, so 4.7 stands between words.
3. Fit a word to its field by the field's four corners, so that it may also
   swell with distance.
4. Stand the tower 31 degrees off the upright, 867 long. Draw seven rings, of
   half-widths 138, 110, 87, 67, 49, 32 and 17, seen flat at 0.24 of their
   breadth.
5. Join each ring to the next by 20 straight beams leaning one way and 20
   leaning the other, each turned by 0.64 of a radian. Every beam is straight,
   and the waist appears of itself. Six pairs of rings make 240 beams.
6. Draw the beams behind thin, 0.95 wide, and those in front 2.7 wide inside a
   line of bare paper 4.6 wide.
7. Send rings out from the head of the mast, the first of radius 42, each
   1.255 times the last, their bands thinning as they go.
8. Give the dial a scale by ratio. A wave of *m* metres stands at 262 + 577 ×
   log₁₀(*m* / 200). The line beneath is in kilocycles, 299,792 divided by the
   metres.
9. Print in two inks. Where red lies over black there is a third tone.
10. For the grey of the horn, screen it: dots 3.6 apart on a grid at 45
    degrees, each of an area equal to the shade. Past half, print the holes.

### Its material, and the cause of each mark

- **A third colour of two.** Ink is thin and lets the lower one through.
- **Red stands off black by 1.1 across and 0.7 up** (`MISFIT`). The sheet went
  through the press twice.
- **Bare paper round what must stay clear** (`BARE`). A form is knocked out of
  the plate beneath it. A little trap hides the join.
- **Dots with a slightly dry edge, specks, mottled solids.** Cheap stock and
  stiff ink.
- **Worn folds and a brown edge.** The sheet was stored.
- **Crosses and a strip of ink in the margin.** The printer sets his register
  by them.

### In the sketch

`LETTERS` holds the outlines. `lettering` lays a word and `onto` carries it to
four corners; `climbing` answers four corners on the slope. `Plates` is the
press: solid black, screened black and red, and `shape`, `plane` and `small`
put a form on one of them, or knock it out with `BARE`. `on_ring` finds a
place on a ring of the tower, and `draw_mast` builds it. `draw_rings`,
`draw_mount`, `draw_flank`, `draw_street`, `draw_house`, `draw_wires`,
`draw_call`, `draw_dial` and `draw_margins` are the parts. `BELL` shades the
horn. `PRESS` is the shader that turns that shade into dots, in its function
`screened`, and lays the two inks on the stock. `LAMP` moves a light over the
folds of the sheet.

The library gives `Path` and its transforms, even-odd filling, layers with a
clip and layers that cut a hole in what is below, strokes of two breadths laid
as one, `Graphics.text_layout` for the small type, and `compositor.stack` and
`compositor.shader`. The letters, the four-cornered fit, the tower, the screen
and the press are written by hand.

### What an author changes, and what follows

- **`BEAMS`, `LEAN`, `RADII`.** Nine beams instead of twenty make 108. A
  greater lean draws the waist in. The rings may be other than seven. The
  counts written at the foot of the tower follow.
- **`BLACK`, `RED`, `PAPER`.** The two inks and the stock. The words on the
  sheet that name the inks do not follow.
- **`PITCH`.** At 9 the dots are seen from across a room.
- **`MISFIT`.** How far the red has slipped.
- **`WAVE`.** The needle, from 200 to 2,000 metres; outside that it leaves the
  dial.
- **A word.** It needs letters that `LETTERS` holds; another stops the sketch
  with a `KeyError`.

### How its making is shown

The sheet stands finished. Its making is left on it as the marks a printer
leaves: register crosses, the ink strip, bare paper, the overprint and the
slip of the red. Only the light over its folds moves.

### What the library lacked

- A map of a path onto four corners. `geometry.Transform` keeps parallels
  parallel.
- A dot screen.
- A word for a print: plates, their inks, their slip, what each knocks out.

A scale by ratio is in the library, as `scales.log`; the sketch writes its
own.

## Swiss concert poster

`sketches/tonhalle_posters.py`: two posters side by side on a wall, one of
measured arcs after Josef Müller-Brockmann, and one of films and screens in
the manner of Wolfgang Weingart.

### The tradition

Swiss posters share one sheet, 90.5 by 128 centimetres, the *Weltformat*,
fixed in 1913 from a series Wilhelm Ostwald had proposed in 1911. A row of
them makes an even wall.

Josef Müller-Brockmann made "beethoven" for the Tonhalle in Zürich, for a
concert of 22 February 1955 conducted by Carl Schuricht. The Cooper Hewitt
holds it as a lithograph of 127.6 by 91 centimetres. It is arcs and small
lower-case type, and nothing else.

Wolfgang Weingart (1941 to 2021), a typesetter who taught in Basel, worked the
other way about. From the middle of the 1970s he cut and laid the films from
which a plate is exposed. The dot of the screen, its enlargement and the moiré
of two screens became the picture. His "Kunstkredit 76-77" for the Kunsthalle
Basel (1977) is a lithograph of 128 by 90.5 centimetres. The concert on the
right sheet is invented.

### Its rule: the arcs

The numbers of the left sheet are measured on a reproduction of the poster.

1. Take a sheet of 905 by 1280 millimetres. Put the centre at 0.2698 of its
   breadth and 0.7156 of its height.
2. Take 0.0134 of the breadth, 12.13 millimetres, as the unit. Leave a hole of
   radius 26 units.
3. Draw rings outward. The first is 1 unit wide and each is twice as wide as
   the last: 1, 2, 4, 8, 16, 32 and 64. Leave a quarter of a unit white
   between two.
4. Cut each ring on a table of angles in steps of 11.25 degrees, a
   thirty-second of a circle. Ten arcs remain. The last ring leaves the sheet.
5. Hang the type on the centre. The upright through it parts labels from
   entries, and the first line stands just below the level through it. The
   title is set so that its inked breadth is 0.2094 of the sheet; the rest is
   a third of that size. Lines stand 16 millimetres apart, with half a line
   between groups.

### Its rule: the films

1. Draw eight uprights, at 34, 117, 301, 418, 543, 680, 751 and 868. Every
   film, step and line of type begins or ends on one.
2. Take a picture and screen it: at each place compare its shade with a wave
   of dots on a grid at 45 degrees. Ink where the shade wins. Dots grow, touch
   in chains, and close to pinholes.
3. Use three pitches: 5.6, 2.8 and 2.0. Print one picture through two of them
   side by side, a step apart.
4. Lay two tints one over the other: below, one that goes from `#c8c8c8` to
   `#8f8f8f`, through a screen of 2.8; above, an even one, through a screen
   1.05 times as wide. Their beat is a pattern 58.8 wide.
5. Expose words a little out of focus before the screen, so that dots melt
   their edges.
6. Cut a stepped black mass on the uprights, with one corner at 45 degrees.
   Set small type in strips cut 1.5 past the ink.
7. Draw circles from the centre of the other sheet as hairlines, white over
   black and black over white.
8. Add a bar of music at 39 degrees off the upright: one whole, two halves,
   four quarters.

### Its material, and the cause of each mark

- **The solid is not quite even, and has small light spots, some with a dark
  middle.** The rollers gave less ink on one side. Dust kept the ink off, and
  the larger specks took ink of their own (`print_marks`).
- **Ink cracks along the fold**, most where two solids meet; corners are
  rubbed to the fibre and one is bent (`handled`).
- **Moiré** is two grids that nearly agree.
- **Lines become beads**, because they went through the screen with the
  picture.
- **Straight cuts and strips** are film and paper, cut with a knife.
- **The foot of each sheet stands off the wall.** It is pasted at its head.

### In the sketch

`ring_edges` answers the two radii of a ring from `UNIT`, `HOLE` and `GAP`.
`ARCS` is the table, and `arc_poster` draws it with `shapes.sector`.
`lettering` is type set by its ink: it takes a word's outline and stands its
inked edge on the line it is given, or grows it to fill a width. `set_type`
and `set_sideways` use it.

`FILM` is the screen, and `film` hands it over as a filter with a pitch and a
focus. `window` cuts a film. `picture_of_speaker` and `picture_of_drums` are
the photographs: small scenes of `sigil.world`, built by `speaker` and
`drum_kit` and lit as in a studio. `tint`, `soft`, `hairlines`, `draw_mass`,
`draw_lines`, `draw_evenings`, `draw_date` and `draw_bars` are the layers, and
`collage_poster` stacks them. `solid_ink`, `print_marks`, `cracks`, `rubbed`,
`handled` and `hung` are ink, paper and wall, and serve both sheets.

The library gives sectors, the outline of a text layout, filters by shader
over any part of a page, world scenes on the page, and layers. The dot screen,
type set by its ink, and the wear of paper are written by hand.

### What an author changes, and what follows

- **`UNIT`, `HOLE`, `GAP`.** The whole table of arcs, and the hairlines of the
  other sheet with it. The type does not know the hole.
- **`ARCS`.** A ring and two angles to a line.
- **`FIRST_RING`.** Seconds for the first ring; each next takes twice as long.
- **`COARSE`, `FINE`, `FINEST`.** The three screens. The tint and its moiré
  follow `FINE`.
- **`LEFT` to `RIGHT`, `HEAD`, `FOOT`.** An upright moves everything that
  begins or ends on it.
- **`EVENINGS`.** The programme. A line is never broken or made smaller, so a
  long one must be shortened.

### How its making is shown

The arcs are drawn clockwise at an even speed of hand, so each ring takes
twice as long as the last, and are done at 7.8 seconds. The films are laid one
on another in about 4 seconds, each sliding the last way into place in 0.34 of
a second. Then one film of the tint creeps over the other, half a millimetre a
second, and the moiré moves much faster than either.

### What the library lacked

- A dot screen.
- Type placed by its inked edge, or grown to fill a width.
- Tighter space after a point or comma.
- Word that a family of type is missing and another stands in for it.
- The wear of ink on paper.

# What recurs

Each construction below is used by two or more of these traditions, and each
sketch writes its own. The entry says what the construction takes in and what
it answers, who writes it, how the versions differ, and what the library has
near it. It records what is there; it does not say what should be.

## Lines and pens

### A broad nib held at one angle

Takes a line, the breadth of a nib, its slope and the thickness of its edge.
Answers the area the nib covers. The stroke is full across the edge and thin
along it.

| Sketch | Where | Slope | What it answers |
| --- | --- | --- | --- |
| `command_of_hand` | `Stroke.edges` | 42° for the striking pen | Two smooth edges; the breadth varies with fullness, and the area is cut into pieces that each take their own ink |
| `book_of_hours` | `quill`, after `rounded` | 40° | One four-sided patch for each step of the stroke, to be inked one by one; no thickness of edge |
| `chaucer_astrolabe` | `inked`, in its `cut_hand.py` | 42°, in the three breadths of `WEIGHTS` | One united outline for a whole letter, made into a font |
| `minard_1869` | `swept`, with `penned` | 32° | One outline for each stroke; the nib is pressed going down, so stems are heavy and what joins them is a hair |

The library's `brush.nib` lays stamps of one paint along a path. It answers no
outline and no pieces.

### A pointed pen, or a graver, that swells as it goes down

Takes a line, a thin and a full breadth. Answers a stroke whose breadth
follows the direction of travel: full downward, thin upward.

Written in `formed` (`command_of_hand`, round hand), `scripted` and
`signature` (`engine_turning`), and by the slope of the line alone in `inked`
and `contour` (`book_of_hours`, outlines of leaves). The first adds a measured
pressure. The second sharpens the change by a power and keeps square ends. The
third has a short range, since it is a quill that is only lightly pressed.

### A line given a breadth

Takes a line and a breadth, one number or a run of them from its start to its
end. Answers an outline.

| Sketch | Where | How it differs |
| --- | --- | --- |
| `flourish` | `outline`, used by `stem`, `leaf` and `blade` | Breadth by a function; united with its neighbours |
| `book_of_hours` | `ribbon`, `outline` | Answers patches, or one path |
| `chaucer_astrolabe` | `strip` | Breadth read off a few numbers, evenly spread |
| `engine_turning` | `quads`, `swelling` | Four-sided pieces, so corners stay sharp and pieces keep their order |
| `fludd_monochord` | `engrave` | `brush.ribbon` with a middle thicker than its ends |
| `zellige` | `mitred` | One breadth, mitred corners, ends cut along another strap |
| `minard_1869` | `Zone.leg` | The breadth steps at a station, and corners are cut on the halved angle |

The library's `brush.ribbon` takes the same input and rounds the corners.

### A line that grows by its heading

Takes a place, a heading, a length, and how much the heading bends in each
part of the way. Answers a line. It is how stems, scrolls and tendrils are
drawn, and other lines leave it at a share of its length and an angle to it.

Written as `shoot` with `on` (`flourish`), `hairline` (`chaucer_astrolabe`),
and inside `Vine.spray` and `Vine.wisp` (`book_of_hours`). `shoot` takes how
fast the line bends, in degrees to a unit, at as many places as are given;
`hairline` takes by how much it turns in each part of its way; the ivy bends
by chance within bounds and is given up if it touches anything. A line that
winds in on itself is written as `coil` (`book_of_hours`), inside `vine`
(`zellige`), and in `flourish` as a `shoot` whose bend keeps growing, ended by
`curl` with a ball. The library has `shapes.spiral`, which starts from a
middle and not from the line it leaves, and `arrange.turtle`, which walks
equal steps.

### A curve through given places

Takes places, and in one case the headings to pass them by. Answers a smooth
line. `curve` in `command_of_hand` takes headings and follows Hobby. `through`
and `bend` in `book_of_hours`, `curve` in `chaucer_astrolabe` and `bend` in
its `cut_hand.py` answer points rather than a path, because what follows needs
points. The library's `shapes.curve` answers a path through places, without
headings.

## Ornament and pattern

### Leaves on a stem

Takes a stem, where the leaves sit and how they lean. Answers a branch as
shapes and the lines inside them. The leaves alternate, lean forward, and
shrink toward the tip.

`leaf` and `spray` (`flourish`) unite lobes into one leaf and part them by
white lines. `ivy` with `Vine` (`book_of_hours`) makes each leaf anew and asks
first whether there is room. `spray` (`chaucer_astrolabe`) gives three lobes
to each leaf and a rib to each lobe, to be left bare in a hatched ground.
`vine` (`zellige`) sets one small leaf at even steps.

### One piece repeated by a symmetry

Takes a piece, and a rule of places, turns and mirrors. Answers a pattern.

- A lattice over an area, turned as a whole: `course` in `zellige`, with
  `repeats` to keep each piece once.
- A lattice cut to the outline of a field, each piece with its stone:
  `covering` in `cosmati`.
- Cutting by a ratio, again and again, with no lattice: `subdivided` in
  `penrose_paving`.
- Quarter turns and mirror images, chosen by a word and by the parity of
  column and row: `lie`, `Frame` and `set_border` in `flourish`. Within one
  punch, `turned`, `around` and `both`.
- A run along a line with a second kind at each half step and a corner at each
  end: `Band` in `engine_turning`, `chain` and `fillet` in `zellige`,
  `set_border` in `flourish`.

`Graphics.instances` lays the result, with a negative scale for a mirror. The
rule of places is each sketch's own.

### Over and under by turns

Takes lines that cross. Answers which lies on top at each crossing, so that
each goes over and under in turn.

`lengths` in `zellige` finds it from the side one turns to at a crossing, and
cuts the lower strap. `twined_bar` in `book_of_hours` knows it from the count
of the half wave, lays the lower strand first, and breaks the white line on
it. `draw_mast` in `constructivist_radio` does not alternate: the nearer beams
lie on the farther, with a line of bare paper round them. `lay_woven` in
`cosmati` takes the crossings of one closed line from the library, cuts the
pieces that go under, and begins a new pattern at each. The library has
`paths.crossings` and `paths.weave`, which draw a crossing but do not answer
the pieces.

### Room left on a page

Takes what has been drawn and a shape to add. Answers whether it fits, or
where there is a bare place. `Vine.is_free` and `Vine.seek` in `book_of_hours`
keep a grid of what is taken. `Graver.lifted` in `engine_turning` clears what
lies under a thing in front. `BARE` in `constructivist_radio` knocks a form
out of the plate below. The last two make room, and only the first looks for
it.

## Letters and measure

### A hand as a table of strokes

Takes a letter. Answers its strokes in the order they are made and how far to
move on. A line of such letters is spaced by those widths, with some pairs set
closer in `engine_turning`, and written stroke by stroke. None of the sketches
fuses two letters.

| Sketch | Table | An absent letter |
| --- | --- | --- |
| `command_of_hand` | `BLACK`, `UPRIGHT`, `ROUND`, laid by `broad`, `broad_hand` and `round_hand` | Refused by name, in `lettered` |
| `book_of_hours` | `HANDS`, laid by `spell`, `advance` and `write` | Refused by name, in `spell` |
| `engine_turning` | `ROMAN`, `SCRIPT`, laid by `spelled` and `written` | Refused by name |
| `chaucer_astrolabe` | `SMALL`, `CAPITALS` in its `cut_hand.py` | Not in the font, so another face stands in |
| `constructivist_radio` | `LETTERS`, outlines and not strokes | A bare `KeyError` |
| `minard_1869` | `RONDE`, laid by `penned` and `ronde` | A bare `KeyError` |
| `cosmati` | `alphabet`, outlines made of stems, bows, bars and wedges | A bare `KeyError` |

Making the letters a font, as the fourth does, gives the page's own setting of
paragraphs, and loses the order of the strokes and the ink of each.

### Words on a curve

Takes words, a circle or a line, and which way their heads point. Answers them
set along it, their middle at a given place. `letter` (`chaucer_astrolabe`),
`draw_interval` (`fludd_monochord`) and `draw_letters` (`nightingale_coxcomb`)
use `Graphics.text_on_path`. `Graver.roman` with `along` (`engine_turning`)
does the same for its own strokes. They differ at the foot of a circle:
Nightingale lets the letters stand upside down, Fludd's ring is reversed there
so that they read upright, and the astrolabe chooses for each row.

### Words or pieces fitted to a measure

Takes a run and a width. Answers a size, a spacing or a count that fills it.

- By size, to the inked edge: `lettering` in `tonhalle_posters`.
- By four corners: `lettering` and `onto` in `constructivist_radio`.
- By spaces, with an ornament for what is left: `write_lesson` and
  `line_filler` in `book_of_hours`.
- By count, with the rest shared out: `set_table` in `flourish`, `chain` in
  `zellige` and `Course.inlaid` in `cosmati`, which round the count and stretch
  the piece.
- By the room between the letters: `spelled` with `fill` in `cosmati`, `spaced`
  and `drawn_by_hand` in `chevreul_circle`.
- Not at all, but refused if too long: `fits` in `command_of_hand`.

## Divided circles and scales

### A circle divided, and ticks of several lengths

Takes a count, and which marks are longer. Answers the marks and the places of
their numbers. `ladder` and `limb_cuts` (`chaucer_astrolabe`), `wedge`
(`nightingale_coxcomb`), `ring_edges` with `ARCS` (`tonhalle_posters`),
`toothed` (`engine_turning`), `setting_out` (`zellige`) and `limb` with
`division` (`chevreul_circle`) all divide one. The
library's `shapes.ticks` and `shapes.sector` carry most of it; what each
sketch adds is the second and third length and the number between two ticks.

### A value turned into a length by a law

Takes a value. Answers a place on a line or a radius. The law is the whole of
the diagram.

| Sketch | Where | Law |
| --- | --- | --- |
| `chaucer_astrolabe` | `seen` | Tangent of half the distance from the pole |
| `fludd_monochord` | `sounding` | Products of 8/9 and 243/256 |
| `nightingale_coxcomb` | `reach` | Square root |
| `tonhalle_posters` | `ring_edges` | Doubling |
| `constructivist_radio` | `draw_dial` | Logarithm |
| `minard_1869` | `MEN`, in `Zone.leg` | In proportion, one millimetre to ten thousand |
| `chevreul_circle` | `bites` | What three inks leave of the light, solved for how deep each is |

`sigil.scales` has the square root (as `scales.power` with an exponent of a
half) and the logarithm. The sketches do not use it.

## Ink, print and material

### A pen that empties and is dipped

Takes how much has been written. Answers how full the pen is, and so how dark
the stroke. `covered` and `Laid.write` in `command_of_hand` go by the area of
ink laid. `Script.line` in `book_of_hours` goes by letters, about 46 to a dip.
`written` in `chaucer_astrolabe` goes by words, 6 to 12. The finer the count,
the more a dip can fall within a word.

### Separate printings that do not quite meet

Takes the parts of a picture by ink. Answers them laid over each other with a
small slip. The black and red `Plates` of `constructivist_radio` slip by
`MISFIT` and make a third tone where they overlap. The lines of
`nightingale_coxcomb` slip by `REGISTRATION` from their tints. The tint of
`engine_turning` is shifted and turned a little under the plate. In
`chevreul_circle` all four plates slip, turn and stretch by `REGISTER`, and the
hues are made by laying three over each other. In `minard_1869` the red stone
lies a hair off the black.

### A dot screen

Takes a shade at each place and a pitch. Answers dots at 45 degrees whose area
is the shade. Both are shaders. `screened`, inside `PRESS` of
`constructivist_radio`, gives round dots and, past half, round holes. `FILM`
in `tonhalle_posters` compares the shade with a wave, so that dots join in
chains and an edge of the picture cuts through a dot. It takes a pitch and a
focus, and works on any drawing. The library's `fills.dots` is an even field
and does not read a picture.

### Tone made of ruled lines

Takes an area, a pitch and a slope, or a shade that varies. Answers lines.
`ruled` in `engine_turning` asks a function whether a place is to be cut, and
shades a wheel by ruling its dark side twice. `initial` in `chaucer_astrolabe`
hatches a ground around bare leaves with a wandering hand. The rungs of
`flourish` lie across a crescent. `fludd_monochord` uses `brush.hatch`, cuts a
crescent of it for shade, and in `draw_quiet` spaces lines so that each has an
equal area under a curve. `heart_line` in `engine_turning` keeps the pitch and
varies the breadth of the line.

### Paper, skin, and the other side

Takes a sheet's size and its history. Answers its colour and its relief:
tooth, ribs, stains, folds, worn corners.

- Laid paper with ribs and chains: `PAPER` in `fludd_monochord`, `SHEET` in
  `command_of_hand`.
- A sheet against the light, with flocks of pulp, the mark of a wire and
  threads of silk, and no ribs: `SURFACES` in `engine_turning`.
- Skin: in `chaucer_astrolabe`, with pores drawn by `skin` and swells by the
  shader `VELLUM`; in `book_of_hours`, with veins and swells, by the shader
  `GROUND`.
- Printed stock that was handled: `PRESS` in `constructivist_radio`, `handled`
  in `tonhalle_posters`, `paper` in `nightingale_coxcomb`.
- What is on the other side, reversed and faint: `behind` in `book_of_hours`,
  `other_side` in `chaucer_astrolabe`, the mirrored plate of
  `nightingale_coxcomb`, and `set_type` in `borges_volume`, which sets the next
  page of the book.
- The dent of a plate: `fludd_monochord`, `engine_turning`, `PRESS` in
  `chevreul_circle`, which also has a thin leaf on a stouter sheet, and `SHOWN`
  in `borges_survey`, which also has the linen behind and the folds.
- Wove paper with folds and spots: `PRINT` in `minard_1869`.

`handled` and `paper` use shapes and `fills.turbulence`; the other sheets are
shaders. The same small function of noise in WGSL, a sine of a dot product
with 127.1 and 311.7, stands in `zellige`, `fludd_monochord`,
`constructivist_radio`, `engine_turning` and `command_of_hand`, twice in the
last, and in `cosmati`.

### A flat drawing that light can read

Takes a drawing whose colours are not colours but facts: how a piece leans,
how deep a cut is, how high a part stands, when a thing was done. Answers a
lit picture, through a shader.

| Sketch | What the colours hold | Shader |
| --- | --- | --- |
| `zellige` | Red and green the lean of a piece, blue when it is set | `GLAZE` |
| `engine_turning` | Red the depth of a cut, green the order of cutting | `SURFACES` |
| `chaucer_astrolabe` | Blue how far a part is raised, in a drawing of its shape; the cuts, the shadow and the dirt are drawings beside it | `METAL` |
| `book_of_hours` | How far a place is gilded, from gesso to burnished gold, and how its leaf leans | `LIGHT` |
| `borges_library` | Red the coats of light, green the floors over a place, blue the coat of one man; pigments, lines and the way he took are drawings beside it | `SHOWN` |
| `borges_survey` | Red the stage at which a line is cut, green how late its room comes; what is solid, the washes and their hours are drawings beside it | `SHOWN` |
| `cosmati` | In one drawing which stone, which place in the block and what shade; in another how a piece leans and when it is set | `STONE`, `LIGHT` |
| `penrose_paving` | Which sett covers a place, to be looked up in a table | `DRESSED`, `COURT` |
| `chevreul_circle` | How deep each of three plates is bitten; in another what is cut and what is bitten on the fourth | `PRESS` |
| `minard_1869` | Red what is ruled, green what is filled | `PRINT` |
| `borges_volume` | Red where gold was laid, green how proud a place stands, blue how deep a tool went; what the skin was dyed is a drawing beside it | `CALF` |

Each has its own channels and its own shader, and in each the drawing is kept
while what the light does to it changes. In `chaucer_astrolabe` the light is
fixed and the part turns under it, and in `borges_library` the lamps are fixed
and the coats are laid; in `chevreul_circle` and `minard_1869` nothing moves
but the press and the pen. `CALF` lights nothing itself: it answers the colour,
the relief and the shine of a material, and the scene lights that. In the
others the light moves.

### Small errors by seeded chance

Takes a seed and a size of error. Answers a place, a turn, a shade or a
breadth that is slightly off, the same each time the picture is drawn. It is
in `Laid.lay` (`zellige`), `Forme.put` (`flourish`), `small`
(`constructivist_radio`), `NumberingBox` (`engine_turning`), `ivy`
(`book_of_hours`), `round_hand` and `copied` (`command_of_hand`), `Floor.lay`
(`cosmati`), `penned` (`minard_1869`), `drawn_by_hand` (`chevreul_circle`) and
`print_marks` (`tonhalle_posters`). Two sketches turn it off where it would
break the pattern: the frame of `flourish`, and the lines of the lathe, which
must close.

## Making and checking

### The construction left in view

`setting_out` in `zellige`, `skins` in `book_of_hours`, `ruling` in
`chaucer_astrolabe`, `lead_work` in `command_of_hand`, `draw_scale` in
`fludd_monochord`, `train_in_line` in `engine_turning`, `Sheet.lead` in
`borges_library`, `struck` in `cosmati`, `division` in `chevreul_circle`,
`set_out` in `minard_1869` and `section` with `ninths` in
`borges_volume` draw the lines, pricks, stops and wheels that the finished work
was set out by. In each they are computed from the same numbers as the work.

### A timetable of the work

Takes a name for each stage and its seconds. Answers how far each stage has
come. `WORK` (`book_of_hours`), `CUES` (`engine_turning`), `HOURS`
(`command_of_hand`) and `LAYING` (`cosmati`) are tables by name. `flourish`,
`nightingale_coxcomb` and `tonhalle_posters` hold single constants or give
each part its own beginning. Each stage has its own seconds, so one that is
made longer does not move the next; only what follows a whole table is counted
from its end. Two draw a line as far as its share by one long dash:
`cut_flower` (`flourish`) and `penwork` (`chaucer_astrolabe`).

### Refusing what cannot be made

`engine_turning`, `command_of_hand`, `book_of_hours` and `borges_library` stop
with a sentence that names the fault: a line that closes early, a ratio no
wheels give, a letter that has no strokes, words that have no room, a storey
too low to stand in. The others stop with an
error of Python, or draw what they are given even where it no longer fits.
