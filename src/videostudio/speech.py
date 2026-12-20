"""Finds each word, and each sound in it, in a recording of a known line.

PocketSphinx knows how English sounds and how its words are said. Told the words, it only
has to find where each sound falls. It runs on this computer.
"""

import logging
import re
import threading
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from pocketsphinx import Decoder

from .media import RATE

FRAME = 0.01  # seconds in one of its steps
LONGEST = 1.2  # seconds; a single sound held longer means the recording says something else
ROOM = 0.2  # seconds of quiet put before and after, so a word may start at once
_one_at_a_time = threading.Lock()
log = logging.getLogger("videostudio")

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen"
).split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
# For a word the dictionary doesn't have, such as a name: what its letters usually say.
LETTERS = [
    ("tion", "SH AH N"), ("igh", "AY"), ("tch", "CH"), ("ph", "F"), ("sh", "SH"), ("ch", "CH"), ("th", "TH"),
    ("ck", "K"), ("ng", "NG"), ("wh", "W"), ("qu", "K W"), ("ee", "IY"), ("ea", "IY"), ("oo", "UW"), ("ou", "AW"),
    ("ow", "OW"), ("oi", "OY"), ("oy", "OY"), ("ai", "EY"), ("ay", "EY"), ("au", "AO"), ("ar", "AA R"), ("er", "ER"),
    ("or", "AO R"), ("a", "AE"), ("b", "B"), ("c", "K"), ("d", "D"), ("e", "EH"), ("f", "F"), ("g", "G"), ("h", "HH"),
    ("i", "IH"), ("j", "JH"), ("k", "K"), ("l", "L"), ("m", "M"), ("n", "N"), ("o", "OW"), ("p", "P"), ("q", "K"),
    ("r", "R"), ("s", "S"), ("t", "T"), ("u", "AH"), ("v", "V"), ("w", "W"), ("x", "K S"), ("y", "IY"), ("z", "Z"),
]  # fmt: skip


@dataclass
class Word:
    text: str
    start: float
    end: float
    sounds: list = field(default_factory=list)  # (sound, start, end)


def words_of(line):
    """The words to show. Emoji are left out: the caption fonts have none."""
    plain = "".join(c for c in line if unicodedata.category(c) not in ("So", "Cs", "Cf", "Co", "Sk"))
    return [w for w in plain.split() if re.search(r"\w", w)]


def number_words(number, year=False):
    if number < 20:
        return [ONES[number]]
    if number < 100:
        return [TENS[number // 10]] + ([ONES[number % 10]] if number % 10 else [])
    if year and (1100 <= number < 2000 or 2010 <= number < 2100):  # or any number said like one
        rest = number % 100
        return number_words(number // 100) + (
            ["hundred"] if not rest else (["oh"] if rest < 10 else []) + number_words(rest)
        )
    for size, name in ((1_000_000, "million"), (1000, "thousand"), (100, "hundred")):
        if number >= size:
            return number_words(number // size) + [name] + (number_words(number % size) if number % size else [])


def said(word):
    """The plain words someone says for a written one: "$20" is twenty dollars."""
    plain = unicodedata.normalize("NFKD", word.lower().replace("’", "'"))
    plain = "".join(c for c in plain if not unicodedata.combining(c)).replace("&", " and ")
    spoken = []
    for part in re.findall(r"\d{1,3}(?:,\d{3})+|\d+|[a-z']+", plain):
        if part[0].isdigit():
            digits = part.replace(",", "")
            year = digits == part and "$" not in plain
            spoken += number_words(int(digits), year) if len(digits) <= 7 else [ONES[int(d)] for d in digits]
        elif part := part.strip("'"):
            spoken.append(part)
    return spoken + ["percent"] * ("%" in word) + ["dollars"] * ("$" in word)


def _sounds_of(word):
    """A guess at how an unknown word is said."""
    out, rest = [], re.sub(r"(.)\1", r"\1", re.sub(r"(?<=[a-z]{2}[^aeiou])e$", "", re.sub(r"[^a-z]", "", word)))
    while rest:
        letters, sounds = next((a, b) for a, b in LETTERS if rest.startswith(a))
        out.append(sounds)
        rest = rest[len(letters) :]
    return " ".join(out)


@lru_cache(1)
def _decoder():
    # The wide beams keep it from giving up on an unusual voice.
    return Decoder(lm=None, loglevel="FATAL", beam=1e-80, wbeam=1e-60, pbeam=1e-80)


def _listen(decoder, samples):
    decoder.start_utt()
    decoder.process_raw(samples, full_utt=True)
    decoder.end_utt()


def _find(told, samples):
    """Each told word's sounds as (sound, first step, last step), or None."""
    with _one_at_a_time:
        decoder = _decoder()
        for word in told:
            if decoder.lookup_word(word) is None:
                decoder.add_word(word, _sounds_of(word) or "AH", True)
        try:
            decoder.set_align_text(" ".join(told))
            _listen(decoder, samples)
            decoder.set_alignment()
            _listen(decoder, samples)
            # Copied while stepping through: its words and sounds can't be read after the step.
            return [
                [(sound.name, sound.start, sound.start + sound.duration) for sound in word]
                for word in decoder.get_alignment()
                if not word.name.startswith(("<", "[", "+"))
            ]
        except (RuntimeError, TypeError) as error:
            log.info("the recording doesn't follow the script: %s", error)
            return None


def align(line, sound):
    """The line's words with their times and sounds, or None where the recording doesn't fit them."""
    shown = words_of(line)
    spoken = [said(w) for w in shown]
    told = [w for words in spoken for w in words]
    if not told or len(sound) < RATE // 5 or np.abs(sound).max() < 1e-4:
        return None
    room = np.zeros(round(RATE * ROOM))
    samples = np.concatenate([room, sound / np.abs(sound).max() * 0.8, room])
    found = _find(told, (samples * 32767).astype("<i2").tobytes())
    if not found or len(found) != len(told):
        return None
    if max((end - start) * FRAME for word in found for _, start, end in word) > LONGEST:
        log.info("the recording doesn't follow the script: the words don't fill it")
        return None

    def at(step):
        return min(max(step * FRAME - ROOM, 0.0), len(sound) / RATE)

    out, heard = [], iter(found)
    for text, words in zip(shown, spoken, strict=True):
        sounds = [(name, at(start), at(end)) for _ in words for name, start, end in next(heard)]
        if sounds:
            out.append(Word(text, sounds[0][1], sounds[-1][2], sounds))
    return out
