# A scene in a sketch that is a function

There a scene is an element of the page, and there is no `World` to make or to
hand it to. What `cuboid(...)`, `group(...)`, `directional_light(...)`,
`camera(...)` and `material(...)` answer is a thing, as what `box(...)` answers
is: it exists from then on, and what is assigned to it is what it shows. The
words are those above.

```python
from math import cos

from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box, row, text
from sigil.signals import Readable, computed
from sigil.world import camera, cuboid, directional_light, material, scene

INK, RED, GROUND = "#111111", "#e4002b", "#f5f5f2"


def cube(x: float, speed: float, color: str, scale: float | Readable[float] = 1.0):
    body = cuboid(1, 1, 1, position=(x, 0, 0), scale=scale, material=material(color, roughness=0.6))

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += 0.5 * speed * frame.delta
        body.rotation.y += speed * frame.delta

    return body


@sketch(size=(960, 540), capture_at=1.0)
def turning():
    time = use_time()
    size = computed(lambda: 1.25 - 0.35 * cos(1.2 * time()))

    return box(
        scene(
            cube(-1.3, 0.9, INK), cube(1.3, 0.6, RED, scale=size),
            directional_light((-1, -1.6, -1.2), intensity=9000),
            camera((0, 0, 7), fov=0.6),
            ambient_intensity=500, tonemap="neutral",
        ),
        row(
            text("Turning", font_weight=700),
            text("by 0.9 a second"),
            text(computed(lambda: f"by 0.6 a second, {size():.2f} across"), color=RED),
            justify_content="space-between", padding=(14, 32), border_top=(1, "solid", INK),
        ),
        background=GROUND, color=INK, font_family="Helvetica Neue", font_size=13,
    )
```

- **What is assigned**: `body.position`, `body.rotation`, `body.scale`,
  `body.quaternion`, `body.material` and `body.mesh`; every field of a light and
  of a camera, `lamp.intensity`, `seen.fov`; every field of a material,
  `body.material.color`; and of the scene all it states, `stage.exposure`,
  `stage.camera`, with every declaration of an element. A name one does not
  take and a value it cannot be are refused at the line that wrote them. What only
  the renderer finds wrong, such as a `quaternion` of four zeros, is refused by
  the name of the thing as the next picture is made: that thing alone stays as it was, and
  everything else assigned in the frame is shown from then on.
- **A place, a rotation and a scale are a `sigil.world.Vector3`**, whose `x`,
  `y` and `z` are read and assigned by themselves: `body.rotation.y += 0.1`. So
  are a light's `position` and what aims it, the `direction` of a directional light
  and the `target` of a spot light and of a rectangle, and a camera's `position`,
  `target` and `up`. The three turns of a `rotation` are in radians, about x, then
  y, then z as those stand in what holds the body: the turn about z is the last,
  and carries round what the two before it came to.
  `x, y, z = body.position` takes one apart, `body.scale = 1.5` is all three,
  `body.position += (1, 0, 0)` and `body.scale *= 1.1` change all three from what
  they are, and `body.quaternion` is the rotation as four numbers, read and assigned.
- **A signal or a computed goes wherever a value does**, `sphere(size)`,
  `lamp.intensity = computed(...)`, and for one part of a place:
  `body.rotation.y = angle` leaves x and z as they are written, and each of them is
  still assigned. The four of `body.quaternion = (0, 0, turned, 1)` are one turn,
  followed together. A plain value assigned over what is followed ends that, with
  one warning. A shape made from what changes is made anew each time that does; to
  make one larger, its `scale` is the cheaper word.
- **A material given to several bodies is shared**, so one assignment is on all of
  them. One read of a body that was given none is that body's own, and so is one
  that was made at the top of the file, which stays a value there.
- **Many of one body** are a body: `many = instances(sphere(0.1), places)` is
  assigned to, `many.scale = 2`, and takes a computed for the places. The body it was
  given is seen nowhere itself, so an assignment to that is refused, but for its
  material, which is theirs: `dot.material.color` and `many.material.color` are one.
