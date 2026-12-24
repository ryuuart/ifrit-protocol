from sigil import Session, sketch
from sigil.keys import Keys
from sigil.pointer import Pointer


def test_an_edge_belongs_to_the_first_step_after_it():
    pointer = Pointer()
    pointer.move(3, 4, pressed=True)
    pointer.move(5, 6)
    assert (pointer.x, pointer.y, pointer.pressed) == (5.0, 6.0, True)
    assert not pointer.just_pressed
    pointer.latch()
    assert pointer.just_pressed and not pointer.just_released
    pointer.settle()
    pointer.latch()
    assert not pointer.just_pressed
    # Pressed and let go before a step came: that step sees both.
    pointer.move(0, 0, pressed=False)
    pointer.move(0, 0, pressed=True)
    pointer.move(0, 0, pressed=False)
    pointer.latch()
    assert pointer.just_pressed and pointer.just_released and not pointer.pressed

    keys = Keys()
    keys.press("a")
    keys.press("a")
    assert keys.pressed("a") and not keys.just_pressed("a")
    keys.latch()
    assert keys.just_pressed("a") and not keys.just_released("a")
    keys.settle()
    keys.release("a")
    keys.latch()
    assert keys.just_released("a") and not keys.pressed("a") and keys.held == frozenset()


def test_a_press_is_seen_by_exactly_one_update_however_frames_fall():
    @sketch(size=(10, 10), time_step=0.1)
    class Watching:
        def setup(self):
            self.seen = []

        def update(self):
            pointer, keys = self.context.pointer, self.context.keys
            self.seen.append((round(self.context.clock.time, 6), pointer.just_pressed, pointer.just_released,
                              keys.just_pressed("space")))

        def draw(self):
            self.seen.append(("draw", self.context.pointer.just_pressed, self.context.keys.just_pressed("space")))

    session = Session(Watching)
    session.frame(0.0)
    # A press before a frame that takes no step waits for the next step.
    session.pointer(1, 1, pressed=True)
    session.key("space")
    session.frame(0.05)
    # A frame that takes three steps gives the press to the first only.
    session.frame(0.35)
    # Pressed and let go between two steps: the next step sees both edges.
    session.pointer(1, 1, pressed=False)
    session.pointer(1, 1, pressed=True)
    session.pointer(1, 1, pressed=False)
    session.frame(0.45)
    assert session.instance.seen == [
        ("draw", False, False),
        ("draw", False, False),
        (0.1, True, False, True), (0.2, False, False, False), (0.3, False, False, False),
        ("draw", False, False),
        (0.4, True, True, False),
        ("draw", False, False),
    ]
