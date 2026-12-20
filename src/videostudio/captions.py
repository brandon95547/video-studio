"""Captions: the script's words, each with the moment it is said.

The words are known, so nothing has to be recognized. Speech and pauses are found in the
recording, and the words are laid over them: longer words take longer, and pauses fall
where the punctuation is.
"""

import re
import unicodedata
from dataclasses import dataclass

import numpy as np

from . import media

STEP = 0.01  # seconds between loudness readings
PAUSE = 0.16  # a quiet stretch this long is a pause between words
PHRASE_WORDS, PHRASE_LETTERS = 4, 22


@dataclass
class Word:
    text: str
    start: float
    end: float


def words_of(line):
    """The words to show. Emoji are left out: the caption fonts have none."""
    plain = "".join(c for c in line if unicodedata.category(c) not in ("So", "Cs", "Cf", "Co", "Sk"))
    return [w for w in plain.split() if re.search(r"\w", w)]


def _number_sounds(number):
    """The syllables in a number read aloud: 12 has one, 2026 ("twenty twenty-six") has five."""
    if number < 20:
        return (2, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 3, 1, 2, 2, 2, 2, 3, 2, 2)[number]
    if number < 100:
        return (3 if number // 10 == 7 else 2) + (_number_sounds(number % 10) if number % 10 else 0)
    if 1100 <= number < 2000 or 2010 <= number < 2100:
        return _number_sounds(number // 100) + (_number_sounds(number % 100) if number % 100 else 2)
    for size in (1_000_000, 1000, 100):  # each of these words has two syllables
        if number >= size:
            return _number_sounds(number // size) + 2 + (_number_sounds(number % size) if number % size else 0)


def _weight(word):
    """How long a word takes to say, against others: its syllables, and a little for its letters."""
    if digits := re.sub(r"\D", "", word):
        # A code or phone number is read digit by digit.
        sounds = _number_sounds(int(digits)) if len(digits) <= 7 else sum(_number_sounds(int(d)) for d in digits)
        return 1.45 * (sounds + 2 * word.endswith("%") + 2 * ("$" in word))
    letters = re.sub(r"[^\w]", "", word.lower())
    sounds = len(re.findall(r"[aeiouy]+", re.sub(r"e$", "", letters))) or 1
    return sounds + 0.12 * len(letters)


def _ends(word):
    return 2 if re.search(r"[.!?…][\"'”’)]*$", word) else 1 if re.search(r"[,;:—–][\"'”’)]*$", word) else 0


def speech(sound):
    """The stretches of a recording with a voice in them: [(start, end)] in seconds."""
    size = int(media.RATE * STEP)
    count = len(sound) // size
    if not count:
        return []
    loud = np.sqrt((sound[: count * size].reshape(count, size) ** 2).mean(axis=1))
    loud = np.convolve(loud, np.ones(3) / 3, mode="same")
    floor, peak = np.percentile(loud, 5), np.percentile(loud, 95)
    if peak < 1e-4:
        return []
    edges = np.flatnonzero(np.diff(np.concatenate([[0], loud > floor + 0.06 * (peak - floor), [0]])))
    found = []
    for start, end in zip(edges[::2] * STEP, edges[1::2] * STEP, strict=True):
        if found and start - found[-1][1] < PAUSE:
            found[-1][1] = end
        elif end - start > 0.04:
            found.append([start, end])
    return [(float(a), float(b)) for a, b in found]


def _share(words, stretches):
    """How many words fall in each stretch: the split whose lengths and pauses fit best."""
    weights = np.array([_weight(w) for w in words])
    upto = np.concatenate([[0], np.cumsum(weights)])
    pace = sum(b - a for a, b in stretches) / upto[-1]
    count = len(words)
    best = np.full((len(stretches) + 1, count + 1), np.inf)
    cut = np.zeros_like(best, dtype=int)
    best[0, 0] = 0
    for i, (start, end) in enumerate(stretches, 1):
        for last in range(count + 1):
            for first in range(last + 1):
                if best[i - 1, first] == np.inf:
                    continue
                cost = best[i - 1, first] + abs((upto[last] - upto[first]) * pace - (end - start))
                if i < len(stretches) and last > first:
                    cost += (0.8, 0.1, 0)[_ends(words[last - 1])]
                if cost < best[i, last]:
                    best[i, last], cut[i, last] = cost, first
    shares, last = [], count
    for i in range(len(stretches), 0, -1):
        shares.append((cut[i, last], last))
        last = cut[i, last]
    return shares[::-1]


def time_words(line, sound, seconds):
    """Each word of a line with its start and end. Without a voice they spread over the shot."""
    words = words_of(line)
    if not words:
        return []
    stretches = speech(sound) if sound is not None else []
    stretches = stretches or [(min(0.2, seconds / 10), seconds * 0.95)]
    timed = []
    for (start, end), (first, last) in zip(stretches, _share(words, stretches), strict=True):
        mine = words[first:last]
        weights = [_weight(w) for w in mine]
        now = start
        for word, weight in zip(mine, weights, strict=True):
            long = (end - start) * weight / sum(weights)
            timed.append(Word(word, now, now + long))
            now += long
    return timed


def phrases(timed):
    """The words in groups short enough to read at a glance, broken where the speaker breaks."""
    groups = []
    for word in timed:
        group = groups[-1] if groups else None
        if (
            group is None
            or len(group) == PHRASE_WORDS
            or _ends(group[-1].text)
            or word.start - group[-1].end > PAUSE
            or len(" ".join(w.text for w in [*group, word])) > PHRASE_LETTERS
        ):
            groups.append([word])
        else:
            group.append(word)
    return groups
