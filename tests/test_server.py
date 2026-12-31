import io
import json
import threading
import time
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from videostudio import drawing, motion, produce, projects, storyboard
from videostudio.paths import PROJECTS
from videostudio.server import main


@pytest.fixture
def app():
    with TestClient(main.api) as client:
        yield client


@pytest.fixture
def video(app):
    made = app.post("/api/projects", json={"title": "My first video!", "template": "talking-host", "format": "wide"})
    return made.json()["name"]


def sound(seconds=1.0):
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", ""))
        tone = np.sin(np.arange(int(16000 * seconds)) / 5) * 9000
        file.writeframes(tone.astype("<i2").tobytes())
    return out.getvalue()


def board(app, video):
    return app.get(f"/api/projects/{video}").json()["storyboard"]


def test_making_and_saving_a_video(app, video):
    data = board(app, video)
    assert (data["title"], data["format"]) == ("My first video!", "wide")
    data["shots"][0]["line"] = "New words"
    assert app.put(f"/api/projects/{video}", json=data).status_code == 200
    assert board(app, video)["shots"][0]["line"] == "New words"


def test_a_bad_storyboard_is_refused_and_the_old_one_kept(app, video):
    answer = app.put(f"/api/projects/{video}", json={"shots": []})
    assert (answer.status_code, answer.json()["error"]) == (400, "The storyboard has no shots.")
    assert len(board(app, video)["shots"]) == 3


def test_a_replaced_recording_is_kept_a_day_for_undo(app, video, monkeypatch):
    data, files = board(app, video), []
    for length in (1.0, 1.5):
        made = app.post(f"/api/projects/{video}/shots/hello/recording", content=sound(length)).json()
        assert made["seconds"] == pytest.approx(length, abs=0.05)
        files.append(made["audio"])
        data["shots"][0] |= {"audio": made["audio"], "seconds": None}
        assert app.put(f"/api/projects/{video}", json=data).status_code == 200
    projects.tidy()
    assert {f.name for f in (PROJECTS / video / "audio").iterdir()} == set(files)
    assert app.get(f"/media/{video}/audio/{files[1]}").status_code == 200
    assert app.get(f"/api/projects/{video}").json()["heard"] == {files[1]: pytest.approx(1.5, abs=0.05)}
    listed = next(p for p in app.get("/api/projects").json() if p["name"] == video)
    assert listed["format"] == "wide"
    assert listed["seconds"] == pytest.approx(1.5 + sum(s["seconds"] for s in data["shots"][1:]), abs=0.05)
    monkeypatch.setattr(projects, "KEEP_DROPPED", 0)
    projects.tidy()
    assert [f.name for f in (PROJECTS / video / "audio").iterdir()] == [files[1]]


def test_undo_brings_a_recording_back_for_good(app, video, monkeypatch):
    data = board(app, video)
    made = app.post(f"/api/projects/{video}/shots/hello/recording", content=sound()).json()
    for audio, seconds in ((made["audio"], None), (None, 3), (made["audio"], None)):
        data["shots"][0] |= {"audio": audio, "seconds": seconds}
        assert app.put(f"/api/projects/{video}", json=data).status_code == 200
    monkeypatch.setattr(projects, "KEEP_DROPPED", 0)
    projects.tidy()
    assert (PROJECTS / video / "audio" / made["audio"]).is_file()


def test_a_file_a_person_put_in_is_never_deleted(app, video):
    data = board(app, video)
    (PROJECTS / video / "audio" / "song.wav").write_bytes(sound())
    data["shots"][0]["audio"] = "song.wav"
    app.put(f"/api/projects/{video}", json=data)
    data["shots"][0]["audio"] = None
    app.put(f"/api/projects/{video}", json=data)
    assert (PROJECTS / video / "audio" / "song.wav").is_file()


def test_where_the_characters_are_comes_with_each_still(app, video, monkeypatch):
    noted = {"cast": [{"left": 0.3, "top": 0.2, "right": 0.6, "bottom": 1.0}], "meter": 0.4}
    drawn = []

    def draw(size, fps, quality, shots, places=False):
        for shot in shots:
            drawn.append(shot["folder"])
            file = Path(shot["folder"]) / f"{shot['draw'][0]:04d}.png"
            Image.new("RGB", (8, 8)).save(file)
            if places:
                file.with_suffix(".json").write_text(json.dumps(noted))

    monkeypatch.setattr(drawing, "run", draw)
    assert app.get(f"/api/projects/{video}/places").json() == {}
    shots = app.get(f"/api/projects/{video}/stills").json()
    assert app.get(f"/api/projects/{video}/places").json() == dict.fromkeys(shots, noted)
    app.get(f"/api/projects/{video}/stills")
    assert len(drawn) == len(shots)  # nothing is drawn twice


def test_a_file_that_is_not_a_recording_is_explained(app, video):
    answer = app.post(f"/api/projects/{video}/shots/hello/recording", content=b"not sound")
    assert answer.status_code == 400
    assert "can't be read" in answer.json()["error"]


