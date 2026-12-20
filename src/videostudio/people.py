"""Lifelike people: what a character looks like as a real person, and the models made of them.

A person is made once by MPFB, the MakeHuman add-on, and kept in cache/people. Drawing then needs
only that file. Colors aren't part of it, so changing a shirt's color makes nothing anew.
"""

import fcntl
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from .paths import BLENDER, CACHE, ROOT

ASSETS = Path(
    os.environ.get(
        "PEOPLE_ASSETS",
        Path.home() / "Library/Application Support/Blender/4.5/extensions/.user/user_default/mpfb/data",
    )
)
BUILDER = ROOT / "src" / "videostudio" / "blender" / "make_person.py"
BODIES = ("woman", "man")
FEATURES = ("african", "asian", "european", "mixed")
AGES = ("young", "middle", "older")
HAIR = {  # name: MakeHuman's
    "short": "short02",
    "cropped": "short01",
    "swept": "short04",
    "afro": "afro01",
    "bob": "bob01",
    "long": "long01",
    "ponytail": "ponytail01",
    "braid": "braid01",
    "none": None,
}
OUTFITS = {  # name: (a man's, a woman's)
    "tee": ("male_casualsuit06", "female_casualsuit01"),
    "sweater": ("male_casualsuit02", "male_casualsuit02"),
    "shirt": ("male_casualsuit01", "male_casualsuit01"),
    "jacket": ("male_casualsuit05", "male_casualsuit05"),
    "suit": ("male_elegantsuit01", "female_elegantsuit01"),
}
CHOICES = {"body": BODIES, "features": FEATURES, "age": AGES, "hair": tuple(HAIR), "outfit": tuple(OUTFITS)}
# How a character drawn in shapes wears its hair, as a person would.
SAME_HAIR = {"short": "swept", "long": "long", "bun": "ponytail", "curly": "afro", "mohawk": "swept", "none": "none"}
EYES = {"brown": "#5a3a22", "green": "#3f6b4a", "blue": "#3d6f9e", "grey": "#7d8790", "lightblue": "#8fb4cf"}


def _values(color):
    return [int(color.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)]


def _nearest(color, named):
    here = _values(color)
    return min(named, key=lambda n: sum((a - b) ** 2 for a, b in zip(here, _values(named[n]), strict=True)))


def described(character):
    """The person a character is: what its file says, and a fair guess for the rest."""
    long = character.get("hair") in ("long", "bun")
    guess = {
        "body": "woman" if long else "man",
        "features": "mixed",
        "age": "young",
        "hair": SAME_HAIR[character.get("hair", "short")],
        "outfit": "tee",
    }
    return guess | character.get("person", {})


def installed():
    return (ASSETS / "skins").is_dir() and (ASSETS / "targets" / "faceunits").is_dir()


def model(character):
    """All that decides a person's model, for make_person.py."""
    who = described(character)
    man = who["body"] == "man"
    skin_of = {"mixed": "caucasian", "european": "caucasian"}.get(who["features"], who["features"])
    years = {"young": "young", "middle": "middleage", "older": "old"}[who["age"]]
    shares = {"mixed": (0.35, 0.3, 0.35)}.get(
        who["features"], tuple(float(who["features"] == f) for f in ("african", "asian", "european"))
    )
    return {
        "gender": 1.0 if man else 0.0,
        "age": {"young": 0.5, "middle": 0.66, "older": 0.86}[who["age"]],
        "weight": round(min(1.0, max(0.0, 0.5 + (character.get("build", 1.0) - 1.0) * 1.4)), 3),
        "race": dict(zip(("african", "asian", "caucasian"), shares, strict=True)),
        "skin": f"{years}_{skin_of}_{'male' if man else 'female'}",
        "eyes": _nearest(character["colors"]["eyes"], EYES),
        "eyebrows": "eyebrow012" if man else "eyebrow010",
        "eyelashes": "eyelashes02" if man else "eyelashes01",
        "hair": HAIR[who["hair"]],
        "outfit": OUTFITS[who["outfit"]][0 if man else 1],
        "shoes": "shoes05" if who["outfit"] != "suit" else "shoes04",
    }


def ready(characters):
    """The model file of each character, made now if it wasn't before."""
    if not installed():
        raise RuntimeError("The Realistic style needs the people add-on. Run bin/setup to fetch it.")
    code = BUILDER.read_text()
    models = [model(c) for c in characters]
    files = [
        CACHE / "people" / f"{hashlib.sha256((json.dumps(m, sort_keys=True) + code).encode()).hexdigest()[:12]}.blend"
        for m in models
    ]
    (CACHE / "people").mkdir(parents=True, exist_ok=True)
    # One maker at a time: two drawings started together would make the same person twice.
    with open(CACHE / "people" / ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _make({str(f): m for f, m in zip(files, models, strict=True) if not f.is_file()})
    return [str(f) for f in files]


def _make(missing):
    if missing:
        with tempfile.TemporaryDirectory() as scratch:
            job = Path(scratch) / "people.json"
            job.write_text(json.dumps({"assets": str(ASSETS), "people": missing}))
            # Without --factory-startup, which would leave the add-on out.
            command = [BLENDER, "-b", "--python-exit-code", "1", "--python", str(BUILDER), "--", str(job)]
            done = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if done.returncode or not all(Path(f).is_file() for f in missing):
            raise RuntimeError("A person couldn't be made:\n" + (done.stdout + done.stderr)[-1500:])
