"""Runs inside Blender: builds and draws the shots in a job file written by the command line.

Blender -b --factory-startup --python-exit-code 1 --python render.py -- job.json
"""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from videostudio.blender import animate, character, figures, looks, person, scene  # noqa: E402


def settings(size, fps, scale, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    now = bpy.context.scene
    now.render.engine = "BLENDER_EEVEE_NEXT"
    now.eevee.taa_render_samples = samples
    now.eevee.use_raytracing = False
    now.render.resolution_x, now.render.resolution_y = size
    now.render.resolution_percentage = scale
    now.render.fps = fps
    now.render.image_settings.file_format = "PNG"
    now.render.image_settings.color_mode = "RGB"
    now.render.image_settings.compression = 15
    now.view_settings.view_transform = "AgX"
    now.view_settings.look = "AgX - Medium High Contrast"
    return now


def build(job, shot):
    now = settings(job["size"], job["fps"], job["scale"], job["samples"])
    frames = shot["frames"]
    # A still needs only its own frame; a shot opened in Blender needs them all.
    keyed = shot["draw"] or list(range(1, frames + 1))
    now.frame_start, now.frame_end = 1, frames
    scene.build(shot["scene"], shot["sound"], keyed, job["fps"], shot["style"])
    top = 0.0
    for number, cast in enumerate(shot["cast"]):
        cast["sound"] = shot["sound"]
        where = (cast["position"], cast["turn"])
        if cast["character"].get("figure"):
            made = figures.build(cast["character"], *where)
        elif cast["character"].get("rigged") or shot["style"].get("people"):
            made = person.build(cast["character"], cast["model"], *where)
        else:
            made = character.build(looks.proportions(cast["character"], shot["style"]), *where)
        animate.animate(made, cast, frames, keyed, job["fps"], seed=number + 1)
        top = max(top, made.top)
    # Where they stand, and where they walk to.
    across = [c["position"][0] for c in shot["cast"]] + [c["to"][0] for c in shot["cast"] if c.get("to")]
    left, right = (min(across), max(across)) if across else (0.0, 0.0)
    scene.camera(
        shot["framing"],
        shot["move"],
        job["size"][0] / job["size"][1],
        frames,
        (left + right) / 2,
        right - left,
        top,
        shot["style"],
        # A figure from a picture may be mostly head: it is framed as the drawn characters are.
        shot["style"].get("people", False) and not any(c["character"].get("figure") for c in shot["cast"]),
    )
    looks.apply(shot["style"], shot["folder"] if shot["draw"] and shot["style"]["paint"] else None)
    return now


def main(job):
    for shot in job["shots"]:
        now = build(job, shot)
        if shot.get("blend"):
            bpy.ops.wm.save_as_mainfile(filepath=shot["blend"])
        for frame in shot["draw"]:
            now.frame_set(frame)
            now.render.filepath = str(Path(shot["folder"]) / f"{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
            print("studio: frame", flush=True)


main(json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text()))
