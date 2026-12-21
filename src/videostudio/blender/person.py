"""A lifelike person in a shot: brings in the model made by make_person.py, colors it and poses it.

A rigged character (one made from a video, or a model brought in whole) is drawn the same way from its own
file. It may lack a face's shapes, eyes or fingers; what it lacks it doesn't move.

It answers to the same turns and the same face channels as a character made of shapes
(character.py), so every action, mood and performance works on both.
"""

import math
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import moves, shapes

TALL = 2.1  # a person's height in the studio's measure, beside its props
SIDES = {"L": "l", "R": "r"}
DOWN = {"upperarm": Vector((0.17, 0.02, -1)), "lowerarm": Vector((0.06, -0.3, -1))}  # arms at rest, on the left
CURL = {"index": 14, "middle": 18, "ring": 22, "pinky": 26}  # how much a resting finger bends at each joint
FACE = {  # face shape: how much of each channel it takes. "rest" is always on, for a friendly face
    "jawOpen": {"jawOpen": 0.62},
    "mouthPressLeft": {"mouthClose": 0.2},
    "mouthPressRight": {"mouthClose": 0.2},
    "mouthSmileLeft": {"mouthSmile": 0.75, "rest": 0.12},
    "mouthSmileRight": {"mouthSmile": 0.7, "rest": 0.1},
    "cheekSquintLeft": {"mouthSmile": 0.5},
    "cheekSquintRight": {"mouthSmile": 0.5},
    "mouthFrownLeft": {"mouthFrown": 0.8},
    "mouthFrownRight": {"mouthFrown": 0.8},
    "mouthStretchLeft": {"mouthWide": 0.4},
    "mouthStretchRight": {"mouthWide": 0.4},
    "mouthPucker": {"mouthPucker": 0.75},
    "mouthFunnel": {"mouthFunnel": 0.7},
    "mouthRollLower": {"lipBite": 0.8},
    "mouthUpperUpLeft": {"lipBite": 0.3, "mouthWide": 0.06, "jawOpen": 0.12},
    "mouthUpperUpRight": {"lipBite": 0.3, "mouthWide": 0.06, "jawOpen": 0.12},
    "mouthLowerDownLeft": {"mouthWide": 0.08},
    "mouthLowerDownRight": {"mouthWide": 0.08},
    "browInnerUp": {"browUp": 0.7, "browSad": 0.9, "rest": 0.15},
    "browOuterUpLeft": {"browUp": 0.7, "rest": 0.1},
    "browOuterUpRight": {"browUp": 0.7, "rest": 0.1},
    "browDownLeft": {"browDown": 0.9},
    "browDownRight": {"browDown": 0.9},
    "eyeBlinkLeft": {"blinkLeft": 1.0},
    "eyeBlinkRight": {"blinkRight": 1.0},
    "eyeLookUpLeft": {"lookUp": 0.5},
    "eyeLookUpRight": {"lookUp": 0.5},
    "eyeLookDownLeft": {"lookUp": -0.5},
    "eyeLookDownRight": {"lookUp": -0.5},
    "eyeLookOutLeft": {"lookSide": 0.6},
    "eyeLookInRight": {"lookSide": 0.6},
    "eyeLookInLeft": {"lookSide": -0.6},
    "eyeLookOutRight": {"lookSide": -0.6},
}


