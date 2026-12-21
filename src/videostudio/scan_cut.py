"""Cuts the person out of each frame onto plain gray, so a turning person scans like a camera circling them.

    cache/stable-fast-3d/venv/bin/python scan_cut.py FRAMES OUT

Runs in the picture tool's Python, which has rembg. Prints "progress N" as it goes.
"""

import sys
from pathlib import Path

import rembg
from PIL import Image

GRAY = (128, 128, 128)


def main(frames, out):
    files = sorted(Path(frames).glob("*.jpg"))
    session = rembg.new_session()
    for number, file in enumerate(files, 1):
        with Image.open(file) as picture:
            frame = picture.convert("RGB")
        kept = Image.new("RGB", frame.size, GRAY)
        kept.paste(frame, mask=rembg.remove(frame, session=session, only_mask=True))
        kept.save(Path(out) / file.name, quality=95)
        print(f"progress {100 * number // len(files)}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
