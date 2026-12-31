"""Makes a 3D figure from one picture with Stable Fast 3D. Runs in that tool's own Python, not the studio's.

    python figure_run.py PICTURE FOLDER
    python figure_run.py --fetch          downloads the models, for bin/setup-pictures: a figure is made offline

Writes FOLDER/figure.glb, FOLDER/picture.png (the picture without its background) and FOLDER/arms.json (where arms
held against the body were cut free of it, figure_arms.py). The front of the figure is painted from the full picture
(figure_paint.py), since the tool sees it small, and the back and sides from the front's colors (figure_hidden.py).
Says each stage on its own line as it starts, `stage NAME`, so the studio can show how far along it is.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def say(stage):
    print("stage", stage, flush=True)


def load():
    """The two models a figure needs: the one that builds it and the one that cuts out the background.
    Each is downloaded the first time, unless HF_HUB_OFFLINE says not to."""
    import rembg
    from sf3d.system import SF3D

    model = SF3D.from_pretrained(
        "stabilityai/stable-fast-3d", config_name="config.yaml", weight_name="model.safetensors"
    )
    return model, rembg.new_session()


def main(picture, folder):
    say("loading")
    import torch
    from PIL import Image
    from sf3d.utils import remove_background, resize_foreground

    from videostudio import figure_arms
    from videostudio.figure_paint import paint

    torch.set_num_threads(max(1, (torch.get_num_threads() * 3) // 4))  # leaves room for the rest of the Mac
    model, cutter = load()
    model.to("cpu").eval()

    say("background")
    image = remove_background(Image.open(picture).convert("RGBA"), cutter)
    image = resize_foreground(image, 0.85)
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / "picture.png")

    say("shape")
    rasterize = model.baker.rasterize

    def painting(*args, **kwargs):  # the shape is made; painting it starts here
        say("paint")
        return rasterize(*args, **kwargs)

    model.baker.rasterize = painting
    with torch.no_grad():
        mesh, _ = model.run_image(image, bake_resolution=1024, remesh="none", vertex_count=-1)

    say("front")
    gaps = figure_arms.cut(mesh, figure_arms.find(image), image.width)
    (folder / "arms.json").write_text(json.dumps(gaps))
    paint(mesh, image)

    say("save")
    mesh.export(folder / "figure.glb", include_normals=True)
    say("done")


if __name__ == "__main__":
    if sys.argv[1:] == ["--fetch"]:
        load()
    else:
        main(Path(sys.argv[1]), Path(sys.argv[2]))
