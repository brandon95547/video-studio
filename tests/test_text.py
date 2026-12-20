import numpy as np
import pytest

from videostudio import captions, storyboard
from videostudio.lettering import Lettering
from videostudio.media import RATE
from videostudio.storyboard import Shot, Text


def voice(*parts):
    """Sound and silence by turns, in seconds."""
    tone = [np.sin(np.arange(int(RATE * s)) / 4) * (i % 2 == 0) for i, s in enumerate(parts)]
    return np.concatenate(tone).astype(np.float32)


def test_words_keep_to_the_speech_and_break_at_the_pause():
    timed = captions.time_words("Hello there, my friends.", voice(1.0, 0.5, 1.0), 2.5)
    assert [w.text for w in timed] == ["Hello", "there,", "my", "friends."]
    assert timed[1].end == pytest.approx(1.0, abs=0.05)
    assert timed[2].start == pytest.approx(1.5, abs=0.05)
    assert all(a.end <= b.start + 1e-6 for a, b in zip(timed, timed[1:], strict=False))


def test_a_shot_without_a_voice_spreads_its_words():
    timed = captions.time_words("One two three", None, 3.0)
    assert 0 < timed[0].start < timed[-1].end < 3.0


@pytest.mark.parametrize("sound", [np.zeros(RATE, np.float32), np.zeros(0, np.float32)])
def test_silence_still_shows_the_words(sound):
    assert len(captions.time_words("Quiet please", sound, 1.0)) == 2


def test_more_pauses_than_words():
    timed = captions.time_words("Wow. Yes.", voice(0.3, 0.4, 0.3, 0.4, 0.3), 1.7)
    assert [w.text for w in timed] == ["Wow.", "Yes."]


@pytest.mark.parametrize("number, sounds", [(12, 1), (77, 5), (2026, 5), (1900, 4), (300, 3), (1_000_000, 3)])
def test_numbers_take_as_long_as_they_are_said(number, sounds):
    assert captions._number_sounds(number) == sounds


def test_phrases_are_short_and_end_with_the_sentence():
    groups = captions.phrases(captions.time_words("Go now. This is a much longer thing to say", None, 4.0))
    assert [w.text for w in groups[0]] == ["Go", "now."]
    assert all(len(g) <= captions.PHRASE_WORDS for g in groups)


def test_emoji_are_left_out():
    assert captions.words_of("Hi 🎉 there ✨") == ["Hi", "there"]


def lettering(look=None, seconds=2.0, **shot):
    return Lettering(Shot("a", "x", **shot), Text(**(look or {})), "vertical", (270, 480), seconds, None)


def test_the_word_being_said_is_the_one_marked():
    made = lettering({"captions": "highlight"}, line="One two three")
    marked = [made.at(now)[2] for now in np.arange(0.2, 1.9, 0.05)]
    assert marked[0] == 0
    assert marked[-1] == 2
    assert marked == sorted(marked)


@pytest.mark.parametrize("style", storyboard.CAPTIONS[1:])
@pytest.mark.parametrize("font", storyboard.FONTS)
def test_every_look_stays_inside_the_picture(style, font):
    line = "Supercalifragilisticexpialidocious words"
    picture = lettering({"captions": style, "font": font}, line=line, title="A very long title for a shot").preview()
    left, _, right, _ = picture.getbbox()
    assert left > 5
    assert right < 265


def test_a_shot_with_no_words_shows_nothing():
    assert not lettering({"captions": "highlight"})
    assert lettering({"captions": "highlight"}).preview().getbbox() is None


def test_the_pictures_last_as_long_as_the_shot(tmp_path):
    runs = lettering({"captions": "word"}, line="One two", title="Hi").write(tmp_path, 30)
    assert sum(seconds for _, seconds in runs) == pytest.approx(2.0)


def test_a_bad_look_is_named():
    with pytest.raises(storyboard.StoryboardError, match="captions"):
        storyboard.parse({"shots": [{"id": "a", "scene": "bright-studio", "seconds": 1}], "text": {"captions": "huge"}})
