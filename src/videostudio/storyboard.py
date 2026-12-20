"""A storyboard: the one file that describes a video, shot by shot.

Read by the command line and by Blender, so it uses only the standard library.
"""

import json
import re
from dataclasses import dataclass, field

from .paths import PROJECTS, library_names

FORMATS = {"vertical": (1080, 1920), "wide": (1920, 1080), "square": (1080, 1080)}
FRAMINGS = ("wide", "medium", "close")
MOVES = ("still", "push-in", "orbit")
ACTIONS = ("idle", "wave")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class StoryboardError(ValueError):
    """Something in a storyboard is wrong. The message says what, in plain words."""


@dataclass
class Cast:
    character: str
    position: tuple = (0.0, 0.0)
    turn: float = 0.0
    action: str = "idle"
    performance: str | None = None  # "sound", or the name of a captured face


@dataclass
class Shot:
    id: str
    scene: str
    framing: str = "medium"
    move: str = "still"
    seconds: float | None = None  # None: as long as its audio
    audio: str | None = None
    note: str = ""
    cast: list = field(default_factory=list)


@dataclass
class Storyboard:
    title: str
    format: str
    fps: int
    shots: list

    @property
    def size(self):
        return FORMATS[self.format]


def check_name(name):
    if not NAME.match(name):
        raise StoryboardError(f'"{name}" isn\'t a usable name: use lowercase letters, digits and dashes.')
    return name


def _choice(value, allowed, what, where):
    if value not in allowed:
        raise StoryboardError(f'{where}: {what} "{value}" isn\'t one of {", ".join(allowed)}.')
    return value


def _build(cls, data, where):
    unknown = set(data) - set(cls.__dataclass_fields__)
    if unknown:
        raise StoryboardError(f"{where}: unknown setting {', '.join(sorted(unknown))}.")
    try:
        return cls(**data)
    except TypeError as error:
        raise StoryboardError(f"{where}: {error}.") from error


def parse(data, folder=None):
    """Check a storyboard and fill in its defaults. With a folder, its files are checked too."""
    shots = []
    for number, raw in enumerate(data.get("shots", []), 1):
        where = f"Shot {number}"
        shot = _build(Shot, raw, where)
        check_name(shot.id)
        _choice(shot.scene, library_names("scenes"), "scene", where)
        _choice(shot.framing, FRAMINGS, "framing", where)
        _choice(shot.move, MOVES, "move", where)
        if shot.seconds is None and not shot.audio:
            raise StoryboardError(f"{where}: give it seconds, or audio to take its length from.")
        if shot.seconds is not None and shot.seconds <= 0:
            raise StoryboardError(f"{where}: seconds must be more than 0.")
        if folder and shot.audio and not (folder / "audio" / shot.audio).is_file():
            raise StoryboardError(f"{where}: there is no audio/{shot.audio}.")
        shot.cast = [_build(Cast, c, where) for c in shot.cast]
        for cast in shot.cast:
            _choice(cast.character, library_names("characters"), "character", where)
            _choice(cast.action, ACTIONS, "action", where)
            if cast.performance == "sound" and not shot.audio:
                raise StoryboardError(f"{where}: a sound performance needs the shot to have audio.")
            if folder and cast.performance not in (None, "sound"):
                if not (folder / "performances" / f"{cast.performance}.json").is_file():
                    raise StoryboardError(f"{where}: there is no performance named {cast.performance}.")
        shots.append(shot)
    if not shots:
        raise StoryboardError("The storyboard has no shots.")
    if len({s.id for s in shots}) != len(shots):
        raise StoryboardError("Two shots have the same id.")
    fps = data.get("fps", 30)
    if not isinstance(fps, int) or not 1 <= fps <= 60:
        raise StoryboardError("fps must be a whole number from 1 to 60.")
    fmt = _choice(data.get("format", "vertical"), tuple(FORMATS), "format", "The storyboard")
    return Storyboard(data.get("title", "Untitled"), fmt, fps, shots)


def load(project):
    folder = PROJECTS / check_name(project)
    file = folder / "storyboard.json"
    if not file.is_file():
        raise StoryboardError(f"There is no project named {project}.")
    try:
        data = json.loads(file.read_text())
    except json.JSONDecodeError as error:
        raise StoryboardError(f"storyboard.json can't be read: {error}.") from error
    return parse(data, folder), folder
