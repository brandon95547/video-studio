"""Puts a scanned head on a lifelike body: the scan's open back is closed, and it moves with the skeleton.

    blender -b --factory-startup --python scan_body.py -- HEAD.usdz BODY.blend OUT.blend

BODY.blend is a person made by make_person.py. Its own head and face go; the scan stands where they were.
"""

import sys

import bmesh
import bpy
from mathutils import Vector

HOOD = 1.5  # the scan's top half is this much wider than the body's head: a hood sits around it
LIFT = 0.03  # and its top this far above the crown
DARK = (0.018, 0.018, 0.02, 1)  # the hood's hidden back, and the clothes, in a dark hoodie's black


def _material(name, color, rough=0.9):
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = rough
    return made


def _scan(file):
    """The scan, upright and at its real size, with every hole closed by a patch that bulges like cloth."""
    before = set(bpy.data.objects)
    bpy.ops.wm.usd_import(filepath=file)
    made = [o for o in bpy.data.objects if o not in before]
    scan = next(o for o in made if o.type == "MESH")
    upright = scan.matrix_world.copy()  # the file's own parent turns it upright: that turn is kept
    scan.parent = None
    scan.matrix_world = upright
    for o in made:
        if o != scan:
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = scan
    scan.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    scan.data.materials.append(_material("hood", DARK))
    mesh = bmesh.new()
    mesh.from_mesh(scan.data)
    before = set(mesh.faces)
    bmesh.ops.holes_fill(mesh, edges=[e for e in mesh.edges if e.is_boundary], sides=0)
    patch = bmesh.ops.triangulate(mesh, faces=[f for f in mesh.faces if f not in before])["faces"]
    for face in patch:
        face.material_index = len(scan.data.materials) - 1
    inside = [
        v for v in {v for f in patch for v in f.verts} if not v.is_boundary and all(f in patch for f in v.link_faces)
    ]
    for _ in range(30):
        bmesh.ops.smooth_vert(mesh, verts=inside, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    mesh.to_mesh(scan.data)
    mesh.free()
    bpy.ops.object.shade_smooth()
    return scan


def main(head, body_file, out):
    bpy.ops.wm.open_mainfile(filepath=body_file)
    skeleton, body = bpy.data.objects["skeleton"], bpy.data.objects["body"]
    for part in ("hair", "eyebrows", "eyelashes", "eyes", "teeth", "tongue"):
        if part in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[part])
    # Measured as the body is drawn: posed, with nothing added or hidden.
    bones = {b.name: skeleton.matrix_world @ b.head for b in skeleton.pose.bones}
    others = [m for m in body.modifiers if m.type != "ARMATURE"]
    for step in others:
        step.show_viewport = False
    posed = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    world = [body.matrix_world @ v.co for v in posed.vertices]
    for step in others:
        step.show_viewport = True
    head_points = [p for p in world if p.z > bones["head"].z]
    wide = max(p.x for p in head_points) - min(p.x for p in head_points)
    front, crown = min(p.y for p in head_points), max(p.z for p in head_points)
    # The body ends at the neck: the scan has its own chin and throat.
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for vertex, point in zip(body.data.vertices, world, strict=True):
        vertex.select = point.z > bones["neck_01"].z
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="VERT")
    bpy.ops.object.mode_set(mode="OBJECT")

    scan = _scan(head)
    points = [v.co for v in scan.data.vertices]
    low, high = min(p.z for p in points), max(p.z for p in points)
    upper = [p for p in points if p.z > (low + high) / 2]
    middle = (max(p.x for p in upper) + min(p.x for p in upper)) / 2
    scale = HOOD * wide / (max(p.x for p in upper) - min(p.x for p in upper))
    face = min(p.y for p in upper)
    at = Vector((bones["head"].x, front - 0.01, crown + LIFT))
    for vertex in scan.data.vertices:
        co = vertex.co
        vertex.co = at + Vector((co.x - middle, co.y - face, co.z - high)) * scale
    # The head follows the head bone; below the chin it shares the neck's and the chest's turn.
    chin = bones["head"].z
    groups = {name: scan.vertex_groups.new(name=name) for name in ("head", "neck_01", "spine_03")}
    for vertex in scan.data.vertices:
        share = max(0.0, min(1.0, (vertex.co.z - (chin - 0.06)) / 0.08))
        groups["head"].add([vertex.index], share, "REPLACE")
        groups["neck_01"].add([vertex.index], (1 - share) / 2, "REPLACE")
        groups["spine_03"].add([vertex.index], (1 - share) / 2, "REPLACE")
    scan.name, scan.parent = "scan", skeleton
    scan.modifiers.new("skeleton", "ARMATURE").object = skeleton

    clothes = _material("hoodie", DARK, 0.85)
    outfit = bpy.data.objects["outfit"]
    for slot in range(len(outfit.data.materials)):
        outfit.data.materials[slot] = clothes
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :][:3])
