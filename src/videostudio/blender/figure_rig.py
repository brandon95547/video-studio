"""Fits the drawn characters' skeleton inside a figure made from a picture, so it can play the built-in moves.

The figure is one solid shape, so where its joints are is a guess (figure_joints.py): the skeleton is stretched to
the figure's height, its neck put where the shape is narrowest, its legs where it splits in two near the floor, and
each arm where a gap parts it from the body. An arm that was cut free of the body when the figure was made
(figure_arms.py) comes with its gap, which is too thin to be found here. Each part of the shape then follows the
bones nearest it (figure_split.py), but everything above the neck follows the head alone: ears and headphones can
reach as far out as the hands.
"""

import bpy
import numpy as np
from mathutils import Vector

from .. import figure_joints, figure_split
from . import character, moves

FOLLOWS = 2  # how many bones each point of the shape follows
NECK_BLEND = 0.05  # the part of its height over which the body gives way to the head
SHARPNESS = 6  # how much more a near bone counts than a far one


def _points(part, space):
    """The shape's points as the figure or its skeleton sees them, wherever it stands and faces in the scene."""
    seen = space.matrix_world.inverted() @ part.matrix_world
    return np.array([tuple(seen @ v.co) for v in part.data.vertices], dtype=np.float32)


def _bones(points, tall, gaps):
    """The drawn skeleton, stretched to the figure: {bone: (start, end, parent)}, its neck, and the gap by each arm."""
    drawn_neck, drawn_top = figure_joints.NECK, figure_joints.REFERENCE
    neck = figure_joints.neck(points, tall)
    up, head_up = neck / drawn_neck, (tall - neck) / (drawn_top - drawn_neck)
    left, right, split = figure_joints.legs(points, tall)
    chest = figure_joints.band(points, 0.4 * neck, 0.95 * neck)
    middle = float(np.median(figure_joints.band(points, 0.8 * neck, 0.95 * neck)[:, 0])) if len(chest) else 0.0
    arms = {
        side: figure_joints.arm(points, neck, middle, sign, [(z * tall, x * tall) for z, x in gaps.get(side, ())])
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
        z0, z1 = (z * up if z <= drawn_neck else neck + (z - drawn_neck) * head_up for z in (start[2], end[2]))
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


def _weigh(part, rig, bones, neck, tall, gaps, cuts):
    """Each point below the neck follows its nearest bones, and each above it the head."""
    points = _points(part, rig)
    parted = {side: [f"upperArm.{side}", f"lowerArm.{side}"] for side, gap in gaps.items() if gap}
    body = [n for n in bones if n != "head" and not any(n in arm for arm in parted.values())]
    follows = dict(zip(body, _follow(points, bones, body).T, strict=True))
    for side, arm in parted.items():
        share = figure_split.share(points, gaps[side], side, cuts.get(side), cuts, tall)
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
    gaps = figure_split.gaps(cuts)
    bones, split, neck, found = _bones(np.concatenate([_points(p, root) for p in parts]), tall, gaps)
    rig = _skeleton(root, bones)
    bpy.context.view_layer.update()
    for part in parts:
        _weigh(part, rig, bones, neck, tall, found, cuts)
    legs = {s.lower(): (f"shin.{s}", f"foot.{s}", bones[f"foot.{s}"][0].x) for s in "LR"}
    holds = moves.hold_feet(rig, root, legs)
    feet = {s.lower(): (holds[s.lower()], f"foot.{s}", f"thigh.{s}") for s in "LR"}
    return rig, moves.Body(root, rig, character.MOVED, "hips", feet), split
