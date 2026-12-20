"""Building blocks shared by characters and scenes: colors, simple solids, lights."""

import math

import bmesh
import bpy


def linear(hex_color):
    """A web color as the linear light values Blender works in."""
    return (*undisplay(int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)), 1.0)


def display(light):
    """Linear light as the 0 to 1 values a screen is sent."""
    return tuple(c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in light[:3])


def undisplay(shown):
    return tuple(p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in shown)


def material(color, rough=0.5, glow=0.0):
    name = f"{color}-{rough}-{glow}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = linear(color)
    shader.inputs["Roughness"].default_value = rough
    if glow:
        shader.inputs["Emission Color"].default_value = linear(color)
        shader.inputs["Emission Strength"].default_value = glow
    return made


def add(name, mesh, look, parent=None, at=(0, 0, 0), size=(1, 1, 1), turn=(0, 0, 0), smooth=True):
    made = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(made)
    made.parent = parent
    made.location, made.scale = at, size
    made.rotation_euler = [math.radians(a) for a in turn]
    mesh.materials.append(look)
    for face in mesh.polygons:
        face.use_smooth = smooth
    return made


def _mesh(name, make):
    shape = bmesh.new()
    make(shape)
    mesh = bpy.data.meshes.new(name)
    shape.to_mesh(mesh)
    shape.free()
    return mesh


def ball(name="ball", keep=None):
    """A sphere of radius 1. keep(co) leaves only part of it, for eyelids and hair."""

    def make(shape):
        bmesh.ops.create_uvsphere(shape, u_segments=48, v_segments=32, radius=1)
        if keep:
            gone = [f for f in shape.faces if not keep(f.calc_center_median())]
            bmesh.ops.delete(shape, geom=gone, context="FACES")

    return _mesh(name, make)


def box(name="box", bevel=0.06):
    def make(shape):
        bmesh.ops.create_cube(shape, size=1)
        if bevel:
            bmesh.ops.bevel(shape, geom=shape.edges[:], offset=bevel, segments=4, profile=0.5, affect="EDGES")

    return _mesh(name, make)


def cylinder(name="cylinder"):
    def make(shape):
        bmesh.ops.create_cone(shape, cap_ends=True, segments=48, radius1=1, radius2=1, depth=1)
        rims = [e for e in shape.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(shape, geom=rims, offset=0.04, segments=3, profile=0.5, affect="EDGES")

    return _mesh(name, make)


def cone(name="cone"):
    def make(shape):
        bmesh.ops.create_cone(shape, cap_ends=True, segments=40, radius1=1, radius2=0.12, depth=1)

    return _mesh(name, make)


def ring(name, radius, thick, part=1.0):
    """A ring lying flat, or the part of one that starts at +X."""
    around, across = 64, 12
    points, faces = [], []
    for i in range(around + (part < 1)):
        a = 2 * math.pi * part * i / around
        for j in range(across):
            b = 2 * math.pi * j / across
            out = radius + thick * math.cos(b)
            points.append((out * math.cos(a), out * math.sin(a), thick * math.sin(b)))
            if i == around:
                continue
            n, m = i + 1 if part < 1 else (i + 1) % around, (j + 1) % across
            faces.append((i * across + j, n * across + j, n * across + m, i * across + m))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    return mesh


def limb(name, start, end, radius):
    """A rounded limb between two points, in its parent's space."""
    along = end - start

    def make(shape):
        bmesh.ops.create_uvsphere(shape, u_segments=24, v_segments=16, radius=radius)
        for vert in shape.verts:
            if vert.co.z > 1e-6:
                vert.co.z += along.length
        turn = along.to_track_quat("Z", "Y").to_matrix()
        bmesh.ops.transform(shape, matrix=turn.to_4x4(), verts=shape.verts)
        bmesh.ops.translate(shape, vec=start, verts=shape.verts)

    return _mesh(name, make)


def area_light(name, at, aim, power, size, color="#ffffff"):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = power, size, linear(color)[:3]
    made = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(made)
    made.location = at
    made.rotation_euler = (aim - made.location).to_track_quat("-Z", "Y").to_euler()
    return made
