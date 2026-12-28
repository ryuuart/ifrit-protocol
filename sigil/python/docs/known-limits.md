## Known limits

- An element that states nothing but children, a key and classes, and one that is a
  bare text, notes no line where it is a value, in a class or in what a signal
  holds: what is wrong with it is told by the line of the nearest element round it
  that states something, or by none. A test should assert that `Tree.render(box(
  Element(kind)))`, where the kind's `depends` raises, names the line. Until then
  the message names the element.
- An `error_boundary` does not take what the `measure` of a kind of your own raises, nor
  the `arrange` of a layout: the picture stays the last that was right and it is reported, as with no
  boundary. A `measure` was meant to be of the part its element is in; an
  `arrange` is of the whole page. A test should assert that beside a part with an
  element whose `measure` raises everything else goes on moving, with the
  fallback in the part's place. Until then have `measure` answer a size whatever it is given.
- With no `error_boundary` round it, what fails holds the picture for as long as it fails where it is a
  drawing or a function under `@use_frame`, and for one frame alone where it is a computed, an
  effect or a handler: it is told of once, and what moves beside it goes on with
  the part as it last was. The first was meant of all of them. A test should assert that a `text` of
  a computed that raises and a `canvas` whose function raises hold a box that turns beside them for as many
  frames as one another. Until then put what may fail in a boundary, under which all of them are alike.
- An `error_boundary` round `image(tree)`, where the `Tree` was made outside it, does not take what
  fails in that tree in a frame in which nothing else is another: the error is reported once, no
  fallback is shown, and the picture goes on as it was. It was meant to be of the part it is shown in.
  A test should assert that the fallback stands where a computed in such a tree begins
  to raise. Until then make the tree in the component that is given to the boundary.
- `try_again` makes the part anew and leaves a computed that was made outside of it as it is: one that failed
  for a reason that is no signal, a file that was missing or a line that was down, keeps its error, is not
  run again, and the fallback is there at once. It was meant to be tried as well. A test should assert that a
  computed of the body that raised until a plain variable was set is right after one `try_again`. Until
  then make it in the part, or have it read a signal that the button writes.
- A thing that `functools.cache` or a dictionary keeps past the row it was made in is shown again when its row
  is back, and the functions under `@use_frame` that its component gave are no longer called, with no word of
  it: `each(names, cache(lamp))` has a lamp that counts stand still from its second time on. It was meant to be refused, with
  the advice to hold what is dear in a signal or a computed. A test should assert that such a row
  is left out with a message that names the component. Until then keep what a thing is made of, and not the thing.
- In a scene a body in a new row whose `position` follows a computed that raises is left
  out alone, but is reported once and no more, and the functions of that row are called all the
  same. It was meant to be told of for as long as it is left out, as on a page. A test should
  assert that ten frames later the status of the host names the row still.
- A pattern or a shader that a drawing paints with is made on the graphics device as large
  as the whole drawing, however small the shape it fills, and all of those of one drawing
  are there at once. The boards that the scene of `sketches/borges_well.py` wears are painted
  with some sixty, so the first frame of it at its own `pixel_ratio` takes many gigabytes,
  which may be more than the machine has; eight frames later, when the scene has its copy of the
  boards, they are let go of. Each should be made no larger than what is painted with it.
  A test should assert that the textures made for the first frame of a drawing with
  thirty small squares, each filled with a `turbulence` of a seed of its own, have together no more
  pixels than the drawing and those squares. Until then give such a sketch a lower
  `--pixel-ratio`.
- A rule for `:hover` or `:active` matches nothing in a sketch that is a class,
  whose elements are values and hear nothing, and nothing is said. It was meant to be
  refused there with what to write. A test should assert that the first picture of a
  class whose `draw` returns `box(stylesheet=[rule(".a:hover", opacity=0)])` is refused
  with the advice to write the sketch as a function. Until then ask
  `self.context.tree.hit_test` in `update` and give the element a class.
- What is under the pointer is looked for among all the elements of the page, one
  after another, at each event and, once a sketch has an `on_pointer_enter`, an
  `on_pointer_leave` or a `:hover`, again after every picture while the pointer
  rests, though nothing moved near it. Each element there is costs time in that, and
  with thousands of them a frame may not have it. It was meant to be a walk in Rust that
  passes over what the pointer is nowhere near, and to be left out after a
  picture in which nothing was placed anew. A test should assert that of ten thousand
  boxes in a page where one other box moves, only those near a resting pointer are
  asked. Until then draw what is many in one `canvas`, or put
  it in a box with `overflow="hidden"`, whose content is asked only while the pointer
  is over that; `pointer_events="none"` spares nothing here. The bodies of a scene are
  walked in Rust.
- `pointer_events` that a signal changes under a pointer that rests is not seen until
  the next picture or the next event, since nothing that is painted changed. The thing
  was meant to be left, or come over, in the next frame. A test should assert that
  `passes.set("none")` on a thing under a resting pointer calls its
  `on_pointer_leave` in that frame.
- Two clicks are a double one by the sketch's clock, so while that is paused any
  two at one place are. They were meant to be told by the time of the wall. A
  test should assert that two clicks a second of the wall apart on a paused
  sketch call `on_double_click` of nothing.
- In the live preview a key that changes what it types while it is held stays down. The page sends the name of
  the key as it goes down and as it comes up, so `Shift`, `A`, `Shift` let go and then `a` let go leave
  `"A"` in `frame.keys.held` until the sketch is started again, and `A` is not heard any more. It was meant to
  come up by the name it went down by, as in the window. A test should assert that after those
  four on one key of the board nothing is held. Until then ask for both names, or use the window.
- A save begins anew what a component was given where the component is reached through a module that was taken out of its
  package. With `from parts import tower` and `tower.tower(board)`, another colour in `parts/tower.py` begins the `board` of the
  body again, and where it is `from parts.tower import tower` and `tower(board)` it goes on. It was meant to go on both ways, since
  nothing that begins it was edited. A test should assert that a list that a frame function appends to, given to a component by
  the first way, is no shorter after such a save. Until then import a component by its own name.
- What the body puts in a list, a table or an array at the top of a file goes on as it was after a save that edited what it puts
  there. With `INKS = []` at the top, of the sketch's file or of one beside it, a body that says `INKS[:] = ["red"]` and a
  drawing that goes through `INKS`, `"blue"` in place of `"red"` leaves the picture red. It was meant to
  begin anew, as a variable of the body does where a statement that fills it is edited or reads what is: only the
  statements at the top of a file are looked at for a name there, and those of the body are not. A test should assert that the
  picture is that of a sketch opened then, for a list, a dictionary and an array, in the file itself and in one beside it, and where the
  body puts a name there that was edited in another file. Until then have the body make the list and hand it on, or restart.
- Shown live on the graphics device, a page that was put back after a version failed in its first frame, or that a save was
  made over, may have a pixel that is one step of 255 off in a channel from what it was or what a sketch opened then shows. Its
  transcript is the same, and so are its pixels on the CPU and painted as vectors on the device: what is another is which
  parts are shown from textures. It was meant to be the same to the pixel. A test should assert that of a page with a
  blurred part under an `opacity` and a turned one, shown live for a second before the version that fails.
- An object of the body begins anew after a save of something else where one of its methods answers a computed that is shown: of
  `record = Record()` and `text(record.shown(), color=INK)` another `INK` begins the `record` again, and where the text is
  `text(computed(lambda: record.seen()), color=INK)` it goes on. It was meant to go on, since the line only reads it. A test
  should assert that a signal which `record` holds has the value it had after such a save. Until then make the computed in
  the body.
- The colours CSS spells with `grey`, `grey` itself, `lightgrey`, `slategrey` and the four like them, are
  refused, where those with `gray` are taken. They were meant to be the same colours. A test should
  assert that `color.rgba("grey")` is `color.rgba("gray")`, and so each of the seven.
- `sigil.physics` reads whatever it is given two numbers at a time. Two rows of three,
  `Points([[1, 2, 3], [4, 5, 6]])`, are three points, and `neighbors` of fifty places in space
  answers pairs that name places past the fiftieth. Rows that are not `(x, y)` were meant to
  be refused. A test should assert that both raise and name the width they were given. Until
  then hand over `places[:, :2]`.
- What is tied is slowed by the step, though no `drag` is given: a speed is worked out anew from where a link leaves a point.
  A `rope` of two points let swing keeps two thirds of its swing after twelve seconds in steps of 1/120, and
  a fifth in steps of 1/30, so a rope or a cloth is heavier in the hand at another `time_step`. It was meant to swing on until a
  `drag` slows it. A test should assert that it comes as high after twelve seconds as at first, at either step, within a tenth.
  Until then choose the `time_step` before the `drag`, and keep it.
- A force of your own that goes by the velocity and turns it gives speed to what it turns, since each step takes the velocity it
  began with for all of itself. A point that sets out at 1 under `lambda positions, velocities: numpy.stack([-velocities[:, 1],
  velocities[:, 0]], 1)` goes at 1.3 after ten times round in steps of 1/120, and at 1.7 in steps of 1/60, and its circle opens. It was
  meant to go round at one speed. A test should assert that it goes at 1 within a hundredth after ten rounds. Until then
  take a smaller `time_step`, or set the length of `points.velocities` again after each step.
