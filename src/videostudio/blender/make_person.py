"""Runs inside Blender with the MPFB add-on: makes people and saves each to a file of its own.

Blender -b --python-exit-code 1 --python make_person.py -- job.json
"""

import json
import sys
from pathlib import Path

import addon_utils
import bpy

addon_utils.enable("bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.faceservice import FaceService  # noqa: E402
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402

PLAIN = ("casualsuit01", "casualsuit02", "casualsuit06")  # clothes with a logo in their picture
WAIST = 0.62  # of a person's height: clothes reaching above it are a top


def _pieces(mesh):
    """Which loose piece each corner of a mesh belongs to."""
    lead = list(range(len(mesh.vertices)))

    def find(a):
        while lead[a] != a:
            lead[a] = lead[lead[a]]
            a = lead[a]
        return a

    for edge in mesh.edges:
        a, b = (find(v) for v in edge.vertices)
        lead[a] = b
    return [find(v) for v in range(len(lead))]


def _tinted(made, plain=False, keep=0.0):
    """Rewires a material so a node named "tint" gives its color and its picture only the light and dark.

    plain: leaves the picture out, and keeps only the folds. keep: how much of the picture's own
    color stays.
    """
    nodes, links = made.node_tree.nodes, made.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    picture, folds = nodes.get("diffuseTexture"), nodes.get("aomapTexture")
    tint = nodes.new("ShaderNodeRGB")
    tint.name = "tint"
    color = tint.outputs[0]

    def times(a, b, kind="MULTIPLY", share=1.0):
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type, mix.inputs["Fac"].default_value = kind, share
        links.new(a, mix.inputs["Color1"])
        links.new(b, mix.inputs["Color2"])
        return mix.outputs[0]

    if not plain:
        gray, level = nodes.new("ShaderNodeRGBToBW"), nodes.new("ShaderNodeMath")
        pixels = picture.image.pixels[:]
        seen = range(0, len(pixels), 4 * 97)
        solid = [i for i in seen if pixels[i + 3] > 0.5]
        light = [((0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]) ** 2.2) for i in solid]
        level.operation = "DIVIDE"
        level.inputs[1].default_value = max(0.02, sum(light) / len(light))
        links.new(picture.outputs["Color"], gray.inputs[0])
        links.new(gray.outputs[0], level.inputs[0])
        soft = nodes.new("ShaderNodeMath")  # evens out highlights that were painted on
        soft.operation, soft.use_clamp, soft.inputs[1].default_value = "POWER", False, 0.7
        links.new(level.outputs[0], soft.inputs[0])
        level = soft
        color = times(color, level.outputs[0])
        if keep:
            color = times(color, picture.outputs["Color"], "MIX", keep)
    if folds:
        color = times(color, folds.outputs["Color"])
    links.new(color, shader.inputs["Base Color"])
    return shader


