"""The hand of an art style, laid over finished frames: brush strokes, ink, paper and glow.

A style lists its steps in order (library/styles). Each step is one function here, given the
picture as values from 0 to 1. Sizes are parts of the picture's height, so a draft and a final
look alike. Nothing is random from frame to frame, which keeps strokes and grain from boiling.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import cv2
import numpy as np

LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def _rgb(color):
    return np.array([int(color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def _light(picture):
    return picture @ LUMA


def _between(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def _mix(under, over, share):
    share = share[..., None] if share.ndim == 2 else share
    return under + (over - under) * share


@lru_cache(64)
def _noise(height, width, size, seed=1):
    """Soft blotches about `size` pixels across, from 0 to 1."""
    made = np.random.default_rng(seed).random((max(2, int(height / size) + 2), max(2, int(width / size) + 2)))
    made = cv2.resize(made.astype(np.float32), (width, height), interpolation=cv2.INTER_CUBIC)
    made.flags.writeable = False
    return made


def _clouds(height, width, size, seed=1):
    layers = [_noise(height, width, max(1.5, size * height / 2**i), seed + i) / 2**i for i in range(5)]
    return sum(layers) / sum(1 / 2**i for i in range(5))


def _grid(height, width):
    """Across and down from the middle, in parts of the height."""
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    return (x - width / 2) / height, (y - height / 2) / height


# Steps: each takes the picture, its parts and the moment, and gives the picture back.


def grade(picture, parts, now, saturation=1.0, contrast=1.0, dark=None, bright=None, amount=0.5, warmth=0.0):
    """Color as a whole: how strong it is, and what its shadows and its lights lean toward."""
    made = 0.5 + (picture - 0.5) * contrast
    grey = _light(made)[..., None]
    made = grey + (made - grey) * saturation
    if dark:
        made = _mix(made, _rgb(dark) * (0.55 + 0.9 * grey), amount * (1 - _between(0.0, 0.6, grey)))
    if bright:
        made = _mix(made, _rgb(bright) * (0.45 + 0.6 * grey), amount * _between(0.4, 1.0, grey))
    return made * np.float32([1 + warmth, 1, 1 - warmth])


def _along(picture):
    """The direction a brush would follow at each point: along edges, not across them."""
    grey = cv2.GaussianBlur(_light(picture), (0, 0), 1.5)
    dx, dy = cv2.Sobel(grey, cv2.CV_32F, 1, 0), cv2.Sobel(grey, cv2.CV_32F, 0, 1)
    wide = picture.shape[0] * 0.008
    a, b, c = (cv2.GaussianBlur(v, (0, 0), wide) for v in (dx * dx, dx * dy, dy * dy))
    height, width = grey.shape
    # Where nothing guides it, the brush wanders in slow curves.
    free = _noise(height, width, height * 0.22, 3) * np.pi * 1.6
    weak = 2e-5
    turn = 0.5 * np.arctan2(2 * b + weak * np.sin(2 * free), a - c + weak * np.cos(2 * free)) + np.pi / 2
    return np.cos(turn), np.sin(turn)


def _finer(made, picture, parts, much):
    """Eyes and mouths are done with a finer brush, so a face can still act."""
    face = (parts[..., 2] > 0.95).astype(np.float32)
    return _mix(made, picture, much * cv2.GaussianBlur(face, (0, 0), max(0.8, picture.shape[0] * 0.0015)))


def brush(picture, parts, now, size=0.01, strength=0.35, loose=0.0):
    """Paint: color gathered into strokes that follow the forms, with the bristles showing."""
    height, width = picture.shape[:2]
    reach = max(2, round(height * size / 2))
    # Each point takes the calmest of the patches around it, which clears detail but keeps edges.
    side = reach * 2 + 1
    mean = cv2.blur(picture, (side, side))
    rough = (cv2.blur(picture * picture, (side, side)) - mean * mean).sum(axis=2)
    best, calm = None, None
    for step in range(8):
        turn = step * np.pi / 4
        move = np.float32([[1, 0, reach * np.cos(turn)], [0, 1, reach * np.sin(turn)]])
        options = {"flags": cv2.INTER_NEAREST, "borderMode": cv2.BORDER_REPLICATE}
        here = cv2.warpAffine(mean, move, (width, height), **options)
        stir = cv2.warpAffine(rough, move, (width, height), **options)
        if best is None:
            best, calm = here, stir
        else:
            better = stir < calm
            best, calm = np.where(better[..., None], here, best), np.where(better, stir, calm)
    across, down = _along(best)
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    if loose:
        # The hand misses the line a little.
        x0 = x + (_noise(height, width, height * 0.03, 21) - 0.5) * height * loose
        y0 = y + (_noise(height, width, height * 0.03, 22) - 0.5) * height * loose
        best = cv2.remap(best, x0, y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    grain = _noise(height, width, max(2.0, height * size * 0.4), 7)
    strokes, color = grain.copy(), best.copy()
    steps, stride = 7, height * size * 0.32
    for way in (-1, 1):
        at_x, at_y = x.copy(), y.copy()
        for _ in range(steps):
            at_x = at_x + way * stride * across
            at_y = at_y + way * stride * down
            strokes += cv2.remap(grain, at_x, at_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            color += cv2.remap(best, at_x, at_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    total = 2 * steps + 1
    strokes = cv2.GaussianBlur((strokes / total - 0.5) * 2.4, (0, 0), 0.7)
    made = _mix(best, color / total, np.full((height, width), 0.55, np.float32))
    # Lit from the upper left, ridges of paint catch the light.
    ridge = strokes - np.roll(strokes, (1, 1), (0, 1))
    made = made * (1 + strength * strokes)[..., None] + (strength * 0.4 * ridge)[..., None]
    return _finer(made, picture, parts, 0.75)


def ink(picture, parts, now, width=0.003, color="#15121a", rough=0.0):
    """Lines around the parts."""
    height, across = picture.shape[:2]
    kernel = np.ones((3, 3), np.uint8)
    edge = (cv2.dilate(parts, kernel) - cv2.erode(parts, kernel)).max(axis=2) > 0.05
    # Softened and cut again, which takes the stairs out of a slanted line.
    edge = cv2.GaussianBlur(edge.astype(np.float32), (0, 0), 1.5) > 0.42
    far = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 5)
    half = height * width / 2 - 0.5
    if rough:
        half = half * (1 + rough * 2 * (_noise(height, across, height * 0.02, 31) - 0.5))
    line = np.clip(half - far + 1.0, 0, 1)
    return _mix(
        picture, np.broadcast_to(_rgb(color), picture.shape), cv2.GaussianBlur(line.astype(np.float32), (0, 0), 0.6)
    )


def paper(picture, parts, now, strength=0.08, size=0.004, weave=False):
    """The tooth of paper, or the weave of canvas."""
    height, width = picture.shape[:2]
    tooth = _noise(height, width, max(1.5, height * size), 11) + _noise(height, width, height * size * 5, 12) - 1
    if weave:
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        pitch = max(3.0, height * size)
        tooth = tooth * 0.5 + 0.35 * np.sin(2 * np.pi * x / pitch) * np.sin(2 * np.pi * y / pitch)
    return picture * (1 + strength * tooth)[..., None]


def glow(picture, parts, now, strength=0.35, size=0.03, above=0.6):
    """Bright parts spill into the air around them."""
    bright = picture * _between(above, 1.0, _light(picture))[..., None]
    return 1 - (1 - np.clip(picture, 0, 1)) * (1 - strength * cv2.GaussianBlur(bright, (0, 0), picture.shape[0] * size))


STEPS = {step.__name__: step for step in (grade, brush, ink, paper, glow)}


def apply(picture, parts, steps, now):
    made = picture
    for step in steps:
        settings = dict(step)
        made = np.clip(STEPS[settings.pop("do")](made, parts, now, **settings), 0, 1).astype(np.float32)
    return made


def _read(file):
    return cv2.cvtColor(cv2.imread(str(file)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255


def frames(folder, numbers, steps, fps, stop=None):
    """Paints drawn frames where they are, several at once. Stops early if stop() says so."""

    def one(number):
        if stop and stop():
            return
        file = folder / f"{number:04d}.png"
        made = apply(_read(file), _read(folder / f"parts{number:04d}.png"), steps, (number - 1) / fps)
        cv2.imwrite(str(file), cv2.cvtColor((made * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))

    with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as workers:
        list(workers.map(one, numbers))
