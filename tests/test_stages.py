"""Long work in stages: the progress it reports, and what it learns about how long each stage takes."""

import pytest

from videostudio import stages

STAGES = {"loading": ("Getting ready", 20.0), "shape": ("Building the shape", 60.0), "save": ("Saving", 20.0)}


def test_progress_counts_the_stages_done_and_never_says_done_early(monkeypatch, tmp_path):
    heard, clock = [], [0.0]
    monkeypatch.setattr(stages.time, "monotonic", lambda: clock[0])
    progress = stages.Progress(lambda done, total, stage: heard.append((done, stage)), STAGES, tmp_path / "t.json")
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
    progress = stages.Progress(lambda *_: None, STAGES, tmp_path / "t.json")
    progress.enter("shape")
    clock[0] = 80.0
    progress.finish()
    again = stages.Progress(lambda *_: None, STAGES, tmp_path / "t.json")
    assert again.seconds["shape"] == 70.0
    assert again.seconds["loading"] == 20.0


def test_a_program_that_fails_names_itself():
    with pytest.raises(RuntimeError, match="The scanner stopped"):
        stages.run(["sh", "-c", "echo nope; exit 3"], lambda: False, "The scanner")
    assert stages.run(["echo", "fine"], lambda: False, "Echo") == ["fine\n"]
