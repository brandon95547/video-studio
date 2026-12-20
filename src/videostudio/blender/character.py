"""Builds a character from its file in library/characters: a skeleton, a body and a face.

Every character has the same bones and the same face controls, whatever it looks like,
so any performance or action works on any of them. It faces -Y, and Left is its own left.
"""

import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Vector

from . import shapes

BONES = {  # name: (start, end, parent)
    "hips": ((0, 0, 0.55), (0, 0, 0.75), None),
    "chest": ((0, 0, 0.75), (0, 0, 1.2), "hips"),
    "head": ((0, 0, 1.28), (0, 0, 2.2), "chest"),
    "upperArm.L": ((0.33, 0, 1.12), (0.5, 0, 0.83), "chest"),
    "lowerArm.L": ((0.5, 0, 0.83), (0.56, -0.05, 0.54), "upperArm.L"),
    "upperArm.R": ((-0.33, 0, 1.12), (-0.5, 0, 0.83), "chest"),
    "lowerArm.R": ((-0.5, 0, 0.83), (-0.56, -0.05, 0.54), "upperArm.R"),
}
HEAD_CENTER = Vector((0, 0, 0.46))  # from the head bone's start
HEAD_SIZE = Vector((0.52, 0.47, 0.5))
EYE = Vector((0.185, -0.375, 0.52))
EYE_SIZE = 0.115
MOUTH_Z = 0.265


@dataclass
class Character:
    root: object
    skeleton: object
    eyes: dict
    lids: dict
    brows: dict
    mouth: object


def _skeleton(name, root):
    rig = bpy.data.objects.new(f"{name}-skeleton", bpy.data.armatures.new(f"{name}-skeleton"))
    bpy.context.scene.collection.objects.link(rig)
    rig.parent = root
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for bone_name, (start, end, parent) in BONES.items():
        bone = rig.data.edit_bones.new(bone_name)
        bone.head, bone.tail = start, end
        bone.parent = rig.data.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


def _mount(rig, bone_name):
    """A handle at a bone's start that moves with it and is otherwise upright, to hang parts on."""
    bone = rig.data.bones[bone_name]
    mount = bpy.data.objects.new(f"{bone_name}-mount", None)
    bpy.context.scene.collection.objects.link(mount)
    mount.parent, mount.parent_type, mount.parent_bone = rig, "BONE", bone_name
    at_tail = bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
    mount.matrix_parent_inverse = at_tail.inverted()
    mount.location = bone.head_local
    return mount


def _on_head(x, z, lift):
    """The point on the front of the head at x, z, raised off the skin by lift."""
    flat = Vector((x / HEAD_SIZE.x, (z - HEAD_CENTER.z) / HEAD_SIZE.z))
    y = -math.sqrt(max(0.0, 1 - flat.length_squared)) * HEAD_SIZE.y
    return Vector((x, y - lift, z))


def _mouth_points(half_width, opening, curve, drop=0.0):
    rings, around = 6, 40
    points = []
    for ring in range(rings + 1):
        for step in range(around):
            angle = 2 * math.pi * step / around
            x = half_width * ring / rings * math.cos(angle)
            z = opening * ring / rings * math.sin(angle) + curve * (x / 0.14) ** 2 - drop
            points.append(_on_head(x, MOUTH_Z + z, 0.012))
    return points, rings, around


def _mouth(head, look):
    closed = (0.125, 0.011, 0.028)
    points, rings, around = _mouth_points(*closed)
    faces = [
        (r * around + s, r * around + (s + 1) % around, (r + 1) * around + (s + 1) % around, (r + 1) * around + s)
        for r in range(rings)
        for s in range(around)
    ]
    mesh = bpy.data.meshes.new("mouth")
    mesh.from_pydata(points, [], faces)
    mouth = shapes.add("mouth", mesh, look, head)
    mouth.shape_key_add(name="closed")
    for name, pose in {
        "jawOpen": (0.115, 0.105, 0.012, 0.055),
        "mouthSmile": (0.175, 0.016, 0.05),
        "mouthPucker": (0.05, 0.034, 0.0),
    }.items():
        key = mouth.shape_key_add(name=name)
        for vert, point in zip(key.data, _mouth_points(*pose)[0], strict=True):
            vert.co = point
    return mouth


