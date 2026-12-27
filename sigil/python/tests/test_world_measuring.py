"""Where the things of a scene are: asked of them when it is needed, true of all that was written before, with no picture."""

import math
import random
import warnings
from operator import eq
from pathlib import Path

import pytest

import sigil
from sigil import Graphics, Session, shapes, sketch, use_frame, use_time
from sigil.elements import box, canvas, text
from sigil.signals import computed, each, signal, when
from sigil.testing import mount
from sigil.world import camera, cuboid, group, instances, material, plane, point_light, quaternion, scene, sphere, torus
from sigil.world.values import _turned

SIZE = 64
SKETCHES = Path(__file__).resolve().parents[2] / "sketches"


def standing(body, size=(SIZE, SIZE)):
    """A session of a sketch whose function is ``body``, whose first frame has come."""
    session = Session(sketch(size=size, fps=10)(body))
    session.frame()
    return session


def held(*things, **settings):
    """The things of a scene that stands, with nothing drawn of it."""
    standing(lambda: scene(*[thing() for thing in things], **settings))


def near(point, by=1e-4):
    return pytest.approx(point, abs=by)


def by_hand(point, *places):
    """A point through places from the innermost out, each a position, a rotation and a scale."""
    for position, rotation, scale in places:
        scaled = tuple(part * larger for part, larger in zip(point, scale))
        point = tuple(part + moved for part, moved in zip(_turned(scaled, quaternion(*rotation)), position))
    return point


# -- where a thing is --------------------------------------------------------------


def test_a_body_three_groups_deep_is_where_the_product_of_their_places_takes_it_straight_after_an_assignment():
    seen = []

    def page():
        ball = sphere(0.2)
        inner = group(ball)
        middle = group(inner)
        outer = group(middle)

        @use_frame
        def move(frame):
            places = []
            for index, thing in enumerate((ball, inner, middle, outer)):
                thing.position = (1.0 + index, 0.5, -index)
                thing.rotation.y = 0.4 + index + frame.time
                thing.rotation.x = 0.3 * index
                thing.scale = (1.0, 1.2, 0.8 + 0.1 * index)
                places.append((tuple(thing.position), tuple(thing.rotation), tuple(thing.scale)))
            seen.append((ball.to_global(), by_hand((0, 0, 0), *places)))
            seen.append((ball.to_global((0.1, -0.2, 0.3)), by_hand((0.1, -0.2, 0.3), *places)))
            seen.append((outer.to_global((1, 0, 0)), by_hand((1, 0, 0), places[-1])))
            outer.position.x += 10
            x, y, z = seen[-3][0]
            seen.append((ball.to_global(), (x + 10, y, z)))

        return scene(outer)

    standing(page)
    assert len(seen) == 4
    for got, want in seen:
        assert got == near(want, 1e-5)


def test_a_point_taken_to_a_things_own_space_and_back_is_that_point():
    seen = []

    def page():
        ball = sphere(0.2, position=(1, 2, 3), rotation=(0.1, 0.2, 0.3), scale=(1, 2, 0.5))
        arm = group(ball, position=(0, 1, 0), rotation=(0, 0, 1.0))

        @use_frame
        def ask(frame):
            seen.append(ball.to_global(ball.to_local((4, 5, 6))))
            seen.append(arm.to_local(arm.position))

        return scene(arm)

    standing(page)
    assert seen == [near((4, 5, 6)), near((0, 0, 0))]


def test_what_a_thing_follows_is_where_it_is_as_the_signal_is_now():
    seen = []

    def page():
        across = signal(1.0)
        ball = sphere(0.2, position=(across, computed(lambda: across() * 2), 0))

        @use_frame
        def ask(frame):
            across.set(5.0)
            seen.append(ball.to_global())
            # A place some of whose parts follow is a point as well, by what they are now.
            seen.append(ball.to_global(ball.position))

        return scene(ball)

    standing(page)
    assert seen == [near((5, 10, 0)), near((10, 20, 0))]


def test_a_question_makes_no_picture_and_the_next_one_shows_what_was_asked_of(needs_device):
    def page(asks):
        ball = sphere(0.5, material=material("red", unlit=True))
        kept = scene(ball, camera((0, 0, 5)), background="black")

        @use_frame
        def move(frame):
            ball.position.x = frame.time * 3
            ball.material.color = "red" if frame.time < 0.05 else "lime"
            if asks:
                assert ball.to_global() == near((frame.time * 3, 0, 0))

        return kept

    def pixels(asks):
        session = Session(sketch(size=(SIZE, SIZE), fps=10)(lambda: page(asks)))
        return [bytes(session.frame(time).render("device").rgba8()) for time in (0.0, 0.1, 0.2)]

    asked, unasked = pixels(True), pixels(False)
    assert asked == unasked and len(set(asked)) == 3


