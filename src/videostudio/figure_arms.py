"""Frees arms that are held against the body in the picture. Runs in Stable Fast 3D's own Python.

The tool makes one closed shape, so an arm pressed to the body comes out joined to it. The picture still shows where
the arm ends: the outline steps in under the hand, and from there a crease, a shadow or a change of color runs up to
the armpit. find() follows that line, and cut() opens a thin groove along it, from front to back, with walls of its
own, so the arm hangs from its shoulder alone. An arm the picture gives no such line for is left as it is: a groove
in the wrong place, down a robe or a jacket's front, would look worse than an arm that can't lift.

The line is kept beside the figure (arms.json), for the skeleton to be fitted by (blender/figure_rig.py).
"""

import numpy as np
from PIL import Image
from scipy import ndimage

from .figure_camera import project
from .figure_hidden import lab, weld

TALL = 512  # pixels from head to foot, for looking at the picture
HANDS = (0.2, 0.62)  # where a hanging hand can end, as parts of the height from the floor to the neck
ARMPIT = 0.80  # and where the groove stops, under the shoulder
STEP = 0.025  # how far the outline must step in under the hand, as a part of the height
WIDE = (0.035, 0.16)  # how wide an arm can be, as a part of the height
STEADY = 0.06  # how much a line that changes its distance from the outline costs, for each pixel
CLEAR = 1.35  # how much clearer than the lines beside it an arm's line must be
SEEN = 0.45  # the part of the line that must show in the picture
FREE = 0.03  # how much background beside an arm shows that it is free already, as a part of the height
GROOVE = 0.012  # how wide the groove is, as a part of the height: wide enough that inked lines hold along it
OUT = 0.03  # how far outside the figure the groove starts, under the hand, as a part of the height
BAND = 0.06  # the part of the texture given to the groove's walls


def _distinct(line):
    """The line without neighboring points in the same place: a doubled point leaves no direction for the end."""
    line = np.asarray(line, dtype=float)
    if len(line) < 2:
        return line
    return line[np.concatenate([[True], np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-6])]


def _rows(alpha):
    """Each row's outline: (its left edge, its right edge), nothing where the row is empty."""
    left = np.where(alpha.any(1), alpha.argmax(1), 0).astype(float)
    right = np.where(alpha.any(1), alpha.shape[1] - 1 - alpha[:, ::-1].argmax(1), 0).astype(float)
    return left, right


def _neck(width):
    """The row of the neck: the narrowest with something wider above and below. Rows run down from the head."""
    tall = len(width)
    rows = range(int(0.08 * tall), int(0.65 * tall))
    inside = [(width[r], r) for r in rows if width[r] < 0.75 * min(width[:r].max(), width[r:].max())]
    return min(inside)[1] if inside else int(0.42 * tall)


def _lines(rgb, alpha):
    """How strongly each pixel looks like the edge of something, 0 to 1: a change of color, or a dark crease."""
    color = lab(rgb.reshape(-1, 3)).reshape(rgb.shape)
    color[~alpha] = 0
    solid = ndimage.gaussian_filter(alpha.astype(float), 1.5)
    even = np.stack([ndimage.gaussian_filter(color[..., k], 1.5) / np.maximum(solid, 1e-3) for k in range(3)], 2)
    change = np.linalg.norm(np.stack([ndimage.sobel(even[..., k], 1) / 4 for k in range(3)], 2), axis=2)
    light = even[..., 0]
    crease = np.maximum(np.minimum(np.roll(light, 4, 1), np.roll(light, -4, 1)) - light, 0)
    strength = change + 1.5 * crease
    strength[~ndimage.binary_erosion(alpha, iterations=4)] = 0  # the figure's own outline is no line inside it
    usual = max(np.percentile(strength[alpha], 90), 0.5)
    return np.where(alpha, strength / (strength + usual), 1)  # background showing through is the clearest


