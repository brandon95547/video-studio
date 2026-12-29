"""Long work in stages: the progress it reports, and what it learns about how long each stage takes."""

import os
import sys
import time

import pytest

from videostudio import stages
from videostudio.drawing import Stopped

STAGES = {
    "loading": ("Getting ready", 20.0, "build"),
    "shape": ("Building the shape", 60.0, "build"),
    "save": ("Saving", 20.0, "finish"),
}


def test_progress_counts_the_stages_done_and_never_says_done_early(monkeypatch, tmp_path):
    heard, clock = [], [0.0]
    monkeypatch.setattr(stages.time, "monotonic", lambda: clock[0])
    progress = stages.Progress(lambda done, total, stage, **_: heard.append((done, stage)), STAGES, tmp_path / "t.json")
    progress.enter("loading")
    assert heard[-1] == (0, "Getting ready")
    clock[0] = 1000.0  # far longer than it usually takes
    progress.tick()
    assert heard[-1][0] < 20
    progress.enter("shape")
    assert heard[-1] == (20, "Building the shape")
    progress.finish()
    assert heard[-1] == (100, "Done")


def test_it_learns_how_long_each_stage_takes_here(monkeypatch, tmp_path):
    clock = [0.0]
    monkeypatch.setattr(stages.time, "monotonic", lambda: clock[0])
    progress = stages.Progress(lambda *_, **__: None, STAGES, tmp_path / "t.json")
    progress.enter("shape")
    clock[0] = 80.0
    progress.finish()
    again = stages.Progress(lambda *_, **__: None, STAGES, tmp_path / "t.json")
    assert again.seconds["shape"] == 70.0
    assert again.seconds["loading"] == 20.0


def test_a_program_that_fails_names_itself():
    with pytest.raises(RuntimeError, match="The scanner stopped"):
        stages.run(["sh", "-c", "echo nope; exit 3"], lambda: False, "The scanner")
    assert stages.run(["echo", "fine"], lambda: False, "Echo") == ["fine\n"]


def test_it_says_the_step_the_time_left_and_when_a_stage_is_slow(monkeypatch, tmp_path):
    heard, clock = [], [0.0]
    monkeypatch.setattr(stages.time, "monotonic", lambda: clock[0])
    progress = stages.Progress(lambda *_, **more: heard.append(more), STAGES, tmp_path / "t.json")
    progress.enter("loading")
    assert heard[-1] == {"step": "build", "left": 100.0, "late": False}
    clock[0] = 10.0
    progress.tick()
    assert heard[-1]["left"] == 90.0
    clock[0] = 60.0
    progress.tick()
    assert heard[-1]["late"] and heard[-1]["left"] > 80
    progress.enter("save")
    assert heard[-1]["step"] == "finish" and not heard[-1]["late"]


def test_a_silent_program_stops_soon_after_it_is_told_to():
    began = time.monotonic()
    with pytest.raises(Stopped):
        stages.run(["sleep", "30"], lambda: time.monotonic() - began > 0.3, "The sleeper")
    assert time.monotonic() - began < 5


def test_a_program_gives_way_to_the_rest_of_the_mac():
    here = os.getpriority(os.PRIO_PROCESS, 0)
    ask = "import os; print(os.getpriority(os.PRIO_PROCESS, 0))"
    lines = stages.run([sys.executable, "-c", ask], lambda: False, "Python")
    assert int(lines[0]) == min(here + 10, 20)
