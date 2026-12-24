import textwrap

import pytest

import sigil
from sigil import cli

# Each frame is as red as the number of times the sketch was drawn before it, so one drawn twice shows.
COUNTS = """
    from sigil import sketch

    @sketch(size=(16, 12), fps=10)
    class Counts:
        def draw(self):
            clock = self.context.clock
            self.context.canvas.clear((clock.frame_count * 16 / 255, round(clock.time * 10) * 16 / 255, 0))
"""


@pytest.fixture
def written(tmp_path):
    """Writes a sketch file and answers its path."""
    def write(source, name="counts.py"):
        file = tmp_path / name
        file.write_text(textwrap.dedent(source))
        return str(file)

    return write


def test_a_run_of_frames_is_numbered_stills_of_which_none_is_drawn_twice(tmp_path, written, capsys):
    sketch = written(COUNTS)
    for time, first in ((None, 0), ("0.2", 2)):
        out = tmp_path / f"from{first}.png"
        assert cli.main(["render", sketch, "--frames", "3", "-o", str(out), *(["--time", time] if time else [])]) == 0
        stills = sorted(tmp_path.glob(f"from{first}_*.png"))
        assert [still.name for still in stills] == [f"from{first}_{number:04d}.png" for number in (1, 2, 3)]
        shown = [sigil.io.image(still).pixel(3, 3)[:2] for still in stills]
        assert shown == [(16 * index, 16 * index) for index in range(first, first + 3)]
    assert capsys.readouterr().out.splitlines()[0].endswith("from0_0003.png")
