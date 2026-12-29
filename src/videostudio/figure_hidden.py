"""Colors the parts of a figure its picture never shows: the back and the sides. Runs in Stable Fast 3D's own Python.

The tool's own colors there are a blur of everything it might be. What the picture does show is where each color
leaves the front: a sweater's edge carries on round the back at the same height, and so does a trouser leg's. So
each hidden spot takes one of the picture's own colors, weighing how near that color leaves the front (up and down
counts for more than around), what the tool guessed there, and what its neighbors took.
"""

import numpy as np
from scipy import sparse
from scipy.cluster.vq import kmeans2
from scipy.sparse.csgraph import dijkstra

COLORS = 10  # how many colors the picture is sorted into at first
ALIKE = 22.0  # colors nearer than this, in Lab, are one color in other light
LIGHT = 0.4  # how much light and dark count beside hue: one color runs from lit to shaded
MAIN = 1.0  # how much a color that covers more of the front's edge is favored
UPRIGHT = 3.0  # how much farther up and down counts than around
GUESS = 0.04  # how much the tool's guess counts, for each step of difference in Lab
TRAVEL = 6.0  # how much the way from the front counts, for each unit (a figure is about 1.4 tall)
TOGETHER = 6.0  # how much a spot's neighbors count
ROUNDS = 60
SHADE = 0.5  # how much of the tool's own light and dark is kept
OWN = 0.3  # how much of the exact color at the front's edge is carried on: the rest is that color's usual look, so a
# shadow or a shine at the edge doesn't run round the back
EVEN = 40  # how many times colors are evened out with their neighbors', so the front's edge leaves no streaks


def lab(rgb):
    """sRGB (0 to 1) as Lab, where equal steps look equally different."""
    linear = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    xyz = linear @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz = xyz / [0.9505, 1.0, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def weld(points, faces):
    """The shape with points in the same place made one: (points, faces, which one each old point became)."""
    _, first, joined = np.unique(np.round(points, 5), axis=0, return_index=True, return_inverse=True)
    joined = joined.reshape(-1)
    return points[first], joined[faces], joined


def _neighbors(points, faces):
    """Which points share an edge, and how far apart they are with up and down counting for more."""
    pairs = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    pairs = pairs[pairs[:, 0] != pairs[:, 1]]
    far = np.linalg.norm((points[pairs[:, 0]] - points[pairs[:, 1]]) * [1, UPRIGHT, 1], axis=1) + 1e-6
    count = len(points)
    rows, cols = np.concatenate([pairs, pairs[:, ::-1]]).T
    ways = sparse.csr_matrix((np.tile(far, 2), (rows, cols)), (count, count))
    touch = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), (count, count))
    share = sparse.diags(1 / np.maximum(np.asarray(touch.sum(1)).ravel(), 1)) @ touch
    return ways, share


def _sorted(shown):
    """The picture's few colors: (each one's middle, which one each shown point is)."""
    middles, sort = kmeans2(shown, min(COLORS, len(np.unique(shown, axis=0))), minit="++", seed=0)
    kinds = [k for k in range(len(middles)) if (sort == k).any()]
    middles, sizes = middles[kinds], np.bincount(sort)[kinds].astype(float)
    sort = np.searchsorted(kinds, sort)
    while len(middles) > 1:
        apart = np.linalg.norm(middles[:, None] - middles[None], axis=2) + np.diag(np.full(len(middles), np.inf))
        a, b = sorted(np.unravel_index(apart.argmin(), apart.shape))
        if apart[a, b] > ALIKE:
            break
        middles[a] = (middles[a] * sizes[a] + middles[b] * sizes[b]) / (sizes[a] + sizes[b])
        sizes[a] += sizes[b]
        middles, sizes = np.delete(middles, b, 0), np.delete(sizes, b)
        sort = np.where(sort == b, a, sort)
        sort = np.where(sort > b, sort - 1, sort)
    return middles, sort


def carry_round(points, faces, seen, photo, guess):
    """Each point's color, with the hidden ones (not seen) taken from those the picture shows.

    Returns (chances, colors): how likely each point is to be each of the picture's colors, and what that color
    looks like there. A spot between points blends the chances, then takes the likeliest, so an edge stays an edge.
    """
    ways, share = _neighbors(points, faces)
    middles, sort = _sorted(lab(photo[seen]) * [LIGHT, 1, 1])
    kinds = range(len(middles))
    of = np.full(len(points), -1)
    of[seen] = sort
    rim = seen & (share @ (~seen).astype(float) > 0)  # where the front ends: an eye in the middle is never carried on

    cost = np.full((len(points), len(kinds)), 1e3)
    colors = np.zeros((len(points), len(kinds), 3))
    guessed = lab(guess) * [LIGHT, 1, 1]
    for i, k in enumerate(kinds):
        usual = np.median(photo[seen][sort == k], axis=0)
        colors[:, i] = usual
        starts = np.flatnonzero(rim & (of == k))
        if not len(starts):
            continue
        far, _, source = dijkstra(ways, indices=starts, min_only=True, return_predecessors=True)
        there = np.isfinite(far)
        colors[there, i] = usual + OWN * (photo[source[there]] - usual)
        differs = np.linalg.norm(guessed - middles[k], axis=1)
        rare = -np.log(len(starts) / rim.sum())
        cost[there, i] = TRAVEL * far[there] + GUESS * differs[there] + MAIN * rare

    fixed = np.zeros_like(cost)
    for i, k in enumerate(kinds):
        fixed[of == k, i] = 1
    chances = np.where(seen[:, None], fixed, _likely(-cost))
    for _ in range(ROUNDS):
        chances = np.where(seen[:, None], fixed, _likely(TOGETHER * (share @ chances) - cost))
    for i in range(len(kinds)):
        field = colors[:, i]
        for _ in range(EVEN):
            field = share @ field
        colors[:, i] = field

    light = guess.mean(1)
    broad = light
    for _ in range(EVEN):
        broad = share @ broad
    return chances, np.clip(colors + SHADE * (light - broad)[:, None, None], 0, 1)


def _likely(score):
    score = np.exp(score - score.max(1, keepdims=True))
    return score / score.sum(1, keepdims=True)


def blend(chances, colors, corners, weights):
    """The color of spots inside triangles: corners are each one's three points, weights how near it is to each."""
    total, out = np.zeros(len(corners)), np.zeros((len(corners), 3))
    for i in range(chances.shape[1]):
        chance = (chances[corners, i] * weights).sum(1) ** 6
        out += chance[:, None] * (colors[corners, i] * weights[..., None]).sum(1)
        total += chance
    return out / np.maximum(total, 1e-12)[:, None]
