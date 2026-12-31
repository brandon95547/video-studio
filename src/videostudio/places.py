"""Runs inside Blender, before render.py: notes where each character ended up in a still, next to its picture.

It is kept out of blender/, since a change there means every video is drawn again (drawing.fingerprint).
"""

import json
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def _seen(scene, point):
    """A point of the scene in the picture: 0 to 1 from the left and from the top."""
    across, up, _ = world_to_camera_view(scene, scene.camera, point)
    return across, 1 - up


def _box(scene, root):
    now = bpy.context.evaluated_depsgraph_get()
    meshes = [part.evaluated_get(now) for part in root.children_recursive if part.type == "MESH"]
    points = [_seen(scene, part.matrix_world @ Vector(corner)) for part in meshes for corner in part.bound_box]
    across, down = zip(*points, strict=True)
    sides = zip(("left", "top", "right", "bottom"), (min(across), min(down), max(across), max(down)), strict=True)
    return {side: round(value, 4) for side, value in sides}


def places(scene):
    # Each character hangs from an empty of its own, and they are built in the order of the cast.
    cast = [thing for thing in scene.collection.objects if thing.type == "EMPTY" and not thing.parent]
    start, end = (_seen(scene, Vector((x, 0, 1)))[0] for x in (0, 1))
    return {"cast": [_box(scene, root) for root in cast], "meter": round(end - start, 4)}


@bpy.app.handlers.persistent  # render.py clears the scene before each shot
def note(scene, *_):
    Path(scene.render.filepath).with_suffix(".json").write_text(json.dumps(places(scene)))


bpy.app.handlers.render_post.append(note)
