"""Freeing arms held against the body. Needs only numpy, scipy and Pillow, so it runs in the studio's Python."""

from collections import Counter

import numpy as np
import pytest
from PIL import Image, ImageDraw

from videostudio import figure_arms, figure_camera
from videostudio.figure_camera import project, unproject
from videostudio.figure_hidden import weld

SIZE = 1000
SHIRT, CREASE = (90, 120, 150, 255), (50, 65, 85, 255)


def drawn(arms="pressed", tall=0):
    """A person 800 pixels tall, seen from the front, with their arms against the body, away from it, or in a robe.

    tall stretches the body and arms by that many pixels."""
    picture = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    pen = ImageDraw.Draw(picture)
    pen.ellipse((440, 100, 560, 240), (200, 150, 120, 255))
    pen.rectangle((475, 230, 525, 270), (200, 150, 120, 255))
    if arms == "robe":
        pen.polygon([(400, 260), (600, 260), (680, 900), (320, 900)], SHIRT)
        return picture
    pen.rectangle((410, 260, 590, 600 + tall), SHIRT)
    for left, right in ((410, 495), (505, 590)):
        pen.rectangle((left, 600 + tall, right, 900), (60, 60, 80, 255))
    away = 50 if arms == "free" else 0
    for left, right, edge in ((355 - away, 410 - away, 410), (590 + away, 645 + away, 590)):
        pen.rectangle((left, 270, right, 620 + tall), SHIRT)
        if arms == "pressed":
            pen.line((edge, 320, edge, 620 + tall), CREASE, 5)
        else:
            pen.rectangle((min(left, edge), 260, max(right, edge), 310), SHIRT)
    return picture


def test_the_line_beside_a_pressed_arm_is_found_up_to_the_armpit():
    lines = figure_arms.find(drawn())
    assert set(lines) == {"L", "R"}
    for side, edge in (("R", 410), ("L", 590)):  # its right arm is on the picture's left
        across, down = np.array(lines[side]).T
        beside = down < 610  # above the fingertips, where the line comes in from outside
        assert np.abs(across - edge)[beside].max() < 12
        assert 600 < down[0] < 640 and 300 < down[-1] < 420 and (np.diff(down) < 0).all()


@pytest.mark.parametrize("tall", [0, 4, 11])  # heights that put the armpit between and on the line's sampled spots
def test_the_armpit_ends_the_line_just_once(tall):
    for line in figure_arms.find(drawn(tall=tall)).values():
        assert np.linalg.norm(np.diff(np.array(line), axis=0), axis=1).min() > 0


@pytest.mark.parametrize("arms", ["free", "robe"])
def test_arms_that_are_free_or_cannot_be_seen_are_left_alone(arms):
    assert figure_arms.find(drawn(arms)) == {}


def test_a_picture_of_nothing_has_no_arms():
    assert figure_arms.find(Image.new("RGBA", (SIZE, SIZE))) == {}


class Box:
    """A closed box as big as a figure, each of its sides with points and a place in the texture of its own."""

    def __init__(self):
        corners = np.array([[x, y, z] for x in (-0.2, 0.2) for y in (-0.45, 0.45) for z in (-0.1, 0.1)])
        sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self.vertices = corners[np.array(sides).ravel()]
        self.faces = np.array([t for k in range(0, 24, 4) for t in ((k, k + 1, k + 2), (k, k + 2, k + 3))])
        material = type("Material", (), {"baseColorTexture": Image.new("RGB", (64, 64), (200, 30, 40))})()
        uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * 6, float)
        self.visual = type("Visual", (), {"uv": uv, "material": material})()


def volume(mesh):
    a, b, c = np.moveaxis(np.asarray(mesh.vertices)[mesh.faces], 1, 0)
    return (a * np.cross(b, c)).sum() / 6


def closed(mesh):
    """Whether every edge joins two triangles that face the same way."""
    faces = weld(np.asarray(mesh.vertices), np.asarray(mesh.faces))[1]
    edges = Counter((int(a), int(b)) for f in faces for a, b in zip(f, np.roll(f, -1), strict=True) if a != b)
    return all(edges[b, a] == count for (a, b), count in edges.items())


def up_the_middle(low, high):
    """A line on the picture beside the box's middle, between two heights."""
    return [tuple(spot) for spot in project(np.array([[0.05, y, 0] for y in np.linspace(low, high, 9)]), SIZE)[0]]


