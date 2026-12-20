"""Every ffmpeg call: reading sound, and making the finished video."""

import subprocess

import numpy as np

from .paths import FFMPEG, FFPROBE

RATE = 16000


def _run(command, **options):
    done = subprocess.run([str(c) for c in command], capture_output=True, **options)
    if done.returncode:
        raise RuntimeError(f"{command[0]} failed:\n{done.stderr.decode(errors='replace')[-2000:]}")
    return done.stdout


def seconds_of(file):
    out = _run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file])
    return float(out)


def has_audio(file):
    return bool(
        _run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", file])
    )


def samples(file):
    raw = _run([FFMPEG, "-v", "error", "-i", file, "-ac", 1, "-ar", RATE, "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype=np.float32)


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
            "-c:v",
            "libx264",
            "-crf",
            20,
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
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


def steady(video, file):
    """A copy at an even 30 frames a second, small enough to read quickly."""
    fit = "fps=30,scale='min(960,iw)':'min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2"
    _run([FFMPEG, "-v", "error", "-y", "-i", video, "-an", "-vf", fit, "-c:v", "libx264", "-preset", "veryfast",
          "-crf", 18, "-pix_fmt", "yuv420p", file])  # fmt: skip
