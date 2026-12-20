"""Makes the clip files the moves in library/moves play, from Quaternius's animation packs.

The packs are free to use for anything (CC0). The clips they make are kept in the library,
so this runs only when a move asks for a clip that isn't there yet.
"""

import hashlib
import json
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from . import motion
from .paths import BLENDER, CACHE, ROOT

PACKS = {  # name: (address, its sha256, the file inside it)
    "ual1": (
        "https://opengameart.org/sites/default/files/universal_animation_librarystandard.zip",
        "18ff1a7215f4852b320203e8aaf02a1578b5c8eef9027fbaedfcedc7b85a3ac2",
        "Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb",
    ),
    "ual2": (
        "https://opengameart.org/sites/default/files/universal_animation_library_2standard.zip",
        "ec0e40d6d78fe9aaad59e322f40865a8675c22f0745e291622e54520391a9217",
        "Universal Animation Library 2 [Standard]/Unreal-Godot/UAL2_Standard.glb",
    ),
}
DOWNLOADS = CACHE / "downloads"


def wanted():
    """Every clip a move plays, and the one a move rests in: [(pack, clip)]."""
    clips = {(motion.IDLE["pack"], motion.IDLE["clip"])}
    for name in motion.names():
        move = json.loads((motion.MOVES / f"{name}.json").read_text())
        clips |= {(part["pack"], part["clip"]) for part in move["parts"]}
    return sorted(clips)


def missing():
    return [(pack, clip) for pack, clip in wanted() if not (motion.MOVES / "clips" / f"{pack}-{clip}.json").is_file()]


def _pack(name):
    """The pack's animation file, downloaded once and checked."""
    address, sha, inside = PACKS[name]
    archive = DOWNLOADS / f"{name}.zip"
    if not archive.is_file():
        DOWNLOADS.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(address, timeout=120) as answer:
            archive.write_bytes(answer.read())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
        archive.unlink()
        raise RuntimeError(f"The {name} pack downloaded isn't the one expected. Try again.")
    file = DOWNLOADS / name / Path(inside).name
    if not file.is_file():
        file.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as packed:
            file.write_bytes(packed.read(inside))
    return file


def make(everything=False):
    """Makes the missing clips, or every clip; says which."""
    clips = wanted() if everything else missing()
    if not clips:
        return []
    packs = {pack: str(_pack(pack)) for pack in {pack for pack, _ in clips}}
    job = {"packs": packs, "clips": clips, "folder": str(motion.MOVES / "clips")}
    with tempfile.TemporaryDirectory() as scratch:
        file = Path(scratch) / "job.json"
        file.write_text(json.dumps(job))
        command = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1"]
        command += ["--python", str(ROOT / "src" / "videostudio" / "blender" / "make_moves.py"), "--", str(file)]
        done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError("Blender stopped:\n" + "\n".join(done.stdout.splitlines()[-15:]))
    motion.clip.cache_clear()
    return clips
