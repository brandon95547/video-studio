"""Takes a storyboard to pictures and video, drawing only what changed since last time."""

import json
import math
import shutil
import tempfile
import time
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import captions, drawing, media, performance, storyboard
from .lettering import Lettering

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
    noted = drawn.with_suffix(".json")
    if noted.is_file():
        noted.replace(file.with_suffix(".json"))
    shutil.rmtree(drawn.parent)


def stills(board, folder):
    """A picture from the middle of each shot: {shot id: file}. Only changed shots are drawn."""
    home = folder / "build" / "stills"
    files, missing = {}, []
    for shot in board.shots:
        made = drawing.shot_job(shot, folder, board)
        file = home / f"{shot.id}.{drawing.fingerprint(made, board.size, board.fps)}.webp"
        files[shot.id] = file
        if not (file.is_file() and file.with_suffix(".json").is_file()):
            missing.append((_still(made, made["frames"] // 2 + 1, file), file))
    if missing:
        drawing.run(board.size, board.fps, "draft", [job for job, _ in missing], places=True)
        for job, file in missing:
            _collect(job, file)
    _prune(home, "*.webp", files.values())
    _prune(home, "*.json", [file.with_suffix(".json") for file in files.values()])
    return files


def places(folder):
    """Where the characters are in each still: {shot id: {"cast": boxes, "meter": a meter's part of the width}}."""
    home = folder / "build" / "stills"
    return {file.name.split(".")[0]: json.loads(file.read_text()) for file in home.glob("*.json")}


def portrait(kind, name, home, style=storyboard.STYLE):
    """A picture of a character in a style, or of a scene or a style with someone in it."""
    about = drawing.spec(kind, name)
    someone = about if kind == "characters" else drawing.spec("characters", "milo")
    scene = about if kind == "scenes" else drawing.spec("scenes", "bright-studio")
    member = {"character": someone, "position": [0, 0], "turn": 0, "action": "idle", "performance": None}
    made = {
        "frames": 60,
        "style": about if kind == "styles" else drawing.spec("styles", style),
        "scene": scene,
        "framing": "medium" if kind == "styles" else "wide",
        "move": "still",
        "cast": [member],
        "sound": performance.make(30, MID_SONG) if kind == "scenes" else None,
    }
    named = f"{kind}-{name}" + (f"-{style}" if style != storyboard.STYLE else "")
    file = home / f"{named}.{drawing.fingerprint(made, PORTRAIT)}.webp"
    if not file.is_file():
        job = _still(made, 1, file)
        drawing.run(PORTRAIT, 30, "final", [job])
        _collect(job, file)
    _prune(home, f"{named}.*.webp", [file])
    return file


def output(folder, quality, only=None):
    return folder / "out" / f"{folder.name}{'-' + only if only else ''}-{quality}.mp4"


def _clips(board, folder, quality, only=None):
    """Each shot with the file its clip belongs in. The name changes when the shot does."""
    for shot in board.shots:
        if only in (None, shot.id):
            made = drawing.shot_job(shot, folder, board)
            sound = (folder / "audio" / shot.audio).stat().st_mtime if shot.audio else None
            mark = drawing.fingerprint(made, board.size, board.fps, quality, sound)
            yield shot, made, folder / "build" / "clips" / f"{shot.id}.{quality}.{mark}.mp4"


# Read once, with the code itself: a server left running draws with what it loaded, not what is on disk now.
TEXT_CODE = [(drawing.CODE / name).read_text() for name in ("captions.py", "lettering.py")]


def _lettering(board, folder, shot, frames, size):
    sound = media.samples(folder / "audio" / shot.audio) if shot.audio else None
    return Lettering(shot, board.text, board.format, size, frames / board.fps, sound)


def _with_text(board, shot, clip):
    """The file for a shot's clip with its words on it, or the clip itself if it has none.

    The words are laid over the finished clip, so changing them never draws the shot again.
    """
    captioned = shot.line.strip() and board.text.captions != "none"
    if not (captioned or shot.title.strip()):
        return clip
    words = (asdict(board.text), shot.title, shot.title_place, shot.line if captioned else "")
    mark = drawing.digest(clip.name, words, TEXT_CODE)
    return clip.parent.parent / "texted" / f"{clip.name.rsplit('.', 2)[0]}.{mark}.mp4"


def _write_text(board, folder, quality, shot, frames, clip, file):
    scale = drawing.QUALITY[quality][0] / 100
    size = tuple(round(side * scale) for side in board.size)
    file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        pictures = _lettering(board, folder, shot, frames, size).write(Path(scratch), board.fps)
        part = file.with_name("part-" + file.name)
        media.overlay(clip, pictures, board.fps, part)
        part.rename(file)
    _prune(file.parent, f"{shot.id}.{quality}.*.mp4", [file])


def text_preview(board, folder, shot):
    """A shot's words as a see-through picture, to lay over its still."""
    frames = drawing.shot_job(shot, folder, board)["frames"]
    size = tuple(side // 2 for side in board.size)
    return _lettering(board, folder, shot, frames, size).preview()


@lru_cache(256)
def _phrases(line, file, _changed, seconds):
    sound = media.samples(file) if file else None
    return [
        {
            "text": " ".join(word.text for word in group),
            "start": round(group[0].start, 2),
            "end": round(group[-1].end, 2),
        }
        for group in captions.phrases(captions.time_words(line, sound, seconds))
    ]


def phrases(board, folder):
    """The captions of each shot as they come up on screen, in seconds from its start: {shot id: phrases}."""
    if board.text.captions == "none":
        return {}
    found = {}
    for shot in board.shots:
        if shot.line.strip():
            file = folder / "audio" / shot.audio if shot.audio else None
            seconds = shot.seconds or media.seconds_of(file)
            found[shot.id] = _phrases(shot.line, file, file.stat().st_mtime if file else None, seconds)
    return found


def record(folder, quality):
    """What a finished video was made from, and how fast, or None."""
    file = output(folder, quality).with_suffix(".json")
    return json.loads(file.read_text()) if file.is_file() and output(folder, quality).is_file() else None


def _song(board):
    """What of the music is heard, or None. Its name is only for show."""
    return {k: v for k, v in asdict(board.music).items() if k != "name"} if board.music else None


def plan(board, folder, quality):
    """How many frames are left to draw, and whether the video there now is up to date."""
    clips = list(_clips(board, folder, quality))
    made = record(folder, quality)
    return {
        "frames": sum(job["frames"] for _, job, file in clips if not file.is_file()),
        "current": bool(made)
        and made["clips"] == [_with_text(board, shot, file).name for shot, _, file in clips]
        and made.get("music") == _song(board),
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
    finished = []
    for shot, made, file in clips:
        finished.append(_with_text(board, shot, file))
        if not finished[-1].is_file():
            _write_text(board, folder, quality, shot, made["frames"], file, finished[-1])
    music = None if only else board.music
    if music:
        with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
            joined, mixed = Path(scratch) / "joined.mp4", Path(scratch) / "mixed.mp4"
            media.join(finished, joined)
            song = folder / "audio" / music.file
            media.add_music(joined, song, mixed, music.volume, music.start, music.duck)
            mixed.replace(out)
    else:
        media.join(finished, out)
    if not only:
        old = record(folder, quality) or {}
        pace = (time.monotonic() - started) / total if total else old.get("pace")
        about = {
            "clips": [file.name for file in finished],
            # Where each shot falls in this video, which may be older than the storyboard.
            "shots": [[shot.id, made["frames"] / board.fps] for shot, made, _ in clips],
            "music": _song(board),
            "pace": pace,
            "made": time.time(),
        }
        out.with_suffix(".json").write_text(json.dumps(about))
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
