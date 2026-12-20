"""A storyboard: the one file that describes a video, shot by shot.

Read by the command line and by Blender, so it uses only the standard library.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import motion
from .paths import PROJECTS, library_names

FORMATS = {"vertical": (1080, 1920), "wide": (1920, 1080), "square": (1080, 1080)}
FRAMINGS = ("wide", "medium", "close")
MOVES = ("still", "push-in", "orbit")
ACTIONS = ("idle", "wave", "dance")  # and the built-in moves in library/moves
MOODS = ("neutral", "happy", "sad", "angry", "surprised", "sleepy")
CAPTIONS = ("none", "highlight", "word", "box")
FONTS = ("rounded", "clean", "impact")
CAPTION_PLACES = ("low", "center")
TITLE_PLACES = ("top", "center")
COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
STYLE = "3d"  # the art style of a video that names none
NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class StoryboardError(ValueError):
    """Something in a storyboard is wrong. The message says what, in plain words."""


@dataclass
class Cast:
    character: str
    position: tuple = (0.0, 0.0)
    turn: float = 0.0  # the way it faces when it stands still
    to: tuple | None = None  # where a move that goes somewhere (walk, run…) takes it
    action: str = "idle"
    mood: str = "neutral"
    performance: str | None = None  # "sound" (the shot's audio), or the name of a captured face


@dataclass
class Text:
    """How the words on screen look, in every shot."""

    captions: str = "none"
    place: str = "low"
    font: str = "rounded"
    color: str = "#ffd23f"  # the word being said, and the line under a title


@dataclass
class Music:
    """A song under the whole video."""

    file: str  # in the project's audio folder
    name: str = ""  # what the song is called, to show
    volume: float = 0.3  # 1 is as loud as the voice
    start: float = 0.0  # seconds into the song
    duck: bool = True  # quieter while someone speaks


@dataclass
class Shot:
    id: str
    scene: str
    framing: str = "medium"
    move: str = "still"
    seconds: float | None = None  # None: as long as its audio
    audio: str | None = None
    note: str = ""  # what happens
    line: str = ""  # what is said
    title: str = ""  # big words on screen
    title_place: str = "top"
    cast: list = field(default_factory=list)


@dataclass
class Storyboard:
    title: str
    format: str
    fps: int
    shots: list
    text: Text = field(default_factory=Text)
    music: Music | None = None
    style: str = STYLE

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
        _choice(shot.title_place, TITLE_PLACES, "title place", where)
        if shot.seconds is None and not shot.audio:
            raise StoryboardError(f"{where}: give it seconds, or audio to take its length from.")
        if shot.seconds is not None and shot.seconds <= 0:
            raise StoryboardError(f"{where}: seconds must be more than 0.")
        if folder and shot.audio and not (folder / "audio" / shot.audio).is_file():
            raise StoryboardError(f"{where}: there is no audio/{shot.audio}.")
        shot.cast = [_build(Cast, c, where) for c in shot.cast]
        for cast in shot.cast:
            _choice(cast.character, library_names("characters"), "character", where)
            _choice(cast.action, (*ACTIONS, *motion.names()), "action", where)
            _going(cast, where)
            _choice(cast.mood, MOODS, "mood", where)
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
    style = _choice(data.get("style", STYLE), library_names("styles"), "style", "The storyboard")
    text = _build(Text, data.get("text", {}), "The text")
    _choice(text.captions, CAPTIONS, "captions", "The text")
    _choice(text.place, CAPTION_PLACES, "place", "The text")
    _choice(text.font, FONTS, "font", "The text")
    if not isinstance(text.color, str) or not COLOR.match(text.color):
        raise StoryboardError("The text color must look like #ffd23f.")
    return Storyboard(data.get("title", "Untitled"), fmt, fps, shots, text, _music(data.get("music"), folder), style)


def _place(value):
    return (
        isinstance(value, list | tuple)
        and len(value) == 2
        and all(isinstance(v, int | float) and not isinstance(v, bool) and -50 <= v <= 50 for v in value)
    )


def _going(cast, where):
    """A move that goes somewhere needs a place to go, and only such a move can have one."""
    if not _place(cast.position):
        raise StoryboardError(f"{where}: a place is two numbers, across and back.")
    travels = cast.action in motion.names() and motion.travels(cast.action)
    if travels and cast.to is None:
        raise StoryboardError(f"{where}: {cast.character} is set to {cast.action}: say where to.")
    if cast.to is not None and not travels:
        raise StoryboardError(f"{where}: only a move that goes somewhere, like walk, can have a place to go to.")
    if cast.to is not None and not _place(cast.to):
        raise StoryboardError(f"{where}: a place to go to is two numbers, across and back.")


def _music(data, folder):
    if not data:
        return None
    music = _build(Music, data, "The music")
    for value, low, high, what in ((music.volume, 0, 1, "volume"), (music.start, 0, 36000, "start")):
        if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high:
            raise StoryboardError(f"The music: {what} must be a number from {low} to {high}.")
    if not isinstance(music.duck, bool):
        raise StoryboardError("The music: duck must be true or false.")
    if not isinstance(music.file, str) or Path(music.file).name != music.file:
        raise StoryboardError("The music must be a file in the audio folder.")
    if folder and not (folder / "audio" / music.file).is_file():
        raise StoryboardError(f"The music: there is no audio/{music.file}.")
    return music


def folder_of(project):
    folder = PROJECTS / check_name(project)
    if not (folder / "storyboard.json").is_file():
        raise StoryboardError(f"There is no project named {project}.")
    return folder


def read(project):
    """A project's storyboard as it is written."""
    folder = folder_of(project)
    try:
        return json.loads((folder / "storyboard.json").read_text()), folder
    except json.JSONDecodeError as error:
        raise StoryboardError(f"storyboard.json can't be read: {error}.") from error


def load(project):
    data, folder = read(project)
    return parse(data, folder), folder
