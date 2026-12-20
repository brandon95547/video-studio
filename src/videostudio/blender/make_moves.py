"""Runs inside Blender: turns clips from an animation pack into the studio's clip files.

Blender -b --factory-startup --python-exit-code 1 --python make_moves.py -- job.json

The job names the packs' files, the clips wanted and the folder to write to. Every clip is
measured against the pack's own T-pose (its A_TPose clip), so a turn says how far a bone has
turned from standing with its arms out, whatever skeleton plays it later.
"""

import json
import math
import sys
from pathlib import Path

import bpy

BONES = (  # the studio's names for the bones a move turns, from the hips out
    "pelvis spine_01 spine_02 spine_03 neck_01 head "
    "clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r "
    "thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r"
).split()
RIGIFY = {  # the first pack names its bones as Rigify does
    "pelvis": "DEF-hips",
    "spine_01": "DEF-spine.001",
    "spine_02": "DEF-spine.002",
    "spine_03": "DEF-spine.003",
    "neck_01": "DEF-neck",
    "head": "DEF-head",
    **{
        f"{ours}_{s}": f"DEF-{theirs}.{s.upper()}"
        for s in "lr"
        for ours, theirs in (
            ("clavicle", "shoulder"),
            ("upperarm", "upper_arm"),
            ("lowerarm", "forearm"),
            ("hand", "hand"),
            ("thigh", "thigh"),
            ("calf", "shin"),
            ("foot", "foot"),
            ("ball", "toe"),
        )
    },
}
UNREAL = {name: name for name in BONES} | {"head": "Head"}
ON_FLOOR = 0.015  # meters: an ankle this far above its lowest counts about a third as much as one on the floor


def _round(values, places=4):
    return [round(v, places) for v in values]


def _open(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=file)
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    rig.animation_data_create()
    names = RIGIFY if "DEF-hips" in rig.data.bones else UNREAL
    return rig, names


def _play(rig, action, frame):
    rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(frame)


def _measure(rig, names):
    """Each bone's turn and the hips' and ankles' places, in the scene, as posed now."""
    world = rig.matrix_world
    bones = {ours: rig.pose.bones[theirs] for ours, theirs in names.items()}
    turns = {ours: (world @ bone.matrix).to_quaternion() for ours, bone in bones.items()}
    hips = world @ bones["pelvis"].head
    feet = {s: world @ bones[f"foot_{s}"].head for s in "lr"}
    tips = {ours: world @ bone.tail - world @ bone.head for ours, bone in bones.items()}
    return turns, hips, feet, tips


def _travel(feet, leg):
    """How far a clip made to walk on the spot would carry the body, frame by frame: [leg lengths so far].

    Each frame the body goes as far as the foot on the floor slides back, so that foot stays
    put. Animators don't slide it at an even pace, so the body doesn't go at one either. While
    both feet are off the floor, as in a run, the body keeps the pace it had.
    """
    count = len(feet["l"])
    floors = {s: min(at[2] for at in feet[s]) for s in "lr"}
    steps = []
    for i in range(count):
        j = (i + 1) % count
        weights = {s: math.exp(-(min(feet[s][i][2], feet[s][j][2]) - floors[s]) / ON_FLOOR) for s in "lr"}
        if max(weights.values()) < 0.05:
            steps.append(None)
        else:  # it faces -Y, so a planted foot slides to +Y
            slid = sum(w * (feet[s][j][1] - feet[s][i][1]) for s, w in weights.items())
            steps.append(slid / sum(weights.values()))
    if all(step is None for step in steps):
        return [0.0] * (count + 1)
    for _ in range(2):  # twice, so the pace carries across the loop's seam
        for i in range(count):
            if steps[i] is None:
                steps[i] = steps[i - 1]
    so_far = [0.0]
    for step in steps:
        so_far.append(so_far[-1] + max(0.0, step) / leg)
    return [round(v, 4) for v in so_far]


def convert(rig, names, pack, name, folder):
    action = bpy.data.actions[name]
    _play(rig, bpy.data.actions["A_TPose"], 0)
    still, hips0, feet0, tips = _measure(rig, names)
    leg = hips0.z
    first, last = (int(f) for f in action.frame_range)
    loop = name.endswith("_Loop")
    if loop:
        last -= 1  # a looping clip ends where it began
    turns = {bone: [] for bone in names}
    hips, feet = [], {"l": [], "r": []}
    raw = {"l": [], "r": []}
    for frame in range(first, last + 1):
        _play(rig, action, frame)
        now, at, ankles, _ = _measure(rig, names)
        for bone, turn in now.items():
            turns[bone].append(_round(turn @ still[bone].inverted()))
        hips.append(_round((at - hips0) / leg))
        for s in "lr":
            feet[s].append(_round((ankles[s] - feet0[s]) / leg))
            raw[s].append(ankles[s] - feet0[s])
    fps = bpy.context.scene.render.fps
    travel = _travel(raw, leg) if loop else [0.0] * (len(hips) + 1)
    data = {
        "pack": pack,
        "clip": name,
        "fps": fps,
        "loop": loop,
        "speed": round(travel[-1] / len(hips) * fps, 4),  # leg lengths a second, on average
        "travel": travel,
        "rest": {bone: _round(tip.normalized()) for bone, tip in tips.items()},
        "turns": turns,
        "hips": hips,
        "feet": feet,
    }
    (folder / f"{pack}-{name}.json").write_text(json.dumps(data, separators=(",", ":")))
    print("studio: clip", pack, name, len(hips), "frames", flush=True)


def main(job):
    folder = Path(job["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    for pack, file in job["packs"].items():
        wanted = [name for p, name in job["clips"] if p == pack]
        if wanted:
            rig, names = _open(file)
            for name in wanted:
                convert(rig, names, pack, name, folder)


main(json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text()))
