"""Measures a character's figure and draws it from eight sides, for the app to turn.

    blender -b --python figure_look.py -- FOLDER

Reads FOLDER/character.blend (a rigged character) or FOLDER/figure.glb (one made from a picture); writes
FOLDER/turn-0.webp to turn-7.webp, 480 pixels square on a clear background.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from videostudio.blender.figures import load  # noqa: E402

SIDES = 8


def _rigged(file):
    """A rigged character as it stands, and its size: it stands on the ground, centered."""
    bpy.ops.wm.open_mainfile(filepath=str(file))
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for thing in bpy.data.objects:
        if thing.type == "MESH":
            shape = thing.evaluated_get(graph)
            points += [shape.matrix_world @ Vector(corner) for corner in shape.bound_box]
    low = Vector([min(p[k] for p in points) for k in range(3)])
    high = Vector([max(p[k] for p in points) for k in range(3)])
    for thing in bpy.data.objects:
        if not thing.parent:
            thing.location -= Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    return high - low


def main(folder):
    if (folder / "character.blend").is_file():
        size = _rigged(folder / "character.blend")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _, size = load(folder / "figure.glb")
    now = bpy.context.scene
    now.render.engine = "BLENDER_EEVEE_NEXT"
    now.render.resolution_x = now.render.resolution_y = 480
    now.render.film_transparent = True
    now.render.image_settings.file_format = "WEBP"
    now.render.image_settings.color_mode = "RGBA"
    now.render.image_settings.quality = 80
    now.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("room")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.75, 0.78, 1)
    now.world = world
    for name, power, angle in (("key", 3.0, (50, 0, 35)), ("fill", 1.0, (60, 0, -120))):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy = power
        sun.rotation_euler = [math.radians(a) for a in angle]
        now.collection.objects.link(sun)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens = 85
    now.collection.objects.link(camera)
    now.camera = camera
    middle, reach = Vector((0, 0, size.z / 2)), max(size) * 2.7
    for side in range(SIDES):
        around = math.radians(360 * side / SIDES)
        camera.location = middle + Vector((math.sin(around), -math.cos(around), 0.18)) * reach
        camera.rotation_euler = (middle - camera.location).to_track_quat("-Z", "Y").to_euler()
        now.render.filepath = str(folder / f"turn-{side}.webp")
        bpy.ops.render.render(write_still=True)
    print("studio: turnaround", folder, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]))
