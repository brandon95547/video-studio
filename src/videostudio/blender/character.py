"""Builds a character from its file in library/characters: a skeleton, a body and a face.

Every character has the same bones and the same face controls, whatever it looks like,
so any performance or action works on any of them. It faces -Y, and Left is its own left.
"""

import math
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Vector

from . import mouth, moves, shapes

BONES = {  # name: (start, end, parent)
    "hips": ((0, 0, 0.55), (0, 0, 0.75), None),
    "chest": ((0, 0, 0.75), (0, 0, 1.2), "hips"),
    "head": ((0, 0, 1.28), (0, 0, 2.2), "chest"),
    "upperArm.L": ((0.33, 0, 1.12), (0.5, 0, 0.83), "chest"),
    "lowerArm.L": ((0.5, 0, 0.83), (0.56, -0.05, 0.54), "upperArm.L"),
    "upperArm.R": ((-0.33, 0, 1.12), (-0.5, 0, 0.83), "chest"),
    "lowerArm.R": ((-0.5, 0, 0.83), (-0.56, -0.05, 0.54), "upperArm.R"),
    # The knee sits a little forward, so it bends the right way.
    "thigh.L": ((0.16, 0, 0.5), (0.155, -0.015, 0.32), "hips"),
    "shin.L": ((0.155, -0.015, 0.32), (0.15, 0, 0.14), "thigh.L"),
    "foot.L": ((0.15, 0, 0.14), (0.16, -0.15, 0.06), "shin.L"),
    "thigh.R": ((-0.16, 0, 0.5), (-0.155, -0.015, 0.32), "hips"),
    "shin.R": ((-0.155, -0.015, 0.32), (-0.15, 0, 0.14), "thigh.R"),
    "foot.R": ((-0.15, 0, 0.14), (-0.16, -0.15, 0.06), "shin.R"),
}
MOVED = {  # the bones a built-in move turns, by the clips' names for them
    "pelvis": "hips",
    "spine_03": "chest",
    "head": "head",
    **{
        f"{theirs}_{s.lower()}": f"{ours}.{s}"
        for s in "LR"
        for theirs, ours in (
            ("upperarm", "upperArm"),
            ("lowerarm", "lowerArm"),
            ("thigh", "thigh"),
            ("calf", "shin"),
            ("foot", "foot"),
        )
    },
}
HEAD_CENTER = Vector((0, 0, 0.46))  # from the head bone's start
HEAD_SIZE = Vector((0.52, 0.47, 0.5))
EYE = Vector((0.185, -0.375, 0.52))
EYE_SIZE = 0.115
LID_OPEN, LID_CLOSED = math.radians(-32), math.radians(88)


@dataclass
class Character:
    root: object
    skeleton: object
    eyes: dict
    lids: dict
    brows: dict
    head: object
    mouth: object
    brow_height: float
    body: object = None  # how it plays built-in moves (moves.Body)
    wave: tuple = (78, 88)  # how far each part of the arm lifts
    faces: list = field(default_factory=list)

    @property
    def top(self):
        """The height of its highest point, in the scene."""
        bpy.context.view_layer.update()
        parts = [p for p in self.root.children_recursive if p.type == "MESH"]
        return max((p.matrix_world @ Vector(corner)).z for p in parts for corner in p.bound_box)

    def show(self, frame, turns, face):
        """Keys one moment: turns by bone name, and the face's channels."""
        for name, turn in turns.items():
            # A turn is given in the character's own space, not the bone's.
            bone = self.skeleton.pose.bones[name]
            rest = bone.bone.matrix_local.to_3x3()
            bone.rotation_quaternion = (rest.inverted() @ turn.to_matrix() @ rest).to_quaternion()
            bone.keyframe_insert("rotation_quaternion", frame=frame)
        self.face(frame, face)

    def face(self, frame, face):
        """Keys the face's channels at one moment."""
        for side, sign in (("Left", 1), ("Right", -1)):
            eye, lid, brow, shut = self.eyes[side], self.lids[side], self.brows[side], face[f"blink{side}"]
            eye.rotation_euler = [math.radians(a) for a in (-22 * face["lookUp"], 0, 28 * face["lookSide"])]
            follow = math.radians(10) * face["lookUp"] * (1 - shut)
            lid.rotation_euler.x = LID_OPEN - follow + (LID_CLOSED - LID_OPEN) * shut
            lift = 0.06 * face["browUp"] - 0.045 * face["browDown"]
            brow.location = on_head(EYE.x * sign, self.brow_height + lift, 0.02)
            slant = 10 * face["browUp"] - 14 * face["browDown"] - 4 + 22 * face["browSad"]
            brow.rotation_euler.y = math.radians(sign * slant)
            for part, path in ((eye, "rotation_euler"), (lid, "rotation_euler"), (brow, "rotation_euler")):
                part.keyframe_insert(path, frame=frame)
            brow.keyframe_insert("location", frame=frame)
        jaw = self.head.data.shape_keys.key_blocks["jawOpen"]
        jaw.value = face["jawOpen"]
        jaw.keyframe_insert("value", frame=frame)
        self.faces.append(face)

    def finish(self, frames):
        mouth.perform(self.mouth, self.faces, frames, HEAD_SIZE, HEAD_CENTER.z)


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


