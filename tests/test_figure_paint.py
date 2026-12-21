"""Painting a figure's front from its picture. Needs only numpy and Pillow, so it runs in the studio's Python."""

import numpy as np
from PIL import Image

from videostudio import figure_paint


def test_the_middle_of_the_figure_falls_on_the_middle_of_the_picture():
    spot, depth = figure_paint.project(np.array([[0.0, 0.0, 0.0], [0.1, 0.2, 0.0]]), 1000)
    assert np.allclose(spot[0], [500, 500]) and np.allclose(depth, 1.6)
    assert spot[1][0] < 500 and spot[1][1] < 500  # the picture's right is the figure's -x, its top is +y


def test_every_pixel_of_a_triangle_is_found_once_with_weights_that_add_up():
    tri, rows, cols, w = figure_paint._triangles(np.array([[[0, 0], [10, 0], [0, 10]]], float), 16)
    assert len(set(zip(rows, cols, strict=True))) == len(rows) > 40
    assert np.allclose(w.sum(1), 1) and (tri == 0).all()


class Mesh:
    """Two triangles facing the camera, a square in front of it, with the tool's flat gray texture."""

    def __init__(self):
        self.vertices = np.array([[-0.3, -0.3, 0], [0.3, -0.3, 0], [0.3, 0.3, 0], [-0.3, 0.3, 0]], float)
        self.faces = np.array([[0, 1, 2], [0, 2, 3]])
        self.vertex_normals = np.tile([0.0, 0.0, -1.0], (4, 1))
        material = type("Material", (), {"baseColorTexture": Image.new("RGB", (64, 64), (128, 128, 128))})()
        self.visual = type(
            "Visual", (), {"uv": np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), "material": material}
        )()


def test_what_the_camera_sees_takes_the_pictures_colors():
    picture = Image.new("RGBA", (200, 200), (200, 30, 40, 255))
    texture = np.asarray(figure_paint.paint(Mesh(), picture).visual.material.baseColorTexture)
    assert texture.shape[:2] == (figure_paint.SIZE, figure_paint.SIZE)
    middle = texture[figure_paint.SIZE // 2, figure_paint.SIZE // 2]
    assert abs(int(middle[0]) - 200) < 4 and abs(int(middle[1]) - 30) < 4