def _under_hand(outer, tall, neck):
    """The row and column where the outline steps in under a hanging hand, on the left. None for no such step."""
    above_floor = tall - neck
    first, last = (int(tall - part * above_floor) for part in reversed(HANDS))
    best = (0.0, None)
    for row in range(first, last):
        below = float(np.median(outer[row + 2 : row + 14]))
        step = below - float(np.median(outer[row - 26 : row - 8]))
        if step > best[0]:
            best = (step, (row, below))
    if best[0] < STEP * tall:
        return None
    row, below = best[1]
    reached = np.flatnonzero(outer[row - 12 : row + 14] >= below - 1.5)
    return (row - 12 + int(reached[0]) if len(reached) else row), below


def _follow(lines, outer, start, armpit):
    """The clearest way up from under the hand to the armpit: a column for each row, from armpit to start's row.

    It moves by its distance from the outline, since an arm stays about as wide while its outline bends."""
    row0, col0 = start
    tall = lines.shape[0]
    insets = np.arange(int(WIDE[1] * tall) + 1)
    rows = np.arange(armpit, row0)  # the arm's own rows, the lowest with the hand still on it
    at = np.clip((outer[rows][:, None] + insets).astype(int), 0, lines.shape[1] - 1)
    cost = 1 - lines[rows[:, None], at]
    least = np.minimum(WIDE[0] * tall, (row0 - rows) * 0.8)  # the hand narrows toward its fingertips
    cost[insets[None] < least[:, None]] = 9
    moves = np.abs(insets[:, None] - insets[None]).astype(float)
    moves = np.where(moves > 3, np.inf, moves * STEADY)
    total = np.abs(insets - (col0 - outer[row0 - 1])) * 0.5  # starts under the hand, beside the step in the outline
    came = []
    for r in range(len(rows) - 1, -1, -1):
        ways = total[None] + moves
        came.append(ways.argmin(1))
        total = ways.min(1) + cost[r]
    inset, path = int(total.argmin()), []
    for back in reversed(came):  # from the armpit down again
        path.append(inset)
        inset = int(back[inset])
    return rows, outer[rows] + np.array(path)


def _clear(lines, rows, cols):
    """Whether the picture shows the line: strong along much of it, and stronger than beside it."""

    def along(shift):
        at = np.clip((cols + shift).astype(int), 0, lines.shape[1] - 1)
        return np.max([lines[rows, np.clip(at + k, 0, lines.shape[1] - 1)] for k in (-1, 0, 1)], axis=0)

    here = along(0)
    beside = np.mean([along(s).mean() for s in (-14, -10, 10, 14)])
    return (here > 0.35).mean() >= SEEN and here.mean() >= CLEAR * beside


def find(picture):
    """The line inside each arm held against the body: {"L" or "R": [(column, row)]}, from under the hand to the armpit.

    Columns and rows are pixels of the picture (RGBA, background removed). The sides are the figure's own, facing us.
    """
    alpha = np.asarray(picture.getchannel("A")) > 127
    marks, count = ndimage.label(alpha)
    if not count:
        return {}
    alpha = marks == np.bincount(marks.ravel())[1:].argmax() + 1
    high, wide = np.flatnonzero(alpha.any(1)), np.flatnonzero(alpha.any(0))
    top, left = high[0], wide[0]
    scale = (high[-1] + 1 - top) / TALL
    box = (left, top, wide[-1] + 1, high[-1] + 1)
    size = (max(1, round((wide[-1] + 1 - left) / scale)), TALL)
    small = Image.fromarray(alpha).crop(box).resize(size, Image.BOX)
    solid = np.pad(np.asarray(small), ((0, 0), (8, 8)))
    rgb = np.asarray(picture.convert("RGB").crop(box).resize(size, Image.BOX), dtype=float) / 255
    rgb = np.pad(rgb, ((0, 0), (8, 8), (0, 0)))
    lines = _lines(rgb, solid)
    edges = _rows(solid)
    neck = _neck(edges[1] - edges[0])
    armpit = int(TALL - ARMPIT * (TALL - neck))
    found = {}
    for side in "RL":  # its right arm is on the picture's left
        flip = side == "L"
        seen = solid[:, ::-1] if flip else solid
        outer = ndimage.median_filter(_rows(seen)[0], 7)
        start = _under_hand(outer, TALL, neck)
        if not start or start[0] - armpit < 0.12 * TALL:
            continue
        reach = np.arange(4, int(WIDE[1] * TALL))
        beside = (
            np.arange(armpit, start[0])[:, None],
            np.minimum(outer[armpit : start[0], None].astype(int) + reach, seen.shape[1] - 1),
        )
        if ((~seen[beside]).sum(1) > FREE * TALL).mean() > 0.25:  # plenty of background beside it: it is free already
            continue
        rows, cols = _follow(lines[:, ::-1] if flip else lines, outer, start, armpit)
        if not _clear(lines[:, ::-1] if flip else lines, rows, cols):
            continue
        cols = ndimage.gaussian_filter1d(cols, 3, mode="nearest")
        cols = seen.shape[1] - 1 - cols if flip else cols
        line = np.stack([(cols - 8 + 0.5) * scale + left, (rows + 0.5) * scale + top], 1)
        line = np.vstack([line[::-1][::4], line[:1]])  # up from the hand, and the armpit ends the line
        found[side] = [(float(x), float(y)) for x, y in _distinct(line)]
    return found