def on_head(x, z, lift):
    """The point on the front of the head at x, z, raised off the skin by lift."""
    flat = Vector((x / HEAD_SIZE.x, (z - HEAD_CENTER.z) / HEAD_SIZE.z))
    y = -math.sqrt(max(0.0, 1 - flat.length_squared)) * HEAD_SIZE.y
    return Vector((x, y - lift, z))


def _jaw(skull):
    """Lets the chin drop when the mouth opens."""
    skull.shape_key_add(name="closed")
    key = skull.shape_key_add(name="jawOpen")
    for vert in key.data:
        if vert.co.y < 0.35:
            height = vert.co.z * HEAD_SIZE.z + HEAD_CENTER.z
            vert.co.z -= mouth.JAW_DROP * mouth.chin(height) * min(1.0, 0.35 - vert.co.y)


def brow_lift(eye_size):
    return 0.175 * (0.4 + 0.6 * eye_size)


def _face(head, colors, eye_size):
    eyes, lids, brows = {}, {}, {}
    skin = shapes.material(colors["skin"], 0.55)
    for side, sign in (("Left", 1), ("Right", -1)):
        at = Vector((EYE.x * sign, EYE.y, EYE.z))
        size = (EYE_SIZE * eye_size,) * 3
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
        lids[side] = shapes.add(f"lid{side}", lid, skin, head, at, (EYE_SIZE * eye_size * 1.22,) * 3)
        brow = shapes.limb("brow", Vector((-0.075, 0, 0)), Vector((0.075, 0, 0)), 0.02)
        brows[side] = shapes.add(
            f"brow{side}",
            brow,
            shapes.material(colors["hair"], 0.7),
            head,
            on_head(at.x, EYE.z + brow_lift(eye_size), 0.02),
        )
    return eyes, lids, brows


def _ball(name, look, head, at, size):
    shapes.add(name, shapes.ball(), look, head, at, size)


def _hair(head, style, look):
    if style == "none":
        return
    if style == "mohawk":
        for step in range(7):
            angle = math.radians(-38 + step * 24)
            at = HEAD_CENTER + Vector((0, math.sin(angle) * 0.46, math.cos(angle) * 0.5))
            _ball("spike", look, head, at, (0.07, 0.12, 0.17))
        return
    # A whole shape set back and up from the head, so the hairline is where the two meet.
    _ball("hair", look, head, HEAD_CENTER + Vector((0, 0.1, 0.1)), HEAD_SIZE * 1.04)
    if style == "curly":
        for row, (height, around) in enumerate(((0.62, 11), (0.8, 9), (0.95, 6), (1.03, 1))):
            reach = math.sqrt(max(0.0, 1 - ((height - 0.56) / 0.54) ** 2)) * 0.53
            for step in range(around):
                angle = math.radians(-35 + 250 * (step + row % 2 / 2) / around)
                at = (math.cos(angle) * reach, 0.1 + math.sin(angle) * reach * 0.9, height)
                _ball("curl", look, head, at, (0.15, 0.15, 0.14))
        return
    for x, y, z, size in ((-0.2, -0.2, 0.9, 0.15), (0.03, -0.24, 0.94, 0.17), (0.24, -0.16, 0.89, 0.14)):
        _ball("tuft", look, head, (x, y, z), (size * 1.2, size, size * 0.65))
    if style == "bun":
        _ball("bun", look, head, (0, 0.16, 1.14), (0.2, 0.2, 0.18))
    if style == "long":
        _ball("back", look, head, (0, 0.24, 0.2), (0.6, 0.3, 0.62))
        for sign in (1, -1):
            lock = shapes.limb("lock", Vector((0.5 * sign, 0.02, 0.62)), Vector((0.52 * sign, 0.0, -0.06)), 0.11)
            shapes.add("lock", lock, look, head)


