"""The hand of an art style, laid over finished frames: backdrops, brush strokes, dots, ink and paper.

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


# Backdrops: each gives a whole picture from the style's colors and the moment in seconds.


def _rays(size, colors, now):
    x, y = _grid(*size)
    turn, far = np.arctan2(x, 0.62 - y), np.hypot(x, 0.62 - y)
    around = turn / np.pi * 18
    fan = np.abs(around - np.round(around)) * 2
    made = _mix(np.broadcast_to(colors[0], (*size, 3)), colors[1], 0.55 * (np.round(around) % 2))
    made = _mix(made, colors[2], _between(0.9, 0.96, fan) * (far > 0.3))
    for ring in (0.3, 0.335, 0.86, 0.9, 1.06):
        made = _mix(made, colors[2], _between(0.008, 0.004, np.abs(far - ring)))
    return made


def _swirl(size, colors, now):
    x, y = _grid(*size)
    y = y + 0.1
    far, turn = np.hypot(x, y), np.arctan2(y, x)
    bend = 0.09 * np.sin(5 * turn + 9 * far) + 0.05 * np.sin(3 * turn - 14 * far)
    place = (far + bend) * 9 - now * 0.5 + turn / np.pi * len(colors) / 2
    bands = np.floor(place).astype(int) % len(colors)
    return np.stack(colors)[bands] * (1 - 0.75 * _between(0.9, 1.0, place % 1))[..., None]


def _dream(size, colors, now):
    """An open evening sky over a bare plain, with a moon too large and a long horizon."""
    height, width = size
    x, y = _grid(*size)
    made = _mix(np.broadcast_to(colors[0], (*size, 3)), colors[1], _between(-0.5, 0.18, y))
    puffs = _between(0.5, 0.72, _clouds(height, width, 0.2, 5) - 0.12 * np.abs(y + 0.2))
    made = _mix(made, colors[2], 0.9 * puffs)
    edge = 0.45 * width / height
    far = np.hypot(x - edge * 0.55, y + 0.3)
    moon = 0.9 + 0.1 * _clouds(height, width, 0.05, 9)[..., None]
    made = _mix(made, np.float32([0.97, 0.92, 0.8]) * moon, _between(0.135, 0.132, far) * (0.95 - 0.35 * puffs))
    made = made + 0.13 * (np.exp(-np.maximum(far - 0.13, 0) * 9))[..., None]
    ground = _mix(np.broadcast_to(colors[3], (*size, 3)), colors[4], _between(0.2, 0.55, y))
    made = _mix(made, ground, _between(0.2, 0.203, y))
    for at, drop, big in ((-0.75, -0.16, 0.05), (-0.45, 0.04, 0.026), (0.85, 0.06, 0.034)):
        bob = 0.008 * np.sin(now * 0.8 + at * 9)
        off_x, off_y = (x - edge * at) / big, (y - drop - bob) / big
        ball = np.hypot(off_x, off_y)
        lit = np.clip(0.55 - 0.45 * off_x - 0.45 * off_y, 0.12, 1.1)
        made = _mix(made, colors[5] * lit[..., None], _between(1.03, 0.97, ball))
        shade = np.hypot(off_x, (y - 0.32 - 0.1 * abs(at)) / big * 4)
        made = made * (1 - 0.4 * _between(1.1, 0.4, shade))[..., None]
    return made


def _garland(size, colors, now):
    """A ring of petals and long curved stems behind the head."""
    x, y = _grid(*size)
    made = np.broadcast_to(colors[0], (*size, 3)).astype(np.float32)
    wide = size[1] / size[0] / 2
    y = y + 0.15
    far, turn = np.hypot(x, y), np.arctan2(y, x)
    ring = min(0.3, wide * 0.86)
    made = _mix(made, colors[1], _between(ring, ring - 0.004, far))
    for at, thick in ((1.0, 0.007), (0.93, 0.003), (0.72, 0.003)):
        made = _mix(made, colors[3], _between(thick, thick - 0.003, np.abs(far - ring * at)))
    petals = np.abs(np.sin(turn * 8)) ** 0.6
    reach = ring * (0.745 + 0.16 * petals)
    made = _mix(made, colors[2], _between(0.003, -0.003, far - reach) * (far > ring * 0.74))
    made = _mix(made, colors[3], _between(0.0035, 0.001, np.abs(far - reach)) * (far > ring * 0.73))
    for side in (-1, 1):
        for start, curl in ((0.93, 7.0), (0.78, 5.0)):
            stem = side * wide * (start - 0.1 * np.sin(y * curl + 0.5) ** 2)
            below = y > -0.05 if curl == 5 else y > -0.4
            made = _mix(made, colors[3], _between(0.006, 0.003, np.abs(x - stem)) * below)
            for leaf in np.arange(-0.3, 0.7, 0.13):
                if curl == 5 and leaf < 0:
                    continue
                at = side * wide * (start - 0.1 * np.sin(leaf * curl + 0.5) ** 2)
                a, b = (x - at) * side + 0.03, y - leaf
                blade = np.hypot((a + b) / 0.036, (a - b) / 0.014)
                made = _mix(made, colors[4], _between(1.05, 0.95, blade))
                made = _mix(made, colors[3], _between(0.14, 0.05, np.abs(blade - 1)))
    return made


def _shapes(size, colors, now):
    """Planes, discs and arcs of flat color."""
    x, y = _grid(*size)
    wide = size[1] / size[0] / 2
    x = x / wide
    made = np.broadcast_to(colors[0], (*size, 3)).astype(np.float32)
    for a, b, c, color in ((0.5, 1.0, 0.1, 1), (-0.9, 1.0, 0.32, 2), (1.0, 0.35, 0.62, 3)):
        made = _mix(made, colors[color], _between(0.0, 0.003, a * x * 0.5 + b * y - c))
    x = x * wide
    for across, down, big, color in ((-0.6, -0.3, 0.13, 4), (0.62, -0.22, 0.09, 1), (0.35, -0.42, 0.05, 2)):
        far = np.hypot(x - across * wide, y - down)
        made = _mix(made, colors[color], _between(big, big - 0.003, far))
        made = _mix(made, colors[5], _between(0.004, 0.002, np.abs(far - big * 1.25)))
    for step in range(4):
        far = np.hypot(x - 0.8 * wide, y - 0.1)
        made = _mix(made, colors[5 - step % 2], _between(0.007, 0.004, np.abs(far - 0.06 - step * 0.028)) * (y < 0.1))
    return made


def _hills(size, colors, now):
    x, y = _grid(*size)
    wide = size[1] / size[0] / 2
    made = np.broadcast_to(colors[0], (*size, 3)).astype(np.float32)
    made = _mix(made, colors[1], _between(0.1, 0.098, np.hypot(x - wide * 0.5, y + 0.26)))
    made = _mix(made, colors[2], _between(0.0, 0.002, y - 0.12 - 0.07 * np.sin(x * 4 + 2.2)))
    return _mix(made, colors[3], _between(0.0, 0.002, y - 0.24 + 0.06 * np.sin(x * 3.2 + 0.4)))


def _wash(size, colors, now):
    """Broad patches of color running into each other, darker at the edges: first is the middle."""
    height, width = size
    x, y = _grid(*size)
    made = np.broadcast_to(colors[0], (*size, 3)).astype(np.float32)
    for number, color in enumerate(colors[1:-1]):
        patch = _clouds(height, width, 0.34, 40 + number * 7)
        made = _mix(made, color, _between(0.47, 0.6, patch))
    far = np.hypot(x / (width / height) * 1.1, y + 0.08)
    return _mix(made, colors[-1], _between(0.16, 0.75, far))


BACKDROPS = {
    "wash": _wash,
    "rays": _rays,
    "swirl": _swirl,
    "dream": _dream,
    "garland": _garland,
    "shapes": _shapes,
    "hills": _hills,
}


@lru_cache(16)
def _still_backdrop(kind, size, colors):
    made = np.asarray(BACKDROPS[kind](size, [_rgb(c) for c in colors], 0.0), np.float32)
    made.flags.writeable = False
    return made


# Steps: each takes the picture, its parts and the moment, and gives the picture back.


def backdrop(picture, parts, now, kind, colors):
    moves = kind in ("swirl", "dream")
    size = picture.shape[:2]
    made = (
        BACKDROPS[kind](size, [_rgb(c) for c in colors], now) if moves else _still_backdrop(kind, size, tuple(colors))
    )
    cover = np.clip(parts.max(axis=2) * 6, 0, 1)
    return _mix(np.clip(made, 0, 1), picture, cover)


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


@lru_cache(8)
def _dots(height, width, size):
    """For each point: which dot it is in, and how far from the dot's middle."""
    rows, across = int(height / size) + 3, int(width / size) + 3
    chance = np.random.default_rng(5)
    off = chance.random((rows, across, 2)).astype(np.float32) * 0.7 + 0.15
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    cell_y, cell_x = (y / size).astype(int) + 1, (x / size).astype(int) + 1
    near, which = np.full((height, width), 9.0, np.float32), np.zeros((height, width, 2), np.int32)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            r, c = cell_y + j, cell_x + i
            far = np.hypot(x / size + 1 - c - off[r, c, 0], y / size + 1 - r - off[r, c, 1])
            closer = far < near
            near[closer] = far[closer]
            which[closer] = np.stack([r, c], axis=-1)[closer]
    middle_y = np.clip((np.arange(rows)[:, None] - 1 + off[..., 1]) * size, 0, height - 1).astype(int)
    middle_x = np.clip((np.arange(across)[None] - 1 + off[..., 0]) * size, 0, width - 1).astype(int)
    stray = (chance.random((rows, across, 3)).astype(np.float32) - 0.5) * 2
    return near, which, middle_y, middle_x, stray


