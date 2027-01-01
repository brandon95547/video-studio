"""Splitting a figure's points between an arm and the body for its skeleton. Needs only numpy, like Blender."""

import numpy as np
import pytest
from test_figure_arms import SIZE, Box, up_the_middle

from videostudio import figure_arms, figure_split

TALL = 0.9


def test_a_cut_arms_line_on_the_picture_gives_its_gap():
    cuts = figure_arms.cut(Box(), {"R": up_the_middle(-0.5, 0.2)}, SIZE)
    assert set(figure_split.gaps(cuts)) == {"R"}
    gap = figure_split.gaps(cuts)["R"]
    high, across = np.array(gap).T
    assert len(gap) == len(cuts["R"]["line"]) - 1  # without the stretch outside the shape
    assert 0.70 < high[-1] < 0.75 and -0.06 < across[-1] < -0.05  # the armpit, a little to the picture's left
    assert (np.diff(high) > 0).all()


def test_points_are_split_sharply_along_a_cut_line():
    cuts = figure_arms.cut(Box(), {"R": up_the_middle(-0.5, 0.2)}, SIZE)
    gap = figure_split.gaps(cuts)["R"]
    # studio space: x across (the figure's left is +x), y depth, z up from its feet; the cut line is at x = -0.05
    points = np.array([[-0.12, 0, 0.6], [0.12, 0, 0.6], [0.0, 0, 0.6]])
    share = figure_split.share(points, gap, "R", cuts["R"], cuts, TALL)
    assert share.tolist() == [1.0, 0.0, 0.0]  # the arm's side is the picture's left
    above = np.array([[-0.08, 0, 0.85], [0.08, 0, 0.85]])  # above the armpit it blends toward the shoulder
    share = figure_split.share(above, gap, "R", cuts["R"], cuts, TALL)
    assert 0.3 < share[0] < 0.9 and share[1] == 0


def test_an_arm_that_stands_apart_is_split_along_its_gap():
    gap = [(0.5 + 0.3 * t, 0.15 + 0.02 * t) for t in np.linspace(0, 1, 8)]  # (high, across) from hand to shoulder
    points = np.array(
        [
            [0.30, 0, 0.65],  # beside the gap, on the arm's side
            [0.00, 0, 0.65],  # beside it, on the body's side
            [0.30, 0, 0.20],  # under the hand: a foot, even out past the line
            [0.00, 0, 0.90],  # above the shoulder it blends over toward the body
            [0.20, 0, 0.90],
            [0.16, 0, 0.90],
        ]
    )
    cuts = figure_arms.cut(Box(), {"R": up_the_middle(-0.5, 0.2)}, SIZE)  # the other side was cut, this one wasn't
    left = figure_split.share(points, gap, "L", None, cuts, TALL)
    right = figure_split.share(points * [-1, 1, 1], [(h, -a) for h, a in gap], "R", None, {}, TALL)
    assert left[:4].tolist() == [1.0, 0.0, 0.0, 0.0]
    assert left[4:].tolist() == pytest.approx([0.7333, 0.3333], abs=1e-3)
    assert np.allclose(right, left)  # mirrored side to side