def _ears(head, kind, skin, inner):
    for sign in (1, -1):
        if kind == "human":
            _ball("ear", skin, head, (0.51 * sign, 0.02, 0.43), (0.06, 0.09, 0.11))
        elif kind == "bear":
            _ball("ear", skin, head, (0.43 * sign, 0.0, 0.95), (0.2, 0.1, 0.2))
            _ball("inner", inner, head, (0.43 * sign, -0.075, 0.95), (0.12, 0.05, 0.12))
        elif kind == "cat":
            for look, y, size in ((skin, 0.04, 1.0), (inner, -0.035, 0.6)):
                ear = shapes.cone("ear")
                shapes.add(
                    "ear", ear, look, head, (0.31 * sign, y, 0.96), (0.17 * size, 0.07, 0.34 * size), (0, 20 * sign, 0)
                )
        elif kind == "bunny":
            for look, y, size in ((skin, 0.06, 1.0), (inner, 0.0, 0.65)):
                shapes.add(
                    "ear",
                    shapes.ball(),
                    look,
                    head,
                    (0.22 * sign, y, 1.24),
                    (0.1 * size, 0.06, 0.36 * size),
                    (0, 10 * sign, 0),
                )


def _extras(head, extras, colors, eye_size):
    accent = shapes.material(colors["shoes"], 0.35)
    dark = shapes.material("#17171c", 0.3)
    if "glasses" in extras:
        ring = 0.145 * max(1.0, eye_size)
        for sign in (1, -1):
            at = (EYE.x * sign, EYE.y - 0.15, EYE.z)
            shapes.add("rim", shapes.ring("rim", ring, 0.017), dark, head, at, turn=(90, 0, 0))
            arm = shapes.limb("arm", Vector((0.33 * sign, EYE.y - 0.1, EYE.z)), Vector((0.5 * sign, 0, EYE.z)), 0.014)
            shapes.add("arm", arm, dark, head)
        shapes.add("bridge", shapes.box(), dark, head, (0, EYE.y - 0.15, EYE.z + 0.03), (0.09, 0.025, 0.025))
    if "cap" in extras:
        dome = shapes.ball("cap", keep=lambda co: co.z > 0)
        shapes.add("cap", dome, accent, head, (0, 0.04, 0.74), (0.55, 0.55, 0.42))
        shapes.add("peak", shapes.ball(), accent, head, (0, -0.5, 0.76), (0.36, 0.3, 0.035))
    if "headphones" in extras:
        band = shapes.ring("band", 0.58, 0.035, part=0.5)
        shapes.add("band", band, dark, head, (0, 0.03, 0.5), turn=(90, 0, 0))
        for sign in (1, -1):
            _ball("cup", accent, head, (0.56 * sign, 0.02, 0.45), (0.09, 0.16, 0.18))
    if "beard" in extras:
        hair = shapes.material(colors["hair"], 0.8)
        for step in range(9):
            angle = math.radians(-64 + step * 16)
            at = on_head(math.sin(angle) * 0.36, 0.3 - math.cos(angle) * 0.22, 0.0)
            _ball("beard", hair, head, at, (0.085, 0.07, 0.085))


