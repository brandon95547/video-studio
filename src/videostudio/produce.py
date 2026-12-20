"""Takes a storyboard to pictures: writes Blender's job, runs it, and gathers what it drew."""

import json
import math
import shutil
import subprocess
from dataclasses import asdict

from PIL import Image, ImageDraw, ImageFont

from . import media
from .capture import sound
from .paths import BLENDER, LIBRARY, ROOT

QUALITY = {  # percent of full size, and samples per pixel
    "draft": (50, 8),
    "final": (100, 48),
}


def _spec(kind, name):
    return json.loads((LIBRARY / kind / f"{name}.json").read_text())


def _shot_job(shot, folder, fps, pick):
    audio = folder / "audio" / shot.audio if shot.audio else None
    seconds = shot.seconds or media.seconds_of(audio)
    frames = max(1, math.ceil(seconds * fps))
    heard = sound.from_file(audio, fps) if audio else None
    cast = []
    for member in shot.cast:
        data = asdict(member) | {"character": _spec("characters", member.character)}
        if member.performance == "sound":
            data["performance"] = heard
        elif member.performance:
            data["performance"] = json.loads((folder / "performances" / f"{member.performance}.json").read_text())
        cast.append(data)
    out = folder / "build" / "frames" / shot.id
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    return {
        "id": shot.id,
        "frames": frames,
        "draw": pick(frames),
        "scene": _spec("scenes", shot.scene),
        "framing": shot.framing,
        "move": shot.move,
        "cast": cast,
        "sound": heard,
        "folder": str(out),
        "blend": str(folder / "build" / f"{shot.id}.blend"),
    }


def draw(board, folder, quality, pick, only=None, blend=False):
    """Draws the frames pick(frame_count) chooses from each shot, and returns the shots' jobs."""
    scale, samples = QUALITY[quality]
    shots = [_shot_job(s, folder, board.fps, pick) for s in board.shots if only in (None, s.id)]
    job = {"size": board.size, "fps": board.fps, "scale": scale, "samples": samples, "blend": blend, "shots": shots}
    file = folder / "build" / "job.json"
    file.write_text(json.dumps(job))
    script = ROOT / "src" / "videostudio" / "blender" / "render.py"
    command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--", str(file)]
    done = subprocess.run(command, capture_output=True, text=True)
    log = folder / "build" / "blender.log"
    log.write_text(done.stdout + done.stderr)
    if done.returncode:
        raise RuntimeError(f"Blender stopped. The end of {log}:\n" + "\n".join(log.read_text().splitlines()[-15:]))
    return shots


def video(board, folder, quality, only=None):
    shots = draw(board, folder, quality, lambda count: list(range(1, count + 1)), only)
    audio = {s.id: folder / "audio" / s.audio for s in board.shots if s.audio}
    clips = []
    for shot in shots:
        clip = folder / "build" / f"{shot['id']}.mp4"
        frames = folder / "build" / "frames" / shot["id"]
        media.encode_shot(frames, board.fps, shot["frames"] / board.fps, audio.get(shot["id"]), clip)
        clips.append(clip)
    out = folder / "out" / f"{folder.name}{'-' + only if only else ''}-{quality}.mp4"
    out.parent.mkdir(exist_ok=True)
    media.join(clips, out)
    return out


def sheet(board, folder):
    """The storyboard as one picture: a still from the middle of each shot, with its notes."""
    shots = draw(board, folder, "draft", lambda count: [count // 2 + 1])
    width = 360
    height = round(width * board.size[1] / board.size[0])
    across = min(4, len(shots))
    pad, words = 24, 96
    rows = math.ceil(len(shots) / across)
    page = Image.new("RGB", (pad + across * (width + pad), pad + rows * (height + words + pad)), "#f4f2ee")
    ink = ImageDraw.Draw(page)
    bold, plain = ImageFont.load_default(20), ImageFont.load_default(16)
    for i, (shot, made) in enumerate(zip(board.shots, shots, strict=True)):
        x, y = pad + i % across * (width + pad), pad + i // across * (height + words + pad)
        still = folder / "build" / "frames" / shot.id / f"{made['draw'][0]:04d}.png"
        page.paste(Image.open(still).resize((width, height), Image.LANCZOS), (x, y))
        ink.text((x, y + height + 8), f"{i + 1}. {shot.id}", "#1c1b19", bold)
        ink.text(
            (x, y + height + 34), f"{made['frames'] / board.fps:.1f} s · {shot.framing} · {shot.move}", "#5d5a54", plain
        )
        ink.text((x, y + height + 58), _fit(ink, shot.note, plain, width), "#1c1b19", plain)
    out = folder / "out" / f"{folder.name}-storyboard.png"
    out.parent.mkdir(exist_ok=True)
    page.save(out)
    return out


def _fit(ink, text, font, width):
    if ink.textlength(text, font) <= width:
        return text
    while text and ink.textlength(text + "…", font) > width:
        text = text[:-1]
    return text.rstrip() + "…"