- **What comes and goes** is what `each` and `when` answer, in the scene or in a
  group: `scene(each(names, ball), when(lit, lamp))`. A body stands in one place at
  a time, and one a component made ends with that component. One made in the body that
  has left may come back, as `computed(lambda: held if shown() else None)` has a
  group do with all that is in it, and may be held by a new group each time,
  `when(is_open, lambda: group(*bodies))`; while it is gone, nothing it follows is worked
  out. One that a signal takes from one group or scene and gives to another goes in
  one frame, in whatever order they were written. A scene holds its things
  whether or not it is seen itself. A light and a camera may stand in a group too, and are carried by it.
- **What is only not to be seen** is hidden: `visible=False` with the call of a
  body, a group or a light, `lamp.visible = False` later, or a signal, or a computed,
  of whose value the truth is asked. It draws nothing, casts no shadow, lights nothing,
  and the pointer and a ray go on to what is behind it, as if it were not there. A
  hidden group hides all that is in it, whatever that says of itself, but a camera,
  which sees from there all the same. *A lamp that is hidden and one that is not
  there*, below, tells it from what a condition leaves out.
- **The shadows a body has a part in** are said of the body: `cast_shadow=False` has it
  seen and cast none, whatever light has `shadows=True`, and `receive_shadow=False` has
  none fall on it, its own neither. A group says either for all that is in it, however
  deep, and what is in it may say otherwise for itself: the nearest that says `True` or
  `False` has it, and `None`, which is what each says until it is told, leaves it to the
  one around. Of many bodies it is said together, `instances(..., cast_shadow=False)`.
- **The camera** is the only one in the scene, or the one `camera=` names, which
  may stand in it, in another scene or in none: to look through one is not to
  hold it. With several and none named the scene is refused, and
  with none it is seen from `(0, 0, 5)`.
- **It fills what holds it**, as `width="100%"` and `height="100%"` say, and gives
  way beside others as any element does. Between a `left` and a `right` it is given
  `width="auto"`. Its `background` is an element's, a gradient among them, and
  lies behind the scene; `background=` the scene's own `environment` shows that. A
  border, a radius, `opacity`, `filter`, `classes` and a stylesheet are its as
  they are of a box. It has no children of the page: a text goes beside it.

| In a scene | When |
| --- | --- |
| a call of a shape, a light, a camera or a material | once, as the component it is in runs |
| an assignment | noted at once, and drawn with every other in the next picture; one in a function under `@use_frame` is in that very picture |
| the function of a computed that a thing follows | before a picture, if something it read has changed |
| `visible`, assigned or followed | like any other word: the next picture has the thing or has it no more, and `raycast` finds it or passes over it from the line after the assignment on |
| `cast_shadow` and `receive_shadow`, assigned or followed, of a body or of a group it is in | in the next picture, for which nothing is made anew |
| what a condition or a list let go | is out of the scene, and its component ended, in the frame it is gone from, whether or not the scene is seen |
| the picture | where something that was assigned or followed is another, or a material wears a drawing that goes on by itself |

So a scene that stands still is drawn once and kept, and in one of a thousand
bodies where one moves, one place is written. All that was assigned in a frame
reaches the renderer together, and two assignments to one body are one write of
where it is. Bodies of equal shapes share one mesh, and those of nothing stated
one material, so many of a kind cost what they are and not what each was called
with.

**A lamp that is hidden and one that is not there** look the same. What a condition
leaves out has ended: the component it came of is over, its functions of a frame and
its handlers with it, and when the condition holds again the component runs anew, with
new bodies, signals that start where they start, and its shapes and shadows made again
in that frame. What is hidden stands where it stood: its functions of a
frame go on running, what it follows is still followed, a drawing it wears is still
painted, `to_global`, `to_local` and `bounds` answer, `bounds` of the group it is in
goes round it too, and nothing is made when it is shown again. So `visible` is for what
blinks, comes and goes often, or is to be there without a wait; `when` is for what is
over, and for what would cost much while nobody sees it.

