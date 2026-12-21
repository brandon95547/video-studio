"""Saves a light copy of a character's model for the app to show in 3D: FOLDER/view.glb.

    blender -b --factory-startup --python web_model.py -- FOLDER

Reads FOLDER/character.blend (a rigged character) or FOLDER/figure.glb (one made from a picture). The copy stands
on the ground, centered, facing the viewer, as the character stands at rest. Its pictures are JPEG, at most 1024
pixels, but for a scanned head's own: that one picture holds a whole head and chest, and the face needs every pixel.
It has no skeleton or face shapes: the app only turns it, the drawing is Blender's.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from videostudio.blender.figures import load  # noqa: E402

LARGEST = 1024
SCANNED = "scan"  # the head scan_body.py puts on a body: its picture is kept as it is


def _rigged(file):
    """A rigged character as it stands, with its pose and hidden parts made part of each shape."""
    bpy.ops.wm.open_mainfile(filepath=str(file))
    for thing in bpy.data.objects:
        for step in getattr(thing, "modifiers", []):
            if step.type == "SUBSURF":
                step.levels = 0  # a web copy needs no smoothing; the drawing does that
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


def _pictures_of(thing):
    """The pictures a shape's own looks draw with; none for no shape."""
    looks = thing.data.materials if thing and thing.type == "MESH" else []
    return {
        node.image
        for look in looks
        if look and look.use_nodes
        for node in look.node_tree.nodes
        if node.type == "TEX_IMAGE" and node.image
    }


def main(folder):
    if (folder / "character.blend").is_file():
        _rigged(folder / "character.blend")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        load(folder / "figure.glb")
    scanned = _pictures_of(bpy.data.objects.get(SCANNED))
    for picture in bpy.data.images:
        if picture not in scanned and max(picture.size) > LARGEST:
            shrink = LARGEST / max(picture.size)
            picture.scale(round(picture.size[0] * shrink), round(picture.size[1] * shrink))
    bpy.ops.export_scene.gltf(
        filepath=str(folder / "view.glb"),
        use_selection=False,
        export_apply=True,
        export_skins=False,
        export_morph=False,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_image_format="JPEG",
        export_jpeg_quality=85,
    )
    print("studio: web model", folder, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]))
