"""A ball that bounces about the frame and drags a trail, over a ground that is never cleared.

EDIT THESE FIRST
  FADE — how much of the ground is laid over each frame, from 0 to 1: less leaves a longer trail.
  SPEED — how far the ball moves in a step, across and down, in units.
"""

from sigil import sketch
from sigil.compositor import previous, shader, solid, stack

FADE = 30 / 255
SPEED = (3, 2)

GROUND = "rgb(20 20 20)"

#: The frame before, moved towards the ground by ``amount`` and by one
#: eight-bit step at the least, so that a trail fades away altogether.
WASH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let before = sample(input0, uv);
    let toward = params.ground - before;
    return before + sign(toward) * max(abs(toward) * params.amount, min(abs(toward), vec4<f32>(1.0 / 255.0)));
}
"""


@sketch(size=(400, 300), capture_at=3.0, tags=("Drawing/Primitives", "Motion/Physics", "Runtime/Starter"))
class P5Hello:
    def setup(self):
        self.x, self.y = 200, 100
        self.across, self.down = SPEED

    def update(self):
        self.x += self.across
        self.y += self.down
        if not 20 <= self.x <= self.context.size.width - 20:
            self.across = -self.across
        if not 20 <= self.y <= self.context.size.height - 20:
            self.down = -self.down

    def draw(self):
        canvas = self.context.canvas
        canvas.no_stroke()
        canvas.fill("rgb(255 120 80)")
        canvas.circle(self.x, self.y, 40)
        return stack(solid(GROUND), shader(WASH, previous(), ground=GROUND, amount=FADE), canvas)
