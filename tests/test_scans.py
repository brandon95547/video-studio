"""Characters made from a video. The scanner and Blender are too slow to run here; what is around them is tested."""

import json
import subprocess

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from videostudio import drawing, library, scans
from videostudio.paths import FFMPEG, LIBRARY
from videostudio.server import main
from videostudio.storyboard import StoryboardError

NAME = "test-scanned-character"


@pytest.fixture
def kept(tmp_path, monkeypatch):
    """A rigged character's model in a folder of its own, and the character in the library while the test runs."""
    for module in (scans, drawing, library):
        monkeypatch.setattr(module, "FIGURES", tmp_path)
    folder = tmp_path / NAME
    folder.mkdir()
    (folder / "character.blend").write_bytes(b"BLENDER")
    file = LIBRARY / "characters" / f"{NAME}.json"
    file.write_text(json.dumps({"name": "Me", "about": "Made from a video", "rigged": True}))
    yield folder
    file.unlink(missing_ok=True)


def video(path, seconds):
    command = [FFMPEG, "-v", "error", "-f", "lavfi", "-i", f"color=gray:size=64x64:duration={seconds}", path]
    subprocess.run(command, check=True)
    return path


def test_a_video_is_kept_and_anything_else_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(scans, "FIGURES", tmp_path)
    assert scans.keep_video("me", video(tmp_path / "in.mp4", 5)).is_file()
    (tmp_path / "song.mp3").write_bytes(b"ID3 not a video")
    with pytest.raises(StoryboardError, match="can't be read as a video"):
        scans.keep_video("me", tmp_path / "song.mp3")
    with pytest.raises(StoryboardError, match="About 15 seconds is best"):
        scans.keep_video("me", video(tmp_path / "short.mp4", 1))


def test_the_sharper_of_each_pair_is_kept_and_the_blurriest_left_out(tmp_path):
    files = []
    for number, lines in enumerate((40, 2, 3, 40, 40, 1, 30, 40)):
        picture = Image.new("L", (320, 240), 128)
        draw = ImageDraw.Draw(picture)
        for x in range(0, 320, 320 // lines):
            draw.line((x, 0, x, 240), fill=0, width=2)
        picture.save(tmp_path / f"frame-{number}.jpg")
        files.append(tmp_path / f"frame-{number}.jpg")
    kept = scans.sharpest(files, keep_out=0.0)
    assert [f.name for f in kept] == ["frame-0.jpg", "frame-3.jpg", "frame-4.jpg", "frame-7.jpg"]
    assert scans.sharpest([]) == []


def test_a_rigged_character_needs_only_a_name_and_a_size():
    library._check_character({"name": "Me", "rigged": True, "height": 0.9})
    with pytest.raises(StoryboardError, match="name, an about and a height"):
        library._check_character({"name": "Me", "rigged": True, "hair": "short"})


def test_a_rigged_character_is_drawn_from_its_own_model(kept):
    found = drawing.spec("characters", NAME)
    assert found["modelPath"] == str(kept / "character.blend")
    assert found["modelStamp"]
    (kept / "character.blend").unlink()
    with pytest.raises(StoryboardError, match="Make it again from a video"):
        drawing.spec("characters", NAME)


def test_deleting_it_deletes_its_model(kept):
    library.delete("characters", NAME)
    assert not kept.exists()
    assert NAME not in library.everything("characters")


def test_making_one_needs_a_new_name_and_the_scanner(kept, monkeypatch):
    with TestClient(main.api) as app:
        taken = app.post(f"/api/scans/{NAME}?title=Me", content=b"x")
        assert taken.status_code == 400 and "already a character" in taken.json()["error"]
        monkeypatch.setattr(scans, "installed", lambda: False)
        missing = app.post("/api/scans/new-me?title=Me", content=b"x")
        assert "bin/setup-scanner" in missing.json()["error"]
        assert app.post("/api/scans/new-me", content=b"x").status_code in (400, 422)
