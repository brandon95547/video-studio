"""Projects on disk: making, listing, saving, recording into, and deleting them."""

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from . import media, performance, storyboard
from .paths import LIBRARY, PROJECTS, library_names
from .storyboard import StoryboardError

# Recordings the app named itself. Files a person put in by hand are never deleted.
OURS = re.compile(r"-[0-9a-f]{8}(\.wav)?$")


def write(file, data):
    """Saves JSON whole: a stop half way leaves the old file."""
    part = file.with_suffix(".part")
    part.write_text(json.dumps(data, indent=2) + "\n")
    part.replace(file)


def names():
    return sorted(p.parent.name for p in PROJECTS.glob("*/storyboard.json"))


def slug(title):
    """A folder name for a title: "My first video!" is my-first-video, or -2 if that is taken."""
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48].strip("-") or "video"
    number, name = 2, base
    while (PROJECTS / name).exists():
        name, number = f"{base}-{number}", number + 1
    return name


def create(name, template, title=None, shape=None):
    folder = PROJECTS / storyboard.check_name(name)
    if folder.exists():
        raise StoryboardError(f"There is already a project named {name}.")
    if template not in library_names("templates"):
        raise StoryboardError(f"Templates: {', '.join(library_names('templates'))}.")
    data = json.loads((LIBRARY / "templates" / f"{template}.json").read_text())
    data.pop("about", None)
    data["title"] = title or name.replace("-", " ").capitalize()
    data["format"] = shape or data["format"]
    storyboard.parse(data)
    for part in ("audio", "performances", "build", "out"):
        (folder / part).mkdir(parents=True)
    write(folder / "storyboard.json", data)
    return folder


def _recordings(data):
    used = {f"audio/{data['music']['file']}"} if data.get("music") else set()
    for shot in data.get("shots", []):
        if shot.get("audio"):
            used.add(f"audio/{shot['audio']}")
        for member in shot.get("cast", []):
            if member.get("performance") not in (None, "sound"):
                used.add(f"performances/{member['performance']}.json")
    return used


def save(name, data):
    """Saves a storyboard, and deletes the app's own recordings it no longer uses."""
    old, folder = storyboard.read(name)
    storyboard.parse(data, folder)
    write(folder / "storyboard.json", data)
    for gone in _recordings(old) - _recordings(data):
        file = folder / gone
        if OURS.search(file.name.removesuffix(".json")):
            file.unlink(missing_ok=True)


def delete(name):
    """Moves a project to the Trash, so a mistake can be undone."""
    folder = storyboard.folder_of(name)
    trash = Path.home() / ".Trash"
    target, number = trash / name, 2
    while target.exists():
        target, number = trash / f"{name} {number}", number + 1
    shutil.move(folder, target)


def _named(shot, file):
    with open(file, "rb") as data:
        mark = hashlib.file_digest(data, "sha256").hexdigest()[:8]
    return f"{storyboard.check_name(shot)}-{mark}"


def add_voice(folder, shot, file):
    """Keeps a recording for a shot. Any format ffmpeg reads."""
    if not media.has_audio(file):
        raise StoryboardError("That file has no sound in it.")
    name = f"{_named(shot, file)}.wav"
    media.extract_audio(file, folder / "audio" / name)
    return {"audio": name, "seconds": media.seconds_of(folder / "audio" / name)}


def add_face(folder, shot, file):
    """Follows the face in a video for a shot, and keeps its sound too."""
    from .capture import face  # slow to load, and only this needs it

    name = _named(shot, file)
    # A phone's or browser's video can have uneven frames; the tracker needs steady ones.
    steady = file.with_name("steady.mp4")
    media.steady(file, steady)
    played, seen = face.from_video(steady)
    performance.save(played, folder / "performances" / f"{name}.json")
    length = len(played["channels"]["jawOpen"]) / played["fps"]
    heard = add_voice(folder, shot, file) if media.has_audio(file) else {"audio": None, "seconds": length}
    return heard | {"performance": name, "seen": seen}


def voices():
    """The voices this Mac can read a line with."""
    listed = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True).stdout
    found = re.findall(r"^(.+?)\s+(en_[A-Z]{2})\s+#", listed, re.M)
    return [{"name": name, "accent": accent} for name, accent in found]


def speak(folder, shot, line, voice, scratch):
    if not line.strip():
        raise StoryboardError("Write what is said in this shot first.")
    if voice not in [v["name"] for v in voices()]:
        raise StoryboardError(f"This Mac has no voice named {voice}.")
    file = scratch / "line.aiff"
    subprocess.run(["say", "-v", voice, "-o", str(file), "-f", "-"], input=line, text=True, check=True)
    return add_voice(folder, shot, file)
