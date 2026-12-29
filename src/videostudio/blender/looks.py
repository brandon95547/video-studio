"""Gives everything already built the look of an art style: its light and its proportions.

The rest of a style, such as ink lines and brush strokes, is laid on the finished frames by
paint.py. For that, each part is also drawn in a plain color of its own, to a second picture.
"""

import bpy

from . import shapes

# Parts that read as one shape, so no line is drawn between them.
GROUPS = {name: "hair" for name in ("tuft", "curl", "bun", "back", "lock", "spike")}
GROUPS |= {"iris": "eye", "pupil": "eye", "glint": "eye", "lash": "eye", "eyeLeft": "eye", "eyeRight": "eye"}
GROUPS |= {"upperArm": "arm", "lowerArm": "arm", "leg": "hips", "inner": "ear", "nose": "head", "lid": "head"}
GROUPS |= {"lidLeft": "head", "lidRight": "head", "neck": "head"}
FACE = ("eye", "mouth")
PARTS_SAMPLES = 8  # the parts' plain colors need no more
LIGHT = (-0.55, -0.6, 0.58)


def proportions(spec, style):
    """A character's file with the style's own proportions worked in."""
    body = style.get("body", {})
    return spec | {part: spec.get(part, 1.0) * much for part, much in body.items()}


def _name(thing):
    return thing.name.split(".")[0]


