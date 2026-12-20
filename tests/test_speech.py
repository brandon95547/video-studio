"""Finding each sound in a recording, and the mouth made from it."""

import numpy as np
import pytest

from videostudio import media, speech
from videostudio.capture import lips, sound
from videostudio.performance import MOUTH


def test_numbers_and_signs_are_said_in_words():
    assert speech.said("2026") == ["twenty", "twenty", "six"]
    assert speech.said("1,250") == ["one", "thousand", "two", "hundred", "fifty"]
    assert speech.said("$20") == ["twenty", "dollars"]
    assert speech.said("50%,") == ["fifty", "percent"]
    assert speech.said("Don’t") == ["don't"]


@pytest.mark.parametrize("recording", [np.zeros(16000), np.zeros(10), np.sin(np.arange(80000) / 4)])
def test_a_recording_without_the_words_is_refused(recording):
    assert speech.align("Hello there, my good friend.", recording.astype(np.float32)) is None


def spoken(*sounds, each=0.2):
    made = [(s, i * each, (i + 1) * each) for i, s in enumerate(sounds)]
    return [speech.Word("word", 0, len(sounds) * each, made)]


def test_every_sound_has_a_shape():
    known = set(lips.SHAPES) | set(lips.GLIDES)
    assert {s for _, sounds in speech.LETTERS for s in sounds.split()} <= known
    assert all(set(rest) <= set(MOUTH) for _, rest in lips.SHAPES.values())


def test_lips_meet_on_m_and_open_on_ah():
    mouth = lips.from_words(spoken("AA", "M", "AA", each=0.2), np.ones(18), 30)
    assert mouth["mouthClose"][8] > 0.9 and mouth["jawOpen"][3] > 0.6
    assert mouth["mouthClose"][3] < 0.1


def test_lips_stay_round_through_a_tongue_sound():
    """In "duke" and "noon", the d, k and n are said with the lips already, or still, rounded."""
    for word in (("D", "UW", "K"), ("N", "UW", "N")):
        mouth = lips.from_words(spoken(*word, each=0.15), np.ones(14), 30)["mouthPucker"]
        assert min(mouth[2], mouth[6], mouth[11]) > 0.5
    wide = lips.from_words(spoken("D", "IY", "T", each=0.15), np.ones(14), 30)
    assert wide["mouthWide"][11] > 0.5 and wide["mouthPucker"].max() < 0.05


def test_rounding_stops_at_a_pause():
    words = spoken("UW", each=0.15) + [speech.Word("w", 0.8, 0.95, [("T", 0.8, 0.95)])]
    assert lips.from_words(words, np.ones(40), 30)["mouthPucker"][25] < 0.1


def test_even_a_very_short_closed_sound_is_seen():
    word = [speech.Word("w", 0, 0.5, [("AA", 0, 0.24), ("B", 0.24, 0.27), ("AA", 0.27, 0.5)])]
    for fps in (24, 30, 60):
        assert lips.from_words(word, np.ones(fps // 2), fps)["mouthClose"].max() > 0.95


def test_a_mouth_without_a_script_still_follows_the_loudness():
    rng = np.random.default_rng(1)
    voice = np.concatenate([np.zeros(media.RATE), rng.normal(size=media.RATE)]).astype(np.float32)
    jaw = np.array(sound.from_samples(voice, 30, "Words it never says")["channels"]["jawOpen"])
    assert jaw[45:].mean() > jaw[:25].mean()
