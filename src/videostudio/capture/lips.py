"""The shape a mouth takes for each sound of speech, and how it flows from one to the next."""

import numpy as np

from ..performance import MOUTH

# jawOpen, then whatever else the sound needs. Sounds are ARPAbet's, as speech.py names them.
SHAPES = {
    # Lips meet
    "M": (0.0, {"mouthClose": 1}), "B": (0.0, {"mouthClose": 1}), "P": (0.0, {"mouthClose": 1}),
    # Lower lip to the upper teeth
    "F": (0.12, {"lipBite": 1}), "V": (0.12, {"lipBite": 1}),
    # Tongue to or between the teeth
    "TH": (0.24, {"tongueUp": 1}), "DH": (0.22, {"tongueUp": 0.9}),
    "T": (0.18, {"tongueUp": 0.6, "mouthWide": 0.2}), "D": (0.2, {"tongueUp": 0.6, "mouthWide": 0.15}),
    "N": (0.2, {"tongueUp": 0.6, "mouthWide": 0.15}), "L": (0.3, {"tongueUp": 0.9}),
    # Teeth close together
    "S": (0.13, {"mouthWide": 0.5}), "Z": (0.14, {"mouthWide": 0.45}),
    "SH": (0.16, {"mouthFunnel": 0.8}), "ZH": (0.16, {"mouthFunnel": 0.8}),
    "CH": (0.16, {"mouthFunnel": 0.75}), "JH": (0.16, {"mouthFunnel": 0.7}),
    # Made at the back, so the lips take after their neighbors
    "K": (0.24, {}), "G": (0.24, {}), "NG": (0.24, {}), "HH": (0.3, {}),
    # Rounded
    "R": (0.2, {"mouthFunnel": 0.45, "mouthPucker": 0.15}), "ER": (0.26, {"mouthFunnel": 0.45}),
    "W": (0.08, {"mouthPucker": 1}), "Y": (0.16, {"mouthWide": 0.5}),
    # Vowels
    "AA": (0.85, {}), "AE": (0.7, {"mouthWide": 0.4}), "AH": (0.5, {}),
    "AO": (0.62, {"mouthFunnel": 0.6}), "EH": (0.5, {"mouthWide": 0.35}), "IH": (0.32, {"mouthWide": 0.4}),
    "IY": (0.2, {"mouthWide": 0.85}), "UH": (0.28, {"mouthFunnel": 0.55, "mouthPucker": 0.2}),
    "UW": (0.14, {"mouthPucker": 0.9}),
}  # fmt: skip
GLIDES = {  # vowels that move from one shape to another
    "AW": ("AA", "UW"), "AY": ("AA", "IH"), "EY": ("EH", "IY"), "OW": ("AO", "UW"), "OY": ("AO", "IH"),
}  # fmt: skip
# Made by the tongue alone, so the lips keep the shape of the vowels around them.
BY_TONGUE = ("T", "D", "N", "L", "K", "G", "NG", "HH")
LIPS = [MOUTH.index(name) for name in ("mouthWide", "mouthFunnel", "mouthPucker")]
ROUND = [MOUTH.index(name) for name in ("mouthFunnel", "mouthPucker")]
MUST_SHOW = ("mouthClose", "lipBite")  # missed for even a moment, these look wrong
FINE = 200  # steps a second, to flow between sounds
SOFT = 0.034  # seconds a shape blends into its neighbors
EARLY = 0.03  # seconds the lips move ahead of the sound
ROUND_EARLY = 0.04  # seconds sooner still that they round, and they let go as much later
SHORTEST = 0.055  # seconds a closed mouth has to last to be seen


def _target(sound):
    jaw, rest = SHAPES[sound]
    return np.array([{"jawOpen": jaw, **rest}.get(name, 0.0) for name in MOUTH])


def _flow(words):
    """Every sound with its shapes in order: [[shape, start, end, made by the tongue], ...]."""
    shapes = []
    for sound, start, end in (s for word in words for s in word.sounds):
        if sound in GLIDES:
            first, second = GLIDES[sound]
            middle = start + (end - start) * 0.55
            shapes += [[_target(first), start, middle, False], [_target(second) * 0.8, middle, end, False]]
        elif sound in SHAPES:
            shapes.append([_target(sound), start, end, sound in BY_TONGUE])
    for at, (shape, start, end, by_tongue) in enumerate(shapes):
        if not by_tongue:
            continue
        # The nearest sound on each side that does shape the lips, unless a pause lies between.
        after = next((s for s in shapes[at + 1 :] if not s[3]), None)
        before = next((s for s in reversed(shapes[:at]) if not s[3]), None)
        near = [(s[0][LIPS], much) for s, much, gap in (
            (after, 0.6, after and after[1] - end), (before, 0.4, before and start - before[2])
        ) if s and gap < 0.25]  # fmt: skip
        if near:
            shape[LIPS] = sum(lips * much for lips, much in near) / sum(much for _, much in near)
    return shapes


def _blur(values, seconds):
    reach = int(seconds * 3 * FINE)
    bell = np.exp(-0.5 * (np.arange(-reach, reach + 1) / (seconds * FINE)) ** 2)
    padded = np.pad(values, ((reach, reach), (0, 0)), mode="edge")
    return np.stack([np.convolve(column, bell / bell.sum(), mode="valid") for column in padded.T], axis=1)


def from_words(words, loud, fps):
    """The mouth's channels for spoken words, one value a frame. loud is 0 to 1, one value a frame."""
    seconds = len(loud) / fps
    steps = int(seconds * FINE) + 1
    track = np.zeros((steps, len(MOUTH)))
    firm = {name: np.zeros(steps) for name in MUST_SHOW}

    def put(shape, start, end):
        track[max(0, int((start - EARLY) * FINE)) : max(0, int(np.ceil((end - EARLY) * FINE)))] = shape

    for shape, start, end, _ in _flow(words):
        put(shape, start, end)
    for sound, start, end in (s for word in words for s in word.sounds):
        for name in MUST_SHOW:
            if name in SHAPES.get(sound, (0, {}))[1]:
                middle, half = (start + end) / 2 - EARLY, max(SHORTEST, end - start) / 2
                away = np.abs(np.arange(steps) / FINE - middle) - half
                firm[name] = np.maximum(firm[name], np.clip(1 - away / 0.035, 0, 1))

    # Rounding starts sooner and ends later than the sound that needs it.
    reach = int(ROUND_EARLY * FINE)
    padded = np.pad(track[:, ROUND], ((reach, reach), (0, 0)), mode="edge")
    track[:, ROUND] = np.max([padded[k : k + steps] for k in range(2 * reach + 1)], axis=0)
    track = _blur(track, SOFT)
    at = np.minimum((np.arange(len(loud)) / fps * FINE).astype(int), steps - 1)
    channels = {name: track[at, i] for i, name in enumerate(MOUTH)}
    for name in MUST_SHOW:
        channels[name] = np.maximum(channels[name], firm[name][at])
    # Said louder, the jaw opens wider.
    channels["jawOpen"] = channels["jawOpen"] * (0.6 + 0.5 * loud)
    channels["tongueUp"] = channels["tongueUp"] * (1 - channels["mouthClose"])
    return channels