@dataclass
class Person:
    root: object
    skeleton: object
    skin: object  # the body's mesh, which carries the face's shapes
    feet: dict  # where each foot is held, by side
    base: dict  # each posed bone's turn at rest
    top: float
    body: object = None  # how it plays built-in moves (moves.Body)
    wave: tuple = (34, 122)  # how far each part of the arm lifts: the elbow stays by the body

    def show(self, frame, turns, face):
        """Keys one moment: turns by bone name, and the face's channels."""
        bones = self.skeleton.pose.bones
        posed = dict(self.base)

        def pose(name, turn, under=None):
            at_rest = self.base.get(name, Quaternion())
            posed[name] = (under.inverted() @ turn.to_quaternion() if under else turn.to_quaternion()) @ at_rest

        for side, s in SIDES.items():
            pose(f"upperarm_{s}", turns[f"upperArm.{side}"], under=self.base[f"clavicle_{s}"])
            pose(f"lowerarm_{s}", turns[f"lowerArm.{side}"], under=self.base[f"upperarm_{s}"])
        hips, chest, head = (turns[n].to_quaternion() for n in ("hips", "chest", "head"))
        posed["pelvis"], posed["spine_02"] = hips, chest
        posed["neck_01"] = Quaternion().slerp(head, 0.4)
        posed["head"] = Quaternion().slerp(head, 0.6)
        for name, turn in posed.items():
            rest = self.skeleton.data.bones[name].matrix_local.to_quaternion()
            bones[name].rotation_quaternion = rest.inverted() @ turn @ rest
            bones[name].keyframe_insert("rotation_quaternion", frame=frame)
        self.face(frame, face)

    def face(self, frame, face):
        """Keys the face's channels at one moment."""
        if not self.skin.data.shape_keys or "jawOpen" not in self.skin.data.shape_keys.key_blocks:
            return  # a face it doesn't have
        keys, face = self.skin.data.shape_keys.key_blocks, face | {"rest": 1.0}
        for name, mix in FACE.items():
            keys[name].value = min(1.0, max(0.0, sum(face[c] * share for c, share in mix.items())))
            keys[name].keyframe_insert("value", frame=frame)

    def finish(self, frames):
        """Lets the teeth, lashes, brows and eyes follow the face."""
        played = self.skin.data.shape_keys and self.skin.data.shape_keys.animation_data
        if not played:
            return
        for part in self.skeleton.children:
            if part != self.skin and part.type == "MESH" and part.data.shape_keys:
                follows = part.data.shape_keys.animation_data_create()
                follows.action, follows.action_slot = played.action, played.action_slot


def _average(image):
    pixels = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(pixels)
    return np.median(pixels.reshape(-1, 4)[::31, :3], axis=0)


def _color(parts, colors):
    for part in parts:
        for look in part.data.materials:
            wanted = {"eyebrows": "hair"}.get(look.name.split(".")[0], look.name.split(".")[0])
            if wanted == "eyelashes":
                look.node_tree.nodes["tint"].outputs[0].default_value = shapes.linear("#17100c")
            elif wanted in colors and wanted not in ("skin", "eyes"):
                color = np.array(shapes.linear(colors[wanted]))
                if wanted == "hair":  # hair is never as vivid as paint
                    color[:3] += 0.4 * (color[:3] @ (0.21, 0.72, 0.07) - color[:3])
                look.node_tree.nodes["tint"].outputs[0].default_value = color
            elif wanted == "skin" and "skin" in colors:
                group = next(n for n in look.node_tree.nodes if n.type == "GROUP").node_tree.nodes
                own = np.array(shapes.undisplay(_average(group["DiffuseTexture"].image)))
                asked = np.array(shapes.linear(colors["skin"])[:3])
                # Part of the way, and only toward tones that skin has: a purple cat stays a person.
                r, g, b = asked
                share = 0.9 if r > g > b * 0.95 else 0.0
                tint = (asked / own) ** share
                group["tint"].inputs["Color2"].default_value = (*np.clip(tint, 0.15, 1.6), 1)