def _toon(made, color, style, painted=None):
    """Light in clean steps, as ink and flat paint show it. A painted picture takes the place of the one color."""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    nodes.clear()
    out, glow, mix = (nodes.new(f"ShaderNode{n}") for n in ("OutputMaterial", "Emission", "MixRGB"))
    links.new(glow.outputs[0], out.inputs["Surface"])
    links.new(mix.outputs[0], glow.inputs["Color"])
    mix.inputs["Color2"].default_value = color
    shade = shapes.linear(style.get("shade", "#8f86b0"))
    mix.inputs["Color1"].default_value = (*(c * s for c, s in zip(color[:3], shade[:3], strict=True)), 1.0)
    if painted:
        picture, dim = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeMixRGB")
        picture.image, dim.blend_type = painted, "MULTIPLY"
        dim.inputs["Fac"].default_value, dim.inputs["Color2"].default_value = 1.0, shade
        links.new(picture.outputs["Color"], dim.inputs["Color1"])
        links.new(dim.outputs[0], mix.inputs["Color1"])
        links.new(picture.outputs["Color"], mix.inputs["Color2"])
    if style["shading"] == "flat":
        mix.inputs["Fac"].default_value = 1.0
        return
    # One light from the upper left, worked out from the surface alone: the steps stay clean
    # and the same in a bright room and on a dark stage.
    facing, aim, half, ramp = (nodes.new(f"ShaderNode{n}") for n in ("NewGeometry", "VectorMath", "Math", "ValToRGB"))
    aim.operation, aim.inputs[1].default_value = "DOT_PRODUCT", LIGHT
    half.operation = "MULTIPLY_ADD"
    half.inputs[1].default_value = half.inputs[2].default_value = 0.5
    links.new(facing.outputs["Normal"], aim.inputs[0])
    links.new(aim.outputs["Value"], half.inputs[0])
    links.new(half.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    steps = style.get("steps", [0.42])
    first, last = ramp.color_ramp.elements
    first.position, first.color, last.position = 0.0, (0, 0, 0, 1), 1.0
    for number, at in enumerate(steps, 1):
        level = number / len(steps)
        for position, value in ((at - 0.02, (number - 1) / len(steps)), (at + 0.02, level)):
            ramp.color_ramp.elements.new(position).color = (value, value, value, 1)


def _painted(shader):
    """The picture that colors a shape, where one does so directly."""
    links = shader.inputs["Base Color"].links
    return getattr(links[0].from_node, "image", None) if links else None


def _part_colors(parts):
    """A color for each part, far enough apart to find the edges between them.

    The strongest blue is kept for eyes and mouths, so that paint can go on more finely there.
    """
    seen = {}
    for part in parts:
        name, owner, root = _name(part), part.parent.name if part.parent else "", part
        while root.parent:
            root = root.parent
        if name in ("backdrop", "shadow"):
            part.color = (0, 0, 0, 1)
            continue
        group = GROUPS.get(name, name)
        key = (root.name, group, owner.split("-")[0][-2:] if group == "arm" else "")
        number = seen.setdefault(key, len(seen) + 1) * 89 % 144
        red, green, blue = number % 6 / 5, number // 6 % 6 / 5, number // 36 / 5
        part.color = (red, green, 1.0 if group in FACE else blue, 1)


def _also_draw_parts(folder):
    """Writes the parts' own colors beside each frame, as parts0001.png.

    They are a layer of their own: asked for in the picture's own layer, they leave gaps in it between the small
    triangles of a figure made from a picture (Blender 4.5, on this Mac's graphics).
    """
    layer = bpy.context.scene.view_layers.new("parts")
    layer.samples = PARTS_SAMPLES
    aov = layer.aovs.add()
    aov.name, aov.type = "parts", "COLOR"
    for made in bpy.data.materials:
        nodes = made.node_tree.nodes
        about, out = nodes.new("ShaderNodeObjectInfo"), nodes.new("ShaderNodeOutputAOV")
        out.aov_name = "parts"
        made.node_tree.links.new(about.outputs["Color"], out.inputs["Color"])
    now = bpy.context.scene
    now.use_nodes = True
    nodes, links = now.node_tree.nodes, now.node_tree.links
    nodes.clear()
    drawn, lines, whole, file = (
        nodes.new(f"CompositorNode{n}") for n in ("RLayers", "RLayers", "Composite", "OutputFile")
    )
    lines.layer = layer.name
    links.new(drawn.outputs["Image"], whole.inputs["Image"])
    file.base_path, file.file_slots[0].path = folder, "parts"
    file.format.file_format, file.format.color_mode = "PNG", "RGB"
    file.format.color_management = "OVERRIDE"
    file.format.view_settings.view_transform = "Raw"
    links.new(lines.outputs["parts"], file.inputs[0])


def _drawn_details():
    """What a drawing shows and soft light doesn't need: a line of lashes, and a shadow underfoot."""
    parts = [p for p in bpy.context.scene.objects if p.type == "MESH"]
    floor = next(p for p in parts if _name(p) == "backdrop").active_material.node_tree.nodes["Principled BSDF"]
    dark = [0.72 * c for c in floor.inputs["Base Color"].default_value[:3]]
    shade = shapes.material("#" + "".join(f"{round(255 * c):02x}" for c in shapes.display(dark)), 0.9)
    for lid in (p for p in parts if _name(p) in ("lidLeft", "lidRight")):
        # On the lid's edge: above an open eye, and the curve of a closed one.
        lash = shapes.ring("lash", 1.0, 0.07, part=0.3)
        shapes.add("lash", lash, shapes.material("#1d141b", 0.9), lid, turn=(0, 0, -144))
    for root in {p.parent for p in parts if _name(p) == "shoe"}:
        shapes.add("shadow", shapes.ball(), shade, root, (0.04, 0, 0.0), (0.46, 0.34, 0.006))


def apply(style, folder):
    if style["shading"] != "soft":
        _drawn_details()
    parts = [p for p in bpy.context.scene.objects if p.type == "MESH"]
    if style["shading"] != "soft":
        for part in parts:
            name = _name(part)
            for slot in part.material_slots:
                old = slot.material
                shader = old.node_tree.nodes.get("Principled BSDF")
                if name == "figure" and shader and _painted(shader):
                    _toon(old, (1, 1, 1, 1), style, _painted(shader))  # in its own painted colors
                    continue
                if not shader or shader.inputs["Base Color"].is_linked:
                    continue  # a rigged character keeps its own skin and clothes; ink and paint still go over
                color = tuple(shader.inputs["Base Color"].default_value)
                if name == "nose":  # no line goes around it, so its color has to show it
                    color = (*(c * 0.82 for c in color[:3]), 1.0)
                flat = name in ("backdrop", "shadow", "glint")
                key = f"look-{[round(c, 4) for c in color]}-{flat}"
                if key not in bpy.data.materials:
                    made = bpy.data.materials.new(key)
                    made.use_nodes = True
                    _toon(made, color, style | ({"shading": "flat"} if flat else {}))
                slot.material = bpy.data.materials[key]
        bpy.context.scene.view_settings.view_transform = "Standard"
        bpy.context.scene.view_settings.look = "None"
    if folder:
        _part_colors(parts)
        _also_draw_parts(folder)
