"""Art styles: their files, and what is painted over a frame."""

import json

import cv2
import numpy as np
import pytest
from test_server import app, board, video  # noqa: F401

from videostudio import drawing, paint, storyboard
from videostudio.paths import library_names

STYLES = library_names("styles")


def frame(size=(192, 108)):
    """A grey picture with a red block in it, which is its one part."""
    picture = np.full((*size, 3), 0.6, np.float32)
    picture[60:130, 30:80] = (0.8, 0.2, 0.2)
    parts = np.zeros_like(picture)
    parts[60:130, 30:80] = (0.4, 0.8, 0.2)
    return picture, parts


@pytest.mark.parametrize("name", STYLES)
def test_every_style_paints_the_same_way_each_time(name):
    style = drawing.spec("styles", name)
    assert style["name"] and style["about"] and style["shading"] in ("soft", "toon", "flat")
    assert style.get("group") is None or style["group"] in STYLES
    picture, parts = frame()
    made = paint.apply(picture, parts, style["paint"], 0.5)
    assert made.shape == picture.shape and np.isfinite(made).all() and 0 <= made.min() <= made.max() <= 1
    assert np.array_equal(made, paint.apply(picture, parts, style["paint"], 0.5))
    assert (name == storyboard.STYLE) == np.array_equal(made, picture)


def test_ink_goes_around_a_part_and_not_inside_it():
    picture, parts = frame()
    made = paint.ink(picture, parts, 0, width=0.02, color="#000000")
    assert made[95, 30].max() < 0.2
    assert np.allclose(made[95, 55], picture[95, 55]) and np.allclose(made[10, 10], picture[10, 10])


def test_a_backdrop_goes_behind_the_parts():
    picture, parts = frame()
    for kind in paint.BACKDROPS:
        made = paint.backdrop(
            picture, parts, 0, kind, ["#ffffff", "#00ff00", "#0000ff", "#ffff00", "#00ffff", "#111111"]
        )
        assert np.allclose(made[95, 55], picture[95, 55]) and not np.allclose(made[10:40], picture[10:40])


def test_frames_are_painted_in_place(tmp_path):
    picture, parts = frame()
    for number in (1, 2, 3):
        cv2.imwrite(str(tmp_path / f"{number:04d}.png"), picture * 255)
        cv2.imwrite(str(tmp_path / f"parts{number:04d}.png"), parts * 255)
    paint.frames(tmp_path, [1, 2], [{"do": "grade", "saturation": 0}], 30)
    shown = [cv2.imread(str(tmp_path / f"{n:04d}.png"))[95, 55] for n in (1, 2, 3)]
    assert np.ptp(shown[0]) == np.ptp(shown[1]) == 0 and np.ptp(shown[2]) > 100


def test_a_video_takes_only_a_style_there_is(app, video):  # noqa: F811
    data = board(app, video)
    assert app.put(f"/api/projects/{video}", json=data | {"style": "anime"}).status_code == 200
    made, folder = storyboard.load(video)
    assert drawing.shot_job(made.shots[0], folder, made)["style"]["name"] == "Anime & Manga"
    answer = app.put(f"/api/projects/{video}", json=data | {"style": "crayon"})
    assert answer.status_code == 400 and "crayon" in answer.json()["error"]
    assert json.loads((folder / "storyboard.json").read_text())["style"] == "anime"
