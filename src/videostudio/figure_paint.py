"""Paints a made figure's front from the picture it was made from. Runs in Stable Fast 3D's own Python.

Stable Fast 3D sees the picture at 512 px and guesses every color, so a face comes out as a smear. The shape is
good, though, and it lines up with the picture: the tool assumes a fixed camera in front of the figure. So each
spot of the figure that camera sees takes its color straight from the full-size picture, and the parts it can't
see (the sides and back) are colored from where the picture stops (figure_hidden.py).

    python figure_paint.py FOLDER      repaints FOLDER/figure.glb from FOLDER/picture.png, in place
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from videostudio import figure_hidden  # noqa: E402

DISTANCE = 1.6  # Stable Fast 3D's camera: this far in front of the figure, with this field of view
FOV = np.radians(40)
SIZE = 2048  # the painted texture's width and height
EDGE = 6  # picture pixels trimmed from the figure's outline, where the old background bleeds in
SHOWN = 0.9  # how well the camera must see a spot for its color to be carried on to the hidden parts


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


def _triangles(corners, size):
    """Every pixel inside each triangle: (triangle, row, column, three weights), on a size × size grid."""
    out = []
    for t, tri in enumerate(corners):
        x0, y0 = np.floor(tri.min(0)).astype(int)
        x1, y1 = np.ceil(tri.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, c = tri
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-12:
            continue
        w1 = ((xs - a[0]) * (c[1] - a[1]) - (ys - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (ys - a[1]) - (b[1] - a[1]) * (xs - a[0])) / area
        w0 = 1 - w1 - w2
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if inside.any():
            rows, cols = (ys[inside] - 0.5).astype(int), (xs[inside] - 0.5).astype(int)
            out.append((np.full(rows.size, t), rows, cols, np.stack([w0[inside], w1[inside], w2[inside]], 1)))
    if not out:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    return [np.concatenate(p) for p in zip(*out, strict=True)]


def _nearest(depth_of_pixel, size):
    """The camera's depth map: for each picture pixel, the depth of the nearest part of the figure."""
    near = np.full(size * size, np.inf)
    np.minimum.at(near, depth_of_pixel[0], depth_of_pixel[1])
    return near.reshape(size, size)


def _normals(points, faces):
    """Which way the surface faces at each point: the mean of the triangles around it, larger ones more."""
    corners = points[faces]
    across = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    total = np.zeros_like(points)
    for k in range(3):
        np.add.at(total, faces[:, k], across)
    return total / (np.linalg.norm(total, axis=1, keepdims=True) + 1e-12)


def _seen(where, facing, near, alpha):
    """How well the camera sees each spot of the figure, 0 to 1, and where it falls on the picture."""
    size = near.shape[0]
    spot, far = project(where, size)
    px = np.clip(spot[:, 0].astype(int), 0, size - 1)
    py = np.clip(spot[:, 1].astype(int), 0, size - 1)
    toward = -facing[:, 2]  # how squarely it faces the camera, which looks along +z
    return np.clip((toward - 0.25) / 0.35, 0, 1) * (far <= near[py, px] + 0.01 * far) * alpha[py, px], spot


def paint(mesh, picture):
    """Returns the figure with its front painted from the picture (RGBA, background removed)."""
    rgba = np.asarray(picture.convert("RGBA"), dtype=np.float32) / 255
    size = rgba.shape[0]
    alpha = np.asarray(picture.getchannel("A").filter(ImageFilter.MinFilter(2 * EDGE + 1)), dtype=np.float32) / 255
    verts, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    points, joined_faces, joined = figure_hidden.weld(verts, faces)
    normals = _normals(points, joined_faces)[joined]

    # What the camera sees: a depth map of the figure, drawn at the picture's size.
    screen, depth = project(verts, size)
    tri, rows, cols, w = _triangles(screen[faces], size)
    z = (depth[faces[tri]] * w).sum(1)
    near = _nearest((rows * size + cols, z), size)

    # Each texel of a bigger texture: where it is on the figure, and which way it faces.
    old = mesh.visual.material.baseColorTexture.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    texture = np.asarray(old, dtype=np.float32) / 255
    uv = np.asarray(mesh.visual.uv) * [SIZE, -SIZE] + [0, SIZE]  # texture rows run down, v runs up
    tri, rows, cols, w = _triangles(uv[faces], SIZE)
    where = (verts[faces[tri]] * w[..., None]).sum(1)
    facing = (normals[faces[tri]] * w[..., None]).sum(1)
    facing /= np.linalg.norm(facing, axis=1, keepdims=True) + 1e-9

    weight, spot = _seen(where, facing, near, alpha)
    photo = _sample(rgba[..., :3], spot)
    sure = weight > 0.9
    if sure.sum() > 100:  # the tool's colors are pale: shift them all to the picture's, judged where both agree
        mine, theirs = texture[rows[sure], cols[sure]], photo[sure]
        gain = np.clip(theirs.std(0) / (mine.std(0) + 1e-6), 0.8, 1.25)  # more would sharpen the tool's noise
        texture = np.clip((texture - mine.mean(0)) * gain + theirs.mean(0), 0, 1)

    shown, at = _seen(points, _normals(points, joined_faces), near, alpha)
    if (shown > SHOWN).sum() > 100 and (shown <= SHOWN).any():
        inner = uv[faces] * 0.8 + uv[faces].mean(1, keepdims=True) * 0.2  # a triangle's own corner may be off its paint
        guess, count = np.zeros_like(points), np.bincount(joined_faces.ravel(), minlength=len(points))
        np.add.at(guess, joined_faces.ravel(), _sample(texture, inner.reshape(-1, 2)))
        guess /= np.maximum(count, 1)[:, None]
        chances, colors = figure_hidden.carry_round(
            points, joined_faces, shown > SHOWN, _sample(rgba[..., :3], at), guess
        )
        hidden = weight < 1
        corners = joined_faces[tri[hidden]]
        texture[rows[hidden], cols[hidden]] = figure_hidden.blend(chances, colors, corners, w[hidden])

    texture[rows, cols] = texture[rows, cols] * (1 - weight[:, None]) + photo * weight[:, None]
    painted = Image.fromarray((texture * 255 + 0.5).astype(np.uint8))
    painted.format = "JPEG"  # saved inside the figure as a JPEG, as the tool saves its own: a PNG is five times larger
    mesh.visual.material.baseColorTexture = painted
    return mesh


def _sample(image, points):
    """The image's color at each point, blended from the four pixels around it."""
    h, w = image.shape[:2]
    x = np.clip(points[:, 0] - 0.5, 0, w - 1.001)
    y = np.clip(points[:, 1] - 0.5, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    top = image[y0, x0] * (1 - fx) + image[y0, x0 + 1] * fx
    bottom = image[y0 + 1, x0] * (1 - fx) + image[y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bottom * fy


def main(folder):
    import trimesh  # only the 3D tool's Python has it

    mesh = trimesh.load(folder / "figure.glb", force="mesh")
    paint(mesh, Image.open(folder / "picture.png")).export(folder / "figure.glb", include_normals=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
