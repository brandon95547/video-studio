"""Stable Fast 3D's camera: the fixed view a figure made from a picture is seen from, and lines are cut along.

The tool assumes this camera in front of the figure, so a spot on the figure and its spot on the picture go
together through project() and unproject(). Plain numpy, so it runs in Blender too (blender/figure_rig.py).
"""

import numpy as np

DISTANCE = 1.6  # Stable Fast 3D's camera: this far in front of the figure, with this field of view
FOV = np.radians(40)


def project(points, size):
    """Where points of the figure fall on the picture, in pixels, and how far they are from the camera.

    The saved figure is turned from the tool's own frame: its camera sits on -z looking at +z, with +y up and
    the picture's right on -x."""
    focal = 0.5 * size / np.tan(FOV / 2)
    depth = points[:, 2] + DISTANCE
    x = size / 2 - focal * points[:, 0] / depth
    y = size / 2 - focal * points[:, 1] / depth
    return np.stack([x, y], 1), depth


def unproject(spots, depth, size):
    """The points of the figure that fall on these spots of the picture, all as deep in the figure: project, undone."""
    far = (depth + DISTANCE) * np.tan(FOV / 2) / (0.5 * size)
    return np.column_stack([(size / 2 - spots) * far, np.full(len(spots), depth)])


def signed_distance(spots, line, side):
    """How far each spot is from a line cut along the picture, toward that arm, in pixels: + on the arm's side.

    line runs from outside the shape under the hand, up to the armpit, where it carries straight on. side is "L"
    for the arm on the picture's right and "R" for the one on its left. The line carries on below its start
    (straight down, in the background) and above its armpit, so it divides the picture in two; a spot is on the
    arm's side when a ray from it to the picture's right edge crosses the line an odd number of times (an even
    number for the arm on the right). That keeps the corner at the hand from giving spots beside it the wrong
    side, which a nearest-segment test does."""
    a, b = line[:-1], line[1:]
    step = b - a
    long = np.maximum(np.linalg.norm(step, axis=1), 1e-9)
    along = ((spots[:, None] - a) * step).sum(2) / long**2
    away = spots[:, None] - (a + np.clip(along, 0, 1)[..., None] * step)
    far = np.linalg.norm(away, axis=2)
    out = far[np.arange(len(spots)), far.argmin(1)]
    beyond = along[:, -1] > 1  # past the armpit: its distance from the line's straight run on
    if beyond.any():
        d = step[-1] / long[-1]
        v = spots[beyond] - b[-1]
        out[beyond] = np.abs(d[0] * v[:, 1] - d[1] * v[:, 0])
    y = spots[:, None, 1]
    spans = (a[None, :, 1] <= y) != (b[None, :, 1] <= y)
    rise = np.where(step[:, 1] == 0, 1.0, step[:, 1])
    at = a[None, :, 0] + (y - a[None, :, 1]) / rise * step[None, :, 0]
    crossed = (spans & (at > spots[:, None, 0])).sum(1)
    down = line[0]
    crossed += (spots[:, 1] > down[1]) & (down[0] > spots[:, 0])
    d = step[-1] / long[-1]
    up = (spots[:, 1] - b[-1][1]) / d[1] if d[1] else np.full(len(spots), -1.0)
    crossed += (up > 0) & (b[-1][0] + up * d[0] > spots[:, 0])
    arm = crossed % 2 == (1 if side == "R" else 0)
    return np.where(arm, out, -out)
