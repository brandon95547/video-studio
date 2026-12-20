import json

import pytest

from videostudio import storyboard
from videostudio.paths import LIBRARY, library_names

SHOT = {"id": "one", "scene": "bright-studio", "seconds": 2}


def board(**changes):
    return {"shots": [SHOT | changes]}


@pytest.mark.parametrize("name", library_names("templates"))
def test_every_template_is_a_valid_storyboard(name):
    data = json.loads((LIBRARY / "templates" / f"{name}.json").read_text())
    assert storyboard.parse(data).shots


def test_defaults():
    made = storyboard.parse(board())
    assert (made.size, made.fps, made.shots[0].framing) == ((1080, 1920), 30, "medium")


@pytest.mark.parametrize(
    "changes, says",
    [
        ({"scene": "moon"}, "scene"),
        ({"framing": "huge"}, "framing"),
        ({"seconds": None}, "seconds"),
        ({"seconds": 0}, "more than 0"),
        ({"color": "red"}, "unknown setting color"),
        ({"id": "../up"}, "usable name"),
        ({"cast": [{"character": "nobody"}]}, "character"),
        ({"cast": [{"character": "milo", "performance": "sound"}]}, "needs the shot to have audio"),
    ],
)
def test_mistakes_are_named(changes, says):
    with pytest.raises(storyboard.StoryboardError, match=says):
        storyboard.parse(board(**changes))


def test_missing_files_are_named(tmp_path):
    with pytest.raises(storyboard.StoryboardError, match="audio/gone.wav"):
        storyboard.parse(board(audio="gone.wav"), tmp_path)
    with pytest.raises(storyboard.StoryboardError, match="performance named gone"):
        storyboard.parse(board(cast=[{"character": "milo", "performance": "gone"}]), tmp_path)


def test_two_shots_cannot_share_an_id():
    with pytest.raises(storyboard.StoryboardError, match="same id"):
        storyboard.parse({"shots": [SHOT, SHOT]})
