"""Characters made from a video: a slow turn of the head, scanned and put on a lifelike body that moves.

rembg cuts the person out of each frame (in the picture tool's Python, from bin/setup-pictures), and Apple's
Object Capture builds the head (tools/scanner, built by bin/setup-scanner). Blender closes the hood's hidden
back, fits the head on a body made by MPFB, and shows the character from each side. All of it runs on this Mac.
The video and frames are thrown away once the head is made; the character stays in library/figures, out of git:
it is of a real person.
"""

import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import figures, media, people, stages
from .paths import BLENDER, CACHE, FIGURES, ROOT
from .storyboard import StoryboardError

SCANNER = CACHE / "scanner" / "scan"
CODE = ROOT / "src" / "videostudio" / "blender"
TIMINGS = CACHE / "scanner" / "timings.json"
FPS = 6  # frames pulled each second; the sharper of each pair is kept
LONGEST = 120  # seconds of video worth scanning
# The body the head goes on: a man in a dark hoodie, whose own head and hair give way to the scan.
BODY = {
    "colors": {"eyes": "#7d8790"},
    "person": {"body": "man", "features": "european", "age": "middle", "hair": "none", "outfit": "sweater"},
}
STAGES = {
    "frames": ("Pulling the frames from your video", 10.0),
    "cut": ("Cutting you out of each frame", 10.0),
    "scan": ("Scanning your head", 45.0),
    "body": ("Putting your head on a body", 15.0),
    "turnaround": ("Turning it around to show you", 30.0),
}


def installed():
    return SCANNER.is_file() and figures.PYTHON.is_file() and people.installed()


def folder_of(name):
    return FIGURES / name


def keep_video(name, file):
    """Checks a sent video and keeps it until the character is made."""
    try:
        seconds = media.seconds_of(file)
    except (RuntimeError, ValueError) as error:
        raise StoryboardError("That file can't be read as a video. Try an MOV or MP4.") from error
    if not 4 <= seconds <= LONGEST:
        raise StoryboardError(f"Use a video from 4 seconds to {LONGEST // 60} minutes long. About 15 seconds is best.")
    folder = folder_of(name)
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(file, folder / "upload.video")
    return folder / "upload.video"


def sharpest(files, keep_out=0.15):
    """The sharper of each pair of frames, leaving out the blurriest few, which only confuse a scan."""
    if not files:
        return []
    sharpness = []
    for file in files:
        with Image.open(file) as picture:
            small = picture.convert("L").resize((480, round(480 * picture.height / picture.width)))
        sharpness.append(np.asarray(small.filter(ImageFilter.FIND_EDGES), float).var())
    kept = [max(range(i, min(i + 2, len(files))), key=sharpness.__getitem__) for i in range(0, len(files), 2)]
    floor = np.percentile([sharpness[k] for k in kept], 100 * keep_out)
    return [files[k] for k in kept if sharpness[k] >= floor]


def make(name, report, stop):
    """Makes the character for a video kept by keep_video. report(done, total, stage) says how far it is."""
    if not installed():
        raise StoryboardError(
            "Making characters from a video isn't set up. Run bin/setup-pictures, then bin/setup-scanner."
        )
    folder = folder_of(name)
    with tempfile.TemporaryDirectory() as scratch, stages.Progress(report, STAGES, TIMINGS) as progress:
        work = Path(scratch)
        (work / "all").mkdir()
        (work / "kept").mkdir()
        (work / "cut").mkdir()
        progress.enter("frames")
        for file in sharpest(media.frames(folder / "upload.video", work / "all", FPS)):
            file.rename(work / "kept" / file.name)
        (folder / "upload.video").unlink()  # the frames are all it needs now
        progress.enter("cut")
        cutting = [figures.PYTHON, ROOT / "src" / "videostudio" / "scan_cut.py", work / "kept", work / "cut"]
        stages.run(cutting, stop, "Cutting out", env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin"})
        if len(list((work / "cut").glob("*.jpg"))) < 12:
            raise StoryboardError("Too few frames show a person. Film your head turning all the way round.")
        progress.enter("scan")
        stages.run([SCANNER, work / "cut", work / "head.usdz"], stop, "The scan")
        if not (work / "head.usdz").is_file():
            raise StoryboardError("The scan found no shape. Film again in even light, turning slowly.")
        progress.enter("body")
        [body] = people.ready([BODY])
        blender = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python"]
        stages.run(
            [*blender, CODE / "scan_body.py", "--", work / "head.usdz", body, folder / "character.blend"],
            stop,
            "Blender",
        )
        progress.enter("turnaround")
        stages.run([*blender, CODE / "figure_look.py", "--", folder], stop, "Blender")
        progress.finish()


def forget(name):
    shutil.rmtree(folder_of(name), ignore_errors=True)
