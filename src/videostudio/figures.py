"""Characters made from a picture: Stable Fast 3D turns one picture into a figure, and Blender shows it turning.

A figure is one solid shape, painted: it has no skeleton and no face to move, so it stands, turns, sways and
dances as a whole. What it is made from stays on this computer, in library/figures, out of git: a picture may
be of a real person.
"""

import shutil
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from . import stages
from .paths import BLENDER, CACHE, FIGURES
from .storyboard import StoryboardError

TOOL = CACHE / "stable-fast-3d"
PYTHON = TOOL / "venv" / "bin" / "python"
MODEL = Path.home() / ".cache" / "huggingface" / "hub" / "models--stabilityai--stable-fast-3d"
CODE = Path(__file__).resolve().parent
TIMINGS = TOOL / "timings.json"  # how long each stage took last time, to say how long the next will
LARGEST = 2048  # pixels on the longer side: the tool looks at 512, but the front is painted from the picture
SMALLEST = 128  # pixels on the shorter side

# Each stage as the app names it, the seconds it usually takes on this Mac's processor, and its step of the whole.
STAGES = {
    "loading": ("Getting ready", 25.0, "build"),
    "background": ("Removing the background", 6.0, "build"),
    "shape": ("Building the shape", 55.0, "build"),
    "paint": ("Painting it", 20.0, "build"),
    "front": ("Painting the front from your picture", 8.0, "build"),
    "save": ("Saving", 2.0, "finish"),
    "web": ("Getting it ready to view", 10.0, "finish"),
}


def installed():
    return PYTHON.is_file() and (TOOL / "src" / "sf3d").is_dir() and any(MODEL.glob("snapshots/*/model.safetensors"))


def folder_of(name):
    return FIGURES / name


def has_figure(name):
    return (folder_of(name) / "figure.glb").is_file()


def keep_picture(name, file):
    """Checks a sent picture and keeps it, no larger than the tool can use."""
    try:
        with Image.open(file) as image:
            image.load()
            picture = image.convert("RGBA")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
        raise StoryboardError("That file can't be read as a picture. Try a PNG, JPEG or WebP.") from error
    if min(picture.size) < SMALLEST:
        raise StoryboardError(f"That picture is too small. It needs at least {SMALLEST} pixels each way.")
    picture.thumbnail((LARGEST, LARGEST))
    folder = folder_of(name)
    folder.mkdir(parents=True, exist_ok=True)
    picture.save(folder / "upload.png")
    return folder / "upload.png"


def _shape(name, progress, stop):
    picture, folder = folder_of(name) / "upload.png", folder_of(name)
    command = [str(PYTHON), str(CODE / "figure_run.py"), str(picture), str(folder)]
    env = {"HF_HUB_OFFLINE": "1", "PATH": "/usr/bin:/bin", "HOME": str(Path.home()), "PYTHONPATH": str(TOOL / "src")}

    def heard(line):
        if line.startswith("stage ") and line.split()[1] in STAGES:
            progress.enter(line.split()[1])

    stages.run(command, stop, "Stable Fast 3D", heard, cwd=TOOL / "src", env=env)
    if not (folder / "figure.glb").is_file():
        raise RuntimeError("Stable Fast 3D made no figure.")


def web_model(folder, stop):
    """Blender saves a light copy of the character's model, for the app to show in 3D."""
    command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1"]
    command += ["--python", str(CODE / "blender" / "web_model.py"), "--", str(folder)]
    stages.run(command, stop, "Blender")


def make(name, report, stop):
    """Makes the figure for a picture kept by keep_picture. report(done, total, stage) says how far it is."""
    if not installed():
        raise StoryboardError("Making characters from a picture isn't set up. Run bin/setup-pictures.")
    with stages.Progress(report, STAGES, TIMINGS) as progress:
        _shape(name, progress, stop)
        progress.enter("web")
        web_model(folder_of(name), stop)
        progress.finish()


def forget(name):
    shutil.rmtree(folder_of(name), ignore_errors=True)