def _off(spots, line):
    """Each spot's distance from the line, how far along it is, and which side of it (1 or -1) it is on."""
    a, b = line[:-1], line[1:]
    step = b - a
    long = np.maximum(np.linalg.norm(step, axis=1), 1e-9)
    before = np.concatenate([[0], np.cumsum(long)[:-1]])
    along = np.clip(((spots[:, None] - a) * step).sum(2) / long**2, 0, 1)
    away = spots[:, None] - (a + along[..., None] * step)
    far = np.linalg.norm(away, axis=2)
    near = far.argmin(1)
    pick = np.arange(len(spots)), near
    turn = step[near, 0] * away[pick][:, 1] - step[near, 1] * away[pick][:, 0]
    return far[pick], before[near] + along[pick] * long[near], np.where(turn >= 0, 1.0, -1.0), away[pick]


def _loops(pairs):
    """The closed loops made by joining pairs of ends, longest first. None if any is left open."""
    after = {}
    for a, b in pairs:
        if a in after:
            return None
        after[a] = b
    loops = []
    while after:
        first, at = next(iter(after.items()))
        loop = [first]
        del after[first]
        while at != first:
            if at not in after:
                return None
            loop.append(at)
            at = after.pop(at)
        loops.append(loop)
    return sorted(loops, key=len, reverse=True)


def _between(loop, u):
    """Triangles across a loop, from its front edge to its back edge, joined at the same place along the groove."""
    low = int(np.argmin(u[loop]))
    loop = loop[low:] + loop[:low]
    high = int(np.argmax(u[loop]))
    one, other = loop[: high + 1], [loop[0]] + loop[high:][::-1]
    i, j, out = 0, 0, []
    while i < len(one) - 1 or j < len(other) - 1:
        if j == len(other) - 1 or (i < len(one) - 1 and u[one[i + 1]] <= u[other[j + 1]]):
            out.append((one[i], one[i + 1], other[j]))
            i += 1
        else:
            out.append((one[i], other[j + 1], other[j]))
            j += 1
    return [t for t in out if len(set(t)) == 3]


def _beside(spots, faces, line, half):
    """Which triangles are near enough to the line for the groove to change them. The rest needn't be looked at."""
    corners = spots[faces]
    longest = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max()
    low, high = line.min(0) - half - longest, line.max(0) + half + longest
    return ((corners > low) & (corners < high)).all(2).any(1)


def _finer(points, faces, uv, line, half, size):
    """The shape with its triangles beside the line made smaller than the groove, so that it can be cut there."""
    while True:
        first, joined = _joined(points, faces)
        edges = np.sort(joined[faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)], axis=1)
        a, b = (project(points[first[end]], size)[0] for end in edges.T)
        long = np.linalg.norm(a - b, axis=1)
        split = long > half
        split[split] = _off((a + b)[split] / 2, line)[0] < half + long[split] / 2
        if not split.any():
            return points, faces, uv
        points, faces, uv = _halved(points, faces, uv, split.reshape(-1, 3))