def test_a_groove_goes_right_through_and_leaves_the_shape_closed():
    mesh, whole = Box(), Box()
    line = up_the_middle(-0.5, 0.2)
    cuts = figure_arms.cut(mesh, {"R": line}, SIZE)
    assert closed(mesh) and 0.97 < volume(mesh) / volume(whole) < 0.999
    spots = project(mesh.vertices, SIZE)[0]
    tall = np.ptp(project(whole.vertices, SIZE)[0][:, 1])
    inside = (np.abs(spots[:, 0] - line[0][0]) < 0.45 * figure_arms.GROOVE * tall) & (spots[:, 1] > line[-1][1])
    assert not inside.any()
    assert cuts["size"] == SIZE and cuts["height"] == pytest.approx(0.9)
    assert cuts["middle"] == pytest.approx([0.0, -0.45, 0.0])
    outside = np.array(line[0]) + np.array([-1.0, 1.0]) * figure_arms.OUT * tall  # starts outside, under the hand
    assert np.allclose(cuts["R"]["line"], np.vstack([outside, line]))
    at = unproject(np.array(cuts["R"]["line"]), cuts["R"]["depth"], SIZE)  # the frame the skeleton maps points in
    high, across = (at[:, 1] - cuts["middle"][1]) / cuts["height"], (cuts["middle"][0] - at[:, 0]) / cuts["height"]
    assert abs(high[-1] - 0.65 / 0.9) < 0.02 and np.allclose(across[1:], -0.05 / 0.9, atol=0.01)
    assert across[0] < across[1] - 0.01 and high[0] < high[1] - 0.01  # the outside point sits out and below the hand
    assert mesh.visual.uv.min() >= 0 and mesh.visual.uv.max() <= 1


def test_a_line_whose_armpit_is_given_twice_still_cuts_cleanly():
    mesh = Box()
    line = up_the_middle(-0.5, 0.2)
    cuts = figure_arms.cut(mesh, {"R": [*line, line[-1]]}, SIZE)
    assert "R" in cuts and closed(mesh)
    assert np.isfinite(mesh.vertices).all() and np.isfinite(mesh.visual.uv).all()
    kept = np.array(cuts["R"]["line"])
    assert np.linalg.norm(np.diff(kept, axis=0), axis=1).min() > 0


def test_the_normal_map_moves_with_the_figures_paint():
    mesh = Box()
    normal = Image.new("RGB", (64, 64), (10, 200, 30))
    normal.paste((100, 150, 230), (0, 0, 64, 32))
    mesh.visual.material.normalTexture = normal
    figure_arms.cut(mesh, {"R": up_the_middle(-0.5, 0.2)}, SIZE)
    moved = np.asarray(mesh.visual.material.normalTexture)
    assert moved.shape == (64, 64, 3)
    assert np.allclose(moved[round(64 * (1 - figure_arms.BAND)) :], (128, 128, 255))  # flat where the walls are
    assert moved[0, 0].tolist() == [100, 150, 230]  # and the rest moved up as the paint did


def test_the_figures_own_paint_stays_where_it_was():
    mesh = Box()
    mesh.visual.material.baseColorTexture.paste((10, 200, 10), (0, 0, 64, 32))
    figure_arms.cut(mesh, {"R": up_the_middle(-0.5, 0.2)}, SIZE)
    front = np.isclose(mesh.vertices[:, 2], -0.1) & (np.abs(mesh.vertices[:, 0]) > 0.15)  # none of the groove's walls
    assert mesh.visual.uv[front, 1].min() >= figure_arms.BAND * 0.99
    assert mesh.visual.material.baseColorTexture.size == (64, 64)


def test_a_line_that_starts_inside_the_shape_cuts_nothing():
    mesh, before = Box(), Box()
    assert figure_arms.cut(mesh, {"R": up_the_middle(-0.2, 0.2)}, SIZE) == {}
    assert np.array_equal(mesh.vertices, before.vertices) and np.array_equal(mesh.visual.uv, before.visual.uv)


@pytest.mark.parametrize("side, turn", [("R", 1), ("L", -1)])
def test_the_side_of_the_cut_line_an_arm_moves_on(side, turn):
    def at(spots):  # drawn for the arm on the picture's left; mirrored left to right for the other
        spots = np.array(spots, float)
        if turn < 0:
            spots[:, 0] = 1000 - spots[:, 0]
        return spots

    # from outside below the hand, to the hand, and up and a little outward to the armpit
    line = at([(117.4, 776.0), (140.0, 754.0), (133.0, 720.0), (128.0, 640.0), (126.0, 560.0), (127.0, 530.0)])
    spots = at([(152.0, 762.0), (151.0, 746.0), (120.0, 640.0), (140.0, 640.0), (128.0, 500.0), (118.0, 500.0)])
    leg, beside, arm, body, on, up = figure_camera.signed_distance(spots, line, side)
    assert leg < -5 and beside < -5  # below the hand and just inside it, yet part of the body
    assert arm > 5 and body < -5  # either side of the arm
    assert abs(on) < 0.5 and up > 5  # past the armpit the line carries straight on
