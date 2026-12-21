"""The command line: each command checks its input, calls one module and says what it made."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from . import drawing, figures, media, move_clips, people, performance, produce, projects, scans, storyboard
from .paths import BLENDER, FACE_MODEL, FFMPEG, LIBRARY, ROOT, library_names


def new(args):
    print(f"Made {projects.create(args.project, args.template)}")


def library(args):
    for kind in ("templates", "characters", "scenes"):
        print(f"{kind}:")
        for name in library_names(kind):
            about = json.loads((LIBRARY / kind / f"{name}.json").read_text()).get("about", "")
            print(f"  {name:<16} {about}")


def face(args):
    from .capture import face as tracker  # slow to load, and only this command needs it

    folder = storyboard.folder_of(args.project)
    name = storyboard.check_name(args.name or projects.slug(args.video.stem))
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
    shot = next((s for s in plan.shots if s.id == args.shot), None)
    if not shot:
        raise storyboard.StoryboardError(f"Shots: {', '.join(s.id for s in plan.shots)}.")
    file = folder / "build" / f"{shot.id}.blend"
    job = drawing.shot_job(shot, folder, plan) | {"folder": str(folder / "build"), "draw": [], "blend": str(file)}
    drawing.run(plan.size, plan.fps, "draft", [job])
    subprocess.run(["open", "-a", str(Path(BLENDER).parents[2]), str(file)], check=True)
    print(f"Opened {file}. It is a copy: changes made there don't reach the storyboard.")


def moves(args):
    made = move_clips.make(everything=args.all)
    for pack, clip in made:
        print(f"Made {pack} {clip}")
    print(f"{len(made)} clips made." if made else "Every move's clips are here.")


def app(args):
    from .server import main as server

    server.serve()


def doctor(args):
    checks = {
        "Blender": Path(BLENDER).is_file(),
        "ffmpeg": shutil.which(FFMPEG) is not None,
        "Face model": FACE_MODEL.is_file(),
        "People (for the Realistic style)": people.installed(),
        "Moves (walk, run, jump…)": not move_clips.missing(),
    }
    for name, good in checks.items():
        print(f"{'ok     ' if good else 'MISSING'}  {name}")
    # Optional, and large: only needed to make characters from a picture.
    print(f"{'ok     ' if figures.installed() else 'not set'}  Characters from a picture (bin/setup-pictures)")
    print(f"{'ok     ' if scans.installed() else 'not set'}  Avatars, from a video (then bin/setup-scanner)")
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
    command("moves", moves, "Make the clips the built-in moves play", project=False).add_argument(
        "--all", action="store_true", help="make them all again"
    )
    command("app", app, "Start the app's server", project=False)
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