def test_other_sites_cannot_change_anything(app, video):
    evil = {"Origin": "https://evil.example"}
    assert app.delete(f"/api/projects/{video}", headers=evil).status_code == 403
    assert app.get("/api/projects", headers={"Host": "evil.example"}).status_code == 400
    assert video in projects.names()


@pytest.mark.parametrize("path", ["/media/{}/build/job.json", "/media/{}/audio/..%2Fstoryboard.json", "/media/../x/y"])
def test_only_media_files_are_served(app, video, path):
    assert app.get(path.format(video)).status_code in (400, 404)


def test_the_library_refuses_bad_looks_and_deleting_what_is_used(app, video):
    milo = app.get("/api/library").json()["characters"]["milo"]
    assert app.put("/api/library/characters/milo", json=milo | {"hair": "fire"}).status_code == 400
    assert app.put("/api/library/templates/blank", json={}).status_code == 400
    answer = app.delete("/api/library/characters/milo")
    assert answer.status_code == 400
    assert "My first video!" in answer.json()["error"]


def test_only_changed_shots_are_drawn_again(app, video, monkeypatch):
    drawn = []

    def fake_run(size, fps, quality, shots, on_frame=None, stop=None):
        drawn.append(len(shots))

    monkeypatch.setattr(drawing, "run", fake_run)
    monkeypatch.setattr(produce.media, "encode_shot", lambda frames, fps, seconds, audio, file: file.write_bytes(b"x"))
    monkeypatch.setattr(produce.media, "overlay", lambda clip, pictures, fps, file: file.write_bytes(b"x"))
    monkeypatch.setattr(produce.media, "join", lambda files, file: file.write_bytes(b"x"))

    def make():
        produce.video(*storyboard.load(video), "draft")

    make()
    assert len(drawn) == 3
    draft = app.get(f"/api/projects/{video}/videos").json()["draft"]
    assert draft["current"]
    shots = board(app, video)["shots"]
    assert draft["shots"] == [[s["id"], pytest.approx(s["seconds"], abs=0.05)] for s in shots]
    data = board(app, video)
    data["shots"][1]["framing"] = "wide"
    app.put(f"/api/projects/{video}", json=data)
    assert not app.get(f"/api/projects/{video}/videos").json()["draft"]["current"]
    make()
    assert len(drawn) == 4
    data["shots"][0]["title"] = "New words"
    app.put(f"/api/projects/{video}", json=data)
    assert not app.get(f"/api/projects/{video}/videos").json()["draft"]["current"]
    make()
    assert app.get(f"/api/projects/{video}/videos").json()["draft"]["current"]
    assert len(drawn) == 4


def test_the_app_is_told_each_move_and_whether_it_goes_somewhere(app):
    moves = app.get("/api/library").json()["moves"]
    assert set(moves) == set(motion.names())
    assert moves["walk"] == {
        "name": "Walk",
        "about": motion.load("walk")["about"],
        "travel": True,
    }
    assert moves["jump"]["travel"] is None


def test_the_app_stays_free_while_a_character_is_made(app, monkeypatch):
    began, go = threading.Event(), threading.Event()

    def make(name, report, stop):
        report(40, 100, "Building the shape", step="build", left=60.0)
        began.set()
        go.wait(5)
        raise drawing.Stopped("Stopped.")  # nothing is saved in the library

    monkeypatch.setattr(main.figures, "installed", lambda: True)
    monkeypatch.setattr(main.figures, "keep_picture", lambda name, file: None)
    monkeypatch.setattr(main.figures, "forget", lambda name: None)
    monkeypatch.setattr(main.figures, "make", make)
    assert app.get("/api/figures").json() == {"job": None}
    sent = app.post("/api/figures/otter-in-tests?title=Otter", content=b"a picture").json()
    assert began.wait(5)
    now = app.get("/api/figures").json()["job"]
    assert (now["id"], now["title"], now["done"]) == (sent["id"], "Otter", 40)
    assert app.get("/api/library").status_code == 200  # everything else still answers
    go.set()
    for _ in range(200):
        if app.get("/api/figures").json()["job"] is None:
            return
        time.sleep(0.01)
    raise AssertionError("it never ended")


def test_the_timeline_gets_the_captions_and_the_shape_of_the_sound(app, video):
    data = board(app, video)
    made = app.post(f"/api/projects/{video}/shots/hello/recording", content=sound(1.0)).json()
    data["shots"][0] |= {"audio": made["audio"], "seconds": None, "line": "Hello there. This is a new video."}
    data["text"] = {"captions": "none"}
    app.put(f"/api/projects/{video}", json=data)
    assert app.get(f"/api/projects/{video}/phrases").json() == {}
    data["text"] = {"captions": "highlight"}
    app.put(f"/api/projects/{video}", json=data)
    phrases = app.get(f"/api/projects/{video}/phrases").json()["hello"]
    assert " ".join(p["text"] for p in phrases) == data["shots"][0]["line"]
    assert all(0 <= p["start"] < p["end"] <= 1.05 for p in phrases)
    wave = app.get(f"/api/projects/{video}/waves/{made['audio']}").json()
    assert len(wave) == pytest.approx(20, abs=1)
    assert max(wave) == 100
    assert app.get(f"/api/projects/{video}/waves/nothing.wav").status_code == 404
