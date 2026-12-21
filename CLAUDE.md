# Video Studio: what is specific here

- **A video's workspace has one home per control** (ADR 13): a value is changed in the inspector or in one panel,
  never both; other places link there. Check this after any change to `app/src/features/project/`.
- **The app (`app/`, `server/`) holds no logic of its own.** Routes call the modules the command line uses. After
  changing `app/`, run `npm --prefix app run build`: the server serves the built files.
- **A new character part, mood or action** is added in three places: the code in `blender/`, the allowed names in
  `library.py` or `storyboard.py`, and the labels in the app (`options.js` or `board.js`).
- **Run everything through `bin/studio`.** `README.md` has the commands and the storyboard's settings.
- **Look before saying it works.** After a change to `src/videostudio/blender/`, or to a character or scene, run
  `bin/studio board <project>` and open the picture. For movement, render a draft and look at several frames.
- **Draft first.** Render `--final` only once the person has approved a draft.
- **New looks are data.** A character, scene or template is a JSON file in `library/`. Code changes only when the
  file format can't say it.
- **An art style** is a file in `library/styles`: how Blender lights and colors things (`blender/looks.py`), then the
  steps painted over each frame, in order (`paint.py`). Nothing in a step may be random from frame to frame, or the
  picture boils. Look at a new one on two characters, in motion, with a blink.
- **Realistic people** are made by MPFB, the MakeHuman add-on, which `bin/setup` installs, and kept in
  `cache/people`; only `make_person.py` runs with the add-on. A person takes the same turns and face channels as a
  drawn character (`person.py` `FACE`), so actions, moods and performances need no second version.
- **Built-in moves are data.** A move is a file in `library/moves` that names clips; `motion.py` lays them out over a
  shot and `blender/moves.py` puts them on any skeleton, so a new move needs no code. A clip from the packs that isn't
  in `library/moves/clips` yet is made by `bin/studio moves`. Look at a new move on a drawn character and a person,
  and for one that goes somewhere, at its feet over several frames: a planted foot must not slide.
- **Characters from a picture** are figures: one painted shape from Stable Fast 3D (`figures.py`), run in its own
  Python under `cache/stable-fast-3d` (`bin/setup-pictures`), never the studio's. A figure stands and dances; with
  `skeleton` on, `blender/figure_rig.py` guesses joints so it can try moves. Pictures stay in `library/figures`, out of
  git. Look at a new figure from all sides and in a drawn style before saying it works.
- **Rigged characters** (`"rigged": true`) have a model of their own, `library/figures/<name>/character.blend`, with
  the MPFB skeleton's bone names, and are drawn by `blender/person.py` in every style. One made from a video
  (`scans.py`) is a scanned head on an MPFB body; the cut-out runs in the picture tool's Python, the scan in
  `cache/scanner/scan` (`bin/setup-scanner`). Look at one punching, in two styles, before saying it works.
- **New movement is a performance.** Any source (a face, a sound, later a body) writes the channels in
  `performance.py`, so it works on every character.
- **`storyboard.py`, `performance.py` and `paths.py` run inside Blender too:** standard library only.
- **Blender is 4.5 LTS.** Newer versions don't run on this Intel Mac, so check the 4.5 docs for its Python API.
- **People's recordings and tracked faces stay in `projects/`,** which git ignores.