def build(spec, at=(0, 0), turn=0.0):
    name, colors = spec["name"], spec["colors"]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (*at, 0)
    root.rotation_euler.z = math.radians(turn)
    root.scale = (spec.get("height", 1.0),) * 3
    rig = _skeleton(name, root)
    mounts = {bone: _mount(rig, bone) for bone in BONES}
    width, eye_size = spec.get("build", 1.0), spec.get("eyeSize", 1.0)
    for side, sign in (("L", 1), ("R", -1)):
        mounts[f"upperArm.{side}"].location.x += 0.33 * (width - 1) * sign
        mounts[f"lowerArm.{side}"].location.x += 0.33 * (width - 1) * sign
    skin, top = shapes.material(colors["skin"], 0.55), shapes.material(colors["top"], 0.8)
    limbs = spec.get("limbs", 1.0)
    legs, shoes = shapes.material(colors["bottom"], 0.8), shapes.material(colors["shoes"], 0.4)

    shapes.add("torso", shapes.ball(), top, mounts["chest"], (0, 0, 0.1), (0.37 * width, 0.3 * width, 0.46))
    shapes.add("hips", shapes.ball(), legs, mounts["hips"], (0, 0, 0.02), (0.335 * width, 0.28 * width, 0.26))
    for side, sign in (("L", 1), ("R", -1)):
        thigh, knee, ankle = (Vector(BONES[f"{part}.{side}"][0]) for part in ("thigh", "shin", "foot"))
        shapes.add("leg", shapes.limb("leg", Vector(), knee - thigh, 0.125 * limbs), legs, mounts[f"thigh.{side}"])
        shapes.add("leg", shapes.limb("leg", Vector(), ankle - knee, 0.125 * limbs), legs, mounts[f"shin.{side}"])
        shoe = Vector((0.16 * sign, -0.06, 0.08)) - ankle
        shapes.add("shoe", shapes.ball(), shoes, mounts[f"foot.{side}"], shoe, (0.145, 0.21, 0.09))
    for bone, radius in (("upperArm", 0.1 * limbs), ("lowerArm", 0.085 * limbs)):
        for side in ("L", "R"):
            start, end, _ = BONES[f"{bone}.{side}"]
            along = Vector(end) - Vector(start)
            mount = mounts[f"{bone}.{side}"]
            shapes.add(bone, shapes.limb(bone, Vector(), along, radius), top, mount)
            if bone == "lowerArm":
                shapes.add("hand", shapes.ball(), skin, mount, along * 1.22, (0.1, 0.1, 0.115))

    head = mounts["head"]
    head.scale = (spec.get("headSize", 1.0),) * 3
    shapes.add("neck", shapes.limb("neck", Vector((0, 0, -0.14)), Vector((0, 0, 0.1)), 0.13), skin, head)
    skull = shapes.add("head", shapes.ball(), skin, head, HEAD_CENTER, HEAD_SIZE)
    _jaw(skull)
    shapes.add(
        "nose", shapes.ball(), skin, head, on_head(0, 0.4, 0.02), Vector((0.055, 0.06, 0.05)) * spec.get("nose", 1.0)
    )
    inner = shapes.material(spec.get("accent", "#f3b6b0"), 0.7)
    _ears(head, spec.get("ears", "human"), skin, inner)
    eyes, lids, brows = _face(head, colors, eye_size)
    _extras(head, spec.get("extras", []), colors, eye_size)
    _hair(head, spec.get("hair", "short"), shapes.material(colors["hair"], 0.7))
    lips = mouth.build(head, colors["skin"], HEAD_SIZE, HEAD_CENTER.z)
    legs = {s.lower(): (f"shin.{s}", f"foot.{s}", BONES[f"foot.{s}"][0][0]) for s in "LR"}
    holds = moves.hold_feet(rig, root, legs)
    feet = {s.lower(): (holds[s.lower()], f"foot.{s}", f"thigh.{s}") for s in "LR"}
    body = moves.Body(root, rig, MOVED, "hips", feet)
    return Character(root, rig, eyes, lids, brows, skull, lips, EYE.z + brow_lift(eye_size), body)