def _face(head, colors):
    eyes, lids, brows = {}, {}, {}
    skin = shapes.material(colors["skin"], 0.55)
    for side, sign in (("Left", 1), ("Right", -1)):
        at = Vector((EYE.x * sign, EYE.y, EYE.z))
        size = (EYE_SIZE,) * 3
        eyes[side] = shapes.add(f"eye{side}", shapes.ball(), shapes.material("#ffffff", 0.2), head, at, size)
        for part, depth, width, color in (
            ("iris", -0.80, 0.56, colors["eyes"]),
            ("pupil", -0.9, 0.33, "#0b0b10"),
        ):
            shapes.add(
                part, shapes.ball(), shapes.material(color, 0.15), eyes[side], (0, depth, 0), (width, 0.24, width)
            )
        shapes.add(
            "glint", shapes.ball(), shapes.material("#ffffff", 0.2, 2.0), eyes[side], (0.13, -1.11, 0.15), (0.08,) * 3
        )
        lid = shapes.ball("lid", keep=lambda co: co.z > 0)
        lids[side] = shapes.add(f"lid{side}", lid, skin, head, at, (EYE_SIZE * 1.22,) * 3)
        brow = shapes.limb("brow", Vector((-0.075, 0, 0)), Vector((0.075, 0, 0)), 0.02)
        brows[side] = shapes.add(
            f"brow{side}", brow, shapes.material(colors["hair"], 0.7), head, _on_head(at.x, EYE.z + 0.175, 0.02)
        )
    return eyes, lids, brows


def _hair(head, style, look):
    if style == "none":
        return
    # A whole shape set back and up from the head, so the hairline is where the two meet.
    shapes.add("hair", shapes.ball(), look, head, HEAD_CENTER + Vector((0, 0.1, 0.1)), HEAD_SIZE * 1.04)
    for x, y, z, size in ((-0.2, -0.2, 0.9, 0.15), (0.03, -0.24, 0.94, 0.17), (0.24, -0.16, 0.89, 0.14)):
        shapes.add("tuft", shapes.ball(), look, head, (x, y, z), (size * 1.2, size, size * 0.65))
    if style == "long":
        shapes.add("back", shapes.ball(), look, head, (0, 0.24, 0.2), (0.6, 0.3, 0.62))
        for sign in (1, -1):
            lock = shapes.limb("lock", Vector((0.5 * sign, 0.02, 0.62)), Vector((0.52 * sign, 0.0, -0.06)), 0.11)
            shapes.add("lock", lock, look, head)


def build(spec, at=(0, 0), turn=0.0):
    name, colors = spec["name"], spec["colors"]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (*at, 0)
    root.rotation_euler.z = math.radians(turn)
    root.scale = (spec.get("height", 1.0),) * 3
    rig = _skeleton(name, root)
    mounts = {bone: _mount(rig, bone) for bone in BONES}
    skin, top = shapes.material(colors["skin"], 0.55), shapes.material(colors["top"], 0.8)
    legs, shoes = shapes.material(colors["bottom"], 0.8), shapes.material(colors["shoes"], 0.4)

    shapes.add("torso", shapes.ball(), top, mounts["chest"], (0, 0, 0.1), (0.37, 0.3, 0.46))
    shapes.add("hips", shapes.ball(), legs, mounts["hips"], (0, 0, 0.02), (0.335, 0.28, 0.26))
    for sign in (1, -1):
        leg = shapes.limb("leg", Vector((0.16 * sign, 0, 0.14)), Vector((0.15 * sign, 0, 0.5)), 0.125)
        shapes.add("leg", leg, legs, root)
        shapes.add("shoe", shapes.ball(), shoes, root, (0.16 * sign, -0.06, 0.08), (0.145, 0.21, 0.09))
    for bone, radius in (("upperArm", 0.1), ("lowerArm", 0.085)):
        for side in ("L", "R"):
            start, end, _ = BONES[f"{bone}.{side}"]
            along = Vector(end) - Vector(start)
            mount = mounts[f"{bone}.{side}"]
            shapes.add(bone, shapes.limb(bone, Vector(), along, radius), top, mount)
            if bone == "lowerArm":
                shapes.add("hand", shapes.ball(), skin, mount, along * 1.22, (0.1, 0.1, 0.115))

    head = mounts["head"]
    shapes.add("neck", shapes.limb("neck", Vector((0, 0, -0.14)), Vector((0, 0, 0.1)), 0.13), skin, head)
    shapes.add("head", shapes.ball(), skin, head, HEAD_CENTER, HEAD_SIZE)
    shapes.add("nose", shapes.ball(), skin, head, _on_head(0, 0.4, 0.02), (0.055, 0.06, 0.05))
    for sign in (1, -1):
        shapes.add("ear", shapes.ball(), skin, head, (0.51 * sign, 0.02, 0.43), (0.06, 0.09, 0.11))
    eyes, lids, brows = _face(head, colors)
    _hair(head, spec.get("hair", "short"), shapes.material(colors["hair"], 0.7))
    return Character(root, rig, eyes, lids, brows, _mouth(head, shapes.material("#3a0f16", 0.6)))


def pose_bone(character, name, turn):
    """Turns a bone by a rotation given in the character's own space, not the bone's."""
    bone = character.skeleton.pose.bones[name]
    rest = bone.bone.matrix_local.to_3x3()
    bone.rotation_quaternion = (rest.inverted() @ turn.to_matrix() @ rest).to_quaternion()
    return bone
