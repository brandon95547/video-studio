"""Characters made from a picture. The 3D tool itself is too slow to run here; what is around it is tested."""

import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from videostudio import drawing, figures, library, storyboard
from videostudio.paths import LIBRARY
from videostudio.server import main
from videostudio.storyboard import StoryboardError

NAME = "test-figure-character"


@pytest.fixture
def kept(tmp_path, monkeypatch):
    """A figure in a folder of its own, and its character in the library while the test runs."""
    for module in (figures, drawing, library):
        monkeypatch.setattr(module, "FIGURES", tmp_path)
    folder = tmp_path / NAME
    folder.mkdir()
    (folder / "figure.glb").write_bytes(b"glTF")
    (folder / "view.glb").write_bytes(b"glTF")
    file = LIBRARY / "characters" / f"{NAME}.json"
    file.write_text(json.dumps({"name": "Otter", "about": "Made from a picture", "figure": True}))
    yield folder
    file.unlink(missing_ok=True)


def picture(path, size=(800, 1200)):
    Image.new("RGB", size, "teal").save(path)
    return path


def test_a_picture_is_kept_no_larger_than_the_front_painting_uses(tmp_path, monkeypatch):
    monkeypatch.setattr(figures, "FIGURES", tmp_path)
    kept = figures.keep_picture("otter", picture(tmp_path / "in.jpg", (3000, 2000)))
    assert Image.open(kept).size == (2048, 1365)


def test_a_file_that_isnt_a_picture_or_is_tiny_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(figures, "FIGURES", tmp_path)
    (tmp_path / "song.mp3").write_bytes(b"ID3 not a picture")
    with pytest.raises(StoryboardError, match="can't be read as a picture"):
        figures.keep_picture("otter", tmp_path / "song.mp3")
    with pytest.raises(StoryboardError, match="too small"):
        figures.keep_picture("otter", picture(tmp_path / "tiny.png", (64, 64)))


def test_a_picture_file_over_the_limit_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "MAX_PICTURE", 1000)
    monkeypatch.setattr(figures, "installed", lambda: True)
    with TestClient(main.api) as app:
        answer = app.post("/api/figures/too-big?title=Big", content=b"0" * 2000)
    assert answer.status_code == 400 and "over" in answer.json()["error"]


def test_a_figure_character_needs_only_a_name_and_a_size():
    library._check_character({"name": "Otter", "figure": True, "height": 0.9})
    with pytest.raises(StoryboardError, match="name, an about and a height"):
        library._check_character({"name": "Otter", "figure": True, "hair": "short"})
    with pytest.raises(StoryboardError, match="height"):
        library._check_character({"name": "Otter", "figure": True, "height": 3})


def test_a_shot_gets_the_figures_file_and_draws_again_when_it_is_made_again(kept):
    first = drawing.spec("characters", NAME)
    assert first["figurePath"] == str(kept / "figure.glb")
    (kept / "figure.glb").write_bytes(b"glTF, made again")
    assert drawing.spec("characters", NAME)["figureStamp"] != first["figureStamp"]


def test_a_figure_can_only_stand_or_dance(kept):
    board = storyboard.parse(
        {
            "title": "Figures",
            "shots": [
                {"id": "a", "scene": "bright-studio", "seconds": 1, "cast": [{"character": NAME, "action": "dance"}]},
                {"id": "b", "scene": "bright-studio", "seconds": 1, "cast": [{"character": NAME, "action": "wave"}]},
            ],
        }
    )
    assert drawing.shot_job(board.shots[0], kept, board)["cast"][0]["character"]["figure"]
    with pytest.raises(StoryboardError, match="can only stand or dance"):
        drawing.shot_job(board.shots[1], kept, board)
    file = LIBRARY / "characters" / f"{NAME}.json"
    file.write_text(json.dumps(json.loads(file.read_text()) | {"skeleton": True}))  # one fitted inside it
    assert drawing.shot_job(board.shots[1], kept, board)["cast"][0]["action"] == "wave"


def test_a_missing_figure_is_said_plainly(kept):
    (kept / "figure.glb").unlink()
    with pytest.raises(StoryboardError, match="isn't on this computer"):
        drawing.spec("characters", NAME)


def test_deleting_the_character_deletes_the_picture_too(kept):
    library.delete("characters", NAME)
    assert not kept.exists()
    assert NAME not in library.everything("characters")


def test_the_app_can_see_the_web_model_and_nothing_else(kept):
    with TestClient(main.api) as app:
        assert app.get(f"/api/figures/{NAME}/view.glb").status_code == 200
        assert app.get(f"/api/figures/{NAME}/figure.glb").status_code == 404
        assert app.get(f"/api/figures/{NAME}/..%2Fsecrets").status_code == 404


def test_making_one_needs_a_new_name_and_the_tool(kept, monkeypatch):
    with TestClient(main.api) as app:
        taken = app.post(f"/api/figures/{NAME}?title=Otter", content=b"x")
        assert taken.status_code == 400 and "already a character" in taken.json()["error"]
        monkeypatch.setattr(figures, "installed", lambda: False)
        missing = app.post("/api/figures/new-otter?title=Otter", content=b"x")
        assert "bin/setup-pictures" in missing.json()["error"]
        assert app.post("/api/figures/new-otter", content=b"x").status_code in (400, 422)
