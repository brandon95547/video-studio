"""Builds a scene from its file in library/scenes: backdrop, lights, props and the camera."""

import math

import bpy
from mathutils import Vector

from .. import performance as perf
from . import shapes

FRAMINGS = {  # what the camera fits in: (center height, height, width), in meters
    "wide": (1.12, 2.75, 2.2),
    "medium": (1.5, 1.75, 1.95),
    "close": (1.76, 1.2, 1.2),
}
PEOPLE_TALL = 2.1
PEOPLE_FRAMINGS = {  # a person's head is smaller, so the camera comes closer
    "wide": (1.08, 2.5, 1.6),
    "medium": (1.62, 1.25, 0.8),
    "close": (1.9, 0.68, 0.4),
}
LENS, SENSOR = 60, 24


def _backdrop(color):
    """A floor that curves up into the wall behind it, so no corner shows."""
    profile = [(-12, 0), (3, 0)]
    profile += [(3 + 2.5 * math.sin(a), 2.5 - 2.5 * math.cos(a)) for a in [math.pi / 2 * i / 16 for i in range(1, 17)]]
    profile.append((5.5, 14))
    points = [(x, y, z) for y, z in profile for x in (-20, 20)]
    faces = [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(profile) - 1)]
    mesh = bpy.data.meshes.new("backdrop")
    mesh.from_pydata(points, [], faces)
    shapes.add("backdrop", mesh, shapes.material(color, 0.9))


def _bars(prop, sound, frames, fps):
    """Eight bars that rise with the sound, bass on the left to treble on the right."""
    x, y, z = prop["at"]
    width, tall = prop["width"], prop["height"]
    for i, band in enumerate(perf.BANDS):
        look = shapes.material(prop["color"], 0.4, prop.get("glow", 0.0))
        across = x + (i - 3.5) * width / 8
        bar = shapes.add(band, shapes.box(), look, at=(across, y, z), size=(width / 8 * 0.7, 0.15, 0.1))
        for frame in frames:
            level = perf.sample(sound, band, (frame - 1) / fps) if sound else 0.0
            bar.scale.z = 0.12 + tall * level
            bar.location.z = z + bar.scale.z / 2
            bar.keyframe_insert("scale", index=2, frame=frame)
            bar.keyframe_insert("location", index=2, frame=frame)


def build(spec, sound, frames, fps, style):
    _backdrop(spec["backdrop"])
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    fill = world.node_tree.nodes["Background"]
    fill.inputs["Color"].default_value = shapes.linear(spec["ambient"]["color"])
    fill.inputs["Strength"].default_value = spec["ambient"]["strength"] * style.get("ambient", 1.0)
    for light in spec["lights"]:
        at, color = light["at"], light.get("color", "#ffffff")
        shapes.area_light(
            light["name"], at, Vector((0, 0, 1.3)), light["power"] * style.get("light", 1.0), light["size"], color
        )
    solids = {"box": shapes.box, "ball": shapes.ball, "cylinder": shapes.cylinder}
    for prop in spec.get("props", []):
        if prop["shape"] == "bars":
            _bars(prop, sound, frames, fps)
        else:
            look = shapes.material(prop["color"], prop.get("rough", 0.5), prop.get("glow", 0.0))
            shapes.add(prop["shape"], solids[prop["shape"]](), look, at=prop["at"], size=prop["size"])


def camera(framing, move, aspect, frames, middle=0.0, spread=0.0, top=0.0, style=None, people=False):
    """Frames the cast: the middle of where they stand, the width they spread over, and their top.

    With people, everyone in it is built like a person, so the camera can come closer.
    """
    style = style or {}
    height, tall, wide = (PEOPLE_FRAMINGS if people else FRAMINGS)[framing]
    if people and framing != "wide":
        height += top - PEOPLE_TALL  # the face stays in its place, however tall they are
    over = max(0.0, top + 0.12 - (height + tall / 2))  # tall ears and hats
    height, tall = height + over / 2, tall + over
    lens = bpy.data.cameras.new("camera")
    lens.sensor_fit, lens.sensor_height, lens.lens = "VERTICAL", SENSOR, LENS
    made = bpy.data.objects.new("camera", lens)
    bpy.context.scene.collection.objects.link(made)
    bpy.context.scene.camera = made
    target = Vector((middle, 0, height))
    distance = max(tall, (wide + spread) / aspect) / 2 / (SENSOR / 2 / LENS)
    if style.get("blur"):
        lens.dof.use_dof, lens.dof.focus_distance, lens.dof.aperture_fstop = (
            True,
            distance - 0.12,
            style["blur"],
        )  # on the face
    for frame in range(1, frames + 1):
        done = (frame - 1) / max(1, frames - 1)
        done = done * done * (3 - 2 * done)
        away = distance * (1.14 - 0.14 * done if move == "push-in" else 1)
        angle = math.radians(-14 + 28 * done) if move == "orbit" else 0.0
        made.location = target + Vector((math.sin(angle) * away, -math.cos(angle) * away, 0.04 * away))
        made.rotation_euler = (target - made.location).to_track_quat("-Z", "Y").to_euler()
        made.keyframe_insert("location", frame=frame)
        made.keyframe_insert("rotation_euler", frame=frame)
