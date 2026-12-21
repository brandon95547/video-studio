"""The library's characters and scenes: checking, saving and deleting them."""

import json
import re
import shutil

from . import people, projects, storyboard
from .paths import FIGURES, LIBRARY, library_names
from .storyboard import StoryboardError

HAIR = ("short", "long", "bun", "curly", "mohawk", "none")
EARS = ("human", "cat", "bear", "bunny")
EXTRAS = ("glasses", "cap", "headphones", "beard")
SIZES = {"height": (0.6, 1.2), "build": (0.8, 1.3), "headSize": (0.8, 1.25), "eyeSize": (0.7, 1.4)}
COLORS = ("skin", "hair", "eyes", "top", "bottom", "shoes")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
KINDS = ("characters", "scenes")


def _color(value, what):
    if not isinstance(value, str) or not HEX.match(value):
        raise StoryboardError(f"The {what} color must look like #1f8a8c.")


def _number(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high:
        raise StoryboardError(f"{what} must be from {low} to {high}.")


def _check_figure(data):
    """A character made from a picture: a name, a size, and its figure."""
    if not set(data) <= {"name", "about", "figure", "height", "skeleton"}:
        raise StoryboardError("A character made from a picture has a name, an about and a height.")
    _number(data.get("height", 1.0), *SIZES["height"], "height")


def _check_rigged(data):
    """A rigged character, made from a video or brought in whole: a name and a size; its model is its own."""
    if not set(data) <= {"name", "about", "rigged", "height"}:
        raise StoryboardError("A rigged character has a name, an about and a height.")
    _number(data.get("height", 1.0), *SIZES["height"], "height")


def _check_character(data):
    if not str(data.get("name", "")).strip():
        raise StoryboardError("Give the character a name.")
    if data.get("figure"):
        return _check_figure(data)
    if data.get("rigged"):
        return _check_rigged(data)
    if data.get("hair") not in HAIR:
        raise StoryboardError(f"Hair must be one of {', '.join(HAIR)}.")
    if data.get("ears", "human") not in EARS:
        raise StoryboardError(f"Ears must be one of {', '.join(EARS)}.")
    if not set(data.get("extras", [])) <= set(EXTRAS):
        raise StoryboardError(f"Extras are {', '.join(EXTRAS)}.")
    for size, (low, high) in SIZES.items():
        _number(data.get(size, 1.0), low, high, size)
    for part in COLORS:
        _color(data.get("colors", {}).get(part), part)
    person = data.get("person", {})
    if not isinstance(person, dict) or not set(person) <= set(people.CHOICES):
        raise StoryboardError(f"As a person, a character has {', '.join(people.CHOICES)}.")
    for what, allowed in people.CHOICES.items():
        if what in person and person[what] not in allowed:
            raise StoryboardError(f"As a person, {what} must be one of {', '.join(allowed)}.")


def _check_scene(data):
    _color(data.get("backdrop"), "backdrop")
    _color(data.get("ambient", {}).get("color"), "room light")
    _number(data["ambient"].get("strength"), 0, 3, "Room light")
    for light in data.get("lights", []):
        _color(light.get("color", "#ffffff"), "light")
        _number(light.get("power"), 0, 2000, "Each light")
    for prop in data.get("props", []):
        _color(prop.get("color"), "prop")


def check_kind(kind):
    if kind not in KINDS:
        raise StoryboardError("The library holds characters and scenes.")
    return kind


def everything(kind):
    return {name: json.loads((LIBRARY / kind / f"{name}.json").read_text()) for name in library_names(kind)}


def save(kind, name, data):
    {"characters": _check_character, "scenes": _check_scene}[check_kind(kind)](data)
    projects.write(LIBRARY / kind / f"{storyboard.check_name(name)}.json", data)


def used_by(kind, name):
    """The titles of the videos, and the templates, that use a character or scene."""
    boards = [storyboard.read(p)[0] for p in projects.names()]
    boards += [data | {"title": f"the {key} template"} for key, data in everything("templates").items()]

    def uses(shot):
        members = [m["character"] for m in shot.get("cast", [])]
        return shot["scene"] == name if kind == "scenes" else name in members

    return [b["title"] for b in boards if any(uses(s) for s in b["shots"])]


def delete(kind, name):
    if name not in library_names(check_kind(kind)):
        raise StoryboardError(f"There is no {name} in the library.")
    users = used_by(kind, name)
    if users:
        raise StoryboardError(f"It is used in {', '.join(users)}. Change that first.")
    (LIBRARY / kind / f"{name}.json").unlink()
    if kind == "characters":
        shutil.rmtree(FIGURES / name, ignore_errors=True)  # and the picture it was made from
