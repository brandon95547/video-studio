"""Fits the drawn characters' skeleton inside a figure made from a picture, so it can play the built-in moves.

The figure is one solid shape, so where its joints are is a guess: the skeleton is stretched to the figure's
height, its neck put where the shape is narrowest, its legs where it splits in two near the floor, and each arm
where a gap parts it from the body, or without one, out to the widest point below the neck. An arm that was cut free
of the body when the figure was made (figure_arms.py) comes with its gap, which is too thin to be found here. Each
part of the shape then follows the bones nearest it, but everything above the neck follows the head alone: ears and
headphones can reach as far out as the hands.
"""

import bpy
import numpy as np
from mathutils import Vector

from .. import figure_camera
from . import character, moves

REFERENCE = 2.2  # the drawn skeleton's height, to the top of the head
NECK = 1.28  # the drawn skeleton's neck, where its head starts
FOLLOWS = 2  # how many bones each point of the shape follows
ARM_GAP = 0.05  # how wide a gap beside the body parts an arm from it, as a part of the neck's height
NECK_BLEND = 0.05  # the part of its height over which the body gives way to the head
SHARPNESS = 6  # how much more a near bone counts than a far one


def _points(part, space):
    """The shape's points as the figure or its skeleton sees them, wherever it stands and faces in the scene."""
    seen = space.matrix_world.inverted() @ part.matrix_world
    return np.array([tuple(seen @ v.co) for v in part.data.vertices], dtype=np.float32)


def _band(points, low, high):
    return points[(points[:, 2] >= low) & (points[:, 2] < high)]


def _neck(points, tall):
    """How high the neck is: the narrowest slice with something wider above and below, or without one, a guess."""
    slices = np.linspace(0.35, 0.92, 58) * tall
    wide = np.array(
        [np.ptp(b[:, 0]) if len(b := _band(points, z - 0.015 * tall, z + 0.015 * tall)) else 0 for z in slices]
    )
    inside = [
        (wide[i], slices[i])
        for i in range(1, len(wide) - 1)
        if 0 < wide[i] < 0.75 * min(wide[:i].max(), wide[i + 1 :].max())
    ]
    return float(min(inside)[1]) if inside else NECK / REFERENCE * tall


def _legs(points, tall):
    """Where each leg is across: the middle of each side near the floor, or under a robe, a guess."""
    floor = _band(points, 0.03 * tall, 0.18 * tall)
    left, right = floor[floor[:, 0] > 0][:, 0], floor[floor[:, 0] < 0][:, 0]
    middle = floor[np.abs(floor[:, 0]) < 0.03 * tall]
    split = len(middle) < 0.04 * len(floor)  # few points down the middle: two legs, not one robe
    if split and len(left) and len(right):
        return float(np.median(left)), float(np.median(right)), True
    return 0.07 * tall, -0.07 * tall, False


def _gaps(cuts):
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


def _arm(points, neck, middle, side, cut):
    """An arm's joints, and where the gap beside it is: [(high, across)], from the hand up.

    The joints are its shoulder, elbow and hand, as (across, deep, high). Side is 1 for the figure's left, -1 for
    its right. cut is the gap it was given when it was cut free, if it was.
    """
    out = (points[:, 0] - middle) * side
    body = (points[:, 2] > 0.4 * neck) & (points[:, 2] < 0.95 * neck)
    depth = float(np.median(points[body, 1])) if body.any() else 0.0
    reach = float(out[body].max()) if body.any() else 0.5 * neck
    drawn = [
        (middle + side * x / 0.56 * reach, depth, z / NECK * neck) for x, z in ((0.33, 1.12), (0.5, 0.83), (0.56, 0.54))
    ]
    found, gap = [], []
    for z, across in cut:
        arm = points[(np.abs(points[:, 2] - z) < 0.02 * neck) & (out > (across - middle) * side)]
        if len(arm):
            found.append((float(np.median(arm[:, 0])), float(np.median(arm[:, 1])), z))
            gap.append((z, across))
    for z in np.linspace(0.2, 0.75, 23) * neck if not cut else ():
        near = np.abs(points[:, 2] - z) < 0.02 * neck
        across = np.sort(out[near & (out > 0.4 * reach)])  # nearer the middle, a gap is only a hole in the shape
        wide = np.diff(across)
        if len(wide) and wide.max() > ARM_GAP * neck:
            between = across[wide.argmax()] + wide.max() / 2
            arm = points[near & (out > between)]
            found.append((float(np.median(arm[:, 0])), float(np.median(arm[:, 1])), float(z)))
            gap.append((float(z), middle + side * float(between)))
    if len(found) < 5:  # the arms are held against the body: a guess, from the drawn skeleton
        return drawn, []
    shoulder, hand = drawn[0], found[0]
    halfway = (shoulder[2] + hand[2]) / 2
    return [shoulder, min(found, key=lambda at: abs(at[2] - halfway)), hand], gap


