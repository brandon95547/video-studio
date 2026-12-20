"""Captions: the script's words, each with the moment it is said.

The words are known, so each is looked for in the recording (speech.py). Where the recording
doesn't follow the script, the words are laid over its speech and pauses instead: longer
words take longer, and pauses fall where the punctuation is.
"""

import re

import numpy as np

from . import media, speech
from .speech import Word, words_of

STEP = 0.01  # seconds between loudness readings
PAUSE = 0.16  # a quiet stretch this long is a pause between words
PHRASE_WORDS, PHRASE_LETTERS = 4, 22


def _weight(word):
    """How long a word takes to say, against others: its syllables, and a little for its letters."""
    plain = speech.said(word) or [re.sub(r"\W", "", word)]
    sounds = sum(len(re.findall(r"[aeiouy]+", re.sub(r"e$", "", w))) or 1 for w in plain)
    return sounds + 0.12 * sum(len(w) for w in plain)


def _ends(word):
    return 2 if re.search(r"[.!?…][\"'”’)]*$", word) else 1 if re.search(r"[,;:—–][\"'”’)]*$", word) else 0


def voiced(sound):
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
    if sound is not None and (found := speech.align(line, sound)):
        return found
    stretches = voiced(sound) if sound is not None else []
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