```python
from sigil import Frame, sketch, use_frame, use_time
from sigil.elements import box
from sigil.signals import computed
from sigil.world import cuboid, group, point_light, scene, sphere

@sketch(size=(640, 360), capture_at=1.2)
def beacon():
    time = use_time()
    lamp = group(sphere(0.12), point_light((0, 0, 0.6), intensity=120_000, shadows=True),
                 position=(0, 1, 0.6), visible=computed(lambda: time() % 1 < 0.5))
    blocks = [cuboid(0.7, 0.7, 0.7, position=(x, 0, 0)) for x in (-1.2, 0, 1.2)]

    @use_frame
    def turn(frame: Frame):
        for block in blocks:
            block.rotation.y += frame.delta

    return box(scene(lamp, *blocks, ambient_intensity=250), background="#101418")
```

A component that runs once is Solid's. That a scene is an element which fills its
parent, that a body is changed by hand in the function of a frame, and the words
`position`, `rotation` and `scale` with their parts are React Three Fiber's and
three.js's; CSS has no word for any of it. What is written there comes to something
else here in these:

- Two or three turns of a `rotation` together. three.js turns about x, y and z in
  the order `"XYZ"`, each about the axes that the ones before it have carried round:
  about axes that stand still that is z, then y, then x. The order here is the one it
  calls `"ZYX"`. One turn alone is the same in both, and so is a `quaternion`.
- A number given for a camera's `fov`, which is radians, as of every angle, and degrees there: write `"40deg"`.
- A light. A directional light is aimed by the `direction` its light goes, where
  there it shines from a `position` toward a `target`, and lights are stated in lux
  and lumens. There is no element for the light from all round, which is the
  scene's `ambient_intensity`.
- `visible` of a body or a group. A ray still meets there what it hides, and here it does
  not.
- `cast_shadow` and `receive_shadow`. Here a body does both until it is told not to, and a
  group says them for what it holds. There a body does neither until it is told to, and
  what a group says of them is of nothing.
- `body.mesh`, which is the shape alone, there the `geometry`. A mesh there is the
  shape with its material and its place, which here is the body.
- A plain value assigned over a signal, which ends the following, where a binding
  there would write over the value at its next change.

## Where the things of a scene are

A body in a group in a group stands where all of them take it. That is asked of the
body when it is needed, in a function under `@use_frame`:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.signals import computed, signal
from sigil.world import cuboid, directional_light, group, scene, sphere

@sketch(size=(640, 360), capture_at=1.0)
def reaching():
    ball = sphere(0.3, position=(1.4, 0, 0))
    arm = group(cuboid(1.4, 0.1, 0.1, position=(0.7, 0, 0)), ball)
    found = signal((0.0, 0.0, 0.0))

    @use_frame
    def turn(frame: Frame):
        arm.rotation.z += frame.delta
        found.set(ball.to_global())

    return box(scene(arm, directional_light((-1, -1, -2), intensity=9000)),
               text(computed(lambda: "{:.2f}, {:.2f}, {:.2f}".format(*found())), position="absolute", left=24, top=20),
               background="#f5f5f2")
```

- **`thing.to_global(point)`** is where a point of the thing's own space is in the
  scene, and with no point given where the thing itself is. A body and a group
  answer it. Of many of one body it is by the space all their places are in.
- **`thing.to_local(point)`** is the way back: a point of the scene as the thing has
  it. So what is to come to a point in a turned group is put at
  `holder.to_local(point)`.
- **`thing.bounds`** is the upright box in the scene round all of it, a `Box3`: `min`
  and `max`, its least corner and its greatest, `center` and `size`. That of a group
  goes round every body in it, however deep, and that of many of one body round all of
  them. A light and a camera take up no room, and a group in which nothing does is a
  point, where it stands. So a ground is laid at `figure.bounds.min[1]`, and
  `figure.bounds.center` is what a camera is turned to. One that is not `visible` is
  where it is all the same and is counted in, where an element with `display="none"` takes up
  nothing. `use_bounds` is of the things of the page and refuses these: a signal hands the
  answer on.

The scene itself is asked where on the page a point of it is seen, so that a label,
a line or a dial of the page sits on what stands in it:

```python
from math import cos, sin