def dots(picture, parts, now, size=0.007, stray=0.14, ground="#f3ead8"):
    """Small touches of nearly pure color, which the eye mixes."""
    height, width = picture.shape[:2]
    near, which, middle_y, middle_x, off = _dots(height, width, max(3.0, height * size))
    soft = cv2.GaussianBlur(picture, (0, 0), height * size * 0.25)
    touches = np.clip(soft[middle_y, middle_x] + off * stray, 0, 1)
    made = touches[which[..., 0], which[..., 1]]
    under = _mix(picture, np.broadcast_to(_rgb(ground), picture.shape), np.float32(0.35))
    return _finer(_mix(under, made, _between(0.8, 0.6, near)), picture, parts, 0.7)


def halftone(picture, parts, now, size=0.008, strength=0.35, low=0.15, high=0.75):
    """Printer's dots, larger where the picture is darker."""
    height, width = picture.shape[:2]
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    pitch = max(4.0, height * size)
    a, b = (x + y) / pitch / 1.4142, (x - y) / pitch / 1.4142
    far = np.hypot(a - np.round(a), b - np.round(b))
    big = 0.62 * (1 - _between(low, high, cv2.GaussianBlur(_light(picture), (0, 0), pitch * 0.4)))
    return picture * (1 - strength * _between(0.04, -0.04, far - big))[..., None]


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


