"""A character made from a picture: one painted figure, with no skeleton or face of its own.

It stands where the shot puts it, breathes and sways as a whole, and dances with its hips' swing.
"""

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from . import figure_rig
from .person import TALL

WAVE = (60, 80)  # how far each part of its arm lifts: out past a big head, not into it


def load(path):
    """Brings in a figure's shape, its feet at the origin and its middle above it. Returns its meshes."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    parts = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for extra in (o for o in bpy.data.objects if o not in before and o.type != "MESH"):
        for part in parts:
            if part.parent == extra:
                part.parent = None
                part.matrix_world = extra.matrix_world @ part.matrix_parent_inverse @ part.matrix_basis
        bpy.data.objects.remove(extra)
    for part in parts:  # Stable Fast 3D's figures face +Y; the studio's characters face -Y
        part.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ part.matrix_world
    bpy.context.view_layer.update()
    corners = [part.matrix_world @ Vector(c) for part in parts for c in part.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    middle = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    for part in parts:
        part.matrix_world.translation -= middle
    return parts, high - low


def _cuts(path):
    """Where the figure's arms were cut free of its body when it was made. An older figure has no such file."""
    cuts = Path(path).with_name("arms.json")
    return json.loads(cuts.read_text()) if cuts.is_file() else {}


@dataclass
class Figure:
    root: object
    pivot: object  # what sways: at the feet, so the figure leans from the floor
    tall: float
    skeleton: object = None  # when one is fitted inside it, it plays the built-in moves
    body: object = None
    wave: tuple = (0, 0)  # how far each part of the arm lifts, once it has a skeleton to lift
    faces: list = field(default_factory=list)

    @property
    def top(self):
        return self.root.location.z + self.tall

    def show(self, frame, turns, face):
        """Turns its bones, or without any, leans the whole figure as its hips and chest would turn."""
        if self.skeleton:
            for name, turn in turns.items():
                bone = self.skeleton.pose.bones[name]
                rest = bone.bone.matrix_local.to_3x3()
                bone.rotation_quaternion = (rest.inverted() @ turn.to_matrix() @ rest).to_quaternion()
                bone.keyframe_insert("rotation_quaternion", frame=frame)
            return
        hips, chest = turns.get("hips"), turns.get("chest")
        lean = [0.0, 0.0, 0.0]
        for turn, share in ((hips, 0.8), (chest, 0.35)):
            if turn:
                lean = [a + share * b for a, b in zip(lean, turn, strict=True)]
        self.pivot.rotation_euler = (0.5 * lean[0], 0.6 * lean[1], 0.6 * lean[2])  # turns are in its own space
        breath = math.degrees(chest[0]) if chest else 0.0
        self.pivot.scale = (1.0, 1.0, 1.0 + 0.004 * breath)
        self.pivot.keyframe_insert("rotation_euler", frame=frame)
        self.pivot.keyframe_insert("scale", frame=frame)

    def face(self, frame, face):
        """It has no face that moves."""

    def finish(self, frames):
        """Nothing follows it."""


def build(spec, at=(0, 0), turn=0.0):
    name = spec.get("name", "figure")
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (at[0], at[1], 0)
    root.rotation_euler.z = math.radians(turn)
    pivot = bpy.data.objects.new(f"{name}-pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.parent = root
    parts, size = load(spec["figurePath"])
    tall = TALL * spec.get("height", 1.0)
    for part in parts:
        part.name = "figure"
        part.parent = pivot
        part.matrix_parent_inverse.identity()
    for part in parts:
        part.location *= tall / size.z
        part.scale *= tall / size.z
    if not spec.get("skeleton"):
        return Figure(root, pivot, tall)
    skeleton, body, _ = figure_rig.fit(root, parts, tall, _cuts(spec["figurePath"]))
    return Figure(root, pivot, tall, skeleton, body, WAVE)