from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.world import cuboid, directional_light, scene, sphere

@sketch(size=(640, 360), capture_at=1.0)
def labelled():
    moon = sphere(0.25)
    space = scene(cuboid(1, 1, 1), moon, directional_light((-1, -1, -2), intensity=9000))
    label = text("Moon", position="absolute", left=0, top=0, font_size=13)

    @use_frame
    def turn(frame: Frame):
        angle = 0.8 * frame.time
        moon.position = (6 * sin(angle), 0.3, -6 * cos(angle))
        x, y, in_front = space.project(moon.to_global())
        label.translate_x, label.translate_y = x + 24, y - 8
        label.opacity = 1 if in_front else 0

    return box(space, label, background="#f5f5f2")
```

The moon goes round behind the camera, which stands five units off, and its label
hides for as long as it is there.

- **`scene.project(point)`** is the point of the page where a point of the scene is
  seen: `x` and `y`, through the camera and then through the place and every transform
  of the scene's element, and `in_front`, whether it is before the camera and no
  nearer than its `near`. Of a point that is not `in_front`, `x` and `y` say nothing.
  One that is seen beside the element has its numbers all the same, and so has one
  that a body stands before.
- **`scene.ray(x, y)`** is the way back, and a point of the page is all that lies
  behind it: an `origin`, where the camera is, and a `direction` one unit long. With a
  camera that has no perspective it starts on the plane the camera is on, or on that
  of its `near` where that is under 0 and so behind it.

What is there, on that ray or on any other, is the third question:

```python
from sigil import Frame, sketch, use_frame
from sigil.elements import box, text
from sigil.signals import signal
from sigil.world import cuboid, directional_light, scene, sphere, torus

@sketch(size=(640, 360))
def pointed():
    bodies = [sphere(0.6, position=(-1.6, 0, 0), key="ball"), cuboid(1, 1, 1, key="block"),
              torus(0.5, 0.2, position=(1.6, 0, 0), rotation=(1.2, 0, 0), key="ring")]
    space = scene(*bodies, directional_light((-1, -1, -2), intensity=9000))
    over = signal("Nothing")

    @use_frame
    def point(frame: Frame):
        met = space.raycast(frame.pointer.x, frame.pointer.y) if frame.pointer.inside else []
        for body in bodies:
            body.material.color = "#e4002b" if met and met[0].body is body else "#c9c5ba"
        over.set(f"{met[0].body.key}, {met[0].distance:.2f} off" if met else "Nothing")

    return box(space, text(over, position="absolute", left=24, top=20), background="#f5f5f2")
