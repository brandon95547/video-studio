"""Takes a storyboard to pictures and video, drawing only what changed since last time."""

import json
import math
import shutil
import time

from PIL import Image, ImageDraw, ImageFont

from . import drawing, media, performance

PORTRAIT = (720, 900)
# A moment of music, so a scene's moving parts show in its picture.
MID_SONG = dict(zip(performance.BANDS, ([x] for x in (0.9, 0.6, 0.75, 0.45, 0.65, 0.35, 0.5, 0.25)), strict=True))


def _prune(folder, pattern, keep):
    for file in folder.glob(pattern):
        if file not in keep:
            file.unlink()


def _still(made, frame, file):
    """What Blender needs to draw one frame of a shot, on its way to file."""
    folder = file.with_suffix("")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return made | {"folder": str(folder), "draw": [frame]}


def _collect(shot, file):
    drawn = file.with_suffix("") / f"{shot['draw'][0]:04d}.png"
    with Image.open(drawn) as picture:
        picture.save(file, quality=85)
    shutil.rmtree(drawn.parent)


def stills(board, folder):
    """A picture from the middle of each shot: {shot id: file}. Only changed shots are drawn."""
    home = folder / "build" / "stills"
    files, missing = {}, []
    for shot in board.shots:
        made = drawing.shot_job(shot, folder, board.fps)
        file = home / f"{shot.id}.{drawing.fingerprint(made, board.size, board.fps)}.webp"
        files[shot.id] = file
        if not file.is_file():
            missing.append((_still(made, made["frames"] // 2 + 1, file), file))
    if missing:
        drawing.run(board.size, board.fps, "draft", [job for job, _ in missing])
        for job, file in missing:
            _collect(job, file)
    _prune(home, "*.webp", files.values())
    return files


def portrait(kind, name, home):
    """A picture of a character, or of a scene with someone in it."""
    about = drawing.spec(kind, name)
    someone = about if kind == "characters" else drawing.spec("characters", "milo")
    member = {"character": someone, "position": [0, 0], "turn": 0, "action": "idle", "performance": None}
    made = {
        "frames": 60,
        "scene": drawing.spec("scenes", "bright-studio") if kind == "characters" else about,
        "framing": "wide",
        "move": "still",
        "cast": [member],
        "sound": performance.make(30, MID_SONG) if kind == "scenes" else None,
    }
    file = home / f"{kind}-{name}.{drawing.fingerprint(made, PORTRAIT)}.webp"
    if not file.is_file():
        job = _still(made, 1, file)
        drawing.run(PORTRAIT, 30, "final", [job])
        _collect(job, file)
    _prune(home, f"{kind}-{name}.*.webp", [file])
    return file


def output(folder, quality, only=None):
    return folder / "out" / f"{folder.name}{'-' + only if only else ''}-{quality}.mp4"


def _clips(board, folder, quality, only=None):
    """Each shot with the file its clip belongs in. The name changes when the shot does."""
    for shot in board.shots:
        if only in (None, shot.id):
            made = drawing.shot_job(shot, folder, board.fps)
            sound = (folder / "audio" / shot.audio).stat().st_mtime if shot.audio else None
            mark = drawing.fingerprint(made, board.size, board.fps, quality, sound)
            yield shot, made, folder / "build" / "clips" / f"{shot.id}.{quality}.{mark}.mp4"


def record(folder, quality):
    """What a finished video was made from, and how fast, or None."""
    file = output(folder, quality).with_suffix(".json")
    return json.loads(file.read_text()) if file.is_file() and output(folder, quality).is_file() else None


def plan(board, folder, quality):
    """How many frames are left to draw, and whether the video there now is up to date."""
    clips = list(_clips(board, folder, quality))
    made = record(folder, quality)
    return {
        "frames": sum(job["frames"] for _, job, file in clips if not file.is_file()),
        "current": bool(made) and made["clips"] == [file.name for _, _, file in clips],
    }


def video(board, folder, quality, only=None, report=None, stop=None):
    clips = list(_clips(board, folder, quality, only))
    missing = [clip for clip in clips if not clip[2].is_file()]
    total, done, started = sum(job["frames"] for _, job, _ in missing), 0, time.monotonic()

    def on_frame():
        nonlocal done
        done += 1
        if report:
            report(done, total)

    for shot, made, file in missing:
        file.parent.mkdir(parents=True, exist_ok=True)
        frames = file.with_suffix("")
        shutil.rmtree(frames, ignore_errors=True)
        frames.mkdir()
        job = made | {"folder": str(frames), "draw": list(range(1, made["frames"] + 1))}
        try:
            drawing.run(board.size, board.fps, quality, [job], on_frame, stop)
            audio = folder / "audio" / shot.audio if shot.audio else None
            part = file.with_name("part-" + file.name)
            media.encode_shot(frames, board.fps, made["frames"] / board.fps, audio, part)
            part.rename(file)
        finally:
            shutil.rmtree(frames, ignore_errors=True)
        _prune(file.parent, f"{shot.id}.{quality}.*.mp4", [file])
    out = output(folder, quality, only)
    out.parent.mkdir(exist_ok=True)
    media.join([file for _, _, file in clips], out)
    if not only:
        old = record(folder, quality) or {}
        pace = (time.monotonic() - started) / total if total else old.get("pace")
        names = [file.name for _, _, file in clips]
        out.with_suffix(".json").write_text(json.dumps({"clips": names, "pace": pace, "made": time.time()}))
    return out


def sheet(board, folder):
    """The storyboard as one picture: a still from the middle of each shot, with its notes."""
    pictures = stills(board, folder)
    width = 360
    height = round(width * board.size[1] / board.size[0])
    across = min(4, len(board.shots))
    pad, words = 24, 96
    rows = math.ceil(len(board.shots) / across)
    page = Image.new("RGB", (pad + across * (width + pad), pad + rows * (height + words + pad)), "#f4f2ee")
    ink = ImageDraw.Draw(page)
    bold, plain = ImageFont.load_default(20), ImageFont.load_default(16)
    for i, shot in enumerate(board.shots):
        x, y = pad + i % across * (width + pad), pad + i // across * (height + words + pad)
        seconds = shot.seconds or media.seconds_of(folder / "audio" / shot.audio)
        page.paste(Image.open(pictures[shot.id]).resize((width, height), Image.LANCZOS), (x, y))
        ink.text((x, y + height + 8), f"{i + 1}. {shot.id}", "#1c1b19", bold)
        ink.text((x, y + height + 34), f"{seconds:.1f} s · {shot.framing} · {shot.move}", "#5d5a54", plain)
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