- `points.values` holds a name that an `Emitter` gives only once a point was born of it, so in the first frame, where no time has passed,
  `points.values["size"]` is a `KeyError`. It was meant to be an empty array then, one number for each of no points. A test should
  assert that after `points.step(0, emitters=[emitter])` it has a length of 0. Until then call `points.emit(emitter, 0)` as the points are
  made, which bears none and makes the name known.
- A range of an `Emitter` whose first end is above its second is taken as the numbers between them, so
  `angle=("350deg", "10deg")` throws every way but the narrow one that was meant, over the right. It was meant to be read as the
  short way round, or refused. A test should assert the one or the other. Until then write `("-10deg", "10deg")`.
- `sigil.world.instances` takes a list where it reads one word for all of its places, and a row
  of numbers for one a place where there are as many places. `visible=[True, False]`, and
  `[False, False]` too, shows every one of them, and `scale=(0.3, 1, 0.3)` of three places
  makes each evenly larger or smaller, where the same of two or of four is refused. The one was meant to
  be refused by name and the other never to go by how many places there are. A test should
  assert that a list for `visible` raises, and that a row of three for a `scale` is taken in one
  way at any count. Until then leave out the places that are not to be seen, and give a `scale`
  as a row a place.
- The `shadows` of a light and the `cast_shadow` and `receive_shadow` of a body take any value for yes or no, so
  `spot_light(shadows=[ball])`, which asks for the shadow of one body, has every body cast one and says nothing. It was meant to be
  refused. A test should assert that a list raises a `TypeError` that names the word and says that it is for all alike. Until then
  give each `True` or `False`.
- `sigil.world.parametric` calls its function a little outside of 0 and 1, by a ten thousandth at each edge, to find the way the
  surface faces there, so `math.sqrt(u)` raises Python's own error for a number below 0, and `u ** 1.4` one about a complex number.
  It was meant to keep to 0 and 1, as it says. A test should assert that no `u` and no `v` that the function is given lies
  outside of them. Until then write `max(0, u)`.
- A sketch that is a function is painted in every frame, though nothing in it
  changed, while it shows something that does not say whether it goes on: a
  step of `paint=`, a kind of a sketch's own that is `volatile`, a world, a page
  with a canvas in it, or a `Graphics` the sketch draws on by itself. What such
  a picture shows is right, and it is work for nothing where all stands still.
  A `scene` in the body does say, and a `World` shown in an `image` does not.
  Each was meant to be asked as a shader and a video are. A test should assert
  that `Live.step` answers `None` for the second frame of a body that returns
  `box(image(world))` of a still scene. Until then draw in a `canvas`, which
  knows what it read.
- The function of a `canvas` in a `Tree` made in the body of a sketch that is a function,
  for a shader to read or an `image` to show, is run in every picture that is painted,
  though nothing it reads is another. The picture is right, and it is work for nothing.
  It was meant to be run again only once what it read is another, as one in the sketch's
  own tree is. A test should assert that with `inner = Tree(60, 60)`, which holds a
  `canvas`, and a background of `computed(lambda: shader(PROGRAM, inner, level=time()))`
  the function has run once after six frames. Until then record it in a computed,
  `drawn = computed(record)`, where `record` draws on a `Graphics` of its own and answers
  its `finish()`, and give `canvas(lambda pen: pen.draw(drawn()))`.
- A scene in a sketch that is a function is drawn as it stands when its frame is
  drawn, and not as it stood when that was painted: of `first =
  session.frame(1)` and `second = session.frame(2)`, both rendered after, both
  show the bodies where the second has them. A live host and `Session.run_to` draw
  each frame before the next is painted, and show each as it is. It was meant to be
  as each was. A test should assert that `first.render()` after `second` was
  painted is the picture it is before. Until then render a frame before asking for
  another.
- A body that a panel shows in a scene of its own stays in that scene while the panel is
  on its way out by its `ending_style`: another panel with a scene that is given the
  same body goes without it until the first has gone, and the refusal of it is told once
  and not for as long as that is so. It was meant to go over at once, as a thing of a
  page and a body in a group do. A test should assert that of `when(first, lambda:
  box(scene(ball), classes="fades"))` and `when(second, ...)` with the same body the
  second scene holds it in the frame in which the two turn. Until then let the first
  panel go at once, or make each scene a body of its own.
- A body, a light or a camera made at the top of the file is a value. Where the package reads the file, as `sigil.render("one.py")` and the
  command line do, it is refused at the line that makes it, with what to write. Where Python runs the file by itself, or a test
  makes it, a scene or a group in a sketch that is a function refuses it by printing all its
  fields, with no word of what to write. It was meant to say so, as the other
  refusals do. A test should assert that `scene(BALL)`, with `BALL = sphere(1)`
  above the function, is refused with the advice to call `sphere` in the body.
  `material(...)` made there is taken, and `instances(BALL, ...)` too. A light given to a
  `group` there is refused as no object, and in a function it is taken.
- The `rotation` of a body that was turned by four numbers of another length than 1 is read wrong: after `body.quaternion = (0, 0, 1, 1)`
  it is drawn a quarter turned about z, and `body.rotation.z` answers 2.03 and not 1.57, so that `body.rotation.x += 0.0001` has it jump.
  Four numbers of any length were meant to be one turn, as they are where it is drawn. A test should assert that the `rotation` read is that of
  the same four divided by their length. Until then write them of length 1, as `sigil.world.quaternion` answers them.
- A place, a scale or a turn of a body that is a finite number too large for the
  renderer, such as `ball.position.x = 1e39`, is refused only as the scene is drawn,
  by the line that made the body. It was meant to be refused where it is written. A
  test should assert that the assignment itself raises.
- A camera takes some of what no camera can be: an `orthographic` of 0, below 0, that is no finite number or that is `True`, an
  `orthographic` and a `fov` together, of which the first is used, and a `target` that is its own `position`, which shows nothing. Each
  was meant to be refused where the camera is made, as a `fov` of 0 is. A test should assert that each raises a `ValueError` or a
  `TypeError` that names the word. Until then give one of the two, a height above 0, and a target away from the camera.
- `curves.project` reads a camera of a function sketch as it stands when it is called and does not follow it, so a line drawn on a
  `canvas` over a scene whose camera moves stays where it was first; with a `fov` that is a computed it raises Python's own
  `TypeError` for a division; and a camera that looks straight down, which the scene shows with x up the page, is refused by it
  for lack of an `up`. It was meant to answer for whatever camera the scene shows, now and after it moved. A test should assert that a
  canvas that draws such a line is painted again as the camera's `position` follows a signal, that a computed `fov` is read, and
  that from straight above the line lies on the picture of a tube along it. Until then read what moves the camera in the drawing too,
  make a plain camera of it there, and state `up=(0, 0, -1)` for a plan.
- `curves.project` parts a closed curve at its own first point as well as where it passes the camera, so a ring of which one piece is
  seen is two paths, and a dash or a cap shows where the ring was begun. It was meant to be parted only where it is hidden. A
  test should assert that a ring with its first point in view, seen from inside it, has one subpath. Until then begin the ring at a
  point behind the camera.
- `scene.raycast(*scene.ray(x, y))` meets what stands nearer to the camera than its `near`, which is not seen and which `scene.raycast(x, y)`
  passes over. The two were meant to be one question. A test should assert that with a `near` of 0.1 and a sheet 0.05 before the
  camera both answer nothing. Until then ask by `x` and `y`, or leave out what is met at less than `near`.
- A change that jumps as it begins, one with a delay below 0 or an easing such as
  `steps(4, start)`, is asked in the function that stated it as it was before the
  jump, which the picture of that frame shows already. It was meant to be where
  that picture has it. A test should assert that with `transition="left 1s linear
  -500ms"` and `dot.left = 100` the function that assigned it is told of 50. In
  every frame after that one the answer is what is shown.
- A signal or a function given to `rules` of `sigil.plot`, or as the `label=` of an
  `axis`, is refused in words that name neither, such as those of a subtraction. It was
  meant to be refused as by `dimension`. A test should assert that `rules(y=signal(1))`
  and `axis("x", label=signal("time"))` say `computed(lambda: rules(…))` and
  `computed(lambda: axis(…))`. Until then give the plot the layer so.
- A span takes a colour and no custom property, so the words `sigil.kit.listing`
  marks are of the accent on paper wherever the lines stand. It was meant to
  follow the palette, as the kit's other pieces do. A test should assert that a
  marked word in `kit.well(kit.listing(...), dark=True)` is drawn in
  `kit.DARK.warm`. Until then give `accent=kit.DARK.warm` there.
- The figures of a `sigil.kit.comparison` share no rows, since a grid has no
  `subgrid`: where one name wraps, its well starts lower than the others. The
  parts of all of them were meant to stand level. A test should assert that the
  wells of two figures, one with a name of two lines, have one top.
- `sigil.kit.figure` round a `scene` puts its `code` above it, where that of a well, an image or
  a canvas goes beneath, since it counts those three alone as a picture. A scene was meant to be
  one. A test should assert that `kit.figure(scene(...), label="A", code="x")` has its code
  after the scene, with the class `under`. Until then put the scene in a `kit.well`.
- `sigil.kit.chart` leaves out numbers along x that would touch, and draws all those up y, and
  `sigil.kit.timeline` all of its names, one over another where they do not fit. They were
  meant to be left out as those along x are. A test should assert that no two of the numbers of
  `kit.chart([0.1, 0.9, 0.4], y=(0, 1), y_ticks=4, height=60)` overlap. Until then state fewer
  `y_ticks`, and names for the ends of the line alone.
