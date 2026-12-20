import warnings

import numpy as np
import pytest

from videostudio import performance
from videostudio.capture import face, sound
from videostudio.media import RATE


def tone(hertz, seconds=1.0):
    return np.sin(2 * np.pi * hertz * np.arange(int(RATE * seconds)) / RATE).astype(np.float32)


def test_sampling_between_and_past_frames():
    played = performance.make(10, {"jawOpen": [0, 1]})
    assert performance.sample(played, "jawOpen", 0.05) == pytest.approx(0.5)
    assert performance.sample(played, "jawOpen", 9) == 1
    assert performance.sample(played, "browUp", 0, default=0.3) == 0.3


def test_unknown_channels_are_refused():
    with pytest.raises(ValueError, match="unknown"):
        performance.make(30, {"tail": [1]})


def test_mouth_opens_with_sound_and_closes_in_silence():
    heard = sound.from_samples(np.concatenate([np.zeros(RATE), tone(500), np.zeros(RATE)]), 30)
    jaw = heard["channels"]["jawOpen"]
    assert len(jaw) == 90
    assert max(jaw[5:25]) < 0.05 < 0.5 < np.mean(jaw[35:55])
    assert jaw[-5] < 0.05


def test_bands_follow_pitch():
    heard = sound.from_samples(np.concatenate([tone(80), tone(5000)]), 30)["channels"]
    assert np.mean(heard["band1"][5:25]) > np.mean(heard["band1"][35:55]) + 0.5
    assert np.mean(heard["band8"][35:55]) > np.mean(heard["band8"][5:25]) + 0.5


def test_silence_moves_nothing_and_warns_of_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        heard = sound.from_samples(np.zeros(RATE, dtype=np.float32), 30)
    assert not any(any(values) for values in heard["channels"].values())


def test_head_angles():
    turn = np.radians(30)
    turned = np.array([[np.cos(turn), 0, np.sin(turn)], [0, 1, 0], [-np.sin(turn), 0, np.cos(turn)]])
    assert face._angles(turned) == pytest.approx([30, 0, 0])
    nodded = np.array([[1, 0, 0], [0, np.cos(turn), -np.sin(turn)], [0, np.sin(turn), np.cos(turn)]])
    assert face._angles(nodded) == pytest.approx([0, 30, 0])


def test_lost_frames_are_bridged():
    assert list(face._fill(np.array([np.nan, 1, np.nan, 3]))) == [1, 1, 2, 3]
