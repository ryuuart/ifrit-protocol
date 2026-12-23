"""Motion as functions of time.

Everything here answers "what is the value at this ``time``" and nothing here
keeps a clock, so a sketch can be rendered at any time, in any order, and
give the same frame: that is what lets a still be captured, a plate be
compared and a timeline be scrubbed. Time is seconds as a float; where a
length of time is text it is CSS time text such as ``"300ms"``.

Moves are ``tween``, ``spring`` and ``keyframes``, shaped by an easing, and
``stagger`` and ``beat`` have items take turns at one; ``sine``, ``square``,
``sawtooth`` and ``triangle`` repeat; ``hold`` and ``step_index`` go in
steps; ``envelope`` rises when something begins and falls when it is let
go, and ``decay`` falls from the first; ``random``, ``random_item`` and
``noise`` are chance that answers the same each time it is asked. A
``Spring`` is the one thing a sketch keeps from frame to frame, for a
target that moves while the spring does.
"""

from .chance import noise, random, random_item
from .easing import EASINGS, Easing, cubic_bezier, ease, linear, steps
from .envelopes import decay, envelope
from .springs import Spring, spring
from .timeline import beat, keyframes, stagger, tween
from .values import clamp, lerp, remap, seconds, smoothstep
from .waves import hold, loop, ping_pong, sawtooth, sine, square, step_index, triangle

__all__ = [
    "EASINGS", "Easing", "Spring", "beat", "clamp", "cubic_bezier", "decay", "ease", "envelope", "hold", "keyframes",
    "lerp", "linear", "loop", "noise", "ping_pong", "random", "random_item", "remap", "sawtooth", "seconds", "sine",
    "smoothstep", "spring", "square", "stagger", "step_index", "steps", "triangle", "tween",
]
