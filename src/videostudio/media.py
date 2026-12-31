"""Every ffmpeg call: reading sound, and making the finished video."""

import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

from .paths import FFMPEG, FFPROBE

RATE = 16000
WAVE_RATE = 20  # the app has the same number (timeline/scale.js)
# Every clip is encoded alike, which is what lets them be joined without encoding again.
H264 = ("-c:v", "libx264", "-crf", 20, "-preset", "medium", "-pix_fmt", "yuv420p")


def _run(command, **options):
    done = subprocess.run([str(c) for c in command], capture_output=True, **options)
    if done.returncode:
        raise RuntimeError(f"{command[0]} failed:\n{done.stderr.decode(errors='replace')[-2000:]}")
    return done.stdout


def seconds_of(file):
    out = _run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file])
    return float(out)


def frames(video, folder, fps):
    """A video's pictures, fps of them a second, as JPEGs in folder, upright."""
    _run([FFMPEG, "-v", "error", "-i", video, "-vf", f"fps={fps}", "-q:v", "2", Path(folder) / "frame-%04d.jpg"])
    return sorted(Path(folder).glob("frame-*.jpg"))


def has_audio(file):
    return bool(
        _run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", file])
    )


def samples(file):
    raw = _run([FFMPEG, "-v", "error", "-i", file, "-ac", 1, "-ar", RATE, "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32)


@lru_cache(64)
def _wave(file, _changed):
    size = RATE // WAVE_RATE
    sound = np.abs(samples(file))
    sound = np.pad(sound, (0, -len(sound) % size)).reshape(-1, size).max(axis=1)
    return np.round(sound / max(sound.max(initial=0), 1e-4) * 100).astype(int).tolist()


def wave(file):
    """How loud a recording is, WAVE_RATE times a second, from 0 to 100 at its loudest. For drawing it."""
    return _wave(file, file.stat().st_mtime)


def extract_audio(video, file):
    file.parent.mkdir(parents=True, exist_ok=True)
    _run([FFMPEG, "-v", "error", "-y", "-i", video, "-vn", "-ac", 2, "-ar", 48000, file])


def encode_shot(frames, fps, seconds, audio, file):
    """One shot's frames and sound as H.264. A silent shot gets a silent track, so shots join."""
    sound = ["-i", audio] if audio else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    _run(
        [
            FFMPEG,
            "-v",
            "error",
            "-y",
            "-framerate",
            fps,
            "-start_number",
            1,
            "-i",
            frames / "%04d.png",
            *sound,
            "-af",
            "apad",
            "-t",
            seconds,
            *H264,
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-ac",
            2,
            "-ar",
            48000,
            "-movflags",
            "+faststart",
            file,
        ]
    )


def overlay(video, pictures, fps, file):
    """Lays see-through pictures over a clip. pictures: [(file, seconds)], shown one after another."""
    listing = file.with_suffix(".txt")
    # ffmpeg ignores the last picture's length unless the picture is named once more.
    lines = [f"file '{picture}'\nduration {seconds:.6f}\n" for picture, seconds in pictures]
    listing.write_text("".join(lines) + f"file '{pictures[-1][0]}'\n")
    lay = f"[1:v]fps={fps},format=rgba[text];[0:v][text]overlay=eof_action=repeat:shortest=0,format=yuv420p"
    _run([FFMPEG, "-v", "error", "-y", "-i", video, "-f", "concat", "-safe", 0, "-i", listing,
          "-filter_complex", lay, "-t", seconds_of(video), *H264, "-c:a", "copy", "-movflags", "+faststart",
          file])  # fmt: skip
    listing.unlink()


def join(files, file):
    listing = file.with_suffix(".txt")
    listing.write_text("".join(f"file '{f}'\n" for f in files))
    _run(
        [
            FFMPEG,
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            0,
            "-i",
            listing,
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            file,
        ]
    )
    listing.unlink()


def loudness(file):
    """How loud a recording sounds over its length, in LUFS, or None if it is silent."""
    done = subprocess.run(
        [str(FFMPEG), "-hide_banner", "-i", str(file), "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    heard = float(json.loads(done.stderr[done.stderr.rindex("{") : done.stderr.rindex("}") + 1])["input_i"])
    return heard if heard > -60 else None


LOUD = -14  # LUFS: what YouTube, TikTok and Instagram play at
MOST = 20  # dB; raising a faint recording further only raises its hiss


def _gain(file, target):
    heard = loudness(file)
    return 0 if heard is None else min(MOST, target - heard)


def add_music(video, music, file, volume, start, duck):
    """Lays a song under a finished video: at an even level, over its whole length, faded at both ends.

    The song starts over if it is shorter than the video. The picture is copied as it is.
    """
    length = seconds_of(video)
    start = start % max(seconds_of(music), 0.1)
    fade = min(2, length / 4)
    level = _gain(music, LOUD + 20 * math.log10(max(volume, 0.001)))
    # A repeated song's clock restarts, so time is counted afresh: the trim and the fades go by it.
    fades = f"afade=t=in:d=0.3,afade=t=out:st={length - fade}:d={fade}"
    song = f"[1:a]asetpts=N/SR/TB,atrim=duration={length},volume={level}dB,{fades}"
    mix = [f"[0:a]volume={_gain(video, LOUD)}dB,asplit[voice][key]", f"{song}[song]"]
    if duck:
        # Fast enough to clear the first word, and slow enough to rise only in a real pause.
        mix.append("[song][key]sidechaincompress=threshold=0.02:ratio=2:attack=40:release=600[under]")
    else:
        mix.append("[key]anullsink;[song]anull[under]")
    mix.append("[voice][under]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=0[out]")
    _run([FFMPEG, "-v", "error", "-y", "-i", video, "-stream_loop", -1, "-ss", start, "-i", music,
          "-filter_complex", ";".join(mix), "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac",
          "-b:a", "192k", "-ar", 48000, "-ac", 2, "-movflags", "+faststart", file])  # fmt: skip


def steady(video, file):
    """A copy at an even 30 frames a second, small enough to read quickly."""
    fit = "fps=30,scale='min(960,iw)':'min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2"
    _run([FFMPEG, "-v", "error", "-y", "-i", video, "-an", "-vf", fit, "-c:v", "libx264", "-preset", "veryfast",
          "-crf", 18, "-pix_fmt", "yuv420p", file])  # fmt: skip
