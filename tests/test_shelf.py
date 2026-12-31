"""The home screen's side of the server: where each video stands, what is being made, and copies."""

import threading
import time

import pytest
from fastapi.testclient import TestClient

from videostudio import drawing, produce, projects, storyboard
from videostudio.paths import PROJECTS
from videostudio.server import main


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(drawing, "run", lambda *args, **kwargs: None)
    monkeypatch.setattr(produce.media, "encode_shot", lambda frames, fps, seconds, audio, file: file.write_bytes(b"x"))
    monkeypatch.setattr(produce.media, "overlay", lambda clip, pictures, fps, file: file.write_bytes(b"x"))
    monkeypatch.setattr(produce.media, "join", lambda files, file: file.write_bytes(b"x"))
    with TestClient(main.api) as client:
        yield client


def new(app, title):
    return app.post("/api/projects", json={"title": title, "template": "talking-host", "format": "wide"}).json()["name"]


def until(true):
    for _ in range(300):
        if true():
            return
        time.sleep(0.01)
    raise AssertionError("it never came")


def test_a_video_says_where_it_stands(app):
    name = new(app, "Standing")

    def stands():
        return app.get("/api/standings").json()[name]

    assert stands() == "new"
    produce.video(*storyboard.load(name), "draft")
    assert stands() == "draft"
    produce.video(*storyboard.load(name), "final")
    assert stands() == "final"
    data = app.get(f"/api/projects/{name}").json()["storyboard"]
    data["shots"][0]["framing"] = "close"
    app.put(f"/api/projects/{name}", json=data)
    assert stands() == "changed"
    produce.video(*storyboard.load(name), "draft")
    assert stands() == "draft"  # the final there is older


def test_one_broken_video_never_hides_the_others(app):
    good, bad = new(app, "Good one"), new(app, "Bad one")
    produce.video(*storyboard.load(bad), "draft")
    (PROJECTS / bad / "out" / f"{bad}-draft.json").write_text("{")
    assert app.get("/api/standings").json()[good] == "new"
    assert bad not in app.get("/api/standings").json()
    assert app.get("/api/videos").status_code == 200


def test_finished_videos_come_newest_first(app):
    first, second = new(app, "Made first"), new(app, "Made second")
    for name in (first, second):
        produce.video(*storyboard.load(name), "draft")
    made = [video for video in app.get("/api/videos").json() if video["name"] in (first, second)]
    assert [(video["title"], video["quality"]) for video in made] == [("Made second", "draft"), ("Made first", "draft")]
    assert "file" not in made[0]
    assert app.get(made[0]["url"]).content == b"x"


def test_a_copy_has_its_own_recordings_and_no_videos(app):
    name = new(app, "To copy")
    (PROJECTS / name / "audio" / "mine.wav").write_bytes(b"sound")
    produce.video(*storyboard.load(name), "draft")
    made = app.post(f"/api/projects/{name}/copy").json()
    assert (made["name"], made["title"], made["format"]) == ("to-copy-copy", "To copy copy", "wide")
    assert (PROJECTS / made["name"] / "audio" / "mine.wav").read_bytes() == b"sound"
    assert app.get("/api/standings").json()[made["name"]] == "new"
    assert app.post(f"/api/projects/{name}/copy").json()["name"] == "to-copy-copy-2"
    assert app.post("/api/projects/not-there/copy").status_code == 400


def test_a_copy_keeps_within_the_longest_title(app):
    made = app.post(f"/api/projects/{new(app, 'x' * 80)}/copy").json()
    assert made["title"] == "x" * (projects.MAX_TITLE - 5) + " copy"


def test_the_line_shows_what_is_made_what_waits_and_what_failed(app, monkeypatch):
    began, go = threading.Event(), threading.Event()

    def make(board, folder, quality, report, stop):
        began.set()
        go.wait(5)
        raise ValueError("The song is missing.")

    monkeypatch.setattr(produce, "video", make)
    first, second = new(app, "Line first"), new(app, "Line second")
    app.post(f"/api/projects/{first}/videos", json={"quality": "draft"})
    assert began.wait(5)
    waiting = app.post(f"/api/projects/{second}/videos", json={"quality": "final"}).json()

    def line():
        return [(job["title"], job["quality"], job["state"]) for job in app.get("/api/jobs").json()]

    assert line() == [("Line first", "draft", "running"), ("Line second", "final", "waiting")]
    app.delete(f"/api/jobs/{waiting['id']}")
    assert line() == [("Line first", "draft", "running")]
    go.set()
    until(lambda: line() == [("Line first", "draft", "failed")])
    assert app.get("/api/jobs").json()[0]["error"] == "The song is missing."
    (PROJECTS / first / "storyboard.json").rename(PROJECTS / first / "gone.json")
    assert line() == []