- The name that `sigil.kit.chart` puts beside a line at `names_at` is kept clear of the other lines at that one x and not over
  the width of its words, so a line that comes down a little further on runs through it. It was meant to be clear of them all. A
  test should assert that in `kit.chart({"near the ground": [(0, 0), (10, 0)], "far": [(0, 9), (4.6, 9), (5, 1), (10, 1)]}, names_at=4)`
  the second line crosses no letter of the first name. Until then choose the x of a name where it has room.
- `sigil.kit.numeral` with a unit and a `color`, `kit.numeral(7, "m", color="red")`, raises a `TypeError` about `replace()` in the body of
  a sketch that is a function, where an element is a thing. Either alone is right, and so is the call outside a body. The colour was
  meant to be of the figure and its unit. A test should assert that such a sketch draws both in red. Until then state it by
  a rule for what both are, `rule(".number", color="red")`, or put the unit in the caption.
- `sigil.kit.columns` takes `grid_template_columns` and still has each part go across so many of twelve, so `kit.columns(a, b,
  grid_template_columns="808px 1fr")` stands the two one under the other. It was meant to be refused, since `spans` says how wide the
  parts are. A test should assert that a `TypeError` names `spans`. Until then use a `grid`.
- `sigil.kit.chart` with a `y=` that its numbers go past draws them past its box, over what stands above and beneath it. It was
  meant to end at the ends that it was given. A test should assert that `kit.chart([0, 1, 0], y=(0.8, 1), height=100)` paints
  nothing under its box. Until then hold the numbers to those ends, or put it in a box with `overflow="hidden"`.
- The `margin` of an `axis` of `sigil.plot` holds the side the axis stands on and not the two at its ends, which
  widen when a number comes near one: an axis of x from 0 to 100 leaves the field 13 units narrower with a tick at 100 than with
  its last at 97. The field was meant to stand still with it. A test should assert that `field.right` is one place for both.
  Until then say `flush=True`, which keeps those numbers within the field.
- The `constant` of `scales.symlog` is refused above 16,777,216, though the domain may go to numbers far past that, so a
  scale of distances in kilometres cannot be even as far as it is meant to be. That is the bound of a length on the
  page, and the constant is a number of the data. A test should assert that `scales.symlog((0, 1e10), constant=2e7)` is a scale. Until then
  divide the data.
- `kit.chart(values, at=signal)` has room at its right for the dot of `at` only while that holds a value, so
  the chart grows by some units when it is `None` and shrinks again after. It was meant to keep one
  size. A test should assert that the axis ends in one place with `at=None` and with `at=1`. Until then
  let `at` stay at an end, and not at `None`.
- `kit.chart` writes the name of a series only where its line comes to the right edge: `kit.chart({"near": [(0, 0), (14, 0.5)]},
  x=(0, 20))` keeps the room for the name and leaves it bare. The name was meant to stand past the end of the line, wherever that
  is. A test should assert that `near` is written. Until then say where it stands, `names_at=14`.
- `sigil.kit.studio` shows the shine of each panel twice in what is smooth: the lamp is mirrored
  as a rectangle, and so is the panel in the surroundings, one over the other, so a black
  varnish has the two added up. It was meant to be mirrored once. A test should assert that the
  mark of a panel in a smooth black ball is no brighter with the studio's lamps and surroundings
  together than with the brighter of the two alone. Until then give `environment=` the
  surroundings of the panels that are only to be mirrored, `studio_surroundings({...})`, or
  `lamps=None`.
- `position="sticky"` is taken and holds nothing: the element stays where the flow puts it, and its insets are passed over, so
  `box(position="sticky", top=20, left=10)` stands at 0, 0 where `"relative"` has it 20 down and 10 across. It was meant to keep
  that far from the edges of what cuts it, as CSS has it, or to be refused, since nothing here scrolls. A test should assert the one or the
  other. Until then state `"relative"`, or move it by `translate_y`.
- A box that takes the width of the narrowest its words can be, `width="min-content"`, is as tall in a column as if they
  stood on one line, so what is under it stands over its words; in a row it is as tall as they are. It was meant to be that in both. A
  test should assert that `box(text("one two three"), width="min-content")` is as tall in a
  `column` as in a `row`. Until then state the width.
- `overflow="hidden"` on a `canvas` does not cut what the canvas itself draws, which runs on past its box over what stands beside it.
  It was meant to be cut, as an image is and as what a box holds. A test should assert that a canvas 50 square with
  `overflow="hidden"`, whose function paints 200 square, has painted nothing at 80 across. Until then put it in
  a box that states the `overflow`.
- A `border_shape` has one edge, where a box with a border has its own and one inside the border. What
  the element holds is so cut by `overflow` at the outer one and covers the border, and a shadow with `inset=True` begins
  there too and lies under the border, out of sight. Both were meant to go by the edge inside the border, as those of a
  box do. A test should assert that with a border 8 wide a box of `border_radius=10` and one of
  `border_shape=partial(shapes.inset, corner_radius=10)` are one picture, over a red child larger than
  they are and with an inset shadow. Until then say as `border_radius` and `corner_shape` what can be said so, and put what
  is held in a box of its own that is as much smaller.
- A border round corners of a `corner_shape` other than round is thinner there than along the sides where the box is small: 6 wide with a
  `border_radius` of 20 it is under half of that in the middle of a `"scoop"` and seven tenths of it in that of a `"bevel"`. The same outline
  given as a `border_shape` has 6 all round. It was meant to be of one width, as it is there. A test should assert that
  the two are equally thick in the middle of a corner. Until then give the outline as a `border_shape`.
- A `transition` of `corner_shape` from one word to another, `"round"` to `"scoop"`, is there at once, where one from 1 to -1, the numbers that
  the two stand for, goes through all between. The words were meant to go as their numbers do. A test should assert that half
  way the two are one picture. Until then state the numbers, those of `superellipse()`.
- A stroke with a `stroke_align` of `"inside"` or `"outside"` has its `stroke_corners` measured in two ways: round a box along the
  line that was moved in or out, and round a `border_shape` along the outline itself. So of 16 wide and 16 far, inside, a corner of a box has an
  L and the same corner of a rectangle given as a shape a square, half as much. They were meant to be measured alike. A test should assert that the
  two are one picture. Until then leave the align at `"center"`, where they are, and have a step draw it on a `shape` that
  stands in by half the width.
- A dotted `outline`, or a dashed one, that stands off a `border_shape` by an `outline_offset` leaves the corners of the shape bare, where round a box
  a dot stands in each. It was meant to turn every corner so. A test should assert that round
  `Path.rect(0, 0, 1, 1)` as a shape there is a dot at each corner, as round the box.
- The outline of a box with a `border_radius` has two beginnings. Its stroke sets out past the top left corner, as told above, and
  `placed.outline` before it, at the foot of that corner's curve, so what is placed along the one by a share of its length stands off the end of the other by as
  much as the corner is long. They were meant to be one outline. A test should assert that the point a quarter of the way along
  `placed.outline` is where a stroke with `stroke_end=0.25` ends. Until then give the box its outline as
  a `border_shape`, which both begin where the path does.
- Each background of a list is cut by the corners of the box for itself, so those beneath show along a round edge: a disc of
  `background=["white", "black"]` on a white page has a grey rim. They were meant to be laid over one another and then cut once, so that what is
  covered is not seen. A test should assert that such a disc is the picture of one with `background="white"`. Until then give
  one fill that has all of them in it.
- A `mask_image` does not cut the `backdrop_filter` of the same element. What the element paints is gone where the mask is clear, and what is
  beneath it is blurred there all the same, up to the edge of the box. It was meant to be cut as well, as CSS has it and as `opacity` takes
  both away. A test should assert that under a box with a `backdrop_filter` of `"invert(1)"` and a mask that is clear in its right half
  the right half is as it is without the box.
- A shader that is given to `paint.border`, or as a `border_color`, is stretched over the page, where one given to `paint.fill`,
  `paint.stroke`, a `background` or a `stroke` is stretched over the element. It was meant to be of the element for all of them. A test should assert that a
  shader of `uv.x` as a border 10 wide is as red at the right end of a box 100 wide on a page of 200 as on one of 100. Until then
  use `paint.stroke(shader, width, align="inside")`.
- A function given as a `filter` or a `backdrop_filter` is not run again as a signal that it reads is written: with
  `filter=lambda drawing: filters.blur(drawing, level())` the picture stays as `level` had it at first, no new one is made, and
  nothing is said. It was meant to be followed, as a `canvas` follows what it reads, or to be warned of. A test should assert that after
  `level.set(6)` the next frame has a picture, with the edge of the box blurred. Until then read the signal in a computed that
  answers the function: `filter=computed(lambda: (lambda drawing, by=level(): filters.blur(drawing, by)))`.
- What an element shows is held as it is given: a `sigil.elements.Span`
  whose `style` or `parts` a sketch writes to, and a list given as
  `content` to a kind of a sketch's own, change in the element that has
  them. A tree skips the element given again, and one made of the same
  edited list, while a fresh tree shows the change. A test should require
  that a span refuses to be written to, and that a list given as content
  and edited leaves what both trees show unchanged. Until then make
  another span, and give such a kind a new list or a tuple.
- What is refused is printed whole in the refusal, and a `Shader` is all of its program and every number of its uniforms in one line:
  `span("lost", color=shader(PROGRAM, points=places))` is told that it takes a colour, and then hundreds of characters
  of WGSL. It was meant to be named in short, as its `describe` begins, "shader of 12 lines". A test should assert that the message is no
  longer for a program of a hundred lines than for one of a single line. Until then read the message up to its first "not".
