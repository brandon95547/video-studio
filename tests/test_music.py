"""A song under the whole video: its settings, its file, and how it is mixed."""

import subprocess

import numpy as np
import pytest
from test_server import app, board, sound, video  # noqa: F401

from videostudio import media, projects, storyboard
from videostudio.paths import FFMPEG, PROJECTS

SONG = {"file": "song.wav", "volume": 0.3}


@pytest.mark.parametrize(
    "bad", [{"volume": 2}, {"volume": "loud"}, {"start": -1}, {"duck": "yes"}, {"file": "../x"}, {"tempo": 2}]
)
def test_bad_settings_are_refused(app, video, bad):  # noqa: F811
    data = board(app, video) | {"music": SONG | bad}
    assert app.put(f"/api/projects/{video}", json=data).status_code == 400


def test_a_removed_song_is_kept_a_day_for_undo(app, video, monkeypatch):  # noqa: F811
    made = app.post(f"/api/projects/{video}/music", content=sound()).json()
    data = board(app, video) | {"music": {"file": made["audio"], "name": "My song"}}
    assert app.put(f"/api/projects/{video}", json=data).status_code == 200
    assert storyboard.load(video)[0].music.duck
    file = PROJECTS / video / "audio" / made["audio"]
    assert file.is_file()
    app.put(f"/api/projects/{video}", json=data | {"music": None})
    projects.tidy()
    assert file.is_file()
    monkeypatch.setattr(projects, "KEEP_DROPPED", -1)
    projects.tidy()
    assert not file.exists()


def ffmpeg(*parts):
    subprocess.run([str(FFMPEG), "-v", "error", "-y", *map(str, parts)], check=True)


@pytest.fixture(scope="module")
def mixed(tmp_path_factory):
    """Ten seconds with a voice-like sound from 3 to 6, over a 4 second song of one high tone."""
    home = tmp_path_factory.mktemp("mix")
    ffmpeg("-f", "lavfi", "-i", "color=s=64x64:r=30:d=10", "-f", "lavfi", "-i", "anoisesrc=c=brown:d=3:a=0.5",
           "-af", "adelay=3000:all=1,apad", "-t", 10, "-c:a", "aac", "-ac", 2, home / "video.mp4")  # fmt: skip
    ffmpeg("-f", "lavfi", "-i", "sine=f=5000:d=4", home / "song.wav")
    made = {}
    for duck in (True, False):
        media.add_music(home / "video.mp4", home / "song.wav", home / f"{duck}.mp4", 0.3, 1, duck)
        made[duck] = home / f"{duck}.mp4"
    return made


def tone(file, at):
    """The song's level in the second from a moment, in dB."""
    part = media.samples(file)[int(at * media.RATE) :][: media.RATE]
    heard = np.abs(np.fft.rfft(part * np.hanning(len(part))))
    return 20 * np.log10(heard[4990:5011].max() + 1e-9)


def test_the_song_plays_throughout_and_fades_out(mixed):
    file = mixed[False]
    assert media.seconds_of(file) == pytest.approx(10, abs=0.05)
    assert all(tone(file, at) == pytest.approx(tone(file, 1), abs=1.5) for at in range(1, 8))
    assert tone(file, 9) < tone(file, 1) - 5


def test_the_song_is_turned_down_only_while_someone_speaks(mixed):
    file = mixed[True]
    assert tone(file, 4) < tone(file, 1) - 6
    assert tone(file, 7.2) == pytest.approx(tone(file, 1), abs=2)