def _bones(points, tall, gaps):
    """The drawn skeleton, stretched to the figure: {bone: (start, end, parent)}, its neck, and the gap by each arm."""
    neck = _neck(points, tall)
    up, head_up = neck / NECK, (tall - neck) / (REFERENCE - NECK)
    left, right, split = _legs(points, tall)
    chest = _band(points, 0.4 * neck, 0.95 * neck)
    middle = float(np.median(_band(points, 0.8 * neck, 0.95 * neck)[:, 0])) if len(chest) else 0.0
    arms = {
        side: _arm(points, neck, middle, sign, [(z * tall, x * tall) for z, x in gaps.get(side, ())])
        for side, sign in (("L", 1), ("R", -1))
    }
    depth = float(np.median(chest[:, 1])) if len(chest) else 0.0
    made = {}
    for name, (start, end, parent) in character.BONES.items():
        if name.startswith(("thigh", "shin", "foot")):
            leg = left if name.endswith(".L") else right
            x0, x1 = abs(start[0]) / 0.155 * leg, abs(end[0]) / 0.155 * leg
            y0, y1 = start[1] * up, end[1] * up
        elif "Arm" in name:
            joints = arms[name[-1]][0]
            first = 0 if name.startswith("upper") else 1
            made[name] = (Vector(joints[first]), Vector(joints[first + 1]), parent)
            continue
        else:
            x0 = x1 = middle
            y0, y1 = start[1] * up + depth, end[1] * up + depth
        z0, z1 = (z * up if z <= NECK else neck + (z - NECK) * head_up for z in (start[2], end[2]))
        made[name] = (Vector((x0, y0, z0)), Vector((x1, y1, z1)), parent)
    return made, split, neck, {side: gap for side, (_, gap) in arms.items()}


def _skeleton(root, bones):
    rig = bpy.data.objects.new("figure-skeleton", bpy.data.armatures.new("figure-skeleton"))
    bpy.context.scene.collection.objects.link(rig)
    rig.parent = root
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (start, end, parent) in bones.items():
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = start, end
        bone.parent = rig.data.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


def _distance(points, start, end):
    """How far each point is from a bone, as a line from its start to its end."""
    a, b = np.array(start, dtype=np.float32), np.array(end, dtype=np.float32)
    along = np.clip(((points - a) @ (b - a)) / max(float((b - a) @ (b - a)), 1e-9), 0, 1)
    return np.linalg.norm(points - (a + along[:, None] * (b - a)), axis=1)


def _follow(points, bones, names):
    """How much each point follows each of these bones: its nearest ones, the nearest most. Each row adds up to 1."""
    far = np.stack([_distance(points, *bones[n][:2]) for n in names], axis=1)
    thick = np.isin(names, ("chest", "hips"))  # the body is thick, and an arm or a leg is not
    far[:, thick] -= 0.5 * abs(bones["upperArm.L"][0].x - bones["chest"][0].x)
    middle = bones["hips"][0].x
    for i, name in enumerate(names):
        if name.startswith(("shin", "foot")):  # one foot never pulls at the other
            other = (points[:, 0] < middle) if name.endswith(".L") else (points[:, 0] >= middle)
            far[other, i] = np.inf
    nearest = np.argsort(far, axis=1)[:, :FOLLOWS]
    pull = np.zeros_like(far)
    np.put_along_axis(
        pull, nearest, 1 / np.maximum(np.take_along_axis(far, nearest, axis=1), 1e-4) ** SHARPNESS, axis=1
    )
    return pull / pull.sum(axis=1, keepdims=True)