- A signal in a `span` is followed where a text shows the span, and nowhere
  else: a kind of a sketch's own given `content=[span(level)]`, or
  `labels=[span(level)]` for a name it declares, is handed the span with the
  signal in it, and nothing is said. It was meant to find plain values there
  as everywhere. A test should assert that such a kind reads the present
  value and is painted again when it changes. Until then give it one computed
  of the whole list: `content=computed(lambda: [span(level())])`.
- A line drawn with all the text in an element is as thick as the type of
  each text has it where its `text_decoration_thickness` is a percentage,
  `"auto"` or `"from-font"`: under `box(text("a", font_size=40), font_size=10,
  text_decoration="underline 10%")` it is four units thick. It was meant to be
  one, by the type of the element that asked, as CSS has it. A test should
  assert that. Until then state a length: an em is times the size of the
  element that states it.
- A line whose element is coloured by a paint, a gradient or a shader, and
  not by a colour, is drawn in the colour of an element in it that states
  one, where it was meant to keep the paint. A test should assert that the
  line under `box(text("a", color="red"), color=gradient,
  text_decoration="underline")` is drawn with the gradient. Until then give the
  line a `text_decoration_color`.
- `placed.set` states an element under what the elements around it last passed
  down, though a signal one of them follows was written since. With
  `variables={"size": size}` on a page where `size` held `"red"`, `size.set(20)`
  and then `card.set(height=var("size"))` in one frame is refused, since "red"
  is no height. It was meant to be taken, as both writes are right together. A
  test should assert that after the two `tree.bounds("card")[3]` is 20. Until
  then ask `tree.lay_out()` between the two.
- The fills of `sigil.fills` are drawn for no element, so they have no
  `color` to take and refuse `"currentcolor"`.
- What Python counts equal is one value to a tree, so `True` given where
  `1` stood, or `1.0`, is passed over, and a kind of a sketch's own that
  shows the two otherwise goes on showing the first, where a new tree shows
  the second. A kept tree was meant to draw what a new one does. A test
  should assert that a kind that writes `repr(placed.own["level"])` paints
  the same in both after `level=1` is described as `level=True`. Until then
  give such a kind values that differ.
- A transition that names `variables`, `transition="variables 1s"`, is taken and moves nothing: what
  wears the variable has the new value at once. It was meant to be refused, as `"--ink 1s"` is, or to move them. A test
  should assert the one or the other. Until then name the declarations that wear it, on each thing that does.
- Text keeps clear of the box of an image, or of an outline that is stated, and nothing takes the image's own coverage for that
  outline: `shape_outside=` refuses an `Image` with a `TypeError`. So a photograph that is clear round a leaf is wrapped as
  the rectangle it came in, unless the outline of the leaf is written down beside it. It was meant to be what CSS has, a
  `shape-outside` that is an image, with a `shape-image-threshold` for how much covers. A test should assert that beside an image 60
  square that floats left, clear but for its left 10, with `shape_outside` the same image, the lines begin at 10 and not at 60, and
  that with a threshold above what covers there they begin at 0. Until then state it as a function of the box or as text:
  `shape_outside=lambda width, height: Path.rect(0, 0, 10, height)`.
- Beside an element that states `wrap_flow="start"` or `"end"` a text follows the `shape_outside`, but its
  `shape_margin` reaches no further than the element's own margin, as a float's does, where that of `"both"` goes
  as far as it says. So one box with a `shape_margin` of 30 and no `margin` keeps the text 30 away on both sides or
  touches it on one. All three were meant to go by the one that is stated. A test should assert that a `shape_margin` of 60
  makes the lines beside a box that states `"start"` shorter by 60. Until then state a `margin` as wide beside it.
- A text with a `text_box_trim` raises a `ValueError` as soon as it runs round something, a float beside it or an
  element with a `wrap_flow` that is moved over it, which stops the picture of a sketch in the middle of a movement. The trim was meant to do
  nothing there. A test should assert that beside a float a text with `text_box_trim="trim-both"`
  has the lines and the height that it has without. Until then leave the trim out where anything may come beside the text.
- A border stated with a width, one of no style among them, is refused under
  a layout of a sketch's own whose settings have no `border_width`:
  `box(border="none")` is told that `border_width` is not something a box
  declares there, though it names no width. It was meant to be taken, since
  a side of no style has none. A test should assert that a box of
  `border="none"` and one of `border_top=(2, "none", "red")` mount under
  such a layout and paint no border. Until then write `border_style="none"`,
  which is taken.
- A `Picture` does not say how large what painted it was. `Tree(120, 144).picture(card)` answers one, and it is refused by
  `Brush(tip=picture)`, as the tree is by `Brush(tip=tree)`, and by `graphics.image(picture, 0, 0, 60, 72)`; `graphics.draw` puts it
  down by its corner, and to stand it by its middle the `120` and the `144` are written again. A drawing was meant to be a drawing
  wherever one is taken, at the size that it was made at. A test should assert that a picture of such a tree has a `width` of 120 and
  a `height` of 144, that a brush takes the tree and its picture as a `tip` and lays each as it does a graphics of that size with
  the picture drawn on it, and that `graphics.image` draws the picture over 60 by 72. Until then draw it on a graphics:
  `held = Graphics(120, 144)`, `held.draw(picture)`, which both take.
- `graphics.glyphs` and `graphics.text_on_path` fill their letters and pass
  over the pen's stroke, so with `no_fill` they are in the layout's own
  colour. They were meant to be drawn in outline then, as `text` is. A test
  should assert that under `no_fill` and a stroke,
  `glyphs(layout, [layout.rest(glyph) for glyph in layout.glyphs])` shows
  what `text(layout, 0, 0)` does. Until then outline a letter with the
  `stroke=` of a `sigil.glyphs.Piece`.
- What moves the pen inside `with graphics.layer():` still holds after it: a `translate(100, 0)` there has all that is drawn
  next stand 100 to the right. A layer was meant to give back the pen as it found it, as `graphics.state()` does. A test should
  assert that a rectangle drawn after a layer that moved the pen stands where it was told. Until then put a
  `with graphics.state():` round the layer.
- A letter that is a picture, an emoji, comes out as grey stripes where it is filled with a gradient, by
  `Piece.draw(graphics, fill=gradient)`, where filled with a colour it is as the font has it. It was meant to stay so
  under any paint, as in a text whose `color` is a gradient. A test should assert that the two fills make one
  picture of such a letter. Until then give those letters a colour.
- `sigil.glyphs.split` counts a soft hyphen as a letter: that of `"air\u00adship"` is a piece with no width, whether the word is
  broken there or not. So a `move` that goes by the `index` waits for it, and `count` is one more than what is seen. It was meant to
  leave out what is not drawn. A test should assert that the word has seven pieces, with the hyphen and without.
- `sigil.glyphs.Move` keeps what it is given and refuses it only as a letter is drawn, by an error of Python's:
  `Move(("50%", 0))`, `Move(5)`, `scale="120%"` and `opacity="50%"` are all taken. They were meant to be refused where they are written, as an
  angle that is none is. A test should assert that each raises and names the part.
- `brush.fill` leaves small notches bare along the outline with a broad flat
  tip, whose strokes end square to the tip and not to the outline:
  `brush.fill(graphics, Path.rect(20, 20, 360, 360), brush.nib, size=30)`
  leaves its top left corner bare. It was meant to cover the region. A test
  should assert that every pixel of a region more than one unit inside its
  outline is painted, by `nib` at each `angle` and several sizes.
- `brush.fill` stands its strokes apart by the `size` it is given and not by what is left of it where a drive makes the brush
  narrower, so with `size_by=Drive("pressure", (1, 0.4))` a third of a square comes out bare in stripes. It was meant to cover the
  region. A test should assert that every pixel well inside a square is painted by a brush of 30 with that drive. Until then
  fill with a brush whose size no drive changes, or twice, the second time at another `angle`.
- The `period` of `sigil.kit.orbit_camera` is a number of seconds alone, and
  `"2s"` is Python's own `TypeError`. It was meant to be a length of time as
  the durations of `sigil.motion` are. A test should assert that
  `orbit_camera(1, period="2s")` is `orbit_camera(1, period=2)`, and `"-2s"`
  goes the other way round.
- `motion.keyframes` with two frames at one time, which is a jump, answers the value before it at that
  very time, where a `tween` and an easing of `linear()` with a jump answer the one after. It was meant to have
  arrived. A test should assert that `keyframes([(0, 0), (1, 0), (1, 5), (2, 5)])(1)` is 5. Until then
  set the jump a hair earlier.
- `motion.noise` sets out for a new value at the same moments whatever its `seed`, and all its octaves do
  too, so two of one `frequency` stand still together at every step, and a place given by a
  seed for x and another for y goes from corner to corner in straight lines. Two seeds were meant to owe each other
  nothing. A test should assert that at `time=1` the speed of `noise(time, frequency=3, seed=seed)` is not 0
  for each of several seeds. Until then give each a time of its own, `noise(time + 0.37 * seed, ...)`.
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
- `sigil.solids.read` takes no notice of a `crease_angle` where the file says how each point faces: `crease_angle=0`, which asks for
  flat faces, answers the mesh that is answered without it. The way a file says was meant to hold only where no angle is asked for. A
  test should assert that of a file with normals `crease_angle=0` has three points for each triangle. Until then work the way of
  each face out from `measures` and give it to `Mesh.triangles`.
