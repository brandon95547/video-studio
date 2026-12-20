"""The mouth: lips, teeth and tongue, shaped anew for every frame from the face's channels.

Mixing a few fixed poses lets teeth poke through lips. Working out the whole shape each time
keeps every part where it belongs, whatever the mix. The shapes are stored as shape keys
played in order, so the mouth also moves in a file opened in Blender.
"""

import math

import bpy
import numpy as np

from . import shapes

Z = 0.265  # its height on the head
COLUMNS, ROWS, AROUND = 37, 5, 8
PARTS = ("inside", "tongue", "lower teeth", "upper teeth", "upper lip", "lower lip")
CHANNELS = (
    "jawOpen", "mouthSmile", "mouthPucker", "mouthFunnel", "mouthWide", "mouthClose", "lipBite", "tongueUp",
    "mouthFrown",
)  # fmt: skip
JAW_DROP = 0.055  # how far the chin goes down, in the head's own measure


def chin(z):
    """How much a height on the head moves with the jaw: none at the mouth, all at the chin."""
    part = np.clip((Z + 0.02 - z) / 0.2, 0, 1)
    return part * part * (3 - 2 * part)


def _points(face, size, center):
    """Every point of the mouth for one moment, part after part."""
    jaw, smile, pucker, funnel, wide, close, bite, tongue, frown = (min(1.0, max(0.0, face[c])) for c in CHANNELS)
    round_ = max(pucker, 0.8 * funnel)
    half = 0.118 + 0.04 * smile + 0.032 * wide * (1 - round_) - 0.066 * round_ + 0.004 * jaw
    gap = (0.15 * jaw * (1 - 0.45 * round_) + 0.034 * funnel + 0.012 * pucker + 0.01 * wide) * (1 - close)
    up, low = 0.3 * gap + 0.014 * bite, 0.7 * gap
    low += (0.004 - low) * bite
    curve = 0.02 + 0.032 * smile - 0.062 * frown - 0.018 * round_
    forward = 0.04 * pucker + 0.028 * funnel

    u = np.sin(np.linspace(-math.pi / 2, math.pi / 2, COLUMNS))  # closer together at the corners
    x = u * half
    arch = np.maximum(0, 1 - u**2)
    bend = curve * (x / 0.14) ** 2 - 0.012 * low / 0.1
    top, bottom = Z + bend + up * arch**0.62, Z + bend - low * arch**0.55

    def on_head(x, z, lift):
        # The chin's skin has moved down with the jaw, so look up where it came from.
        z0 = z + jaw * JAW_DROP * size[2] * chin(z) / size[2]
        flat = 1 - (x / size[0]) ** 2 - ((z0 - center) / size[2]) ** 2
        return np.stack([x, -np.sqrt(np.maximum(0.0, flat)) * size[1] - lift, z], axis=-1)

    def sheet(x, under, over, lift):
        share = np.linspace(0, 1, ROWS)[:, None]
        return on_head(np.broadcast_to(x, (ROWS, COLUMNS)), under + (over - under) * share, lift).reshape(-1, 3)

    inner = u * half * 0.86
    edge = np.maximum(0, 1 - (inner / half) ** 2)
    inner_bend = curve * (inner / 0.14) ** 2 - 0.012 * low / 0.1
    roof, floor = Z + inner_bend + up * edge**0.62, Z + inner_bend - low * edge**0.55
    biting_edge = np.maximum(roof - 0.034 * (0.55 + 0.45 * edge) * (1 - 0.65 * round_), floor)
    lower_edge = np.minimum(floor + 0.016 * edge * (1 - round_), biting_edge)
    tip = u * half * 0.62
    tip_edge = np.maximum(0, 1 - (tip / half) ** 2)
    tip_floor = Z + curve * (tip / 0.14) ** 2 - 0.012 * low / 0.1 - low * tip_edge**0.55
    tip_roof = Z + curve * (tip / 0.14) ** 2 - 0.012 * low / 0.1 + up * tip_edge**0.62
    rise = (0.3 + 0.55 * tongue) * (tip_roof - tip_floor) * arch**0.5
    base = 0.014 + forward * 0.35

    def lip(line, side, thick):
        # A half-round roll along the edge of the opening, thin at the corners.
        roll = thick * (0.34 + 0.66 * arch**0.45)
        turn = np.linspace(0, math.pi, AROUND)[:, None]
        z = line + side * roll * (1 - np.cos(turn))
        return on_head(np.broadcast_to(x, z.shape), z, 0.008 + forward + roll * 1.25 * np.sin(turn)).reshape(-1, 3)

    full = (1 - 0.35 * close) * (1 + 0.35 * round_ - 0.12 * wide)
    cupid = 1 - 0.16 * np.exp(-((u / 0.16) ** 2))
    return np.concatenate([
        sheet(x, bottom, top, base),
        sheet(tip, tip_floor, tip_floor + rise, base + 0.004 + 0.012 * tongue),
        sheet(inner, floor, lower_edge, base + 0.005),
        sheet(inner, biting_edge, roof, base + 0.007),
        lip(top, 1, 0.0115 * full * cupid),
        lip(bottom, -1, 0.0155 * full * (1 - 0.45 * bite)),
    ])  # fmt: skip


def _faces():
    faces, looks, start = [], [], 0
    for part, name in enumerate(PARTS):
        rows = AROUND if "lip" in name else ROWS
        for r in range(rows - 1):
            for c in range(COLUMNS - 1):
                at = start + r * COLUMNS + c
                square = (at, at + 1, at + COLUMNS + 1, at + COLUMNS)
                # The upper lip is rolled the other way, so its faces are turned to look outward.
                faces.append(square[::-1] if name == "lower lip" else square)
                looks.append(part)
        start += rows * COLUMNS
    return faces, looks


def lip_color(skin):
    """The skin's color, deeper and redder."""
    tint = (0xB0, 0x3A, 0x48)
    parts = [int(skin.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(p * 0.62 + t * 0.38):02x}" for p, t in zip(parts, tint, strict=True))


def build(head, skin, size, center):
    rest = dict.fromkeys(CHANNELS, 0.0)
    faces, looks = _faces()
    mesh = bpy.data.meshes.new("mouth")
    mesh.from_pydata(_points(rest, size, center), [], faces)
    made = shapes.add("mouth", mesh, shapes.material("#2a0a10", 0.7), head)
    teeth = shapes.material("#f7f3ea", 0.25)
    lips = shapes.material(lip_color(skin), 0.38)
    for look in (shapes.material("#c4515c", 0.45), teeth, teeth, lips, lips):
        mesh.materials.append(look)
    mesh.polygons.foreach_set("material_index", looks)
    return made


def perform(mouth, faces, frames, size, center):
    """Gives the mouth its shape at each of the frames."""
    mouth.shape_key_add(name="rest")
    keys = mouth.data.shape_keys
    for face in faces:
        key = mouth.shape_key_add(name="frame")
        key.interpolation = "KEY_LINEAR"
        key.data.foreach_set("co", _points(face, size, center).astype(np.float32).ravel())
    keys.use_relative = False
    for frame, block in zip(frames, keys.key_blocks[1:], strict=True):
        keys.eval_time = block.frame
        keys.keyframe_insert("eval_time", frame=frame)