```

- **`scene.raycast(x, y)`** is the bodies at a point of the page, those behind others
  among them, the nearest first. **`scene.raycast(origin, direction)`** is those that a
  ray from a point of the scene meets, which need not be a ray that is seen: what a
  body is about to run into, or what it stands on. `scene.raycast(*scene.ray(x, y))` is
  the first said as the second. Either is another list each time, as what `text_rects`
  answers is, so a signal that hands it on is made by `signal([], equals=eq)`.
- Each is an `Intersection`: `body`, `point`, where in the scene it is met, `distance`,
  how far along the ray that is in units of the scene, `normal`, which way the side
  that is met faces there, and `instance`, which of its places it is met at where it is
  many of one body, counted from 0, and `None` otherwise. The surface at `point` lies
  square to `normal`, so a ring turned that way lies on it.
- **A body is met where it would be seen** from where the ray starts: on the triangles
  that are drawn of it, on its front, and on its back where its material is
  `double_sided`. It is met once, where it is met first, and many of one body once for
  each of their places. What a material leaves out of the picture by its `alpha_mode`
  or its alpha is met all the same.
- **What is not shown is not met:** a body that is not `visible`, or is in a group that is
  not, one that a condition leaves out, or that a scale
  of 0 leaves no more than a line or a point of, and at a point of the page what is
  nearer than the camera's `near`. A body that a scale of 0 flattens one way, as
  `card.scale = (3, 2, 0)` does, is still drawn, and is met as any other. A
  scene that is not on the page, not displayed or flattened there answers an empty
  list, and so does a point that is beside the scene, off the page, or where a rounded
  corner of the scene or the `overflow` of a box round it cuts it off. An `opacity` of 0
  or a mask hides a scene and is not asked. Nor is what of the page lies over it:
  `page.elements_from_point(x, y)` says whether the scene is in front there.

They answer in units of the page, as `frame.pointer` does and as `left` and `top` of
what the outermost box holds do. In a box that stands elsewhere or is turned,
`holder.to_local(x, y)` has them as that counts.

A light and a camera have no space of their own. Their points are in that of what
holds them, so where a lamp in an arm is comes of `arm.to_global(lamp.position)`.

**An answer is true of what was written before that line,** by assignment or to a
signal, in the same function too, and no picture is waited for or made. That is so of
the camera and of the room the page gives the scene as well: asking after a write that
the layout reads has the page laid out. The
functions of a frame run in the order they were given, so what one asks holds what
those before it moved. The rows of an `each` or a `when` alone come and go when
those of the page do: after all these functions where one of them wrote the signal,
and before the first where a handler did. In a frame in which nothing is asked nothing is
worked out. The renderer counts in numbers of about seven digits, and so do the
answers: `0.1` comes back as `0.10000000149`. Asked in a computed or a drawing, any of
them is warned of with its line, since that is not run again as the thing moves.

What was written may be what cannot be, as where a computed that a `position` follows
raises. A question that depends on it is refused then, in the words the picture would
be, and any other is answered. Nothing stays noted of it: once it is put right, in the
same function or a later one, the next question is answered and the picture has nothing
wrong. Where it is not, the picture says so once and shows the thing as it was before,
and that is where it is from then on until it is written again.

**A thing that stands in no scene refuses,** and says where to ask: every one in the
body, since the scene holds it once that has returned, one that a condition leaves
out, and one whose component has ended. So does the body that was given to
`instances()`, for which what that answered is asked. A scene need not be seen for
its things to answer. One that a scale of 0 flattens is somewhere, but refuses
`to_local`, since no one point of it is there. `project` and `ray` are refused of a
scene that is not on the page, that has no room there, or that has several cameras and
is told of none, and `ray` of one that is flattened on the page. `raycast` is refused in
the body as they are, and in a frame finds nothing at a point of the page where the
scene is not. Along a ray it is refused of a scene whose component has ended.

CSS has no word for any of this. `bounds` is three.js's `Box3`, as
`new Box3().setFromObject(object)` makes one, and `to_global` and `to_local` are what the page's things
have for the same, where the scene is the page: three.js's `localToWorld` and
`worldToLocal`, and `getWorldPosition` where no point is given. `project` is its
`vector.project(camera)` and `ray` its `raycaster.setFromCamera(point, camera)`, which
React Three Fiber's sketches use, but in the page's own units, where there a frame
goes from -1 to 1 with y up. `raycast` is `raycaster.intersectObjects(scene.children)`
and its answer the `intersection` of three.js, with its `distance`, `point` and
`normal`, but that what is `object` there is `body` here, and `instanceId` is
`instance`. three.js answers a body seen from both sides once for each side it is met
on, and here it comes once.

## Known limits

- In a scene a body in a new row whose `position` follows a computed that raises is left
  out alone, but is reported once and no more, and the functions of that row are called all the
  same. It was meant to be told of for as long as it is left out, as on a page. A test should
  assert that ten frames later the status of the host names the row still.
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
- `scene.raycast(*scene.ray(x, y))` meets what stands nearer to the camera than its `near`, which is not seen and which `scene.raycast(x, y)`
  passes over. The two were meant to be one question. A test should assert that with a `near` of 0.1 and a sheet 0.05 before the
  camera both answer nothing. Until then ask by `x` and `y`, or leave out what is met at less than `near`.
