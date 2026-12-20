"""Where things live, and the programs the studio runs."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "library"
PROJECTS = Path(os.environ.get("STUDIO_PROJECTS", ROOT / "projects"))
CACHE = ROOT / "cache"
FIGURES = LIBRARY / "figures"  # characters made from a picture: kept here, out of git
APP = ROOT / "app" / "dist"
FACE_MODEL = LIBRARY / "models" / "face_landmarker.task"
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")


def library_names(kind):
    """The names in one part of the library: characters, scenes or templates."""
    return sorted(p.stem for p in (LIBRARY / kind).glob("*.json"))
