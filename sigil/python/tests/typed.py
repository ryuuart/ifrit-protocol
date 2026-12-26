# pyright: standard, reportUnnecessaryTypeIgnoreComment=true
"""What a type checker, and so an editor, is to make of the package. ``test_typing.py`` has one read this file; nothing runs it.

A line that is right is here with the type the checker is to find,
``assert_type(value, type)``. A line it must refuse ends in ``# pyright:
ignore[rule]`` with the rule it is refused by, and is an error where the
checker does not refuse it.
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Callable, Collection
from math import sin
from typing import Any, Unpack, assert_type

import sigil
from sigil import Context, Frame, Graphics, Path, Transform, effect, on_cleanup, on_mount, sketch, use_bounds, use_frame, use_time
from sigil.arrange import Rectangle
from sigil.elements import Element, Placed, Shadow, Tree, box, canvas, rule, ruby, span, text
from sigil.elements.computed_style import ComputedStyle
from sigil.elements.keywords import PieceKeywords
from sigil.events import PointerEvent, WheelEvent
from sigil.feed import Feed, Message
from sigil.finishing import FOIL, INK, Finish, sheet
from sigil.signals import Computed, Readable, Signal, Watcher, access, computed, each, error_boundary, signal, untrack, when
from sigil.testing import Mounted, mount
from sigil.text import TabStop, TextLayout
from sigil.world import (
    Body, Box3, Group, Intersection, Vector3, camera, cuboid, directional_light, environment, fit_camera, group, instances,
    material, point_light, scene, sphere,
)


# What a thing hears


@sketch
def heard() -> Element:
    count = signal(0)

    def press(event: PointerEvent) -> None:
        event.stop_propagation()

    def turn(event: WheelEvent) -> None:
        count.set(int(event.delta_y))

    button = box(on_click=lambda: count.set(0), on_pointer_down=press, on_wheel=turn, on_key_down=lambda event: print(event.key))
    box(on_click=lambda event: assert_type(event, PointerEvent), on_wheel=lambda event: assert_type(event, WheelEvent))
    box(on_click=lambda event: event.wide)  # pyright: ignore[reportAttributeAccessIssue]
    cuboid(1, 1, 1, on_click=lambda event: assert_type(event.point, tuple[float, float, float] | None))
    group(on_pointer_enter=press)
    button.on_click = lambda event: assert_type(event, PointerEvent)
    button.on_click = None
    button.on_click = 3  # pyright: ignore[reportAttributeAccessIssue]
    button.on_clicked = press  # pyright: ignore[reportAttributeAccessIssue]
    ball = sphere(1)
    ball.on_wheel = turn
    ball.on_key_down = turn  # pyright: ignore[reportAttributeAccessIssue]
    return button


# A sketch


@sketch(size=(640, 360), capture_at=1.5, tags=("Motion/Clocks",))
class Seconds:
    context: Context

    def setup(self) -> None:
        self.presses = signal(0)
        self.seconds = computed(lambda: int(self.context.clock.time))
        assert_type(self.presses, Signal[int])
        assert_type(self.seconds, Computed[int])

    def update(self) -> None:
        if self.context.pointer.just_pressed:
            self.presses.set(self.presses() + 1)
        self.presses.set("one")  # pyright: ignore[reportArgumentType]

    def draw(self) -> Element:
        time = self.context.clock.time
        assert_type(time, float)
        assert_type(self.seconds(), int)
        assert_type(self.context.size.width, float)
        assert_type(self.context.pointer.pressed, bool)
        self.context.clock.tine  # pyright: ignore[reportAttributeAccessIssue]
        return box(
            text(f"{self.seconds()} seconds"),
            box(width=280 + 200 * sin(time), height=12, background="#efb87e"),
            background="#101820", padding=40,
        )


# The decorator hands back what it was given, a class or a function, with its settings or bare.
assert_type(Seconds(), Seconds)
assert_type(Seconds().seconds, Computed[int])


@sketch
class Bare:
    count = 3


assert_type(Bare().count, int)


@sketch
class Reads:
    def setup(self) -> None:
        self.feed = Feed("udp://:9000")

    def update(self) -> None:
        if self.feed.error:
            print(self.feed.latest.origin if self.feed.latest else self.feed.url)
        assert_type(self.feed.read(), list[Message])
        if self.feed.dropped > 0:
            print(self.feed.received - self.feed.undecodable)


@sketch(size=(640, 360))
def page() -> Element:
    time = use_time()
    assert_type(time, Readable[float])
    assert_type(time(), float)
    on_cleanup(lambda: None)

    @on_cleanup
    def close() -> None:
        pass

    def swing(pen: Graphics) -> None:
        pen.circle(pen.width / 2 + 140 * sin(time()), 60, 30)

    time.set(0.0)  # pyright: ignore[reportAttributeAccessIssue]
    on_cleanup(3)  # pyright: ignore[reportArgumentType]

    @effect(time)
    def act(now: float, before: float | None) -> Callable[[], None]:
        return close

    assert_type(act(1.0, None), Callable[[], None])
    effect(time, lambda now, before: assert_type(now, float) and assert_type(before, float | None), defer=True)
    effect(time, lambda now: print(now))
    effect(time, close)
    effect(time, lambda one, two, three: None)  # pyright: ignore[reportArgumentType]
    effect(3, print)  # pyright: ignore[reportArgumentType]

    def broken(error: Exception, try_again: Callable[[], object]) -> Element:
        return box(text(f"{error}"), on_click=try_again)

    assert_type(error_boundary(lambda: box(), broken), Computed[Computed[Any] | None])
    error_boundary(lambda: box(), lambda error, try_again: box(assert_type(error, Exception).__notes__, on_click=try_again))
    error_boundary(lambda: box(), lambda error: text(str(error)))
    error_boundary(lambda: box(), lambda: text("gone"))
    error_boundary(lambda: box(), lambda one, two, three: None)  # pyright: ignore[reportArgumentType]
    error_boundary(lambda name: box(), lambda: None)  # pyright: ignore[reportArgumentType]
    box(error_boundary(lambda: box(), lambda: None))

    @on_mount
    def fit() -> None:
        pass

    on_mount(lambda now: None)  # pyright: ignore[reportArgumentType]

    feed = Feed("udp://:9000", on_message=lambda message: assert_type(message, Message).data)
    assert_type(feed.latest(), Message | None)
    assert_type(feed.open(), bool)
    assert_type(feed.received() + feed.dropped() + feed.undecodable(), int)
    text(feed.error)
    Feed(lambda arrive: lambda: arrive(1), on_message=close)
    Feed(3)  # pyright: ignore[reportArgumentType]
    assert_type(feed.listen(print), Callable[[], None])
    Feed("udp://:9000", on_message=lambda one, two: None)  # pyright: ignore[reportArgumentType]
    return box(text("Hello", font_size=32), canvas(swing, height=120), rotate=time)


assert_type(page(), Element)


@sketch
def moving() -> Element:
    level = signal(0.5)
    dot = box(width=10)
    at = use_bounds(dot)
    assert_type(at, Readable[Rectangle])
    assert_type(at().width, float)
    dot.height = computed(lambda: at().width / 2)

    @use_frame
    def follow(frame: Frame) -> None:
        assert_type(frame.time, float)
        assert_type(frame.delta, float)
        assert_type(frame.size.width, float)
        assert_type(frame.pointer.pressed, bool)
        assert_type(frame.keys.pressed("a"), bool)
        dot.translate_x = 5 * frame.time
        dot.width = level
        dot.repaint()
        assert_type(dot.bounds, Rectangle)
        assert_type(dot.shape, Path)
        assert_type(dot.place.width, float)
        assert_type(dot.place.inner, Rectangle)
        assert_type(dot.text, TextLayout)
        assert_type(dot.text_rects(0, 1), list[Rectangle])
        assert_type(dot.measure(120), tuple[float, float])
        look = dot.computed_style
        assert_type(look, ComputedStyle)
        assert_type(look.width, float)
        assert_type(look.padding_left, float)
        assert_type(look.opacity, float | Any)
        assert_type(look.background, Any)
        red, green, _, _ = look.background
        dot.border_color = look.background
        look.width = 5  # pyright: ignore[reportAttributeAccessIssue]
        look.backgroud  # pyright: ignore[reportAttributeAccessIssue]
        assert_type(dot.parent, Element | None)
        assert_type(dot.to_local(1, 2), tuple[float, float])
        assert_type(dot.to_global(1, 2), tuple[float, float])
        assert_type(dot.contains_point(1, 2), bool)
        assert_type(dot.intersects(dot), bool)
        assert_type(dot.elements_from_point(1, 2), list[Element])
        dot.intersects((0, 0, 1, 1))  # pyright: ignore[reportArgumentType]
        frame.time = 3  # pyright: ignore[reportAttributeAccessIssue]
        frame.tine  # pyright: ignore[reportAttributeAccessIssue]

    @use_frame(time_step=1 / 240)
    def step(frame: Frame) -> None:
        pass

    step(3)  # pyright: ignore[reportArgumentType]
    use_frame(3)  # pyright: ignore[reportArgumentType]
    use_frame(lambda frame: None)
    use_frame(lambda: None)  # pyright: ignore[reportArgumentType]
    use_frame(time_step="fast")  # pyright: ignore[reportArgumentType]
    assert_type(dot.shape.transformed(lambda x, y: (x + y / 2, 0), step=2), Path)
    dot.shape.transformed(Transform.rotate(1)).transformed((1, 0, 0, 1, 5, 5))
    dot.shape.transformed(lambda x: x)  # pyright: ignore[reportArgumentType]
    return dot


@sigil.sketch(time_step=1 / 30, duration=None, name="named")
class Named:
    pass


sketch(sise=(640, 360))  # pyright: ignore[reportCallIssue]
sketch(size=640)  # pyright: ignore[reportArgumentType]
sketch(size=(640, 360))(lambda: None)  # pyright: ignore[reportArgumentType]


# What an element is given and changed by


def card(title: str, **declared: Unpack[PieceKeywords]) -> Element:
    return box(text(title), **{"padding": 12, **declared})


SHARED = dict(width=64, color="red", padding=(4, 8), box_shadow=Shadow(0, 2))
box(**SHARED, key="one", classes="card")
card("Level", width=240, key="level", classes={"lit": True})
card("Level", widht=240)  # pyright: ignore[reportCallIssue]


def assigned(level: Readable[float]) -> None:
    dot = box(width=10)
    assert_type(dot.width, float | Any)
    assert_type(dot.color, str | Any)
    assert_type(dot.padding, Any)
    dot.width += 5
    dot.opacity = level
    dot.opacity = None
    dot.display = "none"
    dot.display = computed(lambda: "none" if level() > 0.5 else "flex")
    dot.padding = [level, "1em"]
    dot.flex = 1
    dot.flex = "1 auto"
    dot.flex = (level, 0, "50%")
    dot.box_shadow = [Shadow(0, 2), Shadow(0, 8, 12)]
    dot.classes = ["dot", {"loud": level}]
    dot.stylesheet = rule(".dot", width=20)
    dot.content = level
    dot.widht = 5  # pyright: ignore[reportAttributeAccessIssue]
    dot.display = "hidden"  # pyright: ignore[reportAttributeAccessIssue]
    dot.width = [1, 2]  # pyright: ignore[reportAttributeAccessIssue]
    dot.opacity = "half"  # pyright: ignore[reportAttributeAccessIssue]
    dot.box_shadow = 3  # pyright: ignore[reportAttributeAccessIssue]
    dot.bounds = (0, 0, 1, 1)  # pyright: ignore[reportAttributeAccessIssue]
    dot.kind.nome  # pyright: ignore[reportAttributeAccessIssue]


def typeset(word: Element, ink: Readable[str]) -> None:
    assert_type(word.horizontal_scale, float | Any)
    assert_type(word.hyphenate_limit_lines, float | Any)
    assert_type(word.text_transform, str | Any)
    word.text_decoration_style = "wavy"
    word.text_decoration_color = ink
    word.text_decoration_thickness = 2
    word.font_style = "oblique 12deg"
    word.hyphenate_limit_lines = 2
    word.tab_stops = [120, "12em", (300, "right", "."), TabStop(400)]
    word.justification_limits = dict(word_spacing=(0.8, 1.4))
    word.mojikumi = {("ideographs", "letters"): 0.5}
    word.hanging_marks = {"-": (0, 0.5), ".": 0.5}
    word.content = ["to ", ruby("東京", "とうきょう", ruby_align="center"), span("2", vertical_align="super")]
    word.text_decoration_style = "wavey"  # pyright: ignore[reportAttributeAccessIssue]
    word.tab_stops = 120  # pyright: ignore[reportAttributeAccessIssue]
    word.mojikumi = {"ideographs": 0.5}  # pyright: ignore[reportAttributeAccessIssue]
    word.vertical_align = "super"  # pyright: ignore[reportAttributeAccessIssue]
    text("2", vertical_align="super")  # pyright: ignore[reportCallIssue]
    span("2", vertical_aline="super")  # pyright: ignore[reportCallIssue]
    ruby("東京", "とうきょう", ruby_aline="center")  # pyright: ignore[reportCallIssue]


# What is read by calling it


def meter(name: str, level: Readable[float]) -> Element:
    assert_type(level(), float)
    level.set(0.5)  # pyright: ignore[reportAttributeAccessIssue]
    return box(text(name), box(width=computed(lambda: f"{level():.0%}"), height=8))


def loud(words: str | Readable[str], times: float | Readable[float] = 1) -> Element:
    assert_type(access(words), str)
    assert_type(access(times), float)
    return text(computed(lambda: access(words).upper()), opacity=times)


def listing(names: Readable[Collection[str]]) -> int:
    return len(names())


def raising(problem: Callable[[], float]) -> None:
    pass


loudness = signal(0.5)
count = signal(3)
names = signal(["Red", "Green"])
assert_type(loudness, Signal[float])
assert_type(names(), list[str])
assert_type(computed(lambda: loudness() > 0.8), Computed[bool])


@computed
def louder() -> float:
    return max(loudness(), 0.1)


assert_type(louder, Computed[float])


@computed(equals=lambda before, new: abs(before - new) < 0.1)
def nearly() -> float:
    return loudness()


assert_type(nearly, Computed[float])
assert_type(signal(0.5, equals=False), Signal[float])
assert_type(signal(0.5, equals=lambda before, new: before.is_integer() and new > 1), Signal[float])
assert_type(computed(lambda: [1.5], equals=lambda before, new: len(before) == len(new)), Computed[list[float]])
assert_type(untrack(lambda: loudness() > 0.8), bool)
assert_type(untrack(names), list[str])
signal(0.5, equals=True)  # pyright: ignore[reportArgumentType]

meter("A signal", loudness)
meter("A computed", louder)
meter("One of whole numbers", count)
meter("One of whole numbers", computed(lambda: count() * 2))
loud("plain")
loud(signal("live"), count)
assert_type(access(count), int)
assert_type(access("plain"), str)
assert_type(access(None), None)
loud(3)  # pyright: ignore[reportArgumentType]
listing(names)
listing(computed(lambda: ("Red", "Green")))
raising(loudness)

# A child that is followed, as it is and among others in what one answers
assert_type(box(computed(lambda: text("Open") if count() else None), names), Element)
assert_type(computed(lambda: [text(name, key=name) for name in names()]), Computed[list[Element]])

# A condition of a class, and rules that come and go
box(classes=["disc", {"loud": louder, "some": count, "plain": True}],
    stylesheet=[[rule(".disc", width=20)], computed(lambda: [rule(".loud", opacity=1)] if count() else None), None])

# A list and a condition, whose components are handed items of the type the collection holds


def track(name: str) -> Element:
    return text(name)


assert_type(each(names, track), Computed[list[Computed[Any]]])
each(names, lambda name, place: text(name.upper(), computed(lambda: place() + 1)))
each(names, lambda name, place: text(place.tiny()))  # pyright: ignore[reportAttributeAccessIssue]
each(names, lambda name, place, more: text(name))  # pyright: ignore[reportArgumentType]


def numbered(name: str, place: Readable[int], height: float = 20) -> Element:
    return text(name, translate_y=computed(lambda: height * place()))


def coloured(name: str, place: Readable[int]) -> Element:
    return text(name, color=["red", "green"][assert_type(place.peek(), int) % 2])


each(names, coloured)


def scaled(name: str, height: float = 20) -> Element:
    return text(name, height=height)


each(names, numbered)
each(names, scaled)
each(names, each)  # pyright: ignore[reportArgumentType]
assert_type(when(louder, lambda: text("Loud")), Computed[Computed[Any] | None])
box(each(names, lambda name: text(name.upper())), each({"Red": 1}.items(), lambda item: text(item[0].upper(), item[1] + 1)))
each(computed(lambda: range(3)), lambda index: box(width=index * 2))
each(names, lambda name: text(name.tiny()))  # pyright: ignore[reportAttributeAccessIssue]
each(names, track, fallback=lambda: text("Nothing"))
each(names, track, fallback=text("Nothing"))  # pyright: ignore[reportArgumentType]
awaited: Signal[list[str] | None] = signal(None)
each(awaited, track)
each(awaited, lambda name: text(name.upper()))
each(None, track)
each({"Red": 1}, track)
each({"Red": 1}.keys(), track)
each({1: "Red"}.values(), track)
each(computed(lambda: {"Red": 1}.items()), lambda item: text(item[0].upper(), item[1] + 1))
each(signal(deque(["Red"])), track)
each(("Red", "Green"), track)
each({"Red", "Green"}, track)  # pyright: ignore[reportArgumentType]
each(signal({"Red", "Green"}), track)  # pyright: ignore[reportArgumentType]
each(count, track)  # pyright: ignore[reportArgumentType]
each(range(3), track)  # pyright: ignore[reportArgumentType]
each(lambda: ["Red"], track)  # pyright: ignore[reportArgumentType]
each((name for name in names()), track)  # pyright: ignore[reportArgumentType]
each(names, text("Red"))  # pyright: ignore[reportArgumentType]
when(lambda: True, lambda: text("Loud"))  # pyright: ignore[reportArgumentType]
when(True, lambda: text("Loud"))  # pyright: ignore[reportArgumentType]
when(louder, text("Loud"))  # pyright: ignore[reportArgumentType]
when(louder, lambda: text("Loud"), fallback=lambda: text("Quiet"))
when(louder, lambda: text("Loud"), fallback=text("Quiet"))  # pyright: ignore[reportArgumentType]

meter("A function", lambda: 0.5)  # pyright: ignore[reportArgumentType]
meter("A number", 0.5)  # pyright: ignore[reportArgumentType]
meter("A signal of words", names)  # pyright: ignore[reportArgumentType]
listing(iter(["Red", "Green"]))  # pyright: ignore[reportArgumentType]
listing(name for name in names())  # pyright: ignore[reportArgumentType]


def watched(level: Readable[float]) -> None:
    watcher = Watcher(level, lambda: None)
    assert_type(watcher.read(), float)


# A scene and what stands in it


def standing(angle: Signal[float], shade: Computed[str]) -> Element:
    ball = sphere(1, position=(0, angle, 0), scale=angle, material=material(shade, roughness=angle))
    assert_type(ball, Body)
    assert_type(ball.position, Vector3)
    assert_type(ball.scale, Vector3)
    ball.position = (1, 2, angle)
    ball.position = computed(lambda: (angle(), 0.0, 0.0))
    ball.scale = 1.5
    ball.scale *= 1.1
    ball.position += (1, 0, 0)
    ball.position[0] = 2
    ball.quaternion = (0, 0, angle, 1)
    assert_type(ball.to_global(), tuple[float, float, float])
    assert_type(ball.bounds, Box3)
    assert_type(ball.bounds.center, tuple[float, float, float])
    assert_type(ball.to_local(ball.position), tuple[float, float, float])
    ball.to_global(3)  # pyright: ignore[reportArgumentType]
    ball.scale = angle
    ball.rotation.x += 0.1
    ball.rotation.y = angle
    ball.rotation.z = "far"  # pyright: ignore[reportAttributeAccessIssue]
    ball.positon = (0, 0, 0)  # pyright: ignore[reportAttributeAccessIssue]
    ball.position = 3  # pyright: ignore[reportAttributeAccessIssue]
    ball.material.color = "red"
    ball.material.color = shade
    ball.material = material("blue")
    ball.material.roughnes = 1  # pyright: ignore[reportAttributeAccessIssue]
    sphere(1, color="red")  # pyright: ignore[reportCallIssue]
    many = group(ball, None, [cuboid(1, angle, 1)], each(names, lambda name: sphere(len(name))), position=(0, angle, 0))
    assert_type(many, Group)
    many.rotation.y += 1
    assert_type(many.to_global((1, 0, 0)), tuple[float, float, float])
    assert_type(instances(sphere(1), computed(lambda: [(0, 0, 0)])), Body)
    lamp = directional_light((0, angle, -1), color=shade, intensity=angle)
    lamp.intensity = 3
    lamp.shadows = True
    lamp.radius = 3  # pyright: ignore[reportAttributeAccessIssue]
    point_light().position.y = 4
    lamp.visible = louder
    ball.visible = False
    group(ball, visible=computed(lambda: angle() > 1)).visible = True
    ball.visible = "hidden"  # pyright: ignore[reportAttributeAccessIssue]
    sphere(1, visible="hidden")  # pyright: ignore[reportArgumentType]
    ball.cast_shadow = False
    many.receive_shadow = louder
    many.cast_shadow = None
    group(ball, cast_shadow=False, receive_shadow=computed(lambda: angle() > 1))
    sphere(1, cast_shadow="none")  # pyright: ignore[reportArgumentType]
    lamp.cast_shadow = False  # pyright: ignore[reportAttributeAccessIssue]
    camera().visible = False  # pyright: ignore[reportAttributeAccessIssue]
    seen = camera((0, 0, angle), fov=angle)
    seen.position.z = angle
    fit_camera(angle).fov = 0.4
    fit_camera(angle, fov="40deg").fov = "33.4deg"
    around = environment("sky.hdr", diffuse=0.5, specular=angle)
    stage = scene(many, lamp, when(louder, lambda: point_light()), camera=seen, environment=around, background=around,
                  exposure=angle, width="50%", border_radius=8)
    stage.exposure = 2
    stage.camera = seen
    stage.opacity = 0.5
    stage.background = "red"
    x, y, in_front = stage.project(ball.position)
    assert_type((x, y, in_front), tuple[float, float, bool])
    assert_type(stage.ray(x, y).direction, tuple[float, float, float])
    assert_type(stage.raycast(x, y), list[Intersection])
    assert_type(stage.raycast(*stage.ray(x, y))[0].body, Body)
    assert_type(stage.raycast(ball.to_global(), (0, 0, -1))[0].instance, int | None)
    stage.raycast(1, (0, 0, 1))  # pyright: ignore[reportCallIssue, reportArgumentType]
    stage.ray((x, y))  # pyright: ignore[reportCallIssue]
    stage.exposuer = 2  # pyright: ignore[reportAttributeAccessIssue]
    return box(stage, text("Beside it"))


# The value has a truth, and what holds it has none.
if loudness():
    pass
if loudness:  # pyright: ignore[reportGeneralTypeIssues]
    pass
shown = "loud" if louder else "quiet"  # pyright: ignore[reportGeneralTypeIssues]
silent = not louder  # pyright: ignore[reportGeneralTypeIssues]
assert_type(loudness == louder, bool)
assert_type({loudness: "left", louder: "right"}[loudness], str)


# A test


with mount(page, size=(320, 180)) as mounted:
    assert_type(mounted, Mounted)
    reading = mounted.find("0 seconds")
    assert_type(reading, Element)
    reading.opacity = 0.5
    reading.widht = 3  # pyright: ignore[reportAttributeAccessIssue]
    mounted.find(selector="cuboid").position.x += 1
    assert_type(mounted.find_all("a", selector=".row"), list[Element])
    assert_type(mounted.advance(seconds=0.5), int)
    mount(page, title="one")  # pyright: ignore[reportCallIssue]


@sketch
class Slides:
    def draw(self):
        return box(text("one"))


# What a class shows is measured, and is not assigned to.
with mount(Slides) as slides:
    slide = slides.find("one")
    assert_type(slide, Placed)
    assert_type(slide.origin, tuple[float, float])
    assert_type(slide.place.width, float)
    slide.translate_x = 30  # pyright: ignore[reportAttributeAccessIssue]
    slide.shape  # pyright: ignore[reportAttributeAccessIssue]


def two_words_of(mounted: Mounted) -> list[Element]:
    return mounted.find_all(re.compile("two"))


# What a page is finished in


finishes = {"#d9a520": FOIL, "#1c1b18": INK}  # named once, for every page of the sketch
sheet((Tree(100, 100), {"#d9a520": FOIL}))
sheet((Tree(100, 100), finishes))
sheet((Tree(100, 100), {**finishes, (1.0, 0.8, 0.4): FOIL}))
stamps: list[tuple[Path, Finish]] = [(Path.rect(0, 0, 10, 10), FOIL)]
sheet(stamps, (Tree(100, 100), finishes))
sheet((Tree(100, 100), {"#d9a520": "foil"}))  # pyright: ignore[reportArgumentType]