- `sigil.solids.read` keeps the way a file says that its points face and never holds it against the way the triangles are wound, so a
  file in which the two are against each other is lit as from behind, with no word of it. It was meant to be told of. A test should
  assert a warning, with the name of the file, where most of the triangles are wound against their normals. Until then turn
  `measures[1]` about, or make the triangles run the other way.
- `sigil.solids.read` passes over the places on a texture that a `.ply` keeps as a list for each face, `texcoord`, and answers (0, 0)
  for every point, as of a file that has none, so all of a body wears one pixel of its drawing. They were meant to be read. A test
  should assert that the three pairs of such a triangle come back as its `uvs`. Until then give a point to each corner in the file,
  with columns `s` and `t`.
- `sigil.solids.read` keeps the places of a file in 32 bits as they are written, before `size=` brings them to the middle, so what lies
  far from the middle of its map is torn: of a sheet a fifth of a unit wide at x = 500,000, points a hundredth apart fall together,
  and two thirds of its triangles have no area. It was meant to be the sheet it is at 0. A test should assert that a `.obj` moved by
  500,000 answers with `size=1` as many points as it does unmoved. Until then take that off the numbers in the file.
- `sigil.solids.read` refuses a file that is not what its name says in the words of the parser beneath: a web page saved as `page.glb` is
  "Expecting value: line 1 column 1 (char 0)", and an `.obj` with a comma for its decimals one that "could not convert string to
  float". Each was meant to say what the file is and where it goes wrong. A test should assert that the first message says that the
  file does not begin as a `.glb`, and that the second names the line.
- A `Mesh` that is printed writes out every number it holds, however many a file had, and so does a message
  that shows what it is about. It was meant to say how many points and triangles it has, as its `describe` does. A test should assert
  that `repr(mesh)` is no longer for a thousand triangles than for one. Until then print `mesh.describe()`.
- `sigil.io.image` of a Pillow image takes its numbers as an array and does not ask its `mode`, so one with a palette, `"P"`, comes
  out in the numbers of its colours as greys, one in `"CMYK"` as if the four were red, green, blue and an alpha, and one in `"LA"` is
  refused as an array of a wrong shape. The same picture given as a file is right. It was meant to be the picture that Pillow shows. A
  test should assert that `io.image(picture.convert(mode))` has the colours of `picture.convert(mode).convert("RGBA")` for each of the
  three. Until then give `picture.convert("RGBA")`.
- `sigil.io.image` of a TIFF with 16 bits a value is white from 255 on, and of one in fractions black, where a PNG of 16 bits is scaled.
  Both were meant to be. A test should assert that a TIFF whose pixels are 40000 is a grey of 156, as the PNG is, and that one of 0.5
  is a grey of 128. Until then read it with Pillow into an array and divide that by 65535.0.
- `fills.region` and `fills.frame` of a `Video` or of its `frame(time)`, and `io.to_array` of the same, raise an `AttributeError` about
  `rgba8`. Each was meant to say that it takes an `Image`. A test should assert that the message names the argument and `Image`.
- `Video(path, loop="alternate")` loops as `loop=True` does, since any word is taken for true. It was meant to be refused: there is no
  such loop. A test should assert that a `ValueError` names `loop`. Until then give `current_time` a place that goes there and back.
- `sigil.io.image` of an array of whole numbers wider than a byte keeps the low byte of each and
  says nothing, so a `uint16` of 40000 is 64. It was meant to be scaled to the 256 levels, or
  refused. A test should assert that a white of 65535 is white, or that a `TypeError` names what
  to write. Until then divide by 65535.0.
- `sigil.io.image` of an array of yes and no is black all over, since `True` is taken for a level of 1 out of 255. It was meant to be
  white where it is `True`, or refused. A test should assert the one or the other. Until then write `mask * 1.0`.
- `sigil.io.image` leaves a photograph lying as the camera held it: a `.jpg` that is to be shown turned, by its EXIF orientation, comes
  as its pixels are kept, and nothing says so. It was meant to stand as a browser shows it. A test should assert that a picture 8 wide
  and 4 tall with an orientation of 6 is an image 4 wide and 8 tall. Until then give `PIL.ImageOps.exif_transpose(picture)`.
- `sigil.io.save` and `sigil.io.encode` of an array raise an `AttributeError` about `to_png`, though `io.difference` and `io.image` take
  one. They were meant to take what `image` reads, or to say that they take an `Image`. A test should assert the one or the other.
  Until then write `io.save(io.image(array), path)`.
- `sigil.io.difference` makes a picture of each side before it compares them, so two arrays of light, one of 4.0 and one of 2.0, are both
  white and nothing differs, with no word of it. It was meant to be told that they are past what a picture holds. A test should assert
  that fractions above 1 are refused or warned of by name. Until then compare arrays with NumPy.
- `sigil.fills.distance` measures to every line that a path is written with, those that lie inside
  what is filled among them. So where two of its outlines overlap, as the bars of a cross do and
  the strokes of a letter in many variable and Chinese fonts, a border, a glow or a slope runs
  along the lines within. It was meant to go by the edge of what is filled, as `solids.extrude`
  and the pen do. A test should assert that a cross of two rectangles is as deep just inside
  their crossing as `paths.union` of it. Until then give it `paths.union(outline)`. A shadow with `inset=True` in a
  `border_shape` of such outlines is cast from the lines within in the same way, and was meant to go by the same edge.
- `sigil.fills.grain` and `sigil.fills.turbulence` ask one point of each pixel, so where a grain or a
  feature is smaller than a pixel they sparkle at full strength, and shimmer as they are scaled. So does a `tile` of an image with
  `image_rendering="pixelated"` that is laid smaller than it is. All were meant to turn into their
  mean colour, as `stripes`, `dots` and `checker` do. A test should assert that `grain("gray",
  amount=0.6, size=0.2)` at one pixel a unit spreads no wider than the same at eight pixels a unit, averaged by
  eight. Until then keep a grain and a feature as large as a pixel, and leave such a tile at `"auto"`.
- `filters.blur` with one deviation across and one down asks no more than 64 places to a side, so from a
  deviation of some 22 on it steps over whole pixels, and a thin dark line comes out as a comb of finer ones. It was
  meant to be as smooth as the blur by one number. A test should assert that a line 2 wide blurred by `(60, 0)` grows
  darker at every pixel toward its middle. Until then blur by less and more than once, or make the drawing smaller first.
- `filters.outline` lays its line under all of the drawing and not only round it, so it shows through what is not opaque:
  under black at 0.3 a red one has the whole of it red. It was meant to be a line round the edge. A test should assert that the
  middle of a square of `rgba(0, 0, 0, 0.3)` is the same with the filter as without. Until then outline an
  opaque drawing, and lay the clear one over it.
- Light that covers nothing, a colour whose alpha is 0, is added to what lies beneath where a program makes it, and is lost
  as soon as a mask or a filter by colour takes it: a shader that answers `(0.5, 0.25, 0, 0)` lights a grey through `stack` and
  `filters.blur`, and not at all through `masks.mask(light, solid("white"))` or `filters.css(light, "brightness(1)")`. Both
  were meant to give back what they were given. A test should assert that each of the two draws the picture that the light alone
  does. Until then mask what the light is made from, or multiply it in a program of the sketch's own.
- `filters.displacement_map` takes the place outside its map as a map of 0, which reads half the `scale` back. So as the
  `filter` of an element, which is made larger than the box, a map as large as the box and grey all over draws the box again past
  its right and bottom edges, by 8 for a `scale` of 16. A place with no map was meant to stay where it is. A test should assert that
  such a map changes nothing of a black box. Until then make the map larger than the box, or call the filter on a drawing.
- A program that the device refuses fails the whole picture, though the element that shows it is in an `error_boundary`: the program is
  first read as it is drawn, when the part that made it has long answered. It was meant to be of that part. A test should assert that
  beside a box whose background is a program with a mistake in it, in a boundary, the rest is drawn, with the fallback in its place.
- `shader` refuses a uniform whose name is a word of WGSL, `target=`, `filter=` or `of=`, in the device's words and at a line that the
  library wrote, `wgsl:20:5`, which the text given to it does not have. And one named `frame` is taken without a word, though in the
  program `frame` is what is told of the pass. Both were meant to be refused as the call is made. A test should assert that each raises
  a `ValueError` that names the uniform before anything is drawn. Until then name it otherwise, `lens_target`.
- A composition that reads `previous()` keeps nothing as the `filter` of an element with no `background`: a trail
  through `filter=lambda drawing: stack(layer(previous(), opacity=0.9), drawing)` is the drawing alone. It was meant to be kept, as it
  is with a `background`, `"transparent"` among them. A test should assert that the two draw one picture. Until then state
  `background="transparent"`.
- `shapes.inset` and `shapes.xywh` raise a `TypeError` about a complex number for some values of `corner_shape` near 0 that are not 0,
  0.016 and 0.068 among them, so a corner that is moved through the bevel stops the sketch now and then. Every
  number was meant to be a corner. A test should assert that each thousandth from -0.5 to 0.5 answers a path.
  Until then give 0 for what is within a tenth of it.
- `shapes.contain`, `shapes.inscribed` and the other functions that take a path take a function of a width and a height too, though
  they cannot lay one, and it is refused as the element is painted, by an `AttributeError` that names neither. It was meant to be laid as well, or to be
  refused where it is written. A test should assert the one or the other of
  `shapes.contain(partial(shapes.inset, corner_radius=4))`.
