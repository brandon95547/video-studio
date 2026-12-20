"""Puts a built-in move (motion.py) on a skeleton: the drawn characters' and the people's alike.

A clip turns each bone away from a T-pose. Each skeleton stands its own way at rest, so each
bone first takes the turn from the T-pose's direction to its own; after that, the same clip
turns every skeleton the same way. The feet are held where the clip puts them, so they stay
planted while the body walks over them.
"""

import math
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Quaternion, Vector

from .. import motion


def hold_feet(rig, root, legs):
    """Plants both feet. legs: {side: (shin bone, foot bone, how far out the foot is held)}.

    The knees give when the hips move.
    """
    holds = {}
    for side, (shin, foot, out) in legs.items():
        bone = rig.data.bones[foot]
        hold = bpy.data.objects.new(f"foot-{side}", None)
        bpy.context.scene.collection.objects.link(hold)
        hold.parent = root
        hold.rotation_mode = "QUATERNION"
        hold.matrix_local = Matrix.Translation((out - bone.head_local.x, 0, 0)) @ bone.matrix_local
        bend = rig.pose.bones[shin].constraints.new("IK")
        bend.target, bend.chain_count = hold, 2
        flat = rig.pose.bones[foot].constraints.new("COPY_ROTATION")
        flat.target = hold
        holds[side] = hold
    return holds


@dataclass
class Body:
    """What a skeleton needs to play moves."""

    root: object
    rig: object
    bones: dict  # the clips' bone name: this skeleton's
    hips: str  # the bone the body hangs from
    feet: dict  # side: (the hold, the foot bone, the thigh bone)
    keep: dict = field(default_factory=dict)  # other bones' turns, held as they are (a person's fingers)
    fixes: dict = field(default_factory=dict)

    @property
    def leg(self):
        """How high the hips are at rest, in the skeleton's own measure."""
        return self.rig.data.bones[self.hips].head_local.z

    def plan(self, move, seconds, cast):
        scale = self.root.scale.z
        return motion.plan(move, seconds, cast["position"], cast.get("to"), cast["turn"], self.leg * scale)

    def _fix(self, rest):
        """The turn from the T-pose's direction to each bone's own, once."""
        if not self.fixes:
            for theirs, ours in self.bones.items():
                bone = self.rig.data.bones[ours]
                own = (bone.tail_local - bone.head_local).normalized()
                self.fixes[ours] = Vector(rest[theirs]).rotation_difference(own)
        return self.fixes

    def _parent(self, name):
        bone, mapped = self.rig.data.bones[name].parent, set(self.bones.values())
        while bone and bone.name not in mapped:
            bone = bone.parent
        return bone.name if bone else None

    def act(self, frame, pose, rest, head):
        """Keys one moment of a move; head is a turn added on top, from a mood or a face."""
        fixes = self._fix(rest)
        bones = self.rig.pose.bones
        placed = {}  # each bone's turn from its rest, in the skeleton's space
        for theirs, ours in self.bones.items():
            placed[ours] = Quaternion(pose["turns"][theirs]) @ fixes[ours].inverted()
        for ours in self.bones.values():
            above = self._parent(ours)
            turn = (placed[above].inverted() if above else Quaternion()) @ placed[ours]
            if ours == self.bones["head"]:
                turn = turn @ head
            self._key(ours, turn, frame)
        for name, turn in self.keep.items():
            self._key(name, turn, frame)
        leg = self.leg
        hips = bones[self.hips]
        hips.location = hips.bone.matrix_local.to_3x3().inverted() @ (Vector(pose["hips"]) * leg)
        hips.keyframe_insert("location", frame=frame)
        for side, (hold, foot, thigh) in self.feet.items():
            bone = self.rig.data.bones[foot]
            under = Vector((self.rig.data.bones[thigh].head_local.x, bone.head_local.y, bone.head_local.z))
            at = under + Vector(pose["feet"][side]) * leg
            hold.matrix_local = (
                Matrix.Translation(at) @ (placed[foot] @ bone.matrix_local.to_quaternion()).to_matrix().to_4x4()
            )
            hold.keyframe_insert("location", frame=frame)
            hold.keyframe_insert("rotation_quaternion", frame=frame)
        self.root.location = (*pose["at"], pose["lift"])
        self.root.rotation_euler.z = math.radians(pose["heading"])
        self.root.keyframe_insert("location", frame=frame)
        self.root.keyframe_insert("rotation_euler", index=2, frame=frame)

    def _key(self, name, turn, frame):
        bone = self.rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_quaternion = rest.inverted() @ turn @ rest
        bone.keyframe_insert("rotation_quaternion", frame=frame)
