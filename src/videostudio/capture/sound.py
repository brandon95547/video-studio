"""Turns a recording into a performance: the mouth for a voice, eight bands for music."""

import numpy as np

from .. import media, performance, speech
from . import lips

WINDOW = 1024
BAND_EDGES = np.geomspace(60, 7000, len(performance.BANDS) + 1)


def _spectra(sound, fps):
    count = max(1, int(np.ceil(len(sound) / media.RATE * fps)))
    padded = np.pad(sound, WINDOW)
    centers = (np.arange(count) / fps * media.RATE).astype(int) + WINDOW
    blocks = np.stack([padded[c - WINDOW // 2 : c + WINDOW // 2] for c in centers])
    return blocks, np.abs(np.fft.rfft(blocks * np.hanning(WINDOW), axis=1))


def _level(values):
    """0 at the recording's own quiet, 1 at its loud parts."""
    low, high = np.percentile(values, 5), np.percentile(values, 95)
    if high - low < 1e-6:
        return np.zeros_like(values)
    return np.clip((values - low) / (high - low), 0, 1)


def _ease(values, rise=0.75, fall=0.4):
    """Quick to open and slower to settle, the way mouths and meters move."""
    out, now = np.empty_like(values), 0.0
    for i, value in enumerate(values):
        now += (value - now) * (rise if value > now else fall)
        out[i] = now
    return out


def from_samples(sound, fps, line=""):
    """The mouth follows the line's own sounds where the recording says it, and the loudness where not."""
    blocks, spectra = _spectra(sound, fps)
    freqs = np.fft.rfftfreq(WINDOW, 1 / media.RATE)
    loud = _level(np.sqrt((blocks**2).mean(axis=1)))

    # Bright sounds (ee, s) spread the mouth; dark ones (oo, o) round it.
    vocal = (freqs > 250) & (freqs < 4000)
    energy = spectra[:, vocal].sum(axis=1) + 1e-9
    bright = _level(np.log((spectra[:, vocal] * freqs[vocal]).sum(axis=1) / energy + 1))
    channels = {
        "jawOpen": _ease(loud**0.8 * (1 - 0.35 * bright)),
        "mouthSmile": _ease(0.45 * bright * loud),
        "mouthPucker": _ease(0.8 * (1 - bright) * loud),
    }
    words = speech.align(line, sound) if line else None
    if words:
        channels = lips.from_words(words, loud, fps)
    for name, low, high in zip(performance.BANDS, BAND_EDGES, BAND_EDGES[1:], strict=False):
        inside = (freqs >= low) & (freqs < high)
        channels[name] = _ease(_level(np.log1p(spectra[:, inside].mean(axis=1))))
    return performance.make(fps, channels)


def from_file(file, fps, line=""):
    return from_samples(media.samples(file), fps, line)