- `paths.corners` measures each turn of a path against `threshold_angle` with no allowance for rounding, so where a path turns by just
  that much some corners are found and some are not: of the twelve of `shapes.regular_polygon(12)`, which turn by the 30
  degrees it goes by unless told, there are six, and which they are changes with the radius. They were meant to be all or none. A
  test should assert that at every radius a polygon of twelve sides has twelve. Until then state `threshold_angle="29deg"`.
- `arrange.along` turns what it lays at a corner now by the side that comes in and now by the one that goes
  out: of four laid on the corners of a square, two face the one way and two the other. They were meant to be
  turned alike. A test should assert that the four differ by a quarter turn each. Until then turn each by its
  corner, `paths.corners(path)`, from `before` and `turn`.
- `sigil.shapes.rounded` goes by the sides a path is written with and not by those that are
  seen. `Path.transformed` with a function answers short straight lines, and of each no
  more than half is cut, so a square of 100 rounded by 8 loses its
  corners, and the same square after `transformed(lambda x, y: (x, y))` hardly anything. It was
  meant to cut as much from both, since short lines on one straight way have no corner between
  them. A test should assert that the two have one area. Until then round before the outline is
  moved, or join its straight sides again by `paths.union(outline)`.
- `sigil.solids.lathe` of a profile that is level all along, a washer or the end of a drum, faces
  by the end it begins at: `[(0.3, 0), (0.9, 0)]` looks down and the same two the other way
  round look up. The side away from the axis is meant to be the outside whichever end comes
  first, and of a level profile neither is, which nothing says. A test should assert that the
  two orders make one mesh, or that a word says which way it looks. Until then write a level
  profile from its rim in for a face that looks up.
- `sigil.solids.lathe` turns the first outline of a path and leaves out the others without a
  word, so a ring drawn as two circles, one the hole of the other, is a solid ring. It was meant
  to turn every one, or to refuse such a path. A test should assert that two circles side by
  side make twice the points of one. Until then turn each by itself.
- A closed curve with corners that is swept once round from one of them, `start="25%",
  end="125%"`, is crooked at that corner, so a square frame holds an eighth less than the same
  frame begun at 0. It was meant to be the same body. A test should assert that the two hold as
  much. Until then begin a lap in the middle of a side.
- A rail of `sigil.curves.sweep` that turns back on itself more sharply than a mitre reaches, by
  a tip of under some 29 degrees, comes apart there: the two sides end apart and the body is
  open between them. It was meant to be closed, as a stroke past its miter limit is, by a bevel.
  A test should assert that the mesh of a tip of 20 degrees has no edge with one triangle alone.
  Until then round the tip with a point more to each side of it.
- An image or a kind of a sketch's own that keeps its content's shape, in a
  box sized to what it holds, is as large as the room round that box lets it
  be, and not as large as it wants: on a surface 200 wide,
  `tree.measure(image(dial))` of a graphics 40 by 20 is `(200, 100)`, and so
  is a `box(image(dial), position="absolute")`. The box takes the height the
  image has at the width it is stretched to, and then the width it has at
  that height. A box sized to its content was meant to be no larger than the
  content asks for. A test should assert that both are 40 by 20, and that in
  a box stated 120 wide the image is still 120 by 60. Until then state
  `align_items="flex-start"` on the box, or a size on the image.
- A rule whose selector names `text` is refused for `max_lines` and the other
  arguments of `text(...)`, though it may be a kind of the sketch's own that
  is called `text` and declares them, which a rule is meant to reach. A test
  should assert that `rule("text", max_lines=3)` is taken by such a kind and
  refused where it matches a text of `text(...)`. Until then give the kind
  another name, or name one of its classes in the selector.
- A layer that is shrunk, or turned or moved by part of a pixel without being
  enlarged, has softer edges on the device than in a still drawn without one,
  which shows most in small letters. The two were meant to draw the same. A
  test should assert that a tree of text in `layer(tree,
  transform=Transform.translate(20.5, 3.5))` is within two levels of itself
  rendered both ways. Until then move such a layer by whole pixels.
- What a `layer` of `sigil.compositor` shows is cut to the size of the composition it
  is in before its `transform` moves or shrinks it. A drawing 320 wide in a composition
  160 wide, `layer(drawing, transform=Transform.scale(0.5))`, is so half of itself in the
  left half and nothing in the right. It was meant to be placed first and cut then, as a
  pen that is scaled and draws it does. A test should assert that the two are the same
  picture. Until then draw it with a pen that was moved: `pen.scale(0.5)`, then
  `pen.draw(drawing, 0, 0)`.
- An `image` of a maker that shows a composition is drawn in a layer of its
  own even where the maker stays within its size and blends with nothing
  beneath it. The pixels are the same, and the layer is work for nothing; it
  was meant to be there only where it changes them. A test should assert that
  the transcript of a tree that holds an `image` of such a graphics has no
  `layer` in it.
- An element with `overflow="hidden"` draws what it holds as one group,
  which is then laid on its own background, so a blend inside it does not meet
  that background: what is painted `"plus-lighter"` there adds to nothing. A
  clip was meant only to cut. A test should assert that
  `box(canvas(plain, width=100, height=100), overflow="hidden",
  background="#221166")`, where `plain` draws a black circle in
  `graphics.layer(blend_mode="plus-lighter")`, is `(34, 17, 102)` in the
  middle, as it is without `overflow`; it is `(0, 0, 0)`. Until then state
  the background on what is inside.
- A text along a path is drawn by the pen, in a `canvas` or a paint step,
  and is no element of its own. A text whose pieces `move` has no line
  under it or through it and no emphasis marks, and may hold no `ruby`: none
  of them belongs to a piece.
- `graphics.text("words", x, y, text_align="right")` starts at `x` as if `text_align` were
  not there, since the word is of a text that is broken to a `width`. It was meant to end at
  `x`, as after `graphics.text_align("right")`, or to be refused where no `width` is given. A
  test should assert the one or the other. Until then say `graphics.text_align(...)` first.
- `graphics.text_align("right")` and `"center"` place a string and not a layout: `graphics.text(graphics.text_layout("words"),
  x, y)` starts at `x` after either, where the word itself ends or is centred there. Both were meant to stand alike, a
  layout being set once so as to be drawn many times. A test should assert that the two draw one picture. Until then take the
  layout's `width`, or half of it, from `x`.
- Half of a surrogate pair, which is a `str` to Python and which JSON may write as
  `"\ud83d"`, stops the picture when a text is given it: every frame it stands in raises a
  `UnicodeEncodeError`, inside an `error_boundary` too, which does not show its fallback.
  It was meant to be drawn as U+FFFD, as browsers draw it. A test should assert that
  `text("\ud83d")` is the picture of `text("\ufffd")`. Until then
  `words.encode("utf-8", "replace").decode()` has a question mark in its place.
- An `initial_letter` has no ruby and no emphasis mark beside it, and stands at
  the edge of the room also where the lines beside it are centred.
- `thing.text_rects` answers the rectangle of an `initial_letter` as wide as the letter
  and one line tall, from the top of its first line, though the letter reaches down
  over as many lines as it says. A marker behind the first words so ends in the middle
  of it. It was meant to be the room the letter takes. A test should assert that with
  `span("T", initial_letter=3)` first in a text the pixels of the T lie in
  `text_rects(0, 1)[0]`. Until then make that marker as tall as the lines the letter is
  beside, which `text_rects` of the words on them says.
- The columns of a vertical text go on from one part of a page to the next in a
  layout of `sigil.text`, through `Flow.columns` and `Flow.frames`, and not in
  `sigil.elements`: `column_count` and `column_width` say nothing of one, where in
  CSS they divide its height, and `flow_into` refuses one. A test should assert
  that a vertical text 100 tall with `column_count=2` and no gap has a second row
  of columns 50 down.
- A text of one paragraph of three lines, set in two columns, has its last line alone
  in the second, whatever `widows` and `orphans` say. A column gives up lines it would
  leave alone, or send on alone, only while it keeps one, and three lines cannot be
  parted into two and two, so they are parted as they stood. The columns were meant to
  be as tall as such a paragraph where nothing states their height, as CSS has it. A
  test should assert that with `column_count=2` and no `height` all three lines stand in
  the first column. Until then give the text a `height` that holds them and
  `column_fill="auto"`.
- An `InlineBox` given to `text` as one of its children is written out as words: `text("a ", InlineBox(10, 10), " b")` says
  `a 1010baseline b`, since a tuple is taken for a list of children. It was meant to be refused, by a message that names
  `sigil.text.layout`. A test should assert that. Until then see the next.
- A text of `sigil.elements` keeps no room for an `InlineBox`; a layout of
  `sigil.text` does. A `canvas` or a paint step can draw such a layout.
- `sigil.route.through` refuses a stop that is a row of a NumPy array, or an
  array of two numbers: `route.through(numpy.array([[0, 0], [10, 10]]))` is
  told that its `stops` is a rectangle. A stop is a point or a rectangle, and
  any run of two or of four numbers was meant to be one, as the points of
  `graphics.polygon` are. A test should assert that the path is the one of
  `route.through([(0, 0), (10, 10)])`. Until then give `stops.tolist()`.
- `sigil.route.through` raises `ZeroDivisionError` where two stops lie in one direction from `around` and all but as far, as those
  `arrange.on_ring` answers at `"3deg"` on rings of 20 and 20.8 do: it goes round by an angle that is nothing but rounding. It was
  meant to go straight from one to the other, as it does where the distances differ by more. A test should assert that it does
  for those two. Until then leave out one of them.