def test_a_thing_that_stands_nowhere_is_refused_with_where_to_ask():
    refused = {}

    def page():
        ball = sphere(0.2, key="ball")
        one = sphere(0.1, key="one")
        many = instances(one, [(0, 0, 0), (1, 0, 0)])
        shown = signal(True)
        held = group(sphere(0.1), key="held")
        with pytest.raises(ValueError, match="stands in no scene: it does once the body has returned.*use_frame"):
            ball.to_global()

        @use_frame
        def ask(frame):
            with pytest.raises(ValueError, match=r"given to instances\(\).*many.to_global"):
                one.to_global()
            assert many.to_global((1, 0, 0)) == (1, 0, 0)
            assert held.to_global() == (0, 0, 0)
            shown.set(False)
            with pytest.raises(ValueError, match="held.*stands in no scene any more"):
                held.to_global()
            shown.set(True)
            assert held.to_global() == (0, 0, 0)
            ball.scale = (1, 0, 1)
            assert ball.to_global((5, 5, 0)) == (5, 0, 0)
            with pytest.raises(ValueError, match="a scale of 0 flattens"):
                ball.to_local((0, 0, 0))
            with pytest.raises(TypeError, match="a point is three numbers"):
                ball.to_global((1, 2))
            refused["asked"] = True

        return scene(ball, many, computed(lambda: held if shown() else None))

    standing(page)
    assert refused["asked"]


def test_a_body_whose_component_has_ended_is_refused_in_words_that_say_so():
    kept = {}

    def page():
        names = signal(["Vega", "Altair"])

        def ball(name):
            kept[name] = sphere(0.1, key=name, position=(len(name), 0, 0))
            return kept[name]

        @use_frame
        def ask(frame):
            if not frame.time:
                return
            # A list brings and takes its rows after the functions of a frame.
            assert kept["Vega"].to_global() == (4, 0, 0)
            names.set(["Altair"])
            assert kept["Altair"].to_global() == (6, 0, 0)

        return scene(each(names, ball))

    session = standing(page)
    session.frame(0.1)
    assert kept["Altair"].to_global() == (6, 0, 0)
    with pytest.raises(ValueError, match="Vega.*stands in no scene any more: its component has ended"):
        kept["Vega"].to_global()


def test_a_question_is_refused_where_something_written_of_what_it_is_of_is_and_the_picture_is_too():
    asked = []

    def page():
        ball = sphere(0.2, position=(1, 0, 0))
        beside = sphere(0.2, position=(2, 0, 0))
        within = group(beside)
        holder = group(ball, position=(0, 1, 0))
        stage = scene(holder, within, camera((0, 0, 5)))

        @use_frame
        def ask(frame):
            if not frame.time:
                return
            ball.position.x = 2
            ball.quaternion = (1e39, 0, 0, 1)
            for _ in range(2):
                for question in (ball.to_global, lambda: ball.to_local((0, 0, 0)), lambda: ball.bounds, lambda: holder.bounds,
                                 lambda: stage.raycast(32, 32), lambda: stage.raycast((0, 0, 5), (0, 0, -1))):
                    with pytest.raises(ValueError, match="sphere.*quaternion of four finite numbers"):
                        question()
                # What it says nothing of is answered.
                assert (holder.to_global(), beside.to_global()) == ((0, 1, 0), (2, 0, 0))
                assert within.bounds.center == (2, 0, 0) and stage.project((0, 0, 0)) == near((32, 32, True))
            holder.scale = computed(lambda: 1 / 0)
            with pytest.raises(RuntimeError, match="'scale'.*division by zero"):
                ball.to_global()
            asked.append(True)

        return stage

    session = standing(page)
    with pytest.raises(RuntimeError, match="'scale'.*division by zero") as refused:
        session.frame(0.1).render("device")
    assert asked and "quaternion of four finite numbers" in "".join(refused.value.__notes__)


