import textwrap

from sigil import io, plates

SKETCH = """
    from sigil import sketch
    @sketch(size=(30, 20), capture_at=0.1)
    class Box:
        def draw(self):
            canvas = self.context.canvas
            canvas.no_stroke(); canvas.fill("{color}"); canvas.rect(5, 5, {side}, 10)
"""


def test_a_plate_is_missed_until_recorded_then_held_and_missed(tmp_path):
    path = tmp_path / "box.py"
    path.write_text(textwrap.dedent(SKETCH.format(color="#ff0000", side=10)), encoding="utf-8")
    missing = plates.check([path])[0]
    assert (missing.status, missing.ok) == ("missing", False) and not (tmp_path / "plates").exists()
    assert "--update" in missing.detail
    statuses = [plates.check([path], update=True)[0].status, plates.check([tmp_path])[0].status]
    assert statuses == ["new", "match"]
    assert (tmp_path / "plates" / "box.txt").read_text(encoding="utf-8").splitlines() == [
        "frame 30 by 20 at 0.1s",
        "source canvas",
        "surface canvas",
        "  fill rect (5, 5, 15, 15) #ff0000",
    ]
    assert io.image(tmp_path / "plates" / "box.png").pixel(10, 10) == (255, 0, 0, 255)
    # A plate whose image is gone is missing too.
    (tmp_path / "plates" / "box.png").unlink()
    assert plates.check([path])[0].status == "missing"
    assert plates.check([path], update=True)[0].status == "new"

    path.write_text(textwrap.dedent(SKETCH.format(color="#ff0000", side=12)), encoding="utf-8")
    changed = plates.check([path])[0]
    assert changed.status == "changed" and not changed.ok
    assert "transcript line 4" in changed.detail and "pixels differ" in changed.detail
    assert (tmp_path / "plates" / "box.actual.png").exists()

    assert plates.check([path], update=True)[0].status == "updated"
    assert plates.check([path])[0].status == "match"
    assert not (tmp_path / "plates" / "box.actual.png").exists()

    path.write_text("raise RuntimeError('broken')", encoding="utf-8")
    failed = plates.check([path])[0]
    assert failed.status == "failed" and "broken" in failed.detail


SHADED = """
    from sigil import sketch
    from sigil.compositor import shader
    @sketch(size=(30, 20), capture_at=0.1)
    class Shaded:
        def draw(self):
            return shader('''{comment}
                fn shade(uv: vec2<f32>) -> vec4<f32> {{ return vec4<f32>({red}, 0.0, params.blue, 1.0); }}''', blue={blue})
"""


def test_a_plate_holds_when_a_program_is_only_longer_and_not_when_it_draws_otherwise(tmp_path, needs_device):
    path = tmp_path / "shaded.py"

    def checked(update=False, **written):
        path.write_text(textwrap.dedent(SHADED).format(**{"comment": "", "red": "0.2", "blue": 0.0} | written), encoding="utf-8")
        return plates.check([path], update=update)[0]

    assert checked(update=True).status == "new"
    assert checked(comment="// Two\n// lines of remarks.").status == "match"
    drawn = checked(red="0.9")
    assert drawn.status == "changed" and "pixels differ" in drawn.detail and "transcript" not in drawn.detail
    assert "transcript line" in checked(blue=0.01).detail