- `sigil.route.wire` refuses an element as `tree.find("mic")` answers it, though the text of the module says that
  it takes one and reads it where it stands. The two were meant to agree. A test should assert that such a
  wire is the one between their `tree.bounds`. Until then give it `tree.bounds("mic")`, or `thing.bounds` of what a component holds.
- `motion.loop` does not allow for rounding where a period begins, as
  `hold` and `step_index` do: `loop(0.6, 0.2)` is a hair below 1 where
  `step_index(0.6, period=0.2)` is 3 already, so the two disagree for a
  frame. They were meant to turn over together. A test should assert that
  `loop(step * 0.2, 0.2)` is 0, to within a millionth, for every whole `step`
  up to 1000. The waves have it too: `square(0.6, 0, 1, period=0.2)` is 0, still at the end of
  the third swing, where it was meant to be 1. Until then take the way through a period from `hold`.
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
- A material with two images, a `color_texture` and a `roughness_texture`, has them joined to one picture at the pixel ratio of the frame, where
  one alone is worn as it is. So nothing is gained at a ratio of 2 for four times the room, and at 8 a wall of 2304 by 602 is refused, as
  a texture of 18432 by 4816. They were meant to be joined at their own size. A test should assert that a world whose plane
  wears two images of that size gives an image at a `pixel_ratio` of 8, as it does with one. Until then wear each as a `texture` with
  a `width`, a `height` and a `density` that keep it small enough.
- In a world a relief is lit, not displaced: it turns the light that falls on
  a surface, moves no edge of the body and casts no shadow. This and finer
  limits of surfaces, glass and lights are told in `crates/sigil-world`.
- A gradient that repeats over no length at all is its last colour: a
  `repeating-radial-gradient(0px, red, blue)`, or one whose stops all stand at
  one place. It was meant to be the mean of its colours, as CSS has it, which
  is what ever narrower rings come to. A test should assert that the first is
  `(128, 0, 128)` everywhere. Until then keep a size that a signal moves above
  zero.
- A `border_radius` under way from a length to a percentage changes at once,
  as every length and percentage neither of which is zero does: from 8 to
  `"50%"` a box is round in one step. It was meant to pass through both added
  up, as CSS mixes the two by `calc()`. A test should assert that half way
  from 8 to `"50%"` a box 100 square has corners of a radius of 29. Until
  then state both ends in units, 50 for that box.
- A composition that reads `previous()` loses what it kept when it is shown
  at a new size, so a trail that is the `background` of a box whose `width` is
  under way never grows. It was meant to go on, the frame before stretched
  over the new size as a program reads any input. A test should assert that a
  program which adds a twentieth of red to the pixel it reads of `previous()`
  is as red after six frames in a box a unit wider in each as in one that
  stands still. Until then keep the size and cut or `scale` the box.
- A composition shown in a drawing is made at its size in units times
  the pixels a unit the drawing is rasterised at. A transform that enlarges the drawing enlarges those
  pixels with it.
- A world, an image and what a blur or a shader made have pixels of their
  own, or are made at the frame's, so a layer whose `transform` enlarges one
  enlarges its pixels. A graphics, a page and a tree are drawn at the size
  they are shown at.
- A uniform of a `shader` that is one of NumPy's numbers is refused, `numpy.float32(0.5)` and `numpy.int64(1)`, as is an item of an
  array of either, though `numpy.float64(0.5)` is taken. Any number was meant to be. A test should assert that the three draw what `0.5` and `1`
  do. Until then write `float(value)`.
- The stock programs of `sigil.fills`, `sigil.filters`, `sigil.masks`,
  `sigil.surface` and `sigil.finishing` are drawn on a graphics device; a mask by alpha
  and a region of an image are the ones that need none.
- `finishing/sheet.py` shakes the way a sheet faces, by a level at most, with a `chance` of
  its own made of a sine of a large number, which each device rounds its own way, and
  `fills/patterns.py` has one of three whole numbers mixed as the library's `chance` is.
  Both were meant to be the one that a program calls without writing it. A test should
  assert that neither writes a `fn chance`. Every picture they draw changes with it, so
  it waits for a change of how they look.
- `page.bounds(...)` of a `sigil.page.Page`, asked after `page.stylesheet(...)` or
  `page.resize(...)`, answers where the element was before, until the page is next drawn or
  updated. It was meant to lay the page out first, as it does after `page.render(...)`. A
  test should assert that the bounds asked straight after each are the new ones. Until then
  call `page.update(0)` between.
- The `bounds` of a `sigil.page.Ref`, asked straight after `page.render(...)`, are those of before, and `(0, 0, 0, 0)` the first time,
  until the page is next laid out, where `page.bounds(...)` lays it out and answers the new ones. The two were meant to agree. A test should
  assert that after each `render` they do, whichever is asked first. Until then call `page.update(0)` between.
- `Page.from_html("pages/one.html", ...)` where no such file is answers a page that shows
  those words, since what is no file is taken for markup. A name that was misspelt was meant
  to be refused, with where it was looked for. A test should assert that text with no `<` in
  it which names no file raises. Until then give a `pathlib.Path`, which is refused.
- `classes={"lit": False}` of an element of `sigil.page` is the class `lit`, since a dict is
  read as the list of its names. It was meant to be none, as for an element of `sigil.elements`. A test should
  assert that `page.div("a", classes={"lit": False})` has no class. Until then write
  `classes=["lit"] if lit else []`.
- A picture that a page names by an address is not drawn, and nothing is said: an `<img>` in `sigil.page.html(...)` or
  `Page.from_html(...)` keeps its room and is empty, and a `background` of `url(...)` shows nothing, be the address a path, one of `file:` or one of
  `data:`. It was meant to be drawn where the picture is on this machine, or to be reported, as a `backdrop-filter` is. A test should
  assert that a page with such an `<img>` shows the picture, or that the report names it. Until then show it by
  `sigil.page.image(io.image("harbour.png"))`, or draw it over the place that `page.bounds("img")` answers.
- In a page, CSS `backdrop-filter`, masks and filters other than blur and
  drop shadow are not drawn; see `crates/sigil-page`. An element of
  `sigil.elements` takes all three.
- Nothing says what is under the pointer in a `sigil.page.Page` or in a scene that a
  `World` renders, and what is met on a body is a point of space, not one of the
  drawing the body wears.
- A press that is let go before the next frame is seen by no function under
  `@use_frame`: `frame.pointer.pressed` is how the pointer is as the frame begins.
  It was meant to be seen in one frame, as `pointer.just_pressed` has it in a
  class. A test should assert that after `page.pointer(5, 5, True)`,
  `page.pointer(5, 5, False)` and `page.advance()` one frame function was told of a
  press. Until then a function given by `on_pointer_down` misses none. The keys are alike,
  by `on_key_down`.
- A function given for a `background` or a `border_shape` that asks another thing
  where it is, `dot.bounds`, is not run again as that moves, and nothing is said.
  It was meant to be warned of, as a `canvas` that asks is. A test should assert
  that such a function warns once with what to write.
- Nor is such a function run again as a signal that it reads is written, so the picture
  stays the first one. `thing.shape` runs it anew, so a box of `border_shape=lambda w, h:
  Path.rect(0, 0, wide(), h)` answers the new outline and shows the old. It was meant to be
  followed, as a `canvas` follows what it reads. A test should assert that after `wide.set(80)`
  the box is painted 80 wide, as wide as its `shape`. Until then read the signal in a computed that answers
  the function: `computed(lambda: (lambda w, h, to=wide(): Path.rect(0, 0, to, h)))`.
- `sigil.render(...)` leaves the sketch as it stands once the still is drawn, so nothing given
  to `on_cleanup` is called: a program that a sketch started goes on, and a lamp that was to
  be put out stays lit. It was meant to end the sketch, as a session that is finished does. A
  test should assert that a still of a sketch that gave a function to `on_cleanup` has called
  it once. Until then make the still by a `Session` and call its `finish()`.
- `sigil render` refuses some numbers by the word of Python and not by the option that was typed: `--frames 0` is told that
  "'frames' is at least 1, not 0", `--max-size 0` that "'max_size' is", and `--duration`, `--width` and `--quality` are alike, where
  `--fps 0` is told of "argument --fps". Each was meant to name its option. A test should assert that the message for each of the five
  holds the option with its dashes. Until then read the word as the option of that name.
- The name of a still is looked at only once the sketch has been drawn. So `sigil render orbit.py -o orbit.jpg` where Pillow is
  not installed runs all of the sketch up to its time and is then told to install it, and so is a name that ends in no format,
  `orbit.xyz`, refused. Both were meant to be refused first, as nothing drawn changes them. A test should assert that the body of the sketch
  is not called in either. Until then write a `.png`, or see by `sigil info` whether Pillow is there.
- `sigil plates` of a folder that holds no Python file says "0 of 0 plates hold" and answers 0, so a check of a folder that was
  moved passes. It was meant to fail, as it does for a folder that is not there. A test should assert that it answers 1 and
  names the folder. Until then have what runs it look for the names that it prints.
- A still too large for the device is refused only once the sketch has run: one of
  `size=(1440, 9000)` at a `pixel_ratio` of 2, on a device whose textures have 16384 pixels
  to a side, runs its body, makes all that is on it and is then told that its frame
  cannot be made. The size is known before. It was meant to be refused there. A test should
  assert that the body of such a sketch is not called. Until then keep the longer side times
  the `pixel_ratio` within what the refusal names.