def warp(picture, parts, now, amount=0.01, size=0.25, speed=0.0):
    height, width = picture.shape[:2]
    x, y = _grid(height, width)
    k = 2 * np.pi / size
    to_x = (x + amount * np.sin(k * y + 1.3 * np.sin(k * 0.6 * x) + now * speed)) * height + width / 2
    to_y = (y + amount * np.sin(k * x * 0.9 + 1.1 * np.cos(k * 0.5 * y) + now * speed * 0.8)) * height + height / 2
    return cv2.remap(picture, to_x, to_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def paper(picture, parts, now, strength=0.08, size=0.004, weave=False):
    """The tooth of paper, or the weave of canvas."""
    height, width = picture.shape[:2]
    tooth = _noise(height, width, max(1.5, height * size), 11) + _noise(height, width, height * size * 5, 12) - 1
    if weave:
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        pitch = max(3.0, height * size)
        tooth = tooth * 0.5 + 0.35 * np.sin(2 * np.pi * x / pitch) * np.sin(2 * np.pi * y / pitch)
    return picture * (1 + strength * tooth)[..., None]


def film(picture, parts, now, grain=0.05, corners=0.3):
    """Old film: grain that changes 12 times a second, and darker corners."""
    height, width = picture.shape[:2]
    made = _noise(height, width, max(1.4, height * 0.0016), 100 + int(now * 12) % 8)
    x, y = _grid(height, width)
    far = np.hypot(x / (width / height), y)
    return (picture + grain * 2 * (made - 0.5)[..., None]) * (1 - corners * _between(0.35, 0.72, far))[..., None]


def glow(picture, parts, now, strength=0.35, size=0.03, above=0.6):
    """Bright parts spill into the air around them."""
    bright = picture * _between(above, 1.0, _light(picture))[..., None]
    return 1 - (1 - np.clip(picture, 0, 1)) * (1 - strength * cv2.GaussianBlur(bright, (0, 0), picture.shape[0] * size))


def haze(picture, parts, now, color="#b9b7a4", strength=0.4):
    """Mist, thicker toward the ground and in drifting veils."""
    height, width = picture.shape[:2]
    _, y = _grid(height, width)
    veil = 0.45 + 0.4 * y + 0.5 * (_clouds(height, width, 0.3, 15) - 0.5)
    return _mix(
        picture, np.broadcast_to(_rgb(color), picture.shape), np.clip(strength * veil * 2, 0, 1).astype(np.float32)
    )


STEPS = {f.__name__: f for f in (backdrop, grade, brush, dots, halftone, ink, warp, paper, film, glow, haze)}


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