def _seen(points, cuts, tall):
    """Where points of the figure fall on its picture, in pixels. points are in the studio's space, the figure
    tall units high facing -y; cuts holds the raw shape's frame, from arms.json."""
    across, foot, deep = cuts["middle"]
    scale = cuts["height"] / tall
    tool = np.column_stack([across - points[:, 0] * scale, foot + points[:, 2] * scale, deep + points[:, 1] * scale])
    return figure_camera.project(tool, cuts["size"])[0]


def _in_arm(points, gap, side, cut, cuts, tall):
    """How far each point belongs to the arm, 0 to 1: sharply beside the cut line, and more gradually above the
    armpit. The line is on the picture, where the groove was cut, so points at any depth are divided the same way."""
    line = np.array(cut["line"], dtype=float)
    spots = _seen(points, cuts, tall)
    off = figure_camera.signed_distance(spots, line, side)
    blend = np.maximum(line[-1][1] - spots[:, 1], 1e-4)  # pixels above the armpit
    share = np.clip(off / blend + 0.5, 0, 1)
    high = np.array(gap).T[0]  # world height along the figure, from the hand up
    under = np.clip((points[:, 2] - (high[0] - 0.06 * (high[-1] - high[0]))) / (0.06 * (high[-1] - high[0])), 0, 1)
    return share * under  # below the hand is a leg, even where it reaches past the cut line


def _weigh(part, rig, bones, neck, tall, gaps, cuts):
    """Each point below the neck follows its nearest bones, and each above it the head."""
    points = _points(part, rig)
    parted = {side: [f"upperArm.{side}", f"lowerArm.{side}"] for side, gap in gaps.items() if gap}
    body = [n for n in bones if n != "head" and not any(n in arm for arm in parted.values())]
    follows = dict(zip(body, _follow(points, bones, body).T, strict=True))
    for side, arm in parted.items():
        share = _in_arm(points, gaps[side], side, cuts[side], cuts, tall)
        follows = {n: pull * (1 - share) for n, pull in follows.items()}
        follows |= dict(zip(arm, _follow(points, bones, arm).T * share, strict=True))
    above = np.clip((points[:, 2] - neck) / (NECK_BLEND * tall) + 0.5, 0, 1)
    follows = {n: pull * (1 - above) for n, pull in follows.items()} | {"head": above}
    for name, pull in follows.items():
        group = part.vertex_groups.new(name=name)
        for index in np.flatnonzero(pull > 1e-3):
            group.add([int(index)], float(pull[index]), "REPLACE")
    world = part.matrix_world.copy()
    part.parent = rig
    part.matrix_world = world
    part.modifiers.new("skeleton", "ARMATURE").object = rig


def fit(root, parts, tall, cuts):
    """Puts a skeleton in the figure and holds its feet. Returns (skeleton, moves.Body, legs apart).

    cuts is the figure's arms.json (figure_arms.cut): where arms were cut free of the body, as lines on the
    picture."""
    bpy.context.view_layer.update()
    gaps = _gaps(cuts)
    bones, split, neck, found = _bones(np.concatenate([_points(p, root) for p in parts]), tall, gaps)
    rig = _skeleton(root, bones)
    bpy.context.view_layer.update()
    for part in parts:
        _weigh(part, rig, bones, neck, tall, found, cuts)
    legs = {s.lower(): (f"shin.{s}", f"foot.{s}", bones[f"foot.{s}"][0].x) for s in "LR"}
    holds = moves.hold_feet(rig, root, legs)
    feet = {s.lower(): (holds[s.lower()], f"foot.{s}", f"thigh.{s}") for s in "LR"}
    return rig, moves.Body(root, rig, character.MOVED, "hips", feet), split
