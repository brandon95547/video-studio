"""Coloring the parts of a figure its picture never shows."""

import numpy as np

from videostudio import figure_hidden

RED, BLUE, MUD = [0.8, 0.1, 0.1], [0.1, 0.2, 0.8], [0.4, 0.3, 0.35]


def tube(around=24, up=21):
    """An upright tube: (points, faces). The camera is on -z."""
    turn = np.arange(around) / around * 2 * np.pi
    points = np.array([[0.3 * np.sin(a), y, -0.3 * np.cos(a)] for y in np.linspace(-0.5, 0.5, up) for a in turn])
    faces = []
    for row in range(up - 1):
        for a in range(around):
            b = (a + 1) % around
            low, high = row * around, (row + 1) * around
            faces += [[low + a, low + b, high + a], [low + b, high + b, high + a]]
    return points, np.array(faces)


def dressed():
    """A tube in a red top and blue trousers, whose back the tool guessed as mud: carry_round's answer."""
    points, faces = tube()
    seen = points[:, 2] < -0.05
    photo = np.where(points[:, 1:2] > 0.01, RED, BLUE)
    chances, colors = figure_hidden.carry_round(points, faces, seen, photo, np.tile(MUD, (len(points), 1)))
    corner = np.repeat(np.arange(len(points))[:, None], 3, 1)
    return points, seen, chances, figure_hidden.blend(chances, colors, corner, np.full((len(points), 3), 1 / 3))


def test_the_back_takes_the_fronts_colors_at_the_same_height():
    points, seen, chances, painted = dressed()
    assert np.allclose(chances.sum(1), 1)
    back = ~seen
    top, bottom = back & (points[:, 1] > 0.15), back & (points[:, 1] < -0.15)
    assert np.abs(painted[top] - RED).max() < 0.05
    assert np.abs(painted[bottom] - BLUE).max() < 0.05


def test_the_same_figure_is_colored_the_same_every_time():
    assert np.array_equal(dressed()[3], dressed()[3])


def test_a_color_that_never_reaches_the_edge_stays_on_the_front():
    points, faces = tube()
    seen = points[:, 2] < -0.05
    eye = (points[:, 2] < -0.28) & (np.abs(points[:, 1] - 0.3) < 0.06)
    photo = np.where(eye[:, None], BLUE, RED)
    chances, colors = figure_hidden.carry_round(points, faces, seen, photo, np.tile(BLUE, (len(points), 1)))
    likeliest = colors[np.arange(len(points)), chances.argmax(1)]
    assert np.abs(likeliest[~seen] - RED).max() < 0.05


def test_points_in_one_place_are_joined():
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]], float)
    joined, faces, which = figure_hidden.weld(points, np.array([[0, 1, 2], [3, 5, 4]]))
    assert len(joined) == 4 and np.allclose(joined[which], points)
    assert len(set(faces[0]) & set(faces[1])) == 2
