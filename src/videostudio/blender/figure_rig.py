"""Fits the drawn characters' skeleton inside a figure made from a picture, so it can play the built-in moves.

The figure is one solid shape, so where its joints are is a guess: the skeleton is stretched to the figure's
height, its legs put where the shape splits in two near the floor, and its arms out to the shape's widest
point at the chest. Each part of the shape then follows the bones nearest it.
"""

import bpy
import numpy as np
from mathutils import Vector

from . import character, moves

REFERENCE = 2.2  # the drawn skeleton's height, to the top of the head
FOLLOWS = 2  # how many bones each point of the shape follows
SHARPNESS = 6  # how much more a near bone counts than a far one


def _points(parts):
    return np.concatenate(
        [np.array([tuple(p.matrix_world @ v.co) for v in p.data.vertices], dtype=np.float32) for p in parts]
    )


def _band(points, low, high):
    return points[(points[:, 2] >= low) & (points[:, 2] < high)]


def _legs(points, tall):
    """Where each leg is across: the middle of each side near the floor, or under a robe, a guess."""
    floor = _band(points, 0.03 * tall, 0.18 * tall)
    left, right = floor[floor[:, 0] > 0][:, 0], floor[floor[:, 0] < 0][:, 0]
    middle = floor[np.abs(floor[:, 0]) < 0.03 * tall]
    split = len(middle) < 0.04 * len(floor)  # few points down the middle: two legs, not one robe
    if split and len(left) and len(right):
        return float(np.median(left)), float(np.median(right)), True
    return 0.07 * tall, -0.07 * tall, False


def _bones(points, tall):
    """The drawn skeleton, stretched to the figure: {bone: (start, end, parent)}."""
    up = tall / REFERENCE
    left, right, split = _legs(points, tall)
    chest = _band(points, 0.42 * tall, 0.58 * tall)
    reach = max(float(chest[:, 0].max()), -float(chest[:, 0].min())) if len(chest) else 0.25 * tall
    across = reach / 0.56  # the drawn hand is 0.56 out
    depth = float(np.median(chest[:, 1])) if len(chest) else 0.0
    made = {}
    for name, (start, end, parent) in character.BONES.items():
        if name.startswith(("thigh", "shin", "foot")):
            leg = left if name.endswith(".L") else right
            x0, x1 = abs(start[0]) / 0.155 * leg, abs(end[0]) / 0.155 * leg
            y0, y1 = start[1] * up, end[1] * up
        else:
            x0, x1 = start[0] * across, end[0] * across
            y0, y1 = start[1] * up + depth, end[1] * up + depth
        made[name] = (Vector((x0, y0, start[2] * up)), Vector((x1, y1, end[2] * up)), parent)
    return made, split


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


def _weigh(part, rig, bones):
    """Each point of the shape follows its nearest bones, the nearest most."""
    points = np.array([tuple(part.matrix_world @ v.co) for v in part.data.vertices], dtype=np.float32)
    points = np.array([tuple(rig.matrix_world.inverted() @ Vector(p)) for p in points], dtype=np.float32)
    names = list(bones)
    far = np.stack([_distance(points, bones[n][0], bones[n][1]) for n in names], axis=1)
    nearest = np.argsort(far, axis=1)[:, :FOLLOWS]
    pull = 1 / np.maximum(np.take_along_axis(far, nearest, axis=1), 1e-4) ** SHARPNESS
    pull /= pull.sum(axis=1, keepdims=True)
    groups = [part.vertex_groups.new(name=n) for n in names]
    for index, (which, share) in enumerate(zip(nearest, pull, strict=True)):
        for bone, amount in zip(which, share, strict=True):
            groups[bone].add([index], float(amount), "REPLACE")
    world = part.matrix_world.copy()
    part.parent = rig
    part.matrix_world = world
    part.modifiers.new("skeleton", "ARMATURE").object = rig


def fit(root, parts, tall):
    """Puts a skeleton in the figure and holds its feet. Returns (skeleton, moves.Body, legs apart)."""
    bpy.context.view_layer.update()
    bones, split = _bones(_points(parts), tall)
    rig = _skeleton(root, bones)
    bpy.context.view_layer.update()
    for part in parts:
        _weigh(part, rig, bones)
    legs = {s.lower(): (f"shin.{s}", f"foot.{s}", bones[f"foot.{s}"][0].x) for s in "LR"}
    holds = moves.hold_feet(rig, root, legs)
    feet = {s.lower(): (holds[s.lower()], f"foot.{s}", f"thigh.{s}") for s in "LR"}
    return rig, moves.Body(root, rig, character.MOVED, "hips", feet), split