def _halved(points, faces, uv, split):
    """The shape with some edges halved. split says which: each triangle's 1st to 2nd, 2nd to 3rd, 3rd to 1st."""
    middles = {}

    def middle(a, b):
        """The number of the new point halfway along an edge."""
        return middles.setdefault((min(a, b), max(a, b)), len(points) + len(middles))

    smaller = []
    changed = split.any(1)
    for face, at in zip(faces[changed], split[changed], strict=True):
        turn = next(k for k in range(3) if at[k] and (at.sum() != 2 or not at[k - 1]))  # a halved edge comes first
        a, b, c = np.roll(face, -turn)
        ab = middle(a, b)
        if at.sum() == 1:
            smaller += [(a, ab, c), (ab, b, c)]
            continue
        bc = middle(b, c)
        smaller.append((ab, b, bc))
        if at.all():
            ca = middle(c, a)
            smaller += [(a, ab, ca), (ca, bc, c), (ab, bc, ca)]
        else:
            smaller += [(a, ab, bc), (a, bc, c)]
    pairs = np.array(list(middles))
    return (
        np.concatenate([points, points[pairs].mean(1)]),
        np.concatenate([faces[~changed], np.array(smaller)]),
        np.concatenate([uv, uv[pairs].mean(1)]),
    )


def _joined(points, faces):
    """Points in the same place as one: (the first point at each place, each point's place)."""
    joined = weld(points, faces)[2]
    first = np.full(joined.max() + 1, -1)
    first[joined[::-1]] = np.arange(len(joined))[::-1]
    return first, joined


def groove(points, faces, uv, line, half, strip, size):
    """Opens a groove along a line, through the shape from front to back. None if it can't be opened cleanly.

    The line is on the picture, which is size pixels wide, as is half, half the groove's width. It starts outside
    the shape and its last point is the groove's closed end. strip is the part of the texture for the groove's
    walls: (lowest, highest) v. Returns (points, faces, uv, how deep the groove's middle is).
    """
    line = _distinct(line)
    if len(line) < 2:
        return None
    whole_shape = points, faces, uv
    beside = _beside(project(points, size)[0], faces, line, half)
    used, numbers = np.unique(faces[beside], return_inverse=True)
    points, faces, uv = _finer(points[used], numbers.reshape(-1, 3), uv[used], line, half, size)
    first, joined = _joined(points, faces)
    spots = project(points[first], size)[0]
    off, along, _, _ = _off(spots, line)
    off -= half
    if ((off < 0) & (along < half)).any():  # it starts inside the shape, so the hand would stay joined
        return None
    off = np.where(np.abs(off) < 1e-3 * half, 1e-3 * half, off)[joined]
    kept = off > 0
    inside = kept[faces]
    whole, crossed = inside.all(1), inside.any(1) & ~inside.all(1)
    if not crossed.any():
        return None

    new_uv, new_at, made, rim_at, rims = [], [], {}, {}, []

    def crossing(a, b):
        """The new point where the groove's edge crosses from point a to b: (its number, its place's number)."""
        if joined[a] > joined[b]:
            a, b = b, a
        place = rim_at.setdefault((joined[a], joined[b]), len(rim_at))
        if (a, b) not in made:
            part = off[a] / (off[a] - off[b])
            made[a, b] = len(points) + len(new_uv)
            new_uv.append(uv[a] + part * (uv[b] - uv[a]))
            new_at.append((place, a, b, part))
        return made[a, b], place

    pieces = []
    for face in faces[crossed]:
        k = next(k for k in range(3) if kept[face[k]] != kept[face[k - 1]] and kept[face[k]] != kept[face[(k + 1) % 3]])
        a, b, c = np.roll(face, -k)  # a is alone on its side
        (p, p_at), (q, q_at) = crossing(a, b), crossing(a, c)
        if kept[a]:
            pieces.append((a, p, q))
            rims.append((q_at, p_at))
        else:
            pieces += [(p, b, c), (p, c, q)]
            rims.append((p_at, q_at))
    loops = _loops(rims)
    if loops is None:
        return None

    places, a, b, part = (np.array(column) for column in zip(*new_at, strict=True))
    added = points[a] * (1 - part[:, None]) + points[b] * part[:, None]
    rim = np.zeros((len(rim_at), 3))
    rim[places] = added

    # The walls, unrolled: u runs from one side of the groove, round its closed end, to the other side.
    _, along, side, away = _off(project(rim, size)[0], line)
    end = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
    ahead = (line[-1] - line[-2]) / np.linalg.norm(line[-1] - line[-2])
    u = side * np.where(end - along < 1e-6, half - away @ ahead, half + end - along)
    walls = np.array([triangle for loop in loops for triangle in _between(loop, u)])

    def spread(values, low, high):
        return low + (high - low) * (values - values.min()) / max(np.ptp(values), 1e-9)

    margin = 0.15 * (strip[1] - strip[0])
    wall_uv = np.stack([spread(u, 0.02, 0.98), spread(rim[:, 2], strip[0] + margin, strip[1] - margin)], 1)
    cut_faces = np.concatenate([faces[whole], np.array(pieces), walls + len(points) + len(added)])
    all_faces = np.concatenate([whole_shape[1][~beside], cut_faces + len(whole_shape[0])])
    used, numbers = np.unique(all_faces, return_inverse=True)
    all_points = np.concatenate([whole_shape[0], points, added, rim])[used]
    all_uv = np.concatenate([whole_shape[2], uv, np.array(new_uv), wall_uv])[used]
    if not (np.isfinite(all_points).all() and np.isfinite(all_uv).all()):
        return None  # a broken groove would break the whole figure; leave the arm as it is instead
    return all_points, numbers.reshape(-1, 3), all_uv, float(rim[:, 2].mean())


