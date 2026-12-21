"""Characters made from a picture: Stable Fast 3D turns one picture into a figure, and Blender shows it turning.

A figure is one solid shape, painted: it has no skeleton and no face to move, so it stands, turns, sways and
dances as a whole. What it is made from stays on this computer, in library/figures, out of git: a picture may
be of a real person.
"""

import json
import shutil
import subprocess
import threading
import time
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .drawing import Stopped
from .paths import BLENDER, CACHE, FIGURES
from .storyboard import StoryboardError

TOOL = CACHE / "stable-fast-3d"
PYTHON = TOOL / "venv" / "bin" / "python"
MODEL = Path.home() / ".cache" / "huggingface" / "hub" / "models--stabilityai--stable-fast-3d"
CODE = Path(__file__).resolve().parent
TIMINGS = TOOL / "timings.json"  # how long each stage took last time, to say how long the next will
LARGEST = 2048  # pixels on the longer side: the tool looks at 512, but the front is painted from the picture

# Each stage as the app names it, and the seconds it usually takes on this Mac's processor.
STAGES = {
    "loading": ("Getting ready", 25.0),
    "background": ("Removing the background", 6.0),
    "shape": ("Building the shape", 55.0),
    "paint": ("Painting it", 20.0),
    "front": ("Painting the front from your picture", 8.0),
    "save": ("Saving", 2.0),
    "turnaround": ("Turning it around to show you", 25.0),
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
    except (UnidentifiedImageError, OSError) as error:
        raise StoryboardError("That file can't be read as a picture. Try a PNG, JPEG or WebP.") from error
    if min(picture.size) < 128:
        raise StoryboardError("That picture is too small. Use one at least 512 pixels across.")
    picture.thumbnail((LARGEST, LARGEST))
    folder = folder_of(name)
    folder.mkdir(parents=True, exist_ok=True)
    picture.save(folder / "upload.png")
    return folder / "upload.png"


def _usual():
    seconds = {stage: usual for stage, (_, usual) in STAGES.items()}
    if TIMINGS.is_file():
        seconds |= {k: v for k, v in json.loads(TIMINGS.read_text()).items() if k in seconds}
    return seconds


def _remember(took):
    """Learns how long each stage takes here: halfway from what it thought to what it saw."""
    seconds = _usual()
    TIMINGS.write_text(json.dumps({k: round((seconds[k] + v) / 2, 1) for k, v in took.items() if k in seconds}))


class Progress:
    """How far along a figure is, in percent, from the stages done and the time spent in this one."""

    def __init__(self, report):
        self.report, self.seconds = report, _usual()
        self.total = sum(self.seconds.values())
        self.stage, self.since, self.took = None, time.monotonic(), {}

    def enter(self, stage):
        now = time.monotonic()
        if self.stage:
            self.took[self.stage] = now - self.since
        self.stage, self.since = stage, now
        self.tick()

    def finish(self):
        self.took[self.stage] = time.monotonic() - self.since
        self.stage = None

    def tick(self):
        if not self.stage:
            return
        done = sum(self.seconds[s] for s in self.took)
        within = min(0.95, (time.monotonic() - self.since) / self.seconds[self.stage])  # never "done" early
        self.report(round(100 * (done + within * self.seconds[self.stage]) / self.total), 100, STAGES[self.stage][0])


def _shape(name, progress, stop):
    picture, folder = folder_of(name) / "upload.png", folder_of(name)
    command = [str(PYTHON), str(CODE / "figure_run.py"), str(picture), str(folder)]
    env = {"HF_HUB_OFFLINE": "1", "PATH": "/usr/bin:/bin", "HOME": str(Path.home()), "PYTHONPATH": str(TOOL / "src")}
    lines = []
    with subprocess.Popen(
        command, cwd=TOOL / "src", env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    ) as tool:
        for line in tool.stdout:
            lines.append(line)
            if stop():
                tool.kill()
                raise Stopped("Stopped.")
            if line.startswith("stage ") and line.split()[1] in STAGES:
                progress.enter(line.split()[1])
    if tool.returncode or not (folder / "figure.glb").is_file():
        raise RuntimeError("Stable Fast 3D stopped:\n" + "".join(lines[-15:]))


def _turnaround(name, stop):
    """Blender measures the figure and draws it from eight sides."""
    command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1"]
    command += ["--python", str(CODE / "blender" / "figure_look.py"), "--", str(folder_of(name))]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as blender:
        lines = []
        for line in blender.stdout:
            lines.append(line)
            if stop():
                blender.kill()
                raise Stopped("Stopped.")
    if blender.returncode:
        raise RuntimeError("Blender stopped:\n" + "".join(lines[-15:]))


def make(name, report, stop):
    """Makes the figure for a picture kept by keep_picture. report(done, total, stage) says how far it is."""
    if not installed():
        raise StoryboardError("Making characters from a picture isn't set up. Run bin/setup-pictures.")
    progress = Progress(report)
    ticking = threading.Event()

    def tick():
        while not ticking.wait(0.5):
            progress.tick()

    threading.Thread(target=tick, daemon=True).start()
    try:
        _shape(name, progress, stop)
        progress.enter("turnaround")
        _turnaround(name, stop)
        progress.finish()
        _remember(progress.took)
        report(100, 100, "Done")
    finally:
        ticking.set()


def forget(name):
    shutil.rmtree(folder_of(name), ignore_errors=True)


def turnaround(name):
    """The pictures of the figure from each side, in order."""
    return sorted(p.name for p in folder_of(name).glob("turn-*.webp"))