def _woven(made, shader, size, depth):
    """The fine grain of cloth, over whatever folds the material has."""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    where, grain, bump = (nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "TexNoise", "Bump"))
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = size, 4.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = depth, 0.002
    links.new(where.outputs["UV"], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    below = shader.inputs["Normal"].links
    if below:
        links.new(below[0].from_socket, bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Roughness"].default_value = 0.85
    shader.inputs["Sheen Weight"].default_value = 0.15


def _clothes(made, height, plain):
    """Splits an outfit into a top and a bottom, each with a color of its own.

    The largest piece above the waist is the top. A shirt and tie under a jacket keep their own colors.
    """
    mesh = made.data
    pieces, tops, sizes = _pieces(mesh), {}, {}
    for vert, piece in zip(mesh.vertices, pieces, strict=True):
        tops[piece] = max(tops.get(piece, 0.0), vert.co.z)
        sizes[piece] = sizes.get(piece, 0) + 1
    top = max((p for p in tops if tops[p] > WAIST * height), key=sizes.get)
    first = mesh.materials[0]
    for name in ("top", "bottom", "own"):
        look = first if name == "top" else first.copy()
        look.name = name
        if name != "top":
            mesh.materials.append(look)
    for face in mesh.polygons:
        piece = pieces[face.vertices[0]]
        face.material_index = 0 if piece == top else 2 if tops[piece] > WAIST * height else 1
    for look, bare in zip(mesh.materials[:2], (plain, False), strict=True):
        _woven(look, _tinted(look, bare), 420, 0.22)


def _skin(made):
    """Puts a tint over the skin's picture, and gives it a little more of the light that passes through."""
    made.name = "skin"
    group = next(n for n in made.node_tree.nodes if n.type == "GROUP")
    group.inputs["Roughness"].default_value = 0.55
    group.inputs["Clearcoat"].default_value = 0.0  # a glossy coat sparkles on the nose
    group.inputs["SSS strength"].default_value = 0.25
    nodes, links = group.node_tree.nodes, group.node_tree.links
    picture = nodes["DiffuseTexture"]
    tint = nodes.new("ShaderNodeMixRGB")
    tint.name, tint.blend_type, tint.inputs["Fac"].default_value = "tint", "MULTIPLY", 1.0
    tint.inputs["Color2"].default_value = (1, 1, 1, 1)
    went = [link.to_socket for link in picture.outputs["Color"].links]
    links.new(picture.outputs["Color"], tint.inputs["Color1"])
    for socket in went:
        links.new(tint.outputs[0], socket)


def make(about, assets, file):
    bpy.ops.wm.read_homefile(use_empty=True)
    who = HumanService._create_default_human_info_dict()
    parts = {"eyes": "high-poly", "teeth": "teeth_base", "tongue": "tongue01"}
    parts |= {part: about[part] for part in ("eyebrows", "eyelashes", "hair") if about[part]}
    who |= {part: f"{name}/{name}.mhclo" for part, name in parts.items()}
    who |= {
        "name": "person",
        "rig": "game_engine",
        "clothes": [f"{about[c]}/{about[c]}.mhclo" for c in ("outfit", "shoes")],
        "skin_mhmat": f"{about['skin']}/{about['skin']}.mhmat",
        "skin_material_type": "ENHANCED_SSS",
    }
    who["phenotype"] |= {key: about[key] for key in ("gender", "age", "weight", "race")}
    who["phenotype"] |= {"muscle": 0.55, "proportions": 0.75, "cupsize": 0.45, "firmness": 0.6}
    body = HumanService.deserialize_from_dict(who, HumanService.get_default_deserialization_settings())
    FaceService.load_targets(body, load_microsoft_visemes=False, load_arkit_faceunits=True)
    FaceService.interpolate_targets(body)
    named = {"body": body, "skeleton": body.parent}
    for thing in body.parent.children:
        asset = thing.name.split(".", 1)[1]
        part = next((p for p, a in (about | parts).items() if a == asset), None)
        if part and thing != body:
            named[part] = thing
    for name, thing in named.items():
        thing.name = name
    height = body.dimensions.z
    _skin(body.data.materials[0])
    plain = about["outfit"].endswith(PLAIN) and about["outfit"] != "male_casualsuit01"
    _clothes(named["outfit"], height, plain)
    for part in ("hair", "eyebrows", "eyelashes", "shoes"):
        if part in named:
            made = named[part].data.materials[0]
            made.name = part
            _tinted(made).inputs["Roughness"].default_value = 0.5 if part == "shoes" else 0.62
    for part, rough in (("eyes", 0.06), ("teeth", 0.3)):
        shader = next(n for n in named[part].data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Coat Weight"].default_value = 0.6 if part == "eyes" else 0.0
    teeth = named["teeth"].data.materials[0].node_tree.nodes["diffuseIntensity"]
    teeth.blend_type, teeth.inputs["Fac"].default_value = "MULTIPLY", 1.0
    teeth.inputs["Color2"].default_value = (0.86, 0.8, 0.7, 1)  # ivory, and a little in shadow
    iris = named["eyes"].data.materials[0].node_tree.nodes["diffuseTexture"]
    found = next((Path(assets) / "eyes" / "materials").glob(f"{about['eyes']}_eye.png"), None)
    if found:
        iris.image = bpy.data.images.load(str(found))
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=file, compress=True)


job = json.loads(Path(sys.argv[-1]).read_text())
for file, about in job["people"].items():
    make(about, job["assets"], file)
