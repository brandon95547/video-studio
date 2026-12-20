# Video Studio

Makes animated videos with Blender from a storyboard file: characters, scenes, cameras, voices and
music. Claude writes the storyboards and runs the studio; you can run every step yourself too.

## Set it up

Needs [Blender 4.5 LTS](https://download.blender.org/release/Blender4.5/) in Applications (the last
version for Intel Macs), ffmpeg and Python 3.11. Then:

```bash
bin/setup
```

## Make a video

1. **Start it** from a template: `bin/studio new my-video --template talking-host`
2. **Add the voice or song** to `projects/my-video/audio/`, with the names the template asks for.
3. **Edit `storyboard.json`**: the shots, who is in them, and how the camera frames them.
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

With `"performance": "sound"` the mouth follows the shot's audio instead, with no video needed.

## A shot's settings

| Setting | What it takes |
| --- | --- |
| `scene` | a name from `library/scenes` |
| `framing` | `wide`, `medium`, `close` |
| `move` | `still`, `push-in`, `orbit` |
| `seconds` | its length; left out, it is as long as its audio |
| `audio` | a file in the project's `audio` folder |
| `note` | what happens, shown on the storyboard |
| `cast` | who is in it: `character`, `position` [x, y], `turn` in degrees, `action` (`idle`, `wave`), `performance` |

The storyboard itself has a `title`, a `format` (`vertical`, `wide`, `square`) and an `fps`.

## How it is put together

| Path | What it is |
| --- | --- |
| `library/characters`, `scenes`, `templates` | What videos are made from: one JSON file each, copied to make another |
| `projects/<name>/` | One video: storyboard, audio, performances, and what was drawn. Kept on this computer, not in git |
| `src/videostudio/storyboard.py` | Reads and checks storyboards |
| `src/videostudio/performance.py` | Movement over time, the one format every source and character shares |
| `src/videostudio/capture/` | Sources of movement: a face on video, a recording |
| `src/videostudio/blender/` | The code that runs inside Blender |
| `src/videostudio/produce.py`, `media.py` | From storyboard to frames, and from frames to video |
| `docs/adr/` | Why things are the way they are |

## Check it

```bash
.venv/bin/ruff format --check . && .venv/bin/ruff check . && .venv/bin/pytest
```

The tests don't run Blender. After changing anything in `blender/`, draw a storyboard and look at it.