def _wrong_for_a_moment(things):
    """Each way what is written may be wrong for a moment: how it becomes so, how it is mended, and a question it is of."""
    ball, arm, stage, dial, listed, eye = (things[name] for name in ("ball", "arm", "stage", "dial", "listed", "eye"))
    return {
        "a signal": (lambda: dial.set(0), lambda: dial.set(2), ball.to_global),
        "a place": (lambda: setattr(ball, "quaternion", (1e39, 0, 0, 1)), lambda: setattr(ball, "rotation", (0, 0, 0)), ball.to_global),
        "what holds it": (lambda: setattr(arm, "scale", computed(lambda: 1 / 0)), lambda: setattr(arm, "scale", 1), ball.to_global),
        "a camera": (lambda: setattr(eye, "far", 0.01), lambda: setattr(eye, "far", 100), lambda: stage.project((0, 0, 0))),
        "a list": (lambda: listed.set(None), lambda: listed.set([things["other"]]), lambda: arm.bounds),
        "a second place": (lambda: listed.set([ball]), lambda: listed.set([]), lambda: stage.raycast(1, 1)),
        "a material": (lambda: setattr(ball.material, "double_sided", computed(lambda: 1 / 0)),
                       lambda: setattr(ball.material, "double_sided", True), lambda: stage.raycast((0, 0, 5), (0, 0, -1))),
        "words of a material together": (lambda: (setattr(ball.material, "relief", things["drawing"]),
                                                 setattr(ball.material, "normal_texture", things["drawing"])),
                                         lambda: setattr(ball.material, "normal_texture", None),
                                         lambda: stage.raycast((0, 0, 5), (0, 0, -1))),
        "a shape": (lambda: setattr(ball, "mesh", computed(lambda: 1 / 0)), lambda: setattr(ball, "mesh", things["other"].mesh), lambda: arm.bounds),
    }


@pytest.mark.parametrize("wrong", ["a signal", "a place", "what holds it", "a camera", "a list", "a second place", "a material",
                                   "words of a material together", "a shape"])
@pytest.mark.filterwarnings("ignore:.*followed a signal, and the plain value")
@pytest.mark.parametrize("first", [True, False], ids=["in the first frame", "in a later one"])
def test_what_is_wrong_for_a_moment_is_said_of_a_question_then_and_of_no_picture_after(wrong, first, needs_device):
    def page(asks):
        dial, listed = signal(1), signal([])
        ball = sphere(0.5, position=(computed(lambda: 1 / dial()), 0, 0), material=material("red", unlit=True), key="ball")
        arm = group(ball, computed(lambda: [*listed()]), key="arm")
        eye = camera((0, 0, 5))
        stage = scene(arm, eye)
        spoil, mend, question = _wrong_for_a_moment({"ball": ball, "arm": arm, "stage": stage, "dial": dial, "listed": listed,
                                                     "eye": eye, "other": sphere(0.2, position=(-1, 0, 0)),
                                                     "drawing": Graphics(8, 8)})[wrong]

        @use_frame
        def happen(frame):
            if first is not bool(frame.time):
                question()
                spoil()
                for _ in range(2 if asks else 0):
                    with pytest.raises((RuntimeError, TypeError, ValueError)):
                        question()
                mend()
                if asks:
                    question()

        return stage

    pictures = []
    for asks in (False, True):
        session = Session(sketch(size=(SIZE, SIZE), fps=10)(lambda: page(asks)))
        for moment in (0, 0.1):
            picture = bytes(session.frame(moment).render("device").rgba8())
        pictures.append(picture)
    assert pictures[0] == pictures[1] and any(pictures[0])


# -- where it is seen --------------------------------------------------------------