def _glasses(root, rig, eyes):
    points = np.array([rig.matrix_world.inverted() @ eyes.matrix_world @ v.co for v in eyes.data.vertices])
    dark = shapes.material("#17171c", 0.25)
    frame = bpy.data.objects.new("glasses", None)
    bpy.context.scene.collection.objects.link(frame)
    frame.parent, frame.parent_type, frame.parent_bone = rig, "BONE", "head"
    bone = rig.data.bones["head"]
    frame.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
    front = points[:, 1].min() - 0.021
    for sign in (1, -1):
        x, _, z = points[points[:, 0] * sign > 0].mean(axis=0)
        shapes.add(
            "rim", shapes.ring("rim", 0.0245, 0.0017), dark, frame, (x, front, z - 0.003), (1.1, 1, 0.92), (90, 0, 0)
        )
        arm = shapes.limb("arm", Vector((x + 0.026 * sign, front, z)), Vector((0.077 * sign, front + 0.11, z)), 0.0016)
        shapes.add("arm", arm, dark, frame)
    shapes.add("bridge", shapes.box(), dark, frame, (0, front, z + 0.002), (0.013, 0.002, 0.002))


def build(spec, model, at=(0, 0), turn=0.0):
    with bpy.data.libraries.load(model) as (there, here):
        here.objects = list(there.objects)
    root = bpy.data.objects.new(spec["name"], None)
    bpy.context.scene.collection.objects.link(root)
    for thing in here.objects:
        bpy.context.scene.collection.objects.link(thing)
    skin = next(o for o in here.objects if o.name.split(".")[0] == "body")
    rig = skin.parent
    rig.parent = root
    parts = [o for o in here.objects if o.type == "MESH"]
    for part in parts:
        for step in part.modifiers:
            if step.type == "SUBSURF":
                step.levels = step.render_levels = 1
    _color(parts, spec.get("colors", {}))  # a rigged character keeps its own
    tall = rig.data.bones["head"].tail_local.z
    root.location, root.rotation_euler.z = (*at, 0), math.radians(turn)
    # A typical man comes to TALL, and everyone else is as much shorter or taller as they are.
    root.scale = (TALL / 1.78 * spec.get("height", 1.0),) * 3
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    base = {}
    for s, sign in (("l", 1), ("r", -1)):
        upper, lower = (rig.data.bones[f"{name}_{s}"] for name in DOWN)
        turns = []
        for bone, down in zip((upper, lower), DOWN.values(), strict=True):
            along = (bone.tail_local - bone.head_local).normalized()
            turns.append(along.rotation_difference(Vector((down.x * sign, down.y, down.z)).normalized()))
        base[upper.name] = turns[0]
        base[lower.name] = turns[1]  # in the person's own space; show() takes the upper arm's turn back out
        # Half of what the arm comes down by is the shoulder's, as it is on a real body.
        base[f"clavicle_{s}"] = Quaternion((0, 1, 0), math.radians(7 * sign))
        for finger, bend in CURL.items() if f"index_01_{s}" in rig.data.bones else ():
            for joint in (1, 2, 3):
                name = f"{finger}_0{joint}_{s}"
                # Around the knuckles' line, worked out from the hand itself.
                knuckles = rig.data.bones[f"index_01_{s}"].head_local - rig.data.bones[f"pinky_01_{s}"].head_local
                base[name] = Quaternion(knuckles.normalized(), math.radians(bend * -sign))
    # Both feet planted under the hips, a little closer than the model stands them.
    feet = moves.hold_feet(
        rig, root, {s: (f"calf_{s}", f"foot_{s}", 0.115 * sign) for s, sign in (("l", 1), ("r", -1))}
    )
    fingers = {name: turn for name, turn in base.items() if name.split("_")[0] in CURL}
    moved = {"pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"}
    moved |= {
        f"{part}_{s}"
        for s in "lr"
        for part in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")
    }
    moved &= set(rig.data.bones.keys())
    body = moves.Body(
        root,
        rig,
        {name: name for name in moved},
        "pelvis",
        {s: (feet[s], f"foot_{s}", f"thigh_{s}") for s in "lr"},
        fingers,
    )
    eyes = next((o for o in parts if o.name.split(".")[0] == "eyes"), None)
    bpy.context.view_layer.update()
    if eyes and "glasses" in spec.get("extras", []):
        _glasses(root, rig, eyes)
    return Person(root, rig, skin, feet, base, tall * root.scale.x, body)
