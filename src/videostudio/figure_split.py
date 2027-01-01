"""Splits a figure's points between an arm and the body, so its skeleton can move that arm alone.

Plain numpy, so it runs in Blender too (blender/figure_rig.py). An arm that was cut free (figure_arms.py) is split
along its cut line on the picture, so points at any depth are divided alike; an arm that already stood apart is
split along the gap beside it: sharply beside the body and more gradually up to the shoulder.
"""

import numpy as np

from . import figure_camera


def gaps(cuts):
    """Each arm's cut, as (high, across) parts of the figure, from the hand up, from its line on the picture.

    The line starts a little way outside the shape, below the hand, to cut the groove right through; that stretch
    is left out here, so the gap begins at the hand."""
    out = {}
    for side in ("L", "R"):
        cut = cuts.get(side)
        if cut:
            at = figure_camera.unproject(np.array(cut["line"], dtype=float), cut["depth"], cuts["size"])[1:]
            middle = cuts["middle"]
            out[side] = [
                (float((y - middle[1]) / cuts["height"]), float((middle[0] - x) / cuts["height"])) for x, y in at[:, :2]
            ]
    return out


def share(points, gap, side, cut, cuts, tall):
    """How far each point belongs to this arm, 0 to 1: cut holds the side's cut from arms.json, None if the arm
    already stands apart (then cut and cuts are not read). gap is the side's gap, from gaps()."""
    if cut:
        return _cut_arm(points, gap, side, cut, cuts, tall)
    return _open_arm(points, gap, side)


def _seen(points, cuts, tall):
    """Where points of the figure fall on its picture, in pixels. points are in the studio's space, the figure
    tall units high facing -y; cuts holds the raw shape's frame, from arms.json."""
    across, foot, deep = cuts["middle"]
    scale = cuts["height"] / tall
    tool = np.column_stack([across - points[:, 0] * scale, foot + points[:, 2] * scale, deep + points[:, 1] * scale])
    return figure_camera.project(tool, cuts["size"])[0]


def _open_arm(points, gap, side):
    """How far each point belongs to an arm that already stands apart from the body, 0 to 1: sharply beside the
    gap, and more gradually up to the shoulder."""
    high, across = np.array(gap).T
    slope, start = np.polyfit(high, across, 1)
    line = np.where(points[:, 2] > high[-1], start + slope * points[:, 2], np.interp(points[:, 2], high, across))
    blend = np.maximum(points[:, 2] - high[-1], 1e-4)
    share = np.clip((points[:, 0] - line) * (1 if side == "L" else -1) / blend + 0.5, 0, 1)
    return np.where(points[:, 2] < high[0] - (high[-1] - high[0]) / 2, 0, share)  # under the hand is a foot


def _cut_arm(points, gap, side, cut, cuts, tall):
    """How far each point belongs to an arm cut free of the body, 0 to 1: sharply beside the cut line, and more
    gradually above the armpit. The line is on the picture, where the groove was cut, so points at any depth are
    divided the same way."""
    line = np.array(cut["line"], dtype=float)
    spots = _seen(points, cuts, tall)
    off = figure_camera.signed_distance(spots, line, side)
    blend = np.maximum(line[-1][1] - spots[:, 1], 1e-4)  # pixels above the armpit
    share = np.clip(off / blend + 0.5, 0, 1)
    high = np.array(gap).T[0]  # world height along the figure, from the hand up
    under = np.clip((points[:, 2] - (high[0] - 0.06 * (high[-1] - high[0]))) / (0.06 * (high[-1] - high[0])), 0, 1)
    return share * under  # below the hand is a leg, even where it reaches past the cut line