def middle_of(pixels, size, red=200):
    """The middle of what is red in a picture, in units of the page."""
    width, _ = size
    found = [(at // 4 % width + 0.5, at // 4 // width + 0.5) for at in range(0, len(pixels), 4)
             if pixels[at] > red and pixels[at + 1] < 60]
    assert found
    return tuple(sum(part) / len(found) for part in zip(*found))


@pytest.mark.parametrize("settings", [dict(), dict(orthographic=5)])
def test_a_place_is_seen_on_the_pixels_of_the_page_where_the_body_there_is_drawn(settings, needs_device):
    size, seen = (240, 160), []

    def page():
        dot = sphere(0.12, position=(0.8, 0.3, -0.5), material=material("red", unlit=True))
        arm = group(dot, rotation=(0.2, 0.5, 0.1))
        stage = scene(arm, camera((1, 2, 6), **settings), position="absolute", left=70, top=20, width=120, height=100,
                      border=(3, "solid", "black"), padding=(4, 9, 2, 5), rotate=0.3, scale=0.9)

        @use_frame
        def ask(frame):
            arm.rotation.y += 0.7
            seen.append(stage.project(dot.to_global()))

        return box(stage, background="white")

    pixels = bytes(standing(page, size).frame().render("device").rgba8())
    x, y, in_front = seen[-1]
    assert in_front and (x, y) == pytest.approx(middle_of(pixels, size), abs=0.6)


def test_a_ray_through_where_a_point_is_seen_goes_through_the_point():
    asked = []

    def page():
        stage = scene(camera((1, 2, 6)), position="absolute", left=10, top=5, width=40, height=50, rotate=0.4)

        @use_frame
        def ask(frame):
            for point in ((0, 0, 0), (1, 0.5, -2), (-0.4, 0.3, 1.5)):
                x, y, _ = stage.project(point)
                asked.append((point, stage.ray(x, y)))

        return box(stage)

    standing(page)
    assert len(asked) == 3
    for point, (origin, direction) in asked:
        assert origin == near((1, 2, 6)) and math.hypot(*direction) == pytest.approx(1)
        along = sum((to - start) * way for to, start, way in zip(point, origin, direction))
        assert tuple(start + along * way for start, way in zip(origin, direction)) == near(point, 2e-4)


def test_how_it_is_seen_is_true_of_what_was_written_of_the_camera_and_the_element_before():
    seen = []

    def page():
        one, other = camera((0, 0, 5)), camera((0, 0, 5), orthographic=8)
        stage = scene(one, other, camera=one, position="absolute", left=0, top=0, width=40, height=40)

        @use_frame
        def ask(frame):
            seen.append(stage.project((0, 0, 0)))
            stage.left, stage.width = 10, 20
            seen.append(stage.project((0, 0, 0)))
            stage.camera = other
            seen.append(stage.project((1, 1, 0)))
            other.position.x = other.target.x = 1
            seen.append(stage.project((1, 1, 0)))
            stage.translate_y = 3
            seen.append(stage.project((1, 1, 0)))
            seen.append(stage.project((1, 1, 9)))

        return box(stage)

    standing(page)
    assert seen == [(20, 20, True), (20, 20, True), (25, 15, True), (20, 15, True), (20, 18, True), (20, 18, False)]


def test_what_is_found_under_a_pointer_that_rests_is_drawn_once(needs_device):
    drawn = []

    def page():
        met, marks = signal([], equals=eq), signal([], equals=eq)
        space = scene(sphere(1), plane(9, 9, position=(0, 0, -2)), camera((0, 0, 6)), width=SIZE, height=SIZE)

        @use_frame
        def ask(frame):
            met.set(space.raycast(frame.pointer.x, frame.pointer.y))
            marks.set([tuple(space.project(found.point)) for found in met.peek()])

        def mark(pen):
            drawn.append(met())
            for x, y, _ in marks():
                pen.circle(x, y, 2)

        return box(space, canvas(mark, position="absolute", inset=0))

    with mount(page, size=(SIZE, SIZE)) as shown:
        for x, met in ((SIZE / 2, 2), (2, 1)):
            shown.pointer(x, SIZE / 2)
            shown.advance()
            drawn.clear()
            shown.advance(5)
            assert not drawn
            shown.pointer(x + 1, SIZE / 2)
            shown.advance(5)
            found, = drawn
            assert len(found) == met


def test_what_a_scene_alone_is_asked_is_refused_off_the_page_with_no_word_of_the_box_it_would_have_there():
    asked = []

    def page():
        shows, space = signal(False), scene(sphere(1), camera((0, 0, 5)), width=20, height=20)

        @use_frame
        def ask(frame):
            for question in (lambda: space.project((0, 0, 0)), lambda: space.ray(1, 1)):
                with pytest.raises(ValueError, match="stands nowhere on the frame.*function under @use_frame, or once in one given to on_mount$"):
                    question()
            with pytest.raises(ValueError, match=r"stands nowhere on the frame.*read use_bounds\(thing\)"):
                space.bounds
            asked.append(True)

        with pytest.raises(ValueError, match="'raycast' is asked of.*function under @use_frame, or once in one given to on_mount$"):
            space.raycast(1, 1)
        return box(when(shows, lambda: box(space)))

    standing(page)
    assert asked == [True]


def test_a_scene_that_shows_nothing_refuses_to_say_where():
    asked = []

    def page():
        two = scene(camera((0, 0, 5)), camera((0, 0, 6)), width=20, height=20)
        none = scene(width=0, height=20)
        flat = scene(width=20, height=20, scale=0)
        with pytest.raises(ValueError, match="'project' is asked of .*stands nowhere on the frame"):
            flat.project((0, 0, 0))

        @use_frame
        def ask(frame):
            with pytest.raises(ValueError, match="2 cameras in it is told which one"):
                two.project((0, 0, 0))
            two.camera = two.content.standing()[1]
            assert two.project((0, 0, 0)).in_front
            with pytest.raises(ValueError, match="has no room on the page"):
                none.ray(0, 0)
            with pytest.raises(ValueError, match="flattened on the page"):
                flat.ray(0, 0)
            with pytest.raises(AttributeError, match=r"it is what a scene is asked, as in scene.project\(...\)"):
                flat.project = 3
            with pytest.raises(AttributeError, match="a box declares no 'project'"):
                box_.project((0, 0, 0))
            asked.append(True)

        box_ = box(two, none, flat)
        return box_

    standing(page)
    assert asked


# -- what a ray meets --------------------------------------------------------------


def test_a_ray_answers_the_bodies_it_meets_the_nearest_first_and_passes_over_what_is_not_shown():
    asked = []

    def page():
        shown = signal(True)
        far = sphere(1, position=(0, 0, -6), key="far")
        near_by = sphere(1, key="near")
        block = cuboid(1, 1, 1, key="between")
        between = group(block, position=(0, 0, -3))
        stage = scene(far, near_by, computed(lambda: between if shown() else None), camera((0, 0, 5)), width=64, height=64)

        def keys(*ray):
            return [met.body.key for met in stage.raycast(*ray)]

        @use_frame
        def ask(frame):
            met = stage.raycast((0, 0, 5), (0, 0, -1))
            assert [each.body for each in met] == [near_by, block, far] and met[0].point == near((0, 0, 1))
            assert (met[0].distance, met[0].normal, met[0].instance) == (near(4), near((0, 0, 1)), None)
            assert keys(32, 32) == keys((0, 0, 5), (0, 0, -2)) == ["near", "between", "far"]
            assert keys(*stage.ray(32, 32)) == ["near", "between", "far"]
            near_by.position.x = 3
            assert keys(32, 32) == ["between", "far"]
            shown.set(False)
            assert keys(32, 32) == ["far"]
            far.scale = 0
            assert keys(32, 32) == [] == keys((0, 0, 5), (0, 0, 1))
            asked.append(True)

        return box(stage)

    standing(page)
    assert asked


def test_a_ray_names_which_of_many_it_meets_and_a_material_seen_from_both_sides_is_met_on_its_back():
    asked = []

    def page():
        many = instances(sphere(0.5), [(-2, 0, 0), (0, 0, -4), (0, 0, 0)])
        sheet = plane(4, 4, position=(0, 0, -9), rotation=(0, math.pi, 0), material=material("red"))
        stage = scene(many, sheet)

        @use_frame
        def ask(frame):
            met = stage.raycast((0, 0, 5), (0, 0, -1))
            assert [(each.body, each.instance) for each in met] == [(many, 2), (many, 1)]
            sheet.material.double_sided = True
            back = stage.raycast((0, 0, 5), (0, 0, -1))[-1]
            assert back.body is sheet and back.instance is None and back.normal == near((0, 0, 1))
            sheet.material.double_sided = False
            assert len(stage.raycast((0, 0, 5), (0, 0, -1))) == 2
            asked.append(True)

        return stage

    standing(page).frame().render("device")
    assert asked


def test_a_body_that_a_scale_of_0_flattens_is_met_where_it_is_drawn_and_one_scaled_to_a_line_is_not(needs_device):
    red = material("red", unlit=True)
    made = []

    def page():
        bodies = [plane(1, 1, material=red), cuboid(1, 1, 1, material=red), sphere(0.6, material=red),
                  instances(plane(1, 1, material=red), [(0, 0, 0)], scale=[(1, 1, 0)])]
        within = group(plane(1, 1, material=red))
        things = [*bodies[:3], within]
        stage = scene(*bodies, within, camera((0, 0, 5)))
        made[:] = stage, things, [*bodies, within]
        return box(stage)

    with mount(page, size=(SIZE, SIZE)) as held_page:
        stage, scaled, every = made
        for shown in every:
            for thing in every:
                thing.position.x = 0 if thing is shown else 50
            for scale in ((1, 1, 0), 0, (1, 0, 0)):
                if shown in scaled:
                    shown.scale = scale
                flat = shown not in scaled or scale == (1, 1, 0)
                held_page.advance(1)
                assert (held_page.image().pixel(32, 32)[0] > 200) is flat
                met = stage.raycast(32, 32)
                assert [each.normal for each in met] == ([near((0, 0, 1))] if flat else [])


def test_at_a_point_of_the_page_only_what_the_scene_shows_there_is_met():
    asked = []

    def page():
        wall = plane(50, 50)
        stage = scene(wall, camera((0, 0, 5)), position="absolute", left=20, top=10, width=20, height=20, rotate=0.5)
        hidden = scene(plane(50, 50), width=20, height=20)

        @use_frame
        def ask(frame):
            met = stage.raycast(30, 20)
            assert met[0].body is wall and met[0].point == near((0, 0, 0))
            assert [len(stage.raycast(*point)) for point in ((21, 11), (30, 9), (60, 60), (31, 29.5))] == [0, 1, 0, 1]
            stage.camera = None
            wall.position.z = 4.95
            # It is nearer than the camera shows anything, and is there all the same.
            assert stage.raycast(30, 20) == [] and len(stage.raycast((0, 0, 5), (0, 0, -1))) == 1
            assert len(hidden.raycast(10, 10)) == 1
            hidden.display = "none"
            assert hidden.raycast(10, 10) == []
            hidden.display = "block"
            hidden.scale = 0
            assert hidden.raycast(10, 10) == []
            for wrong in ((1, (0, 0, 1)), ((0, 0, 5), 2)):
                with pytest.raises(TypeError, match=r"a point of the page, raycast\(x, y\), or a ray"):
                    stage.raycast(*wrong)
            with pytest.raises(ValueError, match="goes some way"):
                stage.raycast((0, 0, 5), (0, 0, 0))
            asked.append(True)

        return box(stage, hidden)

    standing(page)
    assert asked


@pytest.mark.parametrize("cut, shape", [
    ({"overflow": "hidden"}, {}),
    ({"overflow": "hidden", "border_radius": 14, "border_width": 3, "rotate": 0.4}, {"rotate": 0.3}),
    ({"overflow_x": "clip"}, {}),
    ({}, {"border_radius": 30, "border_width": 4, "padding": 3}),
    ({"scale": 0.7}, {"border_shape": shapes.star(5)}),
])
def test_a_body_is_met_at_a_point_of_the_page_only_where_nothing_cuts_the_scene_off(cut, shape, needs_device):
    made = []

    def page():
        wall = plane(50, 50, material=material("red", unlit=True))
        stage = scene(wall, camera((0, 0, 5)), position="absolute", left=-8, top=12, width=60, height=60, **shape)
        made[:] = [stage]
        return box(box(stage, position="absolute", left=10, top=6, width=40, height=40, **cut))

    with mount(page, size=(SIZE, SIZE)) as held_page:
        shown, seen = held_page.image(), 0
        for y in range(SIZE):
            for x in range(SIZE):
                part = shown.pixel(x, y)[3]
                # An edge is in part of the pixels it runs through.
                if part in (0, 255):
                    met = bool(made[0].raycast(x + 0.5, y + 0.5))
                    assert met is (part == 255), (x, y)
                    seen += met
        assert 200 < seen < SIZE * SIZE / 2
        assert made[0].raycast(-1, 20) == []


@pytest.mark.parametrize("point, named", [((math.nan, 5), "x"), ((5, math.inf), "y"), ((True, 5), "x"), ((5, 1e300), "y")])
def test_a_point_of_the_page_that_is_no_finite_number_is_refused_as_that_and_not_of_the_scene(point, named):
    asked = []

    def page():
        stage = scene(sphere(1), camera((0, 0, 5)))

        @use_frame
        def ask(frame):
            for question in (stage.raycast, stage.ray):
                with pytest.raises((TypeError, ValueError), match=f"'{named}'") as refused:
                    question(*point)
                assert "flattened" not in str(refused.value)
                asked.append(str(refused.value))

        return stage

    standing(page)
    assert len(asked) == 2 and asked[0] == asked[1]


def test_either_form_of_raycast_is_refused_in_the_body_and_a_frame_in_which_the_scene_is_off_the_page_meets_nothing():
    asked = []

    def page():
        shown = signal(False)
        stage = scene(sphere(1), camera((0, 0, 5)))
        for question in ((32, 32), ((0, 0, 5), (0, 0, -1))):
            with pytest.raises(ValueError, match="'raycast' is asked of .*ask in a function under @use_frame"):
                stage.raycast(*question)

        @use_frame
        def ask(frame):
            assert stage.raycast(32, 32) == []
            shown.set(True)
            assert len(stage.raycast(32, 32)) == 1
            asked.append(True)

        return box(computed(lambda: stage if shown() else None))

    standing(page)
    assert asked


def test_a_ray_through_a_scene_whose_component_has_ended_is_refused_and_a_point_of_the_page_finds_nothing_there():
    asked = []

    def page():
        on, made = signal(True), []

        def room():
            made.append(scene(plane(9, 9), camera((0, 0, 5))))
            return made[0]

        @use_frame
        def ask(frame):
            (stage,) = made
            if not frame.time:
                assert len(stage.raycast(32, 32)) == len(stage.raycast((0, 0, 5), (0, 0, -1))) == 1
                on.set(False)
                return
            assert stage.raycast(32, 32) == []
            with pytest.raises(ValueError, match="'raycast' is asked of .*whose component has ended.*in the component that made it"):
                stage.raycast((0, 0, 5), (0, 0, -1))
            asked.append(True)

        return box(when(on, room))

    session = standing(page)
    session.frame(0.1)
    session.frame(0.2)
    assert len(asked) == 2


def test_a_question_before_the_first_picture_leaves_a_material_its_drawings(needs_device):
    def page(asks):
        drawing = Graphics(8, 8)
        drawing.no_stroke()
        drawing.fill("lime")
        drawing.rect(0, 0, 8, 8)
        wall = plane(9, 9, material=material("white", color_texture=drawing, unlit=True))
        stage = scene(wall)

        @use_frame
        def ask(frame):
            if asks:
                assert stage.raycast(32, 32)[0].body is wall

        return stage

    asked, unasked = (bytes(standing(lambda: page(asks)).frame().render("device").rgba8()) for asks in (True, False))
    assert asked == unasked and asked[:4] == bytes((0, 255, 0, 255))


# -- what it takes up --------------------------------------------------------------


def test_the_box_of_a_group_holds_all_it_holds_after_one_of_them_moves():
    asked = []

    def page():
        one, other = cuboid(1, 1, 1), sphere(0.5, position=(2, 0, 0))
        inner = group(other, point_light(position=(0, 90, 0)))
        outer = group(one, inner)
        nothing = group(position=(3, 4, 5))
        many = instances(cuboid(1, 1, 1), [(-4, 0, 0), (4, 0, 0)])

        @use_frame
        def ask(frame):
            assert (outer.bounds.min, outer.bounds.max) == (near((-0.5, -0.5, -0.5)), near((2.5, 0.5, 0.5)))
            other.position.y = 3
            assert outer.bounds == inner.bounds._replace(min=(-0.5, -0.5, -0.5))
            assert (other.bounds.center, other.bounds.size) == (near((2, 3, 0)), near((1, 1, 1)))
            inner.scale = (1, 2, 1)
            outer.position.x = 10
            assert outer.bounds.max == near((12.5, 7, 0.5))
            one.rotation.z = math.pi / 4
            assert one.bounds.size == near((math.sqrt(2), math.sqrt(2), 1))
            assert nothing.bounds == ((3, 4, 5), (3, 4, 5)) and nothing.bounds.size == (0, 0, 0)
            assert many.bounds.size == (9, 1, 1)
            with pytest.raises(AttributeError, match="'bounds' of .* is what it takes up"):
                one.bounds = ((0, 0, 0), (1, 1, 1))
            asked.append(True)

        with pytest.raises(ValueError, match="'bounds' is asked of .*stands in no scene"):
            one.bounds
        return scene(outer, nothing, many)

    standing(page)
    assert asked


# -- after anything happened -------------------------------------------------------

NAMES = ("ball", "box", "sheet", "ring", "dots")


def pieces():
    """A body of each name, as a component would make them."""
    return {"ball": sphere(0.5, key="ball"), "box": cuboid(0.6, 0.8, 1.0, key="box"), "sheet": plane(1.2, 0.7, key="sheet"),
            "ring": torus(0.6, 0.15, key="ring"),
            "dots": instances(sphere(0.2), [(-0.5, 0, 0), (0.5, 0.2, 0.1)], key="dots")}


def place(thing, state):
    thing.position, thing.rotation, thing.scale = state


def answers(stage, things):
    """What every thing says of where it is, by its name, or that it stands nowhere."""
    told = {}
    for name, thing in things.items():
        try:
            told[name] = thing.to_global((0.1, 0.2, 0.3)), thing.bounds
        except ValueError as problem:
            told[name] = "nowhere" if "stands in no scene" in str(problem) else str(problem)
    told["seen"] = stage.project((0.4, -0.3, 0.5))
    told["under"] = stage.ray(20, 30)
    told["met"] = [(met.body.key, *met[:3], met.instance) for y in range(4, 64, 14) for met in stage.raycast(24, y)]
    return told


def afresh(places, top, within):
    """What a scene made at once of the same things in the same places answers."""
    told = {}

    def page():
        things = pieces()
        arm = group(*[things[name] for name in within], key="arm")
        for name, state in places.items():
            place(arm if name == "arm" else things[name], state)
        stage = scene(*[things[name] for name in top], arm, camera((0, 0, 6)))

        @use_frame
        def ask(frame):
            told.update(answers(stage, {**things, "arm": arm}))

        return stage

    standing(page)
    return told


@pytest.mark.parametrize("seed", range(8))
def test_after_any_history_every_answer_is_that_of_a_scene_made_afresh(seed):
    chance = random.Random(seed)
    asked = []

    def somewhere():
        return (tuple(chance.uniform(-1.5, 1.5) for _ in range(3)), tuple(chance.uniform(-4, 4) for _ in range(3)),
                tuple(chance.uniform(0.6, 1.4) for _ in range(3)))

    def page():
        things, top, within = pieces(), signal([]), signal([])
        arm = group(computed(lambda: [things[name] for name in within()]), key="arm")
        stage = scene(computed(lambda: [things[name] for name in top()]), arm, camera((0, 0, 6)))
        places = {name: somewhere() for name in (*NAMES, "arm")}
        for name, state in places.items():
            place(arm if name == "arm" else things[name], state)

        @use_frame
        def happen(frame):
            for _ in range(chance.randint(1, 5)):
                if chance.random() < 0.5:
                    name = chance.choice(list(places))
                    places[name] = somewhere()
                    place(arm if name == "arm" else things[name], places[name])
                else:
                    shown = chance.sample(NAMES, chance.randint(0, len(NAMES)))
                    cut = chance.randint(0, len(shown))
                    top.set(shown[:cut])
                    within.set(shown[cut:])
                if chance.random() < 0.7:
                    asked.append((answers(stage, {**things, "arm": arm}), dict(places), top(), within()))

        return stage

    session = Session(sketch(size=(SIZE, SIZE), fps=10)(page))
    for step in range(6):
        session.frame(step / 10)
    assert len(asked) > 5
    for told, *state in asked:
        assert told == afresh(*state)


# -- in a sketch that runs ---------------------------------------------------------


def test_the_bulb_of_arms_function_is_where_the_turns_of_its_nine_holders_put_it(needs_device):
    with mount(sigil.load(SKETCHES / "arms_function.py"), pixel_ratio=0.25) as page:
        bulb = page.find(selector="sphere")
        seen = []
        for _ in range(2):
            page.advance(seconds=2.6)
            seen.append(bulb.to_global())
            # The page reckons the bulb's place from the mark on the paper and from none of the turns, and
            # says how far the scene's answer for the bulb is from it.
            assert "The light from its place, now 0.0 mm" in " ".join(page.words().split())
        # The lamp has gone on between the two readings, so the answer is not of a thing that stands still.
        assert math.dist(*seen) > 0.05


def test_point_and_press_lists_what_is_on_the_line_of_the_pointer_the_nearest_first(needs_device):
    with mount(sigil.load(SKETCHES / "point_and_press.py"), pixel_ratio=0.25) as page:
        yard = page.find(key="yard", selector="scene")
        for place in ((690, 569), (665, 719), (690, 519)):
            page.pointer(*place)
            page.advance(2)
            met = [found for found in yard.raycast(*place) if found.body.key == "pegs"]
            assert met and [found.distance for found in met] == sorted(found.distance for found in met)
            said = " ".join(page.words().split())
            assert f"from the eye to peg {met[0].instance + 1}" in said
            listed = [said.index(f"{number} peg {found.instance + 1} {found.distance:.2f}") for number, found in enumerate(met, 1)]
            assert listed == sorted(listed)
        # A pointer beside the picture points at nothing, and after three seconds the stand-in does again.
        page.pointer(1200, 40)
        page.advance(2)
        assert "from the eye to nothing" in " ".join(page.words().split())
        page.advance(seconds=3.2)
        assert "from the eye to nothing" not in " ".join(page.words().split())


def test_a_question_asked_in_a_computed_or_a_drawing_is_warned_of_once_for_each_line():
    def page():
        time = use_time()
        ball = sphere(0.2, position=(1, 0, 0))
        space = scene(ball, camera((0, 0, 5)), width=64, height=40, flex_shrink=0)
        asked = [lambda: ball.to_global(), lambda: ball.bounds,
                 lambda: space.project((0, 0, 0)),
                 lambda: space.raycast((0, 0, 5), (0, 0, -1)), lambda: space.raycast(1, 1)]

        def said(question):
            return text(computed(lambda: str(question() if time() else "")))

        @use_frame
        def ask(frame):
            for question in asked:
                question()

        return box(space, *[said(question) for question in asked])

    with warnings.catch_warnings(record=True) as told:
        warnings.simplefilter("always")
        session = standing(page)
        for at in range(1, 4):
            session.frame(at / 10)
    assert [str(each.message).split(" is asked inside the function of a computed")[0] for each in told] == [
        "'to_global' of sphere()", "'project' of <scene with 2 children>", "'raycast' of <scene with 2 children>"]
    assert all("ask in a function under @use_frame, and hand the answer on by a signal" in str(each.message)
               and "use_bounds" not in str(each.message) for each in told)


def test_a_body_that_is_not_visible_has_its_bounds_and_is_in_those_of_its_group():
    asked = []

    def page():
        seen, hidden = cuboid(1, 1, 1), cuboid(1, 1, 1, position=(5, 0, 0), visible=False)
        both = group(seen, hidden)

        @use_frame
        def ask(frame):
            asked.append((hidden.bounds.min, both.bounds.max))

        return scene(both)

    standing(page)
    assert asked == [(near((4.5, -0.5, -0.5)), near((5.5, 0.5, 0.5)))]
