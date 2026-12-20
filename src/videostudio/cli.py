"""The command line: each command checks its input, calls one module and says what it made."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import media, performance, produce, storyboard
from .paths import BLENDER, FACE_MODEL, FFMPEG, LIBRARY, PROJECTS, ROOT, library_names


def new(args):
    folder = PROJECTS / storyboard.check_name(args.project)
    if folder.exists():
        raise storyboard.StoryboardError(f"There is already a project named {args.project}.")
    if args.template not in library_names("templates"):
        raise storyboard.StoryboardError(f"Templates: {', '.join(library_names('templates'))}.")
    data = json.loads((LIBRARY / "templates" / f"{args.template}.json").read_text())
    data.pop("about", None)
    data["title"] = args.project.replace("-", " ").capitalize()
    for part in ("audio", "performances", "build", "out"):
        (folder / part).mkdir(parents=True)
    (folder / "storyboard.json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"Made {folder}")
    wanted = sorted({s["audio"] for s in data["shots"] if s.get("audio")})
    if wanted:
        print(f"It expects these recordings in its audio folder: {', '.join(wanted)}")


def library(args):
    for kind in ("templates", "characters", "scenes"):
        print(f"{kind}:")
        for name in library_names(kind):
            about = json.loads((LIBRARY / kind / f"{name}.json").read_text()).get("about", "")
            print(f"  {name:<16} {about}")


def face(args):
    from .capture import face as tracker  # slow to load, and only this command needs it

    folder = PROJECTS / storyboard.check_name(args.project)
    if not (folder / "storyboard.json").is_file():
        raise storyboard.StoryboardError(f"There is no project named {args.project}.")
    name = storyboard.check_name(args.name or args.video.stem.lower().replace(" ", "-").replace("_", "-"))
    played, seen = tracker.from_video(args.video)
    performance.save(played, folder / "performances" / f"{name}.json")
    print(f'Performance "{name}": the face was followed in {seen:.0%} of frames.')
    if media.has_audio(args.video):
        media.extract_audio(args.video, folder / "audio" / f"{name}.wav")
        print(f"Its sound is audio/{name}.wav")


def board(args):
    print(produce.sheet(*storyboard.load(args.project)))


def render(args):
    print(produce.video(*storyboard.load(args.project), "final" if args.final else "draft", args.shot))


def open_shot(args):
    plan, folder = storyboard.load(args.project)
    if args.shot not in [s.id for s in plan.shots]:
        raise storyboard.StoryboardError(f"Shots: {', '.join(s.id for s in plan.shots)}.")
    shots = produce.draw(plan, folder, "draft", lambda count: [], args.shot, blend=True)
    subprocess.run(["open", "-a", str(Path(BLENDER).parents[2]), shots[0]["blend"]], check=True)
    print(f"Opened {shots[0]['blend']}. It is a copy: changes made there don't reach the storyboard.")


def doctor(args):
    checks = {
        "Blender": Path(BLENDER).is_file(),
        "ffmpeg": shutil.which(FFMPEG) is not None,
        "Face model": FACE_MODEL.is_file(),
    }
    for name, good in checks.items():
        print(f"{'ok     ' if good else 'MISSING'}  {name}")
    if not all(checks.values()):
        raise RuntimeError(f"Something is missing. {ROOT / 'README.md'} says how to set it up.")


def parser():
    top = argparse.ArgumentParser(prog="bin/studio", description="Makes videos with Blender from storyboards.")
    commands = top.add_subparsers(dest="command", required=True)

    def command(name, run, about, *, project=True):
        made = commands.add_parser(name, help=about, description=about)
        made.set_defaults(run=run)
        if project:
            made.add_argument("project")
        return made

    command("new", new, "Start a project from a template").add_argument("--template", default="talking-host")
    command("library", library, "List the templates, characters and scenes", project=False)
    command("board", board, "Draw the storyboard: one still per shot, on one sheet")
    tracked = command("face", face, "Follow the face in a video, as a performance")
    tracked.add_argument("video", type=Path)
    tracked.add_argument("--name", help="what to call it (default: the video's name)")
    made = command("render", render, "Make the video: a half-size draft, or --final")
    made.add_argument("--final", action="store_true")
    made.add_argument("--shot", help="only this shot")
    command("open", open_shot, "Open one shot in Blender to look around").add_argument("shot")
    command("doctor", doctor, "Check that everything the studio needs is here", project=False)
    return top


def main():
    args = parser().parse_args()
    try:
        args.run(args)
    except (ValueError, RuntimeError) as error:
        sys.exit(f"studio: {error}")


if __name__ == "__main__":
    main()
