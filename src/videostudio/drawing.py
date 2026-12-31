"""Runs Blender: turns shots into jobs, and knows when a drawing made before is still right."""

import hashlib
import json
import math
import subprocess
import tempfile
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from . import media, motion, paint, people
from .capture import sound
from .paths import BLENDER, FIGURES, LIBRARY, ROOT
from .storyboard import StoryboardError

QUALITY = {  # percent of full size, and samples per pixel
    "draft": (50, 8),
    "final": (100, 48),
}
CODE = ROOT / "src" / "videostudio"


class Stopped(RuntimeError):
    """The person stopped the drawing."""


FIGURE_ACTIONS = ("idle", "dance")  # all a figure from a picture can do: it has no arms or legs of its own


def spec(kind, name):
    data = json.loads((LIBRARY / kind / f"{name}.json").read_text())
    if kind == "characters" and data.get("figure"):
        file = FIGURES / name / "figure.glb"
        if not file.is_file():
            raise StoryboardError(f"{data['name']}'s figure isn't on this computer. Make it again from a picture.")
        # The stamp changes when the figure is made again, so the shots that show it are drawn again.
        data |= {"figurePath": str(file), "figureStamp": f"{file.stat().st_size}-{int(file.stat().st_mtime)}"}
    if kind == "characters" and data.get("rigged"):
        file = FIGURES / name / "character.blend"
        if not file.is_file():
            raise StoryboardError(f"{data['name']}'s model isn't on this computer. Make it again from a video.")
        data |= {"modelPath": str(file), "modelStamp": f"{file.stat().st_size}-{int(file.stat().st_mtime)}"}
    return data


@lru_cache(64)
def _heard(audio, changed, fps, line):
    """What a recording does to a mouth and a meter. Kept, since the app asks often and it takes a moment."""
    return sound.from_file(audio, fps, line)


def shot_job(shot, folder, board):
    """All that decides how a shot looks, with nothing left to look up."""
    fps = board.fps
    audio = folder / "audio" / shot.audio if shot.audio else None
    seconds = shot.seconds or media.seconds_of(audio)
    heard = _heard(audio, audio.stat().st_mtime, fps, shot.line) if audio else None
    cast = []
    for member in shot.cast:
        data = asdict(member) | {"character": spec("characters", member.character)}
        moving = data["character"].get("skeleton")  # a skeleton was fitted inside it
        if data["character"].get("figure") and not moving and member.action not in FIGURE_ACTIONS:
            raise StoryboardError(
                f"{data['character']['name']} was made from a picture, so for now it can only stand or dance."
            )
        if member.action in motion.names():
            data["move"] = motion.load(member.action)
        if member.performance == "sound":
            data["performance"] = heard
        elif member.performance:
            data["performance"] = json.loads((folder / "performances" / f"{member.performance}.json").read_text())
        cast.append(data)
    return {
        "frames": max(1, math.ceil(seconds * fps)),
        "style": spec("styles", board.style),
        "scene": spec("scenes", shot.scene),
        "framing": shot.framing,
        "move": shot.move,
        "cast": cast,
        "sound": heard,
    }


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:12]


def fingerprint(*parts):
    """Changes whenever the drawing would: with the shot, its library files, or the code that draws it."""
    code = [*sorted((CODE / "blender").glob("*.py")), CODE / "paint.py", CODE / "motion.py"]
    return digest(parts, [file.read_text() for file in code])


def _plain(character):
    """Made in the library's own form, not from a picture or a video."""
    return not character.get("figure") and not character.get("rigged")


def run(size, fps, quality, shots, on_frame=None, stop=None, places=False):
    """Draws shots. Each is a shot_job with the folder to draw into and the frames to draw.

    With places, each frame gets a file beside it that says where its characters are (places.py).
    """
    scale, samples = QUALITY[quality]
    for shot in shots:
        # A rigged character is drawn from its own file in every style; in the Realistic style, MPFB makes
        # the rest of the cast as people.
        made = [m["character"] for m in shot["cast"] if shot["style"].get("people") and _plain(m["character"])]
        models = iter(people.ready(made) if made else [])
        for member in shot["cast"]:
            character = member["character"]
            member["model"] = character.get("modelPath") or (next(models) if character in made else None)
    job = {"size": size, "fps": fps, "scale": scale, "samples": samples, "shots": shots}
    with tempfile.TemporaryDirectory() as scratch:
        file = Path(scratch) / "job.json"
        file.write_text(json.dumps(job))
        command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1"]
        if places:
            command += ["--python", str(CODE / "places.py")]
        command += ["--python", str(CODE / "blender" / "render.py"), "--", str(file)]
        lines = []
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as blender:
            for line in blender.stdout:
                lines.append(line)
                if stop and stop():
                    blender.kill()
                    raise Stopped("Stopped.")
                if on_frame and line.startswith("studio: frame"):
                    on_frame()
    if blender.returncode:
        raise RuntimeError("Blender stopped:\n" + "".join(lines[-15:]))
    for shot in shots:
        if shot["style"]["paint"] and shot["draw"]:
            paint.frames(Path(shot["folder"]), shot["draw"], shot["style"]["paint"], fps, stop)
    if stop and stop():
        raise Stopped("Stopped.")