def cut(mesh, lines, size):
    """Opens a groove in the figure along each line find() gave, and makes room in its texture for their walls.

    size is the picture's width. Returns where each freed arm's cut line is on the picture, for its skeleton:
    {"size", "height", "middle", "L"/"R": {"line", "depth"}}, or {} if nothing was cut. "height" is the shape's
    height, "middle" its across, feet and depth in the tool's frame (figure_rig.py turns points into it).
    """
    points, faces = np.asarray(mesh.vertices, dtype=float), np.asarray(mesh.faces)
    low, high = points.min(0), points.max(0)
    tall = high[1] - low[1]
    middle = [(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2]
    pixels = np.ptp(project(points, size)[0][:, 1])
    uv = np.asarray(mesh.visual.uv, dtype=float) * [1, 1 - BAND] + [0, BAND]
    cuts = {}
    for k, (side, line) in enumerate(lines.items()):
        line = np.array(line, dtype=float)
        outward = 1 if side == "L" else -1
        outside = line[0] + np.array([outward, 1]) * OUT * pixels
        line = _distinct(np.vstack([outside, line]))  # the cut starts outside the shape, under the hand
        strip = (BAND * k / 2, BAND * (k + 1) / 2)
        opened = groove(points, faces, uv, line, GROOVE * pixels / 2, strip, size)
        if opened is None:
            continue
        points, faces, uv, depth = opened
        cuts[side] = {"line": line.tolist(), "depth": float(depth)}
    if cuts:
        mesh.vertices, mesh.faces, mesh.visual.uv = points, faces, uv
        material = mesh.visual.material
        material.baseColorTexture = _with_band(material.baseColorTexture)
        normal = getattr(material, "normalTexture", None)
        if normal is not None:  # its colors are read at the same spots as the figure's, so it moves with them
            material.normalTexture = _with_band(normal, (128, 128, 255))  # flat where the groove's walls are
        return {"size": int(size), "height": float(tall), "middle": [float(v) for v in middle], **cuts}
    return {}


def _with_band(texture, color=None):
    """The texture moved up to leave a band under it for the grooves' walls: in its usual color, or the one given."""
    kind = texture.format
    texture = texture.convert("RGB")
    wide, high = texture.size
    if color is None:
        color = tuple(int(c) for c in np.asarray(texture).reshape(-1, 3).mean(0))
    out = Image.new("RGB", texture.size, color)
    out.paste(texture.resize((wide, round(high * (1 - BAND))), Image.LANCZOS), (0, 0))
    out.format = kind or "JPEG"  # saved inside the figure as the tool saves its own: a PNG is five times larger
    return out
