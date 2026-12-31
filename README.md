# Video Studio

Makes animated videos with Blender from a storyboard file: characters, scenes, cameras, voices and
music. Claude writes the storyboards and runs the studio; you can run every step yourself too.

## Set it up

Needs [Blender 4.5 LTS](https://download.blender.org/release/Blender4.5/) in Applications (the last
version for Intel Macs), ffmpeg and Python 3.11. Then:

```bash
bin/setup
```

### Characters from a picture (optional)

Uses [Stable Fast 3D](https://huggingface.co/stabilityai/stable-fast-3d) by Stability AI, on the processor. It takes
about 1.5 GB of software and 5.5 GB of models. The model needs a free Hugging Face account: accept its license on that
page, then:

```bash
bin/setup-pictures
cache/stable-fast-3d/venv/bin/huggingface-cli login
bin/setup-pictures   # again: now it downloads the models
```

Pictures and the figures made from them stay in `library/figures`, out of git. Stability AI's community license allows
use by people and companies earning under $1M a year.

### Avatars: you, from a video (optional)

Scans your head from a short video with Apple's Object Capture, part of macOS 14, and puts it on a lifelike body. It
needs `bin/setup-pictures` first (its cut-out tool, rembg, removes the background of each frame), then Xcode's command
line tools to build the scanner. Nothing more is downloaded:

```bash
bin/setup-scanner
```

## Use the app

Double-click **`Start Video Studio.command`**. It opens <http://localhost:5210>, which answers only this
computer. Keep its window open while you work. (It also needs Node 22.12 or later.)

**Home** starts a video from a template, and shows your recent videos, characters and scenes. Each card says where its
video stands: not made yet, draft ready, final ready, changed since, or being made now. Search and sort them above the
cards. A card's menu can Duplicate the video, with its recordings, or move it to the Trash.

**A video** opens in one workspace, and everything saves by itself. **Undo** and **Redo** (⌘Z and ⇧⌘Z) cover every
edit since you opened it.

- **The picture** of the shot you are on, in the middle. Drop a character on it to put them in the shot, click one to
  select them, and drag them to their place. Play, or Space, runs the latest draft from the moment you are at, and it
  can fill the screen.
- **The timeline** below it: the shots, and the voice, music, titles and captions over them, with the shape of each
  sound. Click or drag anywhere on it to go to that moment; the marker follows while the draft plays. Select anything
  on it to change it. Drag a shot to move it (or press Alt and an arrow key), and drag its edge to change its length.
  Fit shows the whole video at once. Add shot puts a new one after the shot you are on.
- **The inspector** on the right changes what is selected: a shot's scene, camera and length; a character's move,
  mood and place; a recording, the song, a title or the captions.
- **The tools** down the left open a panel each (keys 1 to 7, Escape to close): **Script** for what is said and what
  happens, **Characters** to drag into a shot, **Scenes**, **Moves** (stand, wave, dance, walk, run, jump, sneak,
  talk with hands and more), **Sound** to record your voice, film your face, use a file, let this Mac read the line or
  add background music, **Style** for the art style of the whole video, and **Text** for the lettering. The picture
  moves over for an open panel. Drag the edge of a panel or the inspector to change its width.
- **The top bar** holds the title, the shape (vertical, wide or square), ⌘K to find a shot or a tool, the videos
  made, and **Make draft** (its arrow has **Make final**). Only changed shots are drawn again.
- **?** lists every key.

**Videos made** opens from the top bar, at home or in a video. It shows what is being made, waiting and finished, with
Stop and Show in Finder. One video is made at a time.

Older links such as `#/video/name/voice` still open the matching panel.

**Characters** and **Scenes** are designed once and used in any video. A character can also be made **from a
picture**: one figure, seen from the front, becomes a 3D figure in about two minutes on this Mac, showing each
step and the time left as it goes, and a turnaround to check it before you keep it. You can close it and work on
anything else meanwhile: the top bar shows how far it is and opens it again. Its front is painted from your picture, so a face looks like the photo; the back and sides carry on the picture's colors, but have no details of their own. Such a figure moves as one piece, so it stands and
dances; its page can let it try every move, which bends it roughly since its joints are a guess. It bends best when
its arms are clear of its body in the picture. It can be used in any shot and any style. Making them needs
the optional `bin/setup-pictures` (above).

**New character** offers three ways: an avatar, a picture, or one designed in the studio. An **avatar** is a realistic character of yourself. Film your head close up for about 15 seconds,
turning slowly all the way round, in soft, even light, with the back of a hood lit too. In about a minute and a half
your head is scanned and put on a body with a skeleton, so it walks, punches and waves like a person, in every style.
The video and its frames are thrown away once the head is made. Its face doesn't move yet. A model brought in whole
with a matching skeleton (`library/figures/<name>/character.blend`, and `"rigged": true` in its character file) is
drawn the same way, as the Spaceman is.

## Use the command line

The app and the command line work on the same files.

1. **Start it** from a template: `bin/studio new my-video --template talking-host`
2. **Add the voice or song** to `projects/my-video/audio/`.
3. **Edit `storyboard.json`**: the shots, who is in them, their `audio`, and how the camera frames them.
4. **See the storyboard**: `bin/studio board my-video` draws one still per shot on one sheet.
5. **Watch a draft**: `bin/studio render my-video` (half size), or one shot with `--shot hello`.
6. **Make the final**: `bin/studio render my-video --final`

Results are in `projects/my-video/out/`. `bin/studio open my-video hello` opens a shot in Blender.

## Make a character follow your face

Record yourself on a phone, well lit and facing the camera, then:

```bash
bin/studio face my-video ~/Movies/take1.mov --name take1
```

In the storyboard, give a character `"performance": "take1"` and the shot `"audio": "take1.wav"`.
The character copies the mouth, blinks, brows, gaze and head. The video is read on this computer
and is never sent anywhere.

With `"performance": "sound"` the mouth follows the shot's audio instead, with no video needed. If the shot's
`line` is what the recording says, the lips make each of its sounds. If not, they follow the loudness.

## A shot's settings

| Setting | What it takes |
| --- | --- |
| `scene` | a name from `library/scenes` |
| `framing` | `wide`, `medium`, `close` |
| `move` | `still`, `push-in`, `orbit` |
| `seconds` | its length; left out, it is as long as its audio |
| `audio` | a file in the project's `audio` folder |
| `line` | what is said |
| `title`, `title_place` | big words on screen, at the `top` or `center` |
| `note` | what happens, shown on the storyboard |
| `cast` | who is in it: `character`, `position` [x, y], `turn` in degrees, `action` (`idle`, `wave`, `dance`, or a move from `library/moves`), `to` [x, y] for a move that goes somewhere, `mood` (`neutral`, `happy`, `sad`, `angry`, `surprised`, `sleepy`), `performance` |

The storyboard itself has a `title`, a `format` (`vertical`, `wide`, `square`), an `fps` and a `text`: the look of
the words on screen, with `captions` (`none`, `highlight`, `word`, `box`), `place` (`low`, `center`), `font`
(`rounded`, `clean`, `impact`) and `color`.

`style` is the art style, a name from `library/styles`; left out, it is `3d`. A character's `person` says how the
Realistic style draws it: `body`, `features`, `age`, `hair` and `outfit` (see `people.py`).

A **move** is a file in `library/moves` naming the clips it plays, in order. Fifteen come with the studio: walk,
stroll, jog, run, sneak, carry and shamble go somewhere; jump, talk, phone, fold-arms, nod, shake-head, crouch and
punch stay in one place. A character that walks faces where it goes, then turns to `turn` once it is there. The
clips come from Quaternius's Universal Animation Library 1 and 2 (CC0) and are kept in `library/moves/clips`; a new
move that names another clip from those packs needs `bin/studio moves`, which downloads the packs and makes it.

`music` is a song under the whole video: `file` in the `audio` folder, `volume` (1 is as loud as the voice), `start`
in seconds into the song, and `duck` (`true` turns it down while someone speaks). It repeats if it is short, and fades
out at the end.

## How it is put together

| Path | What it is |
| --- | --- |
| `library/characters`, `scenes`, `styles`, `moves`, `templates` | What videos are made from: one JSON file each, copied to make another |
| `projects/<name>/` | One video: storyboard, audio, performances, and what was drawn. Kept on this computer, not in git |
| `src/videostudio/storyboard.py` | Reads and checks storyboards |
| `src/videostudio/performance.py` | Movement over time, the one format every source and character shares |
| `src/videostudio/capture/` | Sources of movement: a face on video, a recording |
| `src/videostudio/blender/` | The code that runs inside Blender |
| `src/videostudio/drawing.py` | Runs Blender, and knows when a drawing made before is still right |
| `src/videostudio/speech.py` | Finds each word and sound of a line in its recording |
| `src/videostudio/people.py`, `blender/make_person.py`, `blender/person.py` | Lifelike people for the Realistic style: made once with MPFB, then colored, posed and moved |
| `src/videostudio/figures.py`, `figure_run.py`, `figure_paint.py`, `figure_hidden.py`, `blender/figures.py`, `figure_rig.py` | Characters from a picture: making the figure, putting it in shots, and the rough skeleton |
| `src/videostudio/blender/web_model.py`, `app/src/features/library/ModelView.jsx` | A light copy of each character's model, and the 3D view that shows it on its page |
| `src/videostudio/scans.py`, `scan_cut.py`, `blender/scan_body.py`, `tools/scanner/` | Avatars: frames, cut-outs, the scan, and the head put on a body |
| `src/videostudio/stages.py` | Long work in stages: its progress bar, and the programs it runs |
| `tools/stable-fast-3d/` | The 3D tool's pinned packages, and the change that lets it build on an Intel Mac |
| `src/videostudio/motion.py`, `blender/moves.py`, `move_clips.py` | Built-in moves: what plays when, putting it on any skeleton, and making clips from the animation packs |
| `src/videostudio/blender/looks.py`, `paint.py` | Art styles: light and color in Blender, then ink, paint and paper on the frames |
| `src/videostudio/captions.py`, `lettering.py` | When each word is said, and drawing captions and titles |
| `src/videostudio/produce.py`, `media.py` | From storyboard to stills and video |
| `src/videostudio/projects.py`, `library.py` | Saving and deleting projects, recordings, characters and scenes |
| `src/videostudio/server/` | The app's server: thin routes over the modules above, and the queue of videos |
| `app/` | The app's screens (React): `features/` for each area, `shared/` for what they share |
| `docs/adr/` | Why things are the way they are |

## Check it

```bash
.venv/bin/ruff format --check . && .venv/bin/ruff check . && .venv/bin/pytest
npm --prefix app run check
```

The tests don't run Blender. After changing anything in `blender/`, draw a storyboard and look at it.