- A session that a function under `@use_frame` ends, by `session.finish()`, has its
  cleanups run and then raises an `AttributeError` from the package. It was meant
  to end with that frame. A test should assert that `session.frame()` answers or
  says what to write, and that the cleanups ran once. Until then note in the
  function that it is over, and end it after the frame.
- A session that is over keeps the renderer of its scenes, with all that it has on the
  graphics device, until Python's collector comes round, since the things of a sketch
  hold each other in a ring. So a program that makes one session after another for
  its pictures holds several renderers at once. It was meant to let go of them at
  `session.finish()`. A test should assert that with `gc` disabled no `World` of a
  sketch with a scene is left once its session is finished and dropped. Until
  then call `gc.collect()` after each.
- A scene that has left the page of a session that goes on keeps its renderer in the same way,
  until Python's collector comes round. So a page that makes its stills one after another, each in
  a scene that takes the place of the last, holds one renderer for each. It was meant to let go of
  it in the frame that takes the scene away. A test should assert that with `gc` disabled a
  session that has shown five scenes in turn holds one `World`. Until then call `gc.collect()`
  after a scene is taken away.
- A guest receives through Syphon, on a Mac, and nowhere else. Its
  colour is taken to be multiplied by its alpha, which is how Syphon's
  publishers leave it.
- Saving changes the classes of the sketch's own file in place. A module
  beside it is read afresh instead, so an instance of one of its classes
  keeps its old code until a restart; and a file that now declares a
  sketch class under another name starts that class from `setup`. An
  enumeration in the file that names the same members with the same values
  stays the one it was, its methods too; of one that names others, a member
  held from before the save is none.
- A feed that a saved version opens only as a frame of it is made, in a row that a function
  under `@use_frame` brought about, is handed no line, since those are matched as the body has run. On an address that
  the version before still holds it warns that it did not open, and opens within a second
  once that has ended. It was meant to take the line over. A test should assert that
  of messages sent all the while each is heard once where such a row was there before the save too.
- A thing of the tree that is assigned to on another thread than the sketch's takes the value in
  silence, and a frame that is being made at that moment may show it, half show it or miss it. It was meant
  to refuse, as a signal does. A test should assert that `label.content = "on air"` on another thread raises
  `RuntimeError` naming the thread and `Feed`, and leaves `label.content` as it was.
- A signal that another thread both makes and reads there, while a computed or a drawing is being worked out
  on the sketch's thread, is taken for one that this follows, so it is worked out again as that changes.
  It was meant to follow what it read itself. A test should assert that a computed which waits while another
  thread makes a signal and reads it has among its sources only those that it read. Until then a thread keeps
  what is its own in plain values.
- A feed whose address names a group, `udp://239.255.0.77:9000`, holds the port and never
  joins the group, so nothing sent to it is heard, while `feed.open` is true and `feed.error`
  is `None`. It was meant to join, or to refuse the address. A test should assert that a
  datagram sent to the group on this machine is heard. Until then give `Feed` a source of the
  sketch's own whose socket joins.
- A source of an author's own has no way to say that it ended or failed, so `feed.open` is true
  until the feed is closed, over a thread that is no more too. It was meant to say, as it does of an address,
  whether messages can arrive, and `feed.error` why not. A test should assert that a source which says that it
  failed, in the way that is chosen for that, has `feed.open()` be false and `feed.error()` tell why in the
  next frame. Until then a message says so.
- In a sketch that is a function the classes of a module beside it are changed
  in place too, but any edit of such a module has the body run again, though
  only code that runs later was edited. A class written inside a function or
  inside another class is another at each run of the body, so a variable that
  holds one of its objects begins anew.
- What a body ran is told from its text. A function that it handed to
  `computed`, `canvas` or `use_frame` and also called itself is taken for one
  that runs later, and one it asked for by a text, `getattr(self, name)`, is not
  seen. What the body made of either then stands until a restart. So does what the
  body put in a variable by a function that a name only stands for, as with
  `fill = partial(scatter, dots)` and then `fill(9)`: an edit of that line has the
  body run again, and the dots go on as they were. It was meant to begin them anew,
  and a test should assert that there are 9. Until then call `scatter(dots, 9)`.
  A class that its base puts in a table, by `__init_subclass__` or a metaclass, is
  not seen to be in it either, so an edit of one that only the table names is put in
  place and what the body made of it stands; it was meant to have the body run again,
  as one that a decorator registers has.
- A variable that is another at every run, such as `name = random()` in the body or at the top
  of the file, is another while the body runs again, and takes up the value it had only after
  that. So what the body hands it to at once, a process that it starts or a file that it
  writes, has the new one, and a function that runs later reads the old. The two were meant to
  be one. A test should assert that after an edit of a colour in the body, what the body wrote
  down of such a variable is what a function under `@use_frame` reads. Until then make the
  value of something that stays, such as `os.getpid()` or a seed.
- What a version that failed did to an object of another package that is none of
  Python's own containers, an array or a `random.Random`, stays, as does what it drew
  on a `Graphics` or took from a generator, and what it added to a `Path` of a file beside the sketch that it had by way of a
  function or a list and not by its name. It was meant to be as it was before the
  save, and a test should assert that a generator the failed version took one item
  from gives that item next.
- An edited function that only later code calls has the body run again where a
  decorator over it made something else of it than `functools.cache` does or a
  function that calls it and holds nothing more, such as one that keeps what it
  answered in a dictionary, or an object of another package: that may have been made
  of what the function did before.
- Where the body runs again, an object that is none of the sketch's own classes
  and whose method was itself given to be called later, `canvas(chart.draw)`, begins
  anew, since that method is of the new one; one that a function reads by the name
  of its variable, has as a default argument or is bound to with `partial` goes on.
- A file beside the sketch that is imported only as the body or a later function runs is not found, `No module
  named 'ink'`, since the sketch's folder is looked in only while the tops of the files run. Where it is a part of
  a package that a top has imported, `import parts.ink` in the body, it is found, but it is not watched, and neither the next
  save nor a restart runs it again: the text it had when it was first
  imported stays until the program ends. Both were meant to be as any other that the sketch imports. A test
  should assert that a sketch whose body imports such a file opens, and that a save of the file changes the picture. Until
  then import it at the top of the file.
- A file beside the sketch goes on over a save with what it worked out from a setting of another package, where that is made otherwise
  in a way that no edited file says: by a function that was given the package, or in a `with` such as
  `localcontext`. So does what a cached function answered while something it goes by was otherwise for a time, where
  a method of an object or a function of another package did that. Both were meant to be worked out anew. A test should assert
  that a width a cached function worked out inside `with state.scaled(3)`, where `scaled` is a method that sets
  `self.scale` and puts it back, is another once the 3 is a 6. Until then give such a function what it goes by.
- A picture at the top of a file, `PHOTO = io.image("wall.png")`, is the one it was after a save, though another is in
  the file of that name by then: a name at the top goes on with its value while the line that begins it
  is the same. It was meant to be read anew. A test should assert that a save after `wall.png` was
  written again shows what is in it. Until then read it in the body or in a cached function, or restart. A `.gltf` that a
  cached function read stays as well where only a file that it names was written again.
- What a body gave to a member of an enumeration, `Way.UP.used = 1`, is there after every save, though the line
  that gave it is gone, since an enumeration that names what it did goes on as it is. It was meant to begin
  with what its file says. A test should assert that the member has what `__init__` gave it once the line is
  taken out. Until then keep such a thing in a dictionary by the member.
- What an edited file no longer says of a function or a class of another file is still so: a function
  that it gave to a `singledispatch` answers for its class after its `@wide.register` was taken out, and a class that was
  taken out of it, or that stands in the sketch's own file and was edited, is among the `__subclasses__()` of its base as it
  was. They were meant to be as in a sketch opened then. A test should assert that the picture is that of a fresh
  one after each of the three. Until then restart.
- A sketch that is watched is one picture for everyone who shows it, at the size told last. Two
  viewers of one address that show it at two sizes both have the size of whichever changed its view last,
  and one that has gone leaves its own behind until another tells of a view.
- The first frame of a watched sketch is drawn at its own `pixel_ratio`, since nobody can say how
  large it is shown before its size is known. What the device keeps by size it keeps for eight pictures more, so
  a sketch that then stands still holds the textures of that first size for as long as it does. They
  were meant to go with the size. A test should assert that after a change of view and one picture
  the device has no texture of the size before but the one that is still shown. Until then give a sheet too large for the device a
  `--pixel-ratio`.
- The live preview sends each frame to a browser or a window through
  the CPU: it shows a sketch as it is edited, not at the pace of a
  window that shares the sketch's device.
- A process that draws one sketch after another does not come back to the memory
  it began with. Dropping a `Session` frees the session at once, but the elements
  and values it made refer to one another and wait for Python's collector, and
  after a collection the process still holds much of what its largest still
  needed. A tall sheet drawn at a pixel ratio of two needs far more memory than
  its still holds while it is drawn. So the test that draws the still of every
  sketch in one process outgrows a machine of little memory before it ends, while
  the same sketches drawn a few to a process pass. What holds the memory is not
  found. A session that is dropped was meant to give back what it held. A test
  should assert that when a still is drawn, its session dropped and the same
  still drawn again, the process is no larger after the second than after the
  first.
